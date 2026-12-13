"""Unit tests for the reproducibility check's fact matching."""

import reproducibility as rp


def fact(fid, claim, url):
    return {"id": fid, "claim": claim, "domain": url, "numbers": rp.numbers(claim),
            "words": {w for w in claim.lower().split() if len(w) > 2 and w not in rp.STOP}}


def test_numbers_normalises_figures_and_skips_years():
    assert rp.numbers("In 2026 Pro costs $1,200.00 a year or $8.33/mo; 36.2 million SMBs") == {"1200", "8.33", "36.2"}


def test_same_fact_with_same_figure_is_consistent():
    a = [fact("E1", "Otter Pro costs $8.33 per user per month billed annually", "otter.ai")]
    b = [fact("E7", "Otter's Pro plan is $8.33 per user per month (annual billing)", "otter.ai")]
    c = rp.compare(a, b)
    assert (c["matched"], c["consistent"], c["conflicts"]) == (1, 1, [])


def test_same_fact_with_different_figure_is_a_conflict():
    a = [fact("E1", "Otter Pro costs $8.33 per user per month", "otter.ai")]
    b = [fact("E2", "Otter Pro costs $16.99 per user per month", "otter.ai")]
    c = rp.compare(a, b)
    assert c["matched"] == 1 and c["consistent"] == 0 and len(c["conflicts"]) == 1


def test_facts_from_different_sources_are_not_matched():
    a = [fact("E1", "Otter Pro costs $8.33 per user per month", "otter.ai")]
    b = [fact("E2", "Otter Pro costs $8.33 per user per month", "someblog.example")]
    assert rp.compare(a, b)["matched"] == 0
