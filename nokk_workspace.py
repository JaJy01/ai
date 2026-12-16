"""Spazio personale di NOKK.

Un unico posto per le cose che l'assistente deve ricordare e riprendere:
note rapide, sessioni di concentrazione, abitudini, diario con umore,
priorità del giorno, countdown, prompt riutilizzabili e operazioni sui bot
(memoria, copia, esportazione, importazione).

Lo stato vive in ``workspace.json`` accanto agli altri file di NOKK, quindi
funziona allo stesso modo sul desktop e sull'hosting Supabase. Le stesse
funzioni si raggiungono dall'API ``/api/workspace`` e da Telegram.
"""

import datetime
import json
import re
import threading
import uuid

import bots
import cicada_service
import circolari_service
import github_report_service

runtime = None

MAX_NOTES = 500
MAX_NOTES_BODY = 20000
MAX_HABITS = 100
MAX_JOURNAL = 2000
MAX_COUNTDOWNS = 200
MAX_PROMPTS = 200
MAX_FOCUS_SESSIONS = 1000
MAX_PRIORITY_ITEMS = 3
MAX_TITLE = 160
MAX_TEXT = 4000
MAX_MEMORY_FACT = 500
MAX_TELEGRAM_CHUNK = 3500
ID_PATTERN = re.compile(r"^[a-f0-9]{32}$")
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
WEEKDAYS = (
    "lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica",
)

_lock = threading.RLock()
_store = None


# -- utilidades ---------------------------------------------------------


def _now_iso(now=None):
    now = now or _now()
    return now.replace(microsecond=0).isoformat()


def _now():
    local = getattr(runtime, "_local_now", None)
    if callable(local):
        return local()
    return datetime.datetime.now()


def _today(now=None):
    return (now or _now()).date()


def _path():
    return runtime.CONFIG_FILE.with_name("workspace.json")


def _empty_store():
    return {
        "notes": [],
        "habits": [],
        "journal": [],
        "priorities": {},
        "countdowns": [],
        "prompts": [],
        "focus_sessions": [],
        "focus_running": None,
    }


def _text(value, label, limit, required=False):
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValueError(f"{label} non valido.")
    clean = " ".join(value.split())
    if required and not clean:
        raise ValueError(f"Scrivi {label.lower()}.")
    if len(clean) > limit:
        raise ValueError(f"{label} troppo lungo (massimo {limit} caratteri).")
    return clean


def _body(value, limit=MAX_NOTES_BODY):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("Testo non valido.")
    if len(value) > limit:
        raise ValueError(f"Testo troppo lungo (massimo {limit} caratteri).")
    return value.strip()


def _tags(value):
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError("Tag non validi.")
    clean = []
    for tag in value:
        item = _text(tag, "Tag", 40)
        if item and item.casefold() not in {existing.casefold() for existing in clean}:
            clean.append(item)
    if len(clean) > 10:
        raise ValueError("Puoi usare al massimo 10 tag.")
    return clean


def _day(value, label="Data"):
    if not isinstance(value, str) or not DATE_PATTERN.fullmatch(value):
        raise ValueError(f"{label} non valida: usa AAAA-MM-GG.")
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{label} non valida: usa AAAA-MM-GG.") from None


def _new_id():
    return uuid.uuid4().hex


def _find(items, item_id, label):
    if not isinstance(item_id, str) or not ID_PATTERN.fullmatch(item_id):
        raise ValueError(f"Identificativo {label} non valido.")
    for index, item in enumerate(items):
        if item.get("id") == item_id:
            return index
    raise ValueError(f"{label.capitalize()} non trovato.")


def _read_file():
    try:
        raw = json.loads(_path().read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, ValueError, UnicodeDecodeError):
        return _empty_store()
    return _normalise(raw)


def _normalise(raw):
    store = _empty_store()
    if not isinstance(raw, dict):
        return store
    for key in ("notes", "habits", "journal", "countdowns", "prompts"):
        items = raw.get(key)
        if isinstance(items, list):
            store[key] = [item for item in items if isinstance(item, dict)]
    priorities = raw.get("priorities")
    if isinstance(priorities, dict):
        store["priorities"] = {
            key: [str(item) for item in value if isinstance(item, str)]
            for key, value in priorities.items()
            if isinstance(key, str) and isinstance(value, list)
        }
    sessions = raw.get("focus_sessions")
    if isinstance(sessions, list):
        store["focus_sessions"] = [item for item in sessions if isinstance(item, dict)]
    running = raw.get("focus_running")
    if isinstance(running, dict) and isinstance(running.get("started_at"), str):
        store["focus_running"] = running
    return store


def _persist_locked():
    runtime.save_json_file(_path(), {"version": 1, **{k: v for k, v in _store.items()}})


def reset_cache():
    global _store
    with _lock:
        _store = None


def _ensure_loaded_locked():
    global _store
    if _store is None:
        _store = _read_file()
    return _store


