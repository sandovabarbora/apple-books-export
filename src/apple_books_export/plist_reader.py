"""Parse Apple Books' ``Books.plist`` library index into :class:`BookEntry` records.

``Books.plist`` is a binary property list with a top-level ``Books`` array of
dictionaries. It is only an *index*: it stores titles, authors and the on-disk
paths of the actual book packages, not the books themselves.

References:
    - plistlib (reads binary and XML plists):
      https://docs.python.org/3/library/plistlib.html
"""

from __future__ import annotations

import logging
import plistlib
from collections.abc import Iterable
from pathlib import Path

from .config import STORE_MARKER_KEYS
from .models import BookEntry

logger = logging.getLogger(__name__)


def find_plist(candidates: Iterable[Path]) -> Path | None:
    """Return the first existing plist path from ``candidates``, else ``None``."""
    for candidate in candidates:
        if candidate and candidate.is_file():
            logger.debug("Found Books.plist at %s", candidate)
            return candidate
    return None


def _looks_like_store_item(book: dict) -> bool:
    """True if any known store/DRM marker key is present in ``book``."""
    return any(key in book for key in STORE_MARKER_KEYS)


def _entry_from_dict(book: dict) -> BookEntry:
    """Build a :class:`BookEntry` from one ``Books`` array element."""
    title = str(book.get("BKDisplayName") or book.get("itemName") or "").strip()
    author = str(book.get("artistName") or "").strip()
    raw_path = book.get("path")
    path = Path(raw_path) if isinstance(raw_path, str) and raw_path else None
    return BookEntry(
        title=title,
        author=author,
        path=path,
        book_type=str(book.get("BKBookType") or "").strip(),
        is_store=_looks_like_store_item(book),
        is_preview=bool(book.get("isPreview", False)),
    )


def read_books_plist(plist_path: Path) -> list[BookEntry]:
    """Parse ``Books.plist`` into a list of :class:`BookEntry`.

    Args:
        plist_path: Path to a binary or XML ``Books.plist``.

    Returns:
        One :class:`BookEntry` per element of the top-level ``Books`` array.

    Raises:
        FileNotFoundError: If ``plist_path`` does not exist.
        ValueError: If the file is not a plist with a ``Books`` array.
    """
    if not plist_path.is_file():
        raise FileNotFoundError(f"Books.plist not found: {plist_path}")

    try:
        with plist_path.open("rb") as handle:
            data = plistlib.load(handle)
    except plistlib.InvalidFileException as exc:
        raise ValueError(f"{plist_path} is not a valid property list: {exc}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("Books"), list):
        raise ValueError(f"{plist_path} does not contain a 'Books' array")

    entries = [_entry_from_dict(book) for book in data["Books"] if isinstance(book, dict)]
    logger.info("Parsed %d entries from %s", len(entries), plist_path.name)
    return entries
