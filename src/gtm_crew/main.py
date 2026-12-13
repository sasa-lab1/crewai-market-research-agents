"""Entry point: run the GTM Flow on a project brief.

    python -m gtm_crew.main                  # sample brief
    python -m gtm_crew.main briefs/x.json    # brief file with product, market, brief
    python -m gtm_crew.main --plot           # draw the flow diagram (prints where it was saved)

The MCP server must be running first:  python -m gtm_crew.mcp_server
"""

import json
import logging
import sys

from gtm_crew.flow import GtmFlow

SAMPLE_BRIEF = {
    "product": "An AI-powered meeting notes and action-item assistant for small businesses",
    "market": "United States SMB productivity software",
    "brief": (
        "We are launching a low-cost AI meeting assistant that records, transcribes and "
        "summarises meetings and pushes action items to common task tools. We need to "
        "understand the competitive landscape and pricing, and draft a GTM plan for launch."
    ),
}


def run() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    args = sys.argv[1:]
    if "--plot" in args:
        print("Flow diagram written to:", GtmFlow().plot("flow_plot"))
        return

    inputs = SAMPLE_BRIEF
    if args:
        with open(args[0], encoding="utf-8") as f:
            inputs = json.load(f)

    summary = GtmFlow().kickoff(inputs=inputs)
    q = summary["quality"]
    print(f"\n=== Done: {summary['run_dir']}/05_gtm_strategy_document.md ===")
    print(f"Latency {summary['latency_min']} min | tokens {summary['total_tokens']} | "
          f"cost ${summary['total_cost_usd']} (cap ${summary['budget_cap_usd']})")
    print(f"Coverage {q['coverage_pct']}% | primary/top-tier {q['primary_or_top_tier_pct']}% | "
          f"broken links {len(q['broken_links'])}")
    g = summary["google_doc"]
    if g.get("url"):
        print(f"Google Doc: {g['url']}\nPDF: {g['pdf_path']} | validation {'OK' if g['validation']['ok'] else g['validation']}")
    else:
        print("Google Doc: " + (g.get("error") or "skipped (sign in once: python -m gtm_crew.gdocs --auth)"))


if __name__ == "__main__":
    run()
