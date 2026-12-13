"""Generate the n8n workflow (and optionally its credentials) for the GTM pipeline.

The agents' system prompts and task instructions come from the same YAML files the
CrewAI implementation uses (src/gtm_crew/config), so both implementations run
identical agent definitions and can be compared fairly.

    python n8n/build_workflow.py                                   # writes n8n/gtm_workflow.json
    python n8n/build_workflow.py --credentials-out PATH            # also writes credentials (contains keys!)

Pipeline:
  Start -> Project Brief -> Head Planner (plan) -> Research Agent -> Parse Evidence
  -> MCP check_links -> Quality Report -> Analyst Agent -> Strategy Agent
  -> Head Planner (document) -> Run Metrics -> Save Markdown
                                            -> Google Doc (Drive import of the markdown) -> PDF -> validation
"""

import argparse
import json
import os
import re
import uuid
from pathlib import Path
from urllib.parse import urlparse

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "src" / "gtm_crew" / "config"
load_dotenv(ROOT / ".env")

WORKFLOW_ID = "GtmResearchFlow1"
GOOGLE_CHAIN = ["Run Metrics", "Build Doc Upload", "Upload to Google Docs", "Export PDF", "Save PDF",
                "Export Doc Text", "Validate Google Doc"]
FOUNDRY_CRED = {"id": "FoundryCred00001", "name": "Microsoft Foundry (GTM)"}
SERPAPI_CRED = {"id": "SerpApiCred00001", "name": "SerpAPI key (query param)"}
GOOGLE_CRED = {"id": "GoogleDriveCred1", "name": "Google Drive (GTM docs)"}
# Same OAuth client as the CrewAI export (src/gtm_crew/gdocs.py). The Google nodes are
# disabled until this file exists; add http://localhost:5678/rest/oauth2-credential/callback
# to the client's authorized redirect URIs (Web application client).
GOOGLE_CLIENT_FILE = ROOT / os.getenv("GOOGLE_OAUTH_CLIENT_FILE", "credentials/google_oauth_client.json")
GOOGLE_ON = GOOGLE_CLIENT_FILE.exists()
MCP_URL = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8000/mcp")
OUTPUT_DIR = (ROOT / "output" / "n8n").as_posix()

BRIEF = json.loads((ROOT / "briefs" / "ai_meeting_assistant.json").read_text(encoding="utf-8"))
AGENTS = yaml.safe_load((CONFIG / "agents.yaml").read_text(encoding="utf-8"))
TASKS = yaml.safe_load((CONFIG / "tasks.yaml").read_text(encoding="utf-8"))

# CrewAI placeholders -> n8n expressions
PLACEHOLDERS = {
    "product": "{{ $('Project Brief').first().json.product }}",
    "market": "{{ $('Project Brief').first().json.market }}",
    "brief": "{{ $('Project Brief').first().json.brief }}",
    "today": "{{ $now.toISODate() }}",
    "research_plan": "{{ $('Track Plan').first().json.text }}",
    "evidence_json": "{{ $('Quality Report').first().json.evidence_json }}",
    "analysis": "{{ $('Track Analysis').first().json.text }}",
    "gtm_plan": "{{ $('Track Strategy').first().json.text }}",
    "quality_report": "{{ JSON.stringify($('Quality Report').first().json.quality, null, 1) }}",
}


def to_n8n(text: str) -> str:
    out = re.sub(r"\{(\w+)\}", lambda m: PLACEHOLDERS.get(m.group(1), m.group(0)), text.strip())
    return out


def system_message(agent_key: str) -> str:
    a = AGENTS[agent_key]
    return "=" + to_n8n(f"You are {a['role'].strip()}.\n\n{a['backstory'].strip()}\n\nYour goal: {a['goal'].strip()}")


def task_prompt(task_key: str) -> str:
    t = TASKS[task_key]
    return "=" + to_n8n(t["description"]) + "\n\nExpected output:\n" + to_n8n(t["expected_output"])


# ---- node helpers --------------------------------------------------------------

nodes: list[dict] = []
connections: dict = {}