def snapshot(now=None):
    now = now or _now()
    with _lock:
        store = _ensure_loaded_locked()
        return {
            "notes": [dict(item) for item in store["notes"]],
            "habits": [habit_payload(item, now) for item in store["habits"]],
            "journal": [dict(item) for item in store["journal"][-60:]],
            "priorities": list(store["priorities"].get(_today(now).isoformat(), [])),
            "countdowns": [countdown_payload(item, now) for item in store["countdowns"]],
            "prompts": [dict(item) for item in store["prompts"]],
            "focus": focus_stats(now),
        }


# -- note ---------------------------------------------------------------


def save_note(data, now=None):
    data = data if isinstance(data, dict) else {}
    note_id = data.get("id")
    with _lock:
        store = _ensure_loaded_locked()
        existing = None
        if note_id not in (None, ""):
            existing = store["notes"].pop(_find(store["notes"], note_id, "nota"))
        title = _text(data.get("title"), "Titolo", MAX_TITLE)
        body = _body(data.get("body"))
        if not title and not body:
            raise ValueError("Scrivi un titolo o un testo per la nota.")
        if not title:
            title = body.splitlines()[0][:80]
        note = {
            "id": existing["id"] if existing else _new_id(),
            "title": title,
            "body": body,
            "tags": _tags(data.get("tags")),
            "pinned": bool(data.get("pinned", existing.get("pinned", False) if existing else False)),
            "created_at": existing.get("created_at") if existing else _now_iso(now),
            "updated_at": _now_iso(now),
        }
        if existing is None:
            if len(store["notes"]) >= MAX_NOTES:
                raise ValueError(f"Hai raggiunto il limite di {MAX_NOTES} note.")
            store["notes"].insert(0, note)
        else:
            store["notes"].insert(0, note)
        _persist_locked()
        return dict(note)


def delete_note(note_id):
    with _lock:
        store = _ensure_loaded_locked()
        index = _find(store["notes"], note_id, "nota")
        removed = store["notes"].pop(index)
        _persist_locked()
        return removed


def list_notes(query=None, tag=None):
    with _lock:
        store = _ensure_loaded_locked()
        items = [dict(item) for item in store["notes"]]
    needle = (query or "").casefold().strip()
    if needle:
        items = [
            item for item in items
            if needle in " ".join(
                [item.get("title", ""), item.get("body", ""), " ".join(item.get("tags") or [])]
            ).casefold()
        ]
    if tag:
        wanted = tag.casefold()
        items = [
            item for item in items
            if wanted in {value.casefold() for value in item.get("tags") or []}
        ]
    items.sort(
        key=lambda item: (
            0 if item.get("pinned") else 1,
            str(item.get("updated_at") or ""),
        ),
        reverse=False,
    )
    # Le più recenti prima, ma i blocchi restano in cima.
    items.sort(key=lambda item: 0 if item.get("pinned") else 1)
    pinned = [item for item in items if item.get("pinned")]
    others = [item for item in items if not item.get("pinned")]
    pinned.sort(key=lambda item: str(item.get("updated_at") or ""), reverse=True)
    others.sort(key=lambda item: str(item.get("updated_at") or ""), reverse=True)
    return pinned + others


# -- focus --------------------------------------------------------------


def start_focus(label="", now=None):
    now = now or _now()
    clean = _text(label, "Etichetta", MAX_TITLE)
    with _lock:
        store = _ensure_loaded_locked()
        if store["focus_running"]:
            raise ValueError("Una sessione di concentrazione è già in corso: fermala prima.")
        running = {
            "id": _new_id(),
            "label": clean or "Concentrazione",
            "started_at": now.replace(microsecond=0).isoformat(),
        }
        store["focus_running"] = running
        _persist_locked()
        return dict(running)


def _parse_iso(value):
    try:
        return datetime.datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def stop_focus(now=None):
    now = now or _now()
    with _lock:
        store = _ensure_loaded_locked()
        running = store["focus_running"]
        if not running:
            raise ValueError("Non c'è nessuna sessione di concentrazione da fermare.")
        started = _parse_iso(running.get("started_at"))
        minutes = 1
        if started is not None:
            minutes = max(1, round((now.replace(microsecond=0) - started).total_seconds() / 60))
        session = {
            "id": running.get("id") or _new_id(),
            "label": running.get("label") or "Concentrazione",
            "started_at": running.get("started_at"),
            "ended_at": now.replace(microsecond=0).isoformat(),
            "minutes": minutes,
        }
        store["focus_sessions"].append(session)
        store["focus_sessions"] = store["focus_sessions"][-MAX_FOCUS_SESSIONS:]
        store["focus_running"] = None
        _persist_locked()
    return {**session, "focus": focus_stats(now)}


