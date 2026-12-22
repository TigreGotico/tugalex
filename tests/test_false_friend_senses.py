"""Lect, default, cue and equivalent fields of the false-friend senses."""
import html
import json
import re
from pathlib import Path

import pytest

from tugalex import (FALSE_FRIENDS_PATH, false_friend_equivalent, false_friend_equivalent_plural, false_friend_gender,
                     false_friends)

PAPERS = Path.home() / "Vault" / "TigreGotico" / "Papers"
LECTS = ("pt-PT", "pt-BR")


def _senses():
    return [(word, sense) for word, senses in false_friends().items() for sense in senses]


def _id(item):
    word, sense = item
    return f"{word}-{sense['region_label']}"


@pytest.mark.parametrize("item", _senses(), ids=_id)
def test_sense_lect_is_known(item):
    word, sense = item
    assert sense["lect"] in ("pt-PT", "pt-BR", "both"), word


@pytest.mark.parametrize("word", sorted(false_friends()))
@pytest.mark.parametrize("lect", LECTS + ("both",))
def test_at_most_one_default_per_lect(word, lect):
    defaults = [s for s in false_friends()[word] if s.get("default") and s["lect"] == lect]
    assert len(defaults) <= 1


@pytest.mark.parametrize("item", _senses(), ids=_id)
def test_equivalent_keys_are_lects_and_have_a_source(item):
    word, sense = item
    assert set(sense.get("equivalent", {})) <= set(LECTS), word
    assert bool(sense.get("equivalent")) == ("equivalent_source" in sense), word


@pytest.mark.parametrize("item", _senses(), ids=_id)
def test_cues_are_lower_case_and_marked_editorial(item):
    word, sense = item
    cues = sense.get("cues", [])
    assert all(cue == cue.lower() and cue.strip() for cue in cues), word
    lists = bool(cues or sense.get("before") or sense.get("after"))
    assert ("cues_source" in sense) == lists, word
    assert sense.get("cues_source", "editorial") == "editorial", word


@pytest.mark.parametrize("item", _senses(), ids=_id)
def test_neighbour_phrases_are_lower_case_words(item):
    word, sense = item
    for side in ("before", "after"):
        for phrase in sense.get(side, []):
            assert re.fullmatch(r"\w+( \w+)*", phrase), (word, phrase)
            assert phrase == phrase.lower(), (word, phrase)


@pytest.mark.parametrize("word", sorted(false_friends()))
@pytest.mark.parametrize("side", ["before", "after"])
def test_neighbour_phrase_is_on_one_sense_of_a_word(word, side):
    phrases = [phrase for sense in false_friends()[word] for phrase in sense.get(side, [])]
    assert len(phrases) == len(set(phrases)), word


@pytest.mark.parametrize("item", _senses(), ids=_id)
def test_equivalent_quote_is_in_saved_page(item):
    word, sense = item
    if not sense.get("equivalent"):
        pytest.skip("no equivalent")
    source = sense["equivalent_source"]
    if "ruling" in source:
        assert source["ruling"]["quote"].strip(), word
        return
    if not PAPERS.exists():
        pytest.skip("Papers library not present")
    text = _page_text(PAPERS / source["papers"])
    assert source["quote"] in text, word


def _page_text(path):
    """The text a reader sees: tags removed from an HTML page, whitespace collapsed."""
    raw = path.read_text(encoding="utf-8")
    if path.suffix == ".html":
        raw = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return re.sub(r"\s+", " ", raw)


def test_rapariga_pt_pt_young_woman_is_moca():
    assert false_friend_equivalent("rapariga", "pt-PT", "pt-BR") == "moça"


def test_rapariga_pt_br_is_not_translated():
    assert false_friend_equivalent("rapariga", "pt-BR", "pt-PT") is None


def test_propina_pt_br_bribe_is_suborno():
    assert false_friend_equivalent("propina", "pt-BR", "pt-PT") == "suborno"


def test_propina_pt_pt_tuition_has_no_sourced_equivalent():
    assert false_friend_equivalent("propina", "pt-PT", "pt-BR") is None


def test_cueca_football_cue_selects_the_football_sense():
    assert false_friend_equivalent("cueca", "pt-PT", "pt-BR", context=["futebol"]) == "caneta"
    assert false_friend_equivalent("cueca", "pt-PT", "pt-BR") is None


def test_camisola_pt_pt_pullover_is_suéter():
    assert false_friend_equivalent("camisola", "pt-PT", "pt-BR") == "suéter"
    assert false_friend_equivalent("camisola", "pt-PT", "pt-BR", context=["futebol"]) == "suéter"


