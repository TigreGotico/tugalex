# Remote data

<!-- agent-hint
covers: the datasets that TugaLex downloads from Hugging Face on first use, their pins, the cache and the offline mode
source: `tugalex/remote.py`, `tugalex/__init__.py`, `tests/test_toponyms.py`
generated: no
verify: for s in $(grep -o '[0-9a-f]\{40\}\|[0-9a-f]\{64\}' tugalex/remote.py); do grep -q $s docs/remote-data.md || exit 1; done
see: `api.md`, `datasets.md`, `index.md`
-->

Large reference datasets do not ship in the wheel. TugaLex downloads each one from Hugging Face the first time a lookup needs it, checks it against a pinned sha256 and keeps it in a local cache. The wheel stays the same size when a dataset grows.

## What downloads

| Dataset | File | Rows | Read by |
| --- | --- | --- | --- |
| [TigreGotico/dicionario-de-toponimos-e-gentilicos](https://huggingface.co/datasets/TigreGotico/dicionario-de-toponimos-e-gentilicos) | `data/toponimos.jsonl` | 3,114 | `toponym`, `gentilic`, `is_toponym` |
| [TigreGotico/dicionario-de-toponimos-e-gentilicos](https://huggingface.co/datasets/TigreGotico/dicionario-de-toponimos-e-gentilicos) | `data/adicoes.jsonl` | 5,311 | `toponym`, `gentilic`, `is_toponym` |
| [TigreGotico/dicionario-de-nomes-deverbais](https://huggingface.co/datasets/TigreGotico/dicionario-de-nomes-deverbais) | `data/deverbais.jsonl` | 6,219 | `deverbal_nouns`, `source_verb` |

`data/toponimos.jsonl` and `data/deverbais.jsonl` hold lists of the Portal da Língua Portuguesa (ILTEC).

`data/adicoes.jsonl` holds 5,311 rows for places that the Portal list lacks. The rows are not places. A place has one row for each part of speech of its gentílico.

The file has 5,237 rows for municípios of Brazil from the IBGE, 72 rows from the Dicionário Priberam da Língua Portuguesa, and 2 rows for aldeias of Portugal from the dataset owner. The 72 Priberam rows are 50 rows for concelhos of Portugal and 22 rows for places of Angola, Cabo Verde, Moçambique and Timor-Leste.

These additions are not Portal content. Each row names its source in the `source` field. The Portal calls its content "de livre acesso", which is not an open licence. Read the terms on each dataset card before you redistribute the data.

Nothing downloads when you import TugaLex or create a `TugaLexicon`. The first call of a lookup method downloads its file. Later calls in the same process reuse the parsed list.

## The pins

`tugalex/remote.py` pins each file by the full commit sha of its dataset and by the sha256 of the file.

| Dataset | Commit | sha256 |
| --- | --- | --- |
| toponyms and gentílicos, Portal list | `d13ee4115d4daa191ffd86d507b6caa17f8ab863` | `e7a0de4f8815d5084aa9fb8c65a6b32784bce00a5be7551933865c370d68c54f` |
| toponyms and gentílicos, additions | `d13ee4115d4daa191ffd86d507b6caa17f8ab863` | `f45f2af296f6c41ef93dcafe207b2b696efba41f69a1a3259b6e54c61c8207fd` |
| deverbal nouns | `95f67fb33fa55f68d8e251f4f7d35142ab616f91` | `16a3929090c582071f3e86a5e756f478229beec42f45ed464a2381ec11913411` |

The URL has the form `https://huggingface.co/datasets/<repo>/resolve/<commit>/<path>`. A file that does not match its sha256 raises `RemoteDataError` and is not written to the cache.

To change a pin, read the new commit from `https://huggingface.co/api/datasets/<repo>`, download the file at that commit, compute its sha256, and change the `RemoteFile` in `tugalex/remote.py`. Then update the table above and the row counts in the tests.

## The cache

The cache path is `$XDG_CACHE_HOME/tugalex/<repo>/<commit>/<path>`. When `XDG_CACHE_HOME` is not set, the cache is under `~/.cache`. A download goes to a temporary file. The file name holds the process and thread number. The download then replaces the target, so an interrupted download leaves no partial file.

TugaLex checks the sha256 of a cached file each time it reads it. It downloads the file again when the check fails. A new pin uses a new path, so old copies stay until you delete them.

## Offline mode

Set `TUGALEX_OFFLINE=1` to forbid every download. A lookup then uses the cache only. When the cache has no valid copy, the call raises `RemoteDataError`. The message names the URL and the cache path. To prepare an offline machine, download the file on a machine with a network and copy it to the cache path.

A call without a network gives the same error.

This block needs a download on the first call, so the docs test does not run it:

```python no-run
from tugalex import TugaLexicon
from tugalex.remote import RemoteDataError

try:
    TugaLexicon.toponym("Lisboa")
except RemoteDataError as error:
    print(error)
```

## Lookups

The lookups try the exact spelling first. When the list has no such spelling, they ignore letter case and accents. For example, `"evora"` finds `"Évora"`, and `"CALCAR"` finds both `"calcar"` and `"calçar"`.

`toponym(word)` returns a list with one dict for each place of that name, or `None`. A dict has `toponym`, `type` (`cidade`, `país`, `região`, and so on), `part_of`, `municipality` and `demonyms`.

`municipality` is the município of a place when the additions file gives one, such as `Fafe` for `Serafão`. Otherwise it is an empty string.

A row of the additions file with the type `município` or `concelho` joins a place of the same name and `part_of`. That place must be in the Portal list with the type `cidade`, or else with the type `vila`. The joined place keeps its type and gains the gentílico of the row.

Some examples from the pinned files:

`Vitória` is one place of type `cidade` in Espírito Santo (Brasil), with `vitoriense` and `capixaba`.

`Bragança` in Bragança (Portugal) is one place of type `cidade`, with `bragancês`, `bragantino`, `bragançano`, `brigantino` and `braganção`.

`Belém` is a name of six places. It is a city of Jordânia with `belemita`, and a city of Palestina with `belenense` and `betlemita`. It is a vila of Lisboa with `belenense`, and three municípios of Brazil with `belenense`. Each place keeps its own gentílicos.

A cross-reference row such as `= Vietnã (PB)` is a place of its own. It has the name `Vietnã`, and an empty `type`, `part_of` and `municipality`.

`gentilic(word)` returns the list of places that the gentílico names, or `None`. `is_toponym(word)` returns a boolean.

`deverbal_nouns(verb)` returns the nouns of the Portal for a verb, in the Portal order, or an empty list. `calcar` and `calçar` are two verbs with their own nouns. A folded match joins the nouns of every verb that has the folded spelling.

`source_verb(noun)` returns the verb, or `None`. When two verbs list one noun, the first verb in the file wins.

The dictionaries are not complete. A missing word does not mean that the word is not a toponym or a deverbal noun.

Examples from the pinned files: `Lisboa` has the gentílico `lisboeta`, `Porto` has `portuense`, `abalar` has `abalamento, abaladura, abaladela, abalada, abalo`, and `cantar` has `cantada, canto, cantoria`.

## Test

The default test run uses small local files and no network. The tests that download a pinned file check its sha256 and the rows quoted from it. Run them with:

```bash
TUGALEX_NETWORK=1 .venv/bin/python -m pytest tests/test_toponyms.py
```

---
[← Datasets](datasets.md) · [Home](index.md)
