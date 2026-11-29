"""Command-line interface for slugkit."""

from __future__ import annotations

import argparse
import json
import sys

from .core import dedupe_slugs, slugify


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate URL and filename slugs.")
    parser.add_argument("text", nargs="*", help="one item per argument; - reads stdin lines")
    parser.add_argument("--sep", default="-")
    parser.add_argument("--keep-case", action="store_true")
    parser.add_argument("--max-len", type=int)
    parser.add_argument("--stopwords", default="", help="comma-separated words")
    parser.add_argument("--unicode", action="store_true", help="retain Unicode letters and numbers")
    parser.add_argument("--dedupe", action="store_true")
    parser.add_argument("--json", action="store_true", help="output a JSON array")
    args = parser.parse_args(argv)
    items = []
    for value in args.text or ["-"]:
        if value == "-":
            items.extend(sys.stdin.read().splitlines())
        else:
            items.append(value)
    options = dict(sep=args.sep, lowercase=not args.keep_case,
                   max_len=args.max_len, stopwords=args.stopwords.split(","),
                   allow_unicode=args.unicode)
    try:
        # Validate options even when stdin is empty.
        slugify("", **options)
        results = (dedupe_slugs(items, **options) if args.dedupe else
                   [slugify(item, **options) for item in items])
    except (ValueError, TypeError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(results, ensure_ascii=False))
    elif results:
        print("\n".join(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
