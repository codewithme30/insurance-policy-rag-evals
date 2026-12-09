""" List the pages that mention some words. Example: python find_text.py bmo-ascend 'flight delay' """

import json
import sys
from pathlib import Path

slug, words = sys.argv[1], sys.argv[2]
for page in json.loads(Path(f"../data/{slug}.json").read_text(encoding="utf-8")):
    text = " ".join(page["text"].split())
    spot = text.lower().find(words.lower())
    if spot >= 0:
        print(f"Page {page['page']}: {text[max(0, spot-40):spot+len(words)+40]}")