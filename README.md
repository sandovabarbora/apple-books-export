# apple-books-export

Export your **sideloaded** Apple Books EPUBs back out of macOS as clean,
spec-valid `.epub` files — in one batch, with correct names, DRM items skipped.

[![CI](https://github.com/YOUR_USERNAME/apple-books-export/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_USERNAME/apple-books-export/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

## The problem

Books you add to Apple Books yourself (drag an EPUB/PDF in, or sync them from an
iPad via iCloud) are **not** stored as `.epub` files. Apple keeps each one as an
**unzipped `.epub` package directory** inside iCloud Drive:

```
~/Library/Mobile Documents/iCloud~com~apple~iBooks/Documents/
├── Drive.epub/                 ← a *directory*, not a file
│   ├── mimetype
│   ├── META-INF/container.xml
│   └── OEBPS/…
└── East of Eden.epub/          ← same
```

So the obvious `cp *.epub ~/Downloads/` fails with `is a directory (not
copied)`, and a naive `zip -r` produces an archive most e-readers reject —
because the EPUB Open Container Format (OCF) requires the `mimetype` entry to be
**the first entry in the ZIP** and **stored uncompressed**. This tool does the
re-zipping correctly.

## What it does

- **Repackages** each unzipped `.epub` directory into a valid EPUB (mimetype
  first, stored; OS junk like `.DS_Store` / `._*` stripped; deterministic layout).
- **Copies** any book that is already a real `.epub` file, untouched.
- **Reads `Books.plist`** (optional) to name outputs from the real title/author
  and to **detect and skip store purchases**, which are FairPlay-DRM wrapped and
  cannot be exported to a usable file.
- **Validates** every file it writes (zip integrity + OCF `mimetype` checks).
- Standard-library only. No third-party runtime dependencies. Runs on macOS and
  Linux; fully unit-tested.

## Install

```bash
# from a clone
git clone https://github.com/YOUR_USERNAME/apple-books-export.git
cd apple-books-export
pip install .            # or: pip install -e .[dev] for development

# or run without installing
python -m apple_books_export --help
```

## Usage

```bash
# Default: read the macOS Books folder, write ./exported
apple-books-export

# See what would happen, change nothing
apple-books-export --dry-run

# Send them straight to Downloads, named "Title - Author.epub"
apple-books-export --output ~/Downloads/knihy --naming title-author

# Point at an explicit source and library index
apple-books-export \
  --source "$HOME/Library/Mobile Documents/iCloud~com~apple~iBooks/Documents" \
  --plist  "path/to/Books.plist"
```

Key options:

| Option | Purpose |
| --- | --- |
| `--source DIR` | Folder holding the `.epub` items (default: macOS iCloud Books folder). |
| `--output DIR` | Destination for exported files (default: `./exported`). |
| `--plist FILE` | `Books.plist` for names + DRM detection (default: auto-detect; optional). |
| `--naming {original,title-author}` | Output filename scheme (default: `original`). |
| `--dry-run` | List actions, write nothing. |
| `--overwrite` | Replace files already present in the output folder. |
| `-v` / `-q` | More / less logging. |

Exit codes: `0` success, `1` at least one item failed (or nothing found),
`2` the source folder does not exist.

> **iCloud note.** If “Optimize Mac Storage” has evicted some books, they live
> only in iCloud until first read. Reading them (which this tool does) pulls them
> down on demand — that needs a network connection and can take a moment. To
> pre-fetch, open the folder in Finder, select all, right-click → **Download Now**.

## How it works

```mermaid
flowchart LR
    A[Books.plist<br/>optional] --> B[plist_reader]
    C[Source folder<br/>*.epub] --> D[locator]
    B -- titles, authors, DRM flags --> D
    D -- LibraryItems --> E{kind?}
    E -- package dir --> F[packager: re-zip<br/>mimetype first + stored]
    E -- real file --> G[packager: copy]
    F --> H[validator]
    G --> H
    H --> I[(exported/*.epub)]
```

Each stage is a small, independently testable module under
[`src/apple_books_export/`](src/apple_books_export): `plist_reader`, `locator`,
`packager`, `validator`, `naming`, and a thin `cli` that wires them together.

## DRM / FairPlay caveat

Only books you **sideloaded** can be exported. Titles bought or downloaded from
the Apple Book Store are wrapped in FairPlay DRM; the tool detects them via
`Books.plist` markers and **skips** them. There is no supported way to strip that
DRM, and this project does not attempt to.

## Development

```bash
pip install -e .[dev]
ruff check . && ruff format --check .
pytest
```

The test suite fabricates synthetic Books libraries in `tmp_path` (unzipped
packages with/without `mimetype`, a zipped file, OS junk, and a binary
`Books.plist`), so it never touches a real library and runs anywhere.

## References

- EPUB 3.3 OCF — ZIP container & `mimetype` rules:
  <https://www.w3.org/TR/epub-33/#sec-zip-container-mime>
- Python `zipfile`: <https://docs.python.org/3/library/zipfile.html>
- Python `plistlib`: <https://docs.python.org/3/library/plistlib.html>

## License

MIT — see [LICENSE](LICENSE).
