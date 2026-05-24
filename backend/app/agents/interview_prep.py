from app.utils.llm_router import llm_router

class InterviewPrepAgent:
    async def generate_prep_materials(self, jd_analysis_json: str, user_profile_json: str) -> str:
        prompt = f"""
        Generate comprehensive interview preparation materials based on the Job Description and Candidate Profile.
        
        Focus areas:
        - STAR method answers for governance and PMO maturity examples.
        - Stakeholder conflict resolution examples.
        - AI-enabled transformation scenarios.
        - GCC market-specific interview nuances.
        
        JD Analysis: {jd_analysis_json}
        User Profile: {user_profile_json}
        
        Output detailed mock interview questions and suggested answers in markdown format.
        """
        return await llm_router.route_task('complex_reasoning', prompt)

interview_prep_agent = InterviewPrepAgent()
