# API reference

<!-- agent-hint
covers: every public name of tugalex with its signature, default and return value
source: `tugalex/__init__.py`, `tests/test_api_surface.py`
generated: no
verify: d=$(mktemp -d) && sed '/^```/d' docs/api.md > $d/a.txt && python -I -m doctest $d/a.txt
see: `quickstart.md`, `advanced.md`, `index.md`
-->

This page lists the public names of `tugalex`. The package has one class, `TugaLexicon`. It also has module functions for the noun-gender suffix rules and for the variant pairs, and a few module constants.

```python
>>> from tugalex import TugaLexicon
```

## `TugaLexicon()`

The constructor takes no arguments. The word list and the gender lists load on first use. The module keeps them in memory for every instance.

## Word list

### `get_wordlist(region="lbx") -> List[str]`

The lemmas of a region, lowercase and sorted. It reads `tugalex/data/words.csv.gz`, which holds the lemmas of the regional pronunciation dictionary and no pronunciations. It returns a new list on each call. It raises `ValueError` for an unknown region.

```python
>>> from tugalex import TugaLexicon
>>> lex = TugaLexicon()
>>> len(lex.get_wordlist("lbx"))
53147
>>> len(lex.get_wordlist("spx"))
53145
```

Region codes are `lbx` (Portugal), `rjx` (Brazil, Rio de Janeiro), `spx` (Brazil, São Paulo), `lda` (Angola), `mpx` (Mozambique) and `dli` (Timor-Leste).

## Noun gender

### `TugaLexicon.get_noun_gender(word) -> Optional[str]`

The grammatical gender of a Portuguese common noun, singular or plural, in any letter case. It is a static method and needs no instance.

It returns `"m"` or `"f"`, `"mf"` for a noun of both genders, or `None`. It returns `None` for a word that Wiktionary lists only in a closed class with no gender. It also returns `None` when no rule applies and the word is not listed.

A noun of both genders is one of these kinds:

- A common-gender noun, such as `"o/a artista"`.
- A noun whose gender changes with its meaning, such as `"o rádio"` (the set) and `"a rádio"` (the station).
- A noun whose gender differs between Portugal and Brazil, such as `enxó`.

The gender of the usual sense decides. A rare sense of the other gender does not make a noun `"mf"`. For example, `"coração"` (the heart) is `"m"`, and `"a coração"` (the blushing) is rare. The file `scripts/noun_gender_overrides.csv` sets these nouns. The script `scripts/audit_mf_nouns.py` lists the `"mf"` nouns with the gender of their first sense in Wiktionary and in Priberam.

The file `tugalex/data/noun_gender_exceptions.csv.gz` decides first. Then the suffix rules in `tugalex.NOUN_GENDER_SUFFIXES` apply in order. Plural forms of each suffix match too.

- The suffixes `-ção`, `-são`, `-dade`, `-tude`, `-gem`, `-eza` and `-ise` give the feminine. The suffix `-são` covers abstract nouns. Masculine nouns in `-são`, such as `pisão`, are in the exceptions file.
- The suffixes `-o` (not `-ão`), `-or`, `-ume` and `-grama` give the masculine.
- The suffix `-a` gives the feminine.

The exceptions file also lists the closed-class words. A determiner, pronoun, article or contraction has its own gender: `uma` and `da` are `"f"`, and `um` and `do` are `"m"`. A word that Wiktionary lists only in a closed class with no gender has an empty gender in the file. Examples are adverbs and prepositions. These words get `None`. The suffix rules do not apply to them.

```python
>>> from tugalex import TugaLexicon
>>> TugaLexicon.get_noun_gender("lei")
'f'
>>> TugaLexicon.get_noun_gender("dias")
'm'
>>> TugaLexicon.get_noun_gender("nações")
'f'
>>> TugaLexicon.get_noun_gender("artista")
'mf'
>>> TugaLexicon.get_noun_gender("zzk") is None
True
>>> TugaLexicon.get_noun_gender("ainda") is None
True
```

`lei` and `dias` come from the exceptions file. `nações` comes from the suffix `-ção`. `ainda` is an adverb, so the exceptions file gives it no gender.

