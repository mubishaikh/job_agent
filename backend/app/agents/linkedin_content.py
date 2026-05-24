from app.utils.llm_router import llm_router

class LinkedInContentAgent:
    async def generate_post(self, topic: str, tone: str = "executive") -> str:
        prompt = f"""
        Generate a LinkedIn thought leadership post for a Senior Program Manager targeting the GCC region.
        
        Topic: {topic}
        Tone: {tone}
        
        The content should focus on BFSI modernization, AI + PMO synergies, and transformation leadership.
        Include appropriate spacing and 3-5 relevant hashtags.
        """
        return await llm_router.route_task('complex_reasoning', prompt)

linkedin_content_agent = LinkedInContentAgent()
