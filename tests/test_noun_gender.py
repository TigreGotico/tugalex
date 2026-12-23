"""Tests for :meth:`tugalex.TugaLexicon.get_noun_gender`.

The expected genders do not come from tugalex. Each noun has the same gender
in MorphoBr (LR-POR/MorphoBr, nouns/*.dict, +F or +M). For "tarde" and
"planeta", which MorphoBr lists without a gender, the gender is the Gender
feature of the UD Portuguese-Bosque treebank. Nouns of both genders are
common-gender nouns ("o/a artista") or nouns whose gender changes with the
meaning ("o rádio", the set; "a rádio", the station).
"""
import csv
import gzip
import re
from pathlib import Path

import pytest

import tugalex
from tugalex import NOUN_GENDER_PATH, TugaLexicon, suffix_noun_gender

ROOT = Path(__file__).resolve().parent.parent
OVERRIDES = ROOT / "scripts" / "noun_gender_overrides.csv"


@pytest.mark.parametrize("word,gender", [
    # feminine nouns that no suffix rule reads as feminine
    ("lei", "f"), ("leis", "f"), ("vez", "f"), ("vezes", "f"), ("mãe", "f"),
    ("flor", "f"), ("flores", "f"), ("cor", "f"), ("luz", "f"), ("ponte", "f"),
    ("tarde", "f"),
    # masculine nouns in -a
    ("dia", "m"), ("dias", "m"), ("mapa", "m"), ("problema", "m"),
    ("problemas", "m"), ("sistema", "m"), ("clima", "m"), ("programa", "m"),
    ("planeta", "m"),
    # nouns that the suffix rules read correctly
    ("casa", "f"), ("casas", "f"), ("nação", "f"), ("nações", "f"),
    ("cidade", "f"), ("imagem", "f"), ("imagens", "f"), ("carro", "m"),
    ("metros", "m"), ("professor", "m"),
    # a loanword sense does not make a common noun both-gender
    ("cores", "f"), ("meta", "f"), ("média", "f"),
    # "crises" is also the plural of the rare "cris" (eclipse, kris);
    # MorphoBr: crise+N+F+PL
    ("crises", "f"),
    # nouns of both genders
    ("artista", "mf"), ("artistas", "mf"), ("estudante", "mf"),
    ("rádio", "mf"),
])
def test_noun_gender(word, gender):
    assert TugaLexicon.get_noun_gender(word) == gender


@pytest.mark.parametrize("word,gender", [("Lei", "f"), ("DIA", "m")])
def test_case_insensitive(word, gender):
    assert TugaLexicon.get_noun_gender(word) == gender


@pytest.mark.parametrize("word", ["", "123", "zzk"])
def test_no_rule_and_not_listed(word):
    assert TugaLexicon.get_noun_gender(word) is None


# Words whose usual sense is a closed-class word with no gender: adverbs,
# prepositions, pronouns, conjunctions, interjections ("caramba"), neuter
# contractions ("disso" = de + isso) and words of invariable gender ("qual",
# "você"). A rare noun sense ("o agora", "o nada", "um senão") does not
# decide: scripts/noun_gender_overrides.csv gives those words an empty gender,
# citing Priberam. "pra" and "pa" are the informal "para".
@pytest.mark.parametrize("word", [
    "ainda", "embora", "para", "cada", "caramba", "disso", "disto", "daquilo",
    "Ainda", "PARA", "pra", "pa", "ou", "porém", "senão", "mais", "agora",
    "nada", "eu", "si", "bastante", "qual", "você", "vocês",
])
def test_closed_class_only(word):
    assert TugaLexicon.get_noun_gender(word) is None