def test_camisola_pt_br_nightdress_is_camisa_de_dormir():
    assert false_friend_equivalent("camisola", "pt-BR", "pt-PT") == "camisa de dormir"
    assert false_friend_equivalent("camisola", "pt-BR", "pt-PT", context=["dormir"]) == "camisa de dormir"


def test_cueca_without_a_cue_takes_the_default_and_not_the_football_sense():
    assert false_friend_equivalent("cueca", "pt-PT", "pt-BR") is None


def test_cueca_women_underwear_cue_selects_calcinha():
    assert false_friend_equivalent("cueca", "pt-PT", "pt-BR", context=["mulher"]) == "calcinha"


def test_word_and_context_are_compared_in_lower_case():
    assert false_friend_equivalent("Rapariga", "pt-PT", "pt-BR") == "moça"
    assert false_friend_equivalent("cueca", "pt-PT", "pt-BR", context=["FUTEBOL"]) == "caneta"


def test_passadeira_pt_br_ironing_needs_a_cue():
    assert false_friend_equivalent("passadeira", "pt-BR", "pt-PT") is None
    assert false_friend_equivalent("passadeira", "pt-BR", "pt-PT", context=["roupa"]) == "engomadeira"


@pytest.mark.parametrize("word, source, target", [
    ("legal", "pt-BR", "pt-PT"),
    ("broche", "pt-PT", "pt-BR"),
    ("pica", "pt-BR", "pt-PT"),
    ("grosso", "pt-BR", "pt-PT"),
    ("esquisito", "pt-BR", "pt-PT"),
])
def test_new_word_without_a_default_is_kept(word, source, target):
    assert false_friend_equivalent(word, source, target) is None


@pytest.mark.parametrize("source, target, expected", [
    ("pt-PT", "pt-BR", "sobrenome"),
    ("pt-BR", "pt-PT", "alcunha"),
])
def test_apelido_defaults(source, target, expected):
    assert false_friend_equivalent("apelido", source, target) == expected


@pytest.mark.parametrize("word, source, target, expected", [
    ("puto", "pt-PT", "pt-BR", "garoto"),
    ("passadeira", "pt-PT", "pt-BR", "faixa de pedestres"),
    ("bicha", "pt-PT", "pt-BR", "fila"),
    ("peixe", "pt-BR", "pt-PT", None),
    ("moça", "pt-BR", "pt-PT", None),
])
def test_equivalent_by_source_lect(word, source, target, expected):
    assert false_friend_equivalent(word, source, target) == expected


def test_unknown_word_has_no_equivalent():
    assert false_friend_equivalent("mesa", "pt-PT", "pt-BR") is None


def test_passadeira_pt_pt_crossing_is_faixa_de_pedestres():
    assert false_friend_equivalent("passadeira", "pt-PT", "pt-BR") == "faixa de pedestres"


def test_banheiro_pt_br_toilet_is_casa_de_banho():
    assert false_friend_equivalent("banheiro", "pt-BR", "pt-PT") == "casa de banho"


def test_banheiro_pt_pt_lifeguard_needs_a_beach_cue():
    assert false_friend_equivalent("banheiro", "pt-PT", "pt-BR") is None
    assert false_friend_equivalent("banheiro", "pt-PT", "pt-BR", context=["praia"]) == "salva-vidas"


def test_legal_informal_equivalent_is_recorded_but_not_selected():
    senses = {sense["lect"]: sense for sense in false_friends()["legal"]}
    assert senses["pt-BR"]["equivalent"] == {"pt-PT": "fixe"}
    assert "default" not in senses["pt-BR"]
    assert false_friend_equivalent("legal", "pt-BR", "pt-PT") is None


# (word, target) pairs whose equivalent is an adjective or has no gender in any source.
GENDER_ALLOW = {
    ("legal", "pt-PT"): "fixe is an adjective",
    ("grosso", "pt-PT"): "mal-educado is an adjective",
    ("esquisito", "pt-PT"): "ermo is an adjective",
    ("passadeira", "pt-PT"): "engomadeira has no gender in the table or the saved Priberam page",
    ("salvar", "pt-PT"): "gravar is a verb",
}
ADJECTIVE_WORDS = {"legal", "grosso", "esquisito"}
VERB_WORDS = {"salvar"}


def _entries():
    with open(FALSE_FRIENDS_PATH, encoding="utf-8") as f:
        return {entry["word"]: entry for entry in json.load(f)["words"]}


