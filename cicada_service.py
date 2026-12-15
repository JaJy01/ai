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
    "pause", "resume", "next", "previous", "shuffle", "repeat",
    "like", "add", "history", "stats", "sleep",
)
REPEATS = ("off", "all", "one")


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


def match_alias(query, aliases):
    """Saved keyword ("gym") that stands for a playlist name, or None."""
    if not isinstance(query, str):
        return None
    wanted = clean_text(query).casefold()
    if not wanted:
        return None
    for alias, target in (aliases or {}).items():
        if isinstance(alias, str) and isinstance(target, str) and alias.strip().casefold() == wanted:
            return clean_text(target) or None
    return None


def parse_int(value):
    """Whole number from a number or a spoken text ("30 minuti", "un'ora", "mezz'ora")."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if not isinstance(value, str):
        return None
    text = clean_text(value).casefold()
    if "mezz" in text:
        return 30
    match = re.search(r"-?\d+", text)
    if match:
        number = int(match.group())
        if any(unit in text for unit in ("ora", "ore", "hour")):
            number *= 60
        return number
    if any(unit in text for unit in ("ora", "ore", "hour")):
        return 60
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


def parse_flag(value):
    """True or False from a real boolean or a spoken word; None when unclear."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        word = clean_text(value).casefold()
        if word in ("on", "true", "si", "sì", "yes", "1", "attiva", "attivo"):
            return True
        if word in ("off", "false", "no", "0", "disattiva", "spento"):
            return False
    return None


def parse_repeat(value):
    """One of off, all, one from a value or a spoken word; None when unclear."""
    if isinstance(value, bool):
        return "all" if value else "off"
    if not isinstance(value, str):
        return None
    word = clean_text(value).casefold()
    if word in ("off", "no", "none", "0"):
        return "off"
    if word in ("all", "playlist", "context", "tutto", "tutti", "1"):
        return "all"
    if word in ("one", "track", "song", "brano", "canzone", "2"):
        return "one"
    if word in REPEATS:
        return word
    return None


def playlist_mode(playlists, modes, name):
    """Saved shuffle and repeat for a playlist name (case-insensitive)."""
    wanted = clean_text(name).casefold()
    for item in playlists or ():
        if isinstance(item, str) and item.casefold() == wanted:
            saved = (modes or {}).get(item)
            if isinstance(saved, dict):
                return saved
    return {}


def request(base_url, token, arguments, playlists=(), playlist_modes=None, aliases=None):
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
            match = match_alias(query, aliases) or saved_playlist(query, playlists)
            if match:
                payload["playlist"] = match[:200]
            else:
                payload["query"] = clean_text(query)[:200]
        index = arguments.get("index")
        if isinstance(index, int) and not isinstance(index, bool):
            payload["index"] = index
        if not payload:
            raise ValueError("Indica una playlist, un brano da cercare o un uri.")
        saved = playlist_mode(playlists, playlist_modes, payload.get("playlist", ""))
        shuffle = parse_flag(arguments.get("shuffle"))
        if shuffle is None and isinstance(saved.get("shuffle"), bool):
            shuffle = saved["shuffle"]
        if shuffle is not None:
            payload["shuffle"] = shuffle
        repeat = parse_repeat(arguments.get("repeat"))
        if repeat is None and saved.get("repeat") in REPEATS:
            repeat = saved["repeat"]
        if repeat is not None:
            payload["repeat"] = repeat
        return call(base_url, token, "POST", "/play", payload)
    if action == "shuffle":
        on = parse_flag(
            arguments.get("shuffle", arguments.get("value", arguments.get("on")))
        )
        if on is None:
            raise ValueError("Di' se attivare (on) o spegnere (off) lo shuffle.")
        return call(base_url, token, "POST", "/shuffle", {"on": on})
    if action == "repeat":
        mode = parse_repeat(
            arguments.get("repeat", arguments.get("mode", arguments.get("value")))
        )
        if mode is None:
            raise ValueError("Scegli la ripetizione: off, all o one.")
        return call(base_url, token, "POST", "/repeat", {"mode": mode})
    if action == "like":
        payload = {}
        on = parse_flag(arguments.get("on", arguments.get("like", arguments.get("value"))))
        if on is not None:
            payload["on"] = on
        uri = arguments.get("uri")
        if isinstance(uri, str) and clean_text(uri):
            payload["uri"] = clean_text(uri)[:200]
        return call(base_url, token, "POST", "/like", payload)
    if action == "add":
        playlist = arguments.get("playlist") or arguments.get("name")
        if not isinstance(playlist, str) or not clean_text(playlist):
            raise ValueError("Indica la playlist a cui aggiungere il brano.")
        payload = {"playlist": clean_text(playlist)[:200]}
        uri = arguments.get("uri")
        if isinstance(uri, str) and clean_text(uri):
            payload["uri"] = clean_text(uri)[:200]
        query = arguments.get("query")
        if isinstance(query, str) and clean_text(query):
            payload["query"] = clean_text(query)[:200]
        return call(base_url, token, "POST", "/add", payload)
    if action in ("history", "stats"):
        params = {}
        key = "limit" if action == "history" else "days"
        limit = arguments.get(key)
        top = 100 if key == "limit" else 3650
        if isinstance(limit, int) and not isinstance(limit, bool) and 1 <= limit <= top:
            params[key] = limit
        return call(
            base_url, token, "GET",
            "/" + action + ("?" + urlencode(params) if params else ""),
        )
    if action == "sleep":
        payload = {}
        off = parse_flag(arguments.get("off"))
        minutes = parse_int(arguments.get("minutes"))
        tracks = parse_int(arguments.get("tracks"))
        spoken = arguments.get("sleep")
        spoken_off = isinstance(spoken, str) and clean_text(spoken).casefold() in (
            "off", "stop", "no", "annulla", "spegni",
        )
        if off is True or spoken_off:
            payload["off"] = True
        elif minutes is not None and minutes >= 0:
            payload["minutes"] = minutes
        elif tracks is not None and tracks >= 0:
            payload["tracks"] = tracks
        else:
            raise ValueError(
                "Di' dopo quanti minuti o brani spegnere (es. 30 minuti), "
                "oppure off per spegnere il timer."
            )
        return call(base_url, token, "POST", "/sleep", payload)
    if action in ("pause", "resume", "next", "previous"):
        return call(base_url, token, "POST", "/" + action, {})
    raise ValueError(
        "Azione Cicada non valida: usa una tra " + ", ".join(ACTIONS) + "."
    )


