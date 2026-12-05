# Quickstart

<!-- agent-hint
covers: how to install TugaLex and run each lookup: word list, noun gender and given-name gender
source: `tugalex/__init__.py:TugaLexicon`, `tugalex/data/`
generated: no
verify: d=$(mktemp -d) && sed '/^```/d' docs/quickstart.md > $d/q.txt && python -I -m doctest $d/q.txt
see: `api.md`, `advanced.md`, `index.md`
-->

This page walks through the lookups of `TugaLexicon`. All data ships in the package as CSV and gzip CSV. The lookups of this page need no network access, no model files and no API keys. Place names and deverbal nouns download on first use: see [remote-data.md](remote-data.md).

## Install

```bash
pip install --pre tugalex
```

There are no third-party runtime dependencies. The datasets live under `tugalex/data/`, and each one loads the first time a call needs it.

## Look up the gender of a noun

`get_noun_gender` is a static method, so it needs no instance. It returns `"m"`, `"f"`, or `"mf"` for a noun of both genders. A listed exception decides first, and the suffix rules decide the rest. A word that Wiktionary lists only in a closed class and with no gender, such as `ainda` or `para`, gets `None`.

```python
>>> from tugalex import TugaLexicon
>>> TugaLexicon.get_noun_gender("lei")
'f'
>>> TugaLexicon.get_noun_gender("nações")
'f'
>>> TugaLexicon.get_noun_gender("artista")
'mf'
>>> TugaLexicon.get_noun_gender("zzk") is None
True
>>> TugaLexicon.get_noun_gender("para") is None
True
```

## Look up the gender of a given name

Write the name as in running text, with its capital letter and accents. The match is exact.

```python
>>> from tugalex import TugaLexicon
>>> TugaLexicon.get_given_name_gender("Isabel")
'f'
>>> TugaLexicon.get_given_name_gender("Darci")
'mf'
>>> TugaLexicon.get_given_name_gender("isabel") is None
True
```

## Read the word list

`get_wordlist(region)` returns the lemmas of a region: the dictionary headwords, lowercase and sorted. The list holds no inflected forms. It holds `casa`, `cantar` and `gato`, and it does not hold `casas`, `cantei` or `gatos`. The default region is `lbx`.

```python
>>> from tugalex import TugaLexicon
>>> lex = TugaLexicon()
>>> len(lex.get_wordlist("lbx"))
53147
>>> len(lex.get_wordlist("spx"))
53145
>>> [w in lex.get_wordlist("lbx") for w in ["casa", "cantar", "gato", "casas", "cantei", "gatos"]]
[True, True, True, False, False, False]
```

## Pronunciation and spelling

TugaLex has no pronunciation dictionary and no spelling conversion. For the pronunciation of Portuguese text, use [orthography2ipa](https://github.com/TigreGotico/orthography2ipa) with the lexicons of `o2i-lexicons`. To convert between Portuguese orthographies, such as pre-AO1990 and AO1990 spelling, use [desacordo_ortografico](https://github.com/TigreGotico/desacordo_ortografico).

---
[Home](index.md) · [API reference →](api.md)
