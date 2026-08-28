"""Immutable data structures passed between the pipeline stages.

Dataclasses are used deliberately (not general-purpose OOP): they are plain
records that make the data flowing through parsing -> locating -> packaging ->
validating explicit and testable, without behaviour hidden in methods.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class ItemKind(str, Enum):
    """How a ``.epub`` entry is represented on disk."""

    PACKAGE = "package"  # unzipped .epub *directory* (Apple's on-disk form)
    FILE = "file"  # already a zipped .epub file
    MISSING = "missing"  # referenced by the plist but not present on disk


@dataclass(frozen=True)
class BookEntry:
    """One book's metadata as parsed from ``Books.plist``.

    Attributes:
        title: Human-readable title (``BKDisplayName`` / ``itemName``).
        author: Author string (``artistName``); may be empty.
        path: Absolute on-disk path recorded by Books, or ``None`` if absent.
        book_type: ``BKBookType`` (e.g. ``"epub"``).
        is_store: True if the entry looks like a store purchase (likely DRM).
        is_preview: True if the entry is a store sample/preview.
    """

    title: str
    author: str
    path: Path | None
    book_type: str
    is_store: bool
    is_preview: bool


@dataclass
class LibraryItem:
    """An on-disk ``.epub`` item, optionally enriched with plist metadata."""

    path: Path
    kind: ItemKind
    entry: BookEntry | None = None

    @property
    def display_title(self) -> str:
        """Best available title: the plist title, else the filename stem."""
        if self.entry and self.entry.title:
            return self.entry.title
        return self.path.stem

    @property
    def author(self) -> str:
        """Author from the plist, or an empty string when unknown."""
        return self.entry.author if self.entry else ""

    @property
    def is_store(self) -> bool:
        """True when the plist marks this item as a (likely DRM) store item."""
        return bool(self.entry and self.entry.is_store)


@dataclass
class ExportResult:
    """Outcome of attempting to export a single item."""

    item: LibraryItem
    output: Path | None
    status: str  # exported | exported-warn | skipped-drm | skipped-exists | failed | dry-run
    detail: str = ""


@dataclass
class ValidationResult:
    """Structural validation of a produced ``.epub`` file (not full EPUBCHECK)."""

    path: Path
    ok: bool
    integrity_ok: bool
    mimetype_first: bool
    mimetype_stored: bool
    mimetype_correct: bool
    reasons: list[str] = field(default_factory=list)
