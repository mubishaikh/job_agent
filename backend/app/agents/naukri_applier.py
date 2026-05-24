"""
Naukri.com Applier Agent
========================
Automates job applications on Naukri.com using a persistent Playwright
browser profile so login sessions survive between runs.

Naukri-specific behaviour:
  - Naukri requires login to apply. On first run you will be prompted.
  - "Apply" can trigger a Quick Apply popup (inline) or redirect to company ATS.
  - Quick Apply usually uploads the profile on file; we inject the PDF resume.
  - Some jobs use a "Apply with Naukri Profile" one-click button.

Flow per job:
  1. Navigate to job URL (persistent profile, headful Chrome)
  2. Wait for React hydration
  3. Detect login prompt → pause for manual login if needed
  4. Handle "Already Applied" / "Application Submitted" state
  5. Click Apply / Apply Now / Quick Apply
  6. Handle form (file upload, Next, Submit)
  7. Return status: READY_TO_SUBMIT | ALREADY_APPLIED |
                    MANUAL_INTERVENTION_REQUIRED | FAILED
"""

import asyncio
import os
import sys
import json
from datetime import datetime
from playwright.async_api import async_playwright, Page, BrowserContext

# ── Paths ──────────────────────────────────────────────────────────────────
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
USER_DATA_DIR = os.path.join(BACKEND_DIR, "playwright_profile")

# Seconds to wait for the user to log in manually
LOGIN_WAIT_SECONDS = 90

# Naukri Apply button selectors (in priority order)
APPLY_SELECTORS = [
    "button#apply-button",
    "button:has-text('Apply')",
    "button:has-text('Apply Now')",
    "button:has-text('Quick Apply')",
    "a:has-text('Apply')",
    "a:has-text('Apply Now')",
    "[class*='apply-button']",
    "[class*='applyButton']",
    "[id*='apply']",
]

# Naukri "already applied" indicators
ALREADY_APPLIED_SELECTORS = [
    "button:has-text('Applied')",
    "span:has-text('Applied')",
    "div:has-text('Application Submitted')",
    "[class*='applied-btn']",
    "button[disabled]:has-text('Apply')",
]

# Naukri login wall indicators
LOGIN_SELECTORS = [
    "input#usernameField",
    "input[placeholder*='Email ID']",
    "input[placeholder*='Mobile']",
    ".login-layer",
    "#login-popup",
    ".naukri-login",
    "button:has-text('Login to Apply')",
]


