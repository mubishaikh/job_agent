from app.utils.llm_router import llm_router

class JDAnalysisAgent:
    async def analyze(self, job_description: str) -> str:
        prompt = f"""
        Extract the following structured information from the job description:
        - Required skills
        - Certifications
        - Role seniority
        - Governance expectations
        - Transformation keywords
        - GCC-specific terminology

        Job Description:
        {job_description}

        Output as valid JSON.
        """
        return await llm_router.route_task('parsing', prompt)

jd_analyzer = JDAnalysisAgent()
