"""
NaukriGulf Applier Agent
========================
Automates job application on Naukrigulf.com using a persistent
Playwright browser profile so login sessions are preserved between runs.

Flow per job:
  1. Open job URL (persistent profile, headful)
  2. Wait for React hydration (Naukrigulf is a React SPA)
  3. Detect login prompt → wait for manual login if needed
  4. Locate and click the Apply button (handles both inline and popup ATS forms)
  5. Handle file-upload step: attach PDF resume
  6. Pause before final Submit so the user can review
  7. Return status: READY_TO_SUBMIT | ALREADY_APPLIED | MANUAL_INTERVENTION_REQUIRED | FAILED
"""

import asyncio
import os
import sys
import json
from datetime import datetime
from playwright.async_api import async_playwright, Page, BrowserContext

# ── Paths ───────────────────────────────────────────────────────────────────
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
USER_DATA_DIR = os.path.join(BACKEND_DIR, "playwright_profile")

# How long (seconds) to wait for the user to log in manually
LOGIN_WAIT_SECONDS = 90

# Selectors to detect the Naukrigulf Apply button
APPLY_SELECTORS = [
    "button:has-text('Apply')",
    "a:has-text('Apply')",
    "button:has-text('Apply Now')",
    "a:has-text('Apply Now')",
    "[class*='apply-btn']",
    "[id*='apply']",
]

# Selectors to detect "Already Applied" state
ALREADY_APPLIED_SELECTORS = [
    "button:has-text('Applied')",
    "span:has-text('Already Applied')",
    "[class*='applied']",
]


