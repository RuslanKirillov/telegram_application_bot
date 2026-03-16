import json
import os
from typing import Optional

LANGUAGE_DIR = "language"
USER_LANG_FILE = "user_languages.json"

_cache: dict = {}


def load_language(lang: str) -> dict:
    if lang not in _cache:
        path = os.path.join(LANGUAGE_DIR, f"{lang}.json")
        if not os.path.exists(path):
            path = os.path.join(LANGUAGE_DIR, "ru.json")
        with open(path, "r", encoding="utf-8") as f:
            _cache[lang] = json.load(f)
    return _cache[lang]


def t(key: str, lang: str = "ru", **kwargs) -> str:
    strings = load_language(lang)
    text = strings.get(key, key)
    return text.format(**kwargs) if kwargs else text


def get_user_lang(user_id: int) -> Optional[str]:
    if not os.path.exists(USER_LANG_FILE):
        return None
    with open(USER_LANG_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get(str(user_id))


def set_user_lang(user_id: int, lang: str):
    data = {}
    if os.path.exists(USER_LANG_FILE):
        with open(USER_LANG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    data[str(user_id)] = lang
    with open(USER_LANG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
