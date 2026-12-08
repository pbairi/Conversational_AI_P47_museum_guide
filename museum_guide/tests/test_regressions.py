"""Regression tests for bugs found by scripts/probe_dialogue_edges.py (D2, D6)."""
from museum_guide import nlu


def test_R1_topics_stop_at_but_clause():                      # found by probe D2
    assert nlu.extract_topics("astronomy but I hate ships") == ["astronomy"]


def test_R2_ordinal_without_prior_list_asks_for_clarification(make_guide, record):   # found by probe D6
    g = make_guide()
    r = record("tell me about the second one", g.handle("tell me about the second one"))
    assert r.trace["intent"] == "detail" and "Which exhibit do you mean" in r.text and "[E" not in r.text
