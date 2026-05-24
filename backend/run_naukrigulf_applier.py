"""
run_naukrigulf_applier.py
=========================
Standalone runner for the NaukriGulf Applier Agent.

Usage
-----
Run from the backend/ directory:

    py run_naukrigulf_applier.py

The script:
  1. Loads ats_results.json (or discovered_jobs.json as fallback)
  2. Filters for Naukrigulf jobs only
  3. Optionally filters for high ATS match scores (>= MIN_SCORE_THRESHOLD)
  4. Opens each job in a persistent Chrome window (login session is kept)
  5. Clicks Apply, handles the form, uploads your PDF resume
  6. Pauses before Submit so you can review each application

Configuration (edit the constants below to customise):
  - RESUME_PDF_PATH    : Path to your PDF resume
  - MIN_SCORE_THRESHOLD: Minimum ATS match % to auto-apply (default 80)
  - MAX_APPLICATIONS   : Max number of jobs to apply to in one run (default 10)
  - SOURCE_FILTER      : Set to "Naukrigulf" to apply only from that portal
  - DELAY_BETWEEN_APPS : Seconds to wait between applications (anti-bot courtesy)
"""

import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

# ── Make sure the backend package is importable ──────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.agents.naukrigulf_applier import naukrigulf_applier
import app.core.user_config as uc

# ── Configuration ─────────────────────────────────────────────────────────────
BACKEND_DIR       = os.path.dirname(os.path.abspath(__file__))

# Paths
RESUME_PDF_PATH   = uc.get_absolute_path(uc.user_config.profile.default_resume_pdf)
PROFILE_PATH      = uc.get_absolute_path(uc.user_config.profile.master_profile_path)

# Job source files (primary then fallback)
ATS_RESULTS_PATH  = os.path.join(BACKEND_DIR, "ats_results.json")
JOBS_FALLBACK_PATH = os.path.join(BACKEND_DIR, "discovered_jobs.json")

# Filtering
SOURCE_FILTER          = "Naukrigulf"   # Only apply to jobs from this source
MIN_SCORE_THRESHOLD    = 80             # Minimum ATS match score % to apply
MAX_APPLICATIONS       = 10            # Max jobs to attempt in a single run
DELAY_BETWEEN_APPS     = 8             # Seconds between applications


