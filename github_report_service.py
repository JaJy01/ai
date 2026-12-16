"""Report settimanale di repository GitHub interessanti per NOKK.

Ogni settimana cerca su GitHub repository attivi su MCP, Android e automazioni,
ne sceglie almeno 10 non ancora segnalati e li invia su Telegram. Giorno e ora
si configurano dalle impostazioni; lo stato vive in ``github_report.json``.
"""

import datetime
import json
import os
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

DEFAULT_ENABLED = True
DEFAULT_DAY = 6  # domenica (lunedì = 0)
DEFAULT_TIME = "09:00"
REPORT_COUNT = 10
MAX_SEEN = 700
MAX_STORED = 10
MAX_DESCRIPTION = 150
SEARCH_PER_PAGE = 50
SEARCH_TIMEOUT_SECONDS = 25
SEARCH_DAYS = 60
RETRY_SECONDS = 30 * 60
WEEKDAYS = (
    "lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica",
)
TIME_PATTERN = re.compile(r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
USER_AGENT = "NOKK-GitHub-Weekly/1.0"
QUERY_GROUPS = (
    ("MCP", "topic:mcp-server"),
    ("MCP", "topic:model-context-protocol"),
    ("Android", "topic:android-app"),
    ("Android", "topic:android"),
    ("Tool", "topic:self-hosted"),
    ("Tool", "topic:automation"),
)
FALLBACK_GROUPS = (
    ("MCP", "mcp server"),
    ("Android", "android app"),
    ("Tool", "self hosted"),
)


# -- stato e configurazione ---------------------------------------------

def _state_path(runtime):
    return runtime.CONFIG_FILE.with_name("github_report.json")


def _empty_state():
    return {
        "version": 1,
        "seen": [],
        "entries": [],
        "last_week": "",
        "last_sent": 0,
        "last_attempt": 0,
        "last_error": "",
    }


def _normalize_state(raw):
    state = _empty_state()
    if not isinstance(raw, dict):
        return state
    state["seen"] = [
        item for item in (raw.get("seen") or []) if isinstance(item, str)
    ][-MAX_SEEN:]
    entries = raw.get("entries")
    if isinstance(entries, list):
        state["entries"] = [
            item for item in entries
            if isinstance(item, dict) and isinstance(item.get("full_name"), str)
            and isinstance(item.get("url"), str)
        ][:MAX_STORED]
    if isinstance(raw.get("last_week"), str):
        state["last_week"] = raw["last_week"]
    for key in ("last_sent", "last_attempt"):
        value = raw.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            state[key] = float(value)
    if isinstance(raw.get("last_error"), str):
        state["last_error"] = raw["last_error"]
    return state


def load_state(runtime):
    path = _state_path(runtime)
    saved = None
    loader = getattr(runtime, "state_load", None)
    if callable(loader):
        try:
            saved = loader(path.name)
        except Exception:
            saved = None
    if not isinstance(saved, dict):
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, OSError, ValueError, UnicodeDecodeError):
            saved = {}
    return _normalize_state(saved)


def save_state(runtime, state):
    runtime.save_json_file(_state_path(runtime), state)


def _effective_config(runtime):
    import personal_data
    with runtime.config_lock:
        base = runtime.config.copy()
    return personal_data.effective_config(personal_data.current_user(), base)


def update_config(runtime, changes):
    """Salva i campi del report GitHub per l'utente corrente."""
    import personal_data
    username = personal_data.current_user()
    if username:
        personal_data.save_personal(username, changes)
        return
    with runtime.config_lock:
        updated = dict(runtime.config)
        updated.update(changes)
        runtime.save_config_file(updated)
        runtime.config.update(changes)


def _now(runtime=None):
    local = getattr(runtime, "_telegram_reminder_now", None)
    if callable(local):
        return local()
    return datetime.datetime.now()


def _config_schedule(config):
    enabled = config.get("github_report_enabled", DEFAULT_ENABLED) is True
    day = config.get("github_report_day", DEFAULT_DAY)
    if isinstance(day, bool) or not isinstance(day, int) or not 0 <= day <= 6:
        day = DEFAULT_DAY
    value = config.get("github_report_time", DEFAULT_TIME)
    if not isinstance(value, str) or not TIME_PATTERN.fullmatch(value.strip()):
        value = DEFAULT_TIME
    hour, minute = (int(part) for part in value.strip().split(":"))
    return enabled, day, hour, minute


