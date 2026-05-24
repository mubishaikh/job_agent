"""
run_ats_scoring.py
------------------
Scores the top relevant jobs from discovered_jobs.json against Mubasshir's
master profile using the ATS Match Scoring Agent.
"""
import asyncio
import json
import sys
import os

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.agents.jd_analyzer import jd_analyzer
from app.agents.ats_scorer import ats_scorer
import app.core.user_config as uc

PROFILE_PATH = uc.get_absolute_path(uc.user_config.profile.master_profile_path)
JOBS_PATH = "discovered_jobs.json"

SENIOR_KEYWORDS = uc.user_config.ats_preferences.senior_keywords
EXCLUDE_KEYWORDS = uc.user_config.ats_preferences.exclude_keywords

def load_profile() -> str:
    with open(PROFILE_PATH, encoding="utf-8") as f:
        return f.read()

def load_top_jobs(limit: int = 5) -> list[dict]:
    with open(JOBS_PATH, encoding="utf-8") as f:
        jobs = json.load(f)
    # Filter senior/relevant roles and explicitly exclude non-IT domains
    senior = []
    for j in jobs:
        title = j["title"].lower()
        is_senior = any(w in title for w in SENIOR_KEYWORDS)
        is_excluded = any(w in title for w in EXCLUDE_KEYWORDS)
        if is_senior and not is_excluded:
            senior.append(j)
    return senior[:limit]

async def score_job(job: dict, profile: str) -> dict:
    print(f"\n{'='*60}")
    print(f"  ANALYSING: {job['title']}")
    print(f"  COMPANY  : {job['company'].strip().split(chr(10))[0]}")
    print(f"  LOCATION : {job['location'].strip().split(chr(10))[0]}")
    print(f"{'='*60}")

    # Step 1: Use JD title+company as the JD text (no full JD available from scrape)
    jd_text = f"""
    Role: {job['title']}
    Company: {job['company']}
    Location: {job['location']}
    Source: LinkedIn GCC Jobs
    """

    print("  [1/2] Running JD Analysis...")
    jd_analysis = await jd_analyzer.analyze(jd_text)
    print(f"  JD Analysis: {jd_analysis[:200]}...")

    print("  [2/2] Running ATS Match Scoring...")
    ats_result = await ats_scorer.score_match(jd_analysis, profile)
    print(f"\n  ATS Result:\n{ats_result[:600]}...")

    return {
        "job": job,
        "jd_analysis": jd_analysis,
        "ats_score": ats_result
    }

async def main():
    print("\n==============================================")
    print("  GCC AI Career OS -- ATS Match Scoring")
    print("==============================================\n")

    profile = load_profile()
    jobs = load_top_jobs(limit=20)

    print(f"[INFO] Profile loaded: {uc.user_config.profile.name}")
    print(f"[INFO] Scoring top {len(jobs)} relevant jobs from discovery scan\n")

    results = []
    for job in jobs:
        result = await score_job(job, profile)
        results.append(result)

    # Save results
    out_file = "ats_results.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\n[SAVED] ATS results saved to: {out_file}")

if __name__ == "__main__":
    asyncio.run(main())