def focus_stats(now=None):
    now = now or _now()
    today = _today(now)
    week_start = today - datetime.timedelta(days=6)
    with _lock:
        store = _ensure_loaded_locked()
        sessions = [dict(item) for item in store["focus_sessions"]]
        running = store["focus_running"]
    today_minutes = 0
    week_minutes = 0
    current_streak = 0
    active_days = set()
    for session in sessions:
        ended = _parse_iso(session.get("ended_at"))
        if ended is None:
            continue
        day = ended.date()
        minutes = int(session.get("minutes") or 0)
        if day == today:
            today_minutes += minutes
        if week_start <= day <= today:
            week_minutes += minutes
            active_days.add(day)
    probe = today
    while probe in active_days:
        current_streak += 1
        probe -= datetime.timedelta(days=1)
    return {
        "running": dict(running) if running else None,
        "today_minutes": today_minutes,
        "week_minutes": week_minutes,
        "sessions": len(sessions),
        "streak_days": current_streak,
    }


# -- abitudini ----------------------------------------------------------


def _clean_days(days):
    clean = set()
    for value in days if isinstance(days, list) else []:
        if not isinstance(value, str) or not DATE_PATTERN.fullmatch(value):
            continue
        clean.add(value)
    return sorted(clean)[-400:]


def habit_streak(days, now=None):
    today = _today(now)
    marked = set(days or [])
    probe = today
    if probe.isoformat() not in marked:
        probe -= datetime.timedelta(days=1)
    streak = 0
    while probe.isoformat() in marked:
        streak += 1
        probe -= datetime.timedelta(days=1)
    return streak


def habit_payload(habit, now=None):
    days = list(habit.get("days") or [])
    today = _today(now).isoformat()
    week = []
    for offset in range(6, -1, -1):
        day = _today(now) - datetime.timedelta(days=offset)
        week.append({"date": day.isoformat(), "done": day.isoformat() in days})
    return {
        **{key: habit.get(key) for key in ("id", "name", "created_at")},
        "days": days,
        "done_today": today in days,
        "streak": habit_streak(days, now),
        "week": week,
    }


def save_habit(data, now=None):
    data = data if isinstance(data, dict) else {}
    name = _text(data.get("name"), "Nome dell'abitudine", 80, required=True)
    habit_id = data.get("id")
    with _lock:
        store = _ensure_loaded_locked()
        existing = None
        if habit_id not in (None, ""):
            existing = store["habits"].pop(_find(store["habits"], habit_id, "abitudine"))
        habit = {
            "id": existing["id"] if existing else _new_id(),
            "name": name,
            "days": list(existing.get("days") or []) if existing else [],
            "created_at": existing.get("created_at") if existing else _now_iso(now),
        }
        if existing is None:
            if len(store["habits"]) >= MAX_HABITS:
                raise ValueError(f"Hai raggiunto il limite di {MAX_HABITS} abitudini.")
            store["habits"].append(habit)
        else:
            store["habits"].append(habit)
        _persist_locked()
        return habit_payload(habit, now)


def delete_habit(habit_id):
    with _lock:
        store = _ensure_loaded_locked()
        removed = store["habits"].pop(_find(store["habits"], habit_id, "abitudine"))
        _persist_locked()
        return removed


def toggle_habit(habit_id, now=None):
    now = now or _now()
    today = _today(now).isoformat()
    with _lock:
        store = _ensure_loaded_locked()
        index = _find(store["habits"], habit_id, "abitudine")
        habit = store["habits"][index]
        days = list(habit.get("days") or [])
        if today in days:
            days.remove(today)
        else:
            days.append(today)
        habit["days"] = _clean_days(days)
        _persist_locked()
        return habit_payload(habit, now)


def toggle_habit_named(name, now=None):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Scrivi il nome dell'abitudine.")
    needle = name.casefold().strip()
    with _lock:
        store = _ensure_loaded_locked()
        matches = [item for item in store["habits"] if needle in item.get("name", "").casefold()]
    if not matches:
        raise ValueError(f"Nessuna abitudine si chiama «{name}».")
    if len(matches) > 1:
        raise ValueError("Più abitudini corrispondono: usa il nome completo.")
    return toggle_habit(matches[0]["id"], now)


# -- diario e umore -----------------------------------------------------


def save_journal(data, now=None):
    data = data if isinstance(data, dict) else {}
    now = now or _now()
    mood = data.get("mood")
    if isinstance(mood, bool) or not isinstance(mood, int) or not 1 <= mood <= 5:
        raise ValueError("L'umore va da 1 (giù) a 5 (bene).")
    entry = {
        "id": _new_id(),
        "date": _today(now).isoformat(),
        "mood": mood,
        "text": _body(data.get("text"), MAX_TEXT),
        "created_at": _now_iso(now),
    }
    with _lock:
        store = _ensure_loaded_locked()
        store["journal"].append(entry)
        store["journal"] = store["journal"][-MAX_JOURNAL:]
        _persist_locked()
    return dict(entry)


