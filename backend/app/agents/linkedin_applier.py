import asyncio
import os
import json
from playwright.async_api import async_playwright, Page
from app.utils.llm_router import llm_router

USER_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "playwright_profile")

class LinkedInApplierAgent:
    def __init__(self):
        self.profile_path = ""

    async def _handle_easy_apply(self, page: Page, easy_apply_btn, resume_path: str):
        print("  [BOT] Easy Apply detected. Navigating modal...")
        
        # Click the initial Easy Apply button
        await easy_apply_btn.click()
        await asyncio.sleep(2)
        
        while True:
            # 1. Check for File Upload (Resume)
            file_input = await page.query_selector("input[type='file']")
            if file_input:
                print("  [BOT] Found file upload, attaching resume...")
                await file_input.set_input_files(resume_path)
                await asyncio.sleep(1)

            # 2. Check for "Submit application" button
            submit_btn = await page.query_selector("button:has-text('Submit application')")
            if submit_btn:
                print("  [BOT] Ready to submit. PAUSING for manual verification...")
                # In production we might await submit_btn.click(), but for safety we wait
                return "READY_TO_SUBMIT"

            # 3. Check for "Review" button
            review_btn = await page.query_selector("button:has-text('Review')")
            if review_btn:
                print("  [BOT] Clicking Review...")
                await review_btn.click()
                await asyncio.sleep(2)
                continue

            # 4. Check for "Next" button
            next_btn = await page.query_selector("button:has-text('Next')")
            if next_btn:
                print("  [BOT] Clicking Next...")
                await next_btn.click()
                await asyncio.sleep(2)
                continue
            
            print("  [BOT] Stuck or finished modal.")
            break

        return "MANUAL_INTERVENTION_REQUIRED"

    async def _handle_external_ats(self, page: Page, resume_path: str, profile_text: str):
        print("  [BOT] External ATS detected. Company portals usually require an account or login.")
        print("  [BOT] I have opened the page for you. Please manually complete this application.")
        print("  [ACTION REQUIRED] Please review the external form, attach your resume, and click Submit manually.")
        return "READY_TO_SUBMIT"

    async def apply_to_job(self, job_url: str, resume_path: str, profile_text: str):
        print(f"\n[APPLIER] Starting application for: {job_url}")
        
        async with async_playwright() as p:
            # Launch persistent context
            browser = await p.chromium.launch_persistent_context(
                user_data_dir=USER_DATA_DIR,
                headless=False, # Headful so user can see/interact
                args=["--start-maximized", "--disable-blink-features=AutomationControlled"]
            )
            
            page = await browser.new_page()
            
            print("  [BOT] Navigating to job page...")
            await page.goto(job_url, wait_until="domcontentloaded")
            await asyncio.sleep(3)

            # Check if login is required
            login_prompt = await page.query_selector("input[name='session_key']")
            if login_prompt:
                print("  [WARNING] LinkedIn login required!")
                print("  Please log in manually in the opened browser window.")
                print("  Waiting 60 seconds for you to log in...")
                await asyncio.sleep(60)

            # Detect Easy Apply vs External Apply
            # Broadening selectors to catch spans, aria-labels, and typical LinkedIn classes
            easy_apply = await page.query_selector("button:has-text('Easy Apply'), span:has-text('Easy Apply'), button[aria-label*='Easy Apply']")
            
            status = "FAILED"
            if easy_apply:
                status = await self._handle_easy_apply(page, easy_apply, resume_path)
            else:
                external_apply = await page.query_selector("button:has-text('Apply'), span:has-text('Apply'), button.jobs-apply-button")
                if external_apply:
                    print("  [BOT] Clicking external Apply button...")
                    # LinkedIn often opens a new tab via JS redirects that evade popup listeners.
                    # We simply click, wait for the browser to spawn any new tabs, and grab the newest one.
                    await external_apply.click()
                    await asyncio.sleep(4)
                    
                    new_page = page.context.pages[-1]
                    await new_page.bring_to_front()
                    
                    try:
                        await new_page.wait_for_load_state("domcontentloaded", timeout=10000)
                    except:
                        pass # proceed anyway if it's a slow SPA
                    print(f"  [BOT] External ATS loaded: {new_page.url}")
                    status = await self._handle_external_ats(new_page, resume_path, profile_text)
                else:
                    print("  [BOT] No Apply button found. Taking a screenshot for debugging...")
                    await page.screenshot(path="debug_apply_failed.png")
                    print("  [BOT] Job might be closed, or button HTML changed.")
            
            if status == "READY_TO_SUBMIT":
                print("  [ACTION REQUIRED] Please review the form and click Submit manually.")
                print("  Holding browser open for 60 seconds...")
                await asyncio.sleep(60)
                
            await browser.close()
            return status

linkedin_applier = LinkedInApplierAgent()
