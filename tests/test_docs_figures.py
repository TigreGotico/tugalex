import importlib.util
import json
import os

DOCS_IMG = os.path.join(os.path.dirname(__file__), "..", "docs", "img")


def test_gender_rows_figure_data_matches_the_data_files():
    spec = importlib.util.spec_from_file_location("plot_gender_rows", os.path.join(DOCS_IMG, "plot_gender_rows.py"))
    plot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(plot)
    expected = {name: {plot.LABELS[v]: plot.count(file)[v] for v in plot.VALUES} for name, file in plot.LISTS.items()}
    with open(os.path.join(DOCS_IMG, "gender-rows.json"), encoding="utf-8") as f:
        assert json.load(f) == expected