def delete_journal(entry_id):
    with _lock:
        store = _ensure_loaded_locked()
        removed = store["journal"].pop(_find(store["journal"], entry_id, "voce del diario"))
        _persist_locked()
        return removed


def mood_average(days=7, now=None):
    now = now or _now()
    start = _today(now) - datetime.timedelta(days=days - 1)
    with _lock:
        store = _ensure_loaded_locked()
        entries = [
            item for item in store["journal"]
            if DATE_PATTERN.fullmatch(str(item.get("date")))
            and start <= datetime.date.fromisoformat(item["date"]) <= _today(now)
        ]
    if not entries:
        return None
    return round(sum(int(item.get("mood", 0)) for item in entries) / len(entries), 1)


# -- priorità -----------------------------------------------------------


def set_priorities(items, now=None):
    now = now or _now()
    if isinstance(items, str):
        items = re.split(r"[;\n]", items)
    if not isinstance(items, list):
        raise ValueError("Priorità non valide.")
    clean = []
    for item in items:
        text = _text(item, "Priorità", MAX_TITLE)
        if text:
            clean.append(text)
    if len(clean) > MAX_PRIORITY_ITEMS:
        raise ValueError(f"Puoi indicare al massimo {MAX_PRIORITY_ITEMS} priorità.")
    with _lock:
        store = _ensure_loaded_locked()
        if clean:
            store["priorities"][_today(now).isoformat()] = clean
        else:
            store["priorities"].pop(_today(now).isoformat(), None)
        for key in sorted(store["priorities"])[:-60]:
            store["priorities"].pop(key, None)
        _persist_locked()
    return list(clean)


# -- countdown ----------------------------------------------------------


def countdown_payload(item, now=None):
    due = _day(item.get("date"), "Data del countdown")
    return {
        "id": item.get("id"),
        "title": item.get("title"),
        "date": item.get("date"),
        "days_left": (due - _today(now)).days,
    }


def save_countdown(data, now=None):
    data = data if isinstance(data, dict) else {}
    title = _text(data.get("title"), "Titolo del countdown", MAX_TITLE, required=True)
    due = _day(data.get("date"), "Data del countdown")
    countdown_id = data.get("id")
    with _lock:
        store = _ensure_loaded_locked()
        existing = None
        if countdown_id not in (None, ""):
            existing = store["countdowns"].pop(
                _find(store["countdowns"], countdown_id, "countdown")
            )
        item = {
            "id": existing["id"] if existing else _new_id(),
            "title": title,
            "date": due.isoformat(),
            "created_at": existing.get("created_at") if existing else _now_iso(now),
        }
        if existing is None:
            if len(store["countdowns"]) >= MAX_COUNTDOWNS:
                raise ValueError(f"Hai raggiunto il limite di {MAX_COUNTDOWNS} countdown.")
            store["countdowns"].append(item)
        else:
            store["countdowns"].append(item)
        _persist_locked()
        return countdown_payload(item, now)


def delete_countdown(countdown_id):
    with _lock:
        store = _ensure_loaded_locked()
        removed = store["countdowns"].pop(_find(store["countdowns"], countdown_id, "countdown"))
        _persist_locked()
        return removed


def countdowns(now=None):
    with _lock:
        store = _ensure_loaded_locked()
        items = [countdown_payload(item, now) for item in store["countdowns"]]
    items.sort(key=lambda item: item["days_left"])
    return items


# -- prompt -------------------------------------------------------------


def save_prompt(data, now=None):
    data = data if isinstance(data, dict) else {}
    title = _text(data.get("title"), "Titolo del prompt", MAX_TITLE, required=True)
    text = _body(data.get("text"), MAX_TEXT)
    if not text:
        raise ValueError("Scrivi il testo del prompt.")
    prompt_id = data.get("id")
    with _lock:
        store = _ensure_loaded_locked()
        existing = None
        if prompt_id not in (None, ""):
            existing = store["prompts"].pop(_find(store["prompts"], prompt_id, "prompt"))
        item = {
            "id": existing["id"] if existing else _new_id(),
            "title": title,
            "text": text,
            "tags": _tags(data.get("tags")),
            "created_at": existing.get("created_at") if existing else _now_iso(now),
        }
        if existing is None:
            if len(store["prompts"]) >= MAX_PROMPTS:
                raise ValueError(f"Hai raggiunto il limite di {MAX_PROMPTS} prompt.")
            store["prompts"].append(item)
        else:
            store["prompts"].append(item)
        _persist_locked()
        return dict(item)


def delete_prompt(prompt_id):
    with _lock:
        store = _ensure_loaded_locked()
        removed = store["prompts"].pop(_find(store["prompts"], prompt_id, "prompt"))
        _persist_locked()
        return removed


# -- ricerca ------------------------------------------------------------