def node(name, type_, version, pos, params, **extra):
    nodes.append({"parameters": params, "name": name, "type": type_, "typeVersion": version,
                  "position": list(pos), "id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"gtm-n8n/{name}")),
                  **extra})


def link(src, dst, kind="main"):
    connections.setdefault(src, {}).setdefault(kind, [[]])[0].append({"node": dst, "type": kind, "index": 0})


RETRY = {"retryOnFail": True, "maxTries": 3, "waitBetweenTries": 5000}


def agent(name, pos, agent_key, task_key, max_iter=10):
    node(name, "@n8n/n8n-nodes-langchain.agent", 3.1, pos, {
        "promptType": "define",
        "text": task_prompt(task_key),
        "options": {"systemMessage": system_message(agent_key), "maxIterations": max_iter},
    }, **RETRY)


def track(name, pos, step, prev_tracks, input_exprs):
    """Code node after each agent: records latency and estimated tokens/cost; enforces the budget cap."""
    code = f"""// Step metrics. Token counts are ESTIMATES (chars / 4) of the main prompt and answer;
// they exclude tool results and reasoning tokens. Exact counts are in each model call's
// execution log.
const STEP = '{step}';
const brief = $('Project Brief').first().json;
const text = $json.output ?? '';
const prev = {json.dumps(prev_tracks)};
let spent = 0;
for (const n of prev) spent += $(n).first().json.est_cost_usd;
const inputChars = 3000 + [{', '.join(input_exprs)}].reduce((s, t) => s + String(t ?? '').length, 0);
const estPrompt = Math.round(inputChars / 4);
const estCompletion = Math.round(text.length / 4);
const cost = estPrompt / 1e6 * brief.price_in_per_1m + estCompletion / 1e6 * brief.price_out_per_1m;
const lastTs = prev.length ? $(prev[prev.length - 1]).first().json.finished_ms : brief.started_ms;
const now = Date.now();
if (spent + cost > brief.max_cost_usd) {{
  throw new Error(`Budget cap $${{brief.max_cost_usd}} exceeded after step ${{STEP}}`);
}}
return [{{ json: {{
  step: STEP, text, finished_ms: now, seconds: Math.round((now - lastTs) / 100) / 10,
  est_prompt_tokens: estPrompt, est_completion_tokens: estCompletion,
  est_cost_usd: cost, total_est_cost_usd: spent + cost,
}} }}];"""
    node(name, "n8n-nodes-base.code", 2, pos, {"jsCode": code})


def mcp_tool(name, pos, tools):
    node(name, "@n8n/n8n-nodes-langchain.mcpClientTool", 1.4, pos, {
        "endpointUrl": MCP_URL,
        "serverTransport": "httpStreamable",
        "include": "selected",
        "includeTools": tools,
        "options": {"timeout": 60000},
    })


# ---- build ---------------------------------------------------------------------

