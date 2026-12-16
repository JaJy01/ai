"""Scraper delle circolari scolastiche e invio su Telegram.

Legge la pagina delle circolari indicata nelle impostazioni, riconosce le
circolari nuove (per link) e le invia alla chat Telegram collegata. Lo stato
vive in ``circolari.json`` accanto agli altri file di NOKK.
"""

import datetime
import html
import ipaddress
import json
import re
import time
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

DEFAULT_URL = "https://www.pacinotti.edu.it/circolare/"
CHECK_INTERVAL_SECONDS = 15 * 60
FETCH_TIMEOUT_SECONDS = 25
MAX_PAGE_BYTES = 2 * 1024 * 1024
MAX_ENTRIES = 30
MAX_SEEN = 400
MAX_STORED = 20
INITIAL_SEND = 5
MAX_SEND = 10
MAX_TITLE = 240
MAX_SUMMARY = 300
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36 NOKK-Circolari/1.0"
)
SKIP_TAGS = frozenset({"script", "style", "noscript", "svg", "template"})
VOID_TAGS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
})
NAV_WORDS = frozenset({
    "home", "chi siamo", "contatti", "privacy", "cookie", "cookie policy",
    "accedi", "login", "registrati", "cerca", "menu", "leggi", "leggi tutto",
    "leggi di più", "continua", "dettagli", "vai", "pagina successiva",
    "pagina precedente", "successiva", "precedente", "torna su",
})
DATE_PATTERN = re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})\b")
PRIVATE_HOST_SUFFIXES = (".local", ".internal", ".localhost", ".home", ".lan")


# -- URL e configurazione -----------------------------------------------

def validate_url(value):
    """Accetta solo indirizzi http/https pubblici e li restituisce puliti."""
    if not isinstance(value, str):
        raise ValueError("Indirizzo delle circolari non valido.")
    url = value.strip()
    if not url:
        raise ValueError("Scrivi l'indirizzo della pagina delle circolari.")
    if len(url) > 500 or any(ord(ch) < 32 for ch in url):
        raise ValueError("Indirizzo delle circolari non valido o troppo lungo.")
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError(
            "L'indirizzo delle circolari deve iniziare con http:// o https://."
        )
    if parts.username or parts.password:
        raise ValueError("L'indirizzo delle circolari non può contenere credenziali.")
    host = parts.hostname.lower().rstrip(".")
    if host == "localhost" or host.endswith(PRIVATE_HOST_SUFFIXES):
        raise ValueError("L'indirizzo delle circolari deve essere pubblico.")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None and (
        address.is_private or address.is_loopback or address.is_link_local
        or address.is_reserved or address.is_multicast or address.is_unspecified
    ):
        raise ValueError("L'indirizzo delle circolari deve essere pubblico.")
    return url


def _state_path(runtime):
    return runtime.CONFIG_FILE.with_name("circolari.json")


def _empty_state():
    return {
        "version": 1,
        "initialized": False,
        "seen": [],
        "entries": [],
        "last_check": 0,
        "last_ok": 0,
        "last_error": "",
    }


def _normalize_state(raw):
    state = _empty_state()
    if not isinstance(raw, dict):
        return state
    state["initialized"] = bool(raw.get("initialized"))
    state["seen"] = [
        item for item in (raw.get("seen") or []) if isinstance(item, str)
    ][-MAX_SEEN:]
    entries = raw.get("entries")
    if isinstance(entries, list):
        state["entries"] = [
            item for item in entries
            if isinstance(item, dict) and isinstance(item.get("title"), str)
            and isinstance(item.get("url"), str)
        ][:MAX_STORED]
    for key in ("last_check", "last_ok"):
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


def _configured_url(runtime):
    config = _effective_config(runtime)
    url = config.get("circolari_url")
    if not isinstance(url, str) or not url.strip():
        url = DEFAULT_URL
    return url.strip()


def update_config(runtime, changes):
    """Salva i campi delle circolari per l'utente corrente."""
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


# -- estrazione dalla pagina -------------------------------------------

def _clean_text(value):
    text = html.unescape(str(value or ""))
    return " ".join(text.split())


