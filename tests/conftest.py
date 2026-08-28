"""Shared pytest fixtures: synthetic Apple Books libraries built in ``tmp_path``.

The fixtures fabricate the real on-disk shapes the tool must handle -- unzipped
``.epub`` package directories (with and without a ``mimetype``), an already
zipped ``.epub`` file, OS junk files, and a ``Books.plist`` index -- so tests
never touch a real Books library.
"""

from __future__ import annotations

import plistlib
import sys
import zipfile
from pathlib import Path

import pytest

# Allow ``import apple_books_export`` without an editable install.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

MIMETYPE = b"application/epub+zip"

_CONTAINER_XML = (
    '<?xml version="1.0"?>\n'
    '<container version="1.0" '
    'xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
    '<rootfiles><rootfile full-path="OEBPS/content.opf" '
    'media-type="application/oebps-package+xml"/></rootfiles></container>'
)


def build_unzipped_epub(root: Path, *, with_mimetype: bool = True, add_junk: bool = False) -> Path:
    """Create an *unzipped* ``.epub`` package directory at ``root``."""
    (root / "META-INF").mkdir(parents=True, exist_ok=True)
    (root / "OEBPS").mkdir(parents=True, exist_ok=True)
    if with_mimetype:
        (root / "mimetype").write_bytes(MIMETYPE)
    (root / "META-INF" / "container.xml").write_text(_CONTAINER_XML)
    (root / "OEBPS" / "content.opf").write_text("<package/>")
    (root / "OEBPS" / "ch1.xhtml").write_text("<html><body>hi</body></html>")
    if add_junk:
        (root / ".DS_Store").write_bytes(b"\x00junk")
        (root / "OEBPS" / "._ch1.xhtml").write_bytes(b"\x00applefork")
    return root


def build_zipped_epub(path: Path) -> Path:
    """Create an already-valid zipped ``.epub`` file at ``path``."""
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(zipfile.ZipInfo("mimetype"), MIMETYPE, compress_type=zipfile.ZIP_STORED)
        archive.writestr("META-INF/container.xml", _CONTAINER_XML)
        archive.writestr("OEBPS/content.opf", "<package/>")
    return path


@pytest.fixture
def unzipped_epub_factory():
    """Return the :func:`build_unzipped_epub` factory."""
    return build_unzipped_epub


@pytest.fixture
def zipped_epub_factory():
    """Return the :func:`build_zipped_epub` factory."""
    return build_zipped_epub


@pytest.fixture
def sample_source(tmp_path: Path) -> Path:
    """A source folder with the four on-disk shapes the tool must handle."""
    src = tmp_path / "Documents"
    src.mkdir()
    build_unzipped_epub(src / "A Little Life.epub", with_mimetype=True, add_junk=True)
    build_unzipped_epub(src / "Weird Book.epub", with_mimetype=False)
    build_zipped_epub(src / "Ready.epub")
    build_unzipped_epub(src / "Bought Book.epub", with_mimetype=True)  # flagged store in plist
    return src


@pytest.fixture
def sample_plist(tmp_path: Path, sample_source: Path) -> Path:
    """A binary ``Books.plist`` describing ``sample_source`` incl. one DRM item."""
    books = [
        {
            "BKDisplayName": "A Little Life",
            "artistName": "Hanya Yanagihara",
            "BKBookType": "epub",
            "isPreview": False,
            "path": str(sample_source / "A Little Life.epub"),
        },
        {
            "itemName": "Weird Book",
            "artistName": "",
            "BKBookType": "epub",
            "path": str(sample_source / "Weird Book.epub"),
        },
        {
            "BKDisplayName": "Bought Book",
            "artistName": "Some Publisher",
            "BKBookType": "epub",
            "storeID": "9998887776",  # store/DRM marker
            "path": str(sample_source / "Bought Book.epub"),
        },
    ]
    out = tmp_path / "Books.plist"
    with out.open("wb") as handle:
        plistlib.dump({"Version": 1, "Books": books}, handle, fmt=plistlib.FMT_BINARY)
    return out
