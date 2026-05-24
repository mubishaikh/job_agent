"""
local_ats_scorer.py
-------------------
Offline, rule-based ATS scorer. No Gemini or Ollama required.
Scores Mubasshir's profile against discovered jobs using keyword
matching, experience signals, and GCC market fit heuristics.
"""
import json
import sys
import os
from dataclasses import dataclass, field

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app.core.user_config as uc

PROFILE_PATH = uc.get_absolute_path(uc.user_config.profile.master_profile_path)
JOBS_PATH    = "discovered_jobs.json"

# ── Scoring Signal Maps ────────────────────────────────────────────────────

BFSI_SIGNALS = uc.user_config.ats_preferences.bfsi_signals

PMO_SIGNALS = uc.user_config.ats_preferences.pmo_signals

TRANSFORMATION_SIGNALS = uc.user_config.ats_preferences.transformation_signals

SENIORITY_SIGNALS = {
    "director": 30, "head of": 28, "vp ": 30, "vice president": 30,
    "senior manager": 22, "senior lead": 20, "principal": 22,
    "lead": 15, "manager": 15, "consultant": 10
}

GCC_SIGNALS = uc.user_config.ats_preferences.gcc_signals

CANDIDATE_SKILLS = uc.user_config.ats_preferences.skills
CANDIDATE_NAME = uc.user_config.profile.name

@dataclass
class ATSResult:
    job_title: str
    company: str
    location: str
    url: str
    ats_score: int = 0
    bfsi_score: int = 0
    pmo_score: int = 0
    transformation_score: int = 0
    seniority_score: int = 0
    gcc_score: int = 0
    keyword_hits: list = field(default_factory=list)
    strengths: list = field(default_factory=list)
    gaps: list = field(default_factory=list)
    recommendation: str = ""

    def to_dict(self):
        return self.__dict__


def score_job(job: dict, profile_text: str) -> ATSResult:
    title = job.get("title", "").lower()
    company = job.get("company", "").lower()
    location = job.get("location", "").lower()
    combined_jd = f"{title} {company} {location}"
    profile_lower = profile_text.lower()

    result = ATSResult(
        job_title=job.get("title", ""),
        company=job.get("company", "").strip().split("\n")[0],
        location=job.get("location", "").strip().split("\n")[0],
        url=job.get("url", "")
    )

    # ── BFSI Score (max 25) ───────────────────────────────────────────────
    bfsi_hits = [s for s in BFSI_SIGNALS if s in combined_jd]
    result.bfsi_score = min(25, len(bfsi_hits) * 8)
    if bfsi_hits:
        result.keyword_hits.extend(bfsi_hits)

    # ── PMO/Program Score (max 25) ────────────────────────────────────────
    pmo_hits = [s for s in PMO_SIGNALS if s in combined_jd]
    result.pmo_score = min(25, len(pmo_hits) * 8)
    if pmo_hits:
        result.keyword_hits.extend(pmo_hits)

    # ── Transformation Score (max 20) ─────────────────────────────────────
    transform_hits = [s for s in TRANSFORMATION_SIGNALS if s in combined_jd]
    result.transformation_score = min(20, len(transform_hits) * 7)
    if transform_hits:
        result.keyword_hits.extend(transform_hits)

    # ── Seniority Match Score (max 15) ────────────────────────────────────
    for signal, pts in SENIORITY_SIGNALS.items():
        if signal in title:
            result.seniority_score = min(15, pts)
            break

    # ── GCC Market Fit (max 15) ───────────────────────────────────────────
    gcc_hits = [s for s in GCC_SIGNALS if s in combined_jd]
    result.gcc_score = min(15, len(gcc_hits) * 5)

    # ── Composite ATS Score ───────────────────────────────────────────────
    raw = (
        result.bfsi_score +
        result.pmo_score +
        result.transformation_score +
        result.seniority_score +
        result.gcc_score
    )
    result.ats_score = min(100, raw)

    # ── Strengths ─────────────────────────────────────────────────────────
    if result.pmo_score > 0:
        result.strengths.append("Strong PMO/Program Management alignment — direct title match")
    if result.bfsi_score > 0:
        result.strengths.append("BFSI domain expertise matches role context")
    if result.transformation_score > 0:
        result.strengths.append("Digital/Technology Transformation experience is highly relevant")
    if result.gcc_score > 0:
        result.strengths.append("GCC location preference aligns — open to UAE/KSA/Qatar")
    if "pwc" in profile_lower:
        result.strengths.append("PwC consulting brand adds credibility for senior roles")
    if "pgmp" in profile_lower:
        result.strengths.append("PgMP certification is rare and highly valued for program roles")
    if "15" in profile_lower:
        result.strengths.append("15+ years experience meets senior role requirements")
    if result.bfsi_score > 0 and "regulatory" in profile_lower:
        result.strengths.append("Regulatory delivery experience (ReBIT/RBI) is a differentiator")

    # ── Gaps ──────────────────────────────────────────────────────────────
    if result.bfsi_score == 0:
        result.gaps.append("Role may not be BFSI-specific — profile BFSI focus may be over-specialised")
    if result.seniority_score < 15:
        result.gaps.append(f"Title seniority level may be lower than {CANDIDATE_NAME}'s target band")
    if "salesforce" in combined_jd and "salesforce" not in profile_lower:
        result.gaps.append("Salesforce delivery experience not highlighted in profile")
    if "sap" in combined_jd and "sap" not in profile_lower:
        result.gaps.append("SAP delivery background not mentioned — could be a gap")
    if result.gcc_score == 0:
        result.gaps.append("No explicit GCC location signal — confirm role is UAE/GCC-based")

    # ── Recommendation ────────────────────────────────────────────────────
    if result.ats_score >= 70:
        result.recommendation = "STRONG FIT — Prioritize. Tailor resume to highlight BFSI governance and program scale."
    elif result.ats_score >= 50:
        result.recommendation = "GOOD FIT — Worth applying. Position AI-enabled delivery and multi-vendor governance."
    elif result.ats_score >= 30:
        result.recommendation = "PARTIAL FIT — Apply selectively. Reframe profile around transferable skills."
    else:
        result.recommendation = "LOW FIT — Skip or apply only if pipeline is thin."

    result.keyword_hits = list(set(result.keyword_hits))
    return result


