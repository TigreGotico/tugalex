"""Toponym and deverbal-noun lookups and the on-demand download of their dataset.

The unit tests read a small file that sits in the cache of the pinned dataset,
so they use no network. ``test_pinned_dataset_download`` fetches the real file
and runs only with TUGALEX_NETWORK=1.
"""
import hashlib
import json
import os

import pytest

from tugalex import TugaLexicon, remote
from tugalex.remote import RemoteDataError

URL = "https://www.portaldalinguaportuguesa.org/"
ROWS = [
    ("Évora", "cidade", "eborense", "nome", "Évora (Portugal)"),
    ("Évora", "cidade", "eborense", "adjetivo", "Évora (Portugal)"),
    ("Lisboa", "cidade", "lisboano", "adjetivo", "Lisboa (Portugal)"),
    ("Lisboa", "cidade", "lisboeta", "nome", "Lisboa (Portugal)"),
    ("= Vietnã (PB)", "", "vietnamita", "adjetivo", ""),
    ("Belém", "cidade", "belemita", "nome", "Jordânia"),
    ("Belém", "cidade", "belenense", "nome", "Palestina"),
    ("Belém", "cidade", "betlemita", "nome", "Palestina"),
    ("Belém", "vila", "belenense", "nome", "Lisboa (Portugal)"),
    ("Belem", "vila", "belemense", "nome", "Pará"),
]


def _jsonl(rows):
    return "".join(
        json.dumps(dict(toponym=t, type=k, demonym=d, demonym_pos=p, part_of=o,
                        continuation=False, source_url=URL), ensure_ascii=False) + "\n"
        for t, k, d, p, o in rows
    ).encode("utf-8")


DEVERBAL_ROWS = [
    ("abalar", ["abalamento", "abaladura", "abaladela", "abalada", "abalo"]),
    ("aclimar", ["aclimação"]),
    ("aclimatar", ["aclimatação", "aclimação"]),
    ("calcar", ["calcadura", "calcada", "calcadela", "calcamento", "calcagem", "calcão"]),
    ("calçar", ["calçadura", "calçamento"]),
]


@pytest.fixture
def cached_deverbal(tmp_path, monkeypatch):
    data = "".join(
        json.dumps(dict(verb=v, verb_id=1, nouns=n, noun_ids=[1] * len(n), source_url=URL),
                   ensure_ascii=False) + "\n" for v, n in DEVERBAL_ROWS
    ).encode("utf-8")
    fixture = remote.RemoteFile("test/deverbais", "0" * 40, "data/d.jsonl",
                                hashlib.sha256(data).hexdigest())
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.delenv("TUGALEX_OFFLINE", raising=False)
    monkeypatch.setattr(remote, "DEVERBAIS", fixture)
    target = remote.cache_path(fixture)
    target.parent.mkdir(parents=True)
    target.write_bytes(data)


def test_deverbal_nouns_keep_portal_order(cached_deverbal):
    assert TugaLexicon.deverbal_nouns("Abalar") == [
        "abalamento", "abaladura", "abaladela", "abalada", "abalo"]
    assert TugaLexicon.deverbal_nouns("cantar") == []


def test_source_verb(cached_deverbal):
    assert TugaLexicon.source_verb("abalo") == "abalar"
    assert TugaLexicon.source_verb("ABALAÇÃO") is None
    assert TugaLexicon.source_verb("aclimatacao") == "aclimatar"


def test_exact_verb_beats_folded_collision(cached_deverbal):
    assert TugaLexicon.deverbal_nouns("calcar") == [
        "calcadura", "calcada", "calcadela", "calcamento", "calcagem", "calcão"]
    assert TugaLexicon.deverbal_nouns("calçar") == ["calçadura", "calçamento"]
    assert TugaLexicon.source_verb("calçadura") == "calçar"


def test_folded_verb_merges_colliding_verbs(cached_deverbal):
    assert TugaLexicon.deverbal_nouns("CALCAR") == [
        "calcadura", "calcada", "calcadela", "calcamento", "calcagem", "calcão", "calçadura", "calçamento"]


def test_source_verb_first_listed_verb_wins(cached_deverbal):
    assert TugaLexicon.source_verb("aclimação") == "aclimar"


def test_deverbal_nouns_is_a_copy(cached_deverbal):
    TugaLexicon.deverbal_nouns("abalar").clear()
    assert len(TugaLexicon.deverbal_nouns("abalar")) == 5


ADDITION_ROWS = [("Serafão", "aldeia", "serafonense", "Braga (Portugal)", "Fafe")]


def _additions_jsonl(rows):
    return "".join(
        json.dumps({"toponym": t, "type": k, "demonym": d, "demonym_pos": "nome",
                    "part_of": o, "municipality": m, "continuation": False,
                    "source_url": URL}, ensure_ascii=False) + "\n"
        for t, k, d, o, m in rows
    ).encode("utf-8")