### `TugaLexicon.listed_noun_gender(word) -> Optional[str]`

The gender of a word that the lexicon lists with a gender, or `None`. It is a static method. It never guesses from a suffix. It returns `None` for an unlisted word. It also returns `None` for a word that the lexicon lists only in a closed class, and for a word with no noun entry. A word with a grammatical gender (`uma`, `do`) and a plural noun form (`vezes`) are listed.

For a listed word, it gives the same value as `get_noun_gender`.

```python
>>> from tugalex import TugaLexicon
>>> TugaLexicon.listed_noun_gender("vezes")
'f'
>>> TugaLexicon.listed_noun_gender("ursão") is None
True
```

`ursão` is not in the lexicon. So `get_noun_gender("ursão")` gives `"f"` from the suffix `-são`, and `listed_noun_gender` gives `None`.

The first call of `get_noun_gender` loads the exceptions file. The first call of `listed_noun_gender` also loads the list of listed nouns. Both lists stay in memory for the process.

### `suffix_noun_gender(word) -> Optional[str]`

The gender that the suffix rules alone give a word, or `None`. It ignores the exceptions file.

```python
>>> from tugalex import suffix_noun_gender
>>> suffix_noun_gender("nações")
'f'
>>> suffix_noun_gender("zzk") is None
True
```

The script `scripts/build_noun_gender.py` regenerates the exceptions file and the listed-nouns file. It compares the suffix rules with the noun genders of the English Wiktionary. It keeps the nouns that the rules get wrong or do not cover, and every noun of both genders.

A determiner, pronoun, article, numeral or contraction keeps its gender, even when the word has a noun entry. For example, `as` and `toda` are `"f"`. Otherwise, a word with a noun entry gets the gender of that entry, even when the word is also a pronoun or an adverb. For example, `caso` is `"m"`, as in "o caso".

The script also keeps some words with an empty gender. These are words that Wiktionary lists only as an adverb, preposition, conjunction, pronoun, determiner, article, contraction or interjection, with no gender. The suffix rules would give them a gender.

The file `scripts/noun_gender_overrides.csv` sets the gender of forms that a rare sense would make both-gender. One example is the loanword `cores` (`"f"`, from "a cor"). The computing term "o core" would otherwise make it both-gender. Another example is the insult `banana` (`"f"`), where "o banana" is rare.

The same file sets, with a Priberam citation, the gender of nouns that the English Wiktionary lists only in a closed class. One example is `contra` (`"m"`). An override with an empty gender lets the usual sense decide. One example is `agora`, which gets `None` because the noun "o agora" is rare.

The file also corrects nouns that the English Wiktionary gives a wrong gender. One example is `inquisição`, which is `"f"`. Each form has its own row, because the script does not derive a plural from the singular. The `reason` column of such a row names the evidence:

