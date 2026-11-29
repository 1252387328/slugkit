"""Zero-dependency URL and filename slug generation."""

from .core import dedupe_slugs, slugify

__all__ = ["slugify", "dedupe_slugs"]
__version__ = "0.1.0"
