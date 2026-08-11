"""Unicode-preserving slugify for MkDocs.

MkDocs' default slugifier strips every non-ASCII character, which deletes the
Chinese text from heading anchors (e.g. ``## 总结`` -> ``id=""``). That breaks
the in-page 目录 links every article ships with.

This wraps pymdownx's configurable slugifier in the ``(value, sep) -> str``
contract that Python-Markdown's ``toc`` extension expects, keeping CJK
characters so anchors read ``#总结`` and links resolve.
"""

from pymdownx.slugs import slugify as _slugify_factory

_slugify = _slugify_factory(case="lower", percent_encode=False, normalize="NFC")


def slugify(value, sep):
    """Return a Unicode-safe slug (lowercased, punctuation stripped)."""
    return _slugify(value, sep)
