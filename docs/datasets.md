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
| `noun_gender_exceptions.csv.gz` | Nouns whose gender the suffix rules get wrong or do not cover, nouns of both genders, and closed-class words. 23,395 rows. |
| `listed_nouns.csv.gz` | The listed nouns whose gender the suffix rules give right, one word per row: 52,250 rows. `TugaLexicon.listed_noun_gender` reads it. |
| `given_names.csv.gz` | Given names with their gender: 10,387 rows. |
| `variant_pairs.json` | 27 pt-BR and pt-PT vocabulary pairs. Each side quotes its Priberam entry. A pair can also hold irregular plurals with their sources. 10 supported, 10 partial, 3 ruled, 4 unlabelled. `variant_pairs` reads it. |
| `false_friends.json` | 29 words with 62 senses whose meaning differs between pt-BR and pt-PT. Each sense has a quote and a source: Priberam for 57 senses, Aulete for 3 and Michaelis for 2. The file also has the lect, default, cue, neighbour phrase and equivalent fields. `false_friends`, `false_friend_equivalent`, `false_friend_equivalent_plural` and `false_friend_gender` read it. |

## Gender values

The two gender lists use the values `m`, `f` and `mf`. The noun list also holds words with an empty gender: closed-class words that take no gender.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/gender-rows-dark.svg">
  <img alt="Rows of each gender value in the two gender lists. Noun exceptions: 14,215 masculine, 3,659 feminine, 5,345 both genders, 176 none. Given names: 5,010 masculine, 4,694 feminine, 683 both genders." src="img/gender-rows.svg">
</picture>

| Gender value | Noun exceptions | Given names |
| --- | ---: | ---: |
| m | 14,215 | 5,010 |
| f | 3,659 | 4,694 |
| mf | 5,345 | 683 |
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
23395
>>> with gzip.open(data / "words.csv.gz", "rt", encoding="utf-8") as f:
...     len(list(csv.DictReader(f)))
53148
```

## Noun genders for text2spoken

[text2spoken](https://github.com/TigreGotico/text2spoken) reads `2 livros` as "dois livros" and `2 casas` as "duas casas", so it needs the gender of the noun. Its function `_gender_of` looks in its own tables first. Then it asks TugaLex, when the `pt` extra is installed. When TugaLex gives no single gender, the first match of its endings, `gender_suffixes`, decides.

`exports/text2spoken_pt_noun_gender.json` replaces the last two steps, TugaLex and the endings, with the same result. It holds:

- `masculine`: 14,198 words that the two sets of endings below do not read as masculine, such as `dia` and `hotel`.
- `feminine`: 2,875 words that they do not read as feminine, such as `lei`.
- `no_gender`: 250 words that have no single gender and that an ending of `more_suffixes` would match, such as `soprano` and `disso`.
- `more_suffixes`: the endings of TugaLex that `gender_suffixes` does not have, such as `-os`.
- `computed_against`: the version, `gender_suffixes` and `function_words` of text2spoken that the lists depend on.

Not every word of the lists is a noun. `masculine` and `feminine` also hold pronouns, numerals and contractions that agree with a noun, such as `ele`.

This code gives the gender of a word in lowercase. The first ending that matches decides, and an ending with `null` gives no gender:

```python
import json
from pathlib import Path

export = json.loads(Path("exports/text2spoken_pt_noun_gender.json").read_text(encoding="utf-8"))
listed = {word: name for name in ("masculine", "feminine") for word in export[name]}
listed |= dict.fromkeys(export["no_gender"])
endings = export["computed_against"]["gender_suffixes"] + export["more_suffixes"]


def gender(word):
    if word in listed:
        return listed[word]
    return next((answer for ending, answer in endings if word.endswith(ending)), None)


print([gender(word) for word in ("dia", "lei", "livro", "novos", "disso")])
# ['masculine', 'feminine', 'masculine', 'masculine', None]
```

Keep the other steps of `_gender_of` as they are:

- `function_words`, the currency nouns, the genders that the caller gives and the `noun_gender` table come first. The code above gives many function words a gender, such as `esta` and `para`, so it must not see them.
- With `lexicon=False`, `_gender_of` uses `gender_suffixes` only. Do not add `more_suffixes` to `gender_suffixes`: `2 vezes 3 são 6` would then read "duas vezes três são seis".

A word that is in no list needs `more_suffixes` too. A number before a word with no gender takes the default gender, which is masculine, but two forms need a known gender. pt-PT reads `3 500 novos empregos` as "três mil e quinhentos novos empregos" only when `novos` has a gender, and else leaves `3 500`. `1/2 livro` is "meio livro" only when `livro` has one.

The result differs from `get_noun_gender` for a noun of both genders: `artista` is `"mf"` there, and `feminine` here by its ending.

The file is in the repository and not in the wheel. To pin a version, copy the file from a release tag. Older tags do not have it.

Its licence is CC BY-SA 4.0, not the Apache-2.0 of the code, because the words and genders come from the English Wiktionary through [kaikki.org](https://kaikki.org/dictionary/Portuguese/index.html). `scripts/noun_gender_overrides.csv` corrects some of them, most with a Priberam citation. Keep `source` with a copy: it holds the attribution, the changes and the address of the licence.

The lists were computed against text2spoken 0.0.2a338. After a change of the gender data, or of `gender_suffixes` or `function_words` in text2spoken, write the file again:

```bash
uv pip install -U --prerelease=allow text2spoken
python scripts/export_text2spoken_genders.py
```

`tests/test_text2spoken_export.py` fails when the file does not match the gender data. It reads the text2spoken endings from the file, so it does not notice a change in text2spoken.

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

Two override files correct the sources: `scripts/noun_gender_overrides.csv` (384 rows) and `scripts/given_name_overrides.csv`. Each row of `scripts/given_name_overrides.csv` carries its evidence in the `reason` column.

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
