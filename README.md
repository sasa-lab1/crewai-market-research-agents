# Multi-Agent Market Research and GTM Planning (CrewAI, n8n, MCP)

Four AI agents turn a short product brief into a cited go-to-market (GTM) strategy, exported to
Google Docs with a PDF copy. The same agents run in two implementations so they can be compared:

- **CrewAI**: a Python Flow (`src/gtm_crew/`), with a `crewai chat` chatbot.
- **n8n**: a visual workflow (`n8n/gtm_workflow.json`), generated from the same agent and task definitions.

Both implementations use one shared **MCP research server** (`src/gtm_crew/mcp_server.py`) plus **SerpAPI**
for web search, and the same Microsoft Foundry (Azure OpenAI) model deployment.

**Contents:** [Architecture](#1-architecture) · [Setup and configuration](#2-setup-and-configuration) ·
[Running](#3-running) · [Testing](#4-testing) · [Test runs](#5-test-runs) ·
[Error resolutions](#6-error-resolutions) · [n8n vs CrewAI](#7-n8n-vs-crewai) · [Deliverables](#8-deliverables)

---

## 1. Architecture

### 1.1 Agents

| Agent | Role | Tools | Output |
|---|---|---|---|
| **Head Planner** | Orchestrator and documenter. Breaks the brief into 8–12 research questions, then compiles the final document and checks every claim is cited | MCP `check_links` | Research plan; final GTM strategy document |
| **Research Agent** | Finder. Answers each question from primary or top-tier sources | SerpAPI search; MCP `fetch_page`, `check_links` | Evidence JSON: one item per fact, with ID (E1, E2, …), URL, source tier, retrieval date |
| **Analyst Agent** | Sense-maker | MCP `fetch_page` (re-check pricing pages) | Competitor table, pricing matrix, SWOT, 7P, key insights, evidence gaps |
| **Strategy Agent** | Planner | SerpAPI search (channel and launch benchmarks) | GTM plan: ICPs, value proposition, messaging, channels, 90-day launch plan, KPIs, risks |

The agents' roles, goals and prompts live in one place, `src/gtm_crew/config/agents.yaml` and
`tasks.yaml`. The n8n workflow is generated from those files, so both implementations run identical prompts.

### 1.2 Pipeline

```mermaid
flowchart LR
    B[Project brief<br/>product, market, brief] --> P[Head Planner<br/>research plan]
    P --> R[Research Agent<br/>evidence JSON]
    R --> Q[Quality check<br/>no LLM: coverage,<br/>source tiers, link check]
    Q --> A[Analyst Agent<br/>tables, SWOT, 7P]
    A --> S[Strategy Agent<br/>GTM plan]
    S --> D[Head Planner<br/>final document]
    D --> G[Google Doc + PDF<br/>+ post-write validation]
    G --> M[metrics.json<br/>latency, tokens, cost, KPIs]

    R -. SerpAPI .-> W((Web))
    R -. MCP .-> MCP[(MCP research server<br/>web_search · fetch_page · check_links)]
    A -. MCP .-> MCP
    S -. SerpAPI .-> W
    D -. MCP .-> MCP
```

Every step saves its output, so each run leaves a full audit trail in `output/<run_id>/`:

| File | Written by |
|---|---|
| `01_research_plan.md` | Head Planner |
| `02_research_evidence.json` | Research Agent |
| `02b_quality_report.json` | Quality check (coverage %, primary/top-tier %, broken links) |
| `03_analysis.md` | Analyst Agent |
| `04_gtm_plan.md` | Strategy Agent |
| `05_gtm_strategy_document.md` / `.pdf` | Head Planner; PDF exported from Google Docs |
| `google_doc.json` | Doc link and post-write validation result |
| `metrics.json`, `run.log` | Per-step latency, tokens and cost; KPIs; log |

### 1.3 CrewAI implementation

| File | Purpose |
|---|---|
| `src/gtm_crew/flow.py` | CrewAI Flow `GtmFlow`: one `@listen` step per stage. Hands outputs to the next step through a typed state, retries each step, tracks latency, tokens and cost, enforces the budget cap |
| `src/gtm_crew/crew.py` | The four agents and five tasks (`@CrewBase`), with their tools; `crew()` is the `crewai chat` entry point |
| `src/gtm_crew/llm.py` | Shared Microsoft Foundry LLM |
| `src/gtm_crew/tools/serpapi_tool.py` | SerpAPI as a native CrewAI tool |
| `src/gtm_crew/research_core.py` | Search, page fetch and link check, with caching and retries (shared with the MCP server) |
| `src/gtm_crew/gdocs.py` | Google Docs export, PDF copy, post-write validation |
| `src/gtm_crew/main.py` | Command-line entry point |

Agents reach MCP tools through CrewAI's native MCP support (`MCPServerHTTP`), each limited to the tools it needs.

### 1.4 n8n implementation

`n8n/build_workflow.py` generates `n8n/gtm_workflow.json` (29 nodes):

```
Start → Project Brief → Head Planner - Plan → Track Plan → Research Agent → Track Research
  → Parse Evidence → MCP check_links → Quality Report → Analyst Agent → Track Analysis
  → Strategy Agent → Track Strategy → Head Planner - Document → Track Document → Run Metrics
      ├→ Document to File → Save Markdown
      └→ Build Doc Upload → Upload to Google Docs → Export PDF → Save PDF → Export Doc Text → Validate Google Doc
```

- **Agents:** n8n AI Agent nodes, using the *Microsoft Foundry Chat Model* (Azure OpenAI) sub-node.
- **Tools:** an HTTP Request tool for SerpAPI, and *MCP Client Tool* nodes for the MCP server.
- **Track nodes:** after each agent, a *Track* code node records latency and estimated tokens and cost, and stops the run if the budget cap is exceeded.
- **Retries:** every agent and external call retries 3 times, 5 s apart.
- **Exact metrics:** `n8n/run_n8n.py` runs the workflow from the command line, then reads the exact token usage from the execution data.

### 1.5 MCP research server

A FastMCP server (streamable HTTP, stateless, JSON responses) at `http://127.0.0.1:8000/mcp`:

| Tool | What it does |
|---|---|
| `web_search(query, num_results, news)` | Google or Google News search through SerpAPI |
| `fetch_page(url)` | Downloads a page and returns its title and readable text (8,000 chars), with a retrieval timestamp |
| `check_links(urls)` | Checks URLs in parallel (HEAD, falling back to GET) and lists the broken ones |

### 1.6 Google Docs export

The final markdown is uploaded to Google Drive and converted to a Google Doc, so headings, lists and tables
become real Docs formatting. Because the document structure is fixed by the task prompt, every run produces
the same layout.

The Doc is then exported twice:
- as **PDF**, saved next to the run's outputs;
- as **plain text**, for post-write validation. The validation checks that all required sections are
  present, no evidence ID was lost, and no markdown symbols were left unconverted.

CrewAI uses the `drive.file` scope: it can only see files it created. n8n does the same steps with HTTP Request nodes.

### 1.7 Observability, reliability and cost control

| Concern | How it is handled |
|---|---|
| Logging | `output/<run_id>/run.log`: each step's start and end, duration, tokens, cost, retries, quality KPIs |
| Retries | Flow steps: 2 attempts with exponential backoff (content-filter blocks are not retried). SerpAPI: 4 attempts on 429/5xx. Pages: 2 quick attempts. Google API: 4 attempts. n8n nodes: 3 tries |
| Research without evidence | If the Research Agent returns no usable evidence, the step is retried once, then the run stops, rather than building a strategy on no evidence |
| Latency and cost | Per-step seconds, prompt and completion tokens, and USD cost in `metrics.json`. Prices are set in `.env` |
| Budget cap | `MAX_COST_USD` (default $1.00); a step that would start over the cap raises `BudgetExceeded` |
| Tool loops | `AGENT_MAX_ITER` caps each CrewAI agent's tool calls (n8n: `maxIterations` per agent node) |

### 1.8 How the brief's risks are mitigated

| Risk | Mitigation in this project |
|---|---|
| Source volatility | Every search result and fetched page is cached in `cache/` with a timestamp (24 h TTL). The cache doubles as a page snapshot; evidence items record `retrieved_at` |
| API rate limits | Exponential backoff on 429/5xx; the cache avoids repeat searches; parallel link checks are capped at 8 workers |
| Hallucinations | Every fact needs an evidence ID and URL. The quality check counts unverified items, and the Head Planner lists uncited claims in a *Quality check* section. Research that returns no evidence stops the run |
| Formatting drift | A fixed document structure, Drive's markdown-to-Docs conversion, and post-write validation of the written Doc |
| Cost overruns | A token-priced budget cap per run, an iteration cap per agent, and page text truncated to 8,000 characters |

---

## 2. Setup and configuration

Tested on Windows 11 with Python 3.12 and n8n 2.50.9 (Node.js 24). The same steps work on an Ubuntu VM;
the Linux commands are shown alongside the Windows ones.

### 2.1 Prerequisites

- Python 3.10–3.13
- Node.js 20+ and npm (for n8n)
- A Microsoft Foundry (Azure OpenAI) deployment of a chat model. This project used gpt-5-mini.
- A SerpAPI key (https://serpapi.com/manage-api-key)
- A Google account (for the Docs export)

On Ubuntu:
```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip curl
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && sudo apt install -y nodejs
```

### 2.2 Python project (CrewAI and the MCP server)

```bash
git clone <repo> && cd capstone_crewai
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -e .                  # or: pip install -r requirements.txt
```

The project also uses the uv layout (`pyproject.toml`, `src/gtm_crew/`), so `uv sync` followed by `uv run gtm_crew` works too.

### 2.3 Environment variables

Copy `.env.example` to `.env` and fill in the values.

| Variable | Required | Purpose |
|---|---|---|
| `AZURE_ENDPOINT`, `AZURE_API_KEY`, `AZURE_API_VERSION`, `AZURE_DEPLOYMENT_NAME` | yes | Microsoft Foundry deployment (Foundry portal → *Models + endpoints*) |
| `SERPAPI_API_KEY` | yes | Web search |
| `MCP_SERVER_URL` | | Default `http://127.0.0.1:8000/mcp` |
| `MCP_HOST`, `MCP_PORT` | | Set `MCP_HOST=0.0.0.0` to let n8n on another machine reach the server |
| `LLM_CONTEXT_WINDOW` | important | The model's context window in tokens (272000 for gpt-5-mini). CrewAI cannot infer it from a custom deployment name; see error 5 in [section 6](#6-error-resolutions) |
| `AGENT_MAX_ITER` | | Max tool steps per CrewAI agent (default 15) |
| `PRICE_INPUT_PER_1M`, `PRICE_OUTPUT_PER_1M` | | USD per 1M tokens, for cost tracking |
| `MAX_COST_USD` | | Budget cap per run (default 1.00) |
| `RESEARCH_CACHE_DIR`, `RESEARCH_CACHE_TTL_HOURS` | | Search and page cache (default `cache/`, 24 h) |
| `GOOGLE_OAUTH_CLIENT_FILE`, `GOOGLE_TOKEN_FILE`, `GOOGLE_OAUTH_PORT` | for export | Google OAuth client, saved sign-in, sign-in port (8085) |
| `GOOGLE_DRIVE_FOLDER_ID` | | Optional Drive folder for the Docs |
| `GOOGLE_DOCS_EXPORT` | | Set to `0` to skip the export |

`.env` and `credentials/` are git-ignored.

> **Azure content filter:** if a step fails with a `jailbreak` or `indirect_attack` content-filter error,
> it is a false positive triggered by web page text. In Foundry, attach a content filter to the deployment
> that sets Prompt Shields to *annotate only*.

### 2.4 Google Docs export (one-time)

1. In the [Google Cloud console](https://console.cloud.google.com), create a project and enable the **Google Drive API**.
2. Under **APIs & Services → OAuth consent screen** (Google Auth Platform):
   - choose **External**;
   - fill in the app name and emails;
   - under **Audience → Test users**, add your Google account;
   - leave the publishing status as **Testing**.
3. Under **Clients → Create client**, choose **Web application** and add two authorized redirect URIs:
   - `http://localhost:8085/` (CrewAI)
   - `http://localhost:5678/rest/oauth2-credential/callback` (n8n; use the VM's address if n8n runs there)
4. Download the client JSON and save it as `credentials/google_oauth_client.json`.
5. Sign in once:
   ```bash
   python -m gtm_crew.gdocs --auth
   ```
   - The browser warns that Google hasn't verified the app; choose **Continue**.
   - In Testing mode the sign-in expires after 7 days. If you then get `invalid_grant`, run `--auth` again.

### 2.5 n8n

```bash
npm install -g n8n
n8n start                                   # editor at http://localhost:5678
```

Then, in another terminal from the project folder, generate the workflow and credentials and import them:
```bash
python n8n/build_workflow.py --credentials-out creds.json   # creds.json contains API keys
n8n import:credentials --input=creds.json && rm creds.json
n8n import:workflow --input=n8n/gtm_workflow.json
```

To finish the setup:
- In the n8n editor, open the **Google Drive (GTM docs)** credential and click **Sign in with Google**.
- The Google Doc and PDF nodes are generated *disabled* until `credentials/google_oauth_client.json` exists.
- The file-writing nodes only write inside `N8N_RESTRICT_FILE_ACCESS_TO`. `run_n8n.py` sets it to
  `output/n8n`. When running from the editor, set it before `n8n start`.

---

## 3. Running

Start the MCP server first, and leave it running:
```bash
python -m gtm_crew.mcp_server
```

| What | Command |
|---|---|
| CrewAI, sample brief | `python -m gtm_crew.main` |
| CrewAI, your brief | `python -m gtm_crew.main briefs/ai_meeting_assistant.json` (JSON with `product`, `market`, `brief`) |
| CrewAI chatbot | `crewai chat`. Describe the product, market and brief; the chat runs the full Flow and replies with the Doc link, KPIs and executive summary. Press Enter twice to send; Ctrl+C to quit |
| Export an existing run to Google Docs (no LLM cost) | `python -m gtm_crew.gdocs output/<run_id>` |
| Flow diagram | `python -m gtm_crew.main --plot` |
| n8n, from the editor | Open *GTM Multi-Agent Research and Planning* → **Execute workflow** |
| n8n, with exact metrics | `python n8n/run_n8n.py` → `output/n8n/<run_id>_metrics.json` |

---

## 4. Testing

The brief asks for each component to be tested on its own. Each component has a test:

| Component | Test | What it checks |
|---|---|---|
| MCP tools | `bash tests/mcp_curl_tests.sh` | Each tool with **curl** over JSON-RPC: handshake, tool list, live page, 404, DNS failure, broken-link detection and de-duplication, search, unknown tool |
| n8n nodes | `python n8n/test_nodes.py` (`--no-llm` for the free ones; a name filter runs one test) | Each node on its own, the command-line equivalent of **Execute step**: upstream nodes are replaced by fixture data (`tests/fixtures/`), downstream nodes are removed, and the node's output is checked |
| CrewAI tasks | `python -m gtm_crew.main`, then `python tests/check_crewai_run.py [output/<run_id>]` | A full run, then 16 checks on every task's output, the export, and the KPIs |

**Fixtures and golden outputs.**
- The n8n tests use a fixed research plan, research output, analysis and GTM plan (`tests/fixtures/`).
- The *Quality Report* test compares the node's output to golden KPI values computed from those fixtures.
- The agent tests check the structure of each agent's output.

**Human review.** Score the final document 1–5 on clarity, feasibility and differentiation (target ≥ 4).

---

## 5. Test runs

### 5.1 MCP tools with curl: 8/8 passed (13 Dec 2026)

```
PASS  initialize returns server info
PASS  tools/list has web_search, fetch_page, check_links
PASS  fetch_page reads a live page
PASS  fetch_page reports a 404 cleanly
PASS  fetch_page reports a DNS failure cleanly
PASS  check_links flags the broken link and de-duplicates
PASS  web_search returns results (or a clear missing-key error)
PASS  unknown tool returns an error
```
The SerpAPI key was also checked separately: a live query returned real results.

### 5.2 n8n nodes with Execute step: 14/14 passed (13 Dec 2026)

| Node | Test | Time |
|---|---|---|
| Project Brief | sets all run inputs | 10 s |
| Track Plan | records latency and cost | 12 s |
| Track Plan | enforces the budget cap | 12 s |
| Parse Evidence | parses fenced JSON | 12 s |
| MCP check_links | flags the broken link | 14 s |
| Quality Report | matches golden KPIs | 12 s |
| Run Metrics | summarises all steps | 13 s |
| Document to File | converts the document | 13 s |
| Save Markdown | writes the file | 13 s |
| Head Planner - Plan | writes ≥ 8 questions | 41 s |
| Analyst Agent | builds cited tables + SWOT | 45 s |
| Strategy Agent | covers all GTM sections | 55 s |
| Head Planner - Document | has all sections | 43 s |
| Research Agent | returns cited JSON evidence | 293 s |

The results are saved in `output/n8n/node_tests/node_test_results.json`. The Research Agent failed in the first
two runs of this suite; see errors 1–3 in [section 6](#6-error-resolutions).

### 5.3 CrewAI end-to-end runs

All runs used the brief in `briefs/ai_meeting_assistant.json`.

| Run | Latency | Tokens | Cost | Questions | Evidence | Coverage | Primary / top-tier | Broken links | Checks | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 20261212-232153 | 4.3 min | 285k | $0.25 | 10 | 10 | 0%* | 80% | 0 | 14/15 | *Scoring bug (error 7); the same evidence scores 100% with the fixed code |
| 20261213-121400 | 3.6 min | 115k | $0.08 | 12 | 0 | 0% | 0% | 0 | 12/16 | Research Agent asked for confirmation instead of answering (error 4) |
| 20261213-121818 | 7.1 min | 345k | $0.18 | 10 | 14 | 70% | 69% | 0 | 14/16 | Context summarization dropped the plan (error 5) |
| **20261213-122634** | **5.9 min** | 367k | **$0.16** | 10 | 20 | **100%** | **94%** | **0** | 15/16 | All KPIs met; the table-format check was fixed afterwards (error 6) |

Time per step in the final run:

| Step | Seconds |
|---|---|
| plan | 23 |
| research | 174 |
| analyze | 49 |
| strategize | 40 |
| document | 57 |

KPIs for the final run against the brief's targets:

| KPI | Target | Result |
|---|---|---|
| Coverage: questions answered with linked sources | ≥ 90% | **100%** |
| Source quality: primary or top-tier citations | ≥ 80% | **94.4%** |
| Broken links | 0% | **0** |
| Latency, brief to drafted document | < 15 min | **5.9 min** |
| Cost per run | within cap ($1.00) | **$0.16** |
| Strategy quality, human rubric | ≥ 4/5 | to be scored |
| Reproducibility, consistent facts across runs | ≥ 80% | to be measured over repeated runs |

The Google Doc export and post-write validation passed in this run.

---

## 6. Error resolutions

### 6.1 Found while testing

| # | Component | Symptom | Cause | Resolution |
|---|---|---|---|---|
| 1 | n8n | SerpAPI tool: `Authorization failed - please check your credentials` on all 37 calls | The n8n credential held the placeholder `missing-serpapi-key`, because it was generated before the key was in `.env` | Regenerated with `build_workflow.py --credentials-out` and re-imported |
| 2 | n8n tests | `test_nodes.py` crashed at start: `JSONDecodeError: Unexpected UTF-8 BOM` | A fixture file was saved with a byte-order mark | Fixtures are read with `utf-8-sig` |
| 3 | n8n | Research Agent: `Max iterations (20) reached` with no output (tools all succeeded) | The agent made one tool call per turn (14 searches + 14 fetches for 4 questions), and n8n errors at the limit instead of forcing a final answer | The research prompt now asks for several tool calls per step and for fetching only pages it will cite; `maxIterations` raised to 60 (the budget cap still bounds cost) |
| 4 | CrewAI | Research step returned "Shall I proceed with option (1)…? Please confirm" instead of JSON, and later agents wrote a strategy with no evidence | The model treated the task as a conversation; nothing stopped the Flow on empty evidence | The prompt says the agent works autonomously and must not ask for confirmation. The Flow retries research once if there is no evidence, then stops the run |
| 5 | CrewAI | Coverage only 70%; the agent said the question text "was not present"; the log showed *Context summarization triggered* | The deployment's name is not a chat model name, so CrewAI assumed a ~7k-token context window and kept summarising, dropping the research plan | `context_window_size` is set explicitly (`LLM_CONTEXT_WINDOW=272000`). Summarization no longer triggers; coverage 100% |
| 6 | CrewAI | Check *competitor table + pricing matrix* failed | The Analyst wrote the comparison as nested bullets | The task's expected output requires markdown tables, one row per competitor. Re-tested: 16 table rows |
| 7 | CrewAI | Coverage reported 0% although every evidence item answered a question | Evidence items labelled `"Q1 (TAM/SAM/SOM)"` did not match `Q1` | The quality check reads the question number from the label |

### 6.2 Found while building

| Symptom | Cause | Resolution |
|---|---|---|
| Azure: `Unsupported parameter: 'stop'` | gpt-5-mini rejects `stop`, and CrewAI only drops it for model names containing gpt-5 | `additional_drop_params=["stop"]` in `llm.py` |
| Azure content filter blocks a step (`jailbreak` / `indirect_attack`) | Prompt Shields flag instructions inside fetched web pages | Not retried (the result would be the same); clear error message; set Prompt Shields to annotate-only on the deployment |
| Agent tool calls timing out on slow sites | Page fetch retries exceeded the agent's 60 s tool timeout | Page fetch: 15 s timeout, 2 quick attempts |
| Live links reported as broken | Some sites reject `HEAD` (403/405) or block bots | Fall back to `GET`; count 401/403/429 as reachable |
| n8n node tests used live data instead of fixtures | `n8n execute` ignores pinned data | The test harness replaces upstream nodes with code nodes that return the fixtures |
| `n8n` not found in a terminal | Node.js was installed after the terminal opened | Open a new terminal, or add `C:\Program Files\nodejs` and `%APPDATA%\npm` to `PATH` |
| Google sign-in `redirect_uri_mismatch` | The redirect URI does not match exactly | Register `http://localhost:8085/` with its trailing slash; changes take up to 5 minutes |

---

## 7. n8n vs CrewAI

| | CrewAI | n8n |
|---|---|---|
| Last full run | 13 Dec 2026, after all fixes | 12 Dec 2026, **before** fixes 1 and 3 (SerpAPI failing) |
| Latency | 5.9 min | 10.6 min (research step 8.3 min) |
| Cost | $0.16 (367k tokens) | $0.08 (97k tokens) |
| Coverage / primary or top-tier | 100% / 94% | 92% / 100% |
| Broken links | 0 | 0 |
| Test status | 16 end-to-end checks; 15/16 in the final run, the remaining check fixed afterwards | 14/14 node tests |
| How cost is tracked | Exact token counts per step | Estimated in the workflow; exact from `run_n8n.py` |
| Strengths | Typed state, code-level retries and validation, chatbot | Visual debugging, step-by-step execution in the editor, no code needed to change prompts |

The n8n figures come from a run where every SerpAPI call failed, so its research relied on MCP page
fetches alone. A fair comparison needs a fresh n8n run with the fixes, then 2–3 runs of each
implementation to measure reliability. Update this table after those runs.

---

## 8. Deliverables

| Deliverable | Location |
|---|---|
| Exported n8n workflow JSON | `n8n/gtm_workflow.json` |
| CrewAI project files (uv structure) | `pyproject.toml`, `src/gtm_crew/` |
| Sample Google Doc output | Google Doc link in `output/20261213-122634/google_doc.json`; PDF at `output/20261213-122634/05_gtm_strategy_document.pdf` |
| CrewAI chatbot screenshots | `docs/screenshots/` (from a `crewai chat` session) |
| Documentation | This README |
