# Variant pairs and false friends

<!-- agent-hint
covers: the pt-BR and pt-PT vocabulary pairs, the false friends, their status values, their sources and the functions that read them
source: `tugalex/data/variant_pairs.json`, `tugalex/data/false_friends.json`, `tugalex/__init__.py`, `tests/test_variant_pairs.py`
generated: no
verify: d=$(mktemp -d) && sed '/^```/d' docs/variants.md > $d/v.txt && python -I -m doctest $d/v.txt
see: `api.md`, `datasets.md`, `index.md`
-->

TugaLex lists 27 word pairs that differ between Brazilian and European Portuguese, for example `ônibus` and `autocarro`. It also lists 29 words whose meaning differs between the two, for example `rapariga`. Each side of a pair quotes its entry in the Dicionário Priberam da Língua Portuguesa. Grammar differences are not in scope.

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
| `supported` | The entry of each side carries its label, `[Brasil]` or `[Portugal]` | 10 |
| `partial` | The entry of one side carries its label | 10 |
| `ruled` | A native pt-PT ruling admits the pair. Neither entry carries a label. See [Ruled pairs](#ruled-pairs) | 3 |
| `unlabelled` | Neither entry carries a label | 4 |

`variant_pairs`, `br_to_pt_map` and `pt_to_br_map` return the `supported`, `partial` and `ruled` pairs by default. Pass `status` to change that.

```python
>>> from tugalex import br_to_pt_map, variant_pairs
>>> len(variant_pairs()), len(variant_pairs(("unlabelled",)))
(23, 4)
>>> br_to_pt_map()["sorvete"]
['gelado']
>>> br_to_pt_map(("unlabelled",))["açougue"]
['talho']
```

## Ruled pairs

A ruled pair has a `ruling` object with the fields `by` and `quote`. `quote` is the statement of the native speaker, copied as it was given. A ruling can also have `question`, the text of the question that the native speaker answered. This is needed when the statement is short, for example `agree with the 4`, which answers one question about four swaps.

The senses of the four swaps of one ruling:

- `videogame` to `videojogo`: the ruling sets no sense limit.
- `pedestre` to `peão`: the person. The adjective, as in `percurso pedestre`, stays.
- `abacaxi` to `ananás`: the fruit. The sense of a difficulty stays as written. That limit is editorial.
- `garota` to `rapariga`: not in `garota de programa` and not the girlfriend. Priberam does not name `rapariga` in this entry. The equivalent rests on the ruling alone.

The ruling covers the direction from pt-BR to pt-PT. A pair with no `direction` also converts back, and for `videojogo` to `videogame` that is a choice of the maintainers, not part of the ruling. The status `ruled` is set only on a pair that has a `ruling`.

A pair with `"direction": "br-to-pt"` converts only from pt-BR to pt-PT. `pt_to_br_map` leaves such a pair out. A pt-PT word therefore does not map back to its pt-BR form.

```python
>>> from tugalex import pt_to_br_map
>>> "gelado" in pt_to_br_map()
False
>>> pt_to_br_map()["chávena"]
['xícara']
```

## Read the source of a pair

Each pair has a `br_side` and a `pt_side`. A side holds the Priberam `quote`, its `source` and a `labelled` flag. The source names the saved page in the papers library and the Priberam URL.

```python
>>> from tugalex import variant_pairs
>>> pair = variant_pairs()[0]
>>> pair["br"], pair["pt"], pair["status"]
('ônibus', 'autocarro', 'supported')
>>> pair["pt_side"]["source"]["url"].rsplit("/", 1)[-1]
'autocarro'
```

## Plurals

A pair can have a `plural` object with the keys `br` and `pt`. It holds the plural of each side when the regular plural rule cannot give it. This applies to words that end in `-ão` and words with a hyphen.

A `plural_sources` object has one entry for each side. An entry has a `quote` and a `source`. It can also have a `note`, for example to say that a form is derived.

```python
>>> from tugalex import variant_pairs
>>> pair = next(p for p in variant_pairs() if p["br"] == "caminhão")
>>> pair["plural"]
{'br': 'caminhões', 'pt': 'camiões'}
```

## False friends

`false_friends()` returns a dict from a word to its senses. A sense holds `region_label`, `quote`, `source` and `note`. The label is the one in the Priberam entry. `no regional label` means the sense has none.

```python
>>> from tugalex import false_friends
>>> sorted(false_friends())
['abacaxi', 'apelido', 'arquivo', 'banheiro', 'bicha', 'broche', 'camisola', 'cueca', 'esquisito', 'ficheiro', 'garota', 'gelado', 'grosso', 'legal', 'lixeira', 'moça', 'passadeira', 'pedestre', 'peixe', 'pica', 'propina', 'puto', 'rapariga', 'rato', 'rojão', 'salvar', 'suco', 'sumo', 'tela']
>>> [sense["note"] for sense in false_friends()["propina"]]
['pt-PT usage: tuition fee', 'pt-BR: bribe']
```

Each sense can also carry these optional fields.

| Field | Meaning |
| --- | --- |
| `lect` | `pt-PT`, `pt-BR` or `both`. The variety in which the sense is current. |
| `default` | `true` on the one sense that is the frequent reading of the word in a lect. A lect has at most one default per word. |
| `cues` | Lower-case words that select the sense when they occur in the context. `cues_source` is `editorial`, because a person chose the cues. |
| `before`, `after` | Lower-case phrases that select the sense when they stand directly beside the word. See [Neighbour phrases](#neighbour-phrases). `cues_source` is `editorial` for these lists too. |
| `equivalent` | The word that a reader of the other variety uses for this sense, for example `{"pt-BR": "moça"}`. A sense with no sourced equivalent has no `equivalent` key. |
| `equivalent_source` | The `quote` that supports the equivalent, with the `papers` and `url` of its entry. When no dictionary gives the equivalent, this field holds a `ruling` object with `by` and `quote`, as on a ruled pair. |
| `equivalent_plural` | The plural of each `equivalent` word, keyed by the same lect, when the plural rule of a converter cannot derive it, for example `{"pt-PT": "peões"}`. `equivalent_plural_source` holds its `quote`, `papers` and `url`. |
| `equivalent_gender` | The gender of each `equivalent` word, keyed by the same lect. A multi-word equivalent takes the gender of its head noun, the first word. |

Each word also has `gender`, the gender of the headword as a noun: `m`, `f` or `mf`. `gender_source` names the gender table or the saved page that gives it. A word that is an adjective in its senses has no `gender`. A verb has no `gender` either. Its entry has `pos` set to `verb`, and no other entry has a `pos`.

`false_friend_equivalent(word, source, target, context=(), *, before=(), after=())` returns the equivalent for a converter. It picks the sense that the `source` lect covers.

The first such sense with a neighbour phrase that stands beside the word is chosen. Without one, the first such sense whose cues occur in `context` is chosen. Without one, the default for `source` is chosen. A default whose `lect` is `source` wins over a default whose `lect` is `both`. The function returns the equivalent for `target`, or `None` when no sense applies or the sense has none. The word and the context words are compared in lower case.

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

`false_friend_equivalent_plural(word, source, target, context=(), *, before=(), after=())` returns the `equivalent_plural` of the same sense, or `None` when the sense has none. It selects the sense in the same way as `false_friend_equivalent`.

```python
>>> from tugalex import false_friend_equivalent_plural
>>> false_friend_equivalent_plural("pedestre", "pt-BR", "pt-PT")
'peões'
>>> false_friend_equivalent_plural("abacaxi", "pt-BR", "pt-PT")
'ananases'
>>> false_friend_equivalent_plural("pedestre", "pt-BR", "pt-PT", context=["ponte"]) is None
True
```

`false_friend_gender(word, source, target, context=(), *, before=(), after=())` returns the genders for the same sense. The first element is the `gender` of `word`. The second is the `equivalent_gender` of the equivalent for `target`. Each element is `m`, `f`, `mf` or `None`. The pair is `(None, None)` when the sense has no equivalent for `target`.

```python
>>> from tugalex import false_friend_gender
>>> false_friend_gender("banheiro", "pt-BR", "pt-PT")
('m', 'f')
>>> false_friend_gender("camisola", "pt-PT", "pt-BR")
('f', 'mf')
>>> false_friend_gender("propina", "pt-PT", "pt-BR")
(None, None)
```

### Neighbour phrases

A cue selects a sense wherever it occurs in the sentence. A neighbour phrase selects a sense only when it stands directly beside the word. A sense can have a `before` list and an `after` list. A phrase has one or more words, in lower case, with no punctuation. `"before": ["clicar com o"]` matches when the words before the word end with "clicar com o". `"after": ["roeu"]` matches when the words after the word start with "roeu". The phrases of one word are different on each sense.

The functions take the words beside the word as the keyword arguments `before` and `after`. Each argument is a sequence of lower-case words in text order, up to the nearest punctuation mark. `before[-1]` is the word directly before the word. `after[0]` is the word directly after it. A call with neither argument gives the same result as a call without them.

A sense with a matching phrase wins, in file order. Then the cue rule applies, and then the default. A word with no sense that has a phrase uses only the cue rule and the default.

```python
>>> from tugalex import false_friend_equivalent
>>> context = ["um", "rato", "roeu", "o", "cabo", "usb"]
>>> false_friend_equivalent("rato", "pt-PT", "pt-BR", context)
'mouse'
>>> false_friend_equivalent("rato", "pt-PT", "pt-BR", context, before=["um"], after=["roeu", "o", "cabo", "usb"]) is None
True
>>> false_friend_equivalent("rato", "pt-PT", "pt-BR", before=["clicar", "com", "o"])
'mouse'
```

A converter calls `false_friend_equivalent` for each word. It keeps the word when the result is `None`. It uses `false_friend_gender` to make the determiner and the adjective agree with the equivalent.

---
[← Advanced](advanced.md) · [Home](index.md) · [Datasets →](datasets.md)