@pytest.mark.parametrize("item", _senses(), ids=_id)
def test_equivalent_gender_keys_match_equivalent_keys(item):
    word, sense = item
    assert set(sense.get("equivalent_gender", {})) <= set(sense.get("equivalent", {})), word


@pytest.mark.parametrize("item", _senses(), ids=_id)
def test_equivalent_has_gender_or_is_allow_listed(item):
    word, sense = item
    for target in sense.get("equivalent", {}):
        if (word, target) not in GENDER_ALLOW:
            assert target in sense.get("equivalent_gender", {}), (word, target)


@pytest.mark.parametrize("word", sorted(_entries()))
def test_word_gender_is_a_noun_gender_with_its_source(word):
    entry = _entries()[word]
    if word in ADJECTIVE_WORDS | VERB_WORDS:
        assert "gender" not in entry, word
        return
    assert entry["gender"] in ("m", "f", "mf"), word
    assert entry["gender_source"], word


def test_banheiro_pt_br_toilet_is_masculine_and_casa_de_banho_feminine():
    assert false_friend_gender("banheiro", "pt-BR", "pt-PT") == ("m", "f")


def test_apelido_pt_br_nickname_is_masculine_and_alcunha_feminine():
    assert false_friend_gender("apelido", "pt-BR", "pt-PT") == ("m", "f")


def test_camisola_pt_pt_pullover_is_feminine_and_suéter_is_both_genders():
    assert false_friend_gender("camisola", "pt-PT", "pt-BR") == ("f", "mf")


def test_rapariga_pt_pt_young_woman_is_feminine_and_moça_is_feminine():
    assert false_friend_gender("rapariga", "pt-PT", "pt-BR") == ("f", "f")


def test_gender_follows_the_sense_that_the_equivalent_picks():
    assert false_friend_gender("banheiro", "pt-PT", "pt-BR", context=["praia"]) == ("m", "mf")


def test_gender_without_an_equivalent_is_none_pair():
    assert false_friend_gender("propina", "pt-PT", "pt-BR") == (None, None)
    assert false_friend_gender("rato", "pt-BR", "pt-PT") == (None, None)


def test_gender_of_an_unknown_word_is_none_pair():
    assert false_friend_gender("zzzzz", "pt-PT", "pt-BR") == (None, None)


def test_rojao_pt_br_firework_is_foguete():
    assert false_friend_equivalent("rojão", "pt-BR", "pt-PT") == "foguete"


def test_rojao_pt_pt_fried_pork_has_no_equivalent():
    assert false_friend_equivalent("rojão", "pt-PT", "pt-BR") is None
    assert false_friend_equivalent("rojão", "pt-PT", "pt-BR", context=["comi", "almoço"]) is None


def test_rojao_pt_br_food_context_selects_the_dish_with_no_equivalent():
    assert false_friend_equivalent("rojão", "pt-BR", "pt-PT", context=["comi", "almoço"]) is None


def test_rojao_gender_pair_is_masculine_and_masculine():
    assert false_friend_gender("rojão", "pt-BR", "pt-PT") == ("m", "m")


def test_arquivo_pt_br_computing_is_ficheiro_only_with_a_cue():
    assert false_friend_equivalent("arquivo", "pt-BR", "pt-PT") is None
    assert false_friend_equivalent("arquivo", "pt-BR", "pt-PT", context=["salvar", "computador"]) == "ficheiro"
    assert false_friend_equivalent("arquivo", "pt-PT", "pt-BR") is None


def test_arquivo_gender_is_masculine_for_both_words_when_a_cue_selects_the_sense():
    assert false_friend_gender("arquivo", "pt-BR", "pt-PT", context=["salvar", "computador"]) == ("m", "m")
    assert false_friend_gender("arquivo", "pt-BR", "pt-PT") == (None, None)


def test_ficheiro_pt_pt_computing_is_arquivo_by_default():
    assert false_friend_equivalent("ficheiro", "pt-PT", "pt-BR") == "arquivo"
    assert false_friend_gender("ficheiro", "pt-PT", "pt-BR") == ("m", "m")
    assert false_friend_equivalent("ficheiro", "pt-BR", "pt-PT") is None


def test_rato_pt_pt_computing_is_mouse_with_a_cue():
    assert false_friend_equivalent("rato", "pt-PT", "pt-BR") is None
    assert false_friend_equivalent("rato", "pt-PT", "pt-BR", context=["cliquei", "computador"]) == "mouse"
    assert false_friend_gender("rato", "pt-PT", "pt-BR", context=["cliquei", "computador"]) == ("m", "m")
    assert false_friend_equivalent("rato", "pt-BR", "pt-PT") is None


