"""Rows of each gender value in the two gender lists of tugalex/data."""
import csv
import gzip
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(__file__))
from plot_style import save

DATA = os.path.join(os.path.dirname(__file__), "..", "..", "tugalex", "data")
LISTS = {"Noun exceptions": "noun_gender_exceptions.csv.gz", "Given names": "given_names.csv.gz"}
VALUES = ("m", "f", "mf", "")
LABELS = {"m": "m", "f": "f", "mf": "mf", "": "none"}


def count(file):
    with gzip.open(os.path.join(DATA, file), "rt", encoding="utf-8", newline="") as f:
        return Counter(row["gender"] for row in csv.DictReader(f))


def draw(fig, theme, data):
    ax = fig.subplots()
    width = 0.8 / len(data)
    for i, (name, counts) in enumerate(data.items()):
        xs = [j + i * width for j in range(len(VALUES))]
        bars = ax.bar(xs, [counts[LABELS[v]] for v in VALUES], width, label=name, color=theme["series"][i])
        ax.bar_label(bars, fmt="{:,.0f}", color=theme["text"], fontsize=8, padding=2)
    ax.set_xticks([j + width / 2 for j in range(len(VALUES))], [LABELS[v] for v in VALUES])
    ax.set_xlabel("gender value")
    ax.set_ylabel("rows")
    ax.legend()


if __name__ == "__main__":
    data = {name: {LABELS[v]: count(file)[v] for v in VALUES} for name, file in LISTS.items()}
    save(os.path.join(os.path.dirname(__file__), "gender-rows"), draw, data)
