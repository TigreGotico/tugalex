"""The gender of the usual sense decides; a rare sense of the other gender does not make a noun ``mf``.

The expected genders do not come from tugalex. Each singular is the noun
category of the first sense in the Priberam entry, as the saved page in the
papers library gives it ("Significado de coração, nome masculino"). The
single-gender controls without a saved page have the same gender in MorphoBr
(see tests/test_noun_gender.py).
"""
import pytest

from tugalex import TugaLexicon


@pytest.mark.parametrize("word,gender", [
    ("coração", "m"), ("corações", "m"),
    ("moto", "f"), ("motos", "f"),
    ("visão", "f"), ("visões", "f"),
    ("cabeça", "f"), ("cabeças", "f"),
    ("libido", "f"), ("libidos", "f"),
    ("cabo", "m"), ("cabos", "m"),
])
def test_usual_sense_gives_one_gender(word, gender):
    assert TugaLexicon.get_noun_gender(word) == gender


# Priberam: "nome de dois géneros".
@pytest.mark.parametrize("word", [
    "estudante", "artista", "colega", "jovem", "jornalista",
    "dentista", "turista", "cliente", "pianista", "intérprete",
])
def test_common_gender_nouns_stay_mf(word):
    assert TugaLexicon.get_noun_gender(word) == "mf"


@pytest.mark.parametrize("word,gender", [
    ("mão", "f"), ("noite", "f"), ("casa", "f"), ("cidade", "f"), ("lei", "f"),
    ("flor", "f"), ("ponte", "f"), ("carro", "m"), ("dia", "m"), ("mapa", "m"),
])
def test_single_gender_nouns_keep_their_gender(word, gender):
    assert TugaLexicon.get_noun_gender(word) == gender
