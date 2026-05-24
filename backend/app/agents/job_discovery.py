import asyncio
import json
import re
import sys
import threading
from datetime import datetime
from typing import AsyncGenerator
from playwright.async_api import async_playwright
from app.core.config import settings

def run_in_proactor_thread(coro):
    result = []
    exception = []

    def target():
        try:
            if sys.platform == 'win32':
                asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            res = loop.run_until_complete(coro)
            result.append(res)
            loop.close()
        except Exception as e:
            import traceback
            exception.append((e, traceback.format_exc()))

    thread = threading.Thread(target=target)
    thread.start()
    thread.join()

    if exception:
        err, tb = exception[0]
        raise RuntimeError(f"Proactor thread run failed: {err}\n{tb}")
    return result[0]

DEFAULT_KEYWORDS = [
    "Senior Program Manager", "IT Program Manager", "Transformation Lead",
    "PMO Head", "PMO & Delivery Leader", "Technology Consulting Manager", "BFSI Transformation Manager",
    "Enterprise Delivery Manager", "Digital Transformation Program Manager", "PMO transformation","Delivery Manager", "IT Delivery Manager", 
    "Transformation PM", "Program Manager Transformation","Enterprise PMO", "BFSI PMO", "Digital PMO",
    "IT Consulting Manager", "Program Manager Delivery", "Program Manager BFSI"
    ]
    
DEFAULT_LOCATIONS = ["UAE", "Dubai", "Saudi Arabia", "Qatar", "Mumbai", "Pune", "Hyderabad", "Kuwait", "Bahrain", "Riyadh"]