def _scheduled_key(now, day, hour, minute):
    """Chiave della settimana e momento dell'ultimo appuntamento previsto."""
    days_back = (now.weekday() - day) % 7
    scheduled_day = now.date() - datetime.timedelta(days=days_back)
    scheduled = datetime.datetime.combine(
        scheduled_day, datetime.time(hour, minute), tzinfo=now.tzinfo
    )
    if now < scheduled:
        scheduled -= datetime.timedelta(days=7)
    return scheduled.strftime("%G-W%V"), scheduled


# -- ricerca GitHub ----------------------------------------------------

def _plain(value):
    text = str(value or "")
    text = re.sub(r"[*_`~]+", " ", text)
    return " ".join(text.split())


def _truncate(text, limit):
    text = str(text or "").strip()
    if len(text) <= limit:
        return text
    return text[:limit - 1].rstrip() + "…"


def github_search(query, sort="stars", per_page=SEARCH_PER_PAGE):
    """Interroga l'API di ricerca GitHub e restituisce gli elementi."""
    params = urlencode({
        "q": query,
        "sort": sort,
        "order": "desc",
        "per_page": max(1, min(100, int(per_page))),
    })
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(
        f"https://api.github.com/search/repositories?{params}",
        headers=headers,
    )
    try:
        with urlopen(request, timeout=SEARCH_TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read().decode("utf-8") or "{}")
    except HTTPError as error:
        if error.code in (403, 429):
            raise ValueError(
                "GitHub ha limitato le richieste: riprova più tardi"
            ) from error
        raise ValueError(f"GitHub ha risposto {error.code}") from error
    except (URLError, OSError, TimeoutError):
        raise ValueError("GitHub non è raggiungibile") from error
    except (ValueError, UnicodeDecodeError):
        raise ValueError("GitHub ha restituito una risposta non valida") from None
    items = payload.get("items") if isinstance(payload, dict) else None
    if not isinstance(items, list):
        raise ValueError("GitHub ha restituito una risposta non valida")
    return [item for item in items if isinstance(item, dict)]


def _normalize_repo(item, category):
    full_name = item.get("full_name")
    url = item.get("html_url")
    if not isinstance(full_name, str) or not isinstance(url, str):
        return None
    if item.get("archived") is True or item.get("disabled") is True:
        return None
    if item.get("fork") is True:
        return None
    description = _truncate(_plain(item.get("description")), MAX_DESCRIPTION)
    if not description:
        return None
    stars = item.get("stargazers_count")
    if isinstance(stars, bool) or not isinstance(stars, (int, float)):
        stars = 0
    language = item.get("language") if isinstance(item.get("language"), str) else ""
    return {
        "full_name": full_name.strip(),
        "url": url.strip(),
        "description": description,
        "stars": int(stars),
        "language": language.strip(),
        "category": category,
    }


def _search_queries(groups, cutoff, star_min):
    results = {}
    errors = []
    for category, qualifier in groups:
        query = f"{qualifier} pushed:>{cutoff} stars:>={star_min}"
        try:
            items = github_search(query)
        except ValueError as error:
            errors.append(str(error))
            continue
        for item in items:
            repo = _normalize_repo(item, category)
            if repo is None:
                continue
            results.setdefault(repo["full_name"], repo)
    if not results and errors:
        raise ValueError(errors[0])
    return list(results.values())


def _select_repos(candidates, seen):
    seen_set = set(seen)
    unseen = [repo for repo in candidates if repo["full_name"] not in seen_set]
    selected = []
    chosen = set()
    pools = {}
    for category in ("MCP", "Android", "Tool"):
        pools[category] = sorted(
            (
                repo for repo in unseen
                if repo["category"] == category
            ),
            key=lambda repo: (-repo["stars"], repo["full_name"].casefold()),
        )
    order = ("MCP", "Android", "Tool")
    while len(selected) < REPORT_COUNT and any(pools.values()):
        for category in order:
            if len(selected) >= REPORT_COUNT:
                break
            pool = pools.get(category) or []
            while pool:
                repo = pool.pop(0)
                if repo["full_name"] in chosen:
                    continue
                chosen.add(repo["full_name"])
                selected.append(repo)
                break

    def fill(pool):
        for repo in sorted(
            pool, key=lambda item: (-item["stars"], item["full_name"].casefold())
        ):
            if len(selected) >= REPORT_COUNT:
                return
            if repo["full_name"] in chosen:
                continue
            chosen.add(repo["full_name"])
            selected.append(repo)

    fill([repo for repo in unseen if repo["full_name"] not in chosen])
    if len(selected) < REPORT_COUNT:
        fill([
            repo for repo in candidates
            if repo["full_name"] not in chosen
        ])
    return selected


