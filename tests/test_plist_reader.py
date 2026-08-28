"""Tests for parsing ``Books.plist``."""

from __future__ import annotations

import plistlib

import pytest

from apple_books_export.config import PLIST_CANDIDATES
from apple_books_export.plist_reader import find_plist, read_books_plist


def test_find_plist_returns_first_existing(tmp_path, sample_plist):
    missing = tmp_path / "nope.plist"
    assert find_plist([missing, sample_plist]) == sample_plist


def test_find_plist_none_when_absent(tmp_path):
    assert find_plist([tmp_path / "a.plist", tmp_path / "b.plist"]) is None


def test_default_candidates_are_paths():
    assert PLIST_CANDIDATES  # non-empty, used as the auto-detect list


def test_read_parses_entries(sample_plist):
    entries = read_books_plist(sample_plist)
    assert len(entries) == 3

    by_title = {entry.title: entry for entry in entries}
    assert by_title["A Little Life"].author == "Hanya Yanagihara"
    assert by_title["A Little Life"].book_type == "epub"
    assert by_title["A Little Life"].path is not None
    assert by_title["A Little Life"].is_store is False


def test_read_flags_store_item(sample_plist):
    entries = read_books_plist(sample_plist)
    bought = next(entry for entry in entries if entry.title == "Bought Book")
    assert bought.is_store is True


def test_read_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_books_plist(tmp_path / "does-not-exist.plist")


def test_read_invalid_plist_raises_value_error(tmp_path):
    bogus = tmp_path / "Books.plist"
    bogus.write_bytes(b"not a plist at all")
    with pytest.raises(ValueError, match="not a valid property list"):
        read_books_plist(bogus)


def test_read_plist_without_books_array_raises(tmp_path):
    path = tmp_path / "Books.plist"
    with path.open("wb") as handle:
        plistlib.dump({"Version": 1}, handle, fmt=plistlib.FMT_BINARY)
    with pytest.raises(ValueError, match="Books"):
        read_books_plist(path)
