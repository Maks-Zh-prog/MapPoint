"""Desktop messages share the language setting with the computational library."""
import json
from functools import lru_cache

from MapPointCore.i18n import DEFAULT_LANGUAGE, LANGUAGES, catalog as core_catalog, language, set_language
from .resources import LOCALES


@lru_cache(maxsize=3)
def catalog(code):
    if code == 'ru':
        return {}
    messages = json.loads((LOCALES / (code+'.json')).read_text(encoding='utf-8'))
    return {**core_catalog(code), **messages}


def tr(source, *values):
    message = catalog(language()).get(source, source)
    return message.format(*values) if values else message
