import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

from slugkit import dedupe_slugs, slugify
from slugkit.cli import main


class SlugifyTests(unittest.TestCase):
    def test_empty(self):
        for text in ("", " \t\n", "!@#$", "😀"):
            self.assertEqual(slugify(text), "")

    def test_punctuation(self):
        self.assertEqual(slugify("  Hello,_ WORLD! / path\\file.txt  "),
                         "hello-world-path-file-txt")

    def test_accents(self):
        self.assertEqual(slugify("Crème brûlée déjà vu"), "creme-brulee-deja-vu")
        self.assertEqual(slugify("Cafe\u0301"), "cafe")
        self.assertEqual(slugify("Ｆｕｌｌ ① ﬀ"), "full-1-ff")

    def test_unicode(self):
        self.assertEqual(slugify("你好 世界 café", allow_unicode=True), "你好-世界-cafe")
        self.assertEqual(slugify("你好 世界"), "")

    def test_case_separator(self):
        self.assertEqual(slugify("Hello World", sep="__", lowercase=False), "Hello__World")

    def test_stopwords(self):
        self.assertEqual(slugify("The Café and THE sea", stopwords=["THE", "café"]), "and-sea")
        self.assertEqual(slugify("the theatre", stopwords="the"), "theatre")

    def test_limits(self):
        cases = [(0, ""), (1, "a"), (5, "alpha"), (6, "alpha"),
                 (9, "alpha"), (10, "alpha-beta"), (99, "alpha-beta")]
        for limit, expected in cases:
            with self.subTest(limit=limit):
                self.assertEqual(slugify("alpha beta", max_len=limit), expected)
        self.assertEqual(slugify("elephant", max_len=3), "ele")
        self.assertEqual(slugify("a b c", sep="__", max_len=4), "a__b")
        self.assertEqual(slugify("", max_len=0), "")

    def test_invalid(self):
        for sep in ("", "/", ".", " ", "a", None):
            with self.subTest(sep=sep), self.assertRaises(ValueError):
                slugify("hello", sep=sep)
        for limit in (-1, 1.5, True, "3"):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                slugify("hello", max_len=limit)
        with self.assertRaises(TypeError):
            slugify(None)

    def test_idempotent(self):
        for text in ("HELLO, World", "café à la carte", "one___two"):
            self.assertEqual(slugify(slugify(text)), slugify(text))


class DedupeTests(unittest.TestCase):
    def test_collisions(self):
        self.assertEqual(dedupe_slugs(["A", "a", "A-2", "A"]),
                         ["a", "a-2", "a-2-2", "a-3"])
        self.assertEqual(dedupe_slugs(["a-2", "a", "a"]), ["a-2", "a", "a-3"])

    def test_empty(self):
        self.assertEqual(dedupe_slugs([]), [])
        self.assertEqual(dedupe_slugs(["", "!", "item"]), ["item", "item-2", "item-3"])

    def test_options_and_iterators(self):
        self.assertEqual(dedupe_slugs(iter(["The Cat", "Cat", "Cat"]),
                                    sep="_", lowercase=False,
                                    stopwords=iter(["the"]), max_len=3),
                         ["Cat", "Cat_2", "Cat_3"])
        self.assertEqual(dedupe_slugs(["你好", "你好"], allow_unicode=True), ["你好", "你好-2"])

    def test_many_collisions(self):
        result = dedupe_slugs(["test"] * 1000)
        self.assertEqual(len(set(result)), 1000)
        self.assertEqual(result[-1], "test-1000")


class CliTests(unittest.TestCase):
    def run_cli(self, *args, stdin=""):
        return subprocess.run([sys.executable, "-m", "slugkit.cli", *args],
                              input=stdin, text=True, capture_output=True,
                              cwd=Path(__file__).resolve().parents[1])

    def test_positional(self):
        result = self.run_cli("Hello, World!", "Café")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "hello-world\ncafe\n")

    def test_stdin_dedupe_json(self):
        for args in (("-",), ()):
            result = self.run_cli(*args, "--dedupe", "--json", stdin="A\na\na-2\n")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), ["a", "a-2", "a-2-2"])

    def test_all_options(self):
        result = self.run_cli("The Café 世界", "--keep-case", "--sep", "_",
                              "--max-len", "7", "--stopwords", "the", "--unicode")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Cafe_世界\n")

    def test_empty_json(self):
        self.assertEqual(self.run_cli("--json").stdout, "[]\n")
        self.assertEqual(self.run_cli("", "--json").stdout, '[""]\n')

    def test_errors(self):
        for args in (("--max-len", "-1"), ("--max-len", "abc"), ("--sep", "/")):
            result = self.run_cli(*args)
            self.assertEqual(result.returncode, 2)
            self.assertIn("error:", result.stderr)

    def test_console_entrypoint_target(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main(["Hello World"]), 0)
        self.assertEqual(output.getvalue(), "hello-world\n")
        config = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text()
        self.assertIn('slugkit = "slugkit.cli:main"', config)

    def test_help(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("--dedupe", result.stdout)


if __name__ == "__main__":
    unittest.main()
