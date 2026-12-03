# TugaLex documentation

<!-- agent-hint
covers: every documentation page in reading order, with what the reader gets from each
source: `docs/`
generated: no
verify: diff <(ls docs/*.md | xargs -n1 basename | grep -v '^index.md$' | LC_ALL=C sort) <(grep -o '^| \[[^]]*\]([a-z_-]*\.md)' docs/index.md | sed 's/.*(\(.*\))/\1/' | LC_ALL=C sort)
see: `../README.md`, `../AGENTS.md`
-->

TugaLex gives a Portuguese program the word list of a region, the gender of a noun or a given name, and the pronunciation of a homograph, from data inside the wheel.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/gender-rows-dark.svg">
  <img alt="Rows of each gender value in the two gender lists. Noun exceptions: 14,295 masculine, 3,685 feminine, 5,369 both genders, 176 none. Given names: 5,010 masculine, 4,694 feminine, 683 both genders." src="img/gender-rows.svg">
</picture>

`docs/img/plot_gender_rows.py` makes this figure from `tugalex/data/noun_gender_exceptions.csv.gz` and `tugalex/data/given_names.csv.gz`.

## Quickstart

```bash
uv pip install --prerelease=allow tugalex
```

```python
>>> from tugalex import TugaLexicon
>>> TugaLexicon.get_noun_gender("lei")
'f'
>>> TugaLexicon.get_given_name_gender("Isabel")
'f'
>>> TugaLexicon().homographs["acordo"]
{'NOUN': 'ɐˈkoɾdu', 'VERB': 'ɐˈkɔɾdu'}
```

## Pages

| Page | You get |
| --- | --- |
| [quickstart.md](quickstart.md) | Install, then each lookup with its real output |
| [api.md](api.md) | Every public name with its signature, default and return value |
| [advanced.md](advanced.md) | Recipes for homographs and the word list, the edge cases of the lookups, and the known defects |
| [variants.md](variants.md) | The pt-BR and pt-PT vocabulary pairs and the false friends, with their sources |
| [datasets.md](datasets.md) | The data files in the wheel, how to rebuild them, and the projects that use TugaLex |
| [remote-data.md](remote-data.md) | The datasets that download from Hugging Face on first use, their pins, the cache and offline mode |

## Pick a starting page

| You want to | Start with |
| --- | --- |
| Get the gender of a noun or a name | [quickstart.md](quickstart.md) |
| Look up a method or a default | [api.md](api.md) |
| Read the pronunciation of a homograph | [advanced.md](advanced.md) |
| Check a known defect | [advanced.md](advanced.md) |
| Convert pt-BR words to pt-PT, or the reverse | [variants.md](variants.md) |
| Rebuild a dataset | [datasets.md](datasets.md) |
| Look up a place name, a gentílico or a deverbal noun | [remote-data.md](remote-data.md) |
| Change the repository | [AGENTS.md](../AGENTS.md) |

Runnable scripts for each feature are in [examples/](../examples).