def _cache_dataset(tmp_path, monkeypatch, portal_rows, addition_rows):
    """Caches fixture copies of both toponym files and points the pins at them."""
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.delenv("TUGALEX_OFFLINE", raising=False)
    for setting, path, data in (
        ("TOPONYMS", "data/t.jsonl", _jsonl(portal_rows)),
        ("TOPONYM_ADDITIONS", "data/a.jsonl", _additions_jsonl(addition_rows)),
    ):
        fixture = remote.RemoteFile("test/toponyms", "0" * 40, path,
                                    hashlib.sha256(data).hexdigest())
        monkeypatch.setattr(remote, setting, fixture)
        target = remote.cache_path(fixture)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


@pytest.fixture
def cached(tmp_path, monkeypatch):
    _cache_dataset(tmp_path, monkeypatch, ROWS, ADDITION_ROWS)
    return remote.TOPONYMS


def test_additions_fill_an_empty_municipality(tmp_path, monkeypatch):
    _cache_dataset(
        tmp_path, monkeypatch,
        [("Vilarinho", "aldeia", "vilarinhense", "nome", "Braga (Portugal)")],
        [("Vilarinho", "aldeia", "vilarinhense", "Braga (Portugal)", "Fafe"),
         ("Vilarinho", "aldeia", "vilarinhense", "Braga (Portugal)", "Vizela")],
    )
    assert TugaLexicon.toponym("Vilarinho") == [{
        "toponym": "Vilarinho", "type": "aldeia", "part_of": "Braga (Portugal)",
        "municipality": "Fafe", "demonyms": ["vilarinhense"],
    }]


def test_municipio_row_merges_into_the_cidade_of_the_same_name(tmp_path, monkeypatch):
    _cache_dataset(
        tmp_path, monkeypatch,
        [("Vitória", "cidade", "vitoriense", "nome", "Espírito Santo (Brasil)"),
         ("São Luís", "cidade", "são-luisense", "nome", "Maranhão (Brasil)")],
        [("Vitória", "município", "capixaba", "Espírito Santo (Brasil)", ""),
         ("São Luís", "município", "ludovicense", "Maranhão (Brasil)", ""),
         ("Caém", "município", "caenense", "Bahia (Brasil)", "")],
    )
    assert TugaLexicon.toponym("Vitória") == [{
        "toponym": "Vitória", "type": "cidade", "part_of": "Espírito Santo (Brasil)",
        "municipality": "", "demonyms": ["vitoriense", "capixaba"],
    }]
    assert [p["demonyms"] for p in TugaLexicon.toponym("São Luís")] == [
        ["são-luisense", "ludovicense"]]
    assert [p["type"] for p in TugaLexicon.toponym("Caém")] == ["município"]
    assert [p["toponym"] for p in TugaLexicon.gentilic("capixaba")] == ["Vitória"]


def test_concelho_row_joins_the_vila_or_cidade_of_the_same_name(tmp_path, monkeypatch):
    _cache_dataset(
        tmp_path, monkeypatch,
        [("Vilanova", "vila", "vilanovense", "nome", "Porto (Portugal)"),
         ("Cidadela", "cidade", "cidadelense", "nome", "Porto (Portugal)")],
        [("Vilanova", "concelho", "vilanovês", "Porto (Portugal)", ""),
         ("Cidadela", "concelho", "cidadino", "Porto (Portugal)", ""),
         ("Novelas", "concelho", "novelense", "Porto (Portugal)", "")],
    )
    assert TugaLexicon.toponym("Vilanova") == [{
        "toponym": "Vilanova", "type": "vila", "part_of": "Porto (Portugal)",
        "municipality": "", "demonyms": ["vilanovense", "vilanovês"],
    }]
    assert TugaLexicon.toponym("Cidadela") == [{
        "toponym": "Cidadela", "type": "cidade", "part_of": "Porto (Portugal)",
        "municipality": "", "demonyms": ["cidadelense", "cidadino"],
    }]
    assert TugaLexicon.toponym("Novelas") == [{
        "toponym": "Novelas", "type": "concelho", "part_of": "Porto (Portugal)",
        "municipality": "", "demonyms": ["novelense"],
    }]


def test_toponym_merges_rows_of_one_place(cached):
    assert TugaLexicon.toponym("Évora") == [{
        "toponym": "Évora", "type": "cidade", "part_of": "Évora (Portugal)",
        "municipality": "", "demonyms": ["eborense"],
    }]


def test_toponym_reads_the_additions_file(cached):
    assert TugaLexicon.toponym("Serafão") == [{
        "toponym": "Serafão", "type": "aldeia", "part_of": "Braga (Portugal)",
        "municipality": "Fafe", "demonyms": ["serafonense"],
    }]


