"""Resolve bundled files relative to the installed code, even when started elsewhere."""
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent
LOCALES = PACKAGE / "MapPointLocales"
DOCS = PACKAGE.parent / "MapPointDocs"
NOTICES = PACKAGE.parent / "THIRD_PARTY_NOTICES.md"