class JobDiscoveryAgent:
    def __init__(self):
        self.openclaw_api_key = settings.OPENCLAW_API_KEY
        self._status_log: list[str] = []

    def _log(self, msg: str) -> str:
        ts = datetime.utcnow().strftime("%H:%M:%S")
        entry = f"[{ts}] {msg}"
        self._status_log.append(entry)
        print(entry)
        return entry

    def get_status_log(self) -> list[str]:
        return self._status_log

    def clear_log(self):
        self._status_log = []

    async def _get_browser_context(self, playwright):
        try:
            browser = await playwright.chromium.launch(
                headless=True,
                channel="chrome",
                args=["--no-sandbox", "--disable-blink-features=AutomationControlled"]
            )
        except Exception as e:
            self._log(f"WAF Bypass: Could not launch system Chrome, falling back to standard Chromium. Error: {e}")
            browser = await playwright.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-blink-features=AutomationControlled"]
            )
            
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="en-US",
            timezone_id="Asia/Dubai",
            viewport={"width": 1280, "height": 900},
            extra_http_headers={
                "Accept-Language": "en-US,en;q=0.9",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            }
        )
        # Remove automation fingerprints
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            window.chrome = { runtime: {} };
        """)
        return browser, context

    # ─── Naukrigulf Scraper ───────────────────────────────────────────────
    async def scrape_naukrigulf(self, keyword: str) -> list[dict]:
        jobs = []
        async with async_playwright() as p:
            browser, context = await self._get_browser_context(p)
            page = await context.new_page()
            encoded = keyword.replace(" ", "-").lower()
            url = f"https://www.naukrigulf.com/{encoded}-jobs"
            try:
                self._log(f"Naukrigulf: Fetching '{keyword}'...")
                await page.goto(url, timeout=25000, wait_until="networkidle")
                self._log("Naukrigulf: Waiting 7 seconds for React client rendering...")
                await page.wait_for_timeout(7000)
                results = await page.evaluate("""
                    () => {
                        // 1. Primary: Find job listing anchors directly (which has the class info-position, web-job, etc.)
                        const anchors = Array.from(document.querySelectorAll('a.info-position, a[href*="-jobs-in-"], a[class*="info-position"], a.web-job'));
                        if (anchors.length > 0) {
                            return anchors.map(a => {
                                const parent = a.closest('div, li, article, [class*="job-tuple"], [class*="card"]') || a.parentElement;
                                const companyEl = parent ? parent.querySelector('.info-org, [class*="org"], [class*="company"], [class*="comp"]') : null;
                                const locationEl = parent ? parent.querySelector('.info-loc, [class*="loc"]') : null;
                                
                                let companyText = companyEl ? companyEl.innerText.trim() : '';
                                let locationText = locationEl ? locationEl.innerText.trim() : '';
                                
                                if (!companyText && parent) {
                                    const spans = Array.from(parent.querySelectorAll('span, p, div'));
                                    for (let span of spans) {
                                        const txt = span.innerText.trim();
                                        if (txt && txt !== a.innerText.trim() && txt.length > 1) {
                                            if (!companyText) {
                                                companyText = txt;
                                            } else if (!locationText && txt !== companyText) {
                                                locationText = txt;
                                                break;
                                            }
                                        }
                                    }
                                }
                                
                                return {
                                    title: a.innerText.trim() || '',
                                    company: companyText || 'Target Company',
                                    location: locationText || 'UAE',
                                    url: a.href || ''
                                };
                            }).filter(j => j.title && j.title.length > 3 && j.url);
                        }
                        
                        // 2. Fallback: Find standard card containers
                        const cards = document.querySelectorAll('.ni-job-tuple, [class*="jobTuple"], [class*="job-card"]');
                        return Array.from(cards).map(card => {
                            const titleAnchor = card.querySelector('a.title, .jobTitle, h3 a, h2 a, [class*="title"] a');
                            return {
                                title: titleAnchor ? titleAnchor.innerText.trim() : '',
                                company: (card.querySelector('.comp-name, .company, [class*="comp"]') || {}).innerText || 'Target Company',
                                location: (card.querySelector('.loc, .location, [class*="loc"]') || {}).innerText || 'UAE',
                                url: titleAnchor ? titleAnchor.href : ''
                            };
                        }).filter(j => j.title && j.title.length > 3 && j.url);
                    }
                """)
                for r in results:
                    r["source"] = "Naukrigulf"
                    r["keyword"] = keyword
                    r["scraped_at"] = datetime.utcnow().isoformat()
                    jobs.append(r)
                self._log(f"Naukrigulf: Found {len(jobs)} jobs for '{keyword}'")
            except Exception as e:
                self._log(f"Naukrigulf error: {e}")
            finally:
                await browser.close()
        return jobs

    # ─── LinkedIn Public Search ───────────────────────────────────────────
    async def scrape_linkedin(self, keyword: str, location: str = "United Arab Emirates") -> list[dict]:
        jobs = []
        async with async_playwright() as p:
            browser, context = await self._get_browser_context(p)
            page = await context.new_page()
            encoded_kw = keyword.replace(" ", "%20")
            encoded_loc = location.replace(" ", "%20")
            url = f"https://www.linkedin.com/jobs/search/?keywords={encoded_kw}&location={encoded_loc}&f_TPR=r86400"
            try:
                self._log(f"LinkedIn: Fetching '{keyword}' in {location}...")
                await page.goto(url, timeout=25000, wait_until="domcontentloaded")
                await page.wait_for_timeout(3000)

                results = await page.evaluate("""
                    () => {
                        const cards = document.querySelectorAll('.job-search-card, .base-card, [class*="job-card"]');
                        return Array.from(cards).map(card => ({
                            title: (card.querySelector('.base-search-card__title, h3, h4') || {}).innerText || '',
                            company: (card.querySelector('.base-search-card__subtitle, h4, .company-name') || {}).innerText || '',
                            location: (card.querySelector('.job-search-card__location, .base-search-card__metadata') || {}).innerText || '',
                            url: (card.querySelector('a') || {}).href || '',
                        })).filter(j => j.title.length > 3);
                    }
                """)
                for r in results:
                    r["source"] = "LinkedIn"
                    r["keyword"] = keyword
                    r["scraped_at"] = datetime.utcnow().isoformat()
                    jobs.append(r)
                self._log(f"LinkedIn: Found {len(jobs)} jobs for '{keyword}'")
            except Exception as e:
                self._log(f"LinkedIn error: {e}")
            finally:
                await browser.close()
        return jobs

    # ─── Naukri.com Scraper ───────────────────────────────────────────────
    async def scrape_naukri(self, keyword: str, location: str = "UAE") -> list[dict]:
        jobs = []
        async with async_playwright() as p:
            browser, context = await self._get_browser_context(p)
            page = await context.new_page()
            # Build Naukri search URL
            kw_slug = keyword.replace(" ", "-").lower()
            encoded_kw = keyword.replace(" ", "%20")
            encoded_loc = location.replace(" ", "%20")
            url = f"https://www.naukri.com/{kw_slug}-jobs?k={encoded_kw}&l={encoded_loc}"
            try:
                self._log(f"Naukri: Fetching '{keyword}' in {location}...")
                await page.goto(url, timeout=25000, wait_until="domcontentloaded")
                self._log("Naukri: Waiting for React hydration (5s)...")
                await page.wait_for_timeout(5000)
                results = await page.evaluate("""
                    () => {
                        // Primary: Naukri article cards
                        const cards = document.querySelectorAll(
                            'article.jobTuple, .cust-job-tuple, [class*="jobTuple"], [class*="job-tuple"]'
                        );
                        if (cards.length > 0) {
                            return Array.from(cards).map(card => {
                                const titleEl = card.querySelector('a.title, a[class*="title"], h2 a, h3 a');
                                const companyEl = card.querySelector('.companyInfo a, .comp-name, [class*="companyInfo"] a, [class*="company"] a');
                                const locationEl = card.querySelector('.locWdth, .loc, [class*="location"]');
                                return {
                                    title: titleEl ? titleEl.innerText.trim() : '',
                                    company: companyEl ? companyEl.innerText.trim() : '',
                                    location: locationEl ? locationEl.innerText.trim() : '',
                                    url: titleEl ? titleEl.href : ''
                                };
                            }).filter(j => j.title && j.title.length > 3 && j.url);
                        }
                        // Fallback: anchors matching Naukri job URL pattern
                        const anchors = Array.from(document.querySelectorAll(
                            'a[href*="naukri.com"][href*="-jd-"], a[href*="naukri.com"][href*="/job-listings-"]'
                        ));
                        return anchors.map(a => ({
                            title: a.innerText.trim(),
                            company: '',
                            location: '',
                            url: a.href
                        })).filter(j => j.title && j.title.length > 3);
                    }
                """)
                for r in results:
                    r["source"] = "Naukri"
                    r["keyword"] = keyword
                    r["scraped_at"] = datetime.utcnow().isoformat()
                    jobs.append(r)
                self._log(f"Naukri: Found {len(jobs)} jobs for '{keyword}'")
            except Exception as e:
                self._log(f"Naukri error: {e}")
            finally:
                await browser.close()
        return jobs

    # ─── Main Streaming Orchestrator ──────────────────────────────────────

    async def run(
        self,
        keywords: list[str] | None = None,
        locations: list[str] | None = None,
        portals: list[str] | None = None,
    ) -> AsyncGenerator[str, None]:
        self.clear_log()
        keywords = keywords or DEFAULT_KEYWORDS
        locations = locations or DEFAULT_LOCATIONS
        # Normalise portal names for comparison
        active_portals = {p.lower().strip() for p in portals} if portals else {"linkedin", "naukrigulf", "naukri"}

        yield json.dumps({"event": "start", "message": "Job Discovery Agent initialising...", "total_keywords": len(keywords), "portals": list(active_portals)})
        await asyncio.sleep(0.1)

        all_jobs: list[dict] = []
        seen_urls: set[str] = set()

        for kw in keywords:
            yield json.dumps({"event": "scanning", "message": f"Scanning for: {kw}", "keyword": kw})
            await asyncio.sleep(0.1)

            # LinkedIn
            if "linkedin" in active_portals:
                try:
                    jobs = run_in_proactor_thread(self.scrape_linkedin(kw, locations[0] if locations else "UAE"))
                    for job in jobs:
                        if job["url"] and job["url"] not in seen_urls:
                            seen_urls.add(job["url"])
                            all_jobs.append(job)
                            yield json.dumps({"event": "job_found", "job": job})
                except Exception as e:
                    import traceback
                    self._log(f"LinkedIn orchestrator error: {traceback.format_exc()}")
                    yield json.dumps({"event": "error", "source": "LinkedIn", "message": str(e)})

            # Naukrigulf
            if "naukrigulf" in active_portals:
                try:
                    jobs = run_in_proactor_thread(self.scrape_naukrigulf(kw))
                    for job in jobs:
                        if job["url"] and job["url"] not in seen_urls:
                            seen_urls.add(job["url"])
                            all_jobs.append(job)
                            yield json.dumps({"event": "job_found", "job": job})
                except Exception as e:
                    import traceback
                    self._log(f"Naukrigulf orchestrator error: {traceback.format_exc()}")
                    yield json.dumps({"event": "error", "source": "Naukrigulf", "message": str(e)})

            # Naukri.com
            if "naukri" in active_portals:
                try:
                    jobs = run_in_proactor_thread(self.scrape_naukri(kw, locations[0] if locations else "UAE"))
                    for job in jobs:
                        if job["url"] and job["url"] not in seen_urls:
                            seen_urls.add(job["url"])
                            all_jobs.append(job)
                            yield json.dumps({"event": "job_found", "job": job})
                except Exception as e:
                    import traceback
                    self._log(f"Naukri orchestrator error: {traceback.format_exc()}")
                    yield json.dumps({"event": "error", "source": "Naukri", "message": str(e)})

        # Save to discovered_jobs.json so that the GET /jobs/discovered API reflects the newly scraped jobs
        try:
            import os
            backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            out_file = os.path.join(backend_dir, "discovered_jobs.json")
            with open(out_file, "w", encoding="utf-8") as f:
                json.dump(all_jobs, f, indent=2, ensure_ascii=False)
            self._log(f"[SAVED] {len(all_jobs)} jobs written to {out_file}")
        except Exception as e:
            self._log(f"[SAVE ERROR] Failed to write discovered_jobs.json: {e}")

        yield json.dumps({
            "event": "complete",
            "message": f"Scan complete. {len(all_jobs)} unique jobs found.",
            "total": len(all_jobs),
            "jobs": all_jobs
        })

    async def scrape_jobs(self, keywords: list[str], locations: list[str]) -> list[dict]:
        all_jobs: list[dict] = []
        seen_urls: set[str] = set()
        for kw in keywords[:2]:
            for job in await self.scrape_linkedin(kw, locations[0] if locations else "UAE"):
                if job["url"] not in seen_urls:
                    seen_urls.add(job["url"])
                    all_jobs.append(job)
        return all_jobs


job_discovery_agent = JobDiscoveryAgent()
