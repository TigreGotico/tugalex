import csv
import gzip
import json
import os
import re
import unicodedata
from collections import defaultdict
from functools import lru_cache
from typing import Dict, Iterable, List, Tuple, Optional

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


def _toponym_row(place: dict) -> dict:
    return dict(place, demonyms=list(place["demonyms"]))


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
    ``source`` and ``labelled``. The entries are shared: do not edit them.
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


def _false_friend_sense(word: str, source: str, context: Iterable[str]) -> Optional[dict]:
    """The sense of ``word`` that a ``source`` reader means, or None.

    The cue rule comes first. Then a default whose ``lect`` is ``source`` wins
    over a default whose ``lect`` is ``both``.
    """
    senses = [sense for sense in _false_friend_entries().get(word.lower(), {}).get("senses", [])
              if sense["lect"] in (source, "both")]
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


def false_friend_equivalent(word: str, source: str, target: str,
                            context: Iterable[str] = ()) -> Optional[str]:
    """The word that a ``target`` reader uses for the sense of ``word`` that a ``source`` reader means.

    The senses that cover ``source`` have a ``lect`` equal to ``source`` or ``both``.
    The first of them whose ``cues`` occur in ``context`` is chosen. Without such a
    sense, the ``default`` for ``source`` is chosen; a default whose ``lect`` is
    ``source`` wins over one whose ``lect`` is ``both``. Returns its
    ``equivalent`` for ``target``, or None when no sense applies or it has none.
    The word and the context words are compared in lower case.
    """
    sense = _false_friend_sense(word, source, context)
    return None if sense is None else sense.get("equivalent", {}).get(target)


def false_friend_gender(word: str, source: str, target: str,
                        context: Iterable[str] = ()) -> Tuple[Optional[str], Optional[str]]:
    """The gender of ``word`` and of its ``target`` equivalent, for the sense that ``false_friend_equivalent`` picks.

    Each element is "m", "f", "mf" or None. A word that is an adjective in its
    senses has no gender. The pair is (None, None) when the sense has no
    equivalent for ``target``.
    """
    sense = _false_friend_sense(word, source, context)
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
        """
        Return a sorted list of the word forms known for the given region.

        The list comes from ``data/words.csv.gz``, the word forms of the
        Portal da Língua Portuguesa regional dictionary with no pronunciations.

        Parameters:
            region (str): Region code (e.g., "lbx") identifying the dataset to query.

        Returns:
            List[str]: Lowercase word forms of the region, sorted alphabetically.

        Raises:
            ValueError: If the dialect is unsupported.
        """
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

        The first call loads the lexicon (80 to 180 ms and about 4 MB of memory, measured on one machine with Python 3.12); later calls are
        dictionary lookups.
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
        The first lookup also loads the list of listed nouns (170 to 300 ms and
        about 5 MB of memory more than ``get_noun_gender`` needs).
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
        Look up a place name in the toponyms and gentílicos of the Hugging Face
        dataset TigreGotico/dicionario-de-toponimos-e-gentilicos: the Portal
        da Língua Portuguesa list, and the places that the list lacks.

        The files download on first use and stay in the cache (see
        ``tugalex.remote``); the lookup raises ``RemoteDataError`` when it cannot.
        A name can belong to several places ("Belém" is a city of Palestina,
        a city of Jordânia and a town of Lisboa), so the result is a list with
        one dict for each place. The exact spelling is tried first; when the
        list has no such name, the match ignores letter case and accents
        ("evora" finds "Évora"). A cross-reference row ("= Vietnã (PB)") is a
        place of its own with the name "Vietnã" and an empty ``type`` and
        ``part_of``.

        Returns:
            Optional[List[dict]]: for each place ``toponym``, ``type``
                ("cidade", "país", ...), ``part_of`` (the country or region,
                as the list prints it), ``municipality`` (the município of a
                place from the additions file, "" when no row gives one) and
                ``demonyms`` (the gentílicos of that place only); None when
                the dataset has no such name.
        """
        by_name, _ = _toponym_index((remote.TOPONYMS, remote.TOPONYM_ADDITIONS))
        places = by_name.get(word)
        return [_toponym_row(place) for place in places] or None

    @staticmethod
    def gentilic(word: str) -> Optional[List[dict]]:
        """
        The places that a gentílico names, each in the shape of the items of
        :meth:`toponym`. The exact spelling is tried first, then the match
        ignores letter case and accents. None when the list has no such
        gentílico.
        """
        _, by_demonym = _toponym_index((remote.TOPONYMS, remote.TOPONYM_ADDITIONS))
        places = by_demonym.get(word)
        return [_toponym_row(place) for place in places] or None

    @staticmethod
    def is_toponym(word: str) -> bool:
        """True when :meth:`toponym` finds the place."""
        return TugaLexicon.toponym(word) is not None

    @staticmethod
    def deverbal_nouns(verb: str) -> List[str]:
        """
        The nouns that the Portal da Língua Portuguesa dictionary of deverbal
        nouns (Hugging Face dataset TigreGotico/dicionario-de-nomes-deverbais)
        derives from a verb, in the order of the Portal.

        The list downloads on first use (see ``tugalex.remote``). The exact
        spelling is tried first ("calcar" and "calçar" are two verbs). When
        the list has no such verb, the match ignores letter case and accents
        and joins the nouns of every verb with that folded spelling. The list
        is empty when the verb is absent, and the dictionary is not complete.
        """
        nouns_of, _ = _deverbal_index(remote.DEVERBAIS)
        nouns: List[str] = []
        for row in nouns_of.get(verb):
            nouns.extend(noun for noun in row["nouns"] if noun not in nouns)
        return nouns

    @staticmethod
    def source_verb(noun: str) -> Optional[str]:
        """
        The verb that a deverbal noun comes from, or None when the dictionary
        does not list the noun. When two verbs list the same noun ("aclimação"
        under "aclimar" and "aclimatar"), the first one in the file wins. The
        exact spelling is tried first, then the match ignores letter case and
        accents.
        """
        _, verbs_of = _deverbal_index(remote.DEVERBAIS)
        rows = verbs_of.get(noun)
        return rows[0]["verb"] if rows else None
