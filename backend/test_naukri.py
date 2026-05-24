import asyncio
from app.agents.job_discovery import job_discovery_agent

async def test():
    jobs = await job_discovery_agent.scrape_naukri("Program Manager", "UAE")
    for j in jobs:
        print(j)
    print(f"Total jobs: {len(jobs)}")

if __name__ == "__main__":
    asyncio.run(test())
