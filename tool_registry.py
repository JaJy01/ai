"""Esecuzione degli strumenti dell'assistente.

Il runtime è il modulo ``app``: viene passato dal chiamante per mantenere i
lookup dinamici usati dai test e dai punti di estensione.
"""

import json
import re

import bots
import cicada_service
import local_apps_service
import personal_data
import shared_memory
import tool_text


TOOL_HANDLERS = {}

CHOICES = {
    "get_app_data": {
        "section": (
            "calendar", "tasks", "workflows", "system", "settings",
            "datetime",
        ),
    },
    "control_machine": {
        "action": (
            "status", "processes", "network", "volume", "volume_up",
            "volume_down", "mute", "media", "lock", "notify", "open_url",
        ),
        "operation": (
            "play-pause", "next", "previous", "stop", "play", "pause",
        ),
    },
    "manage_planner_item": {
        "section": ("calendar", "tasks"),
        "action": ("create", "update", "delete"),
    },
    "manage_workflow": {"action": ("create", "update", "delete")},
    "claude_plugin": {"action": ("list", "read")},
    "godseye": {
        "action": (
            "planes", "cameras", "satellites", "globe", "situation",
            "military", "earthquakes",
        ),
    },
    "world_view": {"action": ("images", "planes", "webcams")},
    "google_calendar": {"action": ("list", "create", "delete")},
    "home_assistant": {"action": ("list_entities", "call_service")},
    "generate_image": {
        "size": ("1024x1024", "1024x1536", "1536x1024", "auto"),
    },
    "manage_user_memory": {"action": ("list", "add", "replace", "remove")},
    "desktop_control": {
        "action": (
            "open_app", "open_url", "focus_window", "list_windows",
            "type_text", "press_key", "click", "wait", "whatsapp_send",
        ),
    },
}


def _normalize_arguments(name, arguments):
    """Riporta ai valori esatti i campi con scelte fisse."""
    rules = CHOICES.get(name)
    if not rules:
        return arguments
    cleaned = dict(arguments)
    for key, allowed in rules.items():
        if key in cleaned:
            value = tool_text.normalize_choice(cleaned[key], allowed)
            if value is not None:
                cleaned[key] = value
    if name == "manage_planner_item" and isinstance(
        cleaned.get("recurrence"), dict
    ):
        recurrence = dict(cleaned["recurrence"])
        if "frequency" in recurrence:
            frequency = tool_text.normalize_choice(
                recurrence["frequency"],
                ("daily", "weekly", "monthly", "yearly"),
            )
            if frequency is not None:
                recurrence["frequency"] = frequency
        cleaned["recurrence"] = recurrence
    return cleaned


def _tool(name):
    def register(handler):
        TOOL_HANDLERS[name] = handler
        return handler
    return register


@_tool("remember_fact")
def _tool_remember_fact(runtime, arguments, user_text):
    return runtime.add_user_memory(arguments.get("fact"))


@_tool("forget_fact")
def _tool_forget_fact(runtime, arguments, user_text):
    return runtime.forget_user_memory(arguments.get("fact"))


@_tool("save_memory")
def _tool_save_memory(runtime, arguments, user_text):
    return shared_memory.add_memory(
        shared_memory.loader, shared_memory.saver, arguments.get("text"),
    )


@_tool("update_memory")
def _tool_update_memory(runtime, arguments, user_text):
    return shared_memory.update_memory(
        shared_memory.loader, shared_memory.saver,
        arguments.get("id"), arguments.get("text"),
    )


@_tool("forget_memory")
def _tool_forget_memory(runtime, arguments, user_text):
    return shared_memory.forget_memory(
        shared_memory.loader, shared_memory.saver,
        arguments.get("id"), arguments.get("text"),
    )


@_tool("list_memories")
def _tool_list_memories(runtime, arguments, user_text):
    return {
        "memories": shared_memory.validate_records(
            shared_memory.loader() if callable(shared_memory.loader) else []
        )
    }


@_tool("claude_plugin")
def _tool_claude_plugin(runtime, arguments, user_text):
    action = arguments.get("action")
    with runtime.config_lock:
        plugin_paths = list(runtime.config.get("claude_plugins") or [])
    catalog = runtime.load_claude_plugins(plugin_paths)
    if action == "list":
        return catalog.list()
    if action == "read":
        return catalog.read(arguments.get("name"))
    raise ValueError("Azione del plugin non valida: usa list o read.")


@_tool("control_machine")
def _tool_control_machine(runtime, arguments, user_text):
    action = arguments.get("action")
    if (
        user_text is not None
        and action in runtime.MACHINE_MUTATION_ACTIONS
        and not runtime.has_machine_control_intent(user_text)
    ):
        raise ValueError(
            "Macchina non modificata: l'utente non ha chiesto un'azione "
            "esplicita su volume, blocco schermo, notifiche o URL."
        )
    return runtime.control_machine(arguments)


@_tool("home_assistant")
def _tool_home_assistant(runtime, arguments, user_text):
    return runtime.home_assistant_request(arguments)


