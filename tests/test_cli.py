"""End-to-end tests driving the CLI ``main`` over a synthetic library."""

from __future__ import annotations

from pathlib import Path

from apple_books_export.cli import main
from apple_books_export.validator import validate_epub


def _run(source: Path, out: Path, *extra: str) -> int:
    return main(["--source", str(source), "--output", str(out), *extra])


def test_export_happy_path_with_plist(sample_source, sample_plist, tmp_path):
    out = tmp_path / "exported"
    code = _run(sample_source, out, "--plist", str(sample_plist))

    assert code == 0
    produced = {path.name for path in out.glob("*.epub")}
    assert "A Little Life.epub" in produced
    assert "Weird Book.epub" in produced
    assert "Ready.epub" in produced
    # DRM/store item is skipped, never written.
    assert "Bought Book.epub" not in produced


def test_exported_file_is_valid_epub(sample_source, sample_plist, tmp_path):
    out = tmp_path / "exported"
    _run(sample_source, out, "--plist", str(sample_plist))
    assert validate_epub(out / "A Little Life.epub").ok


def test_dry_run_writes_nothing(sample_source, sample_plist, tmp_path):
    out = tmp_path / "exported"
    code = _run(sample_source, out, "--plist", str(sample_plist), "--dry-run")
    assert code == 0
    assert not out.exists() or not list(out.glob("*.epub"))


def test_title_author_naming(sample_source, sample_plist, tmp_path):
    out = tmp_path / "exported"
    _run(sample_source, out, "--plist", str(sample_plist), "--naming", "title-author")
    produced = {path.name for path in out.glob("*.epub")}
    assert "A Little Life - Hanya Yanagihara.epub" in produced


def test_without_plist_cannot_detect_drm(sample_source, tmp_path):
    out = tmp_path / "exported"
    # Force filenames-only mode by pointing --plist at a nonexistent file.
    code = _run(sample_source, out, "--plist", str(tmp_path / "nope.plist"))
    assert code == 0
    produced = {path.name for path in out.glob("*.epub")}
    # No metadata -> the store item cannot be identified and is exported too.
    assert "Bought Book.epub" in produced


def test_existing_files_are_not_overwritten_by_default(sample_source, sample_plist, tmp_path):
    out = tmp_path / "exported"
    _run(sample_source, out, "--plist", str(sample_plist))
    target = out / "Ready.epub"
    target.write_bytes(b"SENTINEL")  # pretend the user edited it

    code = _run(sample_source, out, "--plist", str(sample_plist))
    assert code == 0
    assert target.read_bytes() == b"SENTINEL"  # left untouched


def test_overwrite_flag_replaces_files(sample_source, sample_plist, tmp_path):
    out = tmp_path / "exported"
    _run(sample_source, out, "--plist", str(sample_plist))
    target = out / "Ready.epub"
    target.write_bytes(b"SENTINEL")

    code = _run(sample_source, out, "--plist", str(sample_plist), "--overwrite")
    assert code == 0
    assert target.read_bytes() != b"SENTINEL"


def test_missing_source_returns_error_code(tmp_path):
    code = main(["--source", str(tmp_path / "does-not-exist"), "--output", str(tmp_path / "out")])
    assert code == 2