def search(query):
    needle = (query or "").casefold().strip()
    if len(needle) < 2:
        raise ValueError("Scrivi almeno due caratteri da cercare.")
    with _lock:
        store = _ensure_loaded_locked()
        notes = [dict(item) for item in store["notes"]]
        journal = [dict(item) for item in store["journal"]]
        prompts = [dict(item) for item in store["prompts"]]
        items = [dict(item) for item in store["countdowns"]]
    results = []
    for note in notes:
        haystack = f"{note.get('title', '')} {note.get('body', '')} {' '.join(note.get('tags') or [])}"
        if needle in haystack.casefold():
            results.append({
                "kind": "nota", "id": note.get("id"), "title": note.get("title"),
                "snippet": _snippet(haystack, needle),
            })
    for entry in journal:
        haystack = str(entry.get("text") or "")
        if needle in haystack.casefold():
            results.append({
                "kind": "diario", "id": entry.get("id"),
                "title": f"Diario {entry.get('date')}",
                "snippet": _snippet(haystack, needle),
            })
    for prompt in prompts:
        haystack = f"{prompt.get('title', '')} {prompt.get('text', '')}"
        if needle in haystack.casefold():
            results.append({
                "kind": "prompt", "id": prompt.get("id"), "title": prompt.get("title"),
                "snippet": _snippet(haystack, needle),
            })
    for item in items:
        if needle in str(item.get("title") or "").casefold():
            results.append({
                "kind": "countdown", "id": item.get("id"), "title": item.get("title"),
                "snippet": item.get("date", ""),
            })
    return results[:50]


def _snippet(text, needle, radius=60):
    position = text.casefold().find(needle)
    if position < 0:
        return text[:radius * 2]
    start = max(0, position - radius)
    end = min(len(text), position + len(needle) + radius)
    prefix = "…" if start else ""
    suffix = "…" if end < len(text) else ""
    return f"{prefix}{text[start:end].strip()}{suffix}"


# -- planner ------------------------------------------------------------


def _planner_tasks():
    lock = getattr(runtime, "config_lock", None)
    planner = getattr(runtime, "planner", None)
    if not isinstance(planner, dict):
        return []
    if lock is not None:
        with lock:
            return [dict(item) for item in planner.get("tasks") or []]
    return [dict(item) for item in planner.get("tasks") or []]


def deadlines(now=None):
    now = now or _now()
    today = _today(now)
    items = []
    for task in _planner_tasks():
        if task.get("completed"):
            continue
        due = task.get("due_date")
        if not isinstance(due, str) or not DATE_PATTERN.fullmatch(due):
            continue
        days = (datetime.date.fromisoformat(due) - today).days
        if days < 0:
            label = f"in ritardo di {-days} giorni" if days < -1 else "scaduto ieri"
        elif days == 0:
            label = "oggi"
        elif days == 1:
            label = "domani"
        else:
            label = f"tra {days} giorni"
        items.append({
            "id": task.get("id"),
            "title": task.get("title"),
            "due_date": due,
            "days_left": days,
            "label": label,
        })
    items.sort(key=lambda item: (item["days_left"], item["title"] or ""))
    return items


def study_plan(now=None, days=7):
    now = now or _now()
    today = _today(now)
    pending = []
    for task in _planner_tasks():
        if task.get("completed"):
            continue
        due = task.get("due_date")
        due_day = (
            datetime.date.fromisoformat(due)
            if isinstance(due, str) and DATE_PATTERN.fullmatch(due)
            else None
        )
        pending.append((due_day, task.get("title") or "Attività"))
    pending.sort(key=lambda item: (item[0] is None, item[0] or today, item[1]))
    plan = []
    cursor = 0
    for offset in range(days):
        day = today + datetime.timedelta(days=offset)
        slots = []
        while cursor < len(pending) and len(slots) < 2:
            due_day, title = pending[cursor]
            if due_day is not None and due_day < day and offset > 0:
                cursor += 1
                continue
            slots.append(title)
            cursor += 1
        plan.append({
            "date": day.isoformat(),
            "label": f"{WEEKDAYS[day.weekday()]} {day.day}",
            "tasks": slots,
        })
    return plan


# -- riepiloghi ---------------------------------------------------------


def review(now=None):
    now = now or _now()
    stats = focus_stats(now)
    mood = mood_average(7, now)
    with _lock:
        store = _ensure_loaded_locked()
        habits = [habit_payload(item, now) for item in store["habits"]]
        notes_count = len(store["notes"])
        journal_count = len(store["journal"])
    completed = 0
    open_count = 0
    week_start = _today(now) - datetime.timedelta(days=6)
    for task in _planner_tasks():
        due = task.get("due_date")
        due_day = (
            datetime.date.fromisoformat(due)
            if isinstance(due, str) and DATE_PATTERN.fullmatch(due)
            else None
        )
        if task.get("completed"):
            if due_day is not None and week_start <= due_day <= _today(now):
                completed += 1
        else:
            open_count += 1
    checks = sum(1 for habit in habits for day in habit["week"] if day["done"])
    possible = len(habits) * 7
    return {
        "focus_minutes": stats["week_minutes"],
        "focus_today": stats["today_minutes"],
        "focus_sessions": stats["sessions"],
        "mood_average": mood,
        "habits": len(habits),
        "habit_checks": checks,
        "habit_rate": round(checks / possible, 2) if possible else 0.0,
        "best_streak": max([habit["streak"] for habit in habits], default=0),
        "notes": notes_count,
        "journal": journal_count,
        "tasks_completed": completed,
        "tasks_open": open_count,
    }


