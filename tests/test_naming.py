"""Tests for output filename derivation and sanitisation."""

from __future__ import annotations

from pathlib import Path

import pytest

from apple_books_export.models import BookEntry, ItemKind, LibraryItem
from apple_books_export.naming import output_name, sanitize_filename


def _item(path_name: str, title: str = "", author: str = "") -> LibraryItem:
    entry = (
        BookEntry(
            title=title,
            author=author,
            path=None,
            book_type="epub",
            is_store=False,
            is_preview=False,
        )
        if title or author
        else None
    )
    return LibraryItem(path=Path("/src") / path_name, kind=ItemKind.PACKAGE, entry=entry)


def test_sanitize_removes_illegal_characters():
    assert sanitize_filename('a/b:c*?"<>|d') == "abcd"


def test_sanitize_collapses_whitespace_and_trailing_dots():
    assert sanitize_filename("  The   Title . ") == "The Title"


def test_sanitize_empty_becomes_untitled():
    assert sanitize_filename("///") == "untitled"


def test_sanitize_preserves_diacritics():
    assert sanitize_filename("Ekonomie dobra a zla") == "Ekonomie dobra a zla"


def test_sanitize_truncates_on_utf8_boundary():
    result = sanitize_filename("á" * 500, max_bytes=10)
    assert len(result.encode("utf-8")) <= 10
    assert result  # still non-empty and decodable


def test_output_name_original_scheme():
    item = _item("Drive.epub", title="Drive", author="Daniel H. Pink")
    assert output_name(item, "original") == "Drive.epub"


def test_output_name_title_author_scheme():
    item = _item("Drive.epub", title="Drive", author="Daniel H. Pink")
    assert output_name(item, "title-author") == "Drive - Daniel H. Pink.epub"


def test_output_name_title_only_when_author_missing():
    item = _item("Weird Book.epub", title="Weird Book", author="")
    assert output_name(item, "title-author") == "Weird Book.epub"


def test_output_name_falls_back_to_stem_without_metadata():
    item = _item("Some File.epub")
    assert output_name(item, "title-author") == "Some File.epub"


def test_output_name_unknown_scheme_raises():
    with pytest.raises(ValueError, match="Unknown naming scheme"):
        output_name(_item("x.epub"), "nonsense")
