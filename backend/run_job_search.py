import asyncio
import json
import argparse
import sys
import os

# Fix Windows console encoding
sys.stdout.reconfigure(encoding="utf-8")

# Add the backend root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.agents.job_discovery import job_discovery_agent, DEFAULT_KEYWORDS, DEFAULT_LOCATIONS


def colour(text: str, code: str) -> str:
    return f"\033[{code}m{text}\033[0m"


async def main(keywords: list[str], locations: list[str]):
    print(colour("\n==============================================", "96"))
    print(colour("  GCC AI Career OS -- Job Discovery Agent    ", "96"))
    print(colour("==============================================\n", "96"))

    job_count = 0

    async for raw in job_discovery_agent.run(keywords=keywords, locations=locations):
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            print(raw)
            continue

        event = data.get("event", "")

        if event == "start":
            print(colour(f"[START] {data['message']}", "93"))
            print(colour(f"        Searching {data['total_keywords']} keyword(s) across Bayt & GulfTalent\n", "90"))

        elif event == "scanning":
            print(colour(f"[SCAN]  {data['message']}", "94"))

        elif event == "job_found":
            job = data["job"]
            job_count += 1
            print(colour(f"  [FOUND] [{job['source']}] {job['title']}", "92"))
            print(colour(f"          {job['company']} | {job['location']}", "90"))
            print(colour(f"          {job['url']}\n", "90"))

        elif event == "error":
            print(colour(f"  [WARN]  [{data['source']}] {data['message']}", "91"))

        elif event == "complete":
            print(colour(f"\n{'='*50}", "96"))
            print(colour(f"[DONE]  Scan Complete -- {data['total']} unique jobs found", "92"))
            print(colour(f"{'='*50}\n", "96"))

            if data["jobs"]:
                out_file = "discovered_jobs.json"
                with open(out_file, "w", encoding="utf-8") as f:
                    json.dump(data["jobs"], f, indent=2, ensure_ascii=False)
                print(colour(f"[SAVED] Results saved to: {out_file}", "93"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="GCC Job Discovery Agent")
    parser.add_argument("--keywords", nargs="+", default=None, help="Search keywords")
    parser.add_argument("--locations", nargs="+", default=None, help="Target locations")
    args = parser.parse_args()

    kw = args.keywords or DEFAULT_KEYWORDS
    lc = args.locations or DEFAULT_LOCATIONS

    asyncio.run(main(kw, lc))