def review_text(now=None):
    data = review(now)
    lines = [f"📊 Revisione · ultimi 7 giorni"]
    lines.append(f"• Concentrazione: {data['focus_minutes']} minuti in {data['focus_sessions']} sessioni")
    lines.append(f"• Abitudini: {data['habit_checks']}/{data['habits'] * 7} spunte (serie migliore {data['best_streak']})")
    lines.append(f"• Attività completate: {data['tasks_completed']} · ancora aperte: {data['tasks_open']}")
    if data["mood_average"] is not None:
        lines.append(f"• Umore medio: {data['mood_average']}/5")
    lines.append(f"• Note: {data['notes']} · diario: {data['journal']} voci")
    return "\n".join(lines)


def digest_text(now=None):
    now = now or _now()
    today = _today(now)
    lines = [f"☀️ Oggi · {WEEKDAYS[today.weekday()]} {today.day}"]
    with _lock:
        store = _ensure_loaded_locked()
        priorities = list(store["priorities"].get(today.isoformat(), []))
        habits = [habit_payload(item, now) for item in store["habits"]]
    if priorities:
        lines.append("Priorità: " + "; ".join(priorities))
    due_today = [item for item in deadlines(now) if item["days_left"] <= 1]
    if due_today:
        lines.append("Scadenze vicine:")
        lines.extend(f"• {item['title']} — {item['label']}" for item in due_today[:5])
    if habits:
        done = sum(1 for habit in habits if habit["done_today"])
        lines.append(f"Abitudini: {done}/{len(habits)} fatte oggi")
    focus = focus_stats(now)
    if focus["running"]:
        lines.append(f"Focus in corso: {focus['running'].get('label')}")
    lines.append(f"Focus oggi: {focus['today_minutes']} minuti")
    upcoming = [item for item in countdowns(now) if item["days_left"] >= 0][:2]
    if upcoming:
        lines.append(
            "Countdown: " + " · ".join(f"{item['title']} tra {item['days_left']} giorni" for item in upcoming)
        )
    return "\n".join(lines)


# -- backup e spazio ----------------------------------------------------


def backup(now=None):
    now = now or _now()
    with _lock:
        store = _ensure_loaded_locked()
        data = json.loads(json.dumps(store))
    return {
        "version": 1,
        "exported_at": _now_iso(now),
        "workspace": data,
        "tasks": [
            {key: task.get(key) for key in ("id", "title", "due_date", "completed")}
            for task in _planner_tasks()
        ],
    }


def storage_report():
    folder = runtime.CONFIG_FILE.parent
    entries = []
    try:
        files = sorted(folder.glob("*.json"))[:200]
    except OSError:
        files = []
    for path in files:
        try:
            entries.append({"name": path.name, "bytes": path.stat().st_size})
        except OSError:
            continue
    entries.sort(key=lambda item: item["bytes"], reverse=True)
    return {
        "folder": str(folder),
        "files": entries,
        "total_bytes": sum(item["bytes"] for item in entries),
    }


# -- bot ----------------------------------------------------------------


def _bot_export(bot):
    return {
        "name": bot.get("name"),
        "emoji": bot.get("emoji"),
        "role": bot.get("role"),
        "tools": dict(bot.get("tools") or {}),
        "schedule": {
            key: value for key, value in (bot.get("schedule") or {}).items()
            if key in {"enabled", "time", "days", "prompt"}
        },
        "memory": list(bot.get("memory") or []),
        "notify_webhook": bot.get("notify_webhook") or "",
    }


def bot_memory_add(bot_id, fact):
    clean = _text(fact, "Ricordo", MAX_MEMORY_FACT, required=True)
    bot = bots.get_bot(bot_id)
    if bot is None:
        raise ValueError("Bot non trovato.")
    memory = list(bot.get("memory") or [])
    if clean in memory:
        raise ValueError("Questo ricordo è già nella memoria del bot.")
    memory.append(clean)
    payload = dict(bot)
    payload["memory"] = memory
    bots.save_bot(payload)
    return {"bot_id": bot_id, "memory": memory}


