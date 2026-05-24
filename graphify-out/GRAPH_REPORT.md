# Graph Report - D:\projects\antigravity\job agent  (2026-05-24)

## Corpus Check
- 68 files · ~52,354 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 267 nodes · 280 edges · 46 communities (30 shown, 16 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS · INFERRED: 1 edges (avg confidence: 0.8)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- [[_COMMUNITY_Community 0|Community 0]]
- [[_COMMUNITY_Community 1|Community 1]]
- [[_COMMUNITY_Community 2|Community 2]]
- [[_COMMUNITY_Community 3|Community 3]]
- [[_COMMUNITY_Community 4|Community 4]]
- [[_COMMUNITY_Community 6|Community 6]]
- [[_COMMUNITY_Community 7|Community 7]]
- [[_COMMUNITY_Community 8|Community 8]]
- [[_COMMUNITY_Community 9|Community 9]]
- [[_COMMUNITY_Community 10|Community 10]]
- [[_COMMUNITY_Community 11|Community 11]]
- [[_COMMUNITY_Community 12|Community 12]]
- [[_COMMUNITY_Community 13|Community 13]]
- [[_COMMUNITY_Community 14|Community 14]]
- [[_COMMUNITY_Community 15|Community 15]]
- [[_COMMUNITY_Community 16|Community 16]]
- [[_COMMUNITY_Community 17|Community 17]]
- [[_COMMUNITY_Community 18|Community 18]]
- [[_COMMUNITY_Community 19|Community 19]]
- [[_COMMUNITY_Community 20|Community 20]]
- [[_COMMUNITY_Community 21|Community 21]]
- [[_COMMUNITY_Community 22|Community 22]]
- [[_COMMUNITY_Community 23|Community 23]]
- [[_COMMUNITY_Community 24|Community 24]]
- [[_COMMUNITY_Community 25|Community 25]]
- [[_COMMUNITY_Community 28|Community 28]]
- [[_COMMUNITY_Community 29|Community 29]]
- [[_COMMUNITY_Community 32|Community 32]]
- [[_COMMUNITY_Community 33|Community 33]]
- [[_COMMUNITY_Community 34|Community 34]]

## God Nodes (most connected - your core abstractions)
1. `compilerOptions` - 16 edges
2. `JobDiscoveryAgent` - 11 edges
3. `NaukriGulfApplierAgent` - 11 edges
4. `NaukriApplierAgent` - 11 edges
5. `KnowledgeBaseAgent` - 6 edges
6. `LinkedInApplierAgent` - 5 edges
7. `LLMRouter` - 5 edges
8. `scripts` - 5 edges
9. `main()` - 4 edges
10. `_load_jobs()` - 4 edges

## Surprising Connections (you probably didn't know these)
- None detected - all connections are within the same source files.

## Communities (46 total, 16 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.07
Nodes (28): apply_naukri_batch(), apply_naukri_single(), apply_naukrigulf_batch(), apply_naukrigulf_single(), ApplyRequest, generate_recruiter_outreach(), get_ats_results(), get_discovered_jobs() (+20 more)

### Community 1 - "Community 1"
Cohesion: 0.08
Nodes (24): dependencies, clsx, lucide-react, next, react, react-dom, tailwind-merge, devDependencies (+16 more)

### Community 2 - "Community 2"
Cohesion: 0.10
Nodes (19): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+11 more)

### Community 3 - "Community 3"
Cohesion: 0.16
Nodes (9): NaukriGulfApplierAgent, NaukriGulf Applier Agent ======================== Automates job application on N, After the Apply button is clicked, handle the subsequent form steps:           -, Apply to a single Naukrigulf job URL.          Parameters         ----------, Apply to a list of jobs sequentially.          Parameters         ----------, Playwright-based applier for Naukrigulf job listings., Naukrigulf is a React SPA — wait for client-side rendering., Check if the user is logged into Naukrigulf.         Returns True if already log (+1 more)

### Community 4 - "Community 4"
Cohesion: 0.16
Nodes (9): NaukriApplierAgent, Naukri.com Applier Agent ======================== Automates job applications on, Return the first visible Apply button, or None., After clicking Apply, navigate any modal / multi-step form.         Returns: REA, Apply to a single Naukri.com job.          Returns         -------         str —, Apply to multiple Naukri jobs sequentially., Playwright-based applier for Naukri.com job listings., Naukri.com is a React SPA — wait for client-side content. (+1 more)

### Community 7 - "Community 7"
Cohesion: 0.21
Nodes (5): KnowledgeBaseAgent, Mock embedding function. Replace with actual LLM embedding call., Stores a memory (e.g., past application, recruiter chat) in the vector DB., Retrieves semantically relevant memories., get_qdrant_client()

### Community 8 - "Community 8"
Cohesion: 0.31
Nodes (8): _create_dummy_pdf(), _load_jobs(), main(), _parse_score(), run_naukrigulf_applier.py ========================= Standalone runner for the Na, Create a placeholder PDF if no real PDF exists., Extract integer from strings like '88%' or '88'., Load jobs for application.     Primary source: ats_results.json (scored)     Fal

### Community 11 - "Community 11"
Cohesion: 0.47
Nodes (5): Base, Application, ApplicationStatus, Job, Outreach

### Community 12 - "Community 12"
Cohesion: 0.53
Nodes (4): ATSResult, main(), local_ats_scorer.py ------------------- Offline, rule-based ATS scorer. No Gemin, score_job()

### Community 13 - "Community 13"
Cohesion: 0.53
Nodes (5): load_profile(), load_top_jobs(), main(), run_ats_scoring.py ------------------ Scores the top relevant jobs from discover, score_job()

### Community 14 - "Community 14"
Cohesion: 0.53
Nodes (5): _create_dummy_pdf(), _load_jobs(), main(), _parse_score(), run_naukri_applier.py ===================== Standalone runner for the Naukri.com

### Community 15 - "Community 15"
Cohesion: 0.40
Nodes (3): geistMono, geistSans, metadata

### Community 17 - "Community 17"
Cohesion: 0.67
Nodes (3): dump(), main(), Diagnostic script — dumps the raw HTML from Bayt & GulfTalent so we can identify

### Community 18 - "Community 18"
Cohesion: 0.50
Nodes (3): BaseSettings, Config, Settings

## Knowledge Gaps
- **50 isolated node(s):** `Config`, `ApplicationStatus`, `hashes`, `hashes`, `eslintConfig` (+45 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **16 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **What connects `Diagnostic script — dumps the raw HTML from Bayt & GulfTalent so we can identify`, `local_ats_scorer.py ------------------- Offline, rule-based ATS scorer. No Gemin`, `run_ats_scoring.py ------------------ Scores the top relevant jobs from discover` to the rest of the system?**
  _90 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.07389162561576355 - nodes in this community are weakly interconnected._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.08 - nodes in this community are weakly interconnected._
- **Should `Community 2` be split into smaller, more focused modules?**
  _Cohesion score 0.1 - nodes in this community are weakly interconnected._
- **Should `Community 5` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._