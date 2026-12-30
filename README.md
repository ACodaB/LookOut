# LookOut

A personal job-search assistant that pulls jobs from company career boards, ranks them against your resume, tailors a resume and cover letter per job, pre-fills application forms, tracks applications, and runs mock interviews.

It is a single-user, local-first app: your data stays on your machine in SQLite and local files.

![Jobs page](docs/jobs.png)
![Auto-fill](docs/autofill.png)
![Interview prep](docs/interview.png)

## Live demo

**[Open the live demo](https://look-out-phi.vercel.app)**

The demo runs on free hosting, so the first load can take about 30 seconds while the backend wakes up.

It is read-only and uses a fictional profile ("Alex Morgan") with about 400 public job postings.

| Works in the demo | Disabled in the demo |
|---|---|
| Hybrid keyword + semantic job search | Resume matching |
| Browsing and filtering jobs | Tailored resumes and cover letters |
| Sample applications in the tracker | Auto-fill (needs a local browser) |
| Three sample interviews (HR screen, behavioral, technical) with scored answers and final reports | Fetching new jobs, editing the profile |
| Answering the open questions of the technical interview and getting AI feedback | Starting new interviews, deleting interviews, final reports for new answers |

**How the interview demo works**
- Two finished sample interviews show the questions, scored answers, feedback and the final report.
- In the in-progress technical interview, visitors can answer the three open questions. Each answer is scored by an LLM (Groq) on a throwaway copy of the session, so **nothing a visitor types is saved** and nobody sees anyone else's answers.
- Limits: 5 scored answers per visitor and 100 in total per rolling 24 hours, and answers up to 1,500 characters. When a limit is reached, or the LLM is unavailable, the page shows a pre-written sample answer with its feedback instead. The counters are in memory, so they reset when the free host restarts.
- Search requests are rate-limited per IP (30 per 10 minutes).

Everything shown comes from public postings and fictional text; no personal data is included.

### Build the demo yourself

With the backend stopped, from `backend/`:

```bash
python -m scripts.build_demo
```

This writes `data/demo/demo.db` (400 selected jobs, the fictional profile, three sample applications, three sample interview sessions from `scripts/demo_interviews.py`) and `data/demo/search_index/`. It needs the job snapshot from the evaluation step and one Gemini embedding call.

Run it locally:

```bash
DEMO_MODE=true \
DATABASE_URL=sqlite:///./data/demo/demo.db \
SEARCH_INDEX_DIR=./data/demo/search_index \
python -m uvicorn app.main:app
```

For the frontend, set `VITE_DEMO=true` and `VITE_API_BASE=<backend URL>` before building.

| Demo setting | Where | Purpose |
|---|---|---|
| `DEMO_MODE=true` | backend | Read-only API, caps, no background fetching |
| `DATABASE_URL`, `SEARCH_INDEX_DIR` | backend | Point at the demo data |
| `ALLOWED_ORIGINS` | backend | Your frontend URL (CORS) |
| `GEMINI_API_KEY` | backend | One query embedding per search |
| `GROQ_API_KEY` | backend, optional | Enables AI feedback on the interview page. Use a separate key; without it, visitors get the sample feedback |
| `VITE_DEMO=true`, `VITE_API_BASE` | frontend | Demo banner and mode, backend URL |

Deployment: the backend is a Docker web service (root `backend/`) and the frontend is a static Vite build (root `frontend/`). The Docker image contains `demo.db`, so rebuild and commit it whenever the demo data changes.

## Features

| Area | What it does |
|---|---|
| **Profile** | One profile: contact details, work authorization, education, skills, and your base resume (LaTeX). |
| **Job ingestion** | Syncs jobs from Greenhouse boards listed in `TARGET_COMPANIES`, de-duplicated by URL. Optional background auto-fetch. |
| **Search** | Hybrid keyword + semantic search over all synced jobs, with a weight that adapts to how common the query words are (see [Evaluation](#evaluation)). A company-name query lists that company's jobs. If the company isn't synced yet, its Greenhouse board is fetched on demand. |
| **Matching** | Embedding similarity (Gemini) between your resume and the job description gives each job a match percentage and a recommendation: `strong_match`, `worth_applying` or `weak_match`. |
| **Application prep** | Writes a tailored resume and cover letter per job, rendered to PDF in the style of your base resume, with hyperlinks restored from your LaTeX. |
| **Auto-fill agent** | Playwright opens the application form, handles cookie banners, uploads the tailored PDFs, fills text fields and verifies them, and drafts answers to essay questions. It **never submits** and never touches work-authorization, sponsorship, EEO or consent questions. |
| **Closed-job cleanup** | Detects postings that are no longer open and removes them, except jobs you are tracking. |
| **Tracker** | Application rows with status (Submitted, OA Pending, Interview, Rejected) and snapshots of the exact resume and cover letter sent. |
| **Interview prep** | HR screen, behavioral (STAR), technical and resume-based questions. Each answer gets a score, feedback and a suggested structure, then a final report. Sessions can be resumed. |

## Architecture

```mermaid
flowchart LR
  UI[React + Vite frontend] -->|REST| API[FastAPI backend]
  API --> DB[(SQLite)]
  API --> VEC[(Local vector index<br/>numpy)]
  API --> CH[(Chroma<br/>match cache)]
  API -->|text generation| GROQ[Groq LLM]
  API -->|embeddings| GEM[Gemini embeddings]
  API --> GH[Greenhouse boards API]
  API -->|subprocess| PW[Playwright runner<br/>auto-fill + PDF render]
  SCHED[Auto-sync thread] --> API
```

- **Backend:** FastAPI, SQLAlchemy, SQLite.
- **Frontend:** React, Vite.
- **Models:** Groq (`openai/gpt-oss-120b`) for text, Gemini (`gemini-embedding-001`) for embeddings.
- **Browser automation and PDFs:** Playwright and Chromium. They run in a **separate process** because Playwright and `uvicorn --reload` conflict on Windows.

## Setup

Tested on Windows with Git Bash. Requires Python 3.11+ and Node 18+.

```bash
git clone https://github.com/ACodaB/LookOut
cd LookOut

# Backend
cd backend
python -m venv venv
source venv/Scripts/activate        # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env                # then edit .env (see below)
python -m uvicorn app.main:app --reload

# Frontend (second terminal)
cd frontend
npm install
npm run dev
```

Open the URL that Vite prints (usually http://localhost:5173). The API runs on http://127.0.0.1:8000.

### Configuration

Edit `backend/.env`.

| Variable | Purpose |
|---|---|
| `GROQ_API_KEY` | Text generation |
| `GEMINI_API_KEY` | Embeddings |
| `TARGET_COMPANIES` | Comma-separated Greenhouse board names, e.g. `stripe,airbnb,discord` |

Defaults: `DATABASE_URL=sqlite:///./lookOut.db`. The match cache is stored in `backend/chroma_db/`.

Auto-fill defaults: copy `backend/data/autofill_defaults.example.json` to `backend/data/autofill_defaults.json` and fill in your details. That file is gitignored.

### First run

1. **Profile page:** enter your details and paste your base resume as **LaTeX**. Hyperlinks in the generated PDFs only appear if the base resume is LaTeX. A fictional sample is included at `frontend/src/sample_resume.tex`.
2. **Jobs page:** click **Fetch now**. The first semantic index build takes a while and runs in the background.
3. Search, match, and open a job to prepare an application.

## Evaluation

I measured the search ranking instead of trusting it by eye.

**Method**
- **Queries:** 19 real queries I would type, split into 11 development queries (used to find problems) and 8 test queries (written afterwards).
- **Corpus:** a frozen snapshot of 2,933 jobs.
- **Labels:** by me, with a graded scale: 2 = strongly relevant, 1 = partly, 0 = not. The label rule was written per query type before labeling.
- **Pooling:** judged jobs were the top 15 of keyword-only, semantic-only and hybrid for each query, plus 5 random jobs, shuffled so I could not tell which method surfaced a job.
- **Metrics:** Precision@10, NDCG@10 (gains 0/1/3), MRR, with a bootstrap 95% CI over queries. Unlabeled results count as not relevant.

**Results (NDCG@10, macro-average)**

| Method | Dev (11 queries) | Test (8 queries) |
|---|---|---|
| Keyword only | 0.775 | 0.611 |
| Semantic only | 0.820 | 0.910 |
| Hybrid, fixed weights (0.6 / 0.4) | 0.840 | 0.786 |
| **Hybrid, adaptive weight (shipped)** | **0.883** | **0.920** |

**What I found**
- Keyword search fails on vocabulary mismatch. For "freshers", no posting uses that word: NDCG@10 was 0.00 for keyword and 0.91 for semantic.
- Semantic search fails on short acronyms. For "RAG", NDCG@10 was 0.18 for semantic and 1.00 for keyword.
- A fixed blend fails when the query words are common. "early jobs" scored 0.29, worse than semantic alone (0.81), because a single passing mention of "early" in a description outweighed a strong semantic match.
- **Fix:** the semantic weight now depends on the share of jobs that match the query words (common words give more weight to semantic, rare words to keyword). "early jobs" rose from 0.29 to 0.63 and "RAG" from 0.66 to 1.00. I also tried reciprocal rank fusion, which did worse (0.730 on the dev set), and dropped it.

**Limits (please read)**
- Small samples: 11 and 8 queries. The fixed-hybrid vs keyword difference on the test set had a CI that excluded zero, but the adaptive vs fixed difference was **not** tested for significance.
- I looked at the per-query test results before choosing the fix, so 0.920 is probably optimistic. The formula's constants (0.02, 0.08, 0.1, 0.8) were set by hand and not tuned.
- On the test set, semantic-only (0.910) is within noise of the shipped hybrid (0.920).
- Pooled labels and counting unlabeled results as not relevant slightly favor the methods that built the pool.
- "entry level" (0.65) and "early jobs" (0.63) are still weak.

Everything is reproducible:

```bash
cd backend
python -m evaluation.make_pool          # snapshot + labeling page (needs the backend running)
python -m evaluation.run_eval --split dev
python -m evaluation.run_eval --split test
python -m evaluation.variants           # compares fixed vs adaptive vs RRF
```

Labels are in `backend/evaluation/labels.json` (keyed by job URL) and results in `backend/evaluation/results_*.md`.

## Tests

```bash
cd backend
pip install pytest
python -m pytest -q tests
```

CI runs the same command on every push (`.github/workflows/ci.yml`). Tests cover:
- the search tokenizer, keyword scoring and the adaptive weight;
- the evaluation metrics;
- the demo guard: everything except the allowed routes stays blocked, the per-visitor and global answer caps, and the request size limit;
- the sample interview data: it loads through the real session reader, report numbers match the transcripts, and every open technical question has a fallback sample on the frontend.

## Project structure

```
backend/
  app/
    main.py                 API routes
    demo.py                 demo-mode guard (read-only, rate limits, answer caps)
    llm.py                  Groq + Gemini wrappers
    services/
      job_search.py         hybrid search + vector index
      company_fetch.py      on-demand Greenhouse fetch
      auto_sync.py          background fetch
      closed_jobs.py        closed-posting detection
      application_prep.py   tailored resume + cover letter
      resume_render.py, pdf_render.py, documents.py
      autofill_runner.py    Playwright form filler
      interview_prep.py
  scripts/
    build_demo.py           builds the public demo data
    demo_interviews.py      fictional sample interview sessions
  data/demo/                demo.db + search index served by the live demo
  evaluation/               search evaluation (queries, labels, scripts)
  tests/
frontend/src/               React app (JobsPage, AutofillPanel, InterviewPage, ...)
```

## Limits

- Greenhouse boards only. Company-hosted pages that embed a Greenhouse form work, other applicant systems do not.
- Greenhouse's date field is probably "last updated", not "first posted", so the date filter is approximate.
- The auto-fill agent fills a visible browser window and stops. You review and submit yourself.
- Designed for one user. There is no authentication.
- The scheduler calls the API at `http://127.0.0.1:8000`, so the backend must run on port 8000.
- `/jobs` returns every job with its description. That is fine for thousands of jobs but not for a large deployment.
- The Gemini free tier allows 1,000 embedding requests per day, so the first full index of a large corpus can take more than one day.
- The live demo's answer limits are kept in memory and reset when the free host restarts, so they are a safety net, not a hard budget.

## Privacy

- Your profile, resume, applications and generated documents stay on your machine (SQLite, `backend/data/`, `chroma_db/`).
- Job text and your resume text are sent to Groq and Gemini to generate and embed. On Gemini's free tier, Google's terms may allow use of inputs to improve its products. Use a paid key if that matters to you.
- Nothing is submitted to an employer automatically.
- In the live demo, an interview answer you type is sent to Groq to be scored and is not stored by the app. Search queries are sent to Gemini to be embedded. Please don't enter personal information in the demo.
- Chroma's anonymous telemetry can be turned off with `ANONYMIZED_TELEMETRY=False`.

## License

MIT. See [LICENSE](LICENSE).

## Author

Arsh Bajaj
[GitHub](https://github.com/ACodaB)
[LinkedIn](https://www.linkedin.com/in/arsh-bajaj)
