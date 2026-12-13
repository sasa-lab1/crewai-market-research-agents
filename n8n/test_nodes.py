"""Test each n8n node on its own: the CLI equivalent of "Execute step" in the n8n editor.

For each node under test, this builds a copy of the workflow in which every upstream
node is pinned to fixture data (tests/fixtures) and every downstream node is removed,
so only the node under test (and its model/tool sub-nodes) actually runs. It then
runs the copy with `n8n execute` and checks the node's output.

    python n8n/test_nodes.py                    # all tests
    python n8n/test_nodes.py "Quality Report"   # tests whose name contains this text
    python n8n/test_nodes.py --no-llm           # skip tests that call the model (fast, free)

Requires: n8n on PATH, workflow credentials imported, MCP server running.
"""

import copy
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from gtm_crew.research_core import check_links  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
WORKFLOW = json.loads((ROOT / "n8n" / "gtm_workflow.json").read_text(encoding="utf-8"))
TEST_ID = "GtmNodeTest00001"
OUT_DIR = ROOT / "output" / "n8n" / "node_tests"
TMP = OUT_DIR / "_test_workflow.json"

CHAIN = ["Start", "Project Brief", "Head Planner - Plan", "Track Plan", "Research Agent", "Track Research",
         "Parse Evidence", "MCP check_links", "Quality Report", "Analyst Agent", "Track Analysis",
         "Strategy Agent", "Track Strategy", "Head Planner - Document", "Track Document", "Run Metrics",
         "Document to File", "Save Markdown"]

# ---- fixture data for every node's output ----------------------------------------

PLAN = (FIX / "research_plan.md").read_text(encoding="utf-8-sig")
RESEARCH_RAW = (FIX / "research_output.txt").read_text(encoding="utf-8-sig")
ANALYSIS = (FIX / "analysis.md").read_text(encoding="utf-8-sig")
GTM_PLAN = (FIX / "gtm_plan.md").read_text(encoding="utf-8-sig")
DOCUMENT = "# GTM Strategy\n\n" + ANALYSIS + "\n\n" + GTM_PLAN + "\n\n## References\nE1 https://otter.ai/pricing\n"
EVIDENCE = json.loads(RESEARCH_RAW.replace("```json", "").replace("```", ""))
URLS = list(dict.fromkeys(e["url"] for e in EVIDENCE["evidence"] if e["url"]))
NOW = int(time.time() * 1000)

GOLDEN_QUALITY = {  # what Quality Report must compute from the fixtures
    "questions": 4, "questions_answered_with_sources": 2, "coverage_pct": 50, "evidence_items": 4,
    "verified_with_working_link": 2, "primary_or_top_tier_pct": 100, "links_checked": 3,
    "broken_links": ["https://example.com/this-page-does-not-exist"], "unverified_ids": ["E4"],
}


def brief(**over):
    return {"product": "An AI-powered meeting notes and action-item assistant for small businesses",
            "market": "United States SMB productivity software",
            "brief": "We are launching a low-cost AI meeting assistant. Draft a GTM plan.",
            "run_id": "nodetest", "started_ms": NOW - 600_000, "max_cost_usd": 1.0,
            "price_in_per_1m": 0.25, "price_out_per_1m": 2.0, "output_dir": OUT_DIR.as_posix(), **over}


def track(step, text, minutes_ago):
    return {"step": step, "text": text, "finished_ms": NOW - minutes_ago * 60_000, "seconds": 30,
            "est_prompt_tokens": 1000, "est_completion_tokens": 500, "est_cost_usd": 0.00125,
            "total_est_cost_usd": 0.00125}


def pins(brief_over=None) -> dict:
    links = check_links(URLS)
    return {
        "Start": [{}],
        "Project Brief": [brief(**(brief_over or {}))],
        "Head Planner - Plan": [{"output": PLAN}],
        "Track Plan": [track("plan", PLAN, 9)],
        "Research Agent": [{"output": RESEARCH_RAW}],
        "Track Research": [track("research", RESEARCH_RAW, 7)],
        "Parse Evidence": [{"evidence": EVIDENCE, "evidence_json": json.dumps(EVIDENCE, indent=1),
                            "urls": URLS, "questions": ["1", "2", "3", "4"]}],
        "MCP check_links": [{"jsonrpc": "2.0", "id": 1,
                             "result": {"content": [{"type": "text", "text": json.dumps(links)}], "isError": False}}],
        "Quality Report": [{"quality": GOLDEN_QUALITY, "evidence_json": json.dumps(EVIDENCE, indent=1)}],
        "Analyst Agent": [{"output": ANALYSIS}],
        "Track Analysis": [track("analyze", ANALYSIS, 5)],
        "Strategy Agent": [{"output": GTM_PLAN}],
        "Track Strategy": [track("strategize", GTM_PLAN, 3)],
        "Head Planner - Document": [{"output": DOCUMENT}],
        "Track Document": [{**track("document", DOCUMENT, 1), "total_est_cost_usd": 0.00625}],
        "Run Metrics": [{"run_id": "nodetest", "implementation": "n8n", "inputs": {}, "latency_min": 10,
                         "total_est_cost_usd": 0.00625, "budget_cap_usd": 1.0, "quality": GOLDEN_QUALITY,
                         "steps": [], "document": DOCUMENT}],
    }


