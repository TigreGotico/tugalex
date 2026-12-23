#!/usr/bin/env python3
"""Regenerate tugalex's list of noun-gender exceptions.

Developer tool (network). ``TugaLexicon.get_noun_gender`` reads a noun's
gender from suffix rules (``tugalex.NOUN_GENDER_SUFFIXES``) and from
``tugalex/data/noun_gender_exceptions.csv.gz``. This script compares the
suffix rules against the genders that the English Wiktionary gives every
Portuguese common noun, as extracted by wiktextract and published by
kaikki.org, and writes the nouns the rules get wrong or do not cover. Nouns
of both genders are always written as ``mf``: a common-gender noun ("o/a
artista"), a noun whose gender changes with its meaning ("o rádio"/"a
rádio"), or a noun whose gender differs between Portugal and Brazil.
Nothing else from the download is kept.

The genders come from the head templates of the noun entries (``{{pt-noun|f}}``,
``{{head|pt|noun form|g=m}}``). Plurals and the feminine or masculine
counterparts come from the ``forms`` of each entry, so no plural is derived by
rule. A word gets the union of the genders of all its entries, so two
etymologies of one spelling with different genders ("capital") give ``mf``.
A gender with a usage label such as "obsolete" or "nonstandard" is dropped
when the entry also gives an unlabelled gender, and an entry whose every
sense is marginal (obsolete, archaic, poetic, a misspelling) counts only
when the word has no other entry. A gender with a regional label ("Brazil",
"Portugal") is kept, so the noun becomes ``mf``.

``scripts/noun_gender_overrides.csv`` then sets the gender of forms that a
rare sense would make both-gender: a loanword ("cores": "a cor", beside the
computing term "o core") or an insult ("banana": "o banana", a weakling).
It also sets, with a Priberam citation, nouns that the English Wiktionary
lists only in a closed class ("contra": "o contra"), and the usual sense of a
word whose rare senses would give it a gender ("ás": "o ás", the ace). An
empty gender marks a word whose usual sense has no gender ("mas", "but";
"pra", the informal "para"; "agora", "now"). It corrects a
wrong gender in the head template of an entry ("inquisição", "f"); the
``reason`` of the row names the dictionary, or says that the gender is
inferred.

A determiner, pronoun, article, numeral or contraction with a gender gets
that gender, also when the word has a noun entry ("uma", "as", "toda" f;
"um", "os", "este" m). The gender comes from the head template, from a
"feminine" or "masculine" sense tag, or from the forms table: a form tagged
"feminine" is feminine, and the entry that lists it is masculine ("este",
beside "esta"). A head or sense that names both genders marks a word of
invariable gender ("qual") and gives none. A word whose entries give both
genders is ``mf``. A contraction takes the gender that Wiktionary tags on
it ("da" f, "ao" m); an untagged contraction ("disso") has none, and
returns None.

Otherwise a word with a noun entry gets the gender of that entry, also when
it is an adverb, preposition, pronoun or other closed-class word too ("o
dado", "a via", "o caso"). The words that Wiktionary lists only as an
adverb, preposition, conjunction, pronoun, determiner, article, contraction
or interjection, with no gender, get an empty gender ("ainda", "para",
"cada"). ``get_noun_gender`` returns None for them and does not apply the
suffix rules. An empty gender is written only where the suffix rules give a
gender. Proper nouns, words with a capital
letter, a space, a digit or an edge hyphen, and one-letter words are left
out.

The output is a gzip-compressed CSV with a ``word,gender`` header, sorted::

    python scripts/build_noun_gender.py
    python scripts/build_noun_gender.py --source kaikki-Portuguese.jsonl.gz
"""
from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import re
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import IO, Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tugalex import suffix_noun_gender  # noqa: E402

SOURCE_URL = "https://kaikki.org/dictionary/Portuguese/kaikki.org-dictionary-Portuguese.jsonl.gz"
SOURCE_PAGE = "https://kaikki.org/dictionary/Portuguese/index.html"
REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT = REPO_ROOT / "tugalex" / "data" / "noun_gender_exceptions.csv.gz"
LISTED_OUTPUT = REPO_ROOT / "tugalex" / "data" / "listed_nouns.csv.gz"
OVERRIDES = Path(__file__).resolve().parent / "noun_gender_overrides.csv"

# Word classes whose words are not nouns unless they also have a noun entry.
NON_NOUN_POS = {"adv", "prep", "conj", "pron", "det", "article", "contraction", "intj"}
# Word classes whose words agree in gender with a noun; their gender comes
# before the gender of a noun entry.
AGREEING_POS = {"det", "pron", "article", "num", "contraction"}
# An entry whose every sense carries one of these tags is marginal. A marginal
# closed-class entry ("nozes" for "nós") does not make a word a non-noun, and a
# marginal noun entry ("cor" m, poetic "heart") gives no gender to a word that
# has an ordinary noun entry ("cor" f, "colour").
MARGINAL_SENSE_TAGS = {"alt-of", "misspelling", "misconstruction", "obsolete",
                       "archaic", "poetic"}
