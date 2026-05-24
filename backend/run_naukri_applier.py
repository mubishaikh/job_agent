"""
run_naukri_applier.py
=====================
Standalone runner for the Naukri.com Applier Agent.

Usage
-----
Run from the backend/ directory:

    py run_naukri_applier.py

What it does:
  1. Loads ats_results.json (scored) or discovered_jobs.json (fallback)
  2. Filters for Naukri.com jobs only (source == "Naukri")
  3. Applies ATS score threshold filter (default ≥ 80%)
  4. Opens a persistent Chrome window and applies sequentially
  5. Pauses before Submit for manual review
  6. Saves a full log to naukri_application_log.json

Configuration (edit constants below):
  RESUME_PDF_PATH      : Path to your PDF resume
  MIN_SCORE_THRESHOLD  : Minimum ATS match % (default 80)
  MAX_APPLICATIONS     : Max jobs to attempt per run (default 10)
  DELAY_BETWEEN_APPS   : Seconds between applications (default 8)
"""

import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.agents.naukri_applier import naukri_applier
import app.core.user_config as uc

# ── Configuration ──────────────────────────────────────────────────────────
BACKEND_DIR          = os.path.dirname(os.path.abspath(__file__))
RESUME_PDF_PATH      = uc.get_absolute_path(uc.user_config.profile.default_resume_pdf)
PROFILE_PATH         = uc.get_absolute_path(uc.user_config.profile.master_profile_path)
ATS_RESULTS_PATH     = os.path.join(BACKEND_DIR, "ats_results.json")
JOBS_FALLBACK_PATH   = os.path.join(BACKEND_DIR, "discovered_jobs.json")

SOURCE_FILTER        = "Naukri"   # Must match the 'source' field in job dicts
MIN_SCORE_THRESHOLD  = 80         # Minimum ATS % to include job
MAX_APPLICATIONS     = 10         # Max per session
DELAY_BETWEEN_APPS   = 8          # Seconds between applications


def _create_dummy_pdf(path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"%PDF-1.4 1 0 obj << /Type /Catalog >> endobj\n")
    print(f"[WARN] Placeholder PDF created at {path}. Replace with your real resume!")


def _parse_score(score_str) -> int:
    try:
        return int(str(score_str).replace("%", "").strip().split(".")[0])
    except Exception:
        return 0


def _load_jobs() -> list[dict]:
    # ── ATS results (preferred) ──────────────────────────────────────────
    if os.path.exists(ATS_RESULTS_PATH):
        with open(ATS_RESULTS_PATH, "r", encoding="utf-8") as f:
            ats_data = json.load(f)

        if isinstance(ats_data, list) and ats_data:
            jobs = []
            for entry in ats_data:
                job = entry.get("job", {})
                if not job:
                    continue
                if SOURCE_FILTER and job.get("source", "").lower() != SOURCE_FILTER.lower():
                    continue

                raw = entry.get("ats_score", "")
                try:
                    parsed = json.loads(raw) if isinstance(raw, str) else raw
                    score_val = (
                        parsed.get("ats_match_score")
                        or parsed.get("match_score")
                        or "0"
                    )
                except Exception:
                    score_val = raw

                score = _parse_score(str(score_val))
                if score < MIN_SCORE_THRESHOLD:
                    print(f"[SKIP] {job.get('title')} @ {job.get('company')} — {score}% < {MIN_SCORE_THRESHOLD}%")
                    continue

                job["_ats_score"] = f"{score}%"
                jobs.append(job)

            if jobs:
                print(f"[LOAD] {len(jobs)} Naukri job(s) from ats_results.json (≥{MIN_SCORE_THRESHOLD}% match)")
                return jobs[:MAX_APPLICATIONS]

    # ── Fallback: discovered_jobs.json ───────────────────────────────────
    if os.path.exists(JOBS_FALLBACK_PATH):
        with open(JOBS_FALLBACK_PATH, "r", encoding="utf-8") as f:
            discovered = json.load(f)

        jobs = [
            j for j in discovered
            if isinstance(j, dict)
            and j.get("url")
            and (not SOURCE_FILTER or j.get("source", "").lower() == SOURCE_FILTER.lower())
        ]
        print(f"[LOAD] {len(jobs)} Naukri job(s) from discovered_jobs.json (no score filter)")
        return jobs[:MAX_APPLICATIONS]

    return []


async def main() -> None:
    print("\n" + "=" * 60)
    print("   GCC AI Career OS — Naukri.com Auto Applier")
    print("=" * 60 + "\n")

    # ── Resume PDF ──────────────────────────────────────────────────────
    if not os.path.exists(RESUME_PDF_PATH):
        print(f"[WARN] PDF resume not found: {RESUME_PDF_PATH}")
        _create_dummy_pdf(RESUME_PDF_PATH)
    else:
        print(f"[RESUME] {RESUME_PDF_PATH}")

    # ── Candidate profile ────────────────────────────────────────────────
    profile_text = ""
    if os.path.exists(PROFILE_PATH):
        with open(PROFILE_PATH, "r", encoding="utf-8") as f:
            profile_text = f.read()
        print(f"[PROFILE] Loaded ({len(profile_text)} chars)")

    # ── Load jobs ────────────────────────────────────────────────────────
    jobs = _load_jobs()
    if not jobs:
        print("\n[WARN] No Naukri jobs found to apply to.")
        print("       Run Job Discovery with 'Naukri' portal selected first.")
        return

    print(f"\n[QUEUE] {len(jobs)} job(s) queued:\n")
    for i, j in enumerate(jobs, 1):
        score_tag = f" — ATS {j.get('_ats_score', 'N/A')}" if j.get("_ats_score") else ""
        print(f"  {i:>2}. {j.get('title', 'Unknown'):50s} @ {j.get('company', 'Unknown')}{score_tag}")
        print(f"       {j.get('url', '')}")
    print()

    # ── Apply ────────────────────────────────────────────────────────────
    results = await naukri_applier.apply_batch(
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
        print(f"  [{st:30s}] {job.get('title','')[:35]:35s} @ {job.get('company','')[:25]}")

    print("\n  Totals:")
    for st, cnt in sorted(status_counts.items()):
        print(f"    {st}: {cnt}")

    out_path = os.path.join(BACKEND_DIR, "naukri_application_log.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n[SAVED] Log → {out_path}")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
