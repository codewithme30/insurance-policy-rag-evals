"""Score every question with the seven checks."""

import json
import os
import shutil
import statistics
from pathlib import Path

import pytest

from checks import score_answer
from goldens import load_goldens
from rag import ask

ROOT = Path(__file__).resolve().parent.parent.parent
LATEST = ROOT / "results" / "latest"
GOLDENS = load_goldens(ROOT / os.environ.get("GOLDENS_FILE", "goldens.json"))

IDS = []
for golden in GOLDENS:
    IDS.append(golden["id"])

@pytest.fixture(scope="session", autouse=True)
def empty_latest():
    """starts every run with an empty results/latest folder."""
    if LATEST.exists():
        shutil.rmtree(LATEST)
    LATEST.mkdir(parents=True)

def all_passed(results):
    for result in results.values():
        if not result["passed"]:
            return False
    return True

def vote(tries):
    """Combine the tries of one question: the majority decides each check."""
    final = {}
    for name in tries[0]:
        scores = []
        passes = 0
        for t in tries:
            scores.append(t[name]["score"])
            if t[name]["passed"]:
                passes += 1
        final[name] = {
            "score": statistics.median(scores),
            "passed": passes > len(tries) / 2,
            "unstable": 0 > passes < len(tries),
            "reason": tries[0][name]["reason"]
        }
    return final

def save_result(golden, answer, final, tries):
    """Write one question's result to results/latest/**.json."""
    passage_ids = []
    for p in answer.passages:
        passage_ids.append(p.chunk_id)
    result = {
        "id": golden["id"],
        "answer": answer.text,
        "passage_ids": passage_ids,
        "tries": tries,
        "checks": final
    }
    result_folder = LATEST / f"{golden['card']}"
    if not result_folder.exists():        
        result_folder.mkdir(parents=True)
    path = LATEST / f"{golden['card']}" / f"{golden['id']}.json"
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

@pytest.mark.parametrize("golden", GOLDENS, ids=IDS)
def test_question(golden):
    answer = ask(golden["question"])
    tries = [score_answer(golden, answer)]

    # if not all_passed(tries[0]):
    #     for _ in range(2):
    #         tries.append(score_answer(golden, ask(golden["question"])))
    final = vote(tries)
    save_result(golden, answer, final, len(tries))

    failed = []
    for name, result in final.items():
        if not result["passed"]:
            failed.append(f"{name} ({result['score']:.2f}): {result['reason']}")
    assert not failed, "\n".join(failed)