def test_arquivo_default_is_the_archive_sense_without_equivalent():
    defaults = [s for s in false_friends()["arquivo"] if s.get("default")]
    assert [s["quote"] for s in defaults] == ["Lugar ou edifício onde se guardam documentos."]
    assert "equivalent" not in defaults[0]


def test_rato_default_is_the_rodent_sense_without_equivalent():
    defaults = [s for s in false_friends()["rato"] if s.get("default")]
    assert [s["quote"] for s in defaults] == [
        "Pequeno mamífero roedor da família dos murídeos, de cauda comprida, encontrado em todo o mundo."]
    assert "equivalent" not in defaults[0]


def _words(sentence):
    return re.findall(r"\w+", sentence.lower())


@pytest.mark.parametrize("sentence", [
    "O rato escondeu-se debaixo do tapete.",
    "O rato roeu o fio do monitor.",
    "O gato apanhou o rato junto ao botão da porta.",
    "O rato correu para o portátil velho na cave.",
    "O rato andou por cima do teclado.",
    "Vi um rato no ecrã da televisão.",
])
def test_rato_animal_sentences_get_no_equivalent(sentence):
    assert false_friend_equivalent("rato", "pt-PT", "pt-BR", context=_words(sentence)) is None


@pytest.mark.parametrize("sentence", [
    "Cliquei com o rato.",
    "O rato do computador avariou.",
    "Mova o cursor com o rato.",
])
def test_rato_computing_sentences_give_mouse(sentence):
    assert false_friend_equivalent("rato", "pt-PT", "pt-BR", context=_words(sentence)) == "mouse"


@pytest.mark.parametrize("sentence", [
    "O arquivo municipal vai fechar.",
    "Abrir o arquivo da paróquia ao público.",
    "O sistema de arquivo nacional.",
    "O programa de visitas ao arquivo histórico.",
    "Guardei a pasta no arquivo da empresa.",
    "O formato do arquivo da Torre do Tombo.",
    "O arquivo fica no edifício anexo.",
    "O arquivo municipal tem um anexo novo.",
    "O arquivo foi salvo do incêndio.",
    "O arquivo está a salvo.",
])
def test_arquivo_archive_sentences_get_no_equivalent(sentence):
    assert false_friend_equivalent("arquivo", "pt-BR", "pt-PT", context=_words(sentence)) is None


@pytest.mark.parametrize("sentence", [
    "Salve o arquivo no computador.",
    "Baixei o arquivo em PDF.",
    "Vou anexar o arquivo ao e-mail.",
])
def test_arquivo_computing_sentences_give_ficheiro(sentence):
    assert false_friend_equivalent("arquivo", "pt-BR", "pt-PT", context=_words(sentence)) == "ficheiro"


@pytest.mark.parametrize("sentence, expected", [
    ("", "ecrã"),
    ("a tela do celular está quebrada", "ecrã"),
    ("olhe para a tela do computador", "ecrã"),
    ("a tela do pintor está no museu", None),
    ("pintou uma tela a óleo", None),
    ("comprei uma tela e um pincel", None),
    ("uma tela de linho", None),
    ("o quadro de avisos aparece na tela", "ecrã"),
])
def test_tela_pt_br_to_pt_pt(sentence, expected):
    assert false_friend_equivalent("tela", "pt-BR", "pt-PT", context=_words(sentence)) == expected


@pytest.mark.parametrize("sentence", ["", "a tela do pintor"])
def test_tela_pt_pt_canvas_or_screen_has_no_equivalent(sentence):
    assert false_friend_equivalent("tela", "pt-PT", "pt-BR", context=_words(sentence)) is None


def test_tela_gender_pair_is_feminine_and_masculine_for_the_screen():
    assert false_friend_gender("tela", "pt-BR", "pt-PT") == ("f", "m")


def test_tela_gender_pair_is_none_for_the_painter_sense():
    assert false_friend_gender("tela", "pt-BR", "pt-PT", context=_words("a tela do pintor")) == (None, None)



@pytest.mark.parametrize("sentence, expected", [
    ("a moldura da tela é fina", "ecrã"),
    ("as telas dos pintores", None),
    ("telas a óleo e aguarelas", None),
])
def test_tela_cue_forms_pt_br_to_pt_pt(sentence, expected):
    assert false_friend_equivalent("tela", "pt-BR", "pt-PT", context=_words(sentence)) == expected