def test_additions_match_ignores_case_and_accents(cached):
    assert [p["toponym"] for p in TugaLexicon.toponym("serafao")] == ["Serafão"]


def test_gentilic_of_an_addition_gives_the_place(cached):
    assert [p["toponym"] for p in TugaLexicon.gentilic("serafonense")] == ["Serafão"]


def test_is_toponym_for_an_addition(cached):
    assert TugaLexicon.is_toponym("Serafão")


def test_toponym_ignores_case_and_accents(cached):
    assert [p["toponym"] for p in TugaLexicon.toponym("EVORA")] == ["Évora"]
    assert [p["toponym"] for p in TugaLexicon.toponym("évora")] == ["Évora"]


def test_toponym_unknown_word(cached):
    assert TugaLexicon.toponym("mesa") is None
    assert not TugaLexicon.is_toponym("mesa")
    assert TugaLexicon.is_toponym("lisboa")


def test_cross_reference_row_names_the_place(cached):
    assert TugaLexicon.toponym("Vietnã") == [{
        "toponym": "Vietnã", "type": "", "part_of": "", "municipality": "",
        "demonyms": ["vietnamita"],
    }]


def test_homonym_places_stay_apart(cached):
    places = TugaLexicon.toponym("Belém")
    assert [(p["part_of"], p["demonyms"]) for p in places] == [
        ("Jordânia", ["belemita"]),
        ("Palestina", ["belenense", "betlemita"]),
        ("Lisboa (Portugal)", ["belenense"]),
    ]


def test_exact_spelling_beats_folded_match(cached):
    assert [p["part_of"] for p in TugaLexicon.toponym("Belem")] == ["Pará"]
    assert len(TugaLexicon.toponym("belem")) == 4


def test_gentilic_gives_the_place(cached):
    assert [p["toponym"] for p in TugaLexicon.gentilic("Lisboeta")] == ["Lisboa"]
    assert [p["part_of"] for p in TugaLexicon.gentilic("belenense")] == [
        "Palestina", "Lisboa (Portugal)"]
    assert TugaLexicon.gentilic("eborense")[0]["part_of"] == "Évora (Portugal)"
    assert TugaLexicon.gentilic("mesa") is None


def test_result_is_a_copy(cached):
    TugaLexicon.toponym("Lisboa")[0]["demonyms"].clear()
    assert TugaLexicon.toponym("Lisboa")[0]["demonyms"] == ["lisboano", "lisboeta"]