# Determiners, pronouns, articles and contractions keep their grammatical
# gender, also when the word has a noun entry ("o as", "os quanta").
# Contractions take the gender of their article or pronoun part ("da" = de +
# a, "ao" = a + o).
@pytest.mark.parametrize("word,gender", [
    ("uma", "f"), ("umas", "f"), ("as", "f"), ("esta", "f"), ("outra", "f"),
    ("toda", "f"), ("todas", "f"), ("quanta", "f"), ("minha", "f"), ("ela", "f"),
    ("um", "m"), ("os", "m"), ("este", "m"), ("todo", "m"), ("ele", "m"),
    ("da", "f"), ("na", "f"), ("pela", "f"), ("numa", "f"), ("dessa", "f"),
    ("do", "m"), ("no", "m"), ("ao", "m"), ("dos", "m"),
])
def test_agreeing_word_keeps_gender(word, gender):
    assert TugaLexicon.get_noun_gender(word) == gender


# Other closed-class words with a noun entry in the English Wiktionary take
# the gender of that entry: "o caso", "o dado", "o mal", "o fora" (a snub,
# Brazil), "os antes" (plural only), "a via", "o segundo", "as vezes", "o lá"
# (the note).
@pytest.mark.parametrize("word,gender", [
    ("caso", "m"), ("dado", "m"), ("mal", "m"), ("fora", "m"), ("antes", "m"),
    ("via", "f"), ("segundo", "m"), ("vezes", "f"), ("lá", "m"),
])
def test_noun_entry_gives_gender(word, gender):
    assert TugaLexicon.get_noun_gender(word) == gender


# Masculine nouns that the English Wiktionary lists without a noun entry.
# scripts/noun_gender_overrides.csv sets them, citing Priberam: "o alto"
# (the highest point), "o rápido" (rapids), "o positivo", "o contra", "o
# hosana".
@pytest.mark.parametrize("word", ["alto", "rápido", "positivo", "contra", "hosana"])
def test_noun_from_dictionary(word):
    assert TugaLexicon.get_noun_gender(word) == "m"


# The usual sense decides. "mas" is usually the conjunction "but" (Priberam
# lists "conjunção adversativa" first), so the override gives it an empty
# gender: "Tenho 2 mas não chegam" has no noun after the number. "ás" is
# usually the noun "o ás" (the ace); "ás" for "às" is an obsolete spelling.
@pytest.mark.parametrize("word,gender", [("mas", None), ("Mas", None), ("ás", "m")])
def test_usual_sense_decides(word, gender):
    assert TugaLexicon.get_noun_gender(word) == gender


# "a capital" (the city, the capital letter) is the usual sense. "o capital"
# (money) is rarer, and a determiner before the number still decides it.
@pytest.mark.parametrize("word", ["capital", "capitais"])
def test_capital_is_feminine(word):
    assert TugaLexicon.get_noun_gender(word) == "f"


# After a number, "grama" is the unit, "nome masculino" in Priberam.
# "a grama" (grass, mostly Brazil) is the rarer sense there.
@pytest.mark.parametrize("word", ["grama", "gramas"])
def test_gram_is_masculine(word):
    assert TugaLexicon.get_noun_gender(word) == "m"


# Units and nouns in -grama are masculine (o quilograma, o programa). Wiktionary
# has no entry for some units, so the suffix rule must cover them.
@pytest.mark.parametrize("word", ["centigrama", "decagrama", "hectograma", "nanograma",
                                  "kilograma", "centigramas", "telegrama",
                                  "encefalogramas", "megagramas"])
def test_grama_suffix_is_masculine(word):
    assert TugaLexicon.get_noun_gender(word) == "m"


# The fruit is feminine. The masculine readings are rare senses ("o banana",
# a weakling; the surname "Laranja"; "o uva", the colour), so
# scripts/noun_gender_overrides.csv sets them to "f".
@pytest.mark.parametrize("word", ["banana", "bananas", "laranja", "laranjas", "uva", "uvas"])
def test_fruit_is_feminine(word):
    assert TugaLexicon.get_noun_gender(word) == "f"


def test_non_noun_rows_override_a_suffix_rule():
    """Every empty-gender row is a word that the suffix rules give a gender."""
    with gzip.open(NOUN_GENDER_PATH, "rt", encoding="utf-8", newline="") as f:
        non_nouns = [row["word"] for row in csv.DictReader(f) if not row["gender"]]
    assert "ainda" in non_nouns
    assert [w for w in non_nouns if suffix_noun_gender(w) is None] == []


