"""Reproducibility KPI: are the facts consistent across CrewAI runs of the same brief? (target >= 80%)

    python tests/reproducibility.py                       # every completed run in output/
    python tests/reproducibility.py output/A output/B ... # chosen runs

For every pair of runs, each evidence item (fact) of one run is matched to the most similar item of the
other: same source domain, and similar claim wording or a shared figure. Then:

- overlap:      share of facts that the other run also reports (how much the research repeats)
- consistency:  of the facts both runs report, the share whose figures agree (prices, percentages,
                counts). A pair with no figures in either claim counts as consistent. This is the KPI.

No LLM calls; results are also written to output/reproducibility.json.
"""

from __future__ import annotations

import itertools
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
TARGET = 80.0
STOP = set("the a an and or of to in for on with by is are as at from that this its it be was per".split())


def load_facts(run: Path) -> list[dict]:
    data = json.loads((run / "02_research_evidence.json").read_text(encoding="utf-8"))
    facts = []
    for e in data.get("evidence", []):
        claim = str(e.get("claim", ""))
        facts.append({
            "id": e.get("id"),
            "claim": claim,
            "domain": urlparse(str(e.get("url", ""))).netloc.lower().removeprefix("www."),
            "numbers": numbers(claim),
            "words": {w for w in re.findall(r"[a-z]{3,}", claim.lower()) if w not in STOP},
        })
    return facts


def numbers(text: str) -> set[str]:
    """Figures in a claim, normalised ('$1,200.00' -> '1200', '8.33' -> '8.33'); years are left out."""
    out = set()
    for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text):
        n = n.replace(",", "").rstrip(".")
        if re.fullmatch(r"(19|20)\d\d", n):        # a year, not a measured figure
            continue
        out.add(str(float(n)).removesuffix(".0"))
    return out


def similarity(a: dict, b: dict) -> float:
    if not a["domain"] or a["domain"] != b["domain"]:
        return 0.0
    jaccard = len(a["words"] & b["words"]) / max(len(a["words"] | b["words"]), 1)
    return jaccard + (0.5 if a["numbers"] & b["numbers"] else 0.0)


def compare(facts_a: list[dict], facts_b: list[dict], min_sim: float = 0.25) -> dict:
    """Match each fact in A to its most similar fact in B, then check that their figures agree."""
    matched, consistent, conflicts = 0, 0, []
    for a in facts_a:
        best = max(facts_b, key=lambda b: similarity(a, b), default=None)
        if best is None or similarity(a, best) < min_sim:
            continue
        matched += 1
        if not a["numbers"] or not best["numbers"] or a["numbers"] & best["numbers"]:
            consistent += 1
        else:
            conflicts.append({"a": f"{a['id']}: {a['claim'][:140]}", "b": f"{best['id']}: {best['claim'][:140]}"})
    return {"facts": len(facts_a), "matched": matched, "consistent": consistent, "conflicts": conflicts}


def main() -> None:
    runs = [Path(a) for a in sys.argv[1:]] or sorted(
        p for p in (ROOT / "output").glob("2*") if (p / "02_research_evidence.json").exists())
    facts = {r.name: load_facts(r) for r in runs}
    facts = {name: f for name, f in facts.items() if f}           # skip runs with no evidence
    if len(facts) < 2:
        sys.exit("need at least two runs with evidence")

    pairs, total_matched, total_consistent, total_facts = [], 0, 0, 0
    print(f"{'run A':17} {'run B':17} {'facts':>5} {'matched':>7} {'overlap':>8} {'consistent':>10}")
    for (na, fa), (nb, fb) in itertools.permutations(facts.items(), 2):
        c = compare(fa, fb)
        overlap = 100 * c["matched"] / c["facts"]
        consistency = 100 * c["consistent"] / max(c["matched"], 1)
        print(f"{na:17} {nb:17} {c['facts']:>5} {c['matched']:>7} {overlap:>7.0f}% {consistency:>9.0f}%")
        pairs.append({"run_a": na, "run_b": nb, **c, "overlap_pct": round(overlap, 1),
                      "consistency_pct": round(consistency, 1)})
        total_facts += c["facts"]
        total_matched += c["matched"]
        total_consistent += c["consistent"]

    summary = {
        "runs": list(facts),
        "overlap_pct": round(100 * total_matched / total_facts, 1),
        "consistency_pct": round(100 * total_consistent / max(total_matched, 1), 1),
        "target_pct": TARGET,
        "pairs": pairs,
    }
    (ROOT / "output" / "reproducibility.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")

    print(f"----\nruns: {len(facts)} | facts reported by another run (overlap): {summary['overlap_pct']}%")
    print(f"KPI reproducibility (figures agree among shared facts): {summary['consistency_pct']}% "
          f"(target >= {TARGET:.0f}%) -> {'PASS' if summary['consistency_pct'] >= TARGET else 'FAIL'}")
    conflicts = [(p["run_a"], p["run_b"], x) for p in pairs for x in p["conflicts"]]
    for a, b, x in conflicts[:5]:
        print(f"  conflict {a} vs {b}:\n    {x['a']}\n    {x['b']}")
    sys.exit(0 if summary["consistency_pct"] >= TARGET else 1)


if __name__ == "__main__":
    main()