def bot_memory_remove(bot_id, fact):
    bot = bots.get_bot(bot_id)
    if bot is None:
        raise ValueError("Bot non trovato.")
    memory = list(bot.get("memory") or [])
    if isinstance(fact, int) and not isinstance(fact, bool):
        if not 1 <= fact <= len(memory):
            raise ValueError("Numero del ricordo non valido.")
        removed = memory.pop(fact - 1)
    else:
        clean = _text(fact, "Ricordo", MAX_MEMORY_FACT, required=True)
        if clean not in memory:
            raise ValueError("Questo ricordo non è nella memoria del bot.")
        memory.remove(clean)
        removed = clean
    payload = dict(bot)
    payload["memory"] = memory
    bots.save_bot(payload)
    return {"bot_id": bot_id, "removed": removed, "memory": memory}


def bot_clone(bot_id):
    bot = bots.get_bot(bot_id)
    if bot is None:
        raise ValueError("Bot non trovato.")
    copy = _bot_export(bot)
    copy["name"] = (f"{bot.get('name') or 'Bot'} (copia)")[:60]
    saved = bots.save_bot(copy)
    created = next((item for item in saved if item.get("name") == copy["name"]), None)
    if created is None:
        raise ValueError("Copia non riuscita.")
    return created


def bot_export(bot_id):
    bot = bots.get_bot(bot_id)
    if bot is None:
        raise ValueError("Bot non trovato.")
    return {"version": 1, "bot": _bot_export(bot)}


def bot_import(payload):
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except ValueError:
            raise ValueError("Il file del bot non è un JSON valido.") from None
    if not isinstance(payload, dict):
        raise ValueError("Dati del bot non validi.")
    data = payload.get("bot") if isinstance(payload.get("bot"), dict) else payload
    saved = bots.save_bot(data)
    return saved


def push_test():
    send = getattr(runtime, "_send_push_notification", None)
    if not callable(send):
        raise ValueError("Le notifiche push non sono configurate.")
    delivered = send("NOKK", "Notifica di prova: tutto funziona.", "nokk-test")
    return {"delivered": int(delivered or 0)}


# -- azioni -------------------------------------------------------------


ACTIONS = {
    "note_save": save_note,
    "note_delete": delete_note,
    "focus_start": start_focus,
    "focus_stop": stop_focus,
    "habit_save": save_habit,
    "habit_delete": delete_habit,
    "habit_toggle": toggle_habit,
    "journal_save": save_journal,
    "journal_delete": delete_journal,
    "priorities_set": set_priorities,
    "countdown_save": save_countdown,
    "countdown_delete": delete_countdown,
    "prompt_save": save_prompt,
    "prompt_delete": delete_prompt,
}


def payload():
    data = snapshot()
    data.update({
        "deadlines": deadlines(),
        "study_plan": study_plan(),
        "review": review(),
        "digest": digest_text(),
        "search": [],
        "storage": storage_report(),
    })
    return data


def action(data):
    """Esegue un'azione dello spazio e restituisce lo stato aggiornato."""
    if not isinstance(data, dict):
        raise ValueError("Dati non validi.")
    name = data.get("action")
    if not isinstance(name, str):
        raise ValueError("Azione mancante.")
    handlers = {
        **ACTIONS,
        "bot_memory_add": lambda value: bot_memory_add(value.get("id"), value.get("fact")),
        "bot_memory_remove": lambda value: bot_memory_remove(value.get("id"), value.get("fact")),
        "bot_clone": lambda value: bot_clone(value.get("id")),
        "bot_export": lambda value: bot_export(value.get("id")),
        "bot_import": lambda value: bot_import(value.get("bot") or value),
        "search": lambda value: search(value.get("query", "")),
        "push_test": lambda value: push_test(),
    }
    handler = handlers.get(name)
    if handler is None:
        raise ValueError("Azione dello spazio non supportata.")
    result = handler(data)
    return {"ok": True, "action": name, "result": result, "workspace": snapshot()}


# -- Telegram -----------------------------------------------------------


def _chunks(text, limit=MAX_TELEGRAM_CHUNK):
    text = str(text or "")
    return [text[index:index + limit] for index in range(0, len(text), limit)] or [""]


def _reply(text):
    return "\n".join(_chunks(text))