class NaukriApplierAgent:
    """Playwright-based applier for Naukri.com job listings."""

    def __init__(self):
        self.results: list[dict] = []

    def _log(self, msg: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        print(f"[{ts}] {msg}", flush=True)

    async def _wait_for_hydration(self, page: Page) -> None:
        """Naukri.com is a React SPA — wait for client-side content."""
        try:
            await page.wait_for_load_state("networkidle", timeout=12_000)
        except Exception:
            pass
        await page.wait_for_timeout(2500)

    async def _ensure_logged_in(self, page: Page) -> bool:
        """
        Detect if Naukri is asking for login and pause for manual sign-in.
        Returns True if already logged in.
        """
        for sel in LOGIN_SELECTORS:
            try:
                el = await page.query_selector(sel)
                if el and await el.is_visible():
                    self._log(
                        f"⚠  Naukri login required ({sel}). "
                        f"Please log in manually in the browser. "
                        f"Waiting {LOGIN_WAIT_SECONDS}s..."
                    )
                    await page.wait_for_timeout(LOGIN_WAIT_SECONDS * 1000)
                    return False
            except Exception:
                pass
        return True

    async def _check_already_applied(self, page: Page) -> bool:
        for sel in ALREADY_APPLIED_SELECTORS:
            try:
                el = await page.query_selector(sel)
                if el and await el.is_visible():
                    return True
            except Exception:
                pass
        return False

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

    async def _handle_application_form(
        self, page: Page, resume_pdf_path: str, context: BrowserContext
    ) -> str:
        """
        After clicking Apply, navigate any modal / multi-step form.
        Returns: READY_TO_SUBMIT | MANUAL_INTERVENTION_REQUIRED
        """
        self._log("  [FORM] Handling Naukri application form...")
        await page.wait_for_timeout(2000)

        # Naukri sometimes opens a new tab for Quick Apply
        pages = context.pages
        active_page = pages[-1]
        if active_page.url != page.url:
            self._log(f"  [FORM] New tab detected: {active_page.url}")
            await active_page.bring_to_front()
            try:
                await active_page.wait_for_load_state("domcontentloaded", timeout=10_000)
            except Exception:
                pass
            page = active_page

        max_steps = 10
        for step in range(max_steps):
            self._log(f"  [FORM] Step {step + 1}...")
            await page.wait_for_timeout(1000)

            # ── File upload ────────────────────────────────────────────
            file_input = await page.query_selector("input[type='file']")
            if file_input:
                self._log("  [FORM] Attaching PDF resume to file input...")
                await file_input.set_input_files(resume_pdf_path)
                await page.wait_for_timeout(1500)

            # ── "Apply with Naukri Profile" one-click ─────────────────
            profile_apply = await page.query_selector(
                "button:has-text('Apply with Naukri Profile'), "
                "button:has-text('Apply with Profile')"
            )
            if profile_apply and await profile_apply.is_visible():
                self._log("  [FORM] One-click 'Apply with Naukri Profile' detected — clicking...")
                await profile_apply.click()
                await page.wait_for_timeout(2000)
                return "READY_TO_SUBMIT"

            # ── Submit ─────────────────────────────────────────────────
            for submit_text in [
                "Submit Application", "Submit", "Send Application",
                "Submit Resume", "Apply"
            ]:
                submit_btn = await page.query_selector(
                    f"button:has-text('{submit_text}')"
                )
                if submit_btn and await submit_btn.is_visible():
                    self._log(
                        f"  [FORM] '{submit_text}' button found. "
                        "Pausing for your review before submission..."
                    )
                    self._log("  [ACTION REQUIRED] Click Submit in the browser window when ready.")
                    return "READY_TO_SUBMIT"

            # ── Next / Continue ────────────────────────────────────────
            for nav_text in [
                "Next", "Continue", "Proceed", "Save & Continue",
                "Save and Continue", "Next Step"
            ]:
                nav_btn = await page.query_selector(f"button:has-text('{nav_text}')")
                if nav_btn and await nav_btn.is_visible():
                    self._log(f"  [FORM] Clicking '{nav_text}'...")
                    await nav_btn.click()
                    await page.wait_for_timeout(2000)
                    break
            else:
                # External ATS redirect?
                if "naukri.com" not in page.url:
                    self._log(f"  [FORM] External ATS: {page.url}")
                    self._log("  [ACTION REQUIRED] Please complete the external ATS form manually.")
                    return "MANUAL_INTERVENTION_REQUIRED"

                self._log("  [FORM] No recognisable control — manual intervention needed.")
                return "MANUAL_INTERVENTION_REQUIRED"

        return "MANUAL_INTERVENTION_REQUIRED"

    # ── Public API ──────────────────────────────────────────────────────────

    async def apply_to_job(
        self,
        job_url: str,
        resume_pdf_path: str,
        profile_text: str = "",
        hold_open_seconds: int = 90,
    ) -> str:
        """
        Apply to a single Naukri.com job.

        Returns
        -------
        str — READY_TO_SUBMIT | ALREADY_APPLIED | MANUAL_INTERVENTION_REQUIRED | FAILED
        """
        self._log(f"\n{'=' * 60}")
        self._log(f"[APPLIER] Target: {job_url}")
        self._log(f"{'=' * 60}")

        status = "FAILED"

        async with async_playwright() as p:
            context: BrowserContext = await p.chromium.launch_persistent_context(
                user_data_dir=USER_DATA_DIR,
                headless=False,
                channel="chrome",
                args=[
                    "--start-maximized",
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                ],
                viewport=None,
            )
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                window.chrome = { runtime: {} };
            """)

            page = await context.new_page()

            try:
                self._log("[NAV] Navigating to Naukri job page...")
                await page.goto(job_url, wait_until="domcontentloaded", timeout=30_000)
                await self._wait_for_hydration(page)

                await self._ensure_logged_in(page)

                if await self._check_already_applied(page):
                    self._log("[STATUS] Already applied to this role.")
                    status = "ALREADY_APPLIED"
                else:
                    apply_btn = await self._find_apply_button(page)
                    if apply_btn:
                        self._log("[NAV] Apply button found — clicking...")
                        await apply_btn.click()
                        await page.wait_for_timeout(2500)
                        status = await self._handle_application_form(
                            page, resume_pdf_path, context
                        )
                    else:
                        self._log("[WARNING] No Apply button detected.")
                        await page.screenshot(
                            path=os.path.join(BACKEND_DIR, "debug_naukri_apply.png")
                        )
                        self._log("[DEBUG] Screenshot saved → debug_naukri_apply.png")
                        status = "FAILED"

                if status == "READY_TO_SUBMIT":
                    self._log(
                        f"[HOLD] Browser open for {hold_open_seconds}s "
                        "— review and click Submit."
                    )
                    await page.wait_for_timeout(hold_open_seconds * 1000)

            except Exception as err:
                self._log(f"[ERROR] {err}")
                try:
                    await page.screenshot(
                        path=os.path.join(BACKEND_DIR, "debug_naukri_error.png")
                    )
                except Exception:
                    pass
                status = "FAILED"

            finally:
                await context.close()

        self._log(f"[DONE] {status}\n")
        return status

    async def apply_batch(
        self,
        jobs: list[dict],
        resume_pdf_path: str,
        profile_text: str = "",
        delay_between_seconds: int = 6,
    ) -> list[dict]:
        """Apply to multiple Naukri jobs sequentially."""
        results = []
        for idx, job in enumerate(jobs, 1):
            url = job.get("url", "")
            title = job.get("title", "Unknown")
            company = job.get("company", "Unknown")

            if not url:
                self._log(f"[SKIP] #{idx} — no URL for {title} @ {company}")
                results.append({
                    "job": job,
                    "status": "SKIPPED",
                    "timestamp": datetime.utcnow().isoformat()
                })
                continue

            self._log(f"\n[QUEUE] #{idx}/{len(jobs)} — {title} @ {company}")
            try:
                st = await self.apply_to_job(url, resume_pdf_path, profile_text)
            except Exception as e:
                self._log(f"[ERROR] {e}")
                st = "FAILED"

            results.append({
                "job": job,
                "status": st,
                "timestamp": datetime.utcnow().isoformat()
            })

            if idx < len(jobs):
                self._log(f"[WAIT] {delay_between_seconds}s before next application...")
                await asyncio.sleep(delay_between_seconds)

        return results


# Singleton
naukri_applier = NaukriApplierAgent()