def test_offline_without_cache_names_url_and_cache_path(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.setenv("TUGALEX_OFFLINE", "1")
    with pytest.raises(RemoteDataError) as error:
        remote.fetch(remote.TOPONYMS)
    assert remote.TOPONYMS.url in str(error.value)
    assert str(remote.cache_path(remote.TOPONYMS)) in str(error.value)


def test_offline_additions_without_cache_names_url_and_cache_path(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.setenv("TUGALEX_OFFLINE", "1")
    with pytest.raises(RemoteDataError) as error:
        remote.fetch(remote.TOPONYM_ADDITIONS)
    assert remote.TOPONYM_ADDITIONS.url in str(error.value)
    assert str(remote.cache_path(remote.TOPONYM_ADDITIONS)) in str(error.value)


def test_corrupt_cache_is_not_used_offline(cached, monkeypatch):
    remote.cache_path(cached).write_bytes(b"{}\n")
    monkeypatch.setenv("TUGALEX_OFFLINE", "1")
    with pytest.raises(RemoteDataError):
        remote.fetch(cached)


def test_no_network_error_names_url_and_cache_path(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.delenv("TUGALEX_OFFLINE", raising=False)
    unreachable = remote.RemoteFile("test/x", "1" * 40, "d.jsonl", "0" * 64)
    monkeypatch.setattr(remote, "HF_URL", "http://127.0.0.1:9/{repo}/{revision}/{path}")
    with pytest.raises(RemoteDataError) as error:
        remote.fetch(unreachable)
    assert unreachable.url in str(error.value)
    assert str(remote.cache_path(unreachable)) in str(error.value)


def test_cache_path_follows_xdg_cache_home(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    assert remote.cache_path(remote.TOPONYMS) == (
        tmp_path / "tugalex" / "TigreGotico/dicionario-de-toponimos-e-gentilicos"
        / remote.TOPONYMS.revision / "data/toponimos.jsonl"
    )


@pytest.mark.network
@pytest.mark.skipif(os.environ.get("TUGALEX_NETWORK") != "1", reason="set TUGALEX_NETWORK=1")
def test_pinned_dataset_download(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.delenv("TUGALEX_OFFLINE", raising=False)
    path = remote.fetch(remote.TOPONYMS)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == remote.TOPONYMS.sha256
    assert len(path.read_text(encoding="utf-8").splitlines()) == 3114
    assert "lisboeta" in TugaLexicon.toponym("Lisboa")[0]["demonyms"]
    assert TugaLexicon.toponym("Porto")[0]["demonyms"] == ["portuense"]
    assert TugaLexicon.toponym("Évora")[0]["part_of"] == "Évora (Portugal)"
    assert [(p["part_of"], p["demonyms"]) for p in TugaLexicon.toponym("Belém")] == [
        ("Jordânia", ["belemita"]),
        ("Palestina", ["belenense", "betlemita"]),
        ("Lisboa (Portugal)", ["belenense"]),
        ("Alagoas (Brasil)", ["belenense"]),
        ("Paraíba (Brasil)", ["belenense"]),
        ("Pará (Brasil)", ["belenense"]),
    ]
    assert [p["toponym"] for p in TugaLexicon.gentilic("lisboeta")] == ["Lisboa"]
    assert [p["demonyms"] for p in TugaLexicon.toponym("Fafe")] == [["fafense"]]


@pytest.mark.network
@pytest.mark.skipif(os.environ.get("TUGALEX_NETWORK") != "1", reason="set TUGALEX_NETWORK=1")
def test_pinned_additions_download(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.delenv("TUGALEX_OFFLINE", raising=False)
    path = remote.fetch(remote.TOPONYM_ADDITIONS)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == remote.TOPONYM_ADDITIONS.sha256
    assert len(path.read_text(encoding="utf-8").splitlines()) == 5311
    assert TugaLexicon.toponym("Serafão")[0]["municipality"] == "Fafe"
    assert TugaLexicon.toponym("Serafão")[0]["demonyms"] == ["serafonense"]
    assert [p["toponym"] for p in TugaLexicon.gentilic("serafonense")] == ["Serafão"]
    assert TugaLexicon.toponym("Díli") == [{
        "toponym": "Díli", "type": "cidade", "part_of": "Timor-Leste",
        "municipality": "", "demonyms": ["diliense"],
    }]
    braganca = [p for p in TugaLexicon.toponym("Bragança") if p["part_of"] == "Bragança (Portugal)"]
    assert braganca == [{
        "toponym": "Bragança", "type": "cidade", "part_of": "Bragança (Portugal)",
        "municipality": "", "demonyms": ["bragancês", "bragantino", "bragançano", "brigantino", "braganção"],
    }]
    assert TugaLexicon.toponym("Mértola") == [{
        "toponym": "Mértola", "type": "vila", "part_of": "Beja (Portugal)",
        "municipality": "", "demonyms": ["mertolense", "mertolino", "mertolengo"],
    }]
    assert TugaLexicon.toponym("Marvão") == [{
        "toponym": "Marvão", "type": "concelho", "part_of": "Portalegre (Portugal)",
        "municipality": "", "demonyms": ["marvanense"],
    }]
    assert len(TugaLexicon.toponym("Ariquemes")) == 1
    assert [(p["type"], p["demonyms"]) for p in TugaLexicon.toponym("Mesquita")
            if p["part_of"] == "Rio de Janeiro (Brasil)"] == [("cidade", ["mesquitense"])]
    assert TugaLexicon.toponym("Acrelândia") == [{
        "toponym": "Acrelândia", "type": "município", "part_of": "Acre (Brasil)",
        "municipality": "", "demonyms": ["acrelandense"],
    }]
    vitoria = TugaLexicon.toponym("Vitória")
    assert [(p["type"], p["part_of"]) for p in vitoria] == [
        ("cidade", "Espírito Santo (Brasil)")]
    assert vitoria[0]["demonyms"] == ["vitoriense", "capixaba"]


@pytest.mark.network
@pytest.mark.skipif(os.environ.get("TUGALEX_NETWORK") != "1", reason="set TUGALEX_NETWORK=1")
def test_pinned_deverbal_download(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.delenv("TUGALEX_OFFLINE", raising=False)
    path = remote.fetch(remote.DEVERBAIS)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == remote.DEVERBAIS.sha256
    assert len(path.read_text(encoding="utf-8").splitlines()) == 6219
    assert TugaLexicon.deverbal_nouns("abalar") == [
        "abalamento", "abaladura", "abaladela", "abalada", "abalo"]
    assert TugaLexicon.deverbal_nouns("cantar") == ["cantada", "canto", "cantoria"]
    assert TugaLexicon.deverbal_nouns("falar") == ["falação", "fala"]
    assert TugaLexicon.deverbal_nouns("calcar") == [
        "calcadura", "calcada", "calcadela", "calcamento", "calcagem", "calcão"]
    assert TugaLexicon.deverbal_nouns("calçar") == ["calçadura", "calçamento"]
    assert TugaLexicon.source_verb("canto") == "cantar"
    assert TugaLexicon.source_verb("aclimação") == "aclimar"
