"""Answer questions about the booklets. For now it only finds the passages."""

import sys
from dataclasses import dataclass
from pathlib import Path

import anthropic
import chromadb
import yaml
from dotenv import load_dotenv

load_dotenv()
ROOT = Path(__file__).resolve().parent
CONFIG = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
PROMPT = (ROOT / "prompt.txt").read_text(encoding="utf-8")
MAX_LENGTH = 500

col = chromadb.PersistentClient(path=str(ROOT / "chroma")).get_collection("booklets")
client = anthropic.Anthropic()

@dataclass
class Passage:
    chunk_id: str
    text: str
    card: str
    page: int
    distance: float

@dataclass
class Answer:
    question: str
    text: str
    passages: list[Passage]

def search(question, card=None):
    """"Return the closest passages, from one card only if a card is given."""
    where = None
    if card:
        where = {"card": card}
    found = col.query(query_texts=[question], n_results=CONFIG["top_k"], where=where)

    ids = found["ids"][0]
    texts = found["documents"][0]
    tags = found["metadatas"][0]
    distances = found["distances"][0]

    passages = []
    for i in range(len(ids)):
        passages.append(Passage(ids[i], texts[i], tags[i]["card"], tags[i]["page"], distances[i]))
    return passages

def fill_prompt(question, passages):
    """Put the question and passages into the prompt.txt"""
    wrapped = []
    for p in passages:
        wrapped.append(f'<passage card="{p.card}" page="{p.page}">\n{p.text}\n</passage>')
    filled = PROMPT.replace("{passages}", "\n\n".join(wrapped))
    return filled.replace("{question}", question)

def write_answer(question, passages):
    """Ask LLM to write the answer from the passages."""
    replay = client.messages.create(
        model=CONFIG["answer_model"],
        max_tokens=2000,
        messages=[{"role": "user", "content": fill_prompt(question, passages)}]
    )

    for block in replay.content:
        if block.type == "text":
            return block.text.strip()
    return ""

def ask(question: str, card: str | None = None) -> Answer:
    """Find the passages for a question and write the answer."""
    question = question.strip()
    if not question:
        return Answer(question, "Please type a question.", [])
    if len(question) > MAX_LENGTH:
        return Answer(question, f"Please keep your question under {MAX_LENGTH} characters.", [])

    passages = search(question, card)
    return Answer(question, write_answer(question, passages), passages)

if __name__ == "__main__":
    answer = ask(sys.argv[1])
    print(answer.text)
    for p in answer.passages:
        print(f"{p.distance:.2f}    {p.card}    page: {p.page}  '{p.chunk_id}'")


