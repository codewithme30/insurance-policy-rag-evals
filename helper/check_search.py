""" Check whether search finds the right page for each question """
import json
from pathlib import Path

import chromadb
import yaml

top_k = yaml.safe_load(Path("../config.yaml").read_text(encoding="utf-8"))["top_k"]
questions = json.loads(Path("check_questions.json").read_text(encoding="utf-8"))
col = chromadb.PersistentClient(path="../chroma").get_collection("booklets")

hits = 0
for q in questions:
    found = col.query(query_texts=[q["question"]], n_results=top_k)["metadatas"][0]
    hit = any(m['card'] == q["card"] and m["page"] in q["pages"] for m in found)
    hits += hit
    print(f"{q["id"]}: {'HIT ' if hit else 'MISS'} {q['question']}")
    if not hit:
        print(f"        wanted: {q['card']}, pages {q['pages']}")
        for m in found:
            print(f"        {m['card']}, page {m['page']}")

print(f"\n{hits} of {len(questions)} found")
