# slugkit

Fast, zero-dependency Python 3.10+ library and CLI for URL-safe and filename
slugs. Features NFKD ASCII folding, optional Unicode letters and numbers,
punctuation collapsing, stopwords, length limits, and stable deduplication.

```sh
python3 -m pip install .
slugkit "Hello, World!"
# hello-world
slugkit "The Café Guide" --stopwords the --sep _
# cafe_guide
printf 'Hello\nHello\n' | slugkit - --dedupe --json
# ["hello", "hello-2"]
python3 -m slugkit.cli "Hello World" --keep-case --max-len 8
# Hello
```

```python
from slugkit import slugify, dedupe_slugs

slugify("Crème brûlée!")                         # 'creme-brulee'
slugify("你好 世界", allow_unicode=True)          # '你好-世界'
slugify("The quick brown fox", stopwords=["the"], max_len=11)
# 'quick-brown'
dedupe_slugs(["A", "A", "A-2", "A"])            # ['a', 'a-2', 'a-2-2', 'a-3']
```

Each positional argument is one item; quote multiword text. With no arguments
or with `-`, stdin supplies one item per line. `--json` always emits an array.
Separators must be nonempty combinations of `-` and `_`. Stopwords are matched
case-insensitively after normalization. Unicode mode also folds accents.
ASCII mode drops characters without an NFKD ASCII equivalent; it does not
transliterate other scripts.

`max_len` is a nonnegative character count: trim at word boundaries, or clip
the first word if it alone exceeds the limit. Empty input produces `""`.
Deduplication uses `item` for empty results and appends the chosen separator
plus a number starting at 2. Length limits apply to the base before fallback
and collision suffixes; suffixes can exceed that limit.

Slugs contain letters, numbers, and separators, without file extensions or
path components. Platform-specific reserved filenames such as Windows `CON`
are not rewritten.

Run tests: `python3 -m unittest discover -s tests -v`.
