"""Variant pairs and false friends, checked against rows quoted by hand from the audit TSVs."""
import pytest

from tugalex import br_to_pt_map, false_friends, pt_to_br_map, variant_pairs

ALL = ("supported", "partial", "unlabelled")


def _pair(br, pt):
    return next(p for p in variant_pairs(ALL) if p["br"] == br and p["pt"] == pt)


def test_counts_per_status():
    counts = {s: len(variant_pairs((s,))) for s in ALL}
    assert counts == {"supported": 8, "partial": 11, "unlabelled": 7}


def test_default_status_drops_unlabelled():
    assert len(variant_pairs()) == 19


def test_onibus_autocarro_is_supported():
    pair = _pair("ônibus", "autocarro")
    assert pair["status"] == "supported"
    assert pair["pos"] == "nome masculino"
    assert pair["br_side"]["source"]["papers"].endswith("priberam_ônibus.html")
    assert pair["pt_side"]["quote"].startswith("1. [Portugal] Grande veículo automóvel")


def test_cafe_da_manha_is_partial():
    pair = _pair("café da manhã", "pequeno-almoço")
    assert pair["status"] == "partial"
    assert pair["br_side"]["labelled"] and not pair["pt_side"]["labelled"]


def test_sorvete_gelado_is_unlabelled_and_off_by_default():
    assert _pair("sorvete", "gelado")["status"] == "unlabelled"
    assert "sorvete" not in br_to_pt_map()
    assert br_to_pt_map(ALL)["sorvete"] == ["gelado"]


@pytest.mark.parametrize("br, pt", [("suco", "sumo"), ("xícara", "chávena")])
def test_unlabelled_pairs_are_off_by_default(br, pt):
    assert _pair(br, pt)["status"] == "unlabelled"
    assert br not in br_to_pt_map()
    assert br_to_pt_map(ALL)[br] == [pt]


def test_goleiro_and_bilheteria_are_supported_or_partial_pairs():
    assert br_to_pt_map()["goleiro"] == ["guarda-redes"]
    assert br_to_pt_map()["bilheteria"] == ["bilheteira"]
    assert _pair("goleiro", "guarda-redes")["status"] == "partial"
    assert _pair("bilheteria", "bilheteira")["status"] == "supported"


def test_maps():
    assert br_to_pt_map()["ônibus"] == ["autocarro"]
    assert pt_to_br_map()["autocarro"] == ["ônibus"]
    assert br_to_pt_map()["tela"] == ["ecrã"]


def test_rapariga_is_a_false_friend():
    senses = false_friends()["rapariga"]
    assert [s["region_label"] for s in senses] == ["no regional label", "BR regional"]
    assert senses[1]["quote"] == "4. [Brasil: Regionalismo] Prostituta ou concubina."


def test_false_friend_words():
    assert len(false_friends()) == 22
    assert sum(len(v) for v in false_friends().values()) == 45
    assert {"moça", "puto", "bicha", "propina", "camisola", "banheiro", "arquivo", "ficheiro"} <= set(false_friends())


@pytest.mark.parametrize("pair", variant_pairs(ALL), ids=lambda p: f"{p['br']}-{p['pt']}")
def test_every_side_has_quote_and_source(pair):
    for side in ("br_side", "pt_side"):
        assert pair[side]["quote"].strip()
        assert pair[side]["source"]["papers"].startswith("Languages/Portuguese/")
        assert pair[side]["source"]["url"].startswith("https://dicionario.priberam.org/")


@pytest.mark.parametrize("pair", variant_pairs(ALL), ids=lambda p: f"{p['br']}-{p['pt']}")
def test_status_matches_labelled_sides(pair):
    labelled = pair["br_side"]["labelled"] + pair["pt_side"]["labelled"]
    assert pair["status"] == ("unlabelled", "partial", "supported")[labelled]
    assert pair["br_side"]["labelled"] == ("[Brasil" in pair["br_side"]["quote"])
    assert pair["pt_side"]["labelled"] == ("[Portugal" in pair["pt_side"]["quote"])


def test_every_false_friend_sense_has_quote_and_source():
    for word, senses in false_friends().items():
        for sense in senses:
            assert sense["quote"].strip() and sense["source"]["papers"] and sense["source"]["url"], word
