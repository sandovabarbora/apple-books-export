"""Structural validation of a produced ``.epub``.

This is a fast, dependency-free structural check -- not a full EPUBCHECK. It
confirms the properties this tool is responsible for: the archive is intact and
the ``mimetype`` entry is first, stored uncompressed, and correct. Semantic
validity of the EPUB's own XML/OPF is out of scope.

References:
    - zipfile: https://docs.python.org/3/library/zipfile.html
    - EPUB OCF mimetype rules: https://www.w3.org/TR/epub-33/#sec-zip-container-mime
"""

from __future__ import annotations

import logging
import zipfile
from pathlib import Path

from .config import EPUB_MIMETYPE, MIMETYPE_NAME
from .models import ValidationResult

logger = logging.getLogger(__name__)


def _failure(path: Path, reason: str) -> ValidationResult:
    """Build a fully-failed :class:`ValidationResult` with a single reason."""
    return ValidationResult(
        path=path,
        ok=False,
        integrity_ok=False,
        mimetype_first=False,
        mimetype_stored=False,
        mimetype_correct=False,
        reasons=[reason],
    )


def validate_epub(path: Path) -> ValidationResult:
    """Validate the OCF structure of the ``.epub`` at ``path``.

    Args:
        path: The ``.epub`` file to check.

    Returns:
        A :class:`ValidationResult`; ``ok`` is True only when the archive is
        intact and the ``mimetype`` entry is first, stored, and correct.
    """
    try:
        with zipfile.ZipFile(path) as archive:
            integrity_ok = archive.testzip() is None
            infos = archive.infolist()
            if not infos:
                return _failure(path, "empty archive")

            first = infos[0]
            mimetype_first = first.filename == MIMETYPE_NAME
            mimetype_stored = first.compress_type == zipfile.ZIP_STORED
            try:
                content = archive.read(MIMETYPE_NAME)
            except KeyError:
                content = b""
            mimetype_correct = content == EPUB_MIMETYPE or content.strip() == EPUB_MIMETYPE
    except zipfile.BadZipFile as exc:
        return _failure(path, f"not a valid zip archive: {exc}")
    except OSError as exc:
        return _failure(path, f"cannot read file: {exc}")

    reasons: list[str] = []
    if not integrity_ok:
        reasons.append("zip integrity (CRC) check failed")
    if not mimetype_first:
        reasons.append("'mimetype' is not the first archive entry")
    if not mimetype_stored:
        reasons.append("'mimetype' is compressed (must be stored)")
    if not mimetype_correct:
        reasons.append("'mimetype' content is not 'application/epub+zip'")

    ok = integrity_ok and mimetype_first and mimetype_stored and mimetype_correct
    return ValidationResult(
        path=path,
        ok=ok,
        integrity_ok=integrity_ok,
        mimetype_first=mimetype_first,
        mimetype_stored=mimetype_stored,
        mimetype_correct=mimetype_correct,
        reasons=reasons,
    )
