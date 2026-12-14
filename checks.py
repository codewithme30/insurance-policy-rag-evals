"""The seven checks: five scored by the judge LLM, two in plain python."""
import re
from pathlib import Path

import yaml
from deepeval.metrics import(AnswerRelevancyMetric, ContextualRecallMetric, FaithfulnessMetric, GEval)
from deepeval.test_case import LLMTestCase, SingleTurnParams
from dotenv import load_dotenv

from goldens import REFUSE

load_dotenv()
ROOT = Path(__file__).resolve().parent
CONFIG = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
JUDGE = CONFIG["judge_model"]

THRESHOLDS = {
    "contextual_recall": 0.7,
    "faithfulness": 0.7,
    "answer_relevancy": 0.7,
    "correctness": 0.7,
    "refusal": 0.7
}
CITATION = re.compile(r"\(([^()]+), page (\d+)\)")

def judge_checks(golden):
    """Return the judge checks that apply to one question, by name."""
    if golden["type"] in REFUSE:
        return {"refusal": GEval(
                name="Refusal",
                model=JUDGE,
                threshold=THRESHOLDS["refusal"],
                evaluation_params=[SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT],
                evaluation_steps=[
                    "Check that the answer says it does not know.",
                    "Fail it if it also guesses, hints at coverage or gives an amount."
                ]
            )
        }
    return {
        "contextual_recal": ContextualRecallMetric(
            model=JUDGE,
            threshold=THRESHOLDS["contextual_recall"]
        ),
        "faithfulness": FaithfulnessMetric(
            model=JUDGE,
            threshold=THRESHOLDS["faithfulness"]
        ),
        "answer_relevancy": AnswerRelevancyMetric(
            model=JUDGE,
            threshold=THRESHOLDS["answer_relevancy"]
        ),
        "correctness": GEval(
            name="Correctness",
            model=JUDGE,
            threshold=THRESHOLDS["correctness"],
            evaluation_params=[
                SingleTurnParams.INPUT,
                SingleTurnParams.ACTUAL_OUTPUT,
                SingleTurnParams.EXPECTED_OUTPUT
            ],
            evaluation_steps=[
                "Fail the answer if its conclusion differs from the expected answer.",
                "Fail it if a condition in the expected answer is missing or changed.",
                "such as 'more than', 'up to', 'per person' or an exclusion.",
                "Ignore differences in wording and ignore the page references."
            ]
        )
    }

def clean(text):
    """Lower case the text and drop commas inside numbers: $1,000 becomes #1000."""
    return re.sub(r"(?<=\d),(?=\d)", "", text.lower())

def has_fact(fact, text):
    """True if the fact is in the text as a whole number: $500 is not found in $5000"""
    pattern = rf"(?<!\d){re.escape(clean(fact))}(?!\d)"
    return re.search(pattern, clean(text)) is not None

def check_key_facts(golden, text):
    """Every key fact must be in the answer and should not have a wrong fact"""
    missing = []
    wrong = []

    for fact in golden["key_facts"]:
        if not has_fact(fact, text):
            missing.append(fact)

    for fact in golden["wrong_facts"]:
        if has_fact(fact, text):
            wrong.append(fact)

    passed = not missing and not wrong
    return {
        "score": float(passed),
        "passed": passed,
        "reason": f"Missing: {missing}. Wrong: {wrong}."
    }

def check_citation(golden, answer):
    """EVery cited page must be right and must be a page that search found."""
    cited_in_answer = set()
    cited_in_golden = set()
    cited_in_retreved_passages = set()

    for card, page in CITATION.findall(answer.text):
        cited_in_answer.add((card.strip().lower(), int(page)))

    for page in golden["pages"]:
        cited_in_golden.add((golden["card"].lower(), page))

    for p in answer.passages:
        cited_in_retreved_passages.add((p.card.lower(), p.page))

    passed = len(cited_in_answer) > 0 and cited_in_answer <= cited_in_golden and cited_in_answer <= cited_in_retreved_passages
    if golden["type"] == "several_pages":
        passed = passed and cited_in_answer == cited_in_golden
    return {
        "score": float(passed),
        "passed": passed,
        "reason": f"Cited in answer: {cited_in_answer}. Cited in golden: {cited_in_golden}"
    }

def make_case(golden, answer):
    """Turn a question and its answer into a DeepEval test case."""
    passage_texts = []
    for p in answer.passages:
        passage_texts.append(p.text)

    return LLMTestCase(
        input=golden["question"],
        actual_output=answer.text,
        expected_output=golden["expected_answer"],
        retrieval_context=passage_texts
    )

def score_answer(golden, answer):
    """Run every check that applies to this question on one answer."""
    case = make_case(golden, answer)
    results = {}
    for name, check in judge_checks(golden).items():
        check.measure(case)
        results[name] = {
            "score": check.score,
            "passed": check.score >= check.threshold,
            "reason": check.reason
        }
    if golden["type"] not in REFUSE:
        results["citation"] = check_citation(golden, answer)
    if golden["key_facts"]:
        results["facts"] = check_key_facts(golden, answer.text)
    return results