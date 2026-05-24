import asyncio
import json
import sys
import os

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.agents.linkedin_applier import linkedin_applier
import app.core.user_config as uc

PROFILE_PATH = uc.get_absolute_path(uc.user_config.profile.master_profile_path)
RESUME_PATH = uc.get_absolute_path(uc.user_config.profile.default_resume_tex) 
# Usually, ATS expects PDF, but for the script MVP, we'll just pass the file we have, or pretend it's a PDF.
# Let's create a dummy PDF file for testing if it doesn't exist, since uploading a .tex to an ATS might throw an error.
DUMMY_PDF_PATH = uc.get_absolute_path(uc.user_config.profile.default_resume_pdf)

RESULTS_PATH = "ats_results.json"

async def main():
    print("\n==============================================")
    print("  GCC AI Career OS -- Auto Application Bot")
    print("==============================================\n")

    # Ensure resumes folder exists
    resumes_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resumes")
    os.makedirs(resumes_dir, exist_ok=True)

    if not os.path.exists(DUMMY_PDF_PATH):
        with open(DUMMY_PDF_PATH, "wb") as f:
            f.write(b"%PDF-1.4 dummy resume")

    with open(PROFILE_PATH, "r", encoding="utf-8") as f:
        profile = f.read()

    with open(RESULTS_PATH, "r", encoding="utf-8") as f:
        ats_results = json.load(f)

    # Running through all top matches (up to 20) with the new IT filtering rules
    target_jobs = ats_results[:20]

    for res in target_jobs:
        job_url = res["job"].get("url")
        job_title = res["job"].get("title")
        company = res["job"].get("company")
        
        if not job_url:
            continue

        print(f"\n[QUEUE] Applying for: {job_title} @ {company}")
        
        try:
            status = await linkedin_applier.apply_to_job(job_url, DUMMY_PDF_PATH, profile)
            print(f"[STATUS] {status} for {company}")
        except Exception as e:
            print(f"[ERROR] Failed to apply: {e}")

if __name__ == "__main__":
    asyncio.run(main())
