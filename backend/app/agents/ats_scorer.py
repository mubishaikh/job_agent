from app.utils.llm_router import llm_router

class ATSMatchScoringAgent:
    async def score_match(self, jd_analysis_json: str, user_profile_json: str) -> str:
        prompt = f"""
        Compare the Job Description requirements with the User Profile.
        Compute an ATS match score (0-100%).
        Evaluate:
        - Leadership fit
        - BFSI alignment
        - GCC suitability
        - Salary alignment

        Generate strengths, gaps, and recommendations.

        JD Analysis: {jd_analysis_json}
        User Profile: {user_profile_json}

        Output a detailed analysis in JSON format including the score and text sections.
        """
        return await llm_router.route_task('complex_reasoning', prompt)

ats_scorer = ATSMatchScoringAgent()