# Usage labels that mark a gender as a minority use beside the standard one.
MINORITY_LABELS = re.compile(r"obsolete|nonstandard|proscribed|rare|uncommon|"
                             r"less common|dated|derogatory|informal|see usage")
# Form tags that keep a form in the list; any other tag (alternative,
# diminutive, obsolete, misspelling, ...) drops it.
FORM_TAGS = {"plural", "feminine", "masculine", "Portugal", "Brazil"}
GENDER_CODES = {"m": {"m"}, "f": {"f"}, "m-p": {"m"}, "f-p": {"f"},
                "mf": {"m", "f"}, "mfbysense": {"m", "f"}, "mfequiv": {"m", "f"}}
GENDER_TAGS = {"masculine": "m", "feminine": "f"}


def split_specs(arg: str) -> list[str]:
    """Split a gender argument such as ``f,m<l:rare>`` at its top-level commas."""
    specs, depth, current = [], 0, ""
    for char in arg:
        depth += char == "<"
        depth -= char == ">"
        if char == "," and depth == 0:
            specs.append(current)
            current = ""
        else:
            current += char
    return specs + [current]


def parse_genders(args: list[str]) -> set[str]:
    """The genders named by the head-template gender arguments of one entry."""
    standard, minority = set(), set()
    for spec in (s for arg in args for s in split_specs(arg)):
        code, _, label = spec.partition("<")
        genders = GENDER_CODES.get(code.strip(), set())
        if label and MINORITY_LABELS.search(label) and not re.search(r"Brazil|Portugal|Mozambique|regional", label):
            minority |= genders
        else:
            standard |= genders
    return standard or minority


def entry_genders(entry: dict) -> set[str]:
    """The genders that the head templates of a noun entry give."""
    genders = set()
    for head in entry.get("head_templates", []):
        args = head.get("args", {})
        if head.get("name") == "pt-noun":
            genders |= parse_genders([args.get("1", "")])
        elif head.get("name") == "head" and args.get("2") in ("noun", "noun form"):
            genders |= parse_genders([args[k] for k in ("g", "g2", "g3") if k in args])
    return genders


def keep(word: str) -> bool:
    """Lowercase words of two or more letters, hyphenated compounds included."""
    return len(word) > 1 and word == word.lower() and re.fullmatch(r"[^\W\d_]+(-[^\W\d_]+)*", word) is not None


def open_source(source: str) -> tuple[IO[bytes], str]:
    """Open the dump and return it with a line recording its date."""
    if not source.startswith(("http://", "https://")):
        return open(source, "rb"), f"local file {source}"
    response = urllib.request.urlopen(source)
    date = f"Last-Modified {response.headers['Last-Modified']}"
    page = urllib.request.urlopen(SOURCE_PAGE).read().decode()
    extracted = re.search(r"extracted on (\S+) from the enwiktionary dump dated (\S+)", page)
    if extracted:
        date += f"; extracted on {extracted[1]} from the enwiktionary dump dated {extracted[2]}"
    return response, date


def read_entries(stream: IO[bytes], name: str) -> Iterator[dict]:
    if name.endswith(".gz"):
        stream = gzip.GzipFile(fileobj=stream)
    for line in io.TextIOWrapper(stream, encoding="utf-8"):
        yield json.loads(line)


def is_marginal(entry: dict) -> bool:
    """Whether every sense of an entry is a marginal use. A contraction is never
    marginal: kaikki tags every "contraction of X + Y" sense "alt-of"."""
    if entry.get("pos") == "contraction":
        return False
    return all(MARGINAL_SENSE_TAGS & set(sense.get("tags", [])) for sense in entry.get("senses", []))


def single_gender(genders: set[str]) -> set[str]:
    """One gender, or nothing for a word of invariable gender."""
    return genders if len(genders) == 1 else set()


def agreeing_genders(entry: dict) -> dict[str, set[str]]:
    """The genders that a determiner, pronoun, article, numeral or contraction
    entry gives its word and the gendered forms in its forms table."""
    genders: dict[str, set[str]] = defaultdict(set)
    for form in entry.get("forms", []):
        tags = set(form.get("tags", []))
        if tags <= FORM_TAGS and tags & GENDER_TAGS.keys():
            genders[form["form"]] |= single_gender({GENDER_TAGS[tag] for tag in tags if tag in GENDER_TAGS})
    if any("f" in gender for gender in genders.values()):
        # The entry that lists a feminine form is the masculine ("este",
        # beside "esta"). Its sense tags describe a use of its forms ("um",
        # "usually feminine" in "uma grande festa").
        genders[entry["word"]].add("m")
        return genders
    own: set[str] = set()
    for head in entry.get("head_templates", []):
        args = head.get("args", {})
        codes = [args[k] for k in ("g", "g2", "g3") if args.get(k)]
        if head.get("name") in ("pt-pron", "pt-det") and args.get("1"):
            codes.append(args["1"])
        own |= single_gender({g for code in codes for g in GENDER_CODES.get(code.removesuffix("-s"), set())})
    for sense in entry.get("senses", []):
        own |= single_gender({GENDER_TAGS[tag] for tag in sense.get("tags", []) if tag in GENDER_TAGS})
    genders[entry["word"]] |= own
    return genders