# Masculine nouns in -são (augmentatives, surnames, tools). The abstract -são
# nouns (Latin -sio) stay feminine through the suffix rule. Gender: MorphoBr
# (+M / +F) and Priberam ("nome masculino" / "nome feminino") agree on each.
@pytest.mark.parametrize("word", [
    "pisão", "pisões", "sansão", "sansões", "balsão", "balsões", "casão",
    "casões", "salsão", "salsões", "fossão", "fossões", "lousão", "lousões",
    "remessão", "remessões", "arremessão", "arremessões", "cortesões",
])
def test_masculine_sao_nouns(word):
    assert TugaLexicon.get_noun_gender(word) == "m"


@pytest.mark.parametrize("word", [
    "decisão", "decisões", "divisão", "divisões", "invasão", "explosão",
    "concussão", "concussões", "ostensão", "ostensões",
])
def test_abstract_sao_nouns_are_feminine(word):
    assert TugaLexicon.get_noun_gender(word) == "f"


# MorphoBr: martelada+N+F, cambadela+N+F; Priberam: "nome feminino" for both.
# The English Wiktionary gives both "m" in error. "noventa" is "nome
# masculino" in Priberam and +M in MorphoBr, so it stays "m".
@pytest.mark.parametrize("word,gender", [
    ("martelada", "f"), ("marteladas", "f"), ("cambadela", "f"),
    ("cambadelas", "f"), ("noventa", "m"), ("noventas", "m"),
])
def test_ada_ela_nouns_and_numeral_noun(word, gender):
    assert TugaLexicon.get_noun_gender(word) == gender


# listed_noun_gender answers only for words that the lexicon lists with a
# gender. "são" has a noun entry ("o são", a healthy person). "ursão" is not
# in the lexicon: get_noun_gender guesses "f" from the suffix, and
# listed_noun_gender gives None. "falava" is only a verb form.
@pytest.mark.parametrize("word,gender", [
    ("vez", "f"), ("vezes", "f"), ("casa", "f"), ("casas", "f"), ("nações", "f"),
    ("pisão", "m"), ("Pisão", "m"), ("martelada", "f"), ("artista", "mf"),
    ("são", "m"),
])
def test_listed_noun_gender(word, gender):
    assert TugaLexicon.listed_noun_gender(word) == gender


@pytest.mark.parametrize("word", ["ursão", "ursões", "falava", "zzk", "", "ainda", "para"])
def test_listed_noun_gender_unlisted(word):
    assert TugaLexicon.listed_noun_gender(word) is None


def test_get_noun_gender_still_guesses_unlisted_words():
    assert TugaLexicon.get_noun_gender("zzkão") is None
    assert TugaLexicon.get_noun_gender("ursão") == "f"


# Listed with the wrong gender by the English Wiktionary head template (an
# error in the source). Priberam: "nome masculino" for "feminino" (the
# grammatical gender, "o feminino"), "arroubo", "boizinho", "batateiro";
# "nome feminino" for "sopeira" (the tureen), "lamela", "adimplência";
# "nome de dois géneros" for "magrizela".
@pytest.mark.parametrize("word,gender", [
    ("feminino", "m"), ("arroubo", "m"), ("boizinho", "m"), ("batateiro", "m"),
    ("pereiro", "m"), ("afiador", "m"), ("afiadores", "m"),
    ("sopeira", "f"), ("sopeiras", "f"), ("lamela", "f"), ("adimplência", "f"),
    ("sinarquia", "f"), ("magrizela", "mf"),
    # Priberam agrees with the listed gender
    ("marambaia", "m"), ("ruivina", "m"),
])
def test_wiktionary_gender_errors(word, gender):
    assert TugaLexicon.get_noun_gender(word) == gender


