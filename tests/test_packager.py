"""Tests for the EPUB (re)packaging logic -- the heart of the tool."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from apple_books_export.packager import copy_epub_file, repackage_package


def _names(archive_path: Path) -> list[str]:
    with zipfile.ZipFile(archive_path) as archive:
        return [info.filename for info in archive.infolist()]


def test_repackage_puts_mimetype_first_and_stored(tmp_path, unzipped_epub_factory):
    src = unzipped_epub_factory(tmp_path / "Book.epub", with_mimetype=True, add_junk=True)
    out = repackage_package(src, tmp_path / "out" / "Book.epub")

    with zipfile.ZipFile(out) as archive:
        first = archive.infolist()[0]
        assert first.filename == "mimetype"
        assert first.compress_type == zipfile.ZIP_STORED
        assert archive.read("mimetype") == b"application/epub+zip"
        assert archive.testzip() is None  # CRCs intact


def test_repackage_excludes_os_junk(tmp_path, unzipped_epub_factory):
    src = unzipped_epub_factory(tmp_path / "Book.epub", with_mimetype=True, add_junk=True)
    out = repackage_package(src, tmp_path / "Book.epub.out")

    names = _names(out)
    assert ".DS_Store" not in names
    assert not any(Path(name).name.startswith("._") for name in names)


def test_repackage_is_deterministic(tmp_path, unzipped_epub_factory):
    src = unzipped_epub_factory(tmp_path / "Book.epub")
    first = _names(repackage_package(src, tmp_path / "a.epub"))
    second = _names(repackage_package(src, tmp_path / "b.epub"))
    assert first == second


def test_repackage_without_mimetype_still_builds_valid_zip(tmp_path, unzipped_epub_factory):
    src = unzipped_epub_factory(tmp_path / "Weird.epub", with_mimetype=False)
    out = repackage_package(src, tmp_path / "Weird.epub.out")

    with zipfile.ZipFile(out) as archive:
        assert archive.testzip() is None
        assert "mimetype" not in archive.namelist()


def test_repackage_leaves_no_part_file(tmp_path, unzipped_epub_factory):
    src = unzipped_epub_factory(tmp_path / "Book.epub")
    out = repackage_package(src, tmp_path / "out" / "Book.epub")
    assert out.exists()
    assert not out.with_name(out.name + ".part").exists()


def test_repackage_rejects_non_directory(tmp_path):
    bogus = tmp_path / "not-a-dir.epub"
    bogus.write_text("x")
    with pytest.raises(NotADirectoryError):
        repackage_package(bogus, tmp_path / "out.epub")


def test_copy_epub_file_roundtrip(tmp_path, zipped_epub_factory):
    src = zipped_epub_factory(tmp_path / "Ready.epub")
    out = copy_epub_file(src, tmp_path / "out" / "Ready.epub")
    assert out.read_bytes() == src.read_bytes()
