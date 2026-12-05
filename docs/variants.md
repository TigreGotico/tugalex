# Variant pairs and false friends

<!-- agent-hint
covers: the pt-BR and pt-PT vocabulary pairs, the false friends, their status values, their sources and the functions that read them
source: `tugalex/data/variant_pairs.json`, `tugalex/data/false_friends.json`, `tugalex/__init__.py`, `tests/test_variant_pairs.py`
generated: no
verify: d=$(mktemp -d) && sed '/^```/d' docs/variants.md > $d/v.txt && python -I -m doctest $d/v.txt
see: `api.md`, `datasets.md`, `index.md`
-->

TugaLex lists 26 word pairs that differ between Brazilian and European Portuguese, for example `ônibus` and `autocarro`. It also lists 22 words whose meaning differs between the two, for example `rapariga`. Each entry quotes its dictionary source, mostly the Dicionário Priberam da Língua Portuguesa. Grammar differences are not in scope.

## Look up a pair

```python
>>> from tugalex import br_to_pt_map, pt_to_br_map
>>> br_to_pt_map()["ônibus"]
['autocarro']
>>> pt_to_br_map()["comboio"]
['trem']
```

A map gives a list because a word can have more than one form.

## Status of a pair

The status says how many sides of a pair carry a regional label in the Priberam entry.

| Status | Meaning | Pairs |
| --- | --- | ---: |
| `supported` | The entry of each side carries its label, `[Brasil]` or `[Portugal]` | 8 |
| `partial` | The entry of one side carries its label | 11 |
| `unlabelled` | Neither entry carries a label | 7 |

`variant_pairs`, `br_to_pt_map` and `pt_to_br_map` return the `supported` and `partial` pairs by default. Pass `status` to change that.

```python
>>> from tugalex import variant_pairs
>>> len(variant_pairs()), len(variant_pairs(("unlabelled",)))
(19, 7)
>>> br_to_pt_map()["sorvete"]
Traceback (most recent call last):
    ...
KeyError: 'sorvete'
>>> br_to_pt_map(("unlabelled",))["sorvete"]
['gelado']
```

## Read the source of a pair

Each pair has a `br_side` and a `pt_side`. A side holds the Priberam `quote`, its `source` and a `labelled` flag. The source names the saved page in the papers library and the Priberam URL.

```python
>>> pair = variant_pairs()[0]
>>> pair["br"], pair["pt"], pair["status"]
('ônibus', 'autocarro', 'supported')
>>> pair["pt_side"]["source"]["url"]
'https://dicionario.priberam.org/autocarro'
```

## False friends

`false_friends()` returns a dict from a word to its senses. A sense holds `region_label`, `quote`, `source` and `note`. The label is the one in the Priberam entry. `no regional label` means the sense has none.

```python
>>> from tugalex import false_friends
>>> sorted(false_friends())
['apelido', 'arquivo', 'banheiro', 'bicha', 'broche', 'camisola', 'cueca', 'esquisito', 'ficheiro', 'grosso', 'legal', 'moça', 'passadeira', 'peixe', 'pica', 'propina', 'puto', 'rapariga', 'rato', 'rojão', 'salvar', 'tela']
>>> [sense["note"] for sense in false_friends()["propina"]]
['pt-PT usage: tuition fee', 'pt-BR: bribe']
```

Each sense can also carry these optional fields:

- `lect`: `pt-PT`, `pt-BR` or `both`. The variety in which the sense is current.
- `default`: `true` on the one sense that is the frequent reading of the word in a lect. A lect has at most one default per word.
- `cues`: lower-case words that select the sense when they occur in the context. `cues_source` is `editorial`, because the cues are chosen by hand.
- `equivalent`: the word that a reader of the other variety uses for this sense, for example `{"pt-BR": "moça"}`. `equivalent_source` holds the `quote` that supports it, and the `papers` and `url` of its entry. A sense with no sourced equivalent has no `equivalent` key.
- `equivalent_gender`: the gender of each `equivalent` word, keyed by the same lect. A multi-word equivalent takes the gender of its head noun, the first word.

Each word also has `gender`, the gender of the headword as a noun: `m`, `f` or `mf`. `gender_source` names the gender table or the saved page that gives it. A word that is an adjective in its senses has no `gender`. A verb has no `gender` either. Its entry has `pos` set to `verb`, and no other entry has a `pos`.

`false_friend_equivalent(word, source, target, context=())` returns the equivalent for a converter. It picks the sense that the `source` lect covers. The first such sense whose cues occur in `context` is chosen. Without one, the default for `source` is chosen. A default whose `lect` is `source` wins over a default whose `lect` is `both`. The function returns its equivalent for `target`, or `None` when no sense applies or it has none. The word and the context words are compared in lower case.

```python
>>> from tugalex import false_friend_equivalent
>>> false_friend_equivalent("rapariga", "pt-PT", "pt-BR")
'moça'
>>> false_friend_equivalent("cueca", "pt-PT", "pt-BR", context=["futebol"])
'caneta'
>>> false_friend_equivalent("cueca", "pt-PT", "pt-BR") is None
True
>>> false_friend_equivalent("salvar", "pt-BR", "pt-PT", context=["arquivo"])
'gravar'
>>> false_friend_equivalent("salvar", "pt-BR", "pt-PT") is None
True
```

`false_friend_gender(word, source, target, context=())` returns the genders for the same sense. The first element is the `gender` of `word`. The second is the `equivalent_gender` of the equivalent for `target`. Each element is `m`, `f`, `mf` or `None`. The pair is `(None, None)` when the sense has no equivalent for `target`.

```python
>>> from tugalex import false_friend_gender
>>> false_friend_gender("banheiro", "pt-BR", "pt-PT")
('m', 'f')
>>> false_friend_gender("camisola", "pt-PT", "pt-BR")
('f', 'mf')
>>> false_friend_gender("propina", "pt-PT", "pt-BR")
(None, None)
```

A converter calls `false_friend_equivalent` for each word in this list. It keeps the word when the function returns `None`. It takes the gender pair from `false_friend_gender` to make the determiner and the adjective agree with the equivalent.

---
[← Advanced](advanced.md) · [Home](index.md) · [Datasets →](datasets.md)