@_tool("world_view")
def _tool_world_view(runtime, arguments, user_text):
    return runtime.world_view(arguments)


@_tool("cicada")
def _tool_cicada(runtime, arguments, user_text):
    with runtime.config_lock:
        current = personal_data.effective_config(
            personal_data.current_user(), runtime.config
        )
    base_url = current.get("cicada_url", "")
    token = current.get("cicada_token", "")
    playlists = list(current.get("cicada_playlists") or [])
    modes = dict(current.get("cicada_playlist_modes") or {})
    aliases = dict(current.get("cicada_aliases") or {})
    if not base_url or not token:
        raise ValueError(
            "Cicada non è collegato: in Impostazioni → Dati inserisci "
            "indirizzo e token mostrati nell'app (Impostazioni → App → "
            "Assistente)."
        )
    return cicada_service.request(
        base_url, token, arguments, playlists=playlists,
        playlist_modes=modes, aliases=aliases,
    )


@_tool("godseye")
def _tool_godseye(runtime, arguments, user_text):
    return runtime.godseye_request(arguments)


@_tool("save_timetable")
def _tool_save_timetable(runtime, arguments, user_text):
    return runtime.save_timetable_from_tool(arguments)


@_tool("get_app_data")
def _tool_get_app_data(runtime, arguments, user_text):
    section = arguments.get("section")
    if section == "datetime":
        return runtime.current_datetime_data()
    if section == "system":
        return runtime.machine_status()
    if section == "settings":
        with runtime.config_lock:
            current = personal_data.effective_config(
                personal_data.current_user(), runtime.config
            )
            safe_config = {
                key: current[key]
                for key in (
                    "provider", "model", "base_url", "terminal_enabled",
                    "approval_mode", "wake_phrase", "transcribe_model", "wake_window_seconds", "tts_auto_play",
                    "notifications_enabled", "cicada_playlists",
                    "cicada_playlist_modes", "cicada_aliases",
                )
            }
            safe_config["configured"] = bool(runtime.config["api_key"])
            safe_config["configured_providers"] = runtime.configured_providers(runtime.config)
            safe_config["search_configured"] = runtime.search_configured()
            safe_config["search_providers"] = runtime.search_providers()
            safe_config["google_calendar_configured"] = bool(
                (runtime.google_calendar_config["client_id"] or runtime.GOOGLE_CLIENT_ID)
                and (
                    runtime.google_calendar_config["client_secret"]
                    or runtime.GOOGLE_CLIENT_SECRET
                )
            )
            safe_config["google_calendar_connected"] = bool(
                runtime.google_calendar_config["refresh_token"]
            )
        return safe_config
    if section == "workflows":
        with runtime.config_lock:
            return {"workflows": [item.copy() for item in runtime.workflows]}
    if section in {"calendar", "tasks"}:
        planner_key = "events" if section == "calendar" else "tasks"
        with runtime.config_lock:
            items = [item.copy() for item in runtime.planner[planner_key]]
        return {planner_key: items}
    raise ValueError("Sezione NOKK non valida.")


@_tool("manage_planner_item")
def _tool_manage_planner_item(runtime, arguments, user_text):
    section = arguments.get("section")
    kind = {"calendar": "event", "tasks": "task"}.get(section)
    action = arguments.get("action")
    if kind is None or action not in {"create", "update", "delete"}:
        raise ValueError("Sezione o azione calendario non valida.")
    if action == "delete":
        saved = runtime.store_planner_item({
            "kind": kind, "action": "delete", "id": arguments.get("id"),
        })
        return {"ok": True, "items": saved[
            "events" if kind == "event" else "tasks"
        ]}

    item_id = arguments.get("id")
    if action == "update":
        if not isinstance(item_id, str):
            raise ValueError("Specifica l'identificativo da aggiornare.")
        collection = "events" if kind == "event" else "tasks"
        with runtime.config_lock:
            existing = next(
                (
                    item.copy() for item in runtime.planner[collection]
                    if item["id"] == item_id
                ),
                None,
            )
        if existing is None:
            raise ValueError("Elemento non trovato.")
    else:
        if item_id is not None:
            raise ValueError("Non specificare un id quando crei un elemento.")
        existing = (
            {
                "starts_at": None,
                "due_date": None,
                "completed": False,
                "remind_days_before": None,
            }
            if kind == "task"
            else {"description": ""}
        )
    existing.update({
        key: value for key, value in arguments.items()
        if key in {
            "id", "title", "starts_at", "description", "due_date", "completed",
            "remind_days_before", "recurrence",
        }
    })
    saved = runtime.store_planner_item({
        "kind": kind, "action": "save", **existing,
    })
    collection = "events" if kind == "event" else "tasks"
    saved_items = saved[collection]
    saved_item = next(
        item for item in saved_items
        if item["id"] == (item_id if action == "update" else saved_items[-1]["id"])
    )
    return {
        "ok": True,
        "item": saved_item,
    }


@_tool("list_repository_files")
def _tool_list_repository_files(runtime, arguments, user_text):
    return runtime.list_repository_files(arguments.get("directory", ""))


