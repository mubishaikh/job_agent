from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
from app.agents.job_discovery import job_discovery_agent
import app.core.user_config as uc
import json
import asyncio
import os

router = APIRouter(prefix="/jobs", tags=["Job Discovery"])

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class ScanRequest(BaseModel):
    keywords: Optional[list[str]] = None
    locations: Optional[list[str]] = None
    portals: Optional[list[str]] = None  # e.g. ["LinkedIn", "Naukrigulf", "Naukri"]

class ApplyRequest(BaseModel):
    job_url: str = ""
    resume_pdf_path: Optional[str] = None  # Defaults to user_config pdf path
    min_score: Optional[int] = 80          # For batch endpoint only

class OutreachRequest(BaseModel):
    job_title: str
    company: str
    recruiter_name: str
    platform: Optional[str] = "LinkedIn"

@router.post("/scan/stream")
async def scan_jobs_stream(req: ScanRequest):
    """
    Start the Job Discovery Agent and stream results as Server-Sent Events.
    Portals are selected from the request body.
    """
    async def event_stream():
        async for chunk in job_discovery_agent.run(
            keywords=req.keywords,
            locations=req.locations,
            portals=req.portals,
        ):
            yield f"data: {chunk}\n\n"
            await asyncio.sleep(0)

    return StreamingResponse(event_stream(), media_type="text/event-stream")

@router.get("/log")
async def get_scan_log():
    """Return the current agent status log."""
    return {"log": job_discovery_agent.get_status_log()}