class NaukriGulfApplierAgent:
    """Playwright-based applier for Naukrigulf job listings."""

    def __init__(self):
        self.results: list[dict] = []

    # ── Internal helpers ─────────────────────────────────────────────────────

    def _log(self, msg: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        print(f"[{ts}] {msg}", flush=True)

    async def _wait_for_hydration(self, page: Page, timeout: int = 10_000) -> None:
        """Naukrigulf is a React SPA — wait for client-side rendering."""
        try:
            await page.wait_for_load_state("networkidle", timeout=timeout)
        except Exception:
            pass  # networkidle may timeout on slow connections; proceed anyway
        await page.wait_for_timeout(3000)

    async def _ensure_logged_in(self, page: Page) -> bool:
        """
        Check if the user is logged into Naukrigulf.
        Returns True if already logged in, False if manual login was performed.
        """
        # Common login-wall indicators
        login_indicators = [
            "input[name='email']",
            "input[placeholder*='Email']",
            "a:has-text('Login')",
            "button:has-text('Login')",
            "#login-popup",
            ".login-modal",
        ]
        for sel in login_indicators:
            try:
                el = await page.query_selector(sel)
                if el and await el.is_visible():
                    self._log(
                        f"⚠  Login wall detected ({sel}). "
                        f"Please log in manually in the browser window. "
                        f"Waiting {LOGIN_WAIT_SECONDS}s..."
                    )
                    await page.wait_for_timeout(LOGIN_WAIT_SECONDS * 1000)
                    return False
            except Exception:
                pass
        return True

    async def _find_apply_button(self, page: Page):
        """Return the first visible Apply button, or None."""
        for sel in APPLY_SELECTORS:
            try:
                btn = await page.query_selector(sel)
                if btn and await btn.is_visible():
                    return btn
            except Exception:
                pass
        return None

    async def _check_already_applied(self, page: Page) -> bool:
        for sel in ALREADY_APPLIED_SELECTORS:
            try:
                el = await page.query_selector(sel)
                if el and await el.is_visible():
                    return True
            except Exception:
                pass
        return False

    async def _handle_application_form(self, page: Page, resume_pdf_path: str) -> str:
        """
        After the Apply button is clicked, handle the subsequent form steps:
          - Profile confirmation popup
          - File upload
          - Multi-step form navigation (Next / Continue / Submit)
        Returns one of: READY_TO_SUBMIT | MANUAL_INTERVENTION_REQUIRED
        """
        self._log("  [FORM] Handling application form...")

        await page.wait_for_timeout(2000)

        # Some Naukrigulf jobs show a quick-apply popup; others redirect to company ATS
        max_steps = 8
        for step in range(max_steps):
            self._log(f"  [FORM] Step {step + 1}...")

            # ── File upload ──────────────────────────────────────────────
            file_input = await page.query_selector("input[type='file']")
            if file_input:
                self._log("  [FORM] File upload field found — attaching PDF resume...")
                await file_input.set_input_files(resume_pdf_path)
                await page.wait_for_timeout(1500)

            # ── Submit ───────────────────────────────────────────────────
            for submit_text in ["Submit", "Submit Application", "Send Application"]:
                submit_btn = await page.query_selector(f"button:has-text('{submit_text}')")
                if submit_btn and await submit_btn.is_visible():
                    self._log(f"  [FORM] '{submit_text}' button detected. Pausing for your review...")
                    self._log("  [ACTION REQUIRED] Click Submit in the browser when ready.")
                    return "READY_TO_SUBMIT"

            # ── Next / Continue ──────────────────────────────────────────
            for nav_text in ["Next", "Continue", "Proceed", "Save & Continue"]:
                nav_btn = await page.query_selector(f"button:has-text('{nav_text}')")
                if nav_btn and await nav_btn.is_visible():
                    self._log(f"  [FORM] Clicking '{nav_text}'...")
                    await nav_btn.click()
                    await page.wait_for_timeout(2000)
                    break
            else:
                # No navigation button — might have redirected to external ATS
                current_url = page.url
                if "naukrigulf.com" not in current_url:
                    self._log(f"  [FORM] Redirected to external ATS: {current_url}")
                    self._log("  [ACTION REQUIRED] Please complete the external ATS form manually.")
                    return "MANUAL_INTERVENTION_REQUIRED"

                self._log("  [FORM] No recognisable form control found.")
                return "MANUAL_INTERVENTION_REQUIRED"

        return "MANUAL_INTERVENTION_REQUIRED"

    # ── Public API ───────────────────────────────────────────────────────────

    async def apply_to_job(
        self,
        job_url: str,
        resume_pdf_path: str,
        profile_text: str = "",
        hold_open_seconds: int = 90,
    ) -> str:
        """
        Apply to a single Naukrigulf job URL.

        Parameters
        ----------
        job_url : str
            Full Naukrigulf job detail URL.
        resume_pdf_path : str
            Absolute path to the PDF resume file to upload.
        profile_text : str
            Candidate profile text (currently reserved for future AI assistance).
        hold_open_seconds : int
            How long to keep the browser open after reaching READY_TO_SUBMIT.

        Returns
        -------
        str
            One of: READY_TO_SUBMIT | ALREADY_APPLIED |
                    MANUAL_INTERVENTION_REQUIRED | FAILED
        """
        self._log(f"\n{'=' * 60}")
        self._log(f"[APPLIER] Target URL: {job_url}")
        self._log(f"{'=' * 60}")

        status = "FAILED"

        async with async_playwright() as p:
            # Launch with persistent profile so Naukrigulf login cookies persist
            context: BrowserContext = await p.chromium.launch_persistent_context(
                user_data_dir=USER_DATA_DIR,
                headless=False,
                channel="chrome",  # Use real Chrome for best WAF bypass
                args=[
                    "--start-maximized",
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                ],
                viewport=None,  # Let the window use its natural size
            )

            # Patch automation fingerprint
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                window.chrome = { runtime: {} };
            """)

            page = await context.new_page()

            try:
                self._log("[NAV] Navigating to job page...")
                await page.goto(job_url, wait_until="domcontentloaded", timeout=30_000)
                await self._wait_for_hydration(page)

                # ── Login check ──────────────────────────────────────────────
                await self._ensure_logged_in(page)

                # ── Already applied? ─────────────────────────────────────────
                if await self._check_already_applied(page):
                    self._log("[STATUS] Already applied to this role.")
                    status = "ALREADY_APPLIED"

                else:
                    # ── Find Apply button ────────────────────────────────────
                    apply_btn = await self._find_apply_button(page)

                    if apply_btn:
                        self._log("[NAV] Apply button found — clicking...")
                        await apply_btn.click()
                        await page.wait_for_timeout(2500)

                        # Handle any new tab that may have opened
                        pages = context.pages
                        active_page = pages[-1]
                        if active_page != page:
                            self._log(f"[NAV] New tab opened: {active_page.url}")
                            await active_page.bring_to_front()
                            try:
                                await active_page.wait_for_load_state("domcontentloaded", timeout=10_000)
                            except Exception:
                                pass
                            status = await self._handle_application_form(active_page, resume_pdf_path)
                        else:
                            status = await self._handle_application_form(page, resume_pdf_path)

                    else:
                        self._log("[WARNING] No Apply button found.")
                        self._log("[DEBUG] Taking screenshot → debug_naukrigulf_apply.png")
                        await page.screenshot(path=os.path.join(BACKEND_DIR, "debug_naukrigulf_apply.png"))
                        status = "FAILED"

                # ── Hold browser open for manual review / submission ──────────
                if status == "READY_TO_SUBMIT":
                    self._log(
                        f"[HOLD] Keeping browser open for {hold_open_seconds}s "
                        "for you to review and submit."
                    )
                    await page.wait_for_timeout(hold_open_seconds * 1000)

            except Exception as err:
                self._log(f"[ERROR] Unexpected error: {err}")
                try:
                    await page.screenshot(path=os.path.join(BACKEND_DIR, "debug_naukrigulf_error.png"))
                except Exception:
                    pass
                status = "FAILED"

            finally:
                await context.close()

        self._log(f"[DONE] Final status: {status}\n")
        return status

    async def apply_batch(
        self,
        jobs: list[dict],
        resume_pdf_path: str,
        profile_text: str = "",
        delay_between_seconds: int = 5,
    ) -> list[dict]:
        """
        Apply to a list of jobs sequentially.

        Parameters
        ----------
        jobs : list[dict]
            List of job dicts, each must have at least a 'url' key.
        resume_pdf_path : str
            Path to the PDF resume.
        profile_text : str
            Candidate profile text.
        delay_between_seconds : int
            Polite delay between applications to avoid bot detection.

        Returns
        -------
        list[dict]
            Each dict is { job, status, timestamp }.
        """
        results = []
        for idx, job in enumerate(jobs, 1):
            job_url = job.get("url", "")
            title = job.get("title", "Unknown Role")
            company = job.get("company", "Unknown Company")

            if not job_url:
                self._log(f"[SKIP] #{idx} — no URL for {title} @ {company}")
                results.append({"job": job, "status": "SKIPPED", "timestamp": datetime.utcnow().isoformat()})
                continue

            self._log(f"\n[QUEUE] #{idx}/{len(jobs)} — {title} @ {company}")
            try:
                status = await self.apply_to_job(job_url, resume_pdf_path, profile_text)
            except Exception as e:
                self._log(f"[ERROR] apply_to_job raised: {e}")
                status = "FAILED"

            results.append({
                "job": job,
                "status": status,
                "timestamp": datetime.utcnow().isoformat(),
            })

            if idx < len(jobs):
                self._log(f"[WAIT] Waiting {delay_between_seconds}s before next application...")
                await asyncio.sleep(delay_between_seconds)

        return results


# Singleton for import by other modules / API routes
naukrigulf_applier = NaukriGulfApplierAgent()
