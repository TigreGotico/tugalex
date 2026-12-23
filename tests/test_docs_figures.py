import csv
import gzip
import importlib.util
import json
import os

import tugalex

DOCS_IMG = os.path.join(os.path.dirname(__file__), "..", "docs", "img")


def test_gender_rows_figure_data_matches_the_data_files():
    spec = importlib.util.spec_from_file_location("plot_gender_rows", os.path.join(DOCS_IMG, "plot_gender_rows.py"))
    plot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(plot)
    expected = {name: {plot.LABELS[v]: plot.count(file)[v] for v in plot.VALUES} for name, file in plot.LISTS.items()}
    with open(os.path.join(DOCS_IMG, "gender-rows.json"), encoding="utf-8") as f:
        assert json.load(f) == expected


def test_the_pages_give_the_counts_of_the_noun_data():
    def rows(path):
        with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
            return sum(1 for _ in csv.DictReader(f))

    pages = {name: open(os.path.join(DOCS_IMG, "..", name), encoding="utf-8").read()
             for name in ("datasets.md", "index.md")}
    with open(os.path.join(DOCS_IMG, "gender-rows.json"), encoding="utf-8") as f:
        nouns = json.load(f)["Noun exceptions"]
    alt = f"{nouns['m']:,} masculine, {nouns['f']:,} feminine, {nouns['mf']:,} both genders, {nouns['none']:,} none"
    assert all(alt in page for page in pages.values())
    for value in ("m", "f", "mf"):
        assert f"| {value} | {nouns[value]:,} |" in pages["datasets.md"]
    assert f"| empty | {nouns['none']:,} |" in pages["datasets.md"]
    for path in (tugalex.NOUN_GENDER_PATH, tugalex.LISTED_NOUNS_PATH):
        assert f"{rows(path):,} rows" in pages["datasets.md"]