def collect_repos(now=None, seen=None):
    """Sceglie almeno 10 repository: prima i nuovi, poi quelli già visti."""
    now = now or datetime.datetime.now()
    if now.tzinfo is not None:
        now = now.replace(tzinfo=None)
    cutoff = (now.date() - datetime.timedelta(days=SEARCH_DAYS)).isoformat()
    candidates = _search_queries(QUERY_GROUPS, cutoff, 20)
    if len(candidates) < REPORT_COUNT:
        candidates.extend(
            _search_queries(FALLBACK_GROUPS, cutoff, 5)
        )
    # Toglie i doppioni creati dal secondo giro di ricerche.
    unique = {}
    for repo in candidates:
        unique.setdefault(repo["full_name"], repo)
    selected = _select_repos(list(unique.values()), seen or [])
    if len(selected) < REPORT_COUNT:
        raise ValueError(
            f"GitHub ha restituito solo {len(selected)} repository validi "
            f"(servono {REPORT_COUNT})"
        )
    return selected[:REPORT_COUNT]


# -- messaggio e invio -------------------------------------------------

def _format_stars(stars):
    if stars >= 1000:
        return f"{stars / 1000:.1f}k".replace(".", ",")
    return str(stars)


def format_report(repos, now=None):
    lines = ["🐙 GitHub · idee della settimana"]
    if now is not None:
        lines.append(f"📅 {now.strftime('%d/%m/%Y')}")
    for index, repo in enumerate(repos, 1):
        meta = f"{index}. [{repo['category']}] [{repo['full_name']}]({repo['url']})"
        meta += f" · ⭐ {_format_stars(repo.get('stars', 0))}"
        if repo.get("language"):
            meta += f" · {repo['language']}"
        lines.append(meta)
        if repo.get("description"):
            lines.append(f"   {repo['description']}")
    text = "\n".join(lines)
    if len(text) > 3900:
        text = text[:3899].rstrip() + "…"
    return text


def _send_to_chats(runtime, message):
    with runtime.telegram_lock:
        bot = runtime.telegram_config.copy()
    token = bot.get("token")
    chats = bot.get("authorized_chats") or []
    if not token or not chats:
        return 0, "Telegram non è collegato."
    sent = 0
    last_error = ""
    for chat_id in chats:
        try:
            runtime._send_telegram_message(token, int(chat_id), message)
            sent += 1
        except (RuntimeError, ValueError, OSError) as error:
            last_error = str(error)
            print(f"GitHub report: invio Telegram non riuscito: {error}")
    return sent, last_error


def _record_report(runtime, state, repos, now, error=""):
    updated = dict(state)
    ordered = list(state.get("seen") or [])
    known = set(ordered)
    for repo in repos:
        name = repo["full_name"]
        if name not in known:
            ordered.append(name)
            known.add(name)
    updated["seen"] = ordered[-MAX_SEEN:]
    updated["entries"] = [
        {
            "full_name": repo["full_name"],
            "url": repo["url"],
            "category": repo["category"],
            "stars": repo["stars"],
        }
        for repo in repos[:MAX_STORED]
    ]
    updated["last_attempt"] = float(now.timestamp())
    updated["last_error"] = error
    save_state(runtime, updated)
    return updated


def generate_report(runtime, now=None, mark_week=None):
    """Crea il report, aggiorna i repo già segnalati e restituisce il testo."""
    now = now or _now(runtime)
    state = load_state(runtime)
    try:
        repos = collect_repos(now, state.get("seen") or [])
    except ValueError as error:
        failed = dict(state)
        failed["last_attempt"] = float(now.timestamp())
        failed["last_error"] = str(error)
        save_state(runtime, failed)
        raise ValueError(f"Non riesco a preparare il report GitHub: {error}.") from error
    message = format_report(repos, now)
    updated = _record_report(runtime, state, repos, now)
    if mark_week:
        updated["last_week"] = mark_week
        updated["last_sent"] = float(now.timestamp())
        save_state(runtime, updated)
    return {"message": message, "repos": repos, "state": updated}


def check_due(runtime, now=None):
    """Invia il report quando arriva il giorno e l'ora scelti."""
    import personal_data
    now = now or _now(runtime)
    with runtime.config_lock:
        config = personal_data.effective_config(
            personal_data.current_user(), runtime.config
        )
    enabled, day, hour, minute = _config_schedule(config)
    if not enabled:
        return None
    with runtime.telegram_lock:
        bot = runtime.telegram_config.copy()
    if not bot.get("token") or not (bot.get("authorized_chats") or []):
        return None
    state = load_state(runtime)
    week_key, _scheduled = _scheduled_key(now, day, hour, minute)
    if state.get("last_week") == week_key:
        return None
    last_attempt = state.get("last_attempt") or 0
    if last_attempt and now.timestamp() - float(last_attempt) < RETRY_SECONDS:
        return None
    try:
        result = generate_report(runtime, now=now, mark_week=week_key)
    except ValueError as error:
        print(f"GitHub report: {error}")
        return None
    sent, error = _send_to_chats(runtime, result["message"])
    if sent == 0:
        updated = dict(result["state"])
        updated["last_week"] = state.get("last_week", "")
        updated["last_sent"] = state.get("last_sent", 0)
        updated["last_error"] = error or "Invio Telegram non riuscito."
        save_state(runtime, updated)
        return {"repos": result["repos"], "sent": 0, "error": updated["last_error"]}
    return {"repos": result["repos"], "sent": sent, "error": ""}


