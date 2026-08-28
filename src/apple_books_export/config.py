"""Default locations and constants.

Centralised so paths and magic strings live in exactly one place. The defaults
target macOS; every path can be overridden from the command line, which also
keeps the module importable (and testable) on Linux/CI.
"""

from __future__ import annotations

from pathlib import Path

#: The ``mimetype`` entry that every EPUB OCF container must contain.
MIMETYPE_NAME = "mimetype"
EPUB_MIMETYPE = b"application/epub+zip"

#: iCloud Drive folder where Apple Books keeps *sideloaded* books on macOS.
DEFAULT_SOURCE = Path.home() / "Library/Mobile Documents/iCloud~com~apple~iBooks/Documents"

#: Known locations of the library index (``Books.plist``); varies by macOS
#: version, so we probe several and use the first that exists.
PLIST_CANDIDATES: tuple[Path, ...] = (
    Path.home()
    / "Library/Containers/com.apple.BKAgentService/Data/Documents/iBooks/Books/Books.plist",
    Path.home() / "Library/Containers/com.apple.iBooksX/Data/Documents/BKLibrary/Books.plist",
    DEFAULT_SOURCE.parent / "Books.plist",
)

#: Junk files that must never end up inside an exported EPUB.
JUNK_NAMES = frozenset({".DS_Store"})
JUNK_PREFIXES = ("._",)  # AppleDouble resource-fork sidecars

#: Presence of any of these ``Books.plist`` keys flags a store purchase, which
#: is typically FairPlay-DRM wrapped and cannot be exported to a usable file.
STORE_MARKER_KEYS = frozenset(
    {
        "storeID",
        "store-id",
        "adamId",
        "adam-id",
        "itemId",
        "purchaseDate",
        "drmVersionNumber",
        "protectedType",
        "appleId",
        "com.apple.iTunesStore.downloadInfo",
    }
)