# ---- harness ------------------------------------------------------------------------

NEVER_PIN = {"Document to File"}  # outputs a file, which can't be stubbed as JSON; it runs for real


def isolate(target: str, brief_over=None) -> dict:
    """Workflow copy in which only the target node (and its model/tool sub-nodes) does real work.

    `n8n execute` ignores pinned data (that only applies to manual runs in the editor), so
    each upstream node is replaced by a Code node with the same name that returns fixture
    data. Downstream expressions such as $('Track Plan') then read the fixtures.
    Downstream nodes are removed.
    """
    wf = copy.deepcopy(WORKFLOW)
    upstream = CHAIN[:CHAIN.index(target)]
    keep = set(upstream) | {target}
    for src, outs in WORKFLOW["connections"].items():  # the target's model and tools
        for kind, lists in outs.items():
            if kind != "main" and any(c["node"] == target for c in lists[0]):
                keep.add(src)
    all_pins = pins(brief_over)
    nodes = []
    for n in wf["nodes"]:
        if n["name"] not in keep:
            continue
        n.pop("disabled", None)
        if n["name"] in upstream and n["name"] != "Start" and n["name"] not in NEVER_PIN:
            items = [{"json": j} for j in all_pins[n["name"]]]
            n = {"id": n["id"], "name": n["name"], "position": n["position"], "type": "n8n-nodes-base.code",
                 "typeVersion": 2, "parameters": {"jsCode": f"// fixture stub\nreturn {json.dumps(items)};"}}
        nodes.append(n)
    wf["nodes"] = nodes
    wf["connections"] = {
        src: {kind: [[c for c in lists[0] if c["node"] in keep]] for kind, lists in outs.items()}
        for src, outs in WORKFLOW["connections"].items() if src in keep
    }
    wf["pinData"] = {}
    wf["id"], wf["name"] = TEST_ID, f"[node test] {target}"
    return wf

def run_node(target: str, brief_over=None) -> tuple[list[dict] | None, str | None, float]:
    """Run the isolated node. Returns (output items, error message, seconds)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP.write_text(json.dumps(isolate(target, brief_over)), encoding="utf-8")
    n8n = shutil.which("n8n")
    env = {**os.environ, "N8N_RESTRICT_FILE_ACCESS_TO": str(OUT_DIR)}
    subprocess.run([n8n, "import:workflow", f"--input={TMP}"], capture_output=True, env=env)
    t0 = time.perf_counter()
    proc = subprocess.run([n8n, "execute", f"--id={TEST_ID}"], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env)
    secs = time.perf_counter() - t0
    raw = proc.stdout
    try:
        execution = json.JSONDecoder().raw_decode(raw[raw.index("\n{") + 1:])[0]
    except ValueError:
        return None, (proc.stdout + proc.stderr)[-600:], secs
    runs = execution["data"]["resultData"]["runData"].get(target, [])
    if not runs:
        err = execution["data"]["resultData"].get("error", {}).get("message", "node did not run")
        return None, err, secs
    last = runs[-1]
    if last.get("error"):
        return None, last["error"].get("message", "error"), secs
    return [{**i["json"], "_binary": i.get("binary")} for i in last["data"]["main"][0]], None, secs


# ---- tests: (name, node, uses_llm, check(output_items, error) -> None) ----------------------

def expect(cond, msg):
    if not cond:
        raise AssertionError(msg)


def t_project_brief(out, err):
    expect(not err, err)
    expect({"product", "market", "brief", "run_id", "max_cost_usd"} <= out[0].keys(), out[0].keys())


def t_track(out, err):
    expect(not err, err)
    j = out[0]
    expect(j["step"] == "plan" and j["text"] == PLAN, "text not passed through")
    expect(j["est_prompt_tokens"] > 0 and j["est_cost_usd"] > 0 and j["seconds"] > 0, j)


def t_budget_cap(out, err):
    expect(err and "Budget cap" in err, f"expected budget error, got {err!r}")


def t_parse_evidence(out, err):
    expect(not err, err)
    j = out[0]
    expect(len(j["evidence"]["evidence"]) == 4, "evidence not parsed from fenced JSON")
    expect(j["urls"] == URLS, j["urls"])
    expect(j["questions"] == ["1", "2", "3", "4"], j["questions"])


def t_check_links(out, err):
    expect(not err, err)
    r = json.loads(out[0]["result"]["content"][0]["text"])
    expect(r["checked"] == 3 and r["broken"] == ["https://example.com/this-page-does-not-exist"], r)


def t_quality(out, err):
    expect(not err, err)
    q = out[0]["quality"]
    diffs = {k: (q.get(k), v) for k, v in GOLDEN_QUALITY.items() if q.get(k) != v}
    expect(not diffs, f"differs from golden (got, expected): {diffs}")


def t_run_metrics(out, err):
    expect(not err, err)
    j = out[0]
    expect([s["step"] for s in j["steps"]] == ["plan", "research", "analyze", "strategize", "document"], j["steps"])
    expect(j["document"] == DOCUMENT and j["latency_min"] > 0, "document/latency missing")


def t_document_to_file(out, err):
    expect(not err, err)
    b = (out[0].get("_binary") or {}).get("data") or {}
    expect(b.get("fileName") == "nodetest_gtm_strategy_document.md", f"no .md file produced: {b}")


def t_save_markdown(out, err):
    expect(not err, err)
    f = OUT_DIR / "nodetest_gtm_strategy_document.md"
    expect(f.exists() and f.read_text(encoding="utf-8") == DOCUMENT, f"{f} missing or wrong content")


def t_plan_agent(out, err):
    expect(not err, err)
    text = out[0]["output"]
    qs = {q for q in __import__("re").findall(r"\bQ(\d+)\b", text)}
    expect(len(qs) >= 8, f"expected >= 8 research questions, found {len(qs)}")


def t_research_agent(out, err):
    expect(not err, err)
    raw = out[0]["output"].replace("```json", "").replace("```", "")
    ev = json.loads(raw[raw.index("{"): raw.rindex("}") + 1])
    items = ev["evidence"]
    expect(items and all(e.get("id", "").startswith("E") for e in items), "evidence items without IDs")
    expect(all(e.get("url") or e.get("verified") is False for e in items), "verified claim without URL")


def t_analyst_agent(out, err):
    expect(not err, err)
    text = out[0]["output"]
    expect("SWOT" in text and "|" in text, "missing SWOT or tables")
    expect("[E1]" in text or "[E2]" in text, "no evidence IDs cited")


def t_strategy_agent(out, err):
    expect(not err, err)
    text = out[0]["output"].lower()
    missing = [s for s in ["icp", "value proposition", "messaging", "channel", "launch"] if s not in text]
    expect(not missing, f"missing sections: {missing}")


def t_document_agent(out, err):
    expect(not err, err)
    text = out[0]["output"].lower()
    missing = [s for s in ["executive summary", "swot", "references", "quality check"] if s not in text]
    expect(not missing, f"missing sections: {missing}")


TESTS = [
    ("Project Brief sets all run inputs", "Project Brief", False, t_project_brief, None),
    ("Track Plan records latency and cost", "Track Plan", False, t_track, None),
    ("Track Plan enforces the budget cap", "Track Plan", False, t_budget_cap, {"max_cost_usd": 0.000001}),
    ("Parse Evidence parses fenced JSON", "Parse Evidence", False, t_parse_evidence, None),
    ("MCP check_links flags the broken link", "MCP check_links", False, t_check_links, None),
    ("Quality Report matches golden KPIs", "Quality Report", False, t_quality, None),
    ("Run Metrics summarises all steps", "Run Metrics", False, t_run_metrics, None),
    ("Document to File converts the document", "Document to File", False, t_document_to_file, None),
    ("Save Markdown writes the file", "Save Markdown", False, t_save_markdown, None),
    ("Head Planner - Plan writes >= 8 questions", "Head Planner - Plan", True, t_plan_agent, None),
    ("Analyst Agent builds cited tables + SWOT", "Analyst Agent", True, t_analyst_agent, None),
    ("Strategy Agent covers all GTM sections", "Strategy Agent", True, t_strategy_agent, None),
    ("Head Planner - Document has all sections", "Head Planner - Document", True, t_document_agent, None),
    ("Research Agent returns cited JSON evidence", "Research Agent", True, t_research_agent, None),
]


def main() -> None:
    args = sys.argv[1:]
    no_llm = "--no-llm" in args
    filters = [a for a in args if not a.startswith("--")]
    selected = [t for t in TESTS if (not no_llm or not t[2]) and (not filters or any(f in t[0] for f in filters))]

    results = []
    for name, node, _, check, over in selected:
        out, err, secs = run_node(node, over)
        try:
            check(out, err)
            status, detail = "PASS", ""
        except (AssertionError, KeyError, ValueError, TypeError, IndexError) as e:
            status, detail = "FAIL", f"{type(e).__name__}: {e}"[:300]
        results.append({"test": name, "node": node, "status": status, "seconds": round(secs, 1), "detail": detail})
        print(f"{status}  {name}  ({secs:.0f}s)" + (f"\n      {detail}" if detail else ""), flush=True)

    passed = sum(r["status"] == "PASS" for r in results)
    print(f"----\n{passed} passed, {len(results) - passed} failed")
    (OUT_DIR / "node_test_results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    TMP.unlink(missing_ok=True)
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