- The noun entry of [Priberam](https://dicionario.priberam.org/) decides, unless both [Aulete](https://www.aulete.com.br/) and [Michaelis](https://michaelis.uol.com.br/) give the gender of the English Wiktionary. `dzeta` stays `"m"` for this reason.
- A spelling is `"mf"` when its Priberam entry gives one gender for Portugal and the other for Brazil, also when Aulete and Michaelis both give a single gender. One example is `enxó`, which is feminine in Portugal and masculine in Brazil.
- For a noun that Priberam does not have, or has without a gender, Aulete and Michaelis decide when they agree. One example is `piracanjuba`.
- An old or variant spelling with no entry of its own in Priberam takes the gender of the spelling that has one. The old spellings `commoção`, `creação` and `assignatura` are `"f"`, as `comoção`, `criação` and `assinatura` are. The variant `pintelheira` is `"f"`, as `pentelheira` is. A spelling with its own entry keeps the gender of that entry: `linótipo` (Portugal) is `"m"` and `linotipo` (Brazil) is `"f"`.
- For a noun that none of the three has in any spelling, the row says from what the gender is inferred. The three nouns are `aquamação`, `tiocidade` and `websexo`.

## Given-name gender

### `TugaLexicon.get_given_name_gender(name) -> Optional[str]`

The grammatical gender of a given name. It is a static method and needs no instance. It returns `"m"` or `"f"`. It returns `"mf"` for a name that both sexes bear, and `None` for a name that is not on the list. The match is exact. Write the name as in running text, with its capital letter and accents.

```python
>>> from tugalex import TugaLexicon
>>> TugaLexicon.get_given_name_gender("Isabel")
'f'
>>> TugaLexicon.get_given_name_gender("isabel") is None
True
```

The list is `tugalex/data/given_names.csv.gz`. The script `scripts/build_given_names.py` regenerates it from Wikidata and the IBGE 2010 census first names. The file `scripts/given_name_overrides.csv` corrects the names whose Wikidata items mislead.

## Place names and deverbal nouns

These methods read the Hugging Face datasets that download on first use. See [remote-data.md](remote-data.md) for the pins, the cache and the offline mode.

| Method | Returns |
| --- | --- |
| `TugaLexicon.toponym(word) -> List[dict] \| None` | One dict for each place of that name, or `None` |
| `TugaLexicon.gentilic(word) -> List[dict] \| None` | The places that the gentílico names, or `None` |
| `TugaLexicon.is_toponym(word) -> bool` | Whether the word is a place name |
| `TugaLexicon.deverbal_nouns(verb) -> List[str]` | The nouns of the verb in the Portal order, or an empty list |
| `TugaLexicon.source_verb(noun) -> str \| None` | The verb of a deverbal noun, or `None` |

## Variant pairs and false friends

These module functions read `tugalex/data/variant_pairs.json` and `tugalex/data/false_friends.json`. They load each file on first use and cache it. [variants.md](variants.md) explains the data.

| Name | Returns |
| --- | --- |
| `variant_pairs(status=("supported", "partial", "ruled"))` | The list of pair entries whose status is in `status`. An entry can have `plural` and `plural_sources`, and `direction` |
| `br_to_pt_map(status=...)` | A dict from a Brazilian word to the list of its European forms |
| `pt_to_br_map(status=...)` | A dict from a European word to the list of its Brazilian forms |
| `false_friends()` | A dict from a word to the list of its senses |
| `false_friend_equivalent(word, source, target, context=(), *, before=(), after=())` | The word of the `target` variety for the sense that `source` means, or `None`. `before` and `after` hold the words beside `word` |
| `false_friend_equivalent_plural(word, source, target, context=(), *, before=(), after=())` | The stored plural of the `target` equivalent for that sense, or `None` |
| `false_friend_gender(word, source, target, context=(), *, before=(), after=())` | The gender of `word` and of its `target` equivalent for that sense. Each value is `m`, `f`, `mf` or `None`. The result is `(None, None)` when there is no equivalent. |

```python
>>> from tugalex import br_to_pt_map, false_friends, pt_to_br_map, variant_pairs
>>> len(variant_pairs()), len(variant_pairs(("unlabelled",)))
(23, 4)
>>> br_to_pt_map()["ônibus"]
['autocarro']
>>> pt_to_br_map()["comboio"]
['trem']
>>> sorted(false_friends())[:3]
['abacaxi', 'apelido', 'arquivo']
```

## Module constants

| Name | Value |
| --- | --- |
| `NOUN_GENDER_SUFFIXES` | the ordered suffix rules of `get_noun_gender`, as `(gender, regex)` pairs |
| `NOUN_GENDER_PATH` | the path of `tugalex/data/noun_gender_exceptions.csv.gz` |
| `LISTED_NOUNS_PATH` | the path of `tugalex/data/listed_nouns.csv.gz` |
| `GIVEN_NAMES_PATH` | the path of `tugalex/data/given_names.csv.gz` |
| `WORDLIST_PATH` | the path of `tugalex/data/words.csv.gz` |
| `VARIANT_PAIRS_PATH` | the path of `tugalex/data/variant_pairs.json` |
| `FALSE_FRIENDS_PATH` | the path of `tugalex/data/false_friends.json` |

---
[← Quickstart](quickstart.md) · [Home](index.md) · [Advanced →](advanced.md)
