"""Check that the judge's key works, by scoring one tiny made-up answer."""
from pathlib import Path

import yaml
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, SingleTurnParams
from dotenv import load_dotenv

load_dotenv()
ROOT = Path(__file__).resolve().parent.parent
JUDGE = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))["judge_model"]

check = GEval(
    name="Greeting",
    model=JUDGE,
    threshold=0.7,
    evaluation_params=[SingleTurnParams.ACTUAL_OUTPUT],
    evaluation_steps=["Check that the answer is a friendly greeting."])

check.measure(
    LLMTestCase(input="Say hello.", 
                actual_output="Hello! Nice to meet you.")
)

print(f"Judge: {JUDGE}")
print(f"Score: {check.score}")
print(f"Reason: {check.reason}")