"""Run the n8n workflow from the command line and record exact metrics.

    python n8n/run_n8n.py

Runs `n8n execute`, then reads the execution data for exact token usage (from the
Microsoft Foundry Chat Model calls), tool-call counts and errors, and writes
output/n8n/<run_id>_metrics.json in the same shape as the CrewAI metrics.json.
The in-workflow cost figures are estimates; these are exact.
Requires the MCP server to be running (python -m gtm_crew.mcp_server).
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output" / "n8n"
WORKFLOW_ID = "GtmResearchFlow1"
PRICE_IN = float(os.getenv("PRICE_INPUT_PER_1M", "0.25"))
PRICE_OUT = float(os.getenv("PRICE_OUTPUT_PER_1M", "2.00"))
TOOL_NODES = ["serpapi_search", "MCP Research Tools", "MCP fetch_page", "MCP check_links (Docs)"]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    n8n = shutil.which("n8n") or sys.exit("n8n not found on PATH")
    env = {**os.environ, "N8N_RESTRICT_FILE_ACCESS_TO": str(OUT)}
    proc = subprocess.run([n8n, "execute", f"--id={WORKFLOW_ID}"], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env)
    raw = proc.stdout
    try:
        start = raw.index("\n{") + 1
        execution = json.JSONDecoder().raw_decode(raw[start:])[0]
    except ValueError:
        sys.exit(f"Could not read execution output (exit {proc.returncode}):\n{raw[-2000:]}\n{proc.stderr[-2000:]}")

    run_data = execution["data"]["resultData"]["runData"]
    error = execution["data"]["resultData"].get("error")

    usage = [r["data"]["ai_languageModel"][0][0]["json"].get("tokenUsage") or {}
             for r in run_data.get("Microsoft Foundry Chat Model", []) if r.get("data")]
    prompt = sum(u.get("promptTokens", 0) for u in usage)
    completion = sum(u.get("completionTokens", 0) for u in usage)

    tools = {}
    for name in TOOL_NODES:
        runs = run_data.get(name, [])
        errs = [r["error"].get("message", "")[:200] for r in runs if r.get("error")]
        tools[name] = {"calls": len(runs), "errors": len(errs), "error_samples": errs[:3]}

    metrics_node = run_data.get("Run Metrics")
    wf = metrics_node[0]["data"]["main"][0][0]["json"] if metrics_node else {}
    run_id = wf.get("run_id", execution.get("startedAt", "unknown").replace(":", ""))
    gdoc_node = run_data.get("Validate Google Doc")
    gdoc = gdoc_node[0]["data"]["main"][0][0]["json"] if gdoc_node and gdoc_node[0].get("data") else {}

    summary = {
        "implementation": "n8n",
        "run_id": run_id,
        "status": execution.get("status"),
        "error": error.get("message") if error else None,
        "started_at": execution.get("startedAt"),
        "stopped_at": execution.get("stoppedAt"),
        "latency_min": wf.get("latency_min"),
        "model_calls": len(usage),
        "total_tokens": prompt + completion,
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "total_cost_usd": round(prompt / 1e6 * PRICE_IN + completion / 1e6 * PRICE_OUT, 4),
        "in_workflow_estimate_usd": wf.get("total_est_cost_usd"),
        "budget_cap_usd": wf.get("budget_cap_usd"),
        "quality": wf.get("quality"),
        "steps": wf.get("steps"),
        "tools": tools,
        "google_doc": gdoc or None,
    }
    path = OUT / f"{run_id}_metrics.json"
    path.write_text(json.dumps(summary, indent=1), encoding="utf-8")

    print(f"status {summary['status']} | latency {summary['latency_min']} min | "
          f"tokens {summary['total_tokens']} | cost ${summary['total_cost_usd']}")
    if summary["quality"]:
        q = summary["quality"]
        print(f"coverage {q['coverage_pct']}% | primary/top-tier {q['primary_or_top_tier_pct']}% | "
              f"broken links {len(q['broken_links'])}")
    for name, t in tools.items():
        print(f"  {name}: {t['calls']} calls, {t['errors']} errors")
    if gdoc:
        v = gdoc.get("validation", {})
        print(f"Google Doc: {gdoc.get('url')}\nPDF: {gdoc.get('pdf_path')} | validation "
              + ("OK" if v.get("ok") else json.dumps(v)))
    else:
        print("Google Doc: not created (see error above)")
    print(f"metrics -> {path}")
    if summary["status"] != "success":
        sys.exit(1)


if __name__ == "__main__":
    main()
