#!/usr/bin/env python3
"""Write exports/text2spoken_pt_noun_gender.json, the Portuguese noun genders for text2spoken.

Developer tool. It needs an installed text2spoken and no network. With tugalex
installed, text2spoken takes the gender of a noun from ``get_noun_gender``, and
from the first match of its own ``gender_suffixes`` when that gives no single
gender. The file gives the same answer for each word without tugalex:

1. A word of ``masculine`` or ``feminine`` has that gender, and a word of
   ``no_gender`` has none.
2. For another word, the first match of ``gender_suffixes`` decides, then the
   first match of ``more_suffixes``. A null there means no gender.

``more_suffixes`` holds the tugalex endings that ``gender_suffixes`` lacks. The
lists hold only the words that step 2 gets wrong, and not the words of
text2spoken's ``function_words``, which it never counts. ``computed_against``
holds the text2spoken version, endings and function words that the lists
depend on.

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
    "name": "English Wiktionary, as extracted by kaikki.org",
    "url": "https://kaikki.org/dictionary/Portuguese/index.html",
    "attribution": "The contributors of the English Wiktionary, https://en.wiktionary.org",
    "changes": "Reduced to words and genders, filtered, and corrected with scripts/noun_gender_overrides.csv of "
               "https://github.com/TigreGotico/tugalex",
    "licence": "CC BY-SA 4.0",
    "licence_url": "https://creativecommons.org/licenses/by-sa/4.0/",
}
MORE_SUFFIXES = [
    ["são", "feminine"], ["sões", "feminine"], ["gem", "feminine"], ["gens", "feminine"],
    ["ise", "feminine"], ["ises", "feminine"], ["ão", None], ["ãos", None],
    ["o", "masculine"], ["os", "masculine"], ["or", "masculine"], ["ores", "masculine"],
    ["ume", "masculine"], ["umes", "masculine"],
]


def first_match(word: str, suffixes: list[list]) -> str | None:
    return next((gender for suffix, gender in suffixes if word.endswith(suffix)), None)


def gender_with_tugalex(word: str, gender_suffixes: list[list]) -> str | None:
    """The answer of text2spoken with tugalex installed."""
    listed = {"m": "masculine", "f": "feminine"}.get(tugalex.TugaLexicon.get_noun_gender(word))
    return listed or first_match(word, gender_suffixes)


def noun_lists(gender_suffixes: list[list], function_words: list[str]) -> dict[str, list[str]]:
    """The words that the endings get wrong, sorted, under the answer that is right."""
    lists: dict[str, list[str]] = {"masculine": [], "feminine": [], "no_gender": []}
    words = tugalex._noun_gender_exceptions().keys() | tugalex._listed_nouns()
    for word in sorted(words.difference(function_words)):
        gender = gender_with_tugalex(word, gender_suffixes)
        if gender != first_match(word, gender_suffixes + MORE_SUFFIXES):
            lists[gender or "no_gender"].append(word)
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
    export = {"source": SOURCE, "computed_against": against, "more_suffixes": MORE_SUFFIXES, **lists}
    OUTPUT.write_text(json.dumps(export, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"wrote {OUTPUT} ({OUTPUT.stat().st_size} bytes):", {name: len(words) for name, words in lists.items()})


if __name__ == "__main__":
    main()
