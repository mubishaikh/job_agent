import asyncio
import json
import sys
import os

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.agents.resume_tailor import resume_tailor
from app.utils.llm_router import llm_router
import app.core.user_config as uc

PROFILE_PATH = uc.get_absolute_path(uc.user_config.profile.master_profile_path)
RESULTS_PATH = "ats_results.json"

async def main():
    print("\n==============================================")
    print("  GCC AI Career OS -- Resume Tailoring Agent")
    print("==============================================\n")

    # Load profile and ATS results
    with open(PROFILE_PATH, "r", encoding="utf-8") as f:
        profile = f.read()
    with open(RESULTS_PATH, "r", encoding="utf-8") as f:
        ats_results = json.load(f)

    # Find the Amazon job
    target_job = None
    for res in ats_results:
        if "Amazon" in res["job"]["company"]:
            target_job = res
            break
    
    if not target_job:
        print("[ERROR] Amazon job not found in ats_results.json")
        return

    job_title = target_job["job"]["title"]
    company = target_job["job"]["company"]
    jd_analysis = target_job["jd_analysis"]
    ats_score = target_job["ats_score"]

    print(f"[INFO] Tailoring for: {job_title} @ {company}")
    print("[INFO] Generating LaTeX Resume...")
    
    # Generate Resume
    latex_resume = await resume_tailor.tailor_resume(profile, jd_analysis)
    
    # Clean markdown formatting if LLM still returned it
    latex_resume = latex_resume.strip()
    if latex_resume.startswith("```latex"):
        latex_resume = latex_resume[8:]
    if latex_resume.startswith("```"):
        latex_resume = latex_resume[3:]
    if latex_resume.endswith("```"):
        latex_resume = latex_resume[:-3]

    # Ensure resumes subfolder exists
    resumes_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resumes")
    os.makedirs(resumes_dir, exist_ok=True)

    resume_file = uc.get_absolute_path(uc.user_config.profile.default_resume_tex)
    with open(resume_file, "w", encoding="utf-8") as f:
      f.write(latex_resume.strip())
    print(f"[SAVED] {resume_file}")

    print("[INFO] Generating Cover Letter...")
    
    cl_prompt = f"""
    Write a highly targeted, executive cover letter for the following candidate applying to the {job_title} position at {company}.
    
    Candidate Profile:
    {profile}
    
    Job Insights:
    {jd_analysis}
    {ats_score}
    
    Requirements:
    - Keep it concise, punchy, and confident (no fluff).
    - Focus on the 'Principal' level scale (80+ team, massive budgets, GCC market readiness).
    - Address the letter to 'Hiring Manager, {company} MENA'.
    - Output ONLY the letter text. No intro/outro commentary.
    """
    cover_letter = await llm_router.route_task('complex_reasoning', cl_prompt)
    
    cl_file = uc.get_absolute_path(uc.user_config.profile.default_cover_letter_txt)
    with open(cl_file, "w", encoding="utf-8") as f:
        f.write(cover_letter.strip())
    print(f"[SAVED] {cl_file}")

    print("\n[DONE] Successfully tailored profile for Amazon MENA.")

if __name__ == "__main__":
    asyncio.run(main())
