"""Turn Apple's on-disk book representations into portable ``.epub`` files.

Two cases:

* **Package directory** (Apple's usual form): an *unzipped* ``.epub`` folder.
  It is re-zipped into a spec-valid EPUB. The EPUB Open Container Format
  requires the ``mimetype`` entry to be **first** in the archive and stored
  **uncompressed**, with no extra field -- otherwise strict readers reject it.
* **Plain file**: an already-zipped ``.epub`` is copied verbatim.

Implemented with the standard-library :mod:`zipfile` (no shelling out to the
``zip`` binary) so it is cross-platform and unit-testable.

References:
    - EPUB 3.3 OCF, ZIP container / mimetype rules:
      https://www.w3.org/TR/epub-33/#sec-zip-container-mime
    - zipfile: https://docs.python.org/3/library/zipfile.html
"""

from __future__ import annotations

import logging
import shutil
import zipfile
from collections.abc import Iterator
from pathlib import Path

from .config import JUNK_NAMES, JUNK_PREFIXES, MIMETYPE_NAME

logger = logging.getLogger(__name__)


def _is_junk(name: str) -> bool:
    """True for OS sidecar files that should never be inside an EPUB."""
    return name in JUNK_NAMES or name.startswith(JUNK_PREFIXES)


def _iter_payload_files(src_dir: Path) -> Iterator[tuple[Path, str]]:
    """Yield ``(absolute_path, arcname)`` for every packable file, sorted.

    Excludes the top-level ``mimetype`` (added separately, first) and OS junk.
    Sorting makes the archive layout deterministic and reproducible.
    """
    for path in sorted(src_dir.rglob("*")):
        if not path.is_file():
            continue
        if path.name == MIMETYPE_NAME and path.parent == src_dir:
            continue
        if _is_junk(path.name):
            continue
        yield path, path.relative_to(src_dir).as_posix()


def repackage_package(src_dir: Path, out_path: Path) -> Path:
    """Zip an unzipped ``.epub`` *package directory* into a valid EPUB.

    Writes to a temporary ``*.part`` file first and atomically renames it into
    place, so an interrupted run never leaves a truncated ``.epub`` behind.

    Args:
        src_dir: The unzipped ``.epub`` directory to package.
        out_path: Destination ``.epub`` file (parents are created).

    Returns:
        ``out_path``.

    Raises:
        NotADirectoryError: If ``src_dir`` is not a directory.
        OSError: On any I/O failure while writing the archive.
    """
    if not src_dir.is_dir():
        raise NotADirectoryError(f"Not a package directory: {src_dir}")

    mimetype = src_dir / MIMETYPE_NAME
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_name(out_path.name + ".part")

    try:
        with zipfile.ZipFile(tmp_path, "w") as archive:
            if mimetype.is_file():
                # First entry, stored uncompressed, plain ZipInfo (no extra field).
                info = zipfile.ZipInfo(MIMETYPE_NAME)
                archive.writestr(info, mimetype.read_bytes(), compress_type=zipfile.ZIP_STORED)
            else:
                logger.warning(
                    "No 'mimetype' in %s; output will be a zip but not a strict EPUB",
                    src_dir,
                )
            for abs_path, arcname in _iter_payload_files(src_dir):
                archive.write(abs_path, arcname=arcname, compress_type=zipfile.ZIP_DEFLATED)
        tmp_path.replace(out_path)
    except OSError:
        tmp_path.unlink(missing_ok=True)
        raise

    logger.debug("Repackaged %s -> %s", src_dir.name, out_path)
    return out_path


def copy_epub_file(src_file: Path, out_path: Path) -> Path:
    """Copy an already-zipped ``.epub`` file to ``out_path`` (metadata preserved)."""
    if not src_file.is_file():
        raise FileNotFoundError(f"Not a file: {src_file}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_file, out_path)
    logger.debug("Copied %s -> %s", src_file.name, out_path)
    return out_path