def _create_dummy_pdf(path: str) -> None:
    """Create a placeholder PDF if no real PDF exists."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"%PDF-1.4 1 0 obj << /Type /Catalog >> endobj\n")
    print(f"[WARN] Created placeholder PDF at {path}. Replace with your real resume PDF!")


def _parse_score(score_str: str) -> int:
    """Extract integer from strings like '88%' or '88'."""
    try:
        return int(str(score_str).replace("%", "").strip().split(".")[0])
    except (ValueError, AttributeError):
        return 0


def _load_jobs() -> list[dict]:
    """
    Load jobs for application.
    Primary source: ats_results.json (scored)
    Fallback: discovered_jobs.json (unscored — score filter is skipped)
    Returns a flat list of job dicts ready for the applier.
    """
    # ── ATS results (preferred — already scored) ──────────────────────────
    if os.path.exists(ATS_RESULTS_PATH):
        with open(ATS_RESULTS_PATH, "r", encoding="utf-8") as f:
            ats_data = json.load(f)

        if isinstance(ats_data, list) and ats_data:
            jobs = []
            for entry in ats_data:
                job = entry.get("job", {})
                if not job:
                    continue

                # Source filter
                if SOURCE_FILTER and job.get("source", "").lower() != SOURCE_FILTER.lower():
                    continue

                # ATS score filter
                raw_score = entry.get("ats_score", "")
                if isinstance(raw_score, str):
                    # ats_score is usually a JSON string from the LLM
                    try:
                        parsed = json.loads(raw_score)
                        score_val = (
                            parsed.get("ats_match_score")
                            or parsed.get("match_score")
                            or "0"
                        )
                    except Exception:
                        score_val = raw_score
                elif isinstance(raw_score, dict):
                    score_val = (
                        raw_score.get("ats_match_score")
                        or raw_score.get("match_score")
                        or "0"
                    )
                else:
                    score_val = "0"

                score = _parse_score(str(score_val))
                if score < MIN_SCORE_THRESHOLD:
                    print(f"[SKIP] {job.get('title')} @ {job.get('company')} — score {score}% < {MIN_SCORE_THRESHOLD}%")
                    continue

                job["_ats_score"] = f"{score}%"
                jobs.append(job)

            if jobs:
                print(f"[LOAD] {len(jobs)} Naukrigulf jobs from ats_results.json (≥{MIN_SCORE_THRESHOLD}% match)")
                return jobs[:MAX_APPLICATIONS]

    # ── Fallback: discovered_jobs.json (no score filter) ─────────────────
    if os.path.exists(JOBS_FALLBACK_PATH):
        with open(JOBS_FALLBACK_PATH, "r", encoding="utf-8") as f:
            discovered = json.load(f)

        jobs = [
            j for j in discovered
            if isinstance(j, dict)
            and j.get("url")
            and (not SOURCE_FILTER or j.get("source", "").lower() == SOURCE_FILTER.lower())
        ]
        print(f"[LOAD] {len(jobs)} Naukrigulf jobs from discovered_jobs.json (no score filter)")
        return jobs[:MAX_APPLICATIONS]

    return []


async def main() -> None:
    print("\n" + "=" * 60)
    print("   GCC AI Career OS — NaukriGulf Auto Applier")
    print("=" * 60 + "\n")

    # ── Resume PDF ───────────────────────────────────────────────────────
    if not os.path.exists(RESUME_PDF_PATH):
        print(f"[WARN] PDF resume not found at: {RESUME_PDF_PATH}")
        _create_dummy_pdf(RESUME_PDF_PATH)
    else:
        print(f"[RESUME] Using: {RESUME_PDF_PATH}")

    # ── Candidate profile ────────────────────────────────────────────────
    profile_text = ""
    if os.path.exists(PROFILE_PATH):
        with open(PROFILE_PATH, "r", encoding="utf-8") as f:
            profile_text = f.read()
        print(f"[PROFILE] Loaded: {PROFILE_PATH} ({len(profile_text)} chars)")

    # ── Load jobs ────────────────────────────────────────────────────────
    jobs = _load_jobs()
    if not jobs:
        print("\n[WARN] No Naukrigulf jobs found to apply to.")
        print("       Run the Job Discovery scan first, then re-run this script.")
        return

    print(f"\n[QUEUE] {len(jobs)} job(s) queued for application:\n")
    for i, j in enumerate(jobs, 1):
        score_tag = f" — ATS {j.get('_ats_score', 'N/A')}" if j.get("_ats_score") else ""
        print(f"  {i:>2}. {j.get('title', 'Unknown')} @ {j.get('company', 'Unknown')}{score_tag}")
        print(f"       {j.get('url', '')}")
    print()

    # ── Apply ────────────────────────────────────────────────────────────
    results = await naukrigulf_applier.apply_batch(
        jobs=jobs,
        resume_pdf_path=RESUME_PDF_PATH,
        profile_text=profile_text,
        delay_between_seconds=DELAY_BETWEEN_APPS,
    )

    # ── Summary ──────────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  APPLICATION SUMMARY")
    print("=" * 60)

    status_counts: dict[str, int] = {}
    for r in results:
        st = r.get("status", "UNKNOWN")
        status_counts[st] = status_counts.get(st, 0) + 1
        job = r.get("job", {})
        print(f"  [{st:30s}] {job.get('title', '')[:35]} @ {job.get('company', '')[:25]}")

    print("\n  Totals:")
    for st, cnt in sorted(status_counts.items()):
        print(f"    {st}: {cnt}")

    # ── Save results ─────────────────────────────────────────────────────
    out_path = os.path.join(BACKEND_DIR, "naukrigulf_application_log.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n[SAVED] Application log → {out_path}")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
