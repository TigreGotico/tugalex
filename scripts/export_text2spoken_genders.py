#!/usr/bin/env python3
"""Write exports/text2spoken_pt_noun_gender.json, the noun genders that text2spoken cannot read from an ending.

Developer tool. It needs an installed text2spoken and no network. text2spoken
gives a Portuguese noun the gender of the first ending of its
``gender_suffixes`` that matches, and reads a number as masculine when none
matches. The file lists each noun of one gender that this rule misses:

- ``masculine``: an ending gives the feminine ("o dia").
- ``feminine``: no ending matches, or one gives the masculine ("a lei").
- ``masculine_no_ending``: no ending matches ("o livro"). The masculine default
  is right, but only the list says that the word is a noun.

A noun of both genders is left out, and so are the words of text2spoken's
``function_words``, which it never counts. ``computed_against`` holds the
text2spoken version, endings and function words that the lists depend on.

    python scripts/export_text2spoken_genders.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import tugalex  # noqa: E402

OUTPUT = REPO_ROOT / "exports" / "text2spoken_pt_noun_gender.json"
SOURCE = {
    "name": "English Wiktionary, as extracted by kaikki.org, with the overrides of scripts/noun_gender_overrides.csv",
    "url": "https://kaikki.org/dictionary/Portuguese/index.html",
    "licence": "CC BY-SA 4.0",
}


def noun_lists(gender_suffixes: list[list[str]], function_words: list[str]) -> dict[str, list[str]]:
    """The three noun lists for the given endings, each one sorted."""
    lists: dict[str, list[str]] = {"masculine": [], "feminine": [], "masculine_no_ending": []}
    words = tugalex._noun_gender_exceptions().keys() | tugalex._listed_nouns()
    for word in sorted(words.difference(function_words)):
        gender = {"m": "masculine", "f": "feminine"}.get(tugalex.TugaLexicon.get_noun_gender(word))
        by_ending = next((g for suffix, g in gender_suffixes if word.endswith(suffix)), None)
        if gender and gender != by_ending:
            lists["masculine_no_ending" if gender == "masculine" and by_ending is None else gender].append(word)
    return lists


def main() -> None:
    from importlib.metadata import version

    from text2spoken.lang.pt import DATA

    against = {
        "text2spoken": version("text2spoken"),
        "gender_suffixes": [list(pair) for pair in DATA["gender_suffixes"]],
        "function_words": list(DATA["function_words"]),
    }
    lists = noun_lists(against["gender_suffixes"], against["function_words"])
    OUTPUT.parent.mkdir(exist_ok=True)
    export = {"source": SOURCE, "computed_against": against, **lists}
    OUTPUT.write_text(json.dumps(export, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"wrote {OUTPUT} ({OUTPUT.stat().st_size} bytes):", {name: len(words) for name, words in lists.items()})


if __name__ == "__main__":
    main()
