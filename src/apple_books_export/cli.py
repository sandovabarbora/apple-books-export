"""Command-line entry point: wire parsing, locating, packaging and validation.

This module is deliberately thin -- it orchestrates the other modules and owns
argument parsing, logging setup and the human-readable summary. All real work
lives in :mod:`plist_reader`, :mod:`locator`, :mod:`packager` and
:mod:`validator`.
"""

from __future__ import annotations

import argparse
import logging
from collections import Counter
from pathlib import Path

from . import __version__, config
from .locator import scan_library
from .models import ExportResult, ItemKind, LibraryItem
from .naming import output_name
from .packager import copy_epub_file, repackage_package
from .plist_reader import find_plist, read_books_plist
from .validator import validate_epub

logger = logging.getLogger("apple_books_export")


def build_parser() -> argparse.ArgumentParser:
    """Construct the argument parser for the ``apple-books-export`` command."""
    parser = argparse.ArgumentParser(
        prog="apple-books-export",
        description=(
            "Export sideloaded Apple Books EPUBs back out as clean, spec-valid .epub files."
        ),
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=None,
        help="Folder holding Apple Books' .epub items (default: the macOS iCloud Books folder).",
    )
    parser.add_argument(
        "--plist",
        type=Path,
        default=None,
        help="Path to Books.plist for nicer names and DRM detection "
        "(default: auto-detect; optional).",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path.cwd() / "exported",
        help="Destination folder for exported .epub files (default: ./exported).",
    )
    parser.add_argument(
        "--naming",
        choices=["original", "title-author"],
        default="original",
        help="Output filename scheme (default: original on-disk name).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List what would be exported without writing anything.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite files that already exist in the output folder.",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable debug logging.",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Only log warnings and errors.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _configure_logging(*, verbose: bool, quiet: bool) -> None:
    """Set the root logging level from the verbosity flags."""
    level = logging.DEBUG if verbose else logging.WARNING if quiet else logging.INFO
    logging.basicConfig(level=level, format="%(levelname)s  %(message)s")


def _load_entries(plist_arg: Path | None) -> list:
    """Load plist entries, degrading gracefully to filenames-only on failure."""
    plist = plist_arg or find_plist(config.PLIST_CANDIDATES)
    if plist is None:
        logger.warning(
            "No Books.plist found; continuing with filenames only "
            "(nicer names and DRM detection unavailable)."
        )
        return []
    try:
        return read_books_plist(plist)
    except (OSError, ValueError) as exc:
        logger.warning("Could not read %s (%s); continuing with filenames only.", plist, exc)
        return []


def export_item(
    item: LibraryItem,
    out_dir: Path,
    scheme: str,
    *,
    overwrite: bool,
    dry_run: bool,
) -> ExportResult:
    """Export one library item, returning a structured :class:`ExportResult`."""
    if item.is_store:
        return ExportResult(item, None, "skipped-drm", "store purchase (likely FairPlay DRM)")
    if item.kind is ItemKind.MISSING:
        return ExportResult(item, None, "failed", "item is neither a file nor a directory")

    out_path = out_dir / output_name(item, scheme)
    if out_path.exists() and not overwrite:
        return ExportResult(item, out_path, "skipped-exists", "destination already exists")
    if dry_run:
        return ExportResult(item, out_path, "dry-run", f"would write {out_path.name}")

    try:
        if item.kind is ItemKind.PACKAGE:
            repackage_package(item.path, out_path)
        else:
            copy_epub_file(item.path, out_path)
    except OSError as exc:
        return ExportResult(item, None, "failed", str(exc))

    result = validate_epub(out_path)
    status = "exported" if result.ok else "exported-warn"
    detail = "" if result.ok else "; ".join(result.reasons)
    return ExportResult(item, out_path, status, detail)


def _report(results: list[ExportResult], out_dir: Path, *, dry_run: bool) -> None:
    """Log per-item notes and a final summary."""
    for res in results:
        if res.status in {"skipped-drm", "exported-warn", "failed"}:
            level = logging.ERROR if res.status == "failed" else logging.WARNING
            logger.log(level, "%-14s %s (%s)", res.status, res.item.display_title, res.detail)
        else:
            logger.info("%-14s %s", res.status, res.item.display_title)

    counts = Counter(res.status for res in results)
    summary = ", ".join(f"{key}: {value}" for key, value in sorted(counts.items()))
    logger.info("Summary -> %s", summary)

    if dry_run:
        exported = counts.get("dry-run", 0)
        verb = "Would export"
    else:
        exported = counts.get("exported", 0) + counts.get("exported-warn", 0)
        verb = "Exported"
    logger.info("%s %d book(s) into %s", verb, exported, out_dir)


def run(args: argparse.Namespace) -> int:
    """Execute the export pipeline. Returns a process exit code."""
    source: Path = args.source or config.DEFAULT_SOURCE
    if not source.is_dir():
        logger.error(
            "Source folder not found: %s\n"
            "Point --source at your Apple Books folder "
            "(e.g. ~/Library/Mobile Documents/iCloud~com~apple~iBooks/Documents).",
            source,
        )
        return 2

    entries = _load_entries(args.plist)
    items = scan_library(source, entries)
    if not items:
        logger.warning("No .epub items found in %s", source)
        return 1

    results = [
        export_item(item, args.output, args.naming, overwrite=args.overwrite, dry_run=args.dry_run)
        for item in items
    ]
    _report(results, args.output, dry_run=args.dry_run)
    failed = sum(1 for res in results if res.status == "failed")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    """Parse ``argv`` and run. Returns a process exit code (never raises)."""
    args = build_parser().parse_args(argv)
    _configure_logging(verbose=args.verbose, quiet=args.quiet)
    try:
        return run(args)
    except KeyboardInterrupt:
        logger.error("Interrupted.")
        return 130
    except Exception as exc:  # noqa: BLE001 - top-level guard: report, don't traceback
        logger.error("Unexpected error: %s", exc)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
