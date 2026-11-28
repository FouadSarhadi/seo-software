"""The Persian benchmark records original strings and the owner's expectations.

Cases whose expectation is still null are deliberately not asserted: they exist to be
labelled by the owner before any default changes, not to freeze current behaviour.
"""
import json
from pathlib import Path

import pytest

from seo_analysis.analysis.fa_text import tokenize

FIXTURE = Path(__file__).parent / "fixtures" / "persian_benchmark.json"
DATA = json.loads(FIXTURE.read_text(encoding="utf-8"))
CASES = DATA["cases"]
ASSERTED = [case for case in CASES if case["expects"] is not None]


def test_the_benchmark_covers_every_required_category():
    categories = {case["category"] for case in CASES}
    assert {"brand", "half-space", "variant", "shared-query", "intent"} <= categories


def test_original_strings_are_preserved_verbatim():
    zwnj = [case for case in CASES if "\u200c" in case["original"]]
    assert zwnj, "the half-space cases must keep their zero-width non-joiner"
    # The fixture stores the original characters, not a normalised copy of them.
    assert any(case["id"] == "half-space-zwnj" for case in zwnj)


def test_owner_review_cases_are_queued_rather_than_asserted():
    pending = [case["id"] for case in CASES if case["expects"] is None]
    assert pending, "at least one case must await the owner's label"
    assert all(case["note"] for case in CASES if case["expects"] is None)


@pytest.mark.parametrize("case", ASSERTED, ids=[case["id"] for case in ASSERTED])
def test_tokenisation_matches_the_recorded_expectation(case):
    assert tokenize(case["original"]) == case["expects"]


def test_two_intents_sharing_a_token_stay_distinguishable():
    by_id = {case["id"]: case for case in CASES}
    buy, price = by_id["intent-buy"], by_id["shared-token"]
    assert set(buy["expects"]) & set(price["expects"]) == {"کفش"}
    assert buy["expects"] != price["expects"]
