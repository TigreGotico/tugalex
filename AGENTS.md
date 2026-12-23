# tugalex: agent guide

<!-- agent-hint
covers: how to set up, test and change the repository, and the rules the code and tests enforce
source: `pyproject.toml`, `tugalex/__init__.py`, `tests/test_api_surface.py`
generated: no
verify: grep -v '^verify:' AGENTS.md | grep -o '](\([^)#]*\)' | sed 's/](//' | grep -v '^http' | while read f; do test -e "$f" || exit 1; done
see: `docs/index.md`, `README.md`
-->

`tugalex` is a Python package with one class, `TugaLexicon`. It gives the Portuguese word list and the gender of common nouns and given names, from data that ships in the wheel.

The documentation starts at [docs/index.md](docs/index.md).

## Repository map

| Path | Holds |
|---|---|
| `tugalex/remote.py` | The pinned download and cache of the Hugging Face datasets ([remote-data.md](docs/remote-data.md)) |
| `tugalex/__init__.py` | `TugaLexicon`, the noun-gender suffix rules and the variant-pair functions ([api.md](docs/api.md)) |
| `tugalex/data/` | The packaged datasets ([datasets.md](docs/datasets.md)) |
| `exports/` | The noun genders for text2spoken, under CC BY-SA 4.0 ([datasets.md](docs/datasets.md)) |
| `scripts/` | The build scripts for the datasets and their override files |
| `tests/`, `examples/` | The pytest suite and one runnable script for each feature |
| `docs/` | The documentation; `docs/img/` holds the figure scripts, their JSON data and the SVG files |
| `*.ipynb` | An analysis notebook for the phonetic lexicon dataset on Hugging Face |

## Setup and tests

```bash
unset VIRTUAL_ENV
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python --prerelease=allow -e ".[test]"
.venv/bin/python -m pytest tests
```

Use uv, never pip. Each `verify` command calls `python`, so run `source .venv/bin/activate` first. Two build scripts download their sources, and `build_wordlist.py` reads a local dictionary file (`--dictionary PATH`). Run them only to regenerate a dataset.

## Hard rules

1. The package has no third-party runtime dependency. `dependencies` in `pyproject.toml` stays empty ([README](README.md)).
2. The word list, `get_noun_gender` and `get_given_name_gender` stay silent. The downstream workflow runs the desacordo_ortografico suite against the pull request, and a `DeprecationWarning` fails that job ([api.md](docs/api.md)).
3. A small dataset ships inside the wheel under `tugalex/data/` ([datasets.md](docs/datasets.md)). A large reference dataset downloads on demand from Hugging Face through `tugalex/remote.py`, pinned by commit and sha256 ([remote-data.md](docs/remote-data.md)). No other call reads the network, and the default test run uses no network.

## Change a noun gender

1. Find the gender in the dictionaries. [api.md](docs/api.md) says which one decides.
2. Add one row for each form, singular and plural, to `scripts/noun_gender_overrides.csv`, with the dictionary entry in `reason`.
3. Run `python scripts/build_noun_gender.py`. It downloads 60 MB from kaikki.org, or reads a local copy with `--source PATH`. If other words change too, the download is newer than the data: say so in the pull request.
4. Run `uv run --no-project --with matplotlib python docs/img/plot_gender_rows.py`.
5. Run `uv pip install -U --prerelease=allow text2spoken`, then `python scripts/export_text2spoken_genders.py`.
6. Run the full test suite. It fails while a noun count or a text2spoken version on `docs/datasets.md` or `docs/index.md` is old, and while `MASCULINE_WITH_A_FEMININE_ENDING` in `tests/test_noun_gender.py` does not agree with a masculine noun in `-ção`, `-dade`, `-agem` or `-idão`.

## Before you push

1. Run the full test suite.
2. If you changed a figure, run `uv run --with matplotlib python docs/img/plot_gender_rows.py`; `tests/test_docs_figures.py` compares its JSON with the data files.
3. If you changed a page, run its `verify` command from the `agent-hint` comment after its H1.
4. A page you add goes in the table of `docs/index.md` and gets an `agent-hint` comment and a footer whose Home link points to the index.