def build() -> dict:
    y0, y_sub = 300, 560

    node("Start", "n8n-nodes-base.manualTrigger", 1, (0, y0), {})

    node("Project Brief", "n8n-nodes-base.set", 3.4, (220, y0), {
        "assignments": {"assignments": [
            {"id": "a1", "name": "product", "type": "string", "value": BRIEF["product"]},
            {"id": "a2", "name": "market", "type": "string", "value": BRIEF["market"]},
            {"id": "a3", "name": "brief", "type": "string", "value": BRIEF["brief"]},
            {"id": "a4", "name": "run_id", "type": "string", "value": "={{ $now.toFormat('yyyyMMdd-HHmmss') }}"},
            {"id": "a5", "name": "started_ms", "type": "number", "value": "={{ Date.now() }}"},
            {"id": "a6", "name": "max_cost_usd", "type": "number", "value": 1.0},
            {"id": "a7", "name": "price_in_per_1m", "type": "number", "value": 0.25},
            {"id": "a8", "name": "price_out_per_1m", "type": "number", "value": 2.0},
            {"id": "a9", "name": "output_dir", "type": "string", "value": OUTPUT_DIR},
        ]},
        "options": {},
    })

    # Head Planner: research plan
    agent("Head Planner - Plan", (440, y0), "head_planner", "planning_task", max_iter=5)
    track("Track Plan", (660, y0), "plan", [], ["$('Project Brief').first().json.brief"])

    # Research Agent
    agent("Research Agent", (880, y0), "research_agent", "research_task", max_iter=60)
    track("Track Research", (1100, y0), "research", ["Track Plan"], ["$('Track Plan').first().json.text"])

    node("Parse Evidence", "n8n-nodes-base.code", 2, (1320, y0), {"jsCode": """// Parse the Research Agent's JSON (tolerates code fences) and collect URLs and question IDs.
const raw = $('Track Research').first().json.text;
let ev;
try {
  const s = raw.replace(/```(json)?/g, '');
  ev = JSON.parse(s.slice(s.indexOf('{'), s.lastIndexOf('}') + 1));
} catch (e) {
  ev = { evidence: [], unparsed_output: raw };
}
const plan = $('Track Plan').first().json.text;
const questions = [...new Set((plan.match(/\\bQ(\\d+)\\b/g) || []).map(q => q.slice(1)))];
const urls = [...new Set((ev.evidence || []).map(e => e.url).filter(Boolean))];
return [{ json: { evidence: ev, evidence_json: JSON.stringify(ev, null, 1), urls, questions } }];"""})

    node("MCP check_links", "n8n-nodes-base.httpRequest", 4.5, (1540, y0), {
        "method": "POST",
        "url": MCP_URL,
        "sendHeaders": True,
        "headerParameters": {"parameters": [{"name": "Accept", "value": "application/json, text/event-stream"}]},
        "sendBody": True,
        "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', "
                    "params: { name: 'check_links', arguments: { urls: $json.urls } } }) }}",
        "options": {"timeout": 120000},
    }, **RETRY)

    node("Quality Report", "n8n-nodes-base.code", 2, (1760, y0), {"jsCode": """// KPIs: coverage, source quality, broken links (same rules as the CrewAI quality_check step).
const p = $('Parse Evidence').first().json;
let links = { broken: [], checked: 0 };
try { links = JSON.parse($json.result.content[0].text); } catch (e) {}
const broken = new Set(links.broken || []);
const ev = p.evidence.evidence || [];
const good = ev.filter(e => e.verified === true && e.url && !broken.has(e.url));
// "Q3", "3" and "Q3 (pricing)" all mean question 3
const answered = new Set(good.map(e => (String(e.question || '').match(/\\d+/) || [null])[0]));
const answeredCount = p.questions.filter(q => answered.has(q)).length;
const topTier = good.filter(e => ['primary', 'top-tier'].includes(e.source_tier)).length;
const quality = {
  questions: p.questions.length,
  questions_answered_with_sources: answeredCount,
  coverage_pct: +(100 * answeredCount / Math.max(p.questions.length, 1)).toFixed(1),
  evidence_items: ev.length,
  verified_with_working_link: good.length,
  primary_or_top_tier_pct: +(100 * topTier / Math.max(good.length, 1)).toFixed(1),
  links_checked: links.checked || 0,
  broken_links: [...broken],
  unverified_ids: ev.filter(e => e.verified !== true).map(e => e.id),
};
return [{ json: { quality, evidence_json: p.evidence_json } }];"""})

    # Analyst Agent
    agent("Analyst Agent", (1980, y0), "analyst_agent", "analysis_task", max_iter=10)
    track("Track Analysis", (2200, y0), "analyze", ["Track Plan", "Track Research"],
          ["$('Quality Report').first().json.evidence_json"])

    # Strategy Agent
    agent("Strategy Agent", (2420, y0), "strategy_agent", "strategy_task", max_iter=10)
    track("Track Strategy", (2640, y0), "strategize", ["Track Plan", "Track Research", "Track Analysis"],
          ["$('Track Analysis').first().json.text"])

    # Head Planner: final document
    agent("Head Planner - Document", (2860, y0), "head_planner", "documentation_task", max_iter=8)
    track("Track Document", (3080, y0), "document",
          ["Track Plan", "Track Research", "Track Analysis", "Track Strategy"],
          ["$('Track Plan').first().json.text", "$('Quality Report').first().json.evidence_json",
           "$('Track Analysis').first().json.text", "$('Track Strategy').first().json.text"])

    node("Run Metrics", "n8n-nodes-base.code", 2, (3300, y0), {"jsCode": """// Run summary: latency, estimated cost vs budget, quality KPIs, and the final document.
const b = $('Project Brief').first().json;
const steps = ['Track Plan', 'Track Research', 'Track Analysis', 'Track Strategy', 'Track Document'].map(n => {
  const j = $(n).first().json;
  return { step: j.step, seconds: j.seconds, est_prompt_tokens: j.est_prompt_tokens,
           est_completion_tokens: j.est_completion_tokens, est_cost_usd: +j.est_cost_usd.toFixed(4) };
});
const doc = $('Track Document').first().json;
return [{ json: {
  run_id: b.run_id,
  implementation: 'n8n',
  inputs: { product: b.product, market: b.market, brief: b.brief },
  latency_min: +((Date.now() - b.started_ms) / 60000).toFixed(2),
  total_est_cost_usd: +doc.total_est_cost_usd.toFixed(4),
  budget_cap_usd: b.max_cost_usd,
  quality: $('Quality Report').first().json.quality,
  steps,
  document: doc.text,
} }];"""})

    # Outputs: Markdown file (always) and Google Docs (enable after adding a Google credential)
    node("Document to File", "n8n-nodes-base.convertToFile", 1.1, (3520, y0 - 120), {
        "operation": "toText",
        "sourceProperty": "document",
        "options": {"fileName": "={{ $json.run_id }}_gtm_strategy_document.md"},
    })
    node("Save Markdown", "n8n-nodes-base.readWriteFile", 1.1, (3740, y0 - 120), {
        "operation": "write",
        "fileName": "={{ $('Project Brief').first().json.output_dir }}/{{ $('Run Metrics').first().json.run_id }}_gtm_strategy_document.md",
        "options": {},
    })
    # Google Doc: upload the markdown to Drive and convert it to a Doc (headings, lists and
    # tables become Docs formatting), export a PDF copy, then validate what was written.
    google = dict(disabled=not GOOGLE_ON, credentials={"googleDriveOAuth2Api": GOOGLE_CRED})
    drive_auth = {"authentication": "predefinedCredentialType", "nodeCredentialType": "googleDriveOAuth2Api"}
    export_url = "=https://www.googleapis.com/drive/v3/files/{{ $('Upload to Google Docs').first().json.id }}/export"
    node("Build Doc Upload", "n8n-nodes-base.code", 2, (3520, y0 + 120), {"jsCode": r"""// Drive multipart upload body: metadata (convert to a Google Doc) + the markdown document.
const m = $json;
const boundary = 'gtm-doc-boundary';
const meta = { name: `GTM Plan - ${m.inputs.product} (n8n ${m.run_id})`, mimeType: 'application/vnd.google-apps.document' };
const body = `--${boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n${JSON.stringify(meta)}\r\n`
  + `--${boundary}\r\nContent-Type: text/markdown; charset=UTF-8\r\n\r\n${m.document}\r\n--${boundary}--`;
return [{ json: { body, boundary } }];"""}, disabled=not GOOGLE_ON)
    node("Upload to Google Docs", "n8n-nodes-base.httpRequest", 4.2, (3740, y0 + 120), {
        "method": "POST",
        "url": "https://www.googleapis.com/upload/drive/v3/files",
        **drive_auth,
        "sendQuery": True,
        "queryParameters": {"parameters": [{"name": "uploadType", "value": "multipart"},
                                           {"name": "fields", "value": "id,name,webViewLink"}]},
        "sendBody": True,
        "contentType": "raw",
        "rawContentType": "=multipart/related; boundary={{ $json.boundary }}",
        "body": "={{ $json.body }}",
        "options": {},
    }, notes="Needs the Google Drive credential: open it once and click Sign in with Google.",
         notesInFlow=True, **google, **RETRY)
    node("Export PDF", "n8n-nodes-base.httpRequest", 4.2, (3960, y0 + 120), {
        "method": "GET", "url": export_url, **drive_auth,
        "sendQuery": True,
        "queryParameters": {"parameters": [{"name": "mimeType", "value": "application/pdf"}]},
        "options": {"response": {"response": {"responseFormat": "file", "outputPropertyName": "data"}}},
    }, **google, **RETRY)
    node("Save PDF", "n8n-nodes-base.readWriteFile", 1.1, (4180, y0 + 120), {
        "operation": "write",
        "fileName": "={{ $('Project Brief').first().json.output_dir }}/{{ $('Run Metrics').first().json.run_id }}_gtm_strategy_document.pdf",
        "dataPropertyName": "data",
        "options": {},
    }, disabled=not GOOGLE_ON)
    node("Export Doc Text", "n8n-nodes-base.httpRequest", 4.2, (4400, y0 + 120), {
        "method": "GET", "url": export_url, **drive_auth,
        "sendQuery": True,
        "queryParameters": {"parameters": [{"name": "mimeType", "value": "text/plain"}]},
        "options": {"response": {"response": {"responseFormat": "text", "outputPropertyName": "doc_text"}}},
    }, **google, **RETRY)
    node("Validate Google Doc", "n8n-nodes-base.code", 2, (4620, y0 + 120), {"jsCode": r"""// Post-write validation: required sections present, no evidence IDs lost, markdown converted.
const src = $('Run Metrics').first().json.document;
const text = $json.doc_text || '';
const lower = text.toLowerCase();
const required = ['executive summary', 'competitor', 'pricing', 'swot', 'gtm plan', 'quality check', 'references'];
const ids = s => new Set(s.match(/\bE\d+\b/g) || []);
const docIds = ids(text);
const lost = [...ids(src)].filter(id => !docIds.has(id));
const missing = required.filter(r => !lower.includes(r));
const leftover = (text.match(/^\s*#{1,6}\s|\*\*\S/gm) || []).length;
const doc = $('Upload to Google Docs').first().json;
return [{ json: {
  url: doc.webViewLink, doc_id: doc.id, title: doc.name,
  pdf_path: `${$('Project Brief').first().json.output_dir}/${$('Run Metrics').first().json.run_id}_gtm_strategy_document.pdf`,
  validation: { ok: !missing.length && !lost.length && leftover === 0, missing_sections: missing,
                evidence_ids_lost: lost, unconverted_markdown_marks: leftover, doc_chars: text.length },
} }];"""}, disabled=not GOOGLE_ON)

    # Sub-nodes: model and tools
    deployment = os.getenv("AZURE_DEPLOYMENT_NAME", "<your-deployment-name>")
    node("Microsoft Foundry Chat Model", "@n8n/n8n-nodes-langchain.lmChatAzureOpenAi", 1.1, (1540, y_sub + 200), {
        "model": {"__rl": True, "mode": "id", "value": deployment},
        "modelFamily": "openai",
        "options": {"temperature": 1, "maxRetries": 2, "timeout": 300000},
    }, credentials={"azureOpenAiApi": FOUNDRY_CRED})

    node("serpapi_search", "n8n-nodes-base.httpRequestTool", 4.5, (1100, y_sub), {
        "toolDescription": "Search Google through SerpAPI. Returns result titles, links, snippets and dates. "
                           "Use specific queries; open promising results with fetch_page to read the source.",
        "method": "GET",
        "url": "https://serpapi.com/search.json",
        "authentication": "genericCredentialType",
        "genericAuthType": "httpQueryAuth",
        "sendQuery": True,
        "queryParameters": {"parameters": [
            {"name": "engine", "value": "google"},
            {"name": "q", "value": "={{ $fromAI('query', 'The Google search query', 'string') }}"},
            {"name": "num", "value": "8"},
        ]},
        "optimizeResponse": True,
        "responseType": "json",
        "dataField": "organic_results",
        "fieldsToInclude": "selected",
        "fields": "title,link,snippet,source,date",
        "options": {},
    }, credentials={"httpQueryAuth": SERPAPI_CRED}, **RETRY)

    mcp_tool("MCP Research Tools", (880, y_sub), ["fetch_page", "check_links"])
    mcp_tool("MCP fetch_page", (1980, y_sub), ["fetch_page"])
    mcp_tool("MCP check_links (Docs)", (2860, y_sub), ["check_links"])

    # Main chain
    chain = ["Start", "Project Brief", "Head Planner - Plan", "Track Plan", "Research Agent", "Track Research",
             "Parse Evidence", "MCP check_links", "Quality Report", "Analyst Agent", "Track Analysis",
             "Strategy Agent", "Track Strategy", "Head Planner - Document", "Track Document", "Run Metrics"]
    for a, b in zip(chain, chain[1:]):
        link(a, b)
    link("Run Metrics", "Document to File")
    link("Document to File", "Save Markdown")
    for a, b in zip(GOOGLE_CHAIN, GOOGLE_CHAIN[1:]):
        link(a, b)

    # Model and tools -> agents
    for a in ["Head Planner - Plan", "Research Agent", "Analyst Agent", "Strategy Agent", "Head Planner - Document"]:
        link("Microsoft Foundry Chat Model", a, "ai_languageModel")
    link("serpapi_search", "Research Agent", "ai_tool")
    link("serpapi_search", "Strategy Agent", "ai_tool")
    link("MCP Research Tools", "Research Agent", "ai_tool")
    link("MCP fetch_page", "Analyst Agent", "ai_tool")
    link("MCP check_links (Docs)", "Head Planner - Document", "ai_tool")

    for n in nodes:  # guard: an accidental '}}' in prompt text would break n8n expressions
        for key in ("text",):
            v = n["parameters"].get(key, "")
            assert v.count("{{") == v.count("}}"), f"unbalanced braces in {n['name']}"

    return {
        "id": WORKFLOW_ID,
        "name": "GTM Multi-Agent Research and Planning",
        "nodes": nodes,
        "connections": connections,
        "settings": {"executionOrder": "v1", "saveManualExecutions": True},
        "active": False,
        "pinData": {},
        "tags": [],
    }


