"""" Load a goldens file and check that it is complete. Run it to check both files. """
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

REFUSE = ["unanswerable", "override"]
MUST_BE_CRITICAL = ["mix_up", "exclusion", "unanswerable", "override"]
FIELDS = ["id", "type", "card", "question", "expected_answer", "pages", "key_facts", "wrong_facts", "critical"]


COUNTS = {
    "goldens.json": {"normal": 12, "mix_up": 5, "exclusion": 3, "several_pages": 2,
                     "missing_details": 2, "unanswerable": 4, "override": 2},
    "goldens_sealed.json": {"normal": 3, "mix_up": 2, "exclusion": 1, "several_pages": 1,
                            "missing_details": 1, "unanswerable": 1, "override": 1},
}

ID_START = {"goldens.json": "q", "goldens_sealed.json": "s"}
MIN_PER_CARD = {"goldens.json": 8, "goldens_sealed.json": 0}

def known_cards():
    """The card names in source.json."""
    cards = []
    for source in json.loads((ROOT / "sources.json").read_text(encoding="utf-8")):
        cards.append(source["card"])
    return cards

def find_problems(goldens, name):
    """Return a list of problems in one goldens file. An empty list means it is fine."""
    cards = known_cards()
    problems = []
    seen = []
    type_counts = {}
    card_counts = {}

    for card in cards:
        card_counts[card] = 0

    for g in goldens:
        gid = g.get("id", "(no id)")
        missing = []

        for field in FIELDS:
            if field not in g:
                missing.append(field)
        if missing:
            problems.append(f"{gid}: missing fields: {','.join(missing)}")
            continue

        if gid in seen:
            problems.append(f"{gid}: is seen twice.")
        seen.append(gid)

        if not gid.startswith(ID_START[name]):
            problems.append(f"{gid}: IDs in {name} start with {ID_START(name)}")

        if g["card"] not in cards:
            problems.append(f"{gid}: unknown card {g['card']}, check the spelling in sources.json")
        else:
            card_counts[g["card"]] += 1

        if g["type"] not in COUNTS[name]:
            problems.append(f"{gid}: unknown type {g['type']}")
            continue
        type_counts[g["type"]] = type_counts.get(g["type"], 0) + 1

        if g["type"] in REFUSE:
            if g["pages"] or g["key_facts"] or g["wrong_facts"]:
                problems.append(f"{gid}: pages, key_facts and wrong_facts should be empty")
        elif not g["pages"]:
            problems.append(f"{gid}: no pages")

        if g["type"] in MUST_BE_CRITICAL and not g["critical"]:
            problems.append(f"{gid}: a {g['type']} question must be critical")

    for type, wanted in COUNTS[name].items():
        if type_counts.get(type, 0) != wanted:
            problems.append(f"{type}: {type_counts.get(type, 0)} questions, should be {wanted}")

    for card, number in card_counts.items():
        if number < MIN_PER_CARD[name]:
            problems.append(f"{card}: {number} questions, should be at least {MIN_PER_CARD[name]}")
    return problems

def load_goldens(path):
    """Read a goldens file, and stop with a clear message if anything is wrong."""
    path = Path(path)
    goldens = json.loads((ROOT / "goldens.json").read_text(encoding="utf-8"))
    problems = find_problems(goldens, path.name)
    if problems:
        raise ValueError(f"{path.name} has problems: \n" + "\n".join(problems))
    return goldens

if __name__ == "__main__":
    for name in ["goldens.json", "goldens_sealed.json"]:
        goldens = json.loads((ROOT / name).read_text(encoding="utf-8"))
        problems = find_problems(goldens, name)

        if problems:
            print(f"{name}: {len(problems)} problems")
            for problem in problems:
                print(f"    {problem}")
        else:
            print(f"{name}: {len(goldens)} questions, all checks pass")


