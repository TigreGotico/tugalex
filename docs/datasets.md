# Datasets and related projects

<!-- agent-hint
covers: the data files that ship in the wheel, the noun-gender export for text2spoken, the scripts that rebuild them, and the repositories that use TugaLex
source: `tugalex/data/`, `exports/`, `scripts/`, `pyproject.toml`
generated: no
verify: diff <(ls tugalex/data | LC_ALL=C sort) <(grep -o '^| `[A-Za-z_.]*` ' docs/datasets.md | tr -d '|` ' | LC_ALL=C sort) && d=$(mktemp -d) && sed '/^```/d' docs/datasets.md > $d/d.txt && python -I -m doctest $d/d.txt
see: `api.md`, `index.md`
-->

This page lists the datasets under `tugalex/data/`, says how to rebuild each one, and names the projects that read TugaLex. The data of this page ships inside the wheel. Large datasets download on first use instead: see [remote-data.md](remote-data.md).

## Files in the wheel

| File | Holds |
| --- | --- |
| `words.csv.gz` | The lemmas of the regional pronunciation dictionary, with the regions that list each one. It holds no pronunciations. 53,148 rows, one per distinct lemma. Each region lists 53,144 to 53,147 of them. `get_wordlist` reads it. |
| `noun_gender_exceptions.csv.gz` | Nouns whose gender the suffix rules get wrong or do not cover, nouns of both genders, and closed-class words. 23,383 rows. |
| `listed_nouns.csv.gz` | The listed nouns whose gender the suffix rules give right, one word per row: 52,259 rows. `TugaLexicon.listed_noun_gender` reads it. |
| `given_names.csv.gz` | Given names with their gender: 10,387 rows. |
| `variant_pairs.json` | 27 pt-BR and pt-PT vocabulary pairs. Each side quotes its Priberam entry. A pair can also hold irregular plurals with their sources. 10 supported, 10 partial, 3 ruled, 4 unlabelled. `variant_pairs` reads it. |
| `false_friends.json` | 29 words with 62 senses whose meaning differs between pt-BR and pt-PT. Each sense has a quote and a source: Priberam for 57 senses, Aulete for 3 and Michaelis for 2. The file also has the lect, default, cue, neighbour phrase and equivalent fields. `false_friends`, `false_friend_equivalent`, `false_friend_equivalent_plural` and `false_friend_gender` read it. |

## Gender values

The two gender lists use the values `m`, `f` and `mf`. The noun list also holds words with an empty gender: closed-class words that take no gender.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/gender-rows-dark.svg">
  <img alt="Rows of each gender value in the two gender lists. Noun exceptions: 14,206 masculine, 3,653 feminine, 5,348 both genders, 176 none. Given names: 5,010 masculine, 4,694 feminine, 683 both genders." src="img/gender-rows.svg">
</picture>

| Gender value | Noun exceptions | Given names |
| --- | ---: | ---: |
| m | 14,206 | 5,010 |
| f | 3,653 | 4,694 |
| mf | 5,348 | 683 |
| empty | 176 | 0 |

`docs/img/plot_gender_rows.py` makes the figure and `docs/img/gender-rows.json` from the two data files. `tests/test_docs_figures.py` compares that JSON with the data files.

## Check the counts

Count the rows of a packaged file with the standard library:

```python
>>> import csv, gzip
>>> from importlib.resources import files
>>> data = files("tugalex") / "data"
>>> with gzip.open(data / "given_names.csv.gz", "rt", encoding="utf-8") as f:
...     len(list(csv.DictReader(f)))
10387
>>> with gzip.open(data / "noun_gender_exceptions.csv.gz", "rt", encoding="utf-8") as f:
...     len(list(csv.DictReader(f)))
23383
>>> with gzip.open(data / "words.csv.gz", "rt", encoding="utf-8") as f:
...     len(list(csv.DictReader(f)))
53148
```

## Noun genders for text2spoken

