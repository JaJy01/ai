"""Pulizia dei valori inviati dal modello (tag <value#...> del client)."""

import re

WRAPPER = re.compile(r"</?[A-Za-z][\w.-]*#[^<>\n]*>?")


def strip_tags(value):
    """Rimuove i tag segnaposto del client, come <value#abc>...</value#abc>."""
    if not isinstance(value, str):
        return value
    return WRAPPER.sub("", value).strip()


def normalize_choice(value, allowed):
    """Valore tra quelli ammessi, anche con tag, spazi o maiuscole."""
    text = strip_tags(value)
    if not isinstance(text, str):
        return None
    lowered = re.sub(r"\s+", " ", text.strip().lower())
    if lowered in allowed:
        return lowered
    words = re.split(r"[\s,;:()\"'`]+", lowered)
    for token in reversed(words):
        candidate = token.strip(".")
        if candidate in allowed:
            return candidate
    return None


def clean_args(value):
    """Pulizia ricorsiva di stringhe, liste e dizionari."""
    if isinstance(value, str):
        return strip_tags(value)
    if isinstance(value, list):
        return [clean_args(item) for item in value]
    if isinstance(value, dict):
        return {key: clean_args(item) for key, item in value.items()}
    return value
