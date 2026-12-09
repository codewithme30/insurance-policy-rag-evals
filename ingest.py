"""Download the booklets, read them, split them and store them for search."""
import hashlib
import json
import re
import sys
from pathlib import Path

import pymupdf
import requests

DATA = Path("data")
SOURCES = Path("sources.json")


def download(source):
    """Return the path of a booklet, downloading it first if needed."""
    path = DATA / f"{source['slug']}.pdf"
    if not path.exists():
        print(f"Downloading {source['card']}")
        try:
            reply = requests.get(source["url"], timeout=60)
            content = reply.content if reply.ok else b""
        except requests.RequestException:
            content = b""
        if b"%PDF" not in content[:1024]:
            sys.exit(f"STOP: could not download {source['card']}.\n"
                     f"Open {source['url']} in your browser and save it as {path}")
        path.write_bytes(content)
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    if source["sha256"] and source["sha256"] != checksum:
        sys.exit(f"STOP: the {source['card']} booklet has changed.\n"
                 "Recheck its answers, then empty its sha256 in sources.json.")
    source["sha256"] = checksum
    return path


def clean(text):
    """Remove dotted lines and extra spaces."""
    text = re.sub(r"(\.\s*){5,}", " ", text)
    return " ".join(text.split())


def read_booklet(path):
    """Return the text of every page, with table rows kept together."""
    pages = []
    with pymupdf.open(path) as pdf:
        for number, page in enumerate(pdf, start=1):
            parts = [clean(block[4]) for block in page.get_text("blocks") if block[6] == 0]
            for table in page.find_tables().tables:
                for row in table.extract():
                    cells = [clean(cell) for cell in row if cell and cell.strip()]
                    if len(cells) > 1:
                        parts.append(" | ".join(cells))
            text = "\n\n".join(part for part in parts if part)
            if text:
                pages.append({"page": number, "text": text})
    return pages


def main():
    DATA.mkdir(exist_ok=True)
    sources = json.loads(SOURCES.read_text(encoding="utf-8"))
    for source in sources:
        pages = read_booklet(download(source))
        saved = DATA / f"{source['slug']}.json"
        saved.write_text(json.dumps(pages, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"{source['card']}: {len(pages)} pages")
    SOURCES.write_text(json.dumps(sources, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()