def build(source: str) -> tuple[dict[str, str], str]:
    stream, date = open_source(source)
    # Genders from ordinary entries, and from entries whose every sense is
    # marginal ("cor" m, poetic "heart", beside "cor" f, "colour"). A marginal
    # gender counts only for a word that has no ordinary entry.
    genders: dict[str, set[str]] = defaultdict(set)
    marginal: dict[str, set[str]] = defaultdict(set)
    non_nouns: set[str] = set()
    agreeing: dict[str, set[str]] = defaultdict(set)
    entries = 0
    for entry in read_entries(stream, source):
        word, pos = entry.get("word", ""), entry.get("pos")
        if pos in NON_NOUN_POS and not is_marginal(entry):
            non_nouns.add(word.lower())
        if pos in AGREEING_POS and not is_marginal(entry):
            for form, form_genders in agreeing_genders(entry).items():
                agreeing[form.lower()] |= form_genders
        if pos != "noun":
            continue
        lemma = entry_genders(entry)
        if not lemma:
            continue
        entries += 1
        target = marginal if is_marginal(entry) else genders
        target[word] |= lemma
        for form in entry.get("forms", []):
            tags = set(form.get("tags", []))
            if not tags or not tags <= FORM_TAGS or not tags & {"plural", "feminine", "masculine"}:
                continue
            target[form["form"]] |= {"f"} if "feminine" in tags else {"m"} if "masculine" in tags else lemma
    lexicon = {}
    for word in genders.keys() | marginal.keys():
        gender = genders.get(word) or marginal[word]
        if keep(word):
            lexicon[word] = "mf" if gender == {"m", "f"} else next(iter(gender))
    nouns = len(lexicon)
    gendered = {word: "mf" if gender == {"m", "f"} else next(iter(gender))
                for word, gender in agreeing.items() if keep(word) and gender}
    lexicon |= gendered
    for word in non_nouns:
        if keep(word) and word not in lexicon:
            lexicon[word] = ""
    print(f"{entries} noun entries with a gender in, {nouns} nouns, {len(gendered)} agreeing words "
          f"and {sum(1 for g in lexicon.values() if not g)} non-nouns out")
    return lexicon, date


def apply_overrides(lexicon: dict[str, str]) -> None:
    with open(OVERRIDES, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        lexicon[row["word"]] = row["gender"]
    print(f"{len(rows)} overrides applied")


def exceptions(lexicon: dict[str, str]) -> dict[str, str]:
    """The words whose gender the suffix rules get wrong or do not give.

    A non-noun has an empty gender, which the suffix rules get wrong only when
    they give it a gender.
    """
    return {word: gender for word, gender in lexicon.items() if (suffix_noun_gender(word) or "") != gender}


def write(listed: dict[str, str], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with open(output, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as fh:
        text = io.TextIOWrapper(fh, encoding="utf-8", newline="")
        writer = csv.writer(text, lineterminator="\n")
        writer.writerow(["word", "gender"])
        writer.writerows(sorted(listed.items()))
        text.flush()
        text.detach()
    counts = {g or "non-noun": sum(1 for v in listed.values() if v == g) for g in ("m", "f", "mf", "")}
    print(f"wrote {output} ({output.stat().st_size} bytes): {len(listed)} exceptions {counts}")


def write_listed(words: set[str], output: Path) -> None:
    """The listed nouns whose gender the suffix rules give right, one word per row."""
    with open(output, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as fh:
        text = io.TextIOWrapper(fh, encoding="utf-8", newline="")
        writer = csv.writer(text, lineterminator="\n")
        writer.writerow(["word"])
        writer.writerows([w] for w in sorted(words))
        text.flush()
        text.detach()
    print(f"wrote {output} ({output.stat().st_size} bytes): {len(words)} words")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", default=SOURCE_URL,
                        help="kaikki.org Portuguese JSONL dump, as a URL or a local path")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--listed-output", type=Path, default=LISTED_OUTPUT)
    args = parser.parse_args()
    lexicon, date = build(args.source)
    print(f"source: {args.source} ({date})")
    apply_overrides(lexicon)
    listed = exceptions(lexicon)
    print(f"{len(lexicon)} words in, {len(listed)} exceptions out, "
          f"{len(lexicon) - len(listed)} read correctly by the suffix rules")
    write(listed, args.output)
    write_listed({w for w, g in lexicon.items() if g and w not in listed}, args.listed_output)


if __name__ == "__main__":
    main()