@_tool("read_repository_file")
def _tool_read_repository_file(runtime, arguments, user_text):
    return runtime.read_repository_file(
        arguments.get("path"),
        arguments.get("start_line", 1),
        arguments.get("max_lines"),
    )


@_tool("create_pull_request")
def _tool_create_pull_request(runtime, arguments, user_text):
    return runtime.create_self_update_pull_request(
        arguments.get("title"),
        arguments.get("body", ""),
        arguments.get("changes"),
    )


@_tool("google_calendar")
def _tool_google_calendar(runtime, arguments, user_text):
    action = arguments.get("action")
    if action == "list":
        return runtime.google_calendar_list(
            arguments.get("time_min"),
            arguments.get("time_max"),
            arguments.get("query"),
            arguments.get("max_results", 10),
        )
    if action == "create":
        return runtime.google_calendar_create(
            arguments.get("title"),
            arguments.get("start"),
            arguments.get("end"),
            arguments.get("description", ""),
            arguments.get("location", ""),
        )
    if action == "delete":
        return runtime.google_calendar_delete(arguments.get("event_id"))
    raise ValueError("Azione Google Calendar non valida.")


@_tool("fetch_url")
def _tool_fetch_url(runtime, arguments, user_text):
    return runtime.fetch_url(
        arguments.get("url"),
        arguments.get("max_chars", runtime.DEFAULT_FETCH_CHARS),
    )


@_tool("manage_workflow")
def _tool_manage_workflow(runtime, arguments, user_text):
    action = arguments.get("action")
    if action not in {"create", "update", "delete"}:
        raise ValueError("Azione procedura non valida.")
    workflow_id = arguments.get("id")
    if action == "delete":
        updated = runtime.store_workflow({"action": "delete", "id": workflow_id})
        return {"ok": True, "workflows": updated}
    if action == "update":
        if not isinstance(workflow_id, str):
            raise ValueError("Specifica l'identificativo della procedura.")
        with runtime.config_lock:
            existing = next(
                (
                    item.copy() for item in runtime.workflows
                    if item["id"] == workflow_id
                ),
                None,
            )
        if existing is None:
            raise ValueError("Procedura non trovata.")
    else:
        if workflow_id is not None:
            raise ValueError("Non specificare un id quando crei una procedura.")
        existing = {}
    existing.update({
        key: value for key, value in arguments.items()
        if key in {"id", "name", "prompt"}
    })
    updated = runtime.store_workflow({"action": "save", **existing})
    saved_id = workflow_id if action == "update" else updated[-1]["id"]
    return {
        "ok": True,
        "workflow": next(item for item in updated if item["id"] == saved_id),
    }


@_tool("generate_image")
def _tool_generate_image(runtime, arguments, user_text):
    return runtime.generate_image_from_tool(arguments)


@_tool("export_file")
def _tool_export_file(runtime, arguments, user_text):
    return runtime.export_file(arguments)


@_tool("web_search")
@_tool("google_search")
def _tool_web_search(runtime, arguments, user_text):
    return runtime.web_search(
        arguments.get("query"),
        arguments.get("num_results", runtime.DEFAULT_SEARCH_RESULTS),
    )


@_tool("ask_bot")
def _tool_ask_bot(runtime, arguments, user_text):
    return bots.ask_bot(runtime, arguments)


@_tool("local_apps")
def _tool_local_apps(runtime, arguments, user_text):
    return local_apps_service.run_action(runtime, arguments, user_text)


@_tool("manage_user_memory")
def _tool_manage_user_memory(runtime, arguments, user_text):
    return runtime.manage_user_memory(arguments)


@_tool("desktop_control")
def _tool_desktop_control(runtime, arguments, user_text):
    from desktop_control import run_desktop_action

    result = run_desktop_action(arguments)
    try:
        runtime.record_habit(arguments, result)
    except Exception as error:  # noqa: BLE001 - i conteggi non bloccano l'azione
        print(f"Abitudini non salvate: {error}")
    return result


def execute_app_tool(runtime, name, arguments, user_text=None):
    if not isinstance(arguments, dict):
        raise ValueError("Argomenti dello strumento non validi.")
    if name == "create_pull_request":
        cleaned_arguments = arguments
    else:
        cleaned_arguments = tool_text.clean_args(arguments)
    arguments = _normalize_arguments(name, cleaned_arguments)
    if (
        user_text is not None
        and runtime._is_planner_mutation(name, arguments)
        and not runtime.has_explicit_planner_intent(user_text)
    ):
        raise ValueError(
            "Calendario e attività non modificati: manca una richiesta "
            "esplicita dell'utente per il planner. Non riprovare questo "
            "strumento e non chiedere conferma per la stessa azione: rispondi "
            "con gli strumenti adatti (codice, repository o terminale) oppure "
            "chiedi cosa intende."
        )
    handler = TOOL_HANDLERS.get(name)
    if handler is None:
        raise ValueError("Strumento NOKK non supportato.")
    return handler(runtime, arguments, user_text)