SALVAR_COMPUTING = [
    "Vou salvar o arquivo.",
    "Não esqueça de salvar as alterações.",
    "Clique para salvar o documento em pdf.",
    "Preciso salvar a planilha antes de sair.",
    "Quero salvar a senha no navegador.",
]
SALVAR_RESCUE = [
    "O bombeiro conseguiu salvar a criança.",
    "Só um milagre pode salvar o time.",
    "Eles querem salvar o planeta.",
    "O médico tentou salvar o paciente.",
    "Vamos salvar o jogo no último minuto.",
]


@pytest.mark.parametrize("sentence", SALVAR_COMPUTING)
def test_salvar_pt_br_computing_gives_gravar(sentence):
    assert false_friend_equivalent("salvar", "pt-BR", "pt-PT", context=_words(sentence)) == "gravar"


@pytest.mark.parametrize("sentence", SALVAR_RESCUE)
def test_salvar_pt_br_rescue_and_football_have_no_equivalent(sentence):
    assert false_friend_equivalent("salvar", "pt-BR", "pt-PT", context=_words(sentence)) is None


def test_salvar_without_context_has_no_equivalent():
    assert false_friend_equivalent("salvar", "pt-BR", "pt-PT") is None


@pytest.mark.parametrize("sentence", SALVAR_COMPUTING + SALVAR_RESCUE)
def test_salvar_pt_pt_to_pt_br_has_no_equivalent(sentence):
    assert false_friend_equivalent("salvar", "pt-PT", "pt-BR", context=_words(sentence)) is None


def test_salvar_computing_gender_pair_is_none_because_the_verb_has_no_gender():
    assert false_friend_gender("salvar", "pt-BR", "pt-PT", context=_words(SALVAR_COMPUTING[0])) == (None, None)


def test_verb_words_have_pos_verb_and_no_gender():
    entries = _entries()
    for word in VERB_WORDS:
        entry = entries[word]
        assert entry["pos"] == "verb", word
        assert "gender" not in entry and "gender_source" not in entry, word
        assert all("equivalent_gender" not in sense for sense in entry["senses"]), word
    assert {word for word, entry in entries.items() if "pos" in entry} == VERB_WORDS


@pytest.mark.parametrize("sentence", [
    "Conseguiram salvar os documentos do incêndio.",
    "Na enchente, a prioridade foi salvar documentos e remédios.",
    "O ministro tentou salvar a pasta.",
    "Ela correu para salvar a pasta com os exames do filho.",
])
def test_salvar_rescue_with_a_document_or_folder_stays(sentence):
    assert false_friend_equivalent("salvar", "pt-BR", "pt-PT", context=_words(sentence)) is None


@pytest.mark.parametrize("sentence", [
    "Vou salvar a foto em jpg.",
    "Pode salvar tudo na nuvem.",
    "Quero salvar o relatório em docx.",
])
def test_salvar_with_a_file_type_gives_gravar(sentence):
    assert false_friend_equivalent("salvar", "pt-BR", "pt-PT", context=_words(sentence)) == "gravar"


def test_lixeira_pt_br_waste_bin_is_caixote_do_lixo():
    assert false_friend_equivalent("lixeira", "pt-BR", "pt-PT") == "caixote do lixo"
    assert false_friend_gender("lixeira", "pt-BR", "pt-PT", ()) == ("f", "m")


def test_lixeira_pt_pt_outdoor_dump_has_no_equivalent():
    assert false_friend_equivalent("lixeira", "pt-PT", "pt-BR") is None


def test_suco_pt_br_juice_is_sumo():
    assert false_friend_equivalent("suco", "pt-BR", "pt-PT") == "sumo"
    assert false_friend_gender("suco", "pt-BR", "pt-PT") == ("m", "m")


def test_suco_gastrico_cue_selects_the_physiology_sense():
    assert false_friend_equivalent("suco", "pt-BR", "pt-PT", ["o", "suco", "gástrico"]) is None


def test_suco_pt_pt_has_no_equivalent_and_sumo_alone_stays():
    assert false_friend_equivalent("suco", "pt-PT", "pt-BR") is None
    assert false_friend_equivalent("sumo", "pt-PT", "pt-BR") is None


RULING = ("yes for all, in pt-PT lixeira is usually the outside place where garbage ends, "
          "sometimes in open air, it' not the one we have inside the home.")


