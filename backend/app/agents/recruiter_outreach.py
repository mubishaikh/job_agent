from app.utils.llm_router import llm_router

class RecruiterOutreachAgent:
    async def generate_outreach(self, job_title: str, company: str, recruiter_name: str, platform: str = "LinkedIn") -> str:
        prompt = f"""
        Generate a highly professional, concise, executive-level outreach message to a recruiter.
        
        Details:
        - Target Role: {job_title}
        - Company: {company}
        - Recruiter Name: {recruiter_name}
        - Platform: {platform}
        
        The candidate is a Senior Program Manager with 15+ years experience in BFSI transformation and PMO governance in the GCC region.
        The tone should be confident but concise. Focus on value proposition and transformation leadership.

        Output ONLY the message text.
        """
        # Complex positioning -> Gemini
        return await llm_router.route_task('complex_reasoning', prompt)

recruiter_outreach_agent = RecruiterOutreachAgent()
