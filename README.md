# Multi-Agent Market Research and GTM Planning (CrewAI, n8n, MCP)

Four AI agents turn a short product brief into a cited go-to-market (GTM) strategy, exported to
Google Docs with a PDF copy. The same agents run in two implementations so they can be compared:

- **CrewAI**: a Python Flow (`src/gtm_crew/`), with a `crewai chat` chatbot.
- **n8n**: a visual workflow (`n8n/gtm_workflow.json`), generated from the same agent and task definitions.

Both implementations use one shared **MCP research server** (`src/gtm_crew/mcp_server.py`) plus **SerpAPI**
for web search, and the same Microsoft Foundry (Azure OpenAI) model deployment.

**Contents:** [Quick start](#quick-start-for-reviewers) · [Architecture](#1-architecture) ·
[Setup and configuration](#2-setup-and-configuration) · [Running](#3-running) · [Testing](#4-testing) ·
[Test runs](#5-test-runs) · [Error resolutions](#6-error-resolutions) · [n8n vs CrewAI](#7-n8n-vs-crewai) ·
[Deliverables](#8-deliverables)

---

## Quick start for reviewers

No API keys are stored in this repository, so you use your own. The steps below are ordered by
what they need. Steps 1–3 need **no keys at all**.

**1. Install** (Python 3.10–3.13 and [uv](https://docs.astral.sh/uv/getting-started/installation/)):
```bash
git clone https://github.com/sasa-lab1/crewai-market-research-agents.git
cd crewai-market-research-agents
uv sync                      # exact versions from uv.lock, into .venv
```
Without uv: `python -m venv venv`, activate it, then `pip install -e . pytest`, and drop `uv run` below.

**2. Run the free tests (no keys, no cost):**
```bash
uv run pytest                                              # 47 unit tests with mocked APIs, ~20 s
uv run python tests/check_crewai_run.py output/20261213-122634   # 16 checks on a saved CrewAI run
uv run python tests/reproducibility.py                     # fact consistency across the saved runs
```
For the MCP tools, start the server in one terminal (`uv run python -m gtm_crew.mcp_server`) and run
`bash tests/mcp_curl_tests.sh` in another (Git Bash on Windows). All 8 checks pass without a SerpAPI key:
`web_search` then returns a clear missing-key error.

**3. Look at saved results:** `output/<run_id>/` holds every agent's output, `run.log` and `metrics.json`
for each CrewAI run; `output/n8n/` holds the n8n runs. Each `05_gtm_strategy_document.pdf` is the final document.

**4. Run the agents end to end (needs keys):**
1. Copy `.env.example` to `.env`, and fill in:
   - an Azure OpenAI / Microsoft Foundry chat deployment (`AZURE_*`). This project used gpt-5-mini; with another
     model, set `LLM_CONTEXT_WINDOW` to its context window (for example 128000 for gpt-4o-mini) and the prices;
   - a SerpAPI key. The free plan (250 searches a month) is enough: a run uses at most
     `SERPAPI_MAX_SEARCHES_PER_RUN` searches (default 25).
2. Check the model connection: `uv run python test_foundry_connection.py`
3. Start the MCP server (`uv run python -m gtm_crew.mcp_server`) and leave it running.
4. In another terminal: `uv run python -m gtm_crew.main` (about 5–6 minutes, about $0.16 with gpt-5-mini),
   then `uv run python tests/check_crewai_run.py`. Or try the chatbot: `uv run crewai chat`.

Google Docs export is optional: without a Google sign-in the run skips it and still writes the markdown
document. To turn it on, follow [2.4](#24-google-docs-export-one-time). For n8n, see [2.5](#25-n8n).

If a step fails, [section 6](#6-error-resolutions) lists every error met during testing and its fix.
For example, an Azure `jailbreak` content-filter error on web pages is a false positive; see the
*Azure content filter* note in [2.3](#23-environment-variables).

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
| Retries | Flow steps: 2 attempts with exponential backoff (a content-filter block is retried once too, since a new research attempt reads different pages). SerpAPI: 4 attempts on 429/5xx. Pages: 2 quick attempts. Google API: 4 attempts. n8n nodes: 3 tries |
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
git clone https://github.com/sasa-lab1/crewai-market-research-agents.git
cd crewai-market-research-agents
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -e .                  # or: pip install -r requirements.txt
```

Or with **uv**, which installs the exact versions pinned in `uv.lock` (165 packages), plus pytest:
```bash
uv sync                           # creates .venv from uv.lock, including the dev group (pytest)
uv run gtm_crew                   # = python -m gtm_crew.main
```

### 2.3 Environment variables

Copy `.env.example` to `.env` and fill in the values.

| Variable | Required | Purpose |
|---|---|---|
| `AZURE_ENDPOINT`, `AZURE_API_KEY`, `AZURE_API_VERSION`, `AZURE_DEPLOYMENT_NAME` | yes | Microsoft Foundry deployment (Foundry portal → *Models + endpoints*) |
| `SERPAPI_API_KEY` | yes | Web search |
| `SERPAPI_MAX_SEARCHES_PER_RUN` | | Cap on paid SerpAPI searches per CrewAI run (default 25; cached searches are free). When reached, the agent is told to use `fetch_page` on known official sources instead. `0` turns web search off |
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
> it is a false positive triggered by web page text. In the new Foundry portal, create a guardrail
> (*Guardrails → Create guardrail*), set the **Jailbreak** control's action to **Annotate**, and assign the
> guardrail to your deployment. In the classic portal, attach a content filter that sets Prompt Shields to
> *annotate only*.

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
| Unit tests (mocked) | `python -m pytest` (47 tests, ~20 s, free) | SerpAPI, MCP and Google Docs with **mocked** HTTP and APIs: result parsing, caching, retries and give-up rules, error reporting, link classification, MCP tool registration and calls, Doc upload, PDF export and post-write validation, the quality-KPI formula (golden values), research retry, budget cap |
| MCP tools | `bash tests/mcp_curl_tests.sh` | Each tool with **curl** over JSON-RPC: handshake, tool list, live page, 404, DNS failure, broken-link detection and de-duplication, search, unknown tool |
| n8n nodes | `python n8n/test_nodes.py` (`--no-llm` for the free ones; a name filter runs one test) | Each node on its own, the command-line equivalent of **Execute step**: upstream nodes are replaced by fixture data (`tests/fixtures/`), downstream nodes are removed, and the node's output is checked |
| CrewAI tasks | `python -m gtm_crew.main`, then `python tests/check_crewai_run.py [output/<run_id>]` | A full run, then 16 checks on every task's output, the export, and the KPIs |
| Reproducibility | `python tests/reproducibility.py [runs…]` | Compares the facts of every pair of runs; see [5.5](#55-reproducibility) |

**Fixtures and golden outputs.**
- The n8n tests use a fixed research plan, research output, analysis and GTM plan (`tests/fixtures/`).
- The *Quality Report* test compares the node's output to golden KPI values computed from those fixtures.
- The agent tests check the structure of each agent's output.
- `tests/test_flow_logic.py` checks the quality-KPI formula against golden values for a fixed set of evidence.

**Human review.** Score the final document 1–5 on clarity, feasibility and differentiation (target ≥ 4).

---

## 5. Test runs

### 5.0 Unit tests with mocks: 47/47 passed (14 Dec 2026)

| File | Tests | Covers |
|---|---|---|
| `tests/test_research_tools.py` | 17 | SerpAPI search (parsing, cache, news engine, missing key, retry on 429/503, give up after 4 tries, no retry on 401 or on an exhausted quota, API key never in errors or logs), the per-run search budget, the CrewAI SerpAPI tool, `fetch_page` (text extraction, truncation, 404, network error, snapshot cache), `check_links` (404, HEAD→GET fallback, bot blocks, timeouts, de-duplication) |
| `tests/test_mcp_server.py` | 5 | The three MCP tools are registered with the right schemas; each tool call reaches the right function; unknown tools are rejected |
| `tests/test_gdocs.py` | 9 | Upload as a Google Doc (multipart body, conversion, folder), PDF saved, post-write validation (missing sections, lost evidence IDs, unconverted markdown), retries on Google 429/503, sign-in detection |
| `tests/test_flow_logic.py` | 9 | JSON parsing with fences or prose, quality KPIs against golden values, the `Q1 (label)` regression, research retry then stop, budget cap |
| `tests/test_reproducibility.py` | 4 | Figure normalisation and fact matching |
| `tests/test_chat_llm.py` | 3 | The `crewai chat` tool-name fix (error 11) |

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
| 20261213-184306 | 5.1 min | 390k | $0.16 | 11 | 11 | 100% | 64% | 0 | 15/16 | Run from `crewai chat` (screenshots in `docs/screenshots/`), with the 12-search budget. Source quality below target: fewer searches meant more secondary sources |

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
| Reproducibility, consistent facts across runs | ≥ 80% | **86.7%** over 3 runs; see [5.5](#55-reproducibility) |

The Google Doc export and post-write validation passed in this run.

### 5.4 n8n full runs (`python n8n/run_n8n.py`)

| Run | Latency | Tokens | Cost (exact) | Questions | Evidence | Coverage | Primary / top-tier | Broken links | Result |
|---|---|---|---|---|---|---|---|---|---|
| 20261212-224007 | 10.6 min | 97k | $0.08 | 12 | 21 | 92% | 100% | 0 | Completed, but all 37 SerpAPI calls failed (error 1) |
| **20261213-133606** | **10.0 min** | 1.10M | **$0.35** | 12 | 38 | **100%** | **89%** | **0** | All agents and KPIs passed; stopped at *Upload to Google Docs* (error 8) |
| 2026-12-13 19:23 | – | 10k | $0.01 | – | – | – | – | – | Stopped in research: MCP server not running, SerpAPI rate limit (error 9) |
| **20261213-145013** | **7.9 min** | 151k | **$0.10** | 12 | 25 | **100%** | **100%** | **0** | **Complete**: Google Doc and PDF exported, validation OK. 21 of 23 SerpAPI calls failed (monthly quota used up, error 10); the agent used MCP `fetch_page` on known sources instead |

Time per step in run 20261213-133606:

| Step | Seconds |
|---|---|
| plan | 21 |
| research | 474 |
| analyze | 26 |
| strategize | 28 |
| document | 54 |

The run used 48 model calls, 24 SerpAPI calls and 19 MCP calls, with no tool errors.

### 5.5 Reproducibility

`tests/reproducibility.py` compared the three CrewAI runs with evidence (20261212-232153, 20261213-121818
and 20261213-122634; same brief). It matches each fact to the most similar fact of the other run: same source
domain, and similar wording or a shared figure. Then it checks that the figures agree.

| Measure | Result |
|---|---|
| **Consistency**: of the facts two runs both report, the share whose figures agree (the KPI) | **86.7%** (target ≥ 80%) |
| Overlap: share of facts that another run also reports | 17% |

- **The one conflict:** Otter's Pro plan quoted per month ($16.99) in one run and per month billed annually
  ($8.33) in another. Both are correct; they use different billing bases.
- **The low overlap:** the Head Planner writes a different set of questions each run, so the runs research
  partly different topics and cite different sources. Facts that recur do agree.
- **Small sample:** only 15 facts matched across the runs, so the 86.7% rests on a small sample, and one run
  (20261212-232153) predates the prompt fixes.

To raise the overlap, reuse one research plan across runs, or ask the Head Planner for a fixed list of question
topics. Results are written to `output/reproducibility.json`.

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
| 8 | n8n | Run stopped at *Upload to Google Docs*: `Unable to sign without access token` | The Google Drive credential was imported (client ID and secret) but never signed in | In the n8n editor, open **Google Drive (GTM docs)** and click **Sign in with Google** |
| 9 | n8n | Run stopped in research: `Could not connect to your MCP server`; SerpAPI `The service is receiving too many requests from you` | The MCP server was not running; the SerpAPI plan's hourly limit was used up by the earlier runs | Start the MCP server before every run (`run_n8n.py` needs it); wait for the SerpAPI limit to reset. The search cache avoids repeat queries |
| 10 | SerpAPI | `The service is receiving too many requests from you` on most calls | The free plan's 250 searches a month were used up by the day's test runs (0 left) | Wait for the monthly reset or upgrade the plan. Runs still finish: agents fall back to MCP `fetch_page` on known sources, and the 24 h cache serves repeated searches. Use `--no-llm` node tests and the mocked unit tests, which use no searches |
| 11 | CrewAI chat | After the brief was entered: `WARNING: Function 'gtm_crew' not found in available functions`, and an empty reply; the pipeline never ran | A CrewAI bug: `crewai chat` registers the crew function as `GtmCrew`, but sends the tool to the model under the sanitized name `gtm_crew`, so the model's call is not found | `crewai chat` uses `foundry_chat_llm()`, whose function lookup also accepts the sanitized name. Verified with the real model: the call now reaches the pipeline with product, market and brief |

### 6.2 Found while building

| Symptom | Cause | Resolution |
|---|---|---|
| Azure: `Unsupported parameter: 'stop'` | gpt-5-mini rejects `stop`, and CrewAI only drops it for model names containing gpt-5 | `additional_drop_params=["stop"]` in `llm.py` |
| Azure content filter blocks a step (`jailbreak` / `indirect_attack`) | Prompt Shields flag instructions inside fetched web pages | Retried once (a new attempt reads different pages), then the run stops with a clear error message; set the Jailbreak guardrail control (Prompt Shields) to Annotate on the deployment |
| Agent tool calls timing out on slow sites | Page fetch retries exceeded the agent's 60 s tool timeout | Page fetch: 15 s timeout, 2 quick attempts |
| Live links reported as broken | Some sites reject `HEAD` (403/405) or block bots | Fall back to `GET`; count 401/403/429 as reachable |
| n8n node tests used live data instead of fixtures | `n8n execute` ignores pinned data | The test harness replaces upstream nodes with code nodes that return the fixtures |
| `n8n` not found in a terminal | Node.js was installed after the terminal opened | Open a new terminal, or add `C:\Program Files\nodejs` and `%APPDATA%\npm` to `PATH` |
| Google sign-in `redirect_uri_mismatch` | The redirect URI does not match exactly | Register `http://localhost:8085/` with its trailing slash; changes take up to 5 minutes |

---

## 7. n8n vs CrewAI

| | CrewAI | n8n |
|---|---|---|
| Run compared | 20261213-122634 | 20261213-133606 |
| Latency | **5.9 min** | 10.0 min |
| Research step | 174 s | 474 s |
| Tokens | 367k | 1.10M |
| Cost per run | $0.16 | $0.35 |
| Questions / evidence items | 10 / 20 | 12 / 38 |
| Coverage | 100% | 100% |
| Primary or top-tier sources | **94%** | 89% |
| Broken links | 0 | 0 |
| Google Doc + PDF | Exported and validated | Exported and validated in run 20261213-145013 |
| Reliability so far | After all fixes: 1 of 1 run complete. Before the fixes, 2 of 3 runs had research problems (errors 4, 5) | After the fixes: 2 of 3 runs completed every agent step. One of those stopped at the Google upload before sign-in (error 8); the third stopped because the MCP server was down (error 9) |
| Tests | 47 unit tests; 16 end-to-end checks | 14/14 node tests |
| How cost is tracked | Exact token counts per step | Estimated in the workflow; exact from `run_n8n.py` |
| Strengths | Typed state, code-level retries and validation, chatbot | Visual debugging, step-by-step execution in the editor, no code needed to change prompts |

**Findings.**
- **Results:** both reach the same coverage and 0 broken links.
- **Speed and cost:** CrewAI is about 1.7× faster and about half the cost. Most of the difference is in the
  research step: in n8n it took 474 s and most of the run's 48 model calls and 1.1M tokens.
- **Evidence:** n8n collected more evidence items (38 against 20), because it ran 12 questions against 10.
- **Ease of debugging:** n8n is easier to debug step by step in the editor. CrewAI is easier to test
  automatically and to guard in code (retries, fail-fast on empty research, typed state).

A later n8n run (20261213-145013) finished in 7.9 min for $0.10 with all KPIs met, but SerpAPI was out of
quota during it, so it is not used for the speed and cost comparison.

**Reliability:** the figures come from a single successful run of each. Repeat 2–3 runs of each to
measure reliability properly.

---

## 8. Deliverables

| Deliverable | Location |
|---|---|
| Exported n8n workflow JSON | `n8n/gtm_workflow.json` |
| CrewAI project files (uv structure) | `pyproject.toml`, `uv.lock`, `src/gtm_crew/`, `tests/` |
| Sample Google Doc output | **CrewAI:** link in `output/20261213-122634/google_doc.json`; PDF `output/20261213-122634/05_gtm_strategy_document.pdf`. **n8n:** link in `output/n8n/20261213-145013_metrics.json` (`google_doc.url`); PDF `output/n8n/20261213-145013_gtm_strategy_document.pdf` |
| CrewAI chatbot screenshots | `docs/screenshots/` (from a `crewai chat` session) |
| Documentation | This README |
| Project write-up (PDF) | `docs/project_writeup.pdf` |
