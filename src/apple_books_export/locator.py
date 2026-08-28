"""Discover ``.epub`` items on disk and match them to plist metadata.

The source of truth for *what to export* is the filesystem: every ``*.epub``
in the source folder. Plist metadata is an optional enrichment used for nicer
output names and to flag DRM/store items.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable, Sequence
from pathlib import Path

from .models import BookEntry, ItemKind, LibraryItem

logger = logging.getLogger(__name__)


def classify(path: Path) -> ItemKind:
    """Classify an on-disk ``.epub`` path as a package dir, a file, or missing."""
    if path.is_dir():
        return ItemKind.PACKAGE
    if path.is_file():
        return ItemKind.FILE
    return ItemKind.MISSING


def _index_entries(
    entries: Iterable[BookEntry],
) -> tuple[dict[str, BookEntry], dict[str, BookEntry]]:
    """Index entries by absolute path (exact) and by filename stem (fallback)."""
    by_path: dict[str, BookEntry] = {}
    by_stem: dict[str, BookEntry] = {}
    for entry in entries:
        if entry.path is not None:
            by_path[str(entry.path)] = entry
            by_stem.setdefault(entry.path.stem, entry)
        elif entry.title:
            by_stem.setdefault(entry.title, entry)
    return by_path, by_stem


def scan_library(source: Path, entries: Sequence[BookEntry] = ()) -> list[LibraryItem]:
    """List every ``*.epub`` under ``source``, enriched with plist metadata.

    Args:
        source: Folder holding Apple Books' sideloaded ``.epub`` items.
        entries: Optional plist entries used to attach titles/authors and to
            flag store/DRM items. Matched by exact path first, then by stem.

    Returns:
        One :class:`LibraryItem` per ``*.epub`` found, sorted by path.

    Raises:
        NotADirectoryError: If ``source`` is not an existing directory.
    """
    if not source.is_dir():
        raise NotADirectoryError(f"Source folder does not exist: {source}")

    by_path, by_stem = _index_entries(entries)
    items: list[LibraryItem] = []
    for path in sorted(source.glob("*.epub")):
        entry = by_path.get(str(path)) or by_stem.get(path.stem)
        items.append(LibraryItem(path=path, kind=classify(path), entry=entry))

    logger.info("Found %d .epub item(s) in %s", len(items), source)
    return items
