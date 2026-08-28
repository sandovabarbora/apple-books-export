"""Derive safe output filenames for exported books.

Two schemes are supported: keep the on-disk name, or build ``"Title - Author"``
from plist metadata. Both are sanitised to be safe on macOS, Linux and Windows.
"""

from __future__ import annotations

import re
import unicodedata

from .models import LibraryItem

# Characters illegal on common filesystems (Windows is the strictest) plus
# ASCII control characters.
_ILLEGAL = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
_WHITESPACE = re.compile(r"\s+")

#: Byte budget for the title portion, leaving room for " - Author.epub" within
#: the typical 255-byte filename limit.
_MAX_TITLE_BYTES = 180


def sanitize_filename(name: str, max_bytes: int = _MAX_TITLE_BYTES) -> str:
    """Return a filesystem-safe version of ``name``.

    Normalises Unicode (NFC), removes illegal characters, collapses whitespace,
    strips trailing dots/spaces (illegal on Windows, awkward on macOS), and
    truncates on a UTF-8 boundary to ``max_bytes``.

    Args:
        name: Raw title or author text.
        max_bytes: Maximum length of the result encoded as UTF-8.

    Returns:
        A non-empty safe string (``"untitled"`` if nothing survives).
    """
    name = unicodedata.normalize("NFC", name)
    name = _ILLEGAL.sub("", name)
    name = _WHITESPACE.sub(" ", name).strip().rstrip(". ")
    if not name:
        return "untitled"

    encoded = name.encode("utf-8")
    if len(encoded) > max_bytes:
        name = encoded[:max_bytes].decode("utf-8", "ignore").strip().rstrip(". ")
    return name or "untitled"


def output_name(item: LibraryItem, scheme: str) -> str:
    """Build the output ``.epub`` filename for ``item`` under ``scheme``.

    Args:
        item: The library item being exported.
        scheme: ``"original"`` keeps the on-disk stem; ``"title-author"`` builds
            ``"Title - Author.epub"`` from plist metadata, falling back to the
            title alone when the author is unknown.

    Returns:
        A filename ending in ``.epub``.

    Raises:
        ValueError: If ``scheme`` is not a recognised value.
    """
    if scheme == "original":
        return f"{item.path.stem}.epub"
    if scheme == "title-author":
        title = sanitize_filename(item.display_title)
        author = sanitize_filename(item.author) if item.author else ""
        stem = f"{title} - {author}" if author else title
        return f"{stem}.epub"
    raise ValueError(f"Unknown naming scheme: {scheme!r}")