# The English Wiktionary gives these nouns another gender. Each gender is the
# noun category of the Priberam entry; "histiócito" and "piracanjuba" have it
# from Aulete and Michaelis. scripts/noun_gender_overrides.csv cites the source
# of every corrected form. A noun such as "dzeta", feminine in Priberam and
# masculine in both Aulete and Michaelis, keeps its listed gender.
@pytest.mark.parametrize("word,gender", [
    ("inquisição", "f"), ("inquisições", "f"), ("comunhão", "f"), ("direção-geral", "f"),
    ("fortidão", "f"), ("micagem", "f"), ("tropicalidade", "f"), ("aterrissagens", "f"),
    ("boga", "f"), ("mezena", "f"), ("quartola", "f"), ("rematrícula", "f"), ("piracanjuba", "f"),
    ("mangal", "m"), ("mangais", "m"), ("conservante", "m"), ("wok", "m"), ("snowboards", "m"),
    ("histiócito", "m"), ("astro-rei", "m"), ("estremeção", "m"),
    ("selêucida", "mf"), ("toxicodependente", "mf"),
    # the spelling of Portugal and the spelling of Brazil
    ("aqueménida", "mf"), ("aqueménidas", "mf"), ("aquemênida", "mf"), ("aquemênidas", "mf"),
    ("contras", "m"), ("torresões", "m"),
])
def test_noun_gender_follows_the_dictionaries(word, gender):
    assert TugaLexicon.get_noun_gender(word) == gender


# Masculine nouns with an ending that makes a noun feminine, reviewed one by
# one: augmentatives ("cabeção"), compounds of a masculine noun ("samba-canção")
# or of a verb ("porta-bagagem"), and "coração", "tição", "guidão" and the like.
# "meções" is the plural that the English Wiktionary gives "mesão".
MASCULINE_WITH_A_FEMININE_ENDING = {
    "abração", "abrações", "almoção", "almoções", "batidão", "batidões", "bidão", "bidões", "cabeção",
    "cabeções", "cabo-de-secção", "cabos-de-secção", "calção", "calções", "cação", "cações",
    "chi-coração", "chi-corações", "coração", "corações", "crianção", "crianções", "doidão", "doidões",
    "escanção", "escanções", "estado-nação", "estados-nação", "estados-nações", "estremeção",
    "estremeções", "garção", "garções", "gato-selvagem", "gatos-selvagens", "guidão", "guidões",
    "mação", "mações", "meções", "pato-selvagem", "patos-selvagens", "peidão", "peidões",
    "porta-bagagem", "porta-bagagens", "sabidão", "sabidões", "samba-canção", "samba-exaltação",
    "sambas-canção", "sambas-canções", "tição", "tições", "táxi-lotação", "táxis-lotação",
    "valor-verdade", "valores-verdade",
}


def test_a_masculine_noun_with_a_feminine_ending_is_reviewed():
    ending = re.compile("(ção|ções|dade|dades|agem|agens|idão|idões)$")
    listed = {word for word in tugalex._noun_gender_exceptions() if ending.search(word)}
    masculine = {word for word in listed if TugaLexicon.get_noun_gender(word) == "m"}
    assert masculine == MASCULINE_WITH_A_FEMININE_ENDING


# Priberam: "enxó" is "nome feminino no português de Portugal / nome masculino
# no português do Brasil"; "neoplasma" and "cosmorama" are "nome masculino".
@pytest.mark.parametrize("word,gender", [
    ("enxó", "mf"), ("enxós", "mf"),
    ("neoplasma", "m"), ("neoplasmas", "m"),
    ("cosmorama", "m"), ("cosmoramas", "m"),
])
def test_noun_gender_follows_priberam(word, gender):
    assert TugaLexicon.get_noun_gender(word) == gender


def test_each_override_is_in_the_shipped_data():
    with open(OVERRIDES, encoding="utf-8", newline="") as f:
        rows = {row["word"]: row["gender"] for row in csv.DictReader(f)}
    page = (ROOT / "docs" / "datasets.md").read_text(encoding="utf-8")
    assert f"`scripts/noun_gender_overrides.csv` ({len(rows)} rows)" in page
    shipped = {word: TugaLexicon.get_noun_gender(word) or "" for word in rows}
    assert shipped == rows, "run scripts/build_noun_gender.py"
