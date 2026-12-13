"""Scenario check for one CrewAI run: validates every task's output in output/<run_id>/.

    python tests/check_crewai_run.py                 # latest run
    python tests/check_crewai_run.py output/<run_id>
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def latest_run() -> Path:
    runs = sorted(p for p in (ROOT / "output").glob("2*") if (p / "metrics.json").exists())
    if not runs:
        sys.exit("no completed CrewAI run found in output/")
    return runs[-1]


def checks(run: Path) -> list[tuple[str, bool, str]]:
    read = lambda name: (run / name).read_text(encoding="utf-8") if (run / name).exists() else ""  # noqa: E731
    plan, analysis, gtm, doc = (read(n) for n in ("01_research_plan.md", "03_analysis.md",
                                                  "04_gtm_plan.md", "05_gtm_strategy_document.md"))
    metrics = json.loads(read("metrics.json") or "{}")
    evidence = json.loads(read("02_research_evidence.json") or "{}")
    items = evidence.get("evidence", [])
    q = metrics.get("quality", {})
    gdoc = metrics.get("google_doc", {})
    questions = set(re.findall(r"\bQ(\d+)\b", plan))
    lower = lambda s: s.lower()  # noqa: E731

    return [
        ("plan: 8-12 research questions", 8 <= len(questions) <= 12, f"{len(questions)} questions"),
        ("research: valid JSON with evidence", bool(items), f"{len(items)} evidence items"),
        ("research: every item has an E-ID", all(re.fullmatch(r"E\d+", e.get("id", "")) for e in items), ""),
        ("research: no verified claim without URL",
         all(e.get("url") or e.get("verified") is not True for e in items), ""),
        ("analysis: competitor table + pricing matrix", analysis.count("|") > 20 and "pricing" in lower(analysis), ""),
        ("analysis: SWOT and 7P", "swot" in lower(analysis) and "7p" in lower(analysis).replace(" ", ""), ""),
        ("analysis: cites evidence IDs", bool(re.search(r"\[E\d+", analysis)), ""),
        ("gtm plan: ICPs, value prop, messaging, channels, launch",
         all(s in lower(gtm) for s in ("icp", "value proposition", "messaging", "channel", "launch")), ""),
        ("document: all sections",
         all(s in lower(doc) for s in ("executive summary", "swot", "pricing", "quality check", "references")), ""),
        ("metrics: 5 steps timed and costed",
         list(dict.fromkeys(s["step"] for s in metrics.get("steps", [])))  # a retried step appears twice
         == ["plan", "research", "analyze", "strategize", "document"]
         and all(s["seconds"] > 0 and s["prompt_tokens"] > 0 for s in metrics.get("steps", [])), ""),
        ("export: Google Doc created, PDF saved, post-write validation OK",
         bool(gdoc.get("url")) and (run / "05_gtm_strategy_document.pdf").exists()
         and gdoc.get("validation", {}).get("ok") is True,
         gdoc.get("url") or gdoc.get("error") or ("skipped: not signed in" if gdoc.get("skipped") else "no export")),
        ("KPI latency < 15 min", metrics.get("latency_min", 99) < 15, f"{metrics.get('latency_min')} min"),
        ("KPI cost within budget cap", metrics.get("total_cost_usd", 99) <= metrics.get("budget_cap_usd", 0),
         f"${metrics.get('total_cost_usd')} of ${metrics.get('budget_cap_usd')}"),
        ("KPI coverage >= 90%", q.get("coverage_pct", 0) >= 90, f"{q.get('coverage_pct')}%"),
        ("KPI primary/top-tier sources >= 80%", q.get("primary_or_top_tier_pct", 0) >= 80,
         f"{q.get('primary_or_top_tier_pct')}%"),
        ("KPI 0 broken links", q.get("broken_links") == [], f"{len(q.get('broken_links', []))} broken"),
    ]


def main() -> None:
    run = Path(sys.argv[1]) if len(sys.argv) > 1 else latest_run()
    print(f"run: {run}")
    results = checks(run)
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))
    failed = sum(not ok for _, ok, _ in results)
    print(f"----\n{len(results) - failed} passed, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
