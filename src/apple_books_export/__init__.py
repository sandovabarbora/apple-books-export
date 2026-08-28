"""Export sideloaded Apple Books EPUBs back out as clean, spec-valid .epub files.

Apple Books stores books you added yourself as *unzipped* ``.epub`` package
directories inside iCloud Drive. This package re-zips those directories into
valid EPUB Open Container Format (OCF) archives so they open in any reader.

See ``README.md`` for the full story and background.
"""

from __future__ import annotations

__all__ = ["__version__"]
__version__ = "0.1.0"
