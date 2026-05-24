# GCC AI Career Operating System (GCC AI Career OS) 🚀

> A premium, agentic career orchestration platform built specifically for senior executives, transformation leaders, and PMO directors targeting high-impact roles in the GCC (Gulf Cooperation Council) region.

---

## 🌌 Overview

The **GCC AI Career OS** is a state-of-the-art multi-agent ecosystem that automates and orchestrates the entire job search lifecycle. It crawls premium GCC job portals, extracts and analyzes complex job descriptions, scores compatibility using an advanced ATS match engine against an executive candidate profile, tailors LaTeX resumes and cover letters, auto-applies with manual guardrails, and manages semantic recruiter outreach and interview preparation.

Built with a gorgeous **Next.js 15** glassmorphic dashboard in the front, and a powerful **FastAPI + Hybrid LLM Router + Qdrant Vector DB** core in the back.

```mermaid
graph TD
    A[Job Portals: LinkedIn / Naukrigulf] -->|Scrape / Stream| B(Job Discovery Agent)
    B -->|discovered_jobs.json| C(JD Analysis Agent)
    C -->|ATS Scorer Agent| D(ATS Match Scoring Engine)
    D -->|ats_results.json| E(Resume Tailoring Agent)
    E -->|Mubasshir_Shaikh_Amazon_Resume.tex| F(Auto Application Bot)
    E -->|Mubasshir_Shaikh_Amazon_CoverLetter.txt| G[Manual Review]
    F -->|Playwright Browser Automation| H[LinkedIn Easy Apply / External ATS]
    F -->|Recruiter Outreach Agent| I[LinkedIn Recruiter Messaging]
    J[(Qdrant Memory KB)] <-->|Semantic Memories| D
    J <-->|Recall Experiences| F
```

---

## ✨ Core Features & Agent Suite

The system comprises **9 specialized AI Agents** working in coordination:

| Agent | Module File | Description | LLM Task Type |
| :--- | :--- | :--- | :--- |
| **🔍 Job Discovery** | `job_discovery.py` | Scrapes public LinkedIn listings and Naukrigulf for executive postings using stealth Playwright automation. Streams live events. | Scraping & Structuring |
| **📊 JD Analysis** | `jd_analyzer.py` | Extracts required skills, certifications, seniority expectations, governance requirements, and GCC-specific terminologies from job text. | `parsing` |
| **🎯 ATS Match Scoring** | `ats_scorer.py` | Compares executive profiles against JD analyses to compute a comprehensive match score (0-100%) based on GCC fit, leadership scale, and domain alignment. | `complex_reasoning` |
| **✍️ Resume Tailoring** | `resume_tailor.py` | Programmatically rewrites a candidate's master profile into a highly targeted LaTeX resume and writes a custom, punchy executive cover letter. | `complex_reasoning` |
| **🤖 Auto-Application** | `linkedin_applier.py` | Steers a headful browser (via Playwright) to complete LinkedIn "Easy Apply" flows or auto-fill external company portals, prompting manual intervention for final submission. | Playwright Automation |
| **✉️ Recruiter Outreach** | `recruiter_outreach.py` | Creates highly polished, concise value proposition outreach messages tailored to target recruiters on LinkedIn or email. | `complex_reasoning` |
| **🧠 Knowledge Base** | `knowledge_base.py` | Hooks into **Qdrant Vector Database** to store, recall, and retrieve semantic memories from past applications, recruiter conversations, and mock prep. | Semantic Embeddings |
| **🎙️ Interview Prep** | `interview_prep.py` | Formulates targeted interview materials (including customized STAR method answers, governance scenarios, and GCC market nuances). | `complex_reasoning` |
| **✍️ LinkedIn Content** | `linkedin_content.py` | Generates executive-level thought leadership posts on BFSI modernization, AI + PMO synergies, and change management. | `complex_reasoning` |

---

## 🛠️ Hybrid LLM Routing Engine

To optimize performance and minimize latency/costs, the system implements a dynamic **LLM Router** (`llm_router.py`):
*   **Gemini 2.5 Pro** (`gemini-2.5-pro`): Utilized for `complex_reasoning` and `orchestration` (e.g., scoring, tailoring LaTeX resumes, writing cover letters). Supports both the new standard `google.genai` SDK and legacy configuration, with auto-fallback.
*   **Ollama** (`gemma4:e4b`): Serves `parsing` and `structuring` tasks locally.
*   **Graceful Failback**: If Gemini is unavailable, the router automatically routes complex reasoning tasks to local Ollama; if Ollama is offline, parsing tasks are gracefully sent to Gemini.

---

## 🗂️ Project Directory Layout

```
.
├── backend/
│   ├── app/
│   │   ├── agents/            # Multi-agent implementations (Job Discovery, Scorer, Applier, etc.)
│   │   ├── api/               # FastAPI endpoints (/jobs/scan/stream, /jobs/log)
│   │   ├── core/              # Config, DB connections, vector search (Qdrant)
│   │   ├── utils/             # Hybrid LLM Router (Gemini + Ollama)
│   │   └── main.py            # API Server Entry Point
│   ├── run_job_search.py      # CLI: Run Discovery Agent
│   ├── run_ats_scoring.py     # CLI: Match-Score Jobs against Profile
│   ├── run_resume_tailor.py   # CLI: Build LaTeX Resume & Cover Letter
│   ├── run_linkedin_applier.py# CLI: Run Playwright application bot
│   ├── requirements.txt       # Python dependencies
│   └── 20260426_master-profile.md # Executive candidate profile
├── frontend/
│   ├── src/
│   │   ├── app/               # Next.js pages & styling (Next 15 + Tailwind CSS v4)
│   │   └── lib/               # Utility functions
│   ├── package.json           # Node dependencies
│   └── README.md              # Frontend reference docs
├── docker-compose.yml         # Dev services (Postgres 15, Qdrant DB)
├── .env.example               # Template environment configuration
└── README.md                  # Global documentation (This file)
```