`exports/text2spoken_pt_noun_gender.json` holds the nouns that [text2spoken](https://github.com/TigreGotico/text2spoken) cannot read from an ending. text2spoken has its own ending rules, `gender_suffixes`. It reads a number as masculine when no ending matches. The file is in the repository and not in the wheel. To pin a version, read the file at a release tag.

The file has three lists:

- `masculine`: 1,796 masculine nouns that an ending makes feminine, such as `dia`.
- `feminine`: 3,039 feminine nouns that no ending makes feminine, such as `lei`.
- `masculine_no_ending`: 35,987 masculine nouns that no ending covers, such as `livro`.

The masculine default gives a noun of `masculine_no_ending` the right gender. The list only says that the word is a noun of one gender. text2spoken needs that for a count with a space in it, such as `3 500 reais`.

The words are lowercase, singular and plural. Nouns of both genders are not in the file. `computed_against` holds the text2spoken version, endings and function words that the lists depend on. The genders come from the English Wiktionary (CC BY-SA 4.0), and `source` says so.

Run the script again after a change of the gender data or of the endings. It needs an installed text2spoken:

```bash
python scripts/export_text2spoken_genders.py
```

`tests/test_text2spoken_export.py` fails when the file does not match the gender data.

## Regions

| Place | Region |
| --- | --- |
| Portugal (Lisbon) | `lbx` |
| Brazil (Rio de Janeiro) | `rjx` |
| Brazil (São Paulo) | `spx` |
| Angola (Luanda) | `lda` |
| Mozambique (Maputo) | `mpx` |
| Timor-Leste (Díli) | `dli` |

The word list comes from a regional pronunciation dictionary with the columns word, phones, syllables and region code. That dictionary is an extract of the [unified Portuguese pronunciation lexicon](https://huggingface.co/datasets/TigreGotico/portuguese-unified-pronunciation-lexicon). It keeps six of the [Portal da Língua Portuguesa](http://www.portaldalinguaportuguesa.org) regions. TugaLex ships the lemmas and none of the pronunciations.

The scraped Portal data with every regional variant is the [`portuguese_phonetic_lexicon`](https://huggingface.co/datasets/TigreGotico/portuguese_phonetic_lexicon) dataset.

## Rebuild a dataset

Two build scripts download their sources, and `build_wordlist.py` reads a local dictionary file (`--dictionary PATH`). Run them only to regenerate a dataset.

```bash
python scripts/build_wordlist.py --dictionary regional_dict.csv.gz
python scripts/build_noun_gender.py
python scripts/build_given_names.py
```

- `build_wordlist.py` reads a regional dictionary CSV and writes `words.csv.gz` with no timestamp, so the same input gives the same bytes.
- `build_noun_gender.py` reads the noun genders of the English Wiktionary and writes both noun files.
- `build_given_names.py` reads Wikidata (CC0) and the IBGE 2010 census first names published by datasets-br/prenomes (ODC-PDDL-1.0).

Two override files correct the sources: `scripts/noun_gender_overrides.csv` and `scripts/given_name_overrides.csv`. Each row of `scripts/given_name_overrides.csv` carries its evidence in the `reason` column.

## Related projects

TugaLex is one piece of the TigreGotico Portuguese NLP stack.

- [tugaphone](https://github.com/TigreGotico/tugaphone) phonemizes Portuguese text for each dialect. It runs the lect specs of [orthography2ipa](https://github.com/TigreGotico/orthography2ipa) and the lexicons of `o2i-lexicons`. It passes the TugaLex noun genders to text2spoken.

- [bifonia](https://github.com/TigreGotico/bifonia) picks the reading of a heterophonic homograph by meaning.

- [tugamorph](https://github.com/TigreGotico/tugamorph) is a rule-based morphological analyser for Portuguese.

- [tugatagger](https://github.com/TigreGotico/tugatagger) wraps part-of-speech tagging for Portuguese.

- [desacordo_ortografico](https://github.com/TigreGotico/desacordo_ortografico) detects and converts between Portuguese orthographies. It reads the TugaLex word list.

- [text2spoken](https://github.com/TigreGotico/text2spoken) rewrites written text into the words that a person says when they read it aloud. Its Portuguese rules read the TugaLex noun genders when the `pt` extra is installed.

---
[← Variants](variants.md) · [Home](index.md) · [Remote data →](remote-data.md)
