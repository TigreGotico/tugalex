#!/usr/bin/env python3
"""List the nouns that tugalex marks ``mf``, with the gender of their usual sense from two sources.

Developer tool (no network). ``scripts/build_noun_gender.py`` gives a word the
union of the genders of all its English Wiktionary noun entries, so one rare
sense of the other gender makes a noun ``mf`` ("o coração", the heart, beside
"a coração", the blushing). This script reads two sources for each ``mf``
word:

* Wiktionary: the gender of the first noun entry of the word (or, for a plural
  or a gendered form, of the first entry that lists it) in a local kaikki.org
  dump. Wiktionary puts the main etymology and sense first.
* Priberam: the category of the first sense, as the ``description`` meta tag of
  a saved page gives it ("Significado de coração, nome masculino: ..."). The
  pages come from the papers library, one ``priberam_<lemma>.html`` per word.

A row gets the verdict ``change`` when both sources give the same single
gender, ``keep`` when one source gives ``mf`` and the other does not
contradict it, ``candidate`` when only one source gives a single gender or
the sources disagree, and ``none`` when no source has a gender. Output is a
TSV with a ``word, wiktionary, priberam, lemma, verdict`` header::

    python scripts/audit_mf_nouns.py --source kaikki-Portuguese.jsonl.gz --papers <dir> --output audit.tsv
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_noun_gender import FORM_TAGS, entry_genders, keep  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
EXCEPTIONS = REPO_ROOT / "tugalex" / "data" / "noun_gender_exceptions.csv.gz"
META = re.compile(r'<meta name="description" content="Significado de ([^,"]+), ([^:"]+):')


def mf_words() -> list[str]:
    with gzip.open(EXCEPTIONS, "rt", encoding="utf-8", newline="") as f:
        return [row["word"] for row in csv.DictReader(f) if row["gender"] == "mf"]


def gender_code(genders: set[str]) -> str:
    return "mf" if genders == {"m", "f"} else next(iter(genders))


def wiktionary_first(source: Path, words: set[str]) -> tuple[dict[str, str], dict[str, str]]:
    """The gender of the first noun entry that gives each word, and the lemma of each form."""
    first: dict[str, str] = {}
    lemma: dict[str, str] = {}
    with gzip.open(source, "rt", encoding="utf-8") as f:
        for line in f:
            entry = json.loads(line)
            if entry.get("pos") != "noun":
                continue
            genders = entry_genders(entry)
            if not genders:
                continue
            word = entry.get("word", "")
            if word in words and word not in first:
                first[word] = gender_code(genders)
                lemma[word] = word
            for form in entry.get("forms", []):
                name, tags = form.get("form"), set(form.get("tags", []))
                if name not in words or name in first or not tags or not tags <= FORM_TAGS:
                    continue
                if "feminine" in tags:
                    first[name] = "f"
                elif "masculine" in tags:
                    first[name] = "m"
                elif "plural" in tags:
                    first[name] = gender_code(genders)
                else:
                    continue
                lemma[name] = word
    return first, lemma


def priberam_category(category: str) -> str | None:
    """The noun gender in a Priberam category line, or None if it names no noun."""
    noun = next((part for part in re.split(r" e (?=nome)", category) if part.startswith("nome")), None)
    if noun is None:
        return None
    if "dois géneros" in noun or ("masculino" in noun and "feminino" in noun):
        return "mf"
    if "masculino" in noun:
        return "m"
    if "feminino" in noun:
        return "f"
    return None


def priberam_pages(papers: Path) -> dict[str, str]:
    """The noun gender of the first sense of each saved Priberam page, by lemma."""
    genders = {}
    for page in papers.rglob("priberam_*.html"):
        match = META.search(page.read_text(encoding="utf-8", errors="replace"))
        if match and match[1] == page.stem.removeprefix("priberam_"):
            gender = priberam_category(match[2])
            if gender:
                genders[match[1]] = gender
    return genders


def verdict(wikt: str, prib: str) -> str:
    if wikt and wikt == prib and wikt != "mf":
        return "change"
    if "mf" in (wikt, prib) and not (wikt and prib and wikt != prib):
        return "keep"
    if wikt or prib:
        return "candidate"
    return "none"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, required=True, help="local kaikki.org Portuguese JSONL dump (.gz)")
    parser.add_argument("--papers", type=Path, required=True, help="folder with saved priberam_<word>.html pages")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    words = [w for w in mf_words() if keep(w)]
    first, lemma = wiktionary_first(args.source, set(words))
    pages = priberam_pages(args.papers)
    rows = []
    for word in words:
        wikt = first.get(word, "")
        prib = pages.get(lemma.get(word, word), "")
        rows.append((word, wikt, prib, lemma.get(word, ""), verdict(wikt, prib)))
    with open(args.output, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(["word", "wiktionary", "priberam", "lemma", "verdict"])
        writer.writerows(rows)
    counts = {v: sum(1 for r in rows if r[4] == v) for v in ("change", "keep", "candidate", "none")}
    print(f"{len(words)} mf words in, {len(pages)} Priberam pages read, {len(rows)} rows out: {counts}")


if __name__ == "__main__":
    main()