class _TreeBuilder(HTMLParser):
    """Albero HTML minimale per leggere le schede delle circolari."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = {"tag": "#root", "attrs": {}, "children": [], "parent": None}
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        node = {
            "tag": tag,
            "attrs": {
                str(key).lower(): (value if value is not None else "")
                for key, value in attrs
            },
            "children": [],
            "parent": self.stack[-1],
        }
        self.stack[-1]["children"].append(node)
        if tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        tag = tag.lower()
        self.stack[-1]["children"].append({
            "tag": tag,
            "attrs": {
                str(key).lower(): (value if value is not None else "")
                for key, value in attrs
            },
            "children": [],
            "parent": self.stack[-1],
        })

    def handle_endtag(self, tag):
        tag = tag.lower()
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index]["tag"] == tag:
                del self.stack[index:]
                return

    def handle_data(self, data):
        if any(node["tag"] in SKIP_TAGS for node in self.stack[1:]):
            return
        text = _clean_text(data)
        if text:
            self.stack[-1]["children"].append(text)


def _walk(node):
    for child in node.get("children", []):
        if isinstance(child, dict):
            yield child
            yield from _walk(child)


def _node_text(node):
    parts = []
    for child in node.get("children", []):
        if isinstance(child, str):
            parts.append(child)
        else:
            parts.append(_node_text(child))
    return " ".join(part for part in parts if part).strip()


def _find_first(node, tag):
    for item in _walk(node):
        if item["tag"] == tag:
            return item
    return None


def _find_ancestor(node, tag):
    current = node.get("parent")
    while current is not None:
        if current["tag"] == tag:
            return current
        current = current.get("parent")
    return None


def _classes(node):
    return (node.get("attrs", {}).get("class") or "").casefold().split()


def _date_from_node(node):
    for item in _walk(node):
        if item["tag"] == "time":
            value = (item.get("attrs", {}).get("datetime") or _node_text(item)).strip()
            if value:
                return value[:10]
    parts = {}
    for item in _walk(node):
        text = _node_text(item)
        if not text:
            continue
        for name in ("day", "month", "year"):
            if name in _classes(item) and name not in parts:
                parts[name] = text
    if parts.get("day") and parts.get("month") and parts.get("year"):
        return f"{parts['day']} {parts['month']} {parts['year']}"
    for item in _walk(node):
        classes = _classes(item)
        if any("date" in name for name in classes):
            text = _node_text(item)
            if text:
                return text[:40]
    text = _node_text(node)
    match = DATE_PATTERN.search(text)
    if match:
        return match.group(0)
    return ""


def _entry_from_article(article, base_url):
    anchor = _find_ancestor(article, "a")
    if anchor is None:
        anchor = _find_first(article, "a")
    if anchor is None:
        return None
    href = (anchor.get("attrs", {}).get("href") or "").strip()
    if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
        return None
    url = urljoin(base_url, href).split("#", 1)[0]
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https"):
        return None
    heading = None
    for tag in ("h1", "h2", "h3", "h4"):
        heading = _find_first(article, tag)
        if heading is not None:
            break
    title = _clean_text(_node_text(heading)) if heading is not None else ""
    label_node = _find_first(article, "small")
    label = _clean_text(_node_text(label_node)) if label_node is not None else ""
    if not title:
        title = label or _clean_text(_node_text(anchor))
    if not title:
        return None
    if label and len(label) <= 80 and label.casefold() not in title.casefold():
        title = f"{label} — {title}"
    if len(title) > MAX_TITLE:
        title = title[:MAX_TITLE - 1].rstrip() + "…"
    summary_node = _find_first(article, "p")
    summary = _clean_text(_node_text(summary_node)) if summary_node is not None else ""
    if len(summary) > MAX_SUMMARY:
        summary = summary[:MAX_SUMMARY - 1].rstrip() + "…"
    return {
        "id": url,
        "title": title,
        "url": url,
        "date": _date_from_node(article),
        "summary": summary,
    }


def _anchor_entries(tree, base_url):
    page = base_url.split("#", 1)[0].rstrip("/")
    primary = []
    secondary = []
    seen = set()
    for node in _walk(tree.root):
        if node["tag"] != "a":
            continue
        parent = node.get("parent")
        inside_nav = False
        current = parent
        while current is not None:
            if current["tag"] in ("nav", "header", "footer"):
                inside_nav = True
                break
            current = current.get("parent")
        if inside_nav:
            continue
        href = (node.get("attrs", {}).get("href") or "").strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        url = urljoin(base_url, href).split("#", 1)[0]
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https"):
            continue
        if url.rstrip("/") == page or re.search(r"/page/\d+/?$", parts.path):
            continue
        text = _clean_text(_node_text(node))
        title = text or _clean_text(node.get("attrs", {}).get("title") or "")
        if not title or title.casefold() in NAV_WORDS or title.isdigit():
            continue
        if len(title) > MAX_TITLE:
            title = title[:MAX_TITLE - 1].rstrip() + "…"
        if url in seen:
            continue
        seen.add(url)
        haystack = f"{url} {title}".casefold()
        entry = {
            "id": url,
            "title": title,
            "url": url,
            "date": "",
            "summary": "",
        }
        if "circolar" in haystack:
            primary.append(entry)
        elif len(title) >= 25:
            secondary.append(entry)
    entries = primary or secondary
    return entries[:MAX_ENTRIES]


def parse_html(page, base_url):
    """Estrae le circolari da una pagina HTML (schede article o elenco link)."""
    builder = _TreeBuilder()
    try:
        builder.feed(page or "")
        builder.close()
    except Exception:
        return []
    entries = []
    seen = set()
    for article in (node for node in _walk(builder.root) if node["tag"] == "article"):
        entry = _entry_from_article(article, base_url)
        if entry is None or entry["id"] in seen:
            continue
        seen.add(entry["id"])
        entries.append(entry)
        if len(entries) >= MAX_ENTRIES:
            break
    if entries:
        return entries
    return _anchor_entries(builder, base_url)


def _local_tag(tag):
    return str(tag).rsplit("}", 1)[-1].casefold()


def _child_text(element, names):
    for child in element:
        if _local_tag(child.tag) in names:
            text = _clean_text("".join(child.itertext()))
            if text:
                return text
    return ""


def parse_feed(xml_text, base_url):
    """Estrae le circolari da un feed RSS/Atom."""
    text = (xml_text or "").lstrip("\ufeff \t\r\n")
    if "<rss" not in text[:1500].casefold() and "<feed" not in text[:1500].casefold():
        return []
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return []
    entries = []
    seen = set()
    for item in root.iter():
        if _local_tag(item.tag) not in ("item", "entry"):
            continue
        title = _child_text(item, ("title",))
        link = ""
        for child in item:
            if _local_tag(child.tag) == "link":
                link = _clean_text(child.attrib.get("href") or "".join(child.itertext()))
                if link:
                    break
        if not link:
            link = _child_text(item, ("guid", "id"))
        if not link:
            continue
        url = urljoin(base_url, link).split("#", 1)[0]
        if urlsplit(url).scheme not in ("http", "https"):
            continue
        if not title:
            title = url
        if len(title) > MAX_TITLE:
            title = title[:MAX_TITLE - 1].rstrip() + "…"
        date = _child_text(item, ("pubdate", "published", "updated", "date"))
        summary = _child_text(item, ("description", "summary", "content"))
        summary = _clean_text(re.sub(r"<[^>]+>", " ", summary))
        if len(summary) > MAX_SUMMARY:
            summary = summary[:MAX_SUMMARY - 1].rstrip() + "…"
        if url in seen:
            continue
        seen.add(url)
        entries.append({
            "id": url,
            "title": title,
            "url": url,
            "date": date[:40],
            "summary": summary,
        })
        if len(entries) >= MAX_ENTRIES:
            break
    return entries


def _fetch_text(url):
    request = Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "it-IT,it;q=0.9,en;q=0.6",
    })
    try:
        with urlopen(request, timeout=FETCH_TIMEOUT_SECONDS) as response:
            raw = response.read(MAX_PAGE_BYTES + 1)
            charset = None
            headers = getattr(response, "headers", None)
            if headers is not None and hasattr(headers, "get_content_charset"):
                charset = headers.get_content_charset()
    except HTTPError as error:
        raise ValueError(f"la pagina ha risposto {error.code}") from error
    except (URLError, OSError, TimeoutError) as error:
        raise ValueError("pagina non raggiungibile") from error
    if len(raw) > MAX_PAGE_BYTES:
        raw = raw[:MAX_PAGE_BYTES]
    try:
        return raw.decode(charset or "utf-8", errors="replace")
    except LookupError:
        return raw.decode("utf-8", errors="replace")


def fetch_entries(url):
    """Scarica la pagina e restituisce le circolari trovate, dalla più recente."""
    url = validate_url(url)
    text = _fetch_text(url)
    entries = parse_html(text, url)
    if entries:
        return entries
    head = text[:2000].casefold()
    if "<rss" in head or "<feed" in head or head.startswith("<?xml"):
        return parse_feed(text, url)
    feed_url = url.rstrip("/") + "/feed/"
    try:
        feed_text = _fetch_text(feed_url)
    except ValueError:
        return []
    return parse_feed(feed_text, url)


# -- invio e controllo ------------------------------------------------

def _format_time(timestamp):
    try:
        from zoneinfo import ZoneInfo
        moment = datetime.datetime.fromtimestamp(float(timestamp), ZoneInfo("Europe/Rome"))
    except Exception:
        moment = datetime.datetime.fromtimestamp(float(timestamp))
    return moment.strftime("%d/%m %H:%M")


def format_entries(entries, baseline=False):
    if not entries:
        return ""
    title = "🏫 Ultime circolari" if baseline else "🏫 Nuove circolari"
    lines = [f"{title} ({len(entries)})"]
    for entry in entries:
        line = f"• {entry['title']}"
        if entry.get("date"):
            line += f" — {entry['date']}"
        lines.append(line)
        lines.append(entry["url"])
    text = "\n".join(lines)
    return text[:3900]


def _store_entries(entries):
    return [
        {
            "title": entry.get("title", ""),
            "url": entry.get("url", ""),
            "date": entry.get("date", ""),
        }
        for entry in entries[:MAX_STORED]
    ]


def _save_progress(runtime, state, entries, new_ids, now, error=""):
    state = dict(state)
    state["initialized"] = True
    ordered = list(state.get("seen") or [])
    known = set(ordered)
    for entry in entries:
        if entry["id"] not in known:
            ordered.append(entry["id"])
            known.add(entry["id"])
    state["seen"] = ordered[-MAX_SEEN:]
    state["entries"] = _store_entries(entries)
    state["last_check"] = float(now)
    state["last_ok"] = float(now)
    state["last_error"] = error
    save_state(runtime, state)
    return state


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
            print(f"Circolari: invio Telegram non riuscito: {error}")
    return sent, last_error


def run_check(runtime, url=None, now=None, send=False):
    """Controlla la pagina, aggiorna lo stato e (se richiesto) invia su Telegram."""
    now = time.time() if now is None else float(now)
    state = load_state(runtime)
    url = validate_url(url or _configured_url(runtime))
    try:
        entries = fetch_entries(url)
    except ValueError as error:
        failed = dict(state)
        failed["last_check"] = now
        failed["last_error"] = str(error)
        save_state(runtime, failed)
        raise ValueError(f"Non riesco a leggere le circolari: {error}.") from error
    if not entries:
        failed = dict(state)
        failed["last_check"] = now
        failed["last_error"] = "Nessuna circolare trovata nella pagina."
        save_state(runtime, failed)
        return {
            "new": [],
            "entries": [],
            "baseline": not state.get("initialized"),
            "message": "",
            "sent": 0,
            "error": "Nessuna circolare trovata nella pagina.",
        }
    baseline = not state.get("initialized")
    seen = set(state.get("seen") or [])
    new = [entry for entry in entries if entry["id"] not in seen]
    shown = entries[:INITIAL_SEND] if baseline else new[:MAX_SEND]
    message = format_entries(shown, baseline=baseline)
    sent = 0
    send_error = ""
    if send and message:
        sent, send_error = _send_to_chats(runtime, message)
        if sent == 0:
            failed = dict(state)
            failed["last_check"] = now
            failed["last_error"] = send_error or "Invio Telegram non riuscito."
            save_state(runtime, failed)
            return {
                "new": new,
                "entries": entries,
                "baseline": baseline,
                "message": message,
                "sent": 0,
                "error": failed["last_error"],
            }
    _save_progress(
        runtime, state, entries, [entry["id"] for entry in new], now,
        error=send_error if sent == 0 else "",
    )
    return {
        "new": new,
        "entries": entries,
        "baseline": baseline,
        "message": message,
        "sent": sent,
        "error": "",
    }


def check_due(runtime, now=None):
    """Controllo automatico del giro Telegram: solo se abilitato e dovuto."""
    import personal_data
    now = time.time() if now is None else float(now)
    with runtime.config_lock:
        current = personal_data.effective_config(
            personal_data.current_user(), runtime.config
        )
    if not current.get("circolari_enabled", True):
        return None
    url = current.get("circolari_url")
    if not isinstance(url, str) or not url.strip():
        return None
    with runtime.telegram_lock:
        bot = runtime.telegram_config.copy()
    if not bot.get("token") or not (bot.get("authorized_chats") or []):
        return None
    state = load_state(runtime)
    last = state.get("last_check") or 0
    if last and now - float(last) < CHECK_INTERVAL_SECONDS:
        return None
    try:
        return run_check(runtime, url=url.strip(), now=now, send=True)
    except ValueError as error:
        print(f"Circolari: {error}")
        return None


# -- comandi Telegram --------------------------------------------------

def _status_text(runtime):
    import personal_data
    with runtime.config_lock:
        config = personal_data.effective_config(
            personal_data.current_user(), runtime.config
        )
    enabled = bool(config.get("circolari_enabled", True))
    url = config.get("circolari_url") or DEFAULT_URL
    state = load_state(runtime)
    lines = [
        f"🏫 Circolari · {'attive' if enabled else 'spente'}",
        f"Indirizzo: {url}",
    ]
    if state.get("last_check"):
        lines.append(f"Ultimo controllo: {_format_time(state['last_check'])}")
    if state.get("last_error"):
        lines.append(f"⚠️ Ultimo errore: {state['last_error']}")
    entries = state.get("entries") or []
    if entries:
        lines.append("Ultime circolari:")
        for entry in entries[:5]:
            lines.append(f"• {entry['title']}")
            lines.append(entry["url"])
    else:
        lines.append("Nessuna circolare scaricata. Scrivi /circolari controlla.")
    return "\n".join(lines)


def _help_text():
    return (
        "Circolari della scuola:\n"
        "/circolari — stato e ultime circolari\n"
        "/circolari controlla — controlla ora la pagina\n"
        "/circolari url <indirizzo> — cambia la pagina da controllare\n"
        "/circolari on — attiva l'invio automatico\n"
        "/circolari off — disattiva l'invio automatico"
    )


def telegram_reply(text, runtime):
    """Gestisce i comandi "/circolari ..." da Telegram; None lascia il resto."""
    body = (text or "").strip()
    if not body.startswith("/"):
        return None
    head, _, rest = body.partition(" ")
    if head.split("@", 1)[0].casefold() != "/circolari":
        return None
    rest = rest.strip()
    word = rest.casefold()
    if not rest or word in ("stato", "lista"):
        return _status_text(runtime)
    if word in ("aiuto", "help", "?"):
        return _help_text()
    if word in ("controlla", "aggiorna", "ora"):
        try:
            result = run_check(runtime, now=time.time(), send=False)
        except ValueError as error:
            return f"⚠️ {error}"
        if result.get("message"):
            return result["message"]
        error = result.get("error") or ""
        if error:
            return f"⚠️ {error}"
        return (
            "Nessuna nuova circolare."
            + (
                f" Ultimo controllo: {_format_time(load_state(runtime).get('last_ok'))}."
                if load_state(runtime).get("last_ok") else ""
            )
        )
    if word in ("on", "attiva", "accedi", "acceso"):
        changes = {"circolari_enabled": True}
        url = _effective_config(runtime).get("circolari_url")
        if not isinstance(url, str) or not url.strip():
            changes["circolari_url"] = DEFAULT_URL
        update_config(runtime, changes)
        return "🏫 Circolari: invio automatico attivo."
    if word in ("off", "disattiva", "spegni", "spento"):
        update_config(runtime, {"circolari_enabled": False})
        return "🏫 Circolari: invio automatico spento."
    if word.startswith(("url ", "link ", "imposta ")):
        parts = rest.split(maxsplit=1)
        if len(parts) < 2 or not parts[1].strip():
            current = _effective_config(runtime).get("circolari_url") or DEFAULT_URL
            return (
                f"Indirizzo attuale: {current}\n"
                "Scrivi /circolari url <indirizzo> per cambiarlo."
            )
        try:
            url = validate_url(parts[1].strip())
        except ValueError as error:
            return f"⚠️ {error}"
        update_config(runtime, {"circolari_url": url, "circolari_enabled": True})
        state = _empty_state()
        save_state(runtime, state)
        return f"🏫 Indirizzo circolari aggiornato: {url}"
    return _help_text()
