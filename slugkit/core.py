"""Slug normalization and stable collision handling."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

_ASCII_WORDS = re.compile(r"[A-Za-z0-9]+")


def _words(text: str, allow_unicode: bool) -> list[str]:
    text = unicodedata.normalize("NFKD", text)
    if not allow_unicode:
        return _ASCII_WORDS.findall(text.encode("ascii", "ignore").decode("ascii"))
    # Remove combining marks so accented letters normalize consistently.
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = unicodedata.normalize("NFC", text)
    return "".join(c if c.isalnum() else " " for c in text).split()


def slugify(text: str, sep: str = "-", lowercase: bool = True,
            max_len: int | None = None, stopwords: Iterable[str] | None = None,
            allow_unicode: bool = False) -> str:
    """Normalize text; trim whole words, clipping only an oversized first word.

    Separators must consist solely of hyphens or underscores. Stopwords are
    normalized like the input and matched without regard to case.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if not isinstance(sep, str) or not sep or any(c not in "-_" for c in sep):
        raise ValueError("sep must contain only hyphens or underscores")
    if max_len is not None and (isinstance(max_len, bool) or
                               not isinstance(max_len, int) or max_len < 0):
        raise ValueError("max_len must be a nonnegative integer or None")
    if isinstance(stopwords, str):
        stopwords = [stopwords]
    excluded = {word.casefold() for item in (stopwords or ())
                for word in _words(item, allow_unicode)}
    words = [word for word in _words(text, allow_unicode)
             if word.casefold() not in excluded]
    if lowercase:
        words = [word.lower() for word in words]
    result = sep.join(words)
    if max_len is None or len(result) <= max_len:
        return result
    kept = []
    length = 0
    for word in words:
        size = len(word) + (len(sep) if kept else 0)
        if length + size > max_len:
            break
        kept.append(word)
        length += size
    return sep.join(kept) if kept else words[0][:max_len]


def dedupe_slugs(items: Iterable[str], sep: str = "-", lowercase: bool = True,
                 max_len: int | None = None,
                 stopwords: Iterable[str] | None = None,
                 allow_unicode: bool = False) -> list[str]:
    """Return unique slugs in input order, suffixing collisions with sep + 2, 3…

    Empty slugs use 'item'. max_len limits the base before suffixing.
    """
    if stopwords is not None and not isinstance(stopwords, str):
        stopwords = tuple(stopwords)
    used: set[str] = set()
    counters: dict[str, int] = {}
    result = []
    for item in items:
        base = slugify(item, sep, lowercase, max_len, stopwords, allow_unicode) or "item"
        candidate = base
        number = counters.get(base, 2)
        while candidate in used:
            candidate = f"{base}{sep}{number}"
            number += 1
        counters[base] = number
        used.add(candidate)
        result.append(candidate)
    return result