# -- comandi Telegram --------------------------------------------------

def _status_text(runtime):
    import personal_data
    with runtime.config_lock:
        config = personal_data.effective_config(
            personal_data.current_user(), runtime.config
        )
    enabled, day, hour, minute = _config_schedule(config)
    state = load_state(runtime)
    lines = [
        f"🐙 Report GitHub · {'attivo' if enabled else 'spento'}",
        f"Ogni {WEEKDAYS[day]} alle {hour:02d}:{minute:02d}",
    ]
    if state.get("last_sent"):
        moment = datetime.datetime.fromtimestamp(float(state["last_sent"]))
        lines.append(f"Ultimo invio: {moment.strftime('%d/%m/%Y %H:%M')}")
    if state.get("last_error"):
        lines.append(f"⚠️ Ultimo errore: {state['last_error']}")
    if state.get("last_week"):
        lines.append(f"Settimana: {state['last_week']}")
    entries = state.get("entries") or []
    if entries:
        lines.append("Ultimo report:")
        for entry in entries[:10]:
            lines.append(f"• [{entry.get('category', '')}] {entry['full_name']}")
    return "\n".join(lines)


def _help_text():
    return (
        "Report settimanale GitHub:\n"
        "/github — ricevi subito il report\n"
        "/github stato — stato e ultimo report\n"
        "/github on — attiva l'invio settimanale\n"
        "/github off — disattiva l'invio settimanale\n"
        "/github giorno <1-7> — cambia giorno (1 = lunedì)\n"
        "/github ora <HH:MM> — cambia ora"
    )


def _reply_report(runtime, now):
    enabled, day, hour, minute = _config_schedule(_effective_config(runtime))
    mark_week = _scheduled_key(now, day, hour, minute)[0] if enabled else None
    try:
        result = generate_report(runtime, now=now, mark_week=mark_week)
    except ValueError as error:
        return f"⚠️ {error}"
    return result["message"]


def telegram_reply(text, runtime):
    """Gestisce i comandi "/github ..." da Telegram; None lascia il resto."""
    body = (text or "").strip()
    if not body.startswith("/"):
        return None
    head, _, rest = body.partition(" ")
    if head.split("@", 1)[0].casefold() not in ("/github", "/repo"):
        return None
    rest = rest.strip()
    word = rest.casefold()
    now = _now(runtime)
    if not rest:
        return _reply_report(runtime, now)
    if word in ("stato", "info"):
        return _status_text(runtime)
    if word in ("aiuto", "help", "?"):
        return _help_text()
    if word in ("on", "attiva", "attivo"):
        update_config(runtime, {"github_report_enabled": True})
        return "🐙 Report GitHub: invio settimanale attivo."
    if word in ("off", "disattiva", "spento"):
        update_config(runtime, {"github_report_enabled": False})
        return "🐙 Report GitHub: invio settimanale spento."
    if word.startswith("giorno"):
        parts = rest.split(maxsplit=1)
        if len(parts) < 2 or not parts[1].strip():
            return "Scrivi /github giorno <1-7> (1 = lunedì, 7 = domenica)."
        value = parts[1].strip()
        day = None
        if value.isdigit():
            number = int(value)
            if 1 <= number <= 7:
                day = number - 1
        else:
            lowered = value.casefold()
            for index, name in enumerate(WEEKDAYS):
                if lowered == name:
                    day = index
                    break
        if day is None:
            return "Giorno non valido: usa un numero da 1 (lunedì) a 7 (domenica)."
        update_config(runtime, {"github_report_day": day})
        return f"🐙 Report GitHub: ogni {WEEKDAYS[day]}."
    if word.startswith("ora"):
        parts = rest.split(maxsplit=1)
        if len(parts) < 2 or not TIME_PATTERN.fullmatch(parts[1].strip()):
            return "Scrivi /github ora HH:MM, per esempio /github ora 09:00."
        value = parts[1].strip()
        update_config(runtime, {"github_report_time": value})
        return f"🐙 Report GitHub: alle {value}."
    return _help_text()
