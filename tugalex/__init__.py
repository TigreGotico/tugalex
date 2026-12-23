import csv
import gzip
import json
import os
import re
import unicodedata
from collections import defaultdict
from functools import lru_cache
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from tugalex import remote

_DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
NOUN_GENDER_PATH = os.path.join(_DATA_DIR, "noun_gender_exceptions.csv.gz")
LISTED_NOUNS_PATH = os.path.join(_DATA_DIR, "listed_nouns.csv.gz")
GIVEN_NAMES_PATH = os.path.join(_DATA_DIR, "given_names.csv.gz")
WORDLIST_PATH = os.path.join(_DATA_DIR, "words.csv.gz")
VARIANT_PAIRS_PATH = os.path.join(_DATA_DIR, "variant_pairs.json")
FALSE_FRIENDS_PATH = os.path.join(_DATA_DIR, "false_friends.json")

# Suffix rules for the gender of a Portuguese noun, singular or plural. The
# first match wins. Each rule is right for at least 80% of the nouns it
# matches in the source of noun_gender_exceptions.csv.gz (see
# scripts/build_noun_gender.py); the exceptions file lists the nouns the
# rules get wrong or do not cover, and the closed-class words.
NOUN_GENDER_SUFFIXES: Tuple[Tuple[str, str], ...] = (
    ("f", r"ç(?:ão|ões)$"),
    ("f", r"s(?:ão|ões)$"),
    ("f", r"dades?$"),
    ("f", r"tudes?$"),
    ("f", r"(?:gem|gens)$"),
    ("f", r"ezas?$"),
    ("f", r"ises?$"),
    ("m", r"(?<!ã)os?$"),
    ("m", r"(?:or|ores)$"),
    ("m", r"umes?$"),
    ("m", r"gramas?$"),
    ("f", r"as?$"),
)
_NOUN_GENDER_PATTERNS = tuple((gender, re.compile(suffix)) for gender, suffix in NOUN_GENDER_SUFFIXES)


def suffix_noun_gender(word: str) -> Optional[str]:
    """The gender that the suffix rules alone give a noun, or None."""
    return next((gender for gender, suffix in _NOUN_GENDER_PATTERNS if suffix.search(word)), None)


@lru_cache(maxsize=1)
def _noun_gender_exceptions() -> Dict[str, str]:
    with gzip.open(NOUN_GENDER_PATH, "rt", encoding="utf-8", newline="") as f:
        return {row["word"]: row["gender"] for row in csv.DictReader(f)}


@lru_cache(maxsize=1)
def _listed_nouns() -> frozenset:
    """The listed nouns whose gender the suffix rules give right."""
    with gzip.open(LISTED_NOUNS_PATH, "rt", encoding="utf-8", newline="") as f:
        return frozenset(row["word"] for row in csv.DictReader(f))


@lru_cache(maxsize=1)
def _given_names() -> Dict[str, str]:
    with gzip.open(GIVEN_NAMES_PATH, "rt", encoding="utf-8", newline="") as f:
        return {row["name"]: row["gender"] for row in csv.DictReader(f)}


def _lookup_key(word: str) -> str:
    """Case-folded word without accents."""
    decomposed = unicodedata.normalize("NFD", word.strip().casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


class _Index:
    """Items by exact key and by folded key; a lookup tries the exact key first."""

    def __init__(self) -> None:
        self.exact: Dict[str, list] = {}
        self.folded: Dict[str, list] = {}

    def add(self, key: str, item) -> None:
        for table, k in ((self.exact, key), (self.folded, _lookup_key(key))):
            items = table.setdefault(k, [])
            if not any(item is other for other in items):
                items.append(item)

    def get(self, word: str) -> list:
        return self.exact.get(word) or self.folded.get(_lookup_key(word), [])


def _toponym_rows(files: Tuple[remote.RemoteFile, ...]) -> Iterable[dict]:
    for file in files:
        with open(remote.fetch(file), encoding="utf-8") as f:
            for line in f:
                yield json.loads(line)


@lru_cache(maxsize=2)
def _toponym_index(files: Tuple[remote.RemoteFile, ...]) -> Tuple[_Index, _Index]:
    """
    Places by name, and places by demonym. One place per name, type and part_of.
    A município or concelho row joins the cidade, or else the vila, of the same
    name and part_of, when an earlier file has one.
    """
    by_name, by_demonym = _Index(), _Index()
    places: Dict[Tuple[str, str, str], dict] = {}
    for row in _toponym_rows(files):
        name = row["toponym"]
        if name.startswith("= "):
            name = re.sub(r"\s*\([^)]*\)$", "", name[2:])
        kind = row["type"]
        if kind in ("município", "concelho"):
            kind = next((host for host in ("cidade", "vila")
                         if (name, host, row["part_of"]) in places), kind)
        ident = (name, kind, row["part_of"])
        if ident not in places:
            places[ident] = {"toponym": name, "type": kind,
                             "part_of": row["part_of"],
                             "municipality": "",
                             "demonyms": []}
            by_name.add(name, places[ident])
        place = places[ident]
        place["municipality"] = place["municipality"] or row.get("municipality", "")
        if row["demonym"] not in place["demonyms"]:
            place["demonyms"].append(row["demonym"])
        by_demonym.add(row["demonym"], place)
    return by_name, by_demonym


@lru_cache(maxsize=2)
def _deverbal_index(file: remote.RemoteFile) -> Tuple[_Index, _Index]:
    """Verb -> its nouns, and noun -> the verbs that list it, in file order."""
    nouns_of, verbs_of = _Index(), _Index()
    with open(remote.fetch(file), encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            nouns_of.add(row["verb"], row)
            for noun in row["nouns"]:
                verbs_of.add(noun, row)
    return nouns_of, verbs_of


@lru_cache(maxsize=1)
def _wordlists() -> Dict[str, List[str]]:
    """Region code -> sorted word forms, read from words.csv.gz."""
    wordlists: Dict[str, List[str]] = defaultdict(list)
    with gzip.open(WORDLIST_PATH, "rt", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            for region in row["regions"].split():
                wordlists[region].append(row["word"])
    return dict(wordlists)


@lru_cache(maxsize=1)
def _variant_pairs() -> List[dict]:
    with open(VARIANT_PAIRS_PATH, encoding="utf-8") as f:
        return json.load(f)["pairs"]


@lru_cache(maxsize=1)
def _false_friend_entries() -> Dict[str, dict]:
    with open(FALSE_FRIENDS_PATH, encoding="utf-8") as f:
        return {entry["word"]: entry for entry in json.load(f)["words"]}


def variant_pairs(status: Tuple[str, ...] = ("supported", "partial", "ruled")) -> List[dict]:
    """The pt-BR/pt-PT vocabulary pairs whose status is in ``status``.

    Status is "supported" (the Priberam entry of each side carries its regional
    label), "partial" (one side does), "unlabelled" (neither does) or "ruled" (a
    native ruling admits the pair, see its ``ruling``). Each entry has ``br``,
    ``pt``, ``pos``, ``status``, and ``br_side`` and ``pt_side`` with ``quote``,
    ``source`` and ``labelled``. An entry can also have ``plural`` (``br`` and ``pt``) and
    ``plural_sources``. The entries are shared: do not edit them.
    """
    return [pair for pair in _variant_pairs() if pair["status"] in status]


def br_to_pt_map(status: Tuple[str, ...] = ("supported", "partial", "ruled")) -> Dict[str, List[str]]:
    """Brazilian word -> its European forms, in file order. A word can have several."""
    mapping: Dict[str, List[str]] = {}
    for pair in variant_pairs(status):
        mapping.setdefault(pair["br"], []).append(pair["pt"])
    return mapping


def pt_to_br_map(status: Tuple[str, ...] = ("supported", "partial", "ruled")) -> Dict[str, List[str]]:
    """European word -> its Brazilian forms, in file order. A word can have several.

    A pair with ``direction`` "br-to-pt" is left out: its European form is not
    safe to convert back.
    """
    mapping: Dict[str, List[str]] = {}
    for pair in variant_pairs(status):
        if pair.get("direction") != "br-to-pt":
            mapping.setdefault(pair["pt"], []).append(pair["br"])
    return mapping


def false_friends() -> Dict[str, List[dict]]:
    """Words whose sense differs between pt-BR and pt-PT: word -> senses.

    Each sense has ``region_label``, ``quote``, ``source`` and ``note``. The
    keys are the set of words to avoid in a vocabulary conversion. The senses
    are shared: do not edit them.
    """
    return {word: entry["senses"] for word, entry in _false_friend_entries().items()}


def _beside(phrases: Sequence[str], words: List[str], end: bool) -> bool:
    """Whether one of ``phrases`` stands at the start (``end`` False) or the end of ``words``."""
    for phrase in phrases:
        phrase_words = phrase.split()
        size = len(phrase_words)
        if (words[-size:] if end else words[:size]) == phrase_words:
            return True
    return False


def _false_friend_sense(word: str, source: str, context: Iterable[str],
                        before: Sequence[str], after: Sequence[str]) -> Optional[dict]:
    """The sense of ``word`` that a ``source`` reader means, or None.

    A sense with a ``before`` or ``after`` phrase that stands beside the word comes first. Then the
    cue rule. Then a default whose ``lect`` is ``source`` wins over a default whose ``lect`` is ``both``.
    """
    senses = [sense for sense in _false_friend_entries().get(word.lower(), {}).get("senses", [])
              if sense["lect"] in (source, "both")]
    before = [item.lower() for item in before]
    after = [item.lower() for item in after]
    for sense in senses:
        if _beside(sense.get("before", ()), before, True) or _beside(sense.get("after", ()), after, False):
            return sense
    context_words = {item.lower() for item in context}
    for sense in senses:
        if context_words.intersection(sense.get("cues", ())):
            return sense
    for sense in senses:
        if sense.get("default") and sense["lect"] == source:
            return sense
    for sense in senses:
        if sense.get("default"):
            return sense
    return None


def false_friend_equivalent(word: str, source: str, target: str, context: Iterable[str] = (),
                            *, before: Sequence[str] = (), after: Sequence[str] = ()) -> Optional[str]:
    """
    The ``target`` word for the sense of ``word`` that a ``source`` reader means, or None.

    ``before`` and ``after`` are the words on each side of ``word``, in text order, up to the nearest
    punctuation: ``before[-1]`` and ``after[0]`` are the direct neighbours. A sense whose ``before`` or
    ``after`` phrase stands beside the word wins. Otherwise a sense whose ``cues`` occur in ``context``
    wins; otherwise the default sense applies.
    """
    sense = _false_friend_sense(word, source, context, before, after)
    return None if sense is None else sense.get("equivalent", {}).get(target)


def false_friend_equivalent_plural(word: str, source: str, target: str, context: Iterable[str] = (),
                                   *, before: Sequence[str] = (), after: Sequence[str] = ()) -> Optional[str]:
    """
    The stored plural of the ``target`` equivalent that ``false_friend_equivalent`` picks, or None.

    A sense has an ``equivalent_plural`` only when the regular plural rule cannot give it ("peão" has "peões").
    ``before`` and ``after`` select the sense as in ``false_friend_equivalent``.
    """
    sense = _false_friend_sense(word, source, context, before, after)
    return None if sense is None else sense.get("equivalent_plural", {}).get(target)


def false_friend_gender(word: str, source: str, target: str, context: Iterable[str] = (),
                        *, before: Sequence[str] = (), after: Sequence[str] = ()) -> Tuple[Optional[str], Optional[str]]:
    """The gender of ``word`` and of its ``target`` equivalent, for the sense that ``false_friend_equivalent`` picks.

    Each element is "m", "f", "mf" or None; the pair is (None, None) when that sense has no ``target`` equivalent.
    ``before`` and ``after`` select the sense as in ``false_friend_equivalent``.
    """
    sense = _false_friend_sense(word, source, context, before, after)
    if sense is None or target not in sense.get("equivalent", {}):
        return None, None
    entry = _false_friend_entries()[word.lower()]
    return entry.get("gender"), sense.get("equivalent_gender", {}).get(target)


class TugaLexicon:
    """
    A lexicon of Portuguese: the word list of the regional pronunciation
    dictionary of the Portal da Língua Portuguesa and the gender of common nouns
    and given names.

    The word list covers six regions: ``lbx`` (Lisbon, Portugal), ``rjx``
    (Rio de Janeiro, Brazil), ``spx`` (São Paulo, Brazil), ``lda`` (Luanda,
    Angola), ``mpx`` (Maputo, Mozambique) and ``dli`` (Dili, Timor-Leste).
    """

    def get_wordlist(self, region: str = "lbx") -> List[str]:
        """The sorted, lowercase word forms of ``region``. Raises ValueError for an unknown region."""
        try:
            return list(_wordlists()[region])
        except KeyError as e:
            raise ValueError(f"Unsupported dialect: {region}") from e

    @staticmethod
    def get_noun_gender(word: str) -> Optional[str]:
        """The gender of a Portuguese common noun, singular or plural, in any letter case.

        Returns "m", "f", "mf" for a noun of both genders (a common-gender noun
        such as "artista", or one whose gender changes with its meaning, such as
        "rádio"), or None. The exceptions list decides first, then the suffix
        rules (``NOUN_GENDER_SUFFIXES``). A determiner, pronoun, article or
        contraction gets its own gender ("uma", "da" f; "um", "do" m). A word
        that Wiktionary lists only in a closed class with no gender ("ainda",
        "para", "cada") is listed with none and gets None, as does an unlisted
        word that no rule matches.

        """
        word = word.lower()
        exceptions = _noun_gender_exceptions()
        if word in exceptions:
            return exceptions[word] or None
        return suffix_noun_gender(word)

    @staticmethod
    def listed_noun_gender(word: str) -> Optional[str]:
        """The gender of a word that the lexicon lists with a gender, or None.

        Unlike ``get_noun_gender``, it never guesses from a suffix: an unlisted
        word ("ursão"), a word that the lexicon lists only in a closed class
        ("ainda") and a word with no noun entry give None. A word with a
        grammatical gender ("uma", "do") and a noun form ("vezes") are listed.
        """
        word = word.lower()
        exceptions = _noun_gender_exceptions()
        if word in exceptions:
            return exceptions[word] or None
        if word in _listed_nouns():
            return suffix_noun_gender(word)
        return None

    @staticmethod
    def get_given_name_gender(name: str) -> Optional[str]:
        """The gender of a given name such as "Isabel" or "João": "m", "f", "mf" ("Darci"), or None if not listed.

        The list holds regnal names ("Pio", "Isabel"), the Brazilian census
        names that match a Wikidata given name, and the Wikidata given names
        marked Portuguese (see ``scripts/build_given_names.py``). The match is
        exact: a name is written as in running text, with its capital letter
        and accents, so "isabel" and "joão" are not found.
        """
        return _given_names().get(name)

    @staticmethod
    def toponym(word: str) -> Optional[List[dict]]:
        """
        The places named ``word`` in the toponym dataset of
        TigreGotico/dicionario-de-toponimos-e-gentilicos, one dict each, or None.

        The exact spelling is tried first, then the match ignores case and accents
        ("evora" finds "Évora"). Each dict has ``toponym``, ``type``, ``part_of``,
        ``municipality`` and ``demonyms``. The dataset downloads on first use
        (see ``tugalex.remote``).
        """
        by_name, _ = _toponym_index((remote.TOPONYMS, remote.TOPONYM_ADDITIONS))
        places = by_name.get(word)
        return [dict(place, demonyms=list(place["demonyms"])) for place in places] or None

    @staticmethod
    def gentilic(word: str) -> Optional[List[dict]]:
        """The places that the gentílico ``word`` names, in the shape of :meth:`toponym`, or None."""
        _, by_demonym = _toponym_index((remote.TOPONYMS, remote.TOPONYM_ADDITIONS))
        places = by_demonym.get(word)
        return [dict(place, demonyms=list(place["demonyms"])) for place in places] or None

    @staticmethod
    def is_toponym(word: str) -> bool:
        """True when :meth:`toponym` finds the place."""
        return TugaLexicon.toponym(word) is not None

    @staticmethod
    def deverbal_nouns(verb: str) -> List[str]:
        """
        The deverbal nouns of ``verb`` in the order of the Portal, from the dataset
        TigreGotico/dicionario-de-nomes-deverbais; an empty list when the verb is absent.

        The exact spelling is tried first ("calcar" and "calçar" are two verbs), then
        the match ignores case and accents. The dataset downloads on first use.
        """
        nouns_of, _ = _deverbal_index(remote.DEVERBAIS)
        nouns: List[str] = []
        for row in nouns_of.get(verb):
            nouns.extend(noun for noun in row["nouns"] if noun not in nouns)
        return nouns

    @staticmethod
    def source_verb(noun: str) -> Optional[str]:
        """
        The verb that the deverbal noun ``noun`` comes from, or None. When two verbs
        list it ("aclimação" under "aclimar" and "aclimatar"), the first in the file wins.
        """
        _, verbs_of = _deverbal_index(remote.DEVERBAIS)
        rows = verbs_of.get(noun)
        return rows[0]["verb"] if rows else None
