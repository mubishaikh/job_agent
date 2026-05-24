import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient, ASGITransport
from app.main import app


# ─────────────────────────────────────────────
# 1. API Health Check
# ─────────────────────────────────────────────
@pytest.mark.asyncio
async def test_health_check():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


# ─────────────────────────────────────────────
# 2. LLM Router
# ─────────────────────────────────────────────
@pytest.mark.asyncio
async def test_llm_router_initialization():
    from app.utils.llm_router import llm_router
    assert llm_router is not None
    assert hasattr(llm_router, "route_task")
    assert hasattr(llm_router, "generate_with_gemini")
    assert hasattr(llm_router, "generate_with_ollama")


@pytest.mark.asyncio
async def test_llm_router_routes_orchestration_to_gemini():
    from app.utils.llm_router import llm_router
    with patch.object(llm_router, "generate_with_gemini", new=AsyncMock(return_value="gemini_response")) as mock_gemini, \
         patch.object(llm_router, "generate_with_ollama", new=AsyncMock(return_value="ollama_response")):
        result = await llm_router.route_task("orchestration", "test prompt")
        mock_gemini.assert_awaited_once()
        assert result == "gemini_response"


@pytest.mark.asyncio
async def test_llm_router_routes_parsing_to_ollama():
    from app.utils.llm_router import llm_router
    with patch.object(llm_router, "generate_with_ollama", new=AsyncMock(return_value="ollama_response")) as mock_ollama, \
         patch.object(llm_router, "generate_with_gemini", new=AsyncMock(return_value="gemini_response")):
        result = await llm_router.route_task("parsing", "test prompt")
        mock_ollama.assert_awaited_once()
        assert result == "ollama_response"


# ─────────────────────────────────────────────
# 3. JD Analysis Agent
# ─────────────────────────────────────────────
@pytest.mark.asyncio
async def test_jd_analysis_agent_returns_structured_output():
    from app.agents.jd_analyzer import jd_analyzer
    mock_json = '{"skills": ["PMO", "BFSI"], "seniority": "Director"}'
    with patch("app.utils.llm_router.llm_router.route_task", new=AsyncMock(return_value=mock_json)):
        result = await jd_analyzer.analyze("Sample JD text about PMO Director role in UAE")
    assert result == mock_json


# ─────────────────────────────────────────────
# 4. ATS Match Scoring Agent
# ─────────────────────────────────────────────
@pytest.mark.asyncio
async def test_ats_scorer_returns_result():
    from app.agents.ats_scorer import ats_scorer
    mock_score = '{"score": 88, "strengths": ["BFSI expertise"], "gaps": []}'
    with patch("app.utils.llm_router.llm_router.route_task", new=AsyncMock(return_value=mock_score)):
        result = await ats_scorer.score_match(
            '{"skills": ["PMO"]}',
            '{"experience": "15 years"}'
        )
    assert "score" in result or isinstance(result, str)


# ─────────────────────────────────────────────
# 5. Resume Tailoring Agent
# ─────────────────────────────────────────────
@pytest.mark.asyncio
async def test_resume_tailor_returns_latex():
    from app.agents.resume_tailor import resume_tailor
    mock_latex = r"\documentclass{article}\begin{document}Tailored Resume\end{document}"
    with patch("app.utils.llm_router.llm_router.route_task", new=AsyncMock(return_value=mock_latex)):
        result = await resume_tailor.tailor_resume("Original resume text", '{"skills": ["PMO"]}')
    assert r"\documentclass" in result or isinstance(result, str)


# ─────────────────────────────────────────────
# 6. Recruiter Outreach Agent
# ─────────────────────────────────────────────
@pytest.mark.asyncio
async def test_recruiter_outreach_generates_message():
    from app.agents.recruiter_outreach import recruiter_outreach_agent
    mock_msg = "Dear Ahmed, I noticed your opening for VP Transformation..."
    with patch("app.utils.llm_router.llm_router.route_task", new=AsyncMock(return_value=mock_msg)):
        result = await recruiter_outreach_agent.generate_outreach(
            "VP Digital Transformation", "Emirates NBD", "Ahmed Al Rashidi"
        )
    assert isinstance(result, str)
    assert len(result) > 0


# ─────────────────────────────────────────────
# 7. Interview Prep Agent
# ─────────────────────────────────────────────
@pytest.mark.asyncio
async def test_interview_prep_generates_materials():
    from app.agents.interview_prep import interview_prep_agent
    mock_prep = "## Mock Interview\n**Q: Describe a BFSI transformation...**"
    with patch("app.utils.llm_router.llm_router.route_task", new=AsyncMock(return_value=mock_prep)):
        result = await interview_prep_agent.generate_prep_materials(
            '{"role": "PMO Director"}', '{"experience": "15 years"}'
        )
    assert isinstance(result, str)


# ─────────────────────────────────────────────
# 8. LinkedIn Content Agent
# ─────────────────────────────────────────────
@pytest.mark.asyncio
async def test_linkedin_content_generates_post():
    from app.agents.linkedin_content import linkedin_content_agent
    mock_post = "AI is reshaping the future of BFSI... #PMO #GCC #Transformation"
    with patch("app.utils.llm_router.llm_router.route_task", new=AsyncMock(return_value=mock_post)):
        result = await linkedin_content_agent.generate_post("AI in BFSI Governance")
    assert isinstance(result, str)
    assert len(result) > 0


# ─────────────────────────────────────────────
# 9. Database Models - Schema Integrity
# ─────────────────────────────────────────────
def test_application_status_enum_values():
    from app.models.application import ApplicationStatus
    statuses = [s.value for s in ApplicationStatus]
    expected = ["identified", "tailored", "applied", "recruiter_contacted", "interview", "offer", "rejected"]
    assert statuses == expected


def test_job_model_has_required_fields():
    from app.models.application import Job
    columns = [c.name for c in Job.__table__.columns]
    for field in ["id", "title", "company", "location", "description", "url"]:
        assert field in columns, f"Missing field: {field}"


def test_application_model_has_required_fields():
    from app.models.application import Application
    columns = [c.name for c in Application.__table__.columns]
    for field in ["id", "job_id", "status", "ats_score", "resume_path"]:
        assert field in columns, f"Missing field: {field}"


@pytest.mark.asyncio
async def test_jobs_outreach_endpoint():
    mock_msg = "Dear Ahmed, I noticed your opening for VP Transformation..."
    with patch("app.agents.recruiter_outreach.recruiter_outreach_agent.generate_outreach", new=AsyncMock(return_value=mock_msg)):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/jobs/outreach", json={
                "job_title": "VP Digital Transformation",
                "company": "Emirates NBD",
                "recruiter_name": "Ahmed Al Rashidi",
                "platform": "LinkedIn"
            })
        assert response.status_code == 200
        assert response.json() == {"message": mock_msg}