def telegram_reply(text, runtime):
    """Handle "/musica ..." from Telegram; None leaves the message to the chat."""
    body = (text or "").strip()
    if not body.startswith("/"):
        return None
    head, _, rest = body.partition(" ")
    if head.split("@", 1)[0].casefold() != "/musica":
        return None
    rest = rest.strip()
    import personal_data
    with runtime.config_lock:
        current = personal_data.effective_config(
            personal_data.current_user(), runtime.config
        )
    base_url = current.get("cicada_url", "")
    token = current.get("cicada_token", "")
    if not base_url or not token:
        return "Cicada non è collegato: inserisci indirizzo e token nelle impostazioni."
    playlists = list(current.get("cicada_playlists") or [])
    modes = dict(current.get("cicada_playlist_modes") or {})
    aliases = dict(current.get("cicada_aliases") or {})
    word = rest.casefold()
    try:
        if not rest or word in ("stato", "cosa", "info"):
            result = request(base_url, token, {"action": "status"}, playlists, modes, aliases)
            if not isinstance(result, dict) or not (result.get("title") or result.get("playing")):
                return "Cicada: nessuna musica in riproduzione."
            state = "in riproduzione" if result.get("playing") else "in pausa"
            return f"🎵 {result.get('title')} — {result.get('artist')} ({state})"
        if word in ("pausa", "stop", "ferma"):
            request(base_url, token, {"action": "pause"}, playlists, modes, aliases)
            return "⏸ Musica in pausa."
        if word in ("riprendi", "play", "continua"):
            request(base_url, token, {"action": "resume"}, playlists, modes, aliases)
            return "▶️ Musica ripresa."
        if word in ("avanti", "next", "salta"):
            request(base_url, token, {"action": "next"}, playlists, modes, aliases)
            return "⏭ Brano successivo."
        if word in ("indietro", "previous", "precedente"):
            request(base_url, token, {"action": "previous"}, playlists, modes, aliases)
            return "⏮ Brano precedente."
        if word in ("statistiche", "stats", "riassunto"):
            result = request(base_url, token, {"action": "stats", "days": 7}, playlists, modes, aliases)
            lines = [f"🎧 Ultimi 7 giorni: {result.get('listens', 0)} ascolti, {result.get('minutes', 0)} minuti."]
            for item in (result.get("topTracks") or [])[:5]:
                lines.append(f"• {item.get('name')} — {item.get('subtitle')} ({item.get('count')})")
            return "\n".join(lines)
        if word in ("cronologia", "history", "recenti"):
            result = request(base_url, token, {"action": "history", "limit": 5}, playlists, modes, aliases)
            items = result.get("listens") or []
            if not items:
                return "Nessun ascolto registrato."
            return "\n".join(f"• {item.get('title')} — {item.get('artist')}" for item in items)
        result = request(
            base_url, token, {"action": "play", "query": rest}, playlists, modes, aliases
        )
        if isinstance(result, dict) and result.get("name"):
            return f"▶️ Playlist «{result['name']}» in riproduzione."
        playing = result.get("playing") if isinstance(result, dict) else None
        if isinstance(playing, dict) and playing.get("title"):
            return f"▶️ {playing.get('title')} — {playing.get('artist')}"
        return f"▶️ Riproduco «{rest}» su Cicada."
    except ValueError as error:
        return f"⚠️ {error}"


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