def telegram_reply(text, now=None):
    """Gestisce i comandi dello spazio; None lascia il messaggio alla chat."""
    if not isinstance(text, str):
        return None
    body = text.strip()
    if not body.startswith("/"):
        return None
    head, _, rest = body.partition(" ")
    command = head.split("@", 1)[0].casefold()
    rest = rest.strip()
    now = now or _now()
    music = cicada_service.telegram_reply(body, runtime)
    if music is not None:
        return music
    circolari = circolari_service.telegram_reply(body, runtime)
    if circolari is not None:
        return circolari
    github = github_report_service.telegram_reply(body, runtime)
    if github is not None:
        return github
    if command == "/nota":
        if not rest:
            return "Scrivi così: /nota Testo della nota #tag"
        tags = re.findall(r"#([\wàèéìòù-]{1,40})", rest)
        body_text = re.sub(r"#([\wàèéìòù-]{1,40})", "", rest).strip()
        note = save_note({"title": body_text.splitlines()[0][:80], "body": body_text, "tags": tags}, now)
        return f"📝 Nota salvata: «{note['title']}»"
    if command == "/note":
        notes = list_notes()[:10]
        if not notes:
            return "Nessuna nota. Scrivi /nota seguito dal testo."
        return "\n".join(
            f"{'📌' if note.get('pinned') else '•'} {note['title']}" for note in notes
        )
    if command == "/cerca":
        try:
            results = search(rest)
        except ValueError as error:
            return f"⚠️ {error}"
        if not results:
            return f"Nessun risultato per «{rest}»."
        return "\n".join(f"• [{item['kind']}] {item['title']}" for item in results[:10])
    if command == "/focus":
        stats = focus_stats(now)
        if stats["running"]:
            session = stop_focus(now)
            return (
                f"✅ Focus chiuso: {session['label']} · {session['minutes']} minuti. "
                f"Oggi {session['focus']['today_minutes']} minuti."
            )
        running = start_focus(rest, now)
        return f"🎯 Focus avviato: {running['label']}. Scrivi /focus per fermarlo."
    if command == "/abitudini":
        if rest.casefold().startswith("nuovo "):
            name = rest[6:].strip()
            habit = save_habit({"name": name}, now)
            return f"🌱 Abitudine «{habit['name']}» aggiunta."
        with _lock:
            habits = [habit_payload(item, now) for item in _ensure_loaded_locked()["habits"]]
        if not habits:
            return "Nessuna abitudine. Aggiungine una dall'app o con /abitudini nuovo Nome."
        return "\n".join(
            f"{'✅' if habit['done_today'] else '⬜'} {habit['name']} · serie {habit['streak']}"
            for habit in habits
        )
    if command == "/fatto":
        try:
            habit = toggle_habit_named(rest, now)
        except ValueError as error:
            return f"⚠️ {error}"
        return (
            f"{'✅' if habit['done_today'] else '⬜'} {habit['name']} · serie {habit['streak']}"
        )
    if command == "/umore":
        parts = rest.split(maxsplit=1)
        if not parts:
            return "Scrivi /umore con un numero da 1 a 5, per esempio /umore 4 giornata piena."
        try:
            mood = int(parts[0])
        except ValueError:
            return "L'umore va da 1 (giù) a 5 (bene)."
        if not 1 <= mood <= 5:
            return "L'umore va da 1 (giù) a 5 (bene)."
        entry = save_journal({"mood": mood, "text": parts[1] if len(parts) > 1 else ""}, now)
        return f"🧠 Umore {entry['mood']}/5 salvato per oggi."
    if command == "/diario":
        with _lock:
            entries = list(_ensure_loaded_locked()["journal"])[-5:]
        if not entries:
            return "Il diario è vuoto. Scrivi /umore 4 e due parole sulla giornata."
        return "\n".join(
            f"• {entry['date']} · {entry['mood']}/5 {entry.get('text', '')}".strip()
            for entry in entries
        )
    if command in {"/priorità", "/priorita"}:
        if not rest:
            with _lock:
                current = list(
                    _ensure_loaded_locked()["priorities"].get(_today(now).isoformat(), [])
                )
            return "Priorità di oggi: " + ("; ".join(current) if current else "nessuna")
        items = set_priorities(rest, now)
        return "🎯 Priorità di oggi: " + "; ".join(items)
    if command == "/review":
        return _reply(review_text(now))
    if command == "/digest":
        return _reply(digest_text(now))
    if command == "/scadenze":
        items = deadlines(now)[:10]
        if not items:
            return "Nessuna scadenza aperta con una data."
        return "\n".join(f"• {item['title']} — {item['label']}" for item in items)
    if command == "/conta":
        title, _, date_value = rest.rpartition("|")
        if not title.strip() or not date_value.strip():
            return "Scrivi così: /conta Esame di matematica | 2026-12-20"
        try:
            item = save_countdown({"title": title.strip(), "date": date_value.strip()}, now)
        except ValueError as error:
            return f"⚠️ {error}"
        return f"⏳ {item['title']}: {item['days_left']} giorni."
    if command == "/conta-lista":
        items = countdowns(now)
        if not items:
            return "Nessun countdown salvato."
        return "\n".join(f"• {item['title']} — {item['days_left']} giorni" for item in items)
    if command == "/prompt":
        title, _, prompt_text = rest.partition("|")
        if not title.strip() or not prompt_text.strip():
            return "Scrivi così: /prompt Titolo | Testo del prompt"
        try:
            item = save_prompt({"title": title.strip(), "text": prompt_text.strip()}, now)
        except ValueError as error:
            return f"⚠️ {error}"
        return f"📚 Prompt «{item['title']}» salvato."
    if command == "/prompt-lista":
        with _lock:
            prompts = list(_ensure_loaded_locked()["prompts"])[-10:]
        if not prompts:
            return "Nessun prompt salvato."
        return "\n".join(f"• {item['title']}" for item in prompts)
    return None
