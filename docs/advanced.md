# Advanced

<!-- agent-hint
covers: recipes for the word list, the edge cases of the lookups, and the known defects
source: `tugalex/__init__.py`, `tests/test_lexicon.py`, `tests/test_wordlist.py`
generated: no
verify: d=$(mktemp -d) && sed '/^```/d' docs/advanced.md > $d/v.txt && python -I -m doctest $d/v.txt
see: `api.md`, `quickstart.md`, `index.md`
-->

This page gives recipes and edge cases beyond the basic lookups. The recipes use the public API and the packaged data.

## Homograph readings

Homograph readings are in the bifonia package.

## Compare the word lists of two regions

Each region has its own word list. A set difference shows the words that only one region lists.

```python
>>> from tugalex import TugaLexicon
>>> lex = TugaLexicon()
>>> lisbon, luanda = set(lex.get_wordlist("lbx")), set(lex.get_wordlist("lda"))
>>> sorted(lisbon - luanda), sorted(luanda - lisbon)
(['aminoácido', 'arabescar'], ['reda'])
```

## Gotchas

- **An unknown region raises.** `get_wordlist` raises `ValueError` for a region code that is not one of the six.
- **The word list is a copy.** `get_wordlist` returns a new list on each call, so a change to the list does not change the next result.
- **A given name matches exactly.** `get_given_name_gender("isabel")` is `None`, because the list writes the name as `Isabel`. `get_noun_gender` lowercases the word first.

---
[← API reference](api.md) · [Home](index.md) · [Variants →](variants.md)
