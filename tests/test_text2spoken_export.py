import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPORT = json.loads((ROOT / "exports" / "text2spoken_pt_noun_gender.json").read_text(encoding="utf-8"))
LISTS = ("masculine", "feminine", "masculine_no_ending")


def test_the_export_matches_the_gender_data():
    script = ROOT / "scripts" / "export_text2spoken_genders.py"
    spec = importlib.util.spec_from_file_location("export_text2spoken_genders", script)
    export = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(export)
    against = EXPORT["computed_against"]
    lists = export.noun_lists(against["gender_suffixes"], against["function_words"])
    assert {name: EXPORT[name] for name in LISTS} == lists, "run scripts/export_text2spoken_genders.py"


def test_a_noun_is_in_the_list_that_its_ending_calls_for():
    assert {"dia", "dias", "mapa"} <= set(EXPORT["masculine"])
    assert {"lei", "leis", "árvore", "mulher"} <= set(EXPORT["feminine"])
    assert {"livro", "metro", "reais"} <= set(EXPORT["masculine_no_ending"])


def test_a_noun_with_a_right_ending_or_two_genders_is_in_no_list():
    listed = {word for name in LISTS for word in EXPORT[name]}
    assert sum(len(EXPORT[name]) for name in LISTS) == len(listed)
    assert not listed & {"casa", "nação", "artista", "ainda", "às"}
