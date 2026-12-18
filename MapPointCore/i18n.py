"""Small UTF-8 message catalogs. Russian source strings are the fallback."""
import json
from pathlib import Path
from functools import lru_cache

LOCALES = Path(__file__).resolve().with_name('MapPointLocales')
LANGUAGES = {'en': 'English', 'ru': 'RU', 'de': 'Deutsch'}
DEFAULT_LANGUAGE = 'en'
_language = DEFAULT_LANGUAGE


@lru_cache(maxsize=3)
def catalog(code):
    if code == 'ru':
        return {}
    path = LOCALES / (code+'.json')
    return json.loads(path.read_text(encoding='utf-8'))


def language():
    return _language


def set_language(code):
    global _language
    _language = code if code in LANGUAGES else DEFAULT_LANGUAGE


def tr(source, *values):
    message = catalog(_language).get(source, source)
    return message.format(*values) if values else message