def test_every_ruling_quote_is_the_owner_sentence():
    from tugalex import variant_pairs
    quotes = [pair["ruling"]["quote"] for pair in variant_pairs(("ruled",))]
    quotes += [sense["equivalent_source"]["ruling"]["quote"]
               for senses in false_friends().values() for sense in senses
               if "ruling" in sense.get("equivalent_source", {})]
    assert sorted(quotes) == ["agree with the 4"] * 4 + [RULING] * 3


@pytest.mark.parametrize("context", [
    ["a", "lixeira", "municipal", "fica", "fora", "da", "cidade"],
    ["a", "lixeira", "a", "céu", "aberto"],
    ["as", "lixeiras", "clandestinas"],
    ["esvaziar", "a", "lixeira", "do", "computador"],
    ["arraste", "o", "arquivo", "para", "a", "lixeira"],
    ["a", "lixeira", "do", "windows"],
])
def test_lixeira_dump_and_computing_senses_stay(context):
    assert false_friend_equivalent("lixeira", "pt-BR", "pt-PT", context) is None


def test_lixeira_kitchen_bin_still_converts():
    assert false_friend_equivalent("lixeira", "pt-BR", "pt-PT", ["a", "lixeira", "da", "cozinha"]) == "caixote do lixo"


@pytest.mark.parametrize("cue", ["entérico", "biliar", "estômago"])
def test_suco_more_physiology_cues(cue):
    assert false_friend_equivalent("suco", "pt-BR", "pt-PT", ["o", "suco", cue]) is None


PT_BR, PT_PT = "pt-BR", "pt-PT"


def _equivalent(word, source, target, sentence, before, after):
    """The equivalent for the sentence given with its neighbour words; the sentence words are the cue context."""
    return false_friend_equivalent(word, source, target, _words(sentence), before=before, after=after)


@pytest.mark.parametrize("sentence, before, after", [
    ("A rua pedestre", ["a", "rua"], []),
    ("ruas pedestres", ["ruas"], []),
    ("O percurso pedestre da vila", ["o", "percurso"], ["da", "vila"]),
    ("A prova de orientação pedestre", ["a", "prova", "de", "orientação"], []),
    ("Os túneis pedestres da estação", ["os", "túneis"], ["da", "estação"]),
])
def test_pedestre_adjective_after_its_noun_stays(sentence, before, after):
    assert _equivalent("pedestre", PT_BR, PT_PT, sentence, before, after) is None
    assert false_friend_equivalent_plural("pedestre", PT_BR, PT_PT, _words(sentence), before=before, after=after) is None


def test_pedestre_adjective_without_neighbours_keeps_the_old_result():
    assert false_friend_equivalent("pedestre", PT_BR, PT_PT, ["rua", "pedestre"]) == "peão"


@pytest.mark.parametrize("sentence, before, after", [
    ("Os pedestres atravessam", ["os"], ["atravessam"]),
    ("Cuidado com os ciclistas e pedestres", ["cuidado", "com", "os", "ciclistas", "e"], []),
    ("Um carro atropelou um pedestre", ["um", "carro", "atropelou", "um"], []),
])
def test_pedestre_person_gives_peao(sentence, before, after):
    assert _equivalent("pedestre", PT_BR, PT_PT, sentence, before, after) == "peão"
    assert false_friend_equivalent_plural("pedestre", PT_BR, PT_PT, _words(sentence), before=before, after=after) == "peões"


def test_faixa_de_pedestres_stays_a_pair():
    from tugalex import br_to_pt_map
    assert br_to_pt_map()["faixa de pedestres"] == ["passadeira"]


def test_rato_gnawing_next_to_a_computing_word_is_the_animal():
    sentence = "Um rato roeu o cabo usb"
    assert false_friend_equivalent("rato", PT_PT, PT_BR, _words(sentence)) == "mouse"
    assert _equivalent("rato", PT_PT, PT_BR, sentence, ["um"], ["roeu", "o", "cabo", "usb"]) is None
    assert _equivalent("rato", PT_PT, PT_BR, "O gato comeu o rato atrás do computador", ["o", "gato", "comeu", "o"],
                       ["atrás", "do", "computador"]) is None


@pytest.mark.parametrize("before, after", [
    (["para", "clicar", "com", "o"], []),
    (["ligue", "o"], ["sem", "fios"]),
    (["mova", "o", "cursor", "do"], ["pela", "janela"]),
    (["o", "botão", "direito", "do"], []),
    (["um", "teclado", "e"], ["externos"]),
])
def test_rato_next_to_a_computing_phrase_is_mouse(before, after):
    assert false_friend_equivalent("rato", PT_PT, PT_BR, before=before, after=after) == "mouse"
    assert false_friend_gender("rato", PT_PT, PT_BR, before=before, after=after) == ("m", "m")