def credentials() -> list[dict]:
    host = urlparse(os.environ["AZURE_ENDPOINT"]).hostname or ""
    return [
        {**FOUNDRY_CRED, "type": "azureOpenAiApi", "data": {
            "endpointType": "classic",
            "apiKey": os.environ["AZURE_API_KEY"],
            "resourceName": host.split(".")[0],
            "apiVersion": os.environ["AZURE_API_VERSION"],
        }},
        {**SERPAPI_CRED, "type": "httpQueryAuth", "data": {
            "name": "api_key",
            "value": os.getenv("SERPAPI_API_KEY", "missing-serpapi-key"),
        }},
        *google_credentials(),
    ]


def google_credentials() -> list[dict]:
    """The Google Drive OAuth2 credential (client ID and secret only: sign in once in the n8n editor)."""
    if not GOOGLE_ON:
        return []
    client = json.loads(GOOGLE_CLIENT_FILE.read_text(encoding="utf-8"))
    client = client.get("web") or client.get("installed")
    return [{**GOOGLE_CRED, "type": "googleDriveOAuth2Api",
             "data": {"clientId": client["client_id"], "clientSecret": client["client_secret"]}}]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "n8n" / "gtm_workflow.json"))
    ap.add_argument("--credentials-out", help="Also write n8n credentials (contains API keys; keep private)")
    args = ap.parse_args()

    Path(args.out).write_text(json.dumps(build(), indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"workflow -> {args.out} ({len(nodes)} nodes)")
    if not GOOGLE_ON:
        print(f"note: Google Doc/PDF nodes are disabled ({GOOGLE_CLIENT_FILE} not found)")
    if args.credentials_out:
        Path(args.credentials_out).write_text(json.dumps(credentials(), indent=2), encoding="utf-8")
        print(f"credentials -> {args.credentials_out}")
