"""Download the booklets, read them, split them and store them for search."""
import hashlib
import json
import re
import sys
from pathlib import Path

import chromadb
import pymupdf
import requests
import yaml
from tokenizers import Tokenizer

DATA = Path("data")
SOURCES = Path("sources.json")

CONFIG = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
SIZE = CONFIG.get("chunk_tokens")
OVERLAP = CONFIG.get("chunk_overlap")

tokenizer = Tokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
tokenizer.no_truncation()
tokenizer.no_padding()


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
    text = re.sub(r"([^\w\s]|_)\1{4,}", " ", text)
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

def count(text):
    """Count the tokens MiniLM sees in some text."""
    return len(tokenizer.encode(text).ids)

def pieces(text):
    """Break text into paragraphs, or sentences or groups of words."""
    limit = SIZE - OVERLAP
    for paragraph in text.split("\n\n"):
        if count(paragraph) <= limit:
            yield paragraph
            continue
        for sentence in re.split(r"(?<=[.;:])\s+", paragraph):
            if count(sentence) <= limit:
                yield sentence
                continue
            words = sentence.split()
            for start in range(0, len(words), 60):
                yield " ".join(words[start:start + 60])

def split_page(text):
    """Pack the pieces into chunks that overlap by a few words"""
    repeat = max(1, OVERLAP * 3 // 4)
    chunks, current = [], ""
    for piece in pieces(text):
        if current and count(f"{current}\n{piece}") > SIZE:
            chunks.append(current)
            current = " ".join(current.split()[-repeat:])
        current = f"{current}\n{piece}".strip()
    if current:
        chunks.append(current)
    return chunks

def make_chunks(source, pages):
    """Split every page and tag each chunk with where it came from."""
    chunks = []
    for page in pages:
        for number, text in enumerate(split_page(page["text"]), start=1):
            chunks.append({
                "id": f"{source['slug']}-p{page['page']}-c{number:02}",
                "text": text,
                "tags": {"card": source['card'], "bank": source["bank"], "page": page['page']}
            })
    return chunks

def store(chunks):
    """Replace everything in the search index with these chunks."""
    client = chromadb.PersistentClient(path="chroma")
    client.get_or_create_collection("booklets")
    client.delete_collection("booklets")
    col = client.create_collection(
        "booklets", configuration= {"hnsw": {"space": "cosine"}})
    col.add(
        ids = [c["id"] for c in chunks],
        documents=[c["text"] for c in chunks],
        metadatas=[c["tags"] for c in chunks])
    return col.count()

def main():
    DATA.mkdir(exist_ok=True)
    sources = json.loads(SOURCES.read_text(encoding="utf-8"))
    all_chunks = []
    for source in sources:
        pages = read_booklet(download(source))
        saved = DATA / f"{source['slug']}.json"
        saved.write_text(json.dumps(pages, indent=2, ensure_ascii=False), encoding="utf-8")
        chunks = make_chunks(source, pages)
        print(f"{source['card']}: {len(pages)} pages")
        all_chunks += chunks
    SOURCES.write_text(json.dumps(sources, indent=2) + "\n", encoding="utf-8")
    print(f"Longest chunk: {max(count(c['text']) for c in all_chunks)} tokens")
    print("Storing the chunks. This can take a minute or two.")
    print(f"Made {len(all_chunks)} chunks and stored {store(all_chunks)}")


if __name__ == "__main__":
    main()