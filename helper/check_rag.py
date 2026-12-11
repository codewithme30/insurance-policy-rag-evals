""" Check that rag.py finds the same passages as check_search.py"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rag import CONFIG, ask, col, search

questions = json.loads(Path("check_questions.json").read_text(encoding="utf-8"))
same = 0

for q in questions:
    expected = col.query(query_texts=[q["question"]], n_results=CONFIG["top_k"])["ids"][0]

    got = []
    complete = True
    for p in search(q["question"]):
        got.append(p.chunk_id)
        if not p.card and not p.page:
            complete = False

    if expected == got and complete:
        same += 1
    else:
        print(f"DIFFERENT {q['question']}")

print(f"{same} of {len(questions)} match")
print(f"Empty question: {ask('  ').text}")
print(f"Long question: {ask('x' * 501).text}")


