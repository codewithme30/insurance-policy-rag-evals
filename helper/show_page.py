""" Show the saved text of one page. Example: python show_page.py bmo-ascend 4"""

import json
import sys
from pathlib import Path

slug, number = sys.argv[1], int(sys.argv[2])
for page in json.loads(Path(f"../data/{slug}.json").read_text(encoding="utf-8")):
    if page["page"] == number:
        print(page["text"])
        break