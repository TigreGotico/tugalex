"""The four pairs that the repository owner ruled: videogame, pedestre, abacaxi and garota."""
import html
import re
from pathlib import Path

import pytest

from tugalex import (br_to_pt_map, false_friend_equivalent, false_friend_equivalent_plural,
                     false_friend_gender, false_friends, pt_to_br_map, variant_pairs)

PAPERS = Path.home() / "Vault" / "TigreGotico" / "Papers"
ALL = ("supported", "partial", "ruled", "unlabelled")
BY = "repository owner, native pt-PT speaker"
WORDS = ("pedestre", "abacaxi", "garota")


def _page_text(relative):
    raw = (PAPERS / relative).read_text(encoding="utf-8")
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    text = re.sub(r"\s+", " ", text)
    return re.sub(r"(\[[^\]]+\])(?: •)? \1", r"\1", text)


def _equivalent(word, context=()):
    return false_friend_equivalent(word, "pt-BR", "pt-PT", context=context)


def test_videogame_videojogo_is_ruled_in_both_directions():
    pair = next(p for p in variant_pairs(ALL) if p["br"] == "videogame")
    assert (pair["pt"], pair["pos"], pair["status"]) == ("videojogo", "nome masculino", "ruled")
    assert "direction" not in pair
    assert br_to_pt_map()["videogame"] == ["videojogo"]
    assert pt_to_br_map()["videojogo"] == ["videogame"]


def test_videogame_ruling_stores_the_quote_and_the_question():
    pair = next(p for p in variant_pairs(ALL) if p["br"] == "videogame")
    assert pair["ruling"]["by"] == BY
    assert pair["ruling"]["quote"] == "agree with the 4"
    assert "videogame to videojogo" in pair["ruling"]["question"]


@pytest.mark.parametrize("word", WORDS)
def test_false_friend_ruling_stores_the_quote_and_the_question(word):
    ruling = false_friends()[word][0]["equivalent_source"]["ruling"]
    assert ruling["by"] == BY
    assert ruling["quote"] == "agree with the 4"
    assert word in ruling["question"]


@pytest.mark.parametrize("word, context, expected", [
    ("pedestre", [], "peão"),
    ("abacaxi", [], "ananás"),
    ("garota", [], "rapariga"),
    ("pedestre", ["atravessou", "rua"], "peão"),
    ("abacaxi", ["comprei"], "ananás"),
    ("garota", ["chegou"], "rapariga"),
    ("pedestre", ["ponte"], None),
    ("pedestre", ["percurso"], None),
    ("pedestre", ["faixa"], None),
    ("pedestre", ["prosa"], None),
    ("abacaxi", ["descascar"], None),
    ("abacaxi", ["problema"], None),
    ("garota", ["programa"], None),
    ("garota", ["namorar"], None),
    ("garota", ["minha"], None),
    ("garota", ["namorado"], None),
])
def test_br_to_pt_equivalent_and_the_cues_that_keep_the_word(word, context, expected):
    assert _equivalent(word, context) == expected


@pytest.mark.parametrize("word", WORDS)
def test_pt_to_br_has_no_equivalent(word):
    assert false_friend_equivalent(word, "pt-PT", "pt-BR") is None
    assert false_friend_equivalent_plural(word, "pt-PT", "pt-BR") is None


@pytest.mark.parametrize("word, expected", [("pedestre", ("mf", "m")), ("abacaxi", ("m", "m")),
                                            ("garota", ("f", "f"))])
def test_genders(word, expected):
    assert false_friend_gender(word, "pt-BR", "pt-PT") == expected


@pytest.mark.parametrize("word, context", [("pedestre", ["ponte"]), ("abacaxi", ["problema"]),
                                           ("garota", ["programa"])])
def test_gender_pair_is_none_when_a_cue_keeps_the_word(word, context):
    assert false_friend_gender(word, "pt-BR", "pt-PT", context=context) == (None, None)


@pytest.mark.parametrize("word, context, expected", [
    ("pedestre", [], "peões"),
    ("abacaxi", [], "ananases"),
    ("garota", [], None),
    ("pedestre", ["ponte"], None),
    ("abacaxi", ["descascar"], None),
    ("rapariga", [], None),
])
def test_equivalent_plural(word, context, expected):
    assert false_friend_equivalent_plural(word, "pt-BR", "pt-PT", context=context) == expected


def test_equivalent_plural_for_a_known_irregular_word_in_the_other_direction_is_none():
    assert false_friend_equivalent_plural("rapariga", "pt-PT", "pt-BR") is None
    assert false_friend_equivalent_plural("zzzzz", "pt-BR", "pt-PT") is None


def test_equivalent_is_unchanged_for_rapariga_and_the_word_is_lower_cased():
    assert false_friend_equivalent("rapariga", "pt-PT", "pt-BR") == "moça"
    assert false_friend_equivalent("Pedestre", "pt-BR", "pt-PT") == "peão"
    assert false_friend_equivalent_plural("PEDESTRE", "pt-BR", "pt-PT") == "peões"


def test_counts():
    assert len(false_friends()) == 27
    assert [len(false_friends()[w]) for w in WORDS] == [2, 2, 3]
    assert len(variant_pairs(("ruled",))) == 3


@pytest.mark.parametrize("word", WORDS)
def test_only_the_default_sense_has_an_equivalent(word):
    with_equivalent = [s for s in false_friends()[word] if "equivalent" in s]
    assert [s.get("default") for s in with_equivalent] == [True]
    assert with_equivalent[0]["lect"] == "pt-BR"


@pytest.mark.skipif(not PAPERS.exists(), reason="Papers library not present")
@pytest.mark.parametrize("word", WORDS)
def test_quotes_are_in_the_saved_pages(word):
    for sense in false_friends()[word]:
        assert sense["quote"] in _page_text(sense["source"]["papers"]), sense["quote"]
        for key in ("equivalent_source", "equivalent_plural_source"):
            if key in sense:
                assert sense[key]["quote"] in _page_text(sense[key]["papers"]), sense[key]["quote"]


@pytest.mark.skipif(not PAPERS.exists(), reason="Papers library not present")
def test_videogame_quotes_are_in_the_saved_pages():
    pair = next(p for p in variant_pairs(ALL) if p["br"] == "videogame")
    assert pair["br_side"]["quote"] in _page_text(pair["br_side"]["source"]["papers"])
    assert "também se escreve sem espaço: videogame ." in _page_text(pair["br_side"]["source"]["papers"])
    assert pair["pt_side"]["quote"] in _page_text(pair["pt_side"]["source"]["papers"])
