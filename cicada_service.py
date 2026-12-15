"""Cicada music app client used by the cicada tool.

Talks to the assistant bridge inside the Cicada Android app (Settings > App >
Assistant). Every call carries the token the app shows.
"""

import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ACTIONS = (
    "status", "search", "play", "playlists", "playlist",
    "pause", "resume", "next", "previous",
)


WRAPPER = re.compile(r"</?[A-Za-z][\w.-]*#[^>]*>")


def clean_text(value):
    """Drop client placeholders such as <value#abc> around a text value."""
    return WRAPPER.sub("", value).strip()


def normalize_action(value):
    """Return a valid action even if the model adds spaces, new lines or noise."""
    if not isinstance(value, str):
        return None
    text = value.strip().lower()
    if text in ACTIONS:
        return text
    text = re.sub(r"<[^>]*>", " ", text)
    for token in reversed(text.split()):
        token = re.sub(r"[^a-z]", "", token)
        if token in ACTIONS:
            return token
    return None


def saved_playlist(query, playlists):
    """Return the saved playlist name that matches a spoken query."""
    if not isinstance(query, str):
        return None
    wanted = clean_text(query).casefold()
    if not wanted:
        return None
    for name in playlists or ():
        if isinstance(name, str) and name.strip().casefold() == wanted:
            return name.strip()
    return None


def list_playlists(base_url, token):
    """Read the user's playlists from the Cicada app."""
    payload = call(base_url, token, "GET", "/playlists", timeout=30)
    items = payload.get("playlists") if isinstance(payload, dict) else None
    result = []
    for item in items or []:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            continue
        result.append({
            "id": str(item.get("id") or ""),
            "name": name.strip(),
            "owner": str(item.get("owner") or ""),
        })
    return result


def request(base_url, token, arguments, playlists=()):
    action = normalize_action(arguments.get("action"))
    if action is None and any(
        isinstance(arguments.get(key), str) and arguments.get(key).strip()
        for key in ("playlist", "query", "uri")
    ):
        action = "play"
    if action == "status":
        return call(base_url, token, "GET", "/status")
    if action == "playlists":
        return call(base_url, token, "GET", "/playlists")
    if action == "search":
        query = arguments.get("query")
        if not isinstance(query, str) or not clean_text(query):
            raise ValueError("Scrivi cosa cercare.")
        params = {"q": clean_text(query)[:200]}
        limit = arguments.get("limit")
        if isinstance(limit, int) and not isinstance(limit, bool) and 1 <= limit <= 30:
            params["limit"] = limit
        return call(base_url, token, "GET", "/search?" + urlencode(params))
    if action == "playlist":
        name = arguments.get("playlist") or arguments.get("id") or arguments.get("name")
        if not isinstance(name, str) or not clean_text(name):
            raise ValueError("Indica la playlist da leggere.")
        return call(
            base_url, token, "GET",
            "/playlist?" + urlencode({"id": clean_text(name)[:200]}),
        )
    if action == "play":
        payload = {}
        for key in ("playlist", "uri"):
            value = arguments.get(key)
            if isinstance(value, str) and clean_text(value):
                payload[key] = clean_text(value)[:200]
        query = arguments.get("query")
        if isinstance(query, str) and clean_text(query):
            match = saved_playlist(query, playlists)
            if match:
                payload["playlist"] = match[:200]
            else:
                payload["query"] = clean_text(query)[:200]
        index = arguments.get("index")
        if isinstance(index, int) and not isinstance(index, bool):
            payload["index"] = index
        if not payload:
            raise ValueError("Indica una playlist, un brano da cercare o un uri.")
        return call(base_url, token, "POST", "/play", payload)
    if action in ("pause", "resume", "next", "previous"):
        return call(base_url, token, "POST", "/" + action, {})
    raise ValueError(
        "Azione Cicada non valida: usa una tra " + ", ".join(ACTIONS) + "."
    )


def call(base_url, token, method, path, payload=None, timeout=35):
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = Request(
        base_url.rstrip("/") + path, data=data, headers=headers, method=method
    )
    try:
        with urlopen(req, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8") or "{}")
    except HTTPError as error:
        message = None
        try:
            body = json.loads(error.read().decode("utf-8"))
            if isinstance(body, dict):
                message = body.get("error")
        except (OSError, ValueError):
            message = None
        raise ValueError(message or f"Cicada ha risposto {error.code}.") from error
    except (URLError, OSError, TimeoutError, json.JSONDecodeError) as error:
        raise ValueError(
            "Cicada non raggiungibile: apri l'app sul telefono e controlla "
            "indirizzo e token."
        ) from error
    if isinstance(result, dict) and result.get("ok") is False:
        raise ValueError(result.get("error") or "Cicada ha rifiutato la richiesta.")
    return result