def test_rato_without_a_neighbour_phrase_stays_the_animal():
    assert false_friend_equivalent("rato", PT_PT, PT_BR, before=["vi", "um"], after=["no", "ecrã"]) is None


@pytest.mark.parametrize("sentence, before, after", [
    ("Salve o arquivo nacional!", ["salve", "o"], ["nacional"]),
    ("Mandou baixar o preço do arquivo morto.", ["mandou", "baixar", "o", "preço", "do"], ["morto"]),
    ("Guardei o pdf no arquivo histórico", ["guardei", "o", "pdf", "no"], ["histórico"]),
    ("A queima de arquivo", ["a", "queima", "de"], []),
])
def test_arquivo_institution_next_to_a_computing_cue_stays(sentence, before, after):
    assert _equivalent("arquivo", PT_BR, PT_PT, sentence, before, after) is None


@pytest.mark.parametrize("before, after", [
    (["não", "salvei", "o"], []),
    (["abra", "o"], ["pdf"]),
    (["um"], ["de", "texto"]),
    (["converti", "os"], ["em", "pdf"]),
])
def test_arquivo_next_to_a_computing_phrase_is_ficheiro(before, after):
    assert false_friend_equivalent("arquivo", PT_BR, PT_PT, before=before, after=after) == "ficheiro"


def test_arquivo_of_images_and_of_music_are_not_computing_phrases():
    assert false_friend_equivalent("arquivo", PT_BR, PT_PT, before=["um"], after=["de", "imagens"]) is None
    assert false_friend_equivalent("arquivo", PT_BR, PT_PT, before=["um"], after=["de", "música"]) is None


@pytest.mark.parametrize("sentence, before, after", [
    ("Esvaziar a lixeira da cozinha todos os dias.", ["esvaziar", "a"], ["da", "cozinha", "todos", "os", "dias"]),
    ("Joguei o arquivo velho na lixeira da cozinha.", ["joguei", "o", "arquivo", "velho", "na"], ["da", "cozinha"]),
    ("A lixeira do escritório, ao lado do computador.", ["a"], ["do", "escritório"]),
    ("Coloque o lixo na lixeira.", ["coloque", "o", "lixo", "na"], []),
])
def test_lixeira_with_a_room_or_the_trash_next_to_it_is_the_bin(sentence, before, after):
    assert _equivalent("lixeira", PT_BR, PT_PT, sentence, before, after) == "caixote do lixo"
    assert false_friend_gender("lixeira", PT_BR, PT_PT, _words(sentence), before=before, after=after) == ("f", "m")


@pytest.mark.parametrize("sentence, before, after", [
    ("Este quarto está uma lixeira.", ["este", "quarto", "está", "uma"], []),
    ("Jogar na lixeira da história.", ["jogar", "na"], ["da", "história"]),
    ("O arquivo foi para a lixeira do Windows.", ["o", "arquivo", "foi", "para", "a"], ["do", "windows"]),
    ("Recupere o arquivo excluído da lixeira.", ["recupere", "o", "arquivo", "excluído", "da"], []),
    ("O ícone de lixeira fica no canto.", ["o", "ícone", "de"], ["fica", "no", "canto"]),
])
def test_lixeira_figurative_and_computing_neighbours_stay(sentence, before, after):
    assert _equivalent("lixeira", PT_BR, PT_PT, sentence, before, after) is None


@pytest.mark.xfail(strict=True, reason="no neighbour phrase decides these rows of the issue")
@pytest.mark.parametrize("sentence, before, after, expected", [
    ("O e-mail foi para a lixeira.", ["o", "e", "mail", "foi", "para", "a"], [], None),
    ("Lixeiras municipais novas foram instaladas na praça.", [], ["municipais", "novas", "foram", "instaladas", "na", "praça"],
     "caixote do lixo"),
    ("O céu estava azul e a lixeira estava cheia.", ["o", "céu", "estava", "azul", "e", "a"], ["estava", "cheia"],
     "caixote do lixo"),
])
def test_lixeira_rows_that_stay_open(sentence, before, after, expected):
    assert _equivalent("lixeira", PT_BR, PT_PT, sentence, before, after) == expected


