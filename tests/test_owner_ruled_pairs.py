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
QUESTION = (
    "do these four pt-BR to pt-PT swaps hold? Priberam lists each pair as synonyms with no country label, "
    "so I need your ruling, as for sorvete → gelado: (1) videogame → videojogo, (2) pedestre (the person, "
    "not percurso pedestre) → peão, (3) abacaxi → ananás, (4) garota → rapariga. My recommendation: yes to "
    "1 and 2. For 3, yes only if abacaxi is not also the everyday word for one kind of the fruit in "
    "Portugal. For 4, yes except garota de programa and the \"girlfriend\" sense.")
WORDS = ("pedestre", "abacaxi", "garota")


def _page_text(relative):
    raw = (PAPERS / relative).read_text(encoding="utf-8")
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    text = re.sub(r"\s+", " ", text)
    return re.sub(r"(\[[^\]]+\])(?: •)? \1", r"\1", text)


def _equivalent(word, context=()):
    return false_friend_equivalent(word, "pt-BR", "pt-PT", context=context)


def test_videogame_videojogo_is_ruled_and_the_reverse_is_a_maintainer_choice():
    pair = next(p for p in variant_pairs(ALL) if p["br"] == "videogame")
    assert (pair["pt"], pair["pos"], pair["status"]) == ("videojogo", "nome masculino", "ruled")
    assert "direction" not in pair
    assert br_to_pt_map()["videogame"] == ["videojogo"]
    assert pt_to_br_map()["videojogo"] == ["videogame"]


def test_videogame_ruling_stores_the_quote_and_the_question():
    pair = next(p for p in variant_pairs(ALL) if p["br"] == "videogame")
    assert pair["ruling"]["by"] == BY
    assert pair["ruling"]["quote"] == "agree with the 4"
    assert pair["ruling"]["question"] == QUESTION


@pytest.mark.parametrize("word", WORDS)
def test_false_friend_ruling_stores_the_quote_and_the_question(word):
    ruling = false_friends()[word][0]["equivalent_source"]["ruling"]
    assert ruling["by"] == BY
    assert ruling["quote"] == "agree with the 4"
    assert ruling["question"] == QUESTION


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
            if "quote" in sense.get(key, {}):
                assert sense[key]["quote"] in _page_text(sense[key]["papers"]), sense[key]["quote"]


@pytest.mark.skipif(not PAPERS.exists(), reason="Papers library not present")
def test_videogame_quotes_are_in_the_saved_pages():
    pair = next(p for p in variant_pairs(ALL) if p["br"] == "videogame")
    assert pair["br_side"]["quote"] in _page_text(pair["br_side"]["source"]["papers"])
    assert "também se escreve sem espaço: videogame ." in _page_text(pair["br_side"]["source"]["papers"])
    assert pair["pt_side"]["quote"] in _page_text(pair["pt_side"]["source"]["papers"])


def test_garota_equivalent_source_is_the_ruling_only():
    assert list(false_friends()["garota"][0]["equivalent_source"]) == ["ruling"]


# One sentence per cue group: the cue keeps the word as written.
@pytest.mark.parametrize("sentence", [
    "É uma via pedestre.", "O trajeto pedestre é longo.", "A zona pedestre fechou.", "A rota pedestre é longa.", "O acesso pedestre abriu.",
    "O caminho pedestre acaba aqui.", "O tráfego pedestre aumentou.", "O fluxo pedestre caiu.",
    "A circulação pedestre parou.", "A travessia pedestre é segura.", "A caminhada pedestre começou.",
    "A passagem pedestre fica ali.", "A passarela pedestre caiu.", "O calçadão pedestre é novo.",
    "A área pedestre cresceu.", "O circuito pedestre é bonito.", "O roteiro pedestre é curto.",
    "O itinerário pedestre é longo.", "A visita pedestre dura uma hora.", "A excursão pedestre saiu.",
    "A mobilidade pedestre melhorou.", "O turismo pedestre cresce.", "O viaduto pedestre abriu.",
    "O semáforo pedestre quebrou.", "A maratona pedestre chega.", "A prova pedestre começou.",
    "A entrada pedestre fica à esquerda.", "O portão pedestre está aberto.", "O estilo pedestre cansa.",
    "A linguagem pedestre é simples.", "As vias pedestres fecharam.", "As zonas pedestres cresceram.",
])
def test_pedestre_adjective_cue_groups_keep_the_word(sentence):
    words = re.findall(r"\w+", sentence.lower())
    assert _equivalent("pedestre", words) is None


@pytest.mark.parametrize("sentence", [
    "O pedestre atravessou a rua.", "Cuidado com o pedestre.", "O pedestre esperou o sinal.",
])
def test_pedestre_person_sentences_convert(sentence):
    assert _equivalent("pedestre", re.findall(r"\w+", sentence.lower())) == "peão"


@pytest.mark.parametrize("sentence", [
    "Ela descasca um abacaxi.", "Eu descasco o abacaxi.", "Tu descascas o abacaxi.", "Ele descascava um abacaxi.",
    "Eles descascavam um abacaxi.", "Quero que vocês descasquem esse abacaxi.", "É para vocês descascarem esse abacaxi.",
    "Espero que ele resolva esse abacaxi.", "Se ele descascasse o abacaxi.",
    "Se eles descascassem o abacaxi.", "Ele descascará o abacaxi.", "Eles descascarão o abacaxi.",
    "Eles descascariam o abacaxi.", "Eu descascarei o abacaxi.", "Nós descascaremos o abacaxi.",
    "O abacaxi descascada está pronto.", "Vou resolver um abacaxi.", "Ele resolveu o abacaxi.",
])
def test_abacaxi_cue_groups_keep_the_word(sentence):
    assert _equivalent("abacaxi", re.findall(r"\w+", sentence.lower())) is None


@pytest.mark.parametrize("sentence", ["Comprei um abacaxi.", "O abacaxi está maduro."])
def test_abacaxi_fruit_sentences_convert(sentence):
    assert _equivalent("abacaxi", re.findall(r"\w+", sentence.lower())) == "ananás"


@pytest.mark.parametrize("sentence", [
    "Ele levou sua garota ao cinema.", "A tua garota chegou.", "A garota dele chegou.",
    "Minha garota chegou.",
])
def test_garota_girlfriend_cue_groups_keep_the_word(sentence):
    assert _equivalent("garota", re.findall(r"\w+", sentence.lower())) is None


@pytest.mark.parametrize("sentence", [
    "A garota chegou.", "As garotas chegaram.",
    "Ele namora uma garota.",  # "namora" is not a cue, so the word converts
])
def test_garota_young_woman_sentences_convert(sentence):
    assert _equivalent("garota", re.findall(r"\w+", sentence.lower())) == "rapariga"