def main():
    print("\n==============================================")
    print("  GCC AI Career OS -- Local ATS Scorer")
    print(f"  Candidate: {CANDIDATE_NAME}")
    print("==============================================\n")

    with open(PROFILE_PATH, encoding="utf-8") as f:
        profile = f.read()

    with open(JOBS_PATH, encoding="utf-8") as f:
        jobs = json.load(f)

    SENIOR_FILTER = uc.user_config.ats_preferences.senior_keywords
    EXCLUDE = uc.user_config.ats_preferences.exclude_keywords

    relevant = [
        j for j in jobs
        if any(w in j["title"].lower() for w in SENIOR_FILTER)
        and not any(e in j["title"].lower() for e in EXCLUDE)
    ]

    print(f"[INFO] Scoring {len(relevant)} relevant roles...\n")

    results = [score_job(j, profile) for j in relevant]
    results.sort(key=lambda r: r.ats_score, reverse=True)

    print(f"{'RANK':<5} {'SCORE':<7} {'TITLE':<42} {'COMPANY':<30} {'RECOMMENDATION'}")
    print("-" * 130)
    for i, r in enumerate(results, 1):
        company = r.company[:28]
        title = r.job_title[:40]
        print(f"  {i:<4} {r.ats_score}%    {title:<42} {company:<30} {r.recommendation.split('—')[0].strip()}")

    print("\n=== TOP 5 DETAILED RESULTS ===")
    for r in results[:5]:
        print(f"\n{'─'*60}")
        print(f"  {r.job_title}")
        print(f"  {r.company} | {r.location}")
        print(f"  ATS Score: {r.ats_score}% | {r.recommendation}")
        print(f"  Strengths: {', '.join(r.strengths[:3]) if r.strengths else 'N/A'}")
        print(f"  Gaps:      {', '.join(r.gaps[:2]) if r.gaps else 'None identified'}")
        print(f"  URL: {r.url[:80]}")

    out = [r.to_dict() for r in results]
    with open("ats_scored_results.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    print(f"\n[SAVED] Full results -> ats_scored_results.json")
    print(f"[INFO]  {len([r for r in results if r.ats_score >= 70])} STRONG FIT roles found")
    print(f"[INFO]  {len([r for r in results if 50 <= r.ats_score < 70])} GOOD FIT roles found")


if __name__ == "__main__":
    main()