@pytest.mark.parametrize("before, after", [
    (["bebi", "um"], ["e", "fiquei", "com", "dor", "de", "estômago"]),
    (["um", "copo", "de"], []),
    ([], ["de", "laranja"]),
    (["vou", "tomar", "um"], []),
])
def test_suco_drink_next_to_a_physiology_cue_is_sumo(before, after):
    assert false_friend_equivalent("suco", PT_BR, PT_PT, ["dor", "estômago"], before=before, after=after) == "sumo"


@pytest.mark.parametrize("after", [["gástrico", "do", "paciente"], ["pancreático"], ["intestinal"]])
def test_suco_physiology_next_to_the_word_stays(after):
    assert false_friend_equivalent("suco", PT_BR, PT_PT, before=["o"], after=after) is None


@pytest.mark.parametrize("sentence, before, after", [
    ("Salvar o arquivo público municipal.", [], ["o", "arquivo", "público", "municipal"]),
    ("Salvar os arquivos da ditadura.", [], ["os", "arquivos", "da", "ditadura"]),
    ("Salvar a nuvem de fumaça.", [], ["a", "nuvem", "de", "fumaça"]),
    ("Salvar vidas com o backup do arquivo.", [], ["vidas", "com", "o", "backup", "do", "arquivo"]),
])
def test_salvar_rescue_object_next_to_a_computing_cue_stays(sentence, before, after):
    assert _equivalent("salvar", PT_BR, PT_PT, sentence, before, after) is None


@pytest.mark.parametrize("after", [
    ["com", "outro", "nome"],
    ["em", "formatos", "alac"],
    ["na", "agenda", "do", "celular"],
    ["nos", "meus", "documentos"],
])
def test_salvar_with_a_computing_phrase_after_it_is_gravar(after):
    assert false_friend_equivalent("salvar", PT_BR, PT_PT, after=after) == "gravar"


@pytest.mark.xfail(strict=True, reason="a direct object alone does not tell a file from a rescue")
@pytest.mark.parametrize("after", [["a", "foto"], ["o", "projeto"], ["a", "página"], ["a", "conversa"]])
def test_salvar_object_rows_that_stay_open(after):
    assert false_friend_equivalent("salvar", PT_BR, PT_PT, after=after) == "gravar"


@pytest.mark.parametrize("before, after", [
    (["para", "comer", "um"], []),
    (["uma", "bola", "de"], ["à", "sua", "escolha"]),
    (["a", "fábrica", "de"], []),
    (["vou", "comprar", "um"], ["de", "morango"]),
])
def test_gelado_next_to_a_noun_phrase_is_sorvete(before, after):
    assert false_friend_equivalent("gelado", PT_PT, PT_BR, before=before, after=after) == "sorvete"
    assert false_friend_gender("gelado", PT_PT, PT_BR, before=before, after=after) == ("m", "m")


@pytest.mark.parametrize("before, after", [
    ([], []),
    (["o", "chá"], []),
    (["um"], ["dia", "de", "outono"]),
    (["o", "ar"], []),
    (["os", "mares"], []),
    (["o"], ["de", "inverno"]),
])
def test_gelado_without_a_noun_phrase_stays(before, after):
    assert false_friend_equivalent("gelado", PT_PT, PT_BR, before=before, after=after) is None


def test_gelado_pt_br_is_not_converted():
    assert false_friend_equivalent("gelado", PT_BR, PT_PT, before=["comer", "um"]) is None


@pytest.mark.parametrize("before, after", [
    ([], ["de", "laranja"]),
    (["um", "copo", "de"], []),
    (["duas", "garrafas", "de"], []),
    ([], ["naturais"]),
])
def test_sumo_next_to_a_drink_phrase_is_suco(before, after):
    assert false_friend_equivalent("sumo", PT_PT, PT_BR, before=before, after=after) == "suco"
    assert false_friend_gender("sumo", PT_PT, PT_BR, before=before, after=after) == ("m", "m")


@pytest.mark.parametrize("before, after", [
    ([], []),
    (["o"], ["pontífice"]),
    (["de"], ["interesse"]),
    (["os", "lutadores", "de"], []),
    (["o"], ["sacerdote"]),
])
def test_sumo_without_a_drink_phrase_stays(before, after):
    assert false_friend_equivalent("sumo", PT_PT, PT_BR, before=before, after=after) is None


def test_neighbour_words_are_compared_in_lower_case():
    assert false_friend_equivalent("rato", PT_PT, PT_BR, before=["Clicar", "COM", "o"]) == "mouse"


def test_neighbour_arguments_are_keyword_only():
    with pytest.raises(TypeError):
        false_friend_equivalent("rato", PT_PT, PT_BR, (), ["clicar", "com", "o"])