---

## 🧠 Knowledge Graph (Graphify)

This repository features a comprehensive, auto-generated semantic knowledge graph. The graph provides a rich map of the codebase architecture, inter-module dependencies, and semantic connections between files.

You can explore the interactive graph visualization by opening:
* **Interactive Graph:** [`graphify-out/graph.html`](./graphify-out/graph.html)
* **Audit Report:** [`graphify-out/GRAPH_REPORT.md`](./graphify-out/GRAPH_REPORT.md)

To update the graph after making code changes, run the `/graphify --update` workflow.

---

## 🚀 Setting Up the Environment

### 1. Prerequisites
Ensure you have the following installed on your machine:
*   [Python 3.10+](https://www.python.org/downloads/)
*   [Node.js 18+](https://nodejs.org/en)
*   [Docker & Docker Compose](https://www.docker.com/)
*   [Ollama](https://ollama.com/) (Optional: for running local `gemma4:e4b` model)

### 2. Database Services
Launch Qdrant Vector DB and PostgreSQL using docker-compose:
```bash
docker-compose up -d
```
This spins up:
*   **PostgreSQL**: Port `5432` (database: `gcc_career_os`)
*   **Qdrant DB**: Port `6333` (vector collection storage)

### 3. Backend Setup
Navigate to the `backend` directory, create a virtual environment, and install dependencies:
```bash
cd backend
python -m venv venv
venv\Scripts\activate      # On Windows
source venv/bin/activate    # On macOS/Linux

pip install -r requirements.txt
playwright install chromium
```

Create a `.env` file at the root level (copied from `.env.example`) and fill in your keys:
```env
# Database
POSTGRES_USER=user
POSTGRES_PASSWORD=password
POSTGRES_DB=gcc_career_os
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/gcc_career_os

# Qdrant Vector DB
QDRANT_HOST=localhost
QDRANT_PORT=6333

# Models / APIs
GEMINI_API_KEY=AIzaSy...your_gemini_api_key...
OLLAMA_HOST=http://localhost:11434
```

### 4. Frontend Setup
Navigate to the `frontend` directory and install the packages:
```bash
cd ../frontend
npm install
```

---

## 🏃 Running the Workflows

The platform can be operated either via **CLI scripts** (command-line workflow) or via the **FastAPI Backend + Next.js Dashboard**.

### Method A: Command-Line Pipeline (Step-by-Step)

Activate your Python virtual environment in `backend/` and execute these in order:

#### Step 1: Discover Executive GCC Jobs
Crawl Naukrigulf and LinkedIn for relevant postings. Saves discovered entries to `discovered_jobs.json`.
```bash
python run_job_search.py --keywords "Senior Program Manager" "PMO Head" --locations "UAE" "Saudi Arabia"
```

#### Step 2: Score Matches against Master Profile
Evaluate and score all scraped jobs from `discovered_jobs.json` against `20260426_master-profile.md` using the ATS Engine. Analyzes gaps, highlights strengths, and writes results to `ats_results.json`.
```bash
python run_ats_scoring.py
```

#### Step 3: Tailor Resume and Cover Letter
Picks high-matching target jobs (e.g., Amazon roles) in `ats_results.json` and programmatically tailors a highly-targeted LaTeX resume and premium cover letter.
```bash
python run_resume_tailor.py
```
*   **Outputs**:
    *   📄 `Mubasshir_Shaikh_Amazon_Resume.tex` (Compile to PDF using any LaTeX compiler)
    *   ✉️ `Mubasshir_Shaikh_Amazon_CoverLetter.txt`

#### Step 4: Run the Auto-Application Bot
Launch a headful chromium browser to apply for jobs matching >80% ATS score. Auto-attaches your resume and fills basic questions, then pauses safely for final submission.
```bash
python run_linkedin_applier.py
```

---

### Method B: Full Application Stack (Web Dashboard)

Start both services to run the interactive dashboard.

> [!TIP]
> Use separate terminal windows/panes to run the backend API and frontend dev server simultaneously.

#### 1. Start the Backend API
From the `/backend` folder:
```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
*   Access the swagger docs at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
*   Provides Server-Sent Events (SSE) stream endpoints for real-time scraping progress.

#### 2. Start the Next.js Frontend Dev Server
From the `/frontend` folder:
```bash
npm run dev
```
*   Open [http://localhost:3000](http://localhost:3000) in your browser.
*   Wows you with a beautiful, fully responsive dark-mode executive dashboard featuring active Glassmorphic UI, live job pipelines, resume tailor quick-actions, and stats tracker.

---

## 🔒 Safety and Stealth Guidelines

> [!WARNING]
> The Auto-Application Bot uses Playwright's persistent user profiles to simulate genuine human behaviour. 
> To prevent rate-limiting or captchas:
> *   The browser starts in **headful mode** (`headless=False`) so you can supervise interactions.
> *   If LinkedIn triggers a login or a verification code, the script pauses for up to **60 seconds** to allow you to log in manually.
> *   For safety, final application submissions are **held for manual confirmation** rather than clicking "Submit" instantly.

---

*Crafted with 💙 by Antigravity.*
