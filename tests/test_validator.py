"""Tests for the structural EPUB validator."""

from __future__ import annotations

import zipfile

from apple_books_export.validator import validate_epub


def test_valid_epub_passes(tmp_path, zipped_epub_factory):
    epub = zipped_epub_factory(tmp_path / "Ready.epub")
    result = validate_epub(epub)
    assert result.ok
    assert result.reasons == []


def test_compressed_mimetype_fails(tmp_path):
    epub = tmp_path / "bad.epub"
    with zipfile.ZipFile(epub, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("mimetype", b"application/epub+zip")  # compressed -> invalid
        archive.writestr("OEBPS/content.opf", "<package/>")
    result = validate_epub(epub)
    assert not result.ok
    assert not result.mimetype_stored


def test_mimetype_not_first_fails(tmp_path):
    epub = tmp_path / "order.epub"
    with zipfile.ZipFile(epub, "w") as archive:
        archive.writestr("OEBPS/content.opf", "<package/>")  # first, wrong
        archive.writestr(
            zipfile.ZipInfo("mimetype"), b"application/epub+zip", compress_type=zipfile.ZIP_STORED
        )
    result = validate_epub(epub)
    assert not result.ok
    assert not result.mimetype_first


def test_missing_mimetype_fails(tmp_path):
    epub = tmp_path / "nomime.epub"
    with zipfile.ZipFile(epub, "w") as archive:
        archive.writestr("OEBPS/content.opf", "<package/>")
    result = validate_epub(epub)
    assert not result.ok
    assert not result.mimetype_correct


def test_not_a_zip_fails(tmp_path):
    junk = tmp_path / "junk.epub"
    junk.write_bytes(b"this is definitely not a zip file")
    result = validate_epub(junk)
    assert not result.ok
    assert result.reasons
