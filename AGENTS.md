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

## Before you push

1. Run the full test suite.
2. If you changed a figure, run `uv run --with matplotlib python docs/img/plot_gender_rows.py`; `tests/test_docs_figures.py` compares its JSON with the data files.
3. If you changed a page, run its `verify` command from the `agent-hint` comment after its H1.
4. If you changed a noun gender, add a row with its source to `scripts/noun_gender_overrides.csv` and run `python scripts/build_noun_gender.py`. Then run the figure script of step 2 and `python scripts/export_text2spoken_genders.py`, which needs an installed text2spoken. Write the row counts in `docs/datasets.md` and `docs/index.md` again.
5. A page you add goes in the table of `docs/index.md` and gets an `agent-hint` comment and a footer whose Home link points to the index.
