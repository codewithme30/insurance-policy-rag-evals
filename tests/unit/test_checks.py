"""Tests for the two plain-python checks. They need no API key and cost nothing"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from checks import check_citation, check_key_facts, has_fact
from rag import Passage, Answer

CARD = "BMO Ascend World Elite"
GOLDEN = {
    "type": "normal",
    "card": CARD,
    "pages": [36],
    "key_facts": ["4 hours"],
    "wrong_facts": ["6 hours"]
}

def make_answer(text, found_pages):
    """Create a made up answer with given pages."""
    passages = []
    for page in found_pages:
        passages.append(Passage(f"bmo-assend-p{page}-c01", "text", CARD, page, 0.3))
    return Answer("question", text, passages)


def test_whole_numbers_only():
    assert has_fact("$500", "up to $500 per person")
    assert has_fact("$1,100", "up to $1100")
    assert not has_fact("$500", "up to $5,000")
    assert not has_fact("4 hours", "after 14 hours")

def test_key_fact_present():
    assert check_key_facts(GOLDEN, "After more than 4 hours.")["passed"]

def test_key_fact_missing():
    assert not check_key_facts(GOLDEN, "After a long long delay.")["passed"]

def test_another_cards_limit_fails():
    assert not check_key_facts(GOLDEN, "After 4 hours or 6 hours for some trips.")["passed"]

def test_right_page_passes():
    answer = make_answer("After 4 hours (BMO Ascend World Elite, page 36).", [36, 40])
    assert check_citation(GOLDEN, answer)["passed"]

def test_wrong_page_fails():
    answer = make_answer("After 4 hours (BMO Ascend World Elite, page 40).", [36, 40])
    assert not check_citation(GOLDEN, answer)["passed"]

def test_page_search_never_found_fails():
    answer = make_answer("After 4 hours (BMO Ascend World Elite, page 36).", [40])
    assert not check_citation(GOLDEN, answer)["passed"]

def test_no_citation_fails():
    answer = make_answer("After 4 hours", [36])
    assert not check_citation(GOLDEN, answer)["passed"]

def test_several_pages_must_cite_all():
    GOLDEN["type"] = "several_pages"
    GOLDEN["pages"] = [36, 37]

    one = make_answer("After 4 hours (BMO Ascend World Elite, page 36).", [36, 37])
    two = make_answer("After 4 hours (BMO Ascend World Elite, page 36) (BMO Ascend World Elite, page 37).", [36, 37])

    assert not check_citation(GOLDEN, one)["passed"]
    assert check_citation(GOLDEN, two)["passed"]

