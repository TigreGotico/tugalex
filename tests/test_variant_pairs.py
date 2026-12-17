"""Variant pairs and false friends, checked against rows quoted by hand from the audit TSVs."""
import pytest

from tugalex import br_to_pt_map, false_friends, pt_to_br_map, variant_pairs

ALL = ("supported", "partial", "ruled", "unlabelled")


def _pair(br, pt):
    return next(p for p in variant_pairs(ALL) if p["br"] == br and p["pt"] == pt)


def test_counts_per_status():
    counts = {s: len(variant_pairs((s,))) for s in ALL}
    assert counts == {"supported": 10, "partial": 10, "ruled": 3, "unlabelled": 4}


def test_default_status_drops_unlabelled():
    assert len(variant_pairs()) == 23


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


def test_sorvete_gelado_is_ruled_for_br_to_pt_only():
    pair = _pair("sorvete", "gelado")
    assert pair["status"] == "ruled"
    assert pair["direction"] == "br-to-pt"
    assert br_to_pt_map()["sorvete"] == ["gelado"]
    assert "gelado" not in pt_to_br_map()


def test_xicara_chavena_is_ruled_in_both_directions():
    assert _pair("xícara", "chávena")["status"] == "ruled"
    assert br_to_pt_map()["xícara"] == ["chávena"]
    assert pt_to_br_map()["chávena"] == ["xícara"]


def test_suco_sumo_pair_is_removed():
    assert not any(p["br"] == "suco" or p["pt"] == "sumo" for p in variant_pairs(ALL))
    assert "suco" not in br_to_pt_map(ALL)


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
    assert len(false_friends()) == 27
    assert sum(len(v) for v in false_friends().values()) == 57
    assert {"moça", "puto", "bicha", "propina", "camisola", "banheiro", "arquivo", "ficheiro",
            "lixeira", "suco"} <= set(false_friends())


@pytest.mark.parametrize("pair", variant_pairs(ALL), ids=lambda p: f"{p['br']}-{p['pt']}")
def test_every_side_has_quote_and_source(pair):
    for side in ("br_side", "pt_side"):
        assert pair[side]["quote"].strip()
        assert pair[side]["source"]["papers"].startswith("Languages/Portuguese/")
        assert pair[side]["source"]["url"].startswith("https://dicionario.priberam.org/")


@pytest.mark.parametrize("pair", variant_pairs(ALL), ids=lambda p: f"{p['br']}-{p['pt']}")
def test_status_matches_labelled_sides(pair):
    labelled = pair["br_side"]["labelled"] + pair["pt_side"]["labelled"]
    expected = "ruled" if "ruling" in pair else ("unlabelled", "partial", "supported")[labelled]
    assert pair["status"] == expected
    assert pair["br_side"]["labelled"] == ("[Brasil" in pair["br_side"]["quote"])
    assert pair["pt_side"]["labelled"] == ("[Portugal" in pair["pt_side"]["quote"])


@pytest.mark.parametrize("pair", variant_pairs(ALL), ids=lambda p: f"{p['br']}-{p['pt']}")
def test_ruling_is_present_exactly_on_ruled_pairs(pair):
    assert ("ruling" in pair) == (pair["status"] == "ruled")
    if "ruling" in pair:
        assert pair["ruling"]["quote"].strip()
        assert pair["ruling"]["by"].strip()


def test_ruling_quote_is_the_owner_sentence():
    pair = next(p for p in variant_pairs(ALL) if p["br"] == "sorvete")
    assert pair["ruling"]["quote"].startswith("yes for all, in pt-PT lixeira is usually the outside place")


def test_pt_to_br_map_leaves_out_br_to_pt_pairs():
    assert "gelado" not in pt_to_br_map(ALL)
    assert pt_to_br_map(ALL)["chávena"] == ["xícara"]


def test_every_false_friend_sense_has_quote_and_source():
    for word, senses in false_friends().items():
        for sense in senses:
            assert sense["quote"].strip() and sense["source"]["papers"] and sense["source"]["url"], word


def test_fila_is_not_converted_to_bicha():
    assert "fila" not in br_to_pt_map()
    assert "bicha" not in pt_to_br_map()


def test_batedor_de_carteiras_pair_is_supported():
    pair = _pair("batedor de carteiras", "carteirista")
    assert pair["status"] == "supported"
    assert pair["pos"] == "loc. nominal / nome de dois géneros"
    assert pair["br_side"]["quote"] == (
        "[Brasil, Informal] Indivíduo que rouba carteiras. [Equivalente no português de Portugal: carteirista.]")
    assert pair["pt_side"]["quote"] == (
        "[Portugal] Que ou quem é ladrão de carteiras. [Equivalente no português do Brasil: punguista.]")
    assert br_to_pt_map()["batedor de carteiras"] == ["carteirista"]


@pytest.mark.parametrize("br, pt, plural_br, plural_pt", [
    ("café da manhã", "pequeno-almoço", "cafés da manhã", "pequenos-almoços"),
    ("caminhão", "camião", "caminhões", "camiões"),
    ("goleiro", "guarda-redes", "goleiros", "guarda-redes"),
])
def test_irregular_plurals(br, pt, plural_br, plural_pt):
    assert _pair(br, pt)["plural"] == {"br": plural_br, "pt": plural_pt}


PLURAL_QUOTES = {
    ("café da manhã", "br"): "Plural: cafés-da-manhã. […] Grafia alterada pelo Acordo Ortográfico de 1990: café da manhã.",
    ("café da manhã", "pt"): "Plural: pequenos-almoços |mó|.",
    ("caminhão", "br"): "A forma caminhões é [masculino plural de caminhão].",
    ("caminhão", "pt"): "A forma camiões é [masculino plural de camião].",
    ("goleiro", "br"): "A forma goleiros é [masculino plural de goleiro].",
    ("goleiro", "pt"): "nome de dois géneros e de dois números",
}


@pytest.mark.parametrize("key", PLURAL_QUOTES, ids=lambda k: f"{k[0]}-{k[1]}")
def test_plural_source_quote(key):
    pair = next(p for p in variant_pairs(ALL) if p["br"] == key[0])
    assert pair["plural_sources"][key[1]]["quote"] == PLURAL_QUOTES[key]


def test_derived_plural_has_a_note():
    pair = _pair("café da manhã", "pequeno-almoço")
    assert pair["plural_sources"]["br"]["note"].startswith("The form is derived.")


def test_only_irregular_pairs_have_a_plural():
    assert sorted(p["br"] for p in variant_pairs(ALL) if "plural" in p) == ["café da manhã", "caminhão", "goleiro"]


def test_punguista_and_batedor_map_to_carteirista():
    assert _pair("batedor de carteiras", "carteirista")["direction"] == "br-to-pt"
    assert "direction" not in _pair("punguista", "carteirista")
    assert _pair("punguista", "carteirista")["pos"] == "nome de dois géneros"
    assert _pair("punguista", "carteirista")["br_side"]["quote"] == (
        "[Brasil, Informal] Que ou quem é ladrão de carteiras. [Equivalente no português de Portugal: carteirista.]")
    assert pt_to_br_map()["carteirista"] == ["punguista"]
    assert br_to_pt_map()["punguista"] == ["carteirista"]
    assert br_to_pt_map()["batedor de carteiras"] == ["carteirista"]