@router.get("/discovered")
async def get_discovered_jobs():
    """Return the contents of discovered_jobs.json."""
    path = os.path.join(BACKEND_DIR, "discovered_jobs.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            return {"error": f"Failed to parse discovered jobs: {e}"}
    return []

@router.get("/ats-results")
async def get_ats_results():
    """Return the contents of ats_results.json."""
    path = os.path.join(BACKEND_DIR, "ats_results.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            return {"error": f"Failed to parse ATS results: {e}"}
    return []

@router.get("/resume")
async def get_tailored_resume():
    """Return the contents of the configured default resume tex file."""
    path = uc.get_absolute_path(uc.user_config.profile.default_resume_tex)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return {"content": f.read()}
        except Exception as e:
            return {"error": f"Failed to read resume file: {e}"}
    return {"content": ""}

@router.get("/cover-letter")
async def get_tailored_cover_letter():
    """Return the contents of the configured default cover letter."""
    path = uc.get_absolute_path(uc.user_config.profile.default_cover_letter_txt)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return {"content": f.read()}
        except Exception as e:
            return {"error": f"Failed to read cover letter: {e}"}
    return {"content": ""}

@router.post("/outreach")
async def generate_recruiter_outreach(req: OutreachRequest):
    """
    Generate customized recruiter outreach using the Recruiter Outreach Agent.
    """
    from app.agents.recruiter_outreach import recruiter_outreach_agent
    try:
        msg = await recruiter_outreach_agent.generate_outreach(
            job_title=req.job_title,
            company=req.company,
            recruiter_name=req.recruiter_name,
            platform=req.platform
        )
        return {"message": msg}
    except Exception as e:
        return {"error": f"Failed to generate outreach: {str(e)}"}

@router.post("/score")
async def run_ats_scoring_endpoint():
    """
    Run ATS Match Scoring on the latest discovered jobs.
    """
    PROFILE_PATH = uc.get_absolute_path(uc.user_config.profile.master_profile_path)
    JOBS_PATH = os.path.join(BACKEND_DIR, "discovered_jobs.json")
    OUT_PATH = os.path.join(BACKEND_DIR, "ats_results.json")
    
    if not os.path.exists(JOBS_PATH):
        return {"error": "No discovered jobs cache found. Please run a job scan first."}
        
    try:
        with open(PROFILE_PATH, "r", encoding="utf-8") as f:
            profile = f.read()
            
        with open(JOBS_PATH, "r", encoding="utf-8") as f:
            jobs = json.load(f)
    except Exception as e:
        return {"error": f"Failed to load profile or jobs: {e}"}

    SENIOR_KEYWORDS = uc.user_config.ats_preferences.senior_keywords
    EXCLUDE_KEYWORDS = uc.user_config.ats_preferences.exclude_keywords
    
    # Filter senior roles and exclude non-IT domains (exactly like run_ats_scoring.py)
    target_jobs = []
    for j in jobs:
        title = j.get("title", "").lower()
        is_senior = any(w in title for w in SENIOR_KEYWORDS)
        is_excluded = any(w in title for w in EXCLUDE_KEYWORDS)
        if is_senior and not is_excluded:
            target_jobs.append(j)
            
    # Process top 20 relevant jobs
    target_jobs = target_jobs[:20]
    
    if not target_jobs:
        return {
            "status": "complete",
            "message": "No new relevant senior IT roles found to score.",
            "total": len(jobs),
            "scored": 0,
            "failed": 0
        }

    from app.agents.jd_analyzer import jd_analyzer
    from app.agents.ats_scorer import ats_scorer

    results = []
    failed_count = 0
    for job in target_jobs:
        jd_text = f"""
        Role: {job.get('title')}
        Company: {job.get('company')}
        Location: {job.get('location')}
        Source: {job.get('source')}
        """
        try:
            jd_analysis = await jd_analyzer.analyze(jd_text)
            ats_result = await ats_scorer.score_match(jd_analysis, profile)
            results.append({
                "job": job,
                "jd_analysis": jd_analysis,
                "ats_score": ats_result
            })
        except Exception as e:
            print(f"Error scoring {job.get('title')}: {e}")
            failed_count += 1

    if results:
        try:
            with open(OUT_PATH, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
        except Exception as e:
            return {"error": f"Failed to save scoring results: {e}"}

    return {
        "status": "complete",
        "message": f"Successfully scored {len(results)} jobs.",
        "total": len(target_jobs),
        "scored": len(results),
        "failed": failed_count
    }


@router.post("/apply/naukrigulf")
async def apply_naukrigulf_single(req: ApplyRequest):
    """
    Open a single Naukrigulf job URL in a visible browser and attempt to apply.
    The browser window stays open so you can review and submit manually.
    """
    from app.agents.naukrigulf_applier import naukrigulf_applier

    default_pdf = uc.get_absolute_path(uc.user_config.profile.default_resume_pdf)
    resume_path = req.resume_pdf_path or default_pdf

    if not os.path.exists(resume_path):
        # Create a placeholder if the real PDF doesn't exist yet
        os.makedirs(os.path.dirname(resume_path), exist_ok=True)
        with open(resume_path, "wb") as f:
            f.write(b"%PDF-1.4 placeholder")

    try:
        # Run in executor so FastAPI stays non-blocking
        loop = asyncio.get_event_loop()
        status = await loop.run_in_executor(
            None,
            lambda: asyncio.run(naukrigulf_applier.apply_to_job(req.job_url, resume_path))
        )
        return {"status": status, "job_url": req.job_url}
    except Exception as e:
        return {"error": str(e), "job_url": req.job_url}


@router.post("/apply/naukrigulf/batch")
async def apply_naukrigulf_batch(req: ApplyRequest = None):
    """
    Load all Naukrigulf jobs from ats_results.json that meet the minimum
    ATS score threshold and apply to them sequentially.
    Returns a summary of application statuses.
    """
    from app.agents.naukrigulf_applier import naukrigulf_applier

    min_score = (req.min_score if req else None) or 80
    default_pdf = uc.get_absolute_path(uc.user_config.profile.default_resume_pdf)
    resume_path = (req.resume_pdf_path if req else None) or default_pdf

    ATS_PATH = os.path.join(BACKEND_DIR, "ats_results.json")
    if not os.path.exists(ATS_PATH):
        return {"error": "ats_results.json not found. Run ATS scoring first."}

    with open(ATS_PATH, "r", encoding="utf-8") as f:
        ats_data = json.load(f)

    def _parse_score(s):
        try:
            return int(str(s).replace("%", "").strip().split(".")[0])
        except Exception:
            return 0

    jobs = []
    for entry in ats_data:
        job = entry.get("job", {})
        if not job or job.get("source", "").lower() != "naukrigulf":
            continue
        raw = entry.get("ats_score", "{}")
        try:
            parsed = json.loads(raw) if isinstance(raw, str) else raw
            score = _parse_score(parsed.get("ats_match_score") or parsed.get("match_score") or 0)
        except Exception:
            score = 0
        if score >= min_score:
            job["_ats_score"] = f"{score}%"
            jobs.append(job)

    if not jobs:
        return {
            "status": "no_jobs",
            "message": f"No Naukrigulf jobs with ATS score >= {min_score}% found."
        }

    try:
        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(
            None,
            lambda: asyncio.run(
                naukrigulf_applier.apply_batch(jobs, resume_path)
            )
        )
        summary = {}
        for r in results:
            st = r.get("status", "UNKNOWN")
            summary[st] = summary.get(st, 0) + 1
        return {
            "status": "complete",
            "total": len(results),
            "summary": summary,
            "results": results
        }
    except Exception as e:
        return {"error": str(e)}


@router.post("/apply/naukri")
async def apply_naukri_single(req: ApplyRequest):
    """
    Open a single Naukri.com job URL in a visible browser and attempt to apply.
    The browser stays open for manual review and submission.
    """
    from app.agents.naukri_applier import naukri_applier

    default_pdf = uc.get_absolute_path(uc.user_config.profile.default_resume_pdf)
    resume_path = req.resume_pdf_path or default_pdf

    if not os.path.exists(resume_path):
        os.makedirs(os.path.dirname(resume_path), exist_ok=True)
        with open(resume_path, "wb") as f:
            f.write(b"%PDF-1.4 placeholder")

    try:
        loop = asyncio.get_event_loop()
        status = await loop.run_in_executor(
            None,
            lambda: asyncio.run(naukri_applier.apply_to_job(req.job_url, resume_path))
        )
        return {"status": status, "job_url": req.job_url}
    except Exception as e:
        return {"error": str(e), "job_url": req.job_url}


@router.post("/apply/naukri/batch")
async def apply_naukri_batch(req: ApplyRequest = None):
    """
    Apply to all Naukri.com jobs in ats_results.json that meet the minimum ATS score.
    """
    from app.agents.naukri_applier import naukri_applier

    min_score = (req.min_score if req else None) or 80
    default_pdf = uc.get_absolute_path(uc.user_config.profile.default_resume_pdf)
    resume_path = (req.resume_pdf_path if req else None) or default_pdf

    ATS_PATH = os.path.join(BACKEND_DIR, "ats_results.json")
    if not os.path.exists(ATS_PATH):
        return {"error": "ats_results.json not found. Run ATS scoring first."}

    with open(ATS_PATH, "r", encoding="utf-8") as f:
        ats_data = json.load(f)

    def _parse_score(s):
        try:
            return int(str(s).replace("%", "").strip().split(".")[0])
        except Exception:
            return 0

    jobs = []
    for entry in ats_data:
        job = entry.get("job", {})
        if not job or job.get("source", "").lower() != "naukri":
            continue
        raw = entry.get("ats_score", "{}")
        try:
            parsed = json.loads(raw) if isinstance(raw, str) else raw
            score = _parse_score(parsed.get("ats_match_score") or parsed.get("match_score") or 0)
        except Exception:
            score = 0
        if score >= min_score:
            job["_ats_score"] = f"{score}%"
            jobs.append(job)

    if not jobs:
        return {
            "status": "no_jobs",
            "message": f"No Naukri jobs with ATS score >= {min_score}% found."
        }

    try:
        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(
            None,
            lambda: asyncio.run(naukri_applier.apply_batch(jobs, resume_path))
        )
        summary = {}
        for r in results:
            st = r.get("status", "UNKNOWN")
            summary[st] = summary.get(st, 0) + 1
        return {
            "status": "complete",
            "total": len(results),
            "summary": summary,
            "results": results
        }
    except Exception as e:
        return {"error": str(e)}
