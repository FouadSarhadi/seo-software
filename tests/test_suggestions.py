"""The suggestion layer must never invent evidence it did not observe."""
import json

from seo_analysis.analysis.suggestions import build_suggestions


def _run(tmp_path, *, checks=None, findings=None):
    directory = tmp_path / "run"
    directory.mkdir()
    if checks is not None:
        (directory / "checks.json").write_text(json.dumps({"schema_version": 1, "rows": checks}), encoding="utf-8")
    if findings is not None:
        (directory / "findings.json").write_text(
            json.dumps({"schema_version": 1, "findings": findings}), encoding="utf-8")
    return directory


def test_an_observed_error_destination_produces_a_broken_link_card(tmp_path):
    directory = _run(tmp_path, checks=[
        {"check": "broken-links", "url": "https://example.org/a", "evidence": "page-000001",
         "observation": "observed-http-error", "value": 404, "target": "https://example.org/gone"}])
    cards = build_suggestions(directory)
    assert len(cards) == 1
    card = cards[0]
    assert card["kind"] == "Broken internal link"
    assert card["entities"] == ["https://example.org/a", "https://example.org/gone"]
    assert "observed returning 404" in card["facts"][1]
    assert card["uncertainty"] and card["alternatives"] and card["next_check"]


def test_an_unobserved_destination_cannot_produce_a_confirmed_error(tmp_path):
    # checks.py emits "links" with an unobserved state and never emits broken-links for it.
    directory = _run(tmp_path, checks=[
        {"check": "links", "url": "https://example.org/a", "evidence": "page-000001",
         "observation": "unobserved", "value": "", "target": "https://example.org/never-fetched"}])
    assert build_suggestions(directory) == []


def test_noindex_and_overlap_cards_carry_their_uncertainty(tmp_path):
    directory = _run(tmp_path, findings=[
        {"category": "warning", "rule": "seo.noindex", "detail": "meta robots noindex",
         "evidence_ids": ["page-000002"], "urls": ["https://example.org/private"]},
        {"category": "review", "rule": "content.overlap", "detail": "shared heading, 82% similar text",
         "evidence_ids": ["page-000003", "page-000004"],
         "urls": ["https://example.org/one", "https://example.org/two"]}])
    cards = {card["kind"]: card for card in build_suggestions(directory)}
    noindex = cards["Noindex needs confirmation"]
    assert noindex["entities"] == ["https://example.org/private"]
    assert "deliberate" in noindex["uncertainty"]
    assert "Confirm ranking intent" in noindex["next_check"]
    overlap = cards["Possible overlap pair"]
    assert overlap["entities"] == ["https://example.org/one", "https://example.org/two"]
    assert "does not prove" in overlap["uncertainty"]
