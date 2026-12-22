import csv
import gzip
import importlib.util
import itertools
import json
import re
from pathlib import Path

import pytest

import tugalex

ROOT = Path(__file__).resolve().parent.parent
EXPORT = json.loads((ROOT / "exports" / "text2spoken_pt_noun_gender.json").read_text(encoding="utf-8"))
AGAINST = EXPORT["computed_against"]
LISTS = ("masculine", "feminine", "no_gender")
LISTED = {word: name for name in LISTS for word in EXPORT[name]}

spec = importlib.util.spec_from_file_location(
    "export_text2spoken_genders", ROOT / "scripts" / "export_text2spoken_genders.py")
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)


def gender(word):
    """The code of docs/datasets.md, with the file and without tugalex."""
    if word in LISTED:
        return None if LISTED[word] == "no_gender" else LISTED[word]
    for suffix, answer in AGAINST["gender_suffixes"] + EXPORT["more_suffixes"]:
        if word.endswith(suffix):
            return answer
    return None


def test_the_export_matches_the_gender_data():
    lists = script.noun_lists(AGAINST["gender_suffixes"], AGAINST["function_words"])
    assert {name: EXPORT[name] for name in LISTS} == lists, "run scripts/export_text2spoken_genders.py"
    assert EXPORT["more_suffixes"] == script.MORE_SUFFIXES
    assert EXPORT["source"] == script.SOURCE


def test_the_file_gives_the_answer_that_tugalex_gives():
    """For the nouns, for the word list with its many unlisted words, and for each ending on an unlisted stem."""
    with gzip.open(tugalex.WORDLIST_PATH, "rt", encoding="utf-8", newline="") as f:
        words = {next(iter(row.values())).lower() for row in csv.DictReader(f)}
    words |= tugalex._noun_gender_exceptions().keys() | tugalex._listed_nouns()
    words |= {"zzk" + "".join(end) for end in itertools.product("aeioumãçdghlnrstz", repeat=4)}
    words -= set(AGAINST["function_words"])
    wrong = {word for word in words if gender(word) != script.gender_with_tugalex(word, AGAINST["gender_suffixes"])}
    assert not wrong


@pytest.mark.parametrize("word, answer", [
    ("casa", "feminine"), ("dia", "masculine"), ("lei", "feminine"), ("livro", "masculine"), ("reais", "masculine"),
    # tugalex does not list these; its endings decide
    ("novos", "masculine"), ("maiores", "masculine"), ("desempregados", "masculine"), ("pulsões", "feminine"),
    ("zzkão", None),
    # a noun of both genders
    ("soprano", None),
])
def test_known_answers(word, answer):
    assert gender(word) == answer


def test_the_documented_code_runs(monkeypatch, capsys):
    page = (ROOT / "docs" / "datasets.md").read_text(encoding="utf-8")
    code, answer = re.search(r"```python\n(import json\n.*?)# (\[.*?\])\n```", page, re.S).groups()
    monkeypatch.chdir(ROOT)
    exec(code, {})
    assert capsys.readouterr().out.strip() == answer


def test_each_word_is_in_one_list_and_the_page_gives_the_counts():
    assert len(LISTED) == sum(len(EXPORT[name]) for name in LISTS)
    page = (ROOT / "docs" / "datasets.md").read_text(encoding="utf-8")
    for name in LISTS:
        assert f"- `{name}`: {len(EXPORT[name]):,} " in page
    assert f"text2spoken {AGAINST['text2spoken']}" in page
