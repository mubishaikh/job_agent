from app.utils.llm_router import llm_router

class ResumeTailoringAgent:
    async def tailor_resume(self, original_resume: str, jd_analysis_json: str) -> str:
        prompt = f"""
        Tailor the following resume to better match the job description.
        Preserve the executive tone, inject measurable metrics, use strong action verbs.
        Maintain truthful positioning.
        Output MUST be valid LaTeX code using a modern, professional, executive template suitable for GCC.
        Do NOT wrap the output in markdown code blocks, just return raw LaTeX text.

        Original Resume: {original_resume}
        JD Analysis: {jd_analysis_json}
        """
        return await llm_router.route_task('complex_reasoning', prompt)

resume_tailor = ResumeTailoringAgent()
