import base64
import binascii
import ctypes
import hashlib
import datetime
import html
import io
import ipaddress
import json
import math
import os
import platform
import re
import secrets
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import uuid
import webbrowser
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import (
    FIRST_COMPLETED, ThreadPoolExecutor, TimeoutError as FuturesTimeout,
    as_completed, wait,
)
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - Python < 3.9
    ZoneInfo = None

from urllib.error import HTTPError, URLError
from urllib.parse import (
    parse_qs, quote, unquote, urlencode, urljoin, urlsplit, urlunsplit,
)
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from calendar_utils import (
    build_calendar_ics as _build_calendar_ics,
    google_event as _google_event,
    google_parse_datetime as _google_parse_datetime,
    google_schema_value,
)
from search_parsing import (
    BingParser as _BingParser,
    DuckDuckGoParser as _DuckDuckGoParser,
    bing_html_results as _bing_html_results,
    bing_rss_results as _bing_rss_results,
    bing_target as _bing_target,
    duckduckgo_target as _duckduckgo_target,
    normalize_search_result as _normalize_search_result,
    results_match_query as _results_match_query,
    search_query_tokens as _search_query_tokens,
    yahoo_results as _yahoo_results,
    yahoo_target as _yahoo_target,
)
from reminders import (
    build_due_soon_reminders as _build_due_soon_reminders,
    parse_reminder as _parse_reminder,
)
from search import make_document, rank_documents, tokens as search_tokens
from mcp_client import (
    McpError,
    McpServer,
    load_mcp_registry,
    normalize_mcp_servers,
)
from claude_plugins import PluginError, load_claude_plugins, normalize_claude_plugins
import plugin_store
import repository_reader
from plugin_store import (
    PluginStoreError,
    install_plugin,
    installed_plugins,
    normalize_plugin_sources,
    store_snapshot,
    uninstall_plugin,
    update_plugin,
)
from api_access import (
    MAX_API_KEYS,
    RateLimiter,
    default_api_config as _default_api_config,
    make_api_key_record as _make_api_key_record,
    public_api_keys as _public_api_keys,
    resolve_api_key as _resolve_api_key,
    validate_api_config as _validate_api_config,
)
import web_auth


def _runtime():
    """Il modulo app, passato ai dispatch per lookups dinamici."""
    return sys.modules[__name__]
from telegram_text import (
    markdown_to_telegram_html,
    telegram_chunks as _telegram_chunks,
    telegram_escape as _telegram_escape,
    telegram_inline as _telegram_inline,
)
from tool_definitions import (
    ALL_APP_TOOLS, APP_TOOLS, FETCH_URL_TOOL, SELF_UPDATE_TOOLS, TERMINAL_TOOL,
)
from machine import (
    _audio_command, _battery_status, _cpu_temperature, _read_system_file,
    _run_machine_command, control_machine, machine_status,
)
from chat_context import (
    AUTO_COMPACT_DEFAULT, AUTO_COMPACT_THRESHOLD_DEFAULT,
    AUTO_COMPACT_THRESHOLD_MAX, AUTO_COMPACT_THRESHOLD_MIN,
    COMPACT_KEEP_RECENT_DEFAULT, CONTEXT_BUDGET_DEFAULT, CONTEXT_BUDGET_MAX,
    CONTEXT_BUDGET_MIN, compact_chat_messages, estimate_chat_tokens,
    trim_chat_context,
)
from attachments import (
    IMAGE_PROVIDERS, MAX_ATTACHMENT_TEXT_LENGTH, MAX_PDF_PAGES,
    MAX_PDF_TEXT_LENGTH, _message_attachment_text, _provider_user_message,
    extract_document_text, image_matches_mime_type,
)
from planner_model import (
    CLOCK_TIME_PATTERN, MAX_PLANNER_DESCRIPTION_LENGTH, MAX_PLANNER_EVENTS,
    MAX_PLANNER_TASKS, MAX_PLANNER_TITLE_LENGTH, MAX_WORKFLOWS,
    MAX_WORKFLOW_NAME_LENGTH, MAX_WORKFLOW_PROMPT_LENGTH,
    MAX_WORKFLOW_RESULT_LENGTH, PLANNER_ID_PATTERN, WORKFLOW_ID_PATTERN,
    render_workflow_prompt,
    default_planner, normalize_due_date, normalize_event_starts_at,
    normalize_remind_days_before, validate_planner, validate_workflows,
)
from http_get import dispatch_get
from http_post import dispatch_post
from tool_registry import execute_app_tool as _execute_app_tool
from globe_service import (
    _globe_request, _globe_cached, _globe_stale, _globe_since_hours, _globe_radius, _globe_center, _globe_distance_km, _globe_aircraft, _globe_opensky_aircraft, globe_flights, globe_military, globe_earthquakes, globe_cameras, _globe_point_coordinate, globe_point, globe_radio, globe_satellites, globe_events, globe_radar, globe_nearby, globe_data)
from camera_service import (
    _camera_stream, _camera_box, _camera_link, _camera_public_host, _camera_kind, _camera_size, _camera_frame_wanted, _camera_download, _camera_page_pictures, _camera_picture, camera_picture, _camera_revalidate, camera_probe, camera_is_live_stream, camera_send_image, camera_stream, _camera_live_known, _camera_live_remember, camera_live_links,
)
from google_calendar import (
    google_search, _google_calendar_text, google_calendar_credentials, _google_http_json, google_calendar_status, google_calendar_access_token, _google_calendar_request, google_calendar_list, google_calendar_create, google_calendar_delete, google_oauth_start, google_oauth_complete)
from telegram_service import (
    _telegram_api_result, telegram_api_call, _telegram_send_document, _telegram_planner_tasks, _telegram_reminder_now, _telegram_memory_facts, _telegram_reminder_loop, _telegram_poll_loop)
from weather_service import _weather_json, _weather_place, fetch_weather

from search_service import (
    _search_http_json, _exa_search, _tavily_search, _serper_search, _duckduckgo_search, _bing_fetch_page, _bing_search, _yahoo_search, _wikipedia_search, search_providers, search_configured, _search_cache_key, _search_cache_get, _search_cache_put, web_search, search_images,
)

from provider_service import (
    transcribe_audio, build_provider_request, _provider_error_message, _parse_google_stream, _parse_anthropic_stream, parse_stream_response, parse_tool_response, _provider_models_url, probe_provider, list_ollama_models,
)

from chat_runtime import run_chat_job as _run_chat_job
from briefing import build_briefing
from calendar_import import parse_ics, merge_events
from home_assistant_service import request as _home_assistant_request
from image_service import generate_image
import env_service
from user_memory import validate_memories
from usage_service import normalize_usage, estimate_usage, add_to_day
from push_service import generate_vapid, public_key_from_private, send_push
import fcm_push
from config_service import (
    collect_api_keys, configured_providers, normalize_base_url, custom_chat_endpoint, validate_config, default_config, load_config_file, save_config_file,
)

import background_jobs
import bots
import bot_pipelines
import camera_service, local_apps_service, tool_text
import nokk_workspace
import globe_service
import google_calendar
import personal_data, planner_scope, request_state, user_state
import telegram_service
import config_service
import provider_service
import search_service
import weather_service

for _feature_module in (
    bots, bot_pipelines, camera_service, globe_service, google_calendar,
    background_jobs, local_apps_service, nokk_workspace, personal_data, planner_scope, request_state,
    user_state,
    config_service, provider_service, search_service, telegram_service, weather_service,
):
    _feature_module.runtime = _runtime()
del _feature_module


HOST = os.environ.get("NOKK_HOST", "127.0.0.1").strip() or "127.0.0.1"
PORT = int(os.environ.get("PORT", "8000"))
WEB_USERNAME = os.environ.get("NOKK_USERNAME", "nokk")
WEB_PASSWORD = os.environ.get("NOKK_PASSWORD", "")
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
# Quale permesso serve per cambiare ogni gruppo di impostazioni. I campi non
# elencati rientrano nelle preferenze personali ("settings").
CONFIG_FIELD_PERMISSIONS = {
    "provider": "connection",
    "model": "connection",
    "api_key": "connection",
    "base_url": "connection",
    "models": "connection",
    "fallback_provider": "connection",
    "fallback_model": "connection",
    "terminal_enabled": "tools",
    "approval_mode": "tools",
    "workspace": "tools",
    "mcp_servers": "tools",
    "claude_plugins": "plugins",
    "plugin_sources": "plugins",
}
POST_PATH_PERMISSIONS = {
    "/api/chat": "chat",
    "/api/workflows": "chat",
    "/api/planner": "planner",
    "/api/planner/import": "planner",
    "/api/workflows/run": "chat",
    "/api/push/subscribe": "settings",
    "/api/push/unsubscribe": "settings",
    "/api/reminders": "planner",
    "/api/extract": "chat",
    "/api/transcribe": "chat",
    "/api/world": "chat",
    "/api/godseye": "chat",
    "/api/hub": "chat",
    "/api/machine": "chat",
    "/api/plugins": "plugins",
    "/api/mcp": "plugins",
    "/api/telegram": "integrations",
    "/api/google-calendar": "integrations",
    "/api/api-keys": "integrations",
    "/api/maintenance": "updates",
    "/api/provider-test": "connection",
    "/api/env": "settings",
    "/api/password": "security",
    "/api/users": "users",
    "/api/chat/compact": "chat",
    "/api/bots": "bots",
    "/api/bot-pipelines": "bots",
    "/api/workspace": "chat",
}
GET_PATH_PERMISSIONS = {
    "/api/users": "users",
    "/api/plugins": "plugins",
    "/api/mcp": "plugins",
    "/api/doctor": "updates",
    "/api/api-keys": "integrations",
    "/api/telegram": "integrations",
    "/api/env": "settings",
    "/api/planner": "planner",
    "/api/bots": "bots",
    "/api/bot-pipelines": "bots",
    "/api/workspace": "chat",
}


def filter_config_submission(data, permissions):
    """Tiene solo i campi che l'utente può cambiare; il resto resta com'è."""
    if not isinstance(data, dict):
        return {}, []
    allowed = {}
    locked = []
    for key, value in data.items():
        required = CONFIG_FIELD_PERMISSIONS.get(key, "settings")
        if required in permissions:
            allowed[key] = value
        else:
            locked.append(key)
    return allowed, sorted(set(locked))
DAILY_TOKEN_BUDGET_MAX = 50_000_000
MAX_BODY_SIZE = 56 * 1024 * 1024
MAX_UPLOAD_SIZE = 4 * 1024 * 1024
MAX_IMAGE_BYTES_PER_MESSAGE = 40 * 1024 * 1024
MAX_ATTACHMENTS_PER_MESSAGE = 22
MAX_IMAGES_PER_MESSAGE = 20
MAX_AUDIO_SIZE = 10 * 1024 * 1024
AUDIO_MIME_TYPES = {
    "audio/webm", "audio/mp4", "audio/mpeg", "audio/wav", "audio/ogg",
    "audio/m4a", "audio/x-m4a",
}
AUDIO_FORMATS = {
    "audio/webm": "webm",
    "audio/mp4": "m4a",
    "audio/m4a": "m4a",
    "audio/x-m4a": "m4a",
    "audio/mpeg": "mp3",
    "audio/wav": "wav",
    "audio/ogg": "ogg",
}
TRANSCRIBE_MODELS = {
    "openai": "whisper-1",
    "groq": "whisper-large-v3",
    "mistral": "voxtral-mini-latest",
    "openrouter": "openai/whisper-large-v3",
    "custom": "whisper-1",
}
TRANSCRIBE_ENDPOINTS = {
    "openai": "https://api.openai.com/v1/audio/transcriptions",
    "groq": "https://api.groq.com/openai/v1/audio/transcriptions",
    "mistral": "https://api.mistral.ai/v1/audio/transcriptions",
    "openrouter": "https://openrouter.ai/api/v1/audio/transcriptions",
}
DEFAULT_SYSTEM_PROMPT = (
    "Ti chiami NOKK. Sei un assistente AI: presentati come NOKK quando ti "
    "chiedono il tuo nome e rispondi con chiarezza e precisione."
)
MAX_SYSTEM_PROMPT_LENGTH = 10000
MAX_WAKE_PHRASE_LENGTH = 40
MAX_TRANSCRIBE_MODEL_LENGTH = 120
MAX_HUB_STREAM_URL_LENGTH = 500
MAX_HUB_STREAM_NAME_LENGTH = 60
MAX_GODS_EYE_URL_LENGTH = 300
WAKE_WINDOW_MIN = 2
WAKE_WINDOW_MAX = 15
WAKE_WINDOW_DEFAULT = 5
APP_DIR = Path(__file__).resolve().parent
PROVIDERS = {
    "openai", "anthropic", "google", "openrouter",
    "mistral", "ollama", "groq", "deepseek", "xai", "custom",
}
OPENAI_COMPATIBLE_ENDPOINTS = {
    "openai": "https://api.openai.com/v1/chat/completions",
    "mistral": "https://api.mistral.ai/v1/chat/completions",
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "deepseek": "https://api.deepseek.com/v1/chat/completions",
    "xai": "https://api.x.ai/v1/chat/completions",
    "ollama": "http://localhost:11434/v1/chat/completions",
}
OPENAI_COMPATIBLE_PROVIDERS = set(OPENAI_COMPATIBLE_ENDPOINTS) | {
    "openrouter", "custom",
}
# Ollama gira in locale: non richiede una chiave API.
API_KEY_OPTIONAL_PROVIDERS = {"ollama"}
MAX_BASE_URL_LENGTH = 300
BASE_URL_PATTERN = re.compile(
    r"^https?://([A-Za-z0-9.-]+|\[[0-9a-fA-F:]+\])(:[0-9]{1,5})?"
    r"(/[A-Za-z0-9._~%+-]+)*$"
)
LOOPBACK_BASE_URL_PATTERN = re.compile(
    r"^http://(localhost|127\.0\.0\.1|\[::1\])(:[0-9]{1,5})?(/|$)"
)
OPENROUTER_FREE_MODEL = "openrouter/free"
MODEL_PATTERN = re.compile(r"^[A-Za-z0-9._:/-]{1,120}$")
def _env_int(name, default, minimum=1, maximum=1000):
    """Legge un intero positivo dall'ambiente, con default e limiti."""
    raw = os.environ.get(name, "")
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, value))


# Tetti di passaggi e chiamate: alti ma non infiniti, così un ciclo di
# strumenti non blocca la conversazione. Configurabili da ambiente.
MAX_TOOL_ROUNDS = _env_int("NOKK_MAX_TOOL_ROUNDS", 20)
MAX_CODE_TOOL_ROUNDS = _env_int("NOKK_MAX_CODE_TOOL_ROUNDS", 30)
MAX_TOOL_CALLS_PER_RESPONSE = _env_int("NOKK_MAX_TOOL_CALLS_PER_RESPONSE", 8)
RECENT_USER_MESSAGES_FOR_ROUTING = 6
COMMAND_TIMEOUT_SECONDS = 300
MAX_COMMAND_OUTPUT = 60000
MAX_TELEGRAM_MESSAGE_LENGTH = 12000
MAX_TELEGRAM_REPLY_LENGTH = 4000
MAX_TELEGRAM_CAPTION = 1024
TELEGRAM_PAIRING_TTL_SECONDS = 600
TELEGRAM_REMINDER_DEFAULT_TIME = "07:00"
TELEGRAM_REMINDER_WINDOW_SECONDS = 15 * 60
TELEGRAM_REMINDER_TIMEZONE = "Europe/Rome"
TELEGRAM_REMINDER_TIME_PATTERN = re.compile(r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
BRIEFING_DEFAULT_TIME = "07:00"
BRIEFING_TIME_PATTERN = re.compile(r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
CHAT_MODES = {
    "codice": (
        "The user picked the senior developer mode. Answer like an experienced "
        "software engineer: read the relevant code before suggesting changes, "
        "point out risks and trade-offs, and prefer small, verifiable steps. "
        "Use terminal tools only when they are enabled and the user asks for a "
        "change or an inspection."
    ),
    "studio": (
        "The user picked the study mode. Explain clearly and step by step, at "
        "the level of a student, with short examples. When the question concerns "
        "school subjects, use the saved timetable and planner data to stay "
        "consistent with the user's schedule."
    ),
    "analista": (
        "The user picked the analyst mode. Work on numbers, tables and data: "
        "state the assumptions, show the calculation, and point out what the "
        "data cannot tell."
    ),
}
TELEGRAM_BOT_COMMANDS = (
    {"command": "briefing", "description": "Briefing di oggi"},
    {"command": "oggi", "description": "Materie di oggi"},
    {"command": "orario", "description": "Orario settimanale completo"},
    {"command": "data", "description": "Data e ora correnti"},
    {"command": "compiti", "description": "Compiti e verifiche aperte"},
    {"command": "nuova", "description": "Azzera la chat e riparte da zero"},
    {"command": "pipeline", "description": "Pipeline tra bot: idee, sviluppo, report"},
    {"command": "scegli", "description": "Scegli l'idea da sviluppare"},
    {"command": "nota", "description": "Salva una nota rapida"},
    {"command": "focus", "description": "Avvia o ferma la concentrazione"},
    {"command": "digest", "description": "Riepilogo di oggi"}, {"command": "musica", "description": "Musica in Cicada: /musica playlist, pausa, statistiche"}, {"command": "circolari", "description": "Circolari della scuola su Telegram"}, {"command": "github", "description": "Report settimanale di repo GitHub interessanti"},
)
TELEGRAM_WEEKDAYS = (
    "lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato",
    "domenica",
)
TELEGRAM_MONTHS = (
    "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
    "agosto", "settembre", "ottobre", "novembre", "dicembre",
)
TELEGRAM_WEEKDAY_PATTERN = re.compile(
    r"(?i)\b(luned[ìi]|marted[ìi]|mercoled[ìi]|gioved[ìi]|venerd[ìi]|"
    r"sabato|domenica)\b"
)
ALERT_DISK_PERCENT_DEFAULT = 90
ALERT_MEMORY_PERCENT_DEFAULT = 92
ALERT_PERCENT_MIN = 50
ALERT_PERCENT_MAX = 99
ALERT_COOLDOWN_SECONDS = 6 * 60 * 60
MAX_WEATHER_CITY_LENGTH = 80
WEATHER_CACHE_SECONDS = 15 * 60
WEATHER_TIMEZONE = "Europe/Rome"
WEATHER_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
WEATHER_RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
WEATHER_RETRY_SECONDS = 2.0
WEATHER_BACKUP_GEOCODE_URL = "https://nominatim.openstreetmap.org/search"
WEATHER_BACKUP_FORECAST_URL = (
    "https://api.met.no/weatherapi/locationforecast/2.0/compact"
)
WEATHER_USER_AGENT = "NOKK personal assistant (https://github.com/MrFranz2010/ai)"
WEATHER_BACKUP_DESCRIPTIONS = {
    "clearsky": "sereno",
    "fair": "poco nuvoloso",
    "partlycloudy": "parzialmente nuvoloso",
    "cloudy": "nuvoloso",
    "fog": "nebbia",
    "lightrain": "pioggia debole",
    "rain": "pioggia",
    "heavyrain": "pioggia forte",
    "lightrainshowers": "rovesci deboli",
    "rainshowers": "rovesci",
    "heavyrainshowers": "rovesci forti",
    "lightsleet": "nevischio debole",
    "sleet": "nevischio",
    "lightsnow": "neve debole",
    "snow": "neve",
    "heavysnow": "neve forte",
    "lightrainandthunder": "temporale debole",
    "rainandthunder": "temporale",
    "snowandthunder": "temporale con neve",
}


WEATHER_DESCRIPTIONS = {
    0: "sereno",
    1: "prevalentemente sereno",
    2: "parzialmente nuvoloso",
    3: "nuvoloso",
    45: "nebbia",
    48: "nebbia con brina",
    51: "pioviggine debole",
    53: "pioviggine",
    55: "pioviggine intensa",
    61: "pioggia debole",
    63: "pioggia",
    65: "pioggia forte",
    71: "neve debole",
    73: "neve",
    75: "neve forte",
    80: "rovesci deboli",
    81: "rovesci",
    82: "rovesci forti",
    95: "temporale",
    96: "temporale con grandine",
    99: "temporale forte",
}
WORKFLOW_SCHEDULE_WINDOW_SECONDS = 15 * 60
WORKFLOW_TIMEZONE = "Europe/Rome"


def _local_now(timezone_name=TELEGRAM_REMINDER_TIMEZONE):
    if ZoneInfo is not None:
        try:
            return datetime.datetime.now(ZoneInfo(timezone_name))
        except Exception:
            pass
    return datetime.datetime.now().astimezone()


def current_datetime_data(now=None):
    now = now or _local_now()
    return {
        "iso": now.replace(microsecond=0).isoformat(),
        "date": now.date().isoformat(),
        "time": now.strftime("%H:%M:%S"),
        "weekday": TELEGRAM_WEEKDAYS[now.weekday()],
        "timezone": TELEGRAM_REMINDER_TIMEZONE,
    }


def build_current_datetime_context(now=None):
    now = now or _local_now()
    date_label = (
        f"{TELEGRAM_WEEKDAYS[now.weekday()]} {now.day} "
        f"{TELEGRAM_MONTHS[now.month - 1]} {now.year}"
    )
    return (
        "Contesto temporale obbligatorio: oggi è "
        f"{date_label} (data ISO {now.date().isoformat()}), ora locale "
        f"{now.strftime('%H:%M')} nel fuso {TELEGRAM_REMINDER_TIMEZONE}. "
        "Usa sempre questa data per riferimenti a oggi, domani, ieri, giorni "
        "della settimana, scadenze e anni. Non usare anni passati e non "
        "dedurre la data dal modello. Se serve verificarla, usa "
        "get_app_data con section=datetime."
    )


def build_self_awareness_context(
    active_config=None, mode=None, mcp_tools=None, active_jobs=None,
):
    """Describe NOKK's identity, runtime state and limits without overclaiming."""
    config = active_config if isinstance(active_config, dict) else {}
    provider = config.get("provider") or "non configurato"
    model = config.get("model") or "non configurato"
    mode_label = mode if mode in CHAT_MODES else "predefinita"
    status = [
        f"provider {provider}",
        f"modello {model}",
        f"modalità {mode_label}",
    ]
    if isinstance(active_jobs, int) and active_jobs >= 0:
        status.append(f"{active_jobs} attività attive")
    capabilities = ["conversazione e analisi del testo"]
    capabilities.append(
        "allegati testuali e immagini quando il provider li supporta"
    )
    if config.get("app_tools_enabled", True):
        capabilities.append(
            "strumenti NOKK per calendario, attività, procedure, ricerca web, "
            "lettura di pagine ed esportazione di file"
        )
        capabilities.append(
            "lettura del tuo codice sorgente e apertura di pull request"
            if globals().get("GITHUB_TOKEN")
            else "lettura del tuo codice sorgente"
        )
    approval_mode = config.get("approval_mode")
    if config.get("terminal_enabled"):
        approval_label = {
            "auto_readonly": "automatica per i comandi di sola lettura",
            "auto": "assente: ogni comando viene eseguito senza conferma",
        }.get(approval_mode, "manuale")
        environment = (
            "Il terminale è abilitato nella cartella "
            f"{config.get('workspace') or 'configurata'}, con approvazione "
            f"{approval_label}."
        )
        capabilities.append("esecuzione di comandi nel terminale")
        if approval_mode == "auto":
            capabilities.append(
                "lettura e scrittura di qualsiasi file, clonazione di repository, "
                "installazione di pacchetti di sistema e build o avvio di "
                "applicazioni senza conferme"
            )
    elif config.get("local_terminal"):
        environment = (
            "Il terminale del server è disattivato. Il client NOKK è collegato "
            "dal computer dell'utente e può eseguire i comandi locali proposti "
            "in blocchi nokk-run."
        )
        capabilities.append(
            "esecuzione di comandi sul computer locale tramite il client NOKK"
        )
    else:
        environment = "Il terminale non è disponibile in questa sessione."
    if mcp_tools:
        mcp_count = len(mcp_tools)
        mcp_label = f"{mcp_count} strument{'o' if mcp_count == 1 else 'i'} MCP"
        capabilities.append(f"{mcp_label} configurati")
        environment += f" Sono presenti {mcp_label}."
    if not config.get("app_tools_enabled", True):
        environment += " Gli strumenti NOKK sono disabilitati."
    return (
        "Consapevolezza operativa di NOKK. Sei NOKK, un assistente AI eseguito "
        "come software: non sei una persona e non hai corpo, sensi, emozioni o "
        "esperienze dirette. Il provider e il modello indicati sotto eseguono le "
        "risposte, ma non sono la tua identità. Conosci solo ciò che ricevi nella "
        "conversazione, nella configurazione e nei risultati degli strumenti.\n"
        f"Stato corrente: {', '.join(status)}.\n"
        f"Capacità disponibili in questa sessione: {', '.join(capabilities)}.\n"
        f"Ambiente: {environment}\n"
        "Limiti: non hai memoria persistente oltre ai messaggi forniti e ai "
        "metadati delle attività; non percepire file, rete o dispositivi senza "
        "uno strumento; non affermare di aver eseguito un'azione finché il "
        "risultato dello strumento non lo conferma. Se ti chiedono chi sei o cosa "
        "puoi fare, usa queste informazioni e non inventare capacità."
    )


def build_current_datetime_message(now=None):
    now = now or _local_now()
    date_label = (
        f"{TELEGRAM_WEEKDAYS[now.weekday()]} {now.day} "
        f"{TELEGRAM_MONTHS[now.month - 1]} {now.year}"
    )
    return (
        f"📅 Oggi è {date_label}.\n"
        f"🕒 Ora locale: {now.strftime('%H:%M')} "
        f"({TELEGRAM_REMINDER_TIMEZONE})."
    )

SERPER_API_KEY = os.environ.get("SERPER_API_KEY", "").strip()
SERPER_SEARCH_URL = os.environ.get(
    "SERPER_SEARCH_URL", "https://google.serper.dev/search"
).rstrip("/")
EXA_API_KEY = os.environ.get("EXA_API_KEY", "").strip()
EXA_SEARCH_URL = os.environ.get(
    "EXA_SEARCH_URL", "https://api.exa.ai/search"
).rstrip("/")
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "").strip()
TAVILY_SEARCH_URL = os.environ.get(
    "TAVILY_SEARCH_URL", "https://api.tavily.com/search"
).rstrip("/")
DUCKDUCKGO_SEARCH_URL = os.environ.get(
    "DUCKDUCKGO_SEARCH_URL", "https://html.duckduckgo.com/html/"
)
BING_SEARCH_URL = os.environ.get(
    "BING_SEARCH_URL", "https://www.bing.com/search"
)
YAHOO_SEARCH_URL = os.environ.get(
    "YAHOO_SEARCH_URL", "https://search.yahoo.com/search"
)
# Bing variable results across requests: retry with other parameters.
BING_SEARCH_VARIANTS = (
    {"mkt": "it-IT", "setlang": "it"},
    {"cc": "IT", "count": "20"},
)
BING_RETRY_DELAY = 0.5
WIKIPEDIA_SEARCH_URL = os.environ.get(
    "WIKIPEDIA_SEARCH_URL", "https://it.wikipedia.org/w/api.php"
)
WIKIPEDIA_BASE_URL = os.environ.get(
    "WIKIPEDIA_BASE_URL", "https://it.wikipedia.org/wiki/"
)
MAX_SEARCH_QUERY_LENGTH = 400
MAX_SEARCH_RESULTS = 8
DEFAULT_SEARCH_RESULTS = 5
SEARCH_CACHE_TTL_SECONDS = 600
MAX_SEARCH_CACHE_ENTRIES = 128
SEARCH_CACHE = {}
SEARCH_CACHE_LOCK = threading.Lock()
MAX_FETCH_BYTES = 2_000_000
MAX_FETCH_CHARS = 20_000
DEFAULT_FETCH_CHARS = 12_000

GOOGLE_OAUTH_AUTH_URL = os.environ.get(
    "GOOGLE_OAUTH_AUTH_URL",
    "https://accounts.google.com/o/oauth2/v2/auth",
)
GOOGLE_OAUTH_TOKEN_URL = os.environ.get(
    "GOOGLE_OAUTH_TOKEN_URL", "https://oauth2.googleapis.com/token"
)
GOOGLE_CALENDAR_API_URL = os.environ.get(
    "GOOGLE_CALENDAR_API_URL", "https://www.googleapis.com/calendar/v3"
).rstrip("/")
GOOGLE_CALENDAR_SCOPE = "https://www.googleapis.com/auth/calendar.events"
GOOGLE_OAUTH_REDIRECT_URI = os.environ.get(
    "GOOGLE_OAUTH_REDIRECT_URI", ""
).strip()
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
GOOGLE_OAUTH_STATE_TTL_SECONDS = 600
GOOGLE_ACCESS_TOKEN_MARGIN_SECONDS = 60
MAX_GOOGLE_CALENDAR_RESULTS = 50
MAX_GOOGLE_CALENDAR_DESCRIPTION = 2000
GOOGLE_CALENDAR_ID_PATTERN = re.compile(r"^[A-Za-z0-9@._+#-]{1,256}$")
GOOGLE_EVENT_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,1024}$")

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
GITHUB_REPOSITORY = os.environ.get("GITHUB_REPOSITORY", "MrFranz2010/ai").strip()
GITHUB_BASE_BRANCH = os.environ.get("GITHUB_BASE_BRANCH", "main").strip()
GITHUB_API_URL = os.environ.get(
    "GITHUB_API_URL", "https://api.github.com"
).rstrip("/")
GITHUB_REPOSITORY_PATTERN = re.compile(
    r"^[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}$"
)
GIT_BRANCH_PATTERN = re.compile(r"^[A-Za-z0-9._/-]{1,120}$")
MAX_REPOSITORY_READ_BYTES = 120_000
MAX_PULL_REQUEST_FILES = 20
MAX_PULL_REQUEST_FILE_BYTES = 200_000
PROTECTED_REPOSITORY_NAMES = frozenset({
    "config.json", "workflows.json", "planner.json", "telegram.json",
    "chats.json", "memories.json", "shared_memory.json", "jobs.json",
})
EXCLUDED_REPOSITORY_PARTS = frozenset({
    ".git", ".venv", "__pycache__", "node_modules",
})
if os.environ.get("AI_CONFIG_FILE"):
    CONFIG_FILE = Path(os.environ["AI_CONFIG_FILE"]).expanduser()
elif os.name == "nt":
    CONFIG_ROOT = Path(
        os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming"
    )
    CONFIG_FILE = CONFIG_ROOT / "assistente-ai" / "config.json"
else:
    xdg_config_home = os.environ.get("XDG_CONFIG_HOME")
    if xdg_config_home and Path(xdg_config_home).is_absolute():
        CONFIG_ROOT = Path(xdg_config_home)
    else:
        CONFIG_ROOT = Path.home() / ".config"
    CONFIG_FILE = CONFIG_ROOT / "assistente-ai" / "config.json"
WORKFLOWS_FILE = CONFIG_FILE.with_name("workflows.json")
PLANNER_FILE = CONFIG_FILE.with_name("planner.json")
USAGE_FILE = CONFIG_FILE.with_name("usage.json")
PUSH_FILE = CONFIG_FILE.with_name("push.json")
TELEGRAM_FILE = CONFIG_FILE.with_name("telegram.json")
ENVIRONMENT_FILE = CONFIG_FILE.with_name("env.json")
environment_values = env_service.load_env_file(ENVIRONMENT_FILE)
environment_lock = threading.Lock()
GOOGLE_CALENDAR_FILE = CONFIG_FILE.with_name("google_calendar.json")
API_FILE = CONFIG_FILE.with_name("api.json")
HUB_FILE = CONFIG_FILE.with_name("hub.json")
AUTH_FILE = CONFIG_FILE.with_name("nokk-auth.json")
AUTH = web_auth.AuthGate(
    state_file=lambda: AUTH_FILE,
    username=WEB_USERNAME,
    env_password=WEB_PASSWORD,
)
if HOST not in LOOPBACK_HOSTS and not AUTH.enabled:
    print(
        "NOKK_HOST non locale richiede una password: ascolto solo su 127.0.0.1. "
        "Imposta la password da Impostazioni → Sicurezza o con NOKK_PASSWORD.",
        flush=True,
    )
    HOST = "127.0.0.1"
PUBLIC_AUTH_PATHS = frozenset({
    "/login", "/login.css", "/login.js", "/favicon.svg",
    "/api/health", "/api/login", "/api/logout", "/api/session",
    "/api/setup",
})
API_PREFIX = "/api/v1/"
API_CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, X-API-Key, Authorization",
    "Access-Control-Max-Age": "600",
}
config_lock = threading.Lock()
telegram_lock = threading.Lock()
telegram_stop_event = threading.Event()
telegram_polling_thread = None
telegram_reminder_thread = None
telegram_reminder_sent_day = None
telegram_pairing = None
user_memory_loader = None
user_memory_saver = None
workflow_scheduler_thread = None
workflow_scheduler_stop_event = threading.Event()
usage_lock = threading.Lock()
push_lock = threading.Lock()
telegram_conversations = {}
telegram_conversations_lock = threading.Lock()
TELEGRAM_TOKEN_PATTERN = re.compile(r"^[0-9]+:[A-Za-z0-9_-]{20,}$")
IMAGE_MIME_TYPES = {"image/png", "image/jpeg", "image/webp", "image/gif"}
TEXT_ATTACHMENT_NAMES = {
    ".txt", ".md", ".csv", ".json", ".log", ".py", ".js", ".ts",
    ".html", ".css", ".xml", ".yaml", ".yml", ".toml", ".ini", ".sql",
    ".sh",
}


def load_usage_file():
    try:
        usage_path = user_state.path("usage.json", USAGE_FILE)
        if os.name != "nt":
            os.chmod(usage_path, 0o600)
        with usage_path.open("r", encoding="utf-8") as usage_file:
            saved = json.load(usage_file)
    except FileNotFoundError:
        return {"version": 1, "days": {}}
    except (OSError, json.JSONDecodeError):
        return {"version": 1, "days": {}}
    days = saved.get("days") if isinstance(saved, dict) else None
    if not isinstance(days, dict):
        return {"version": 1, "days": {}}
    clean = {}
    for day_key, day in days.items():
        if (
            not isinstance(day_key, str)
            or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day_key)
            or not isinstance(day, dict)
        ):
            continue
        clean[day_key] = {
            key: max(0, int(day.get(key, 0)))
            for key in ("input", "output", "total", "requests")
            if isinstance(day.get(key, 0), (int, float))
        }
    return {"version": 1, "days": clean}


def usage_today(now=None):
    now = now or datetime.datetime.now()
    with usage_lock:
        day = dict(usage["days"].get(now.strftime("%Y-%m-%d")) or {})
    with config_lock:
        budget = config.get("daily_token_budget", 0)
    return {
        "date": now.strftime("%Y-%m-%d"),
        "input": int(day.get("input", 0)),
        "output": int(day.get("output", 0)),
        "total": int(day.get("total", 0)),
        "requests": int(day.get("requests", 0)),
        "budget": int(budget or 0),
    }


def record_token_usage(provider, model, usage_data):

    day_key = datetime.datetime.now().strftime("%Y-%m-%d")
    with usage_lock:
        days = add_to_day(usage.get("days", {}), day_key, usage_data)
        days = {
            key: value for key, value in sorted(days.items())[-90:]
        }
        updated = {"version": 1, "days": days}
        try:
            save_json_file(user_state.path("usage.json", USAGE_FILE), updated)
        except OSError as error:
            print(f"Consumi non salvati: {error}")
            return
        usage.clear()
        usage.update(updated)


def estimate_token_usage(messages, reply=""):
    return estimate_usage(messages, reply)


def daily_token_budget_exceeded():
    current = usage_today()
    return current["budget"] > 0 and current["total"] >= current["budget"]


def load_push_file():
    try:
        with user_state.path("push.json", PUSH_FILE).open("r", encoding="utf-8") as push_file:
            saved = json.load(push_file)
    except (OSError, json.JSONDecodeError):
        return {"version": 1, "vapid": {}, "subscriptions": [], "sent": {}}
    subscriptions = (saved.get("subscriptions") if isinstance(saved, dict) else None) or []
    vapid = saved.get("vapid") if isinstance(saved, dict) else {}
    sent = saved.get("sent") if isinstance(saved, dict) else {}
    return {
        "version": 1,
        "vapid": vapid if isinstance(vapid, dict) else {},
        "subscriptions": [
            item for item in subscriptions
            if isinstance(item, dict) and isinstance(item.get("endpoint"), str)
        ][:20],
        "sent": sent if isinstance(sent, dict) else {},
    }


def _save_push_state(updated):
    # I token FCM vivono nello stesso file: un salvataggio Web Push non li tocca.
    if "fcm_devices" not in updated:
        try:
            stored = json.loads(
                user_state.path("push.json", PUSH_FILE).read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            stored = {}
        updated["fcm_devices"] = stored.get("fcm_devices") or []
    try:
        save_json_file(user_state.path("push.json", PUSH_FILE), updated)
    except OSError as error:
        print(f"Notifiche push non salvate: {error}")
        return
    push.clear()
    push.update(updated)


def push_public_info():
    with push_lock:
        updated = {
            "version": 1,
            "vapid": dict(push.get("vapid") or {}),
            "subscriptions": list(push.get("subscriptions") or []),
            "sent": dict(push.get("sent") or {}),
        }
        if not updated["vapid"].get("private"):
            try:
                public_key, private_pem = generate_vapid()
            except RuntimeError as error:
                raise ValueError(str(error)) from error
            updated["vapid"] = {
                "public": public_key,
                "private": private_pem,
            }
            _save_push_state(updated)
        elif not updated["vapid"].get("public"):
            updated["vapid"]["public"] = public_key_from_private(
                updated["vapid"]["private"]
            )
            _save_push_state(updated)
        return {
            "public_key": updated["vapid"]["public"],
            "subscriptions": len(updated["subscriptions"]),
        }


def register_push_subscription(data):
    subscription = data.get("subscription") if isinstance(data, dict) else None
    if not isinstance(subscription, dict):
        raise ValueError("Sottoscrizione push non valida.")
    endpoint = subscription.get("endpoint")
    keys = subscription.get("keys")
    if (
        not isinstance(endpoint, str)
        or not endpoint.startswith("https://")
        or len(endpoint) > 2000
        or not isinstance(keys, dict)
        or not isinstance(keys.get("p256dh"), str)
        or not isinstance(keys.get("auth"), str)
    ):
        raise ValueError("Sottoscrizione push non valida.")
    entry = {
        "endpoint": endpoint,
        "keys": {"p256dh": keys["p256dh"], "auth": keys["auth"]},
    }
    with push_lock:
        subs = [
            item for item in push.get("subscriptions") or []
            if item.get("endpoint") != endpoint
        ]
        subs.append(entry)
        updated = {
            "version": 1,
            "vapid": dict(push.get("vapid") or {}),
            "subscriptions": subs[-20:],
            "sent": dict(push.get("sent") or {}),
        }
        _save_push_state(updated)
    return {"ok": True, "subscriptions": len(subs[-20:])}


def unregister_push_subscription(data):
    endpoint = data.get("endpoint") if isinstance(data, dict) else None
    with push_lock:
        subs = [
            item for item in push.get("subscriptions") or []
            if item.get("endpoint") != endpoint
        ]
        updated = {
            "version": 1,
            "vapid": dict(push.get("vapid") or {}),
            "subscriptions": subs,
            "sent": dict(push.get("sent") or {}),
        }
        _save_push_state(updated)
    return {"ok": True, "subscriptions": len(subs)}


def _send_push_notification(title, body, tag=None):
    with config_lock:
        if not config.get("notifications_enabled"):
            return 0
    with push_lock:
        private_pem = (push.get("vapid") or {}).get("private")
        subscriptions = [item.copy() for item in push.get("subscriptions") or []]
    if not private_pem or not subscriptions:
        return 0
    payload = {"title": title, "body": body, "tag": tag or "nokk"}
    dead = []
    delivered = 0
    for subscription in subscriptions:
        try:
            if send_push(subscription, payload, private_pem, "mailto:nokk@localhost"):
                delivered += 1
            else:
                dead.append(subscription.get("endpoint"))
        except Exception as error:
            print(f"Notifica push non riuscita: {error}")
    if dead:
        with push_lock:
            updated = {
                "version": 1,
                "vapid": dict(push.get("vapid") or {}),
                "subscriptions": [
                    item for item in push.get("subscriptions") or []
                    if item.get("endpoint") not in dead
                ],
                "sent": dict(push.get("sent") or {}),
            }
            _save_push_state(updated)
    return delivered


def _maybe_send_push_reminders(now=None):
    """Send due reminders over Web Push even without Telegram."""
    now = now or datetime.datetime.now()
    with push_lock:
        subscriptions = bool(push.get("subscriptions"))
    if not subscriptions:
        return False
    with config_lock:
        if not config.get("notifications_enabled"):
            return False
    today = now.strftime("%Y-%m-%d")
    reminders = build_task_reminders(now, _telegram_planner_tasks())
    reminders.extend(_build_due_soon_reminders(now, _telegram_planner_tasks()))
    delivered = False
    for reminder in reminders:
        key = str(reminder.get("key") or "")
        if not key:
            continue
        with push_lock:
            if (push.get("sent") or {}).get(key) == today:
                continue
        if _send_push_notification("NOKK · promemoria", reminder["message"], key):
            delivered = True
            with push_lock:
                sent = {
                    item_key: value
                    for item_key, value in (push.get("sent") or {}).items()
                    if value == today
                }
                sent[key] = today
                updated = {
                    "version": 1,
                    "vapid": dict(push.get("vapid") or {}),
                    "subscriptions": list(push.get("subscriptions") or []),
                    "sent": sent,
                }
                _save_push_state(updated)
    return delivered


def load_planner_file():
    try:
        if os.name != "nt":
            os.chmod(PLANNER_FILE, 0o600)
        with PLANNER_FILE.open("r", encoding="utf-8") as planner_file:
            saved = json.load(planner_file)
    except FileNotFoundError:
        return default_planner()
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(
            f"Impossibile leggere calendario e attività {PLANNER_FILE}: {error}"
        ) from error
    try:
        return validate_planner(saved)
    except ValueError as error:
        raise RuntimeError(f"File calendario e attività non valido: {error}") from error


def load_workflows_file():
    try:
        workflows_path = user_state.path("workflows.json", WORKFLOWS_FILE)
        if os.name != "nt":
            os.chmod(workflows_path, 0o600)
        with workflows_path.open("r", encoding="utf-8") as workflows_file:
            saved = json.load(workflows_file)
    except FileNotFoundError:
        return []
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(
            f"Impossibile leggere il file delle procedure {WORKFLOWS_FILE}: {error}"
        ) from error
    try:
        return validate_workflows(saved)
    except ValueError as error:
        raise RuntimeError(
            f"File delle procedure non valido: {error}"
        ) from error


def collect_models(provider, model, models=None):
    """Return the saved model of every provider, updated for the active one."""
    if models is None:
        models = {}
    if not isinstance(models, dict):
        raise ValueError(
            "Archivio dei modelli non valido nel file di configurazione."
        )
    saved = {}
    for name, value in models.items():
        if name not in PROVIDERS or not isinstance(value, str):
            continue
        if MODEL_PATTERN.fullmatch(value.strip()):
            saved[name] = value.strip()
    if isinstance(model, str) and model.strip():
        saved[provider] = model.strip()
    return saved


class _PageTextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.parts = []
        self._skip_depth = 0
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in {"script", "style", "noscript", "template", "svg"}:
            self._skip_depth += 1
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in {"script", "style", "noscript", "template", "svg"}:
            self._skip_depth = max(0, self._skip_depth - 1)
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._skip_depth:
            return
        if self._in_title:
            self.title += data
        else:
            self.parts.append(data)


def _validate_public_url(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 2048:
        raise ValueError("URL non valido o troppo lungo.")
    parts = urlsplit(value.strip())
    if parts.scheme not in {"http", "https"}:
        raise ValueError("Sono ammessi solo URL http e https.")
    if parts.username or parts.password:
        raise ValueError("Gli URL con credenziali non sono ammessi.")
    host = parts.hostname
    if not host:
        raise ValueError("L'URL non contiene un host valido.")
    try:
        port = parts.port or (443 if parts.scheme == "https" else 80)
    except ValueError:
        raise ValueError("La porta dell'URL non è valida.") from None
    if port not in {80, 443}:
        raise ValueError("Sono ammesse solo le porte 80 e 443.")
    lowered = host.lower()
    if (
        lowered == "localhost"
        or lowered.endswith(".local")
        or lowered.endswith(".internal")
        or lowered.endswith(".localhost")
        or lowered.endswith(".home.arpa")
    ):
        raise ValueError("Gli indirizzi locali non sono ammessi.")
    try:
        addresses = {
            info[4][0].split("%", 1)[0]
            for info in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        }
    except (socket.gaierror, OSError):
        raise ValueError("Impossibile risolvere l'host dell'URL.") from None
    if not addresses:
        raise ValueError("Impossibile risolvere l'host dell'URL.")
    for address in addresses:
        try:
            ip = ipaddress.ip_address(address)
        except ValueError:
            raise ValueError("L'host dell'URL non è valido.") from None
        if (
            not ip.is_global
            or ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        ):
            raise ValueError("Gli indirizzi di rete privati non sono ammessi.")
    path = parts.path or "/"
    return urlunsplit((parts.scheme, parts.netloc, path, parts.query, ""))


class _SafeRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validate_public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_url(url, max_chars=DEFAULT_FETCH_CHARS):
    clean_url = _validate_public_url(url)
    if isinstance(max_chars, bool) or not isinstance(max_chars, int):
        raise ValueError("Numero di caratteri non valido.")
    max_chars = max(1000, min(max_chars, MAX_FETCH_CHARS))
    request = Request(
        clean_url,
        headers={
            "User-Agent": "NOKK/1.0 (personal assistant; +https://github.com/MrFranz2010/ai)",
            "Accept": "text/html,application/xhtml+xml,text/plain,application/json;",
        },
    )
    opener = build_opener(_SafeRedirectHandler())
    try:
        with opener.open(request, timeout=10) as response:
            final_url = _validate_public_url(response.geturl())
            content_type = response.headers.get_content_type()
            if content_type not in {
                "text/html", "application/xhtml+xml", "text/plain",
                "application/json", "text/xml", "application/xml",
                "text/markdown",
            }:
                raise ValueError(
                    "Il contenuto della pagina non è testo leggibile "
                    f"({content_type})."
                )
            charset = response.headers.get_content_charset() or "utf-8"
            raw = response.read(MAX_FETCH_BYTES + 1)
            if len(raw) > MAX_FETCH_BYTES:
                raise ValueError("La pagina è troppo grande da leggere.")
    except HTTPError as error:
        error.close()
        raise ValueError(
            f"La pagina ha restituito un errore HTTP {error.code}."
        ) from None
    except URLError as error:
        raise ValueError("Impossibile raggiungere la pagina richiesta.") from error
    except (OSError, TimeoutError):
        raise ValueError("Timeout durante la lettura della pagina.") from None
    try:
        decoded = raw.decode(charset, errors="replace")
    except LookupError:
        decoded = raw.decode("utf-8", errors="replace")
    title = ""
    if content_type in {"text/html", "application/xhtml+xml"}:
        parser = _PageTextParser()
        try:
            parser.feed(decoded)
            parser.close()
        except Exception:
            pass
        title = re.sub(r"\s+", " ", parser.title).strip()[:300]
        text = " ".join(parser.parts)
    else:
        text = decoded
    text = re.sub(r"\s+", " ", html.unescape(text)).strip()
    if not text:
        raise ValueError("La pagina non contiene testo leggibile.")
    truncated = len(text) > max_chars
    return {
        "url": final_url,
        "title": title,
        "text": text[:max_chars],
        "truncated": truncated,
    }


def _repository_target(relative, want_directory=False, must_exist=True):
    """Validate a repository-relative path and resolve it inside APP_DIR."""
    if not isinstance(relative, str):
        raise ValueError("Percorso del repository non valido.")
    relative = relative.strip().replace("\\", "/")
    if len(relative) > 300 or relative.startswith("/") or "\x00" in relative:
        raise ValueError("Percorso del repository non valido.")
    parts = [part for part in relative.split("/") if part not in {"", "."}]
    if any(part == ".." for part in parts):
        raise ValueError("Il percorso deve restare dentro il repository.")
    if any(part in EXCLUDED_REPOSITORY_PARTS for part in parts):
        raise ValueError("Questa cartella del repository non è accessibile.")
    if parts and (
        parts[-1] in PROTECTED_REPOSITORY_NAMES
        or parts[-1].startswith(".env")
        or parts[-1].endswith((".pyc", ".pem", ".key"))
    ):
        raise ValueError("Questo file contiene dati riservati e non è accessibile.")
    if not parts and not want_directory:
        raise ValueError("Indica un file del repository.")
    root = APP_DIR.resolve()
    target = (root / Path(*parts)).resolve() if parts else root
    if target != root and root not in target.parents:
        raise ValueError("Il percorso deve restare dentro il repository.")
    if target in {
        path.resolve()
        for path in (CONFIG_FILE, WORKFLOWS_FILE, PLANNER_FILE, TELEGRAM_FILE)
    }:
        raise ValueError("Questo file contiene dati riservati e non è accessibile.")
    if want_directory:
        if must_exist and not target.is_dir():
            raise ValueError("Cartella del repository non trovata.")
    elif must_exist and not target.is_file():
        raise ValueError("File del repository non trovato.")
    return target, "/".join(parts)


def list_repository_files(directory=""):
    target, normalized = _repository_target(
        directory or "", want_directory=True,
    )
    files = []
    directories = []
    truncated = False
    for entry in sorted(target.iterdir(), key=lambda item: item.name.lower()):
        name = entry.name
        if (
            name in EXCLUDED_REPOSITORY_PARTS
            or name in PROTECTED_REPOSITORY_NAMES
            or name.startswith(".env")
            or name.endswith((".pyc", ".pem", ".key"))
            or entry.is_symlink()
        ):
            continue
        relative = f"{normalized}/{name}" if normalized else name
        if entry.is_dir():
            directories.append(relative)
        elif entry.is_file():
            files.append(relative)
        else:
            continue
        if len(files) + len(directories) >= 500:
            truncated = True
            break
    return {
        "directory": normalized or ".",
        "directories": directories,
        "files": files,
        "truncated": truncated,
    }


def read_repository_file(path, start_line=1, max_lines=None):
    """Legge un file del repository, a blocchi quando è molto grande."""
    target, normalized = _repository_target(path)
    try:
        content = target.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise ValueError(
            "Il file non è testo UTF-8 e non può essere letto."
        ) from None
    block = repository_reader.read_window(
        content,
        start_line=start_line,
        max_lines=max_lines,
        max_bytes=MAX_REPOSITORY_READ_BYTES,
    )
    return {
        "path": normalized,
        "bytes": target.stat().st_size,
        **block,
    }


def _github_configuration():
    if not GITHUB_TOKEN:
        raise RuntimeError(
            "Auto-modifica non configurata: imposta GITHUB_TOKEN come variabile "
            "d'ambiente del server per creare pull request."
        )
    if not GITHUB_REPOSITORY_PATTERN.fullmatch(GITHUB_REPOSITORY):
        raise RuntimeError(
            "GITHUB_REPOSITORY deve avere il formato owner/repository."
        )
    if (
        not GIT_BRANCH_PATTERN.fullmatch(GITHUB_BASE_BRANCH)
        or ".." in GITHUB_BASE_BRANCH
        or GITHUB_BASE_BRANCH.startswith("/")
        or GITHUB_BASE_BRANCH.endswith("/")
    ):
        raise RuntimeError("GITHUB_BASE_BRANCH non è un branch valido.")


def github_api_request(method, path, payload=None):
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "NOKK-self-update",
        "Content-Type": "application/json",
    }
    request = Request(
        f"{GITHUB_API_URL}{path}",
        data=(
            json.dumps(payload).encode("utf-8")
            if payload is not None else None
        ),
        headers=headers,
        method=method,
    )
    try:
        with urlopen(request, timeout=30) as response:
            body = response.read()
    except HTTPError as error:
        details = error.read(2048).decode("utf-8", errors="replace")
        error.close()
        raise RuntimeError(
            f"GitHub ha rifiutato la richiesta (HTTP {error.code}): "
            f"{details[:500]}"
        ) from None
    except URLError:
        raise RuntimeError(
            "Impossibile raggiungere GitHub. Controlla la connessione."
        ) from None
    except (OSError, TimeoutError):
        raise RuntimeError(
            "Timeout durante la comunicazione con GitHub."
        ) from None
    if not body:
        return {}
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError("GitHub ha restituito una risposta non valida.") from None


def _github_sha(payload, key, label):
    value = payload.get(key) if isinstance(payload, dict) else None
    if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{40,64}", value):
        raise RuntimeError(f"GitHub non ha restituito {label}.")
    return value


def _pull_request_branch_name(title):
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "update"
    return f"nokk/auto-{slug}-{secrets.token_hex(4)}"


def create_self_update_pull_request(title, body="", changes=None):
    """Open a pull request with the requested code changes; never push to base."""
    _github_configuration()
    if not isinstance(title, str) or not title.strip() or len(title) > 200:
        raise ValueError(
            "Il titolo della pull request deve avere da 1 a 200 caratteri."
        )
    title = title.strip()
    if body is None:
        body = ""
    if not isinstance(body, str) or len(body) > 8000:
        raise ValueError(
            "La descrizione della pull request deve avere massimo 8000 caratteri."
        )
    if not isinstance(changes, list) or not 1 <= len(changes) <= MAX_PULL_REQUEST_FILES:
        raise ValueError(
            f"Indica da 1 a {MAX_PULL_REQUEST_FILES} file da modificare."
        )
    file_changes = []
    seen_paths = set()
    for change in changes:
        if not isinstance(change, dict):
            raise ValueError("Ogni modifica deve avere path e content.")
        _, path = _repository_target(change.get("path"), must_exist=False)
        content = change.get("content")
        if not isinstance(content, str):
            raise ValueError(f"Il contenuto di {path} deve essere testo.")
        if len(content.encode("utf-8")) > MAX_PULL_REQUEST_FILE_BYTES:
            raise ValueError(
                f"Il file {path} supera il limite di "
                f"{MAX_PULL_REQUEST_FILE_BYTES} byte."
            )
        if path in seen_paths:
            raise ValueError(f"Il file {path} è indicato più di una volta.")
        seen_paths.add(path)
        file_changes.append((path, content))

    repository_path = f"/repos/{GITHUB_REPOSITORY}"
    base_ref = github_api_request(
        "GET",
        f"{repository_path}/git/ref/heads/"
        f"{quote(GITHUB_BASE_BRANCH, safe='/')}",
    )
    base_sha = _github_sha(
        base_ref.get("object") if isinstance(base_ref, dict) else None,
        "sha",
        "il commit del branch base",
    )
    base_commit = github_api_request(
        "GET", f"{repository_path}/git/commits/{base_sha}"
    )
    base_tree = _github_sha(
        base_commit.get("tree") if isinstance(base_commit, dict) else None,
        "sha",
        "l'albero del branch base",
    )
    tree_entries = []
    for path, content in file_changes:
        blob = github_api_request(
            "POST",
            f"{repository_path}/git/blobs",
            {"content": content, "encoding": "utf-8"},
        )
        tree_entries.append({
            "path": path,
            "mode": "100644",
            "type": "blob",
            "sha": _github_sha(blob, "sha", f"il blob di {path}"),
        })
    tree = github_api_request(
        "POST",
        f"{repository_path}/git/trees",
        {"base_tree": base_tree, "tree": tree_entries},
    )
    new_tree = _github_sha(tree, "sha", "il nuovo albero")
    commit = github_api_request(
        "POST",
        f"{repository_path}/git/commits",
        {"message": title, "tree": new_tree, "parents": [base_sha]},
    )
    commit_sha = _github_sha(commit, "sha", "il nuovo commit")
    branch = _pull_request_branch_name(title)
    github_api_request(
        "POST",
        f"{repository_path}/git/refs",
        {"ref": f"refs/heads/{branch}", "sha": commit_sha},
    )
    pull = github_api_request(
        "POST",
        f"{repository_path}/pulls",
        {
            "title": title,
            "head": branch,
            "base": GITHUB_BASE_BRANCH,
            "body": body.strip(),
        },
    )
    if not isinstance(pull, dict) or not isinstance(pull.get("html_url"), str):
        raise RuntimeError("GitHub non ha restituito il link della pull request.")
    return {
        "ok": True,
        "repository": GITHUB_REPOSITORY,
        "branch": branch,
        "base_branch": GITHUB_BASE_BRANCH,
        "commit": commit_sha,
        "number": pull.get("number"),
        "url": pull["html_url"],
        "files": [path for path, _ in file_changes],
        "note": (
            "La modifica non è attiva finché la pull request non viene unita "
            "e distribuita."
        ),
    }


def public_environment():
    with environment_lock:
        return env_service.public_snapshot(environment_values)


def save_environment(data):
    if not isinstance(data, dict):
        raise ValueError("Dati della variabile non validi.")
    with environment_lock:
        previous = set(environment_values)
        updated = env_service.update_value(
            environment_values, data.get("name"), data.get("value", "")
        )
        save_json_file(ENVIRONMENT_FILE, env_service.document(updated))
        env_service.apply_environment(updated, remove=previous - set(updated))
        environment_values.clear()
        environment_values.update(updated)
        return env_service.public_snapshot(environment_values)


def save_json_file(path, data):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            delete=False,
        ) as config_file:
            temp_path = Path(config_file.name)
            if os.name != "nt":
                os.chmod(temp_path, 0o600)
            json.dump(data, config_file, ensure_ascii=False, indent=2)
            config_file.write("\n")
            config_file.flush()
            os.fsync(config_file.fileno())
        os.replace(temp_path, path)
    except OSError as error:
        if temp_path is not None:
            try:
                temp_path.unlink()
            except FileNotFoundError:
                pass
            except OSError as cleanup_error:
                raise OSError(
                    f"{error}; impossibile rimuovere il file temporaneo "
                    f"{temp_path}: {cleanup_error}"
                ) from cleanup_error
        raise


def default_telegram_reminder():
    return {
        "reminder_enabled": True,
        "reminder_time": TELEGRAM_REMINDER_DEFAULT_TIME,
        "reminder_last_sent": None,
        "task_reminders_sent": {},
    }


def normalize_telegram_reminder(saved):
    if not isinstance(saved, dict):
        raise ValueError("Configurazione promemoria Telegram non valida.")
    enabled = saved.get("reminder_enabled", True)
    if not isinstance(enabled, bool):
        raise ValueError("Impostazione promemoria Telegram non valida.")
    reminder_time = saved.get("reminder_time", TELEGRAM_REMINDER_DEFAULT_TIME)
    if (
        not isinstance(reminder_time, str)
        or not TELEGRAM_REMINDER_TIME_PATTERN.fullmatch(reminder_time)
    ):
        raise ValueError("Orario del promemoria Telegram non valido.")
    last_sent = saved.get("reminder_last_sent")
    if last_sent is not None and (
        not isinstance(last_sent, str)
        or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", last_sent)
    ):
        raise ValueError("Data dell'ultimo promemoria Telegram non valida.")
    sent = saved.get("task_reminders_sent", {})
    if not isinstance(sent, dict):
        raise ValueError("Registro dei promemoria Telegram non valido.")
    clean_sent = {}
    for key, value in sent.items():
        if (
            isinstance(key, str)
            and isinstance(value, str)
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)
        ):
            clean_sent[key[:80]] = value
    return {
        "reminder_enabled": enabled,
        "reminder_time": reminder_time,
        "reminder_last_sent": last_sent,
        "task_reminders_sent": clean_sent,
    }


def load_telegram_file():
    try:
        telegram_path = user_state.path("telegram.json", TELEGRAM_FILE)
        if os.name != "nt":
            os.chmod(telegram_path, 0o600)
        with telegram_path.open("r", encoding="utf-8") as telegram_file:
            saved = json.load(telegram_file)
    except FileNotFoundError:
        return {
            "token": None,
            "bot_username": None,
            "authorized_chats": [],
            "offset": 0,
            **default_telegram_reminder(),
        }
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(
            f"Impossibile leggere la configurazione Telegram {TELEGRAM_FILE}: {error}"
        ) from error
    if not isinstance(saved, dict):
        raise RuntimeError("Il file di configurazione Telegram non è valido.")
    if saved.get("token") is None:
        if (
            saved.get("bot_username") is not None
            or saved.get("authorized_chats") != []
            or saved.get("offset", 0) != 0
        ):
            raise RuntimeError("Il file di configurazione Telegram non è valido.")
        try:
            reminder = normalize_telegram_reminder(saved)
        except ValueError as error:
            raise RuntimeError(
                "Il file di configurazione Telegram non è valido."
            ) from error
        return {
            "token": None,
            "bot_username": None,
            "authorized_chats": [],
            "offset": 0,
            **reminder,
        }
    if (
        not isinstance(saved.get("token"), str)
        or not TELEGRAM_TOKEN_PATTERN.fullmatch(saved["token"])
        or not isinstance(saved.get("bot_username"), str)
        or not isinstance(saved.get("authorized_chats"), list)
        or any(
            not isinstance(chat_id, str) or not re.fullmatch(r"-?[0-9]+", chat_id)
            for chat_id in saved["authorized_chats"]
        )
        or not isinstance(saved.get("offset", 0), int)
        or isinstance(saved.get("offset", 0), bool)
        or saved.get("offset", 0) < 0
    ):
        raise RuntimeError("Il file di configurazione Telegram non è valido.")
    try:
        reminder = normalize_telegram_reminder(saved)
    except ValueError as error:
        raise RuntimeError(
            "Il file di configurazione Telegram non è valido."
        ) from error
    return {
        "token": saved["token"],
        "bot_username": saved["bot_username"],
        "authorized_chats": list(dict.fromkeys(saved["authorized_chats"])),
        "offset": saved.get("offset", 0),
        **reminder,
    }


def save_telegram_file(new_config):
    save_json_file(user_state.path("telegram.json", TELEGRAM_FILE), new_config)


def default_api_config():
    return _default_api_config()


def validate_api_config(saved):
    return _validate_api_config(saved)


def load_api_file():
    try:
        with user_state.path("api.json", API_FILE).open("r", encoding="utf-8") as api_file:
            saved = json.load(api_file)
    except FileNotFoundError:
        return default_api_config()
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(
            f"Impossibile leggere la configurazione API {API_FILE}: {error}"
        ) from error
    try:
        return _validate_api_config(saved)
    except ValueError as error:
        raise RuntimeError(f"File di configurazione API non valido: {error}") from error


def save_api_file(new_config):
    save_json_file(user_state.path("api.json", API_FILE), new_config)


EXPORT_MIME_TYPES = {
    ".md": "text/markdown",
    ".txt": "text/plain",
    ".csv": "text/csv",
    ".json": "application/json",
    ".html": "text/html",
    ".ics": "text/calendar",
    ".xml": "application/xml",
    ".yaml": "application/yaml",
    ".yml": "application/yaml",
}
MAX_EXPORT_CHARS = 200_000
_EXPORT_FILENAME_PATTERN = re.compile(r"[^A-Za-z0-9._-]+")


def export_filename(value):
    """Return a safe file name for a document sent through Telegram."""
    raw = str(value or "").replace("\\\\", "/").rsplit("/", 1)[-1].strip()
    cleaned = _EXPORT_FILENAME_PATTERN.sub("-", raw).strip(".-_")
    stem, extension = os.path.splitext(cleaned or "nokk-export")
    extension = extension.lower()
    if extension not in EXPORT_MIME_TYPES:
        stem = f"{stem}{extension}"
        extension = ".txt"
    return f"{stem or 'nokk-export'}{extension}"


exports = {}
exports_lock = threading.Lock()
EXPORT_TTL_SECONDS = 24 * 60 * 60
MAX_STORED_EXPORTS = 100


def store_export(filename, content, mime_type):
    """Keep an exported file downloadable from the web chat for a day."""
    export_id = uuid.uuid4().hex
    now = time.time()
    with exports_lock:
        for stale_id, item in list(exports.items()):
            if now - item["created_at"] > EXPORT_TTL_SECONDS:
                exports.pop(stale_id, None)
        while len(exports) >= MAX_STORED_EXPORTS:
            oldest_id = min(
                exports, key=lambda key: exports[key]["created_at"],
            )
            exports.pop(oldest_id, None)
        exports[export_id] = {
            "filename": filename,
            "mime_type": mime_type,
            "content": content,
            "created_at": now, "user": personal_data.current_user(),
        }
    return {
        "id": export_id,
        "filename": filename,
        "mime_type": mime_type,
        "bytes": len(content),
        "url": f"/api/exports/{export_id}",
    }


def read_export(export_id):
    with exports_lock:
        artifact = exports.get(export_id)
        if artifact is None:
            return None
        if time.time() - artifact["created_at"] > EXPORT_TTL_SECONDS:
            exports.pop(export_id, None)
            return None
        return artifact


def export_file(arguments):
    content = arguments.get("content")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Il file da esportare è vuoto.")
    if len(content) > MAX_EXPORT_CHARS:
        raise ValueError(
            "Il file è troppo grande: riduci il contenuto a 200.000 caratteri."
        )
    filename = export_filename(arguments.get("filename"))
    mime_type = EXPORT_MIME_TYPES[os.path.splitext(filename)[1]]
    caption = arguments.get("caption")
    caption = (
        " ".join(str(caption).split())[:MAX_TELEGRAM_CAPTION]
        if isinstance(caption, str) and caption.strip()
        else ""
    )
    payload = content.encode("utf-8")
    artifact = store_export(filename, payload, mime_type)
    with telegram_lock:
        token = telegram_config["token"]
        chats = list(telegram_config["authorized_chats"])
    telegram = "not_connected"
    if token and chats:
        try:
            for chat_id in chats:
                _telegram_send_document(
                    token, int(chat_id), filename, payload, mime_type, caption,
                )
            telegram = "sent"
        except (RuntimeError, OSError, ValueError) as error:
            telegram = f"failed: {error}"
    return {
        "ok": True,
        "filename": filename,
        "bytes": len(payload),
        "download_url": artifact["url"],
        "telegram": telegram,
        "artifact": artifact,
    }


def generate_image_from_tool(arguments):
    """Generate an image with the configured OpenAI-compatible model."""
    prompt = arguments.get("prompt")
    size = arguments.get("size") or "1024x1024"
    with config_lock:
        base_url = config.get("image_base_url", "")
        model = config.get("image_model", "")
        api_key = config.get("image_api_key", "")
    if not model:
        raise ValueError(
            "Configura un modello immagini nelle impostazioni → Immagini."
        )
    content, mime_type, extension = generate_image(
        base_url, api_key, model, prompt, size
    )
    artifact = store_export(
        f"nokk-immagine{extension}", content, mime_type
    )
    return {
        "ok": True,
        "prompt": " ".join(prompt.split())[:4000],
        "download_url": artifact["url"],
        "artifact": artifact,
    }


def default_google_calendar():
    return {
        "client_id": None,
        "client_secret": None,
        "refresh_token": None,
        "calendar_id": "primary",
        "account": None,
    }


def validate_google_calendar(saved):
    if not isinstance(saved, dict):
        raise ValueError("Il file di configurazione Google Calendar non è valido.")
    calendar_id = saved.get("calendar_id", "primary")
    if (
        not isinstance(calendar_id, str)
        or not GOOGLE_CALENDAR_ID_PATTERN.fullmatch(calendar_id)
    ):
        raise ValueError("Configurazione Google Calendar non valida: calendar_id.")
    return {
        "client_id": _google_calendar_text(saved, "client_id", 256),
        "client_secret": _google_calendar_text(saved, "client_secret", 256),
        "refresh_token": _google_calendar_text(saved, "refresh_token", 2048),
        "calendar_id": calendar_id,
        "account": _google_calendar_text(saved, "account", 320),
    }


def load_google_calendar_file():
    try:
        calendar_path = user_state.path("google_calendar.json", GOOGLE_CALENDAR_FILE)
        if os.name != "nt":
            os.chmod(calendar_path, 0o600)
        with calendar_path.open("r", encoding="utf-8") as state_file:
            saved = json.load(state_file)
    except FileNotFoundError:
        return default_google_calendar()
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(
            "Impossibile leggere la configurazione Google Calendar "
            f"{GOOGLE_CALENDAR_FILE}: {error}"
        ) from error
    try:
        return validate_google_calendar(saved)
    except ValueError as error:
        raise RuntimeError(
            f"Configurazione Google Calendar non valida: {error}"
        ) from error


def save_google_calendar_file(new_config):
    save_json_file(user_state.path("google_calendar.json", GOOGLE_CALENDAR_FILE), new_config)


def update_google_calendar_settings(data):
    if not isinstance(data, dict):
        raise ValueError("Impostazioni Google Calendar non valide.")
    with google_calendar_lock:
        previous = dict(google_calendar_config)
        updated = dict(previous)
    if "client_id" in data:
        updated["client_id"] = data.get("client_id") or None
    if "client_secret" in data:
        secret = data.get("client_secret")
        if secret:
            updated["client_secret"] = secret
    if "calendar_id" in data:
        updated["calendar_id"] = data.get("calendar_id") or "primary"
    validated = validate_google_calendar(updated)
    if (
        validated["client_id"] != previous["client_id"]
        or validated["client_secret"] != previous["client_secret"]
    ):
        validated["refresh_token"] = None
    with google_calendar_lock:
        save_google_calendar_file(validated)
        google_calendar_config.clear()
        google_calendar_config.update(validated)
        google_access_token_cache["token"] = None
        google_access_token_cache["expires_at"] = 0.0
    return validated


def disconnect_google_calendar():
    with google_calendar_lock:
        updated = dict(google_calendar_config)
        updated["refresh_token"] = None
        save_google_calendar_file(updated)
        google_calendar_config.clear()
        google_calendar_config.update(updated)
        google_access_token_cache["token"] = None
        google_access_token_cache["expires_at"] = 0.0
        google_oauth_states.clear()
    return updated


def validate_hub_stream_url(value):
    """Normalize the hub audio stream address shared by every device."""
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("Indirizzo del flusso audio non valido.")
    raw = value.strip()
    if not raw:
        return ""
    if len(raw) > MAX_HUB_STREAM_URL_LENGTH:
        raise ValueError("L'indirizzo del flusso audio e troppo lungo.")
    parts = urlsplit(raw)
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        raise ValueError(
            "L'indirizzo del flusso audio deve iniziare con http:// o https://."
        )
    return raw


def validate_hub_stream_name(value):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("Nome del flusso audio non valido.")
    name = " ".join(value.split())
    if len(name) > MAX_HUB_STREAM_NAME_LENGTH:
        raise ValueError("Il nome del flusso audio e troppo lungo.")
    return name


def validate_gods_eye_url(value):
    """Address of the God's Eye View app, shared by the bridge and the frame."""
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("Indirizzo di God's Eye View non valido.")
    raw = value.strip().rstrip("/")
    if not raw:
        return ""
    # A bare IP or host is what people type (192.168.1.50:4173): http is the
    # only sensible guess and it is what God's Eye View serves by default.
    # Only a host with an optional numeric port qualifies, so a value such as
    # "javascript:alert(1)" is still rejected instead of becoming a URL.
    if "://" not in raw:
        head = raw.split("/", 1)[0]
        host = head
        if head.startswith("["):
            end = head.find("]")
            rest = head[end + 1:] if end != -1 else ":"
            host = head[:end + 1] if end != -1 else ""
            if rest and (not rest.startswith(":") or not rest[1:].isdigit()):
                host = ""
        elif ":" in head:
            host, port = head.rsplit(":", 1)
            if not port.isdigit():
                host = ""
        if not host or "@" in host:
            raise ValueError(
                "Scrivi l'IP o l'indirizzo di God's Eye View "
                "(es. 192.168.1.50:4173 oppure http://192.168.1.50:4173)."
            )
        raw = f"http://{raw}"
    if len(raw) > MAX_GODS_EYE_URL_LENGTH:
        raise ValueError("L'indirizzo di God's Eye View e troppo lungo.")
    parts = urlsplit(raw)
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        raise ValueError(
            "Scrivi l'IP o l'indirizzo di God's Eye View "
            "(es. 192.168.1.50:4173 oppure http://192.168.1.50:4173)."
        )
    return raw


def default_hub_settings():
    return {"stream_url": "", "stream_name": "", "gods_eye_url": ""}


def validate_hub_settings(data):
    if not isinstance(data, dict):
        raise ValueError("Impostazioni del flusso audio non valide.")
    return {
        "stream_url": validate_hub_stream_url(data.get("stream_url")),
        "stream_name": validate_hub_stream_name(data.get("stream_name")),
        "gods_eye_url": validate_gods_eye_url(data.get("gods_eye_url")),
    }


def load_hub_file():
    try:
        with user_state.path("hub.json", HUB_FILE).open("r", encoding="utf-8") as hub_file:
            saved = json.load(hub_file)
    except FileNotFoundError:
        return default_hub_settings()
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(
            f"Impossibile leggere le impostazioni del flusso {HUB_FILE}: {error}"
        ) from error
    try:
        return validate_hub_settings(saved)
    except ValueError as error:
        raise RuntimeError(
            f"Impostazioni del flusso audio non valide in {HUB_FILE}: {error}"
        ) from error


def save_hub_file(data):
    save_json_file(user_state.path("hub.json", HUB_FILE), data)


config = load_config_file()
hub_settings = request_state.dict_state("hub", load_hub_file())
hub_lock = threading.Lock()
workflows = request_state.list_state("workflows", load_workflows_file())
planner = request_state.dict_state("planner", load_planner_file())
usage = request_state.dict_state("usage", load_usage_file())
push = request_state.dict_state("push", load_push_file())
telegram_config = request_state.dict_state("telegram", load_telegram_file())
api_config = request_state.dict_state("api", load_api_file())
api_lock = threading.Lock()
api_rate_limiter = RateLimiter()
API_KEY_LOOKUP = None
google_calendar_config = request_state.dict_state(
    "calendar", load_google_calendar_file()
)
google_calendar_lock = threading.Lock()
google_oauth_states = {}
google_access_token_cache = {"token": None, "expires_at": 0.0}
chat_jobs = {}
chat_jobs_lock = threading.Lock()
_chat_jobs_loaded = False
MAX_ACTIVE_CHAT_JOBS = 20
MAX_STORED_CHAT_JOBS = 200
CHAT_JOB_RETENTION_SECONDS = 3600
TERMINAL_JOB_STATUSES = {"complete", "failed", "cancelled"}
PROVIDER_RETRY_ATTEMPTS = 3
PROVIDER_RETRY_BASE_SECONDS = 1.0
PROVIDER_RETRY_MAX_SECONDS = 8.0
TRANSIENT_HTTP_CODES = {408, 425, 429, 500, 502, 503, 504}


TOOL_LIMIT_REPLY = (
    "Ho raggiunto il limite di passaggi per gli strumenti. "
    "Puoi chiedermi di continuare."
)


def _read_http_body(error):
    try:
        return error.read(4096)
    except (OSError, ValueError):
        return b""


def _rejects_system_role(body):
    """True when a gateway error says the system role is not supported."""
    text = body.decode("utf-8", errors="replace").lower()
    return "system" in text and any(
        token in text
        for token in (
            "role", "unsupported", "not support", "invalid", "unknown",
        )
    )


def _replayed_http_error(error, body):
    error.close()
    return HTTPError(
        error.url, error.code, error.msg, error.hdrs, io.BytesIO(body or b"")
    )


def _final_answer_without_tools(
    active_config, messages, system_prompt, merge_system_prompt=False
):
    """Ask for a final answer once the tool rounds are exhausted."""
    messages = list(messages)
    messages.append({
        "role": "user",
        "content": (
            "Hai esaurito i passaggi disponibili per gli strumenti. Rispondi "
            "ora usando solo le informazioni già raccolte, senza chiamare "
            "altri strumenti, e indica brevemente cosa non hai potuto "
            "verificare."
        ),
    })
    try:
        request = build_provider_request(
            active_config["provider"],
            active_config["model"],
            active_config["api_key"],
            messages,
            system_prompt=system_prompt,
            enable_tools=False,
            enable_app_tools=False,
            base_url=active_config.get("base_url", ""),
            merge_system_prompt=merge_system_prompt,
        )
        with urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
        assistant_message, _ = parse_tool_response(
            active_config["provider"], result
        )
    except (
        HTTPError, URLError, OSError, ValueError, KeyError, IndexError,
        TypeError, json.JSONDecodeError,
    ):
        return TOOL_LIMIT_REPLY
    reply = (
        assistant_message.get("content")
        if isinstance(assistant_message, dict) else None
    )
    if isinstance(reply, str) and reply.strip():
        return reply
    return TOOL_LIMIT_REPLY


def _clean_provider_message(message):
    """Drop NOKK-only fields: strict APIs reject unknown message keys."""
    cleaned = {
        key: message[key]
        for key in ("role", "content", "name", "tool_call_id", "tool_calls")
        if key in message
    }
    if "content" in cleaned and cleaned["content"] is None:
        cleaned["content"] = ""
    return cleaned


def merge_instructions_into_messages(chat_messages, system_prompt):
    """Fold the system instructions into the first user turn.

    Some OpenAI-compatible gateways reject ``role: system``; when that happens
    the instructions must still reach the model, so they become part of the
    first user message instead of a separate role.
    """
    merged = [
        dict(message) for message in chat_messages
        if message.get("role") != "system"
    ]
    if not merged:
        return [{"role": "user", "content": system_prompt}]
    first = merged[0]
    if first.get("role") == "user" and isinstance(first.get("content"), str):
        first["content"] = f"{system_prompt}\n\n{first['content']}"
        return merged
    return [{"role": "user", "content": system_prompt}] + merged


def transcription_endpoint(provider, base_url=""):
    if provider == "custom":
        base = normalize_base_url(base_url)
        return f"{base}/audio/transcriptions" if base else ""
    return TRANSCRIBE_ENDPOINTS.get(provider, "")


def _multipart_audio_body(fields, filename, mime_type, audio):
    boundary = "----NOKK" + uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                f"{value}\r\n"
            ).encode("utf-8")
        )
    parts.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
            f"Content-Type: {mime_type}\r\n\r\n"
        ).encode("utf-8")
        + audio
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def _transcription_request(provider, api_key, model, audio, mime_type, base_url):
    endpoint = transcription_endpoint(provider, base_url)
    if not endpoint:
        raise ValueError(
            "La trascrizione audio richiede OpenAI, Groq, Mistral, OpenRouter "
            "o un endpoint personalizzato compatibile."
        )
    audio_format = AUDIO_FORMATS.get(mime_type, "webm")
    if provider == "openrouter":
        # OpenRouter's speech-to-text endpoint is JSON with base64 audio, not
        # the OpenAI multipart upload, so a multipart body gets refused.
        body = json.dumps({
            "model": model,
            "input_audio": {
                "data": base64.b64encode(audio).decode("ascii"),
                "format": audio_format,
            },
            "language": "it",
        }).encode("utf-8")
        content_type = "application/json"
    else:
        body, content_type = _multipart_audio_body(
            {"model": model, "language": "it"},
            f"voce.{audio_format}",
            mime_type,
            audio,
        )
    return Request(
        endpoint,
        data=body,
        headers={
            "Content-Type": content_type,
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    ), endpoint


def extract_reply(provider, response):
    if provider in OPENAI_COMPATIBLE_PROVIDERS:
        return response["choices"][0]["message"]["content"]
    if provider == "anthropic":
        return "\n".join(
            block["text"] for block in response["content"]
            if block.get("type") == "text"
        )
    if provider == "google":
        return "\n".join(
            part["text"]
            for part in response["candidates"][0]["content"]["parts"]
            if "text" in part
        )
    raise ValueError("Provider non supportato.")


def _resolve_workspace_path(value, workspace):
    path = (workspace / value).resolve()
    try:
        path.relative_to(workspace.resolve())
    except ValueError:
        raise ValueError("Il comando automatico può accedere solo alla cartella di lavoro.") from None
    return path


def _is_sensitive_path(path):
    sensitive_names = {
        ".env", ".netrc", ".npmrc", ".pypirc", "credentials",
        "id_rsa", "id_ed25519",
    }
    if any(part.lower() in sensitive_names for part in path.parts):
        return True
    sensitive_markers = ("secret", "token", "credential", "password", "private")
    return any(
        part.lower().startswith(".env")
        or any(marker in part.lower() for marker in sensitive_markers)
        or part.lower().endswith((".pem", ".key", ".p12", ".pfx"))
        for part in path.parts
    )


def is_read_only_command(command, workspace):
    try:
        arguments = shlex.split(command, posix=True)
    except ValueError:
        return False
    if not arguments or re.search(r"[;&|<>`$\n\r]", command):
        return False

    executable, *args = arguments
    if executable == "pwd":
        return not args
    if executable == "ls":
        paths = []
        for arg in args:
            if arg.startswith("-"):
                if arg not in {"-l"}:
                    return False
            else:
                paths.append(arg)
        if len(paths) > 4:
            return False
        try:
            resolved_paths = [
                _resolve_workspace_path(path, workspace) for path in paths
            ]
            return all(
                path.exists() and not _is_sensitive_path(path.relative_to(workspace.resolve()))
                for path in resolved_paths
            )
        except (OSError, ValueError):
            return False
    if executable == "cat":
        paths = args
    elif executable in {"head", "tail"}:
        if len(args) == 2:
            paths = [args[1]] if args[0].isdigit() else []
        elif len(args) == 3 and args[0] == "-n" and args[1].isdigit():
            paths = [args[2]]
        else:
            paths = []
    else:
        return False

    if not 1 <= len(paths) <= 3:
        return False
    try:
        for path in paths:
            resolved = _resolve_workspace_path(path, workspace)
            if (
                not resolved.is_file()
                or _is_sensitive_path(resolved.relative_to(workspace.resolve()))
            ):
                return False
    except (OSError, ValueError):
        return False
    return True


def execute_terminal_command(command, workspace, automatic=False):
    workspace = Path(workspace).resolve(); command = tool_text.strip_tags(command)
    if automatic:
        if not is_read_only_command(command, workspace):
            return {
                "exit_code": 126,
                "output": "Comando non incluso nella lista automatica di sola lettura.",
            }
        args = shlex.split(command, posix=True)
        executable, *arguments = args
        try:
            if executable == "pwd":
                output = str(workspace)
            elif executable == "ls":
                flags = [arg for arg in arguments if arg.startswith("-")]
                if any(flag not in {"-l"} for flag in flags):
                    return {
                        "exit_code": 126,
                        "output": "Comando non incluso nella lista automatica di sola lettura.",
                    }
                paths = [arg for arg in arguments if not arg.startswith("-")] or ["."]
                entries = []
                for relative_path in paths:
                    directory = _resolve_workspace_path(relative_path, workspace)
                    for entry in sorted(directory.iterdir(), key=lambda item: item.name.lower()):
                        if entry.name.startswith("."):
                            continue
                        suffix = "/" if entry.is_dir() else ""
                        entries.append(f"{relative_path.rstrip('./')}{'/' if relative_path != '.' else ''}{entry.name}{suffix}")
                        if len(entries) >= 2000:
                            entries.append("… elenco troncato a 2000 voci.")
                            break
                output = "\n".join(entries) or "(cartella vuota)"
            else:
                file_args = arguments
                line_count = 10
                if executable in {"head", "tail"}:
                    if len(arguments) == 2 and arguments[0].isdigit():
                        line_count = int(arguments[0])
                        file_args = [arguments[1]]
                    elif len(arguments) == 3 and arguments[0] == "-n":
                        line_count = int(arguments[1])
                        file_args = [arguments[2]]
                contents = []
                for relative_path in file_args:
                    file_path = _resolve_workspace_path(relative_path, workspace)
                    text = file_path.read_text(encoding="utf-8", errors="replace")
                    if executable == "head":
                        text = "\n".join(text.splitlines()[:line_count])
                    elif executable == "tail":
                        text = "\n".join(text.splitlines()[-line_count:])
                    contents.append(text)
                output = "\n".join(contents) or "(file vuoto)"
            if len(output) > MAX_COMMAND_OUTPUT:
                output = f"{output[:MAX_COMMAND_OUTPUT]}\n… output troncato."
            return {"exit_code": 0, "output": output}
        except (OSError, UnicodeError) as error:
            return {"exit_code": 1, "output": f"Impossibile leggere il percorso: {error}"}
    else:
        if os.name == "nt":
            command_to_run = ["cmd.exe", "/d", "/s", "/c", command]
        else:
            command_to_run = ["/bin/sh", "-c", command]

    try:
        result = subprocess.run(
            command_to_run,
            cwd=workspace,
            shell=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        output = error.stdout or ""
        if isinstance(output, bytes):
            output = output.decode("utf-8", errors="replace")
        return {
            "exit_code": 124,
            "output": f"{output[:MAX_COMMAND_OUTPUT]}\nComando interrotto dopo {COMMAND_TIMEOUT_SECONDS} secondi.",
        }
    except OSError as error:
        return {"exit_code": 127, "output": f"Impossibile avviare il comando: {error}"}

    output = result.stdout or "(nessun output)"
    if len(output) > MAX_COMMAND_OUTPUT:
        output = f"{output[:MAX_COMMAND_OUTPUT]}\n… output troncato."
    return {"exit_code": result.returncode, "output": output}


def _prune_chat_jobs_locked(now=None):
    """Rimuove le attività concluse e segna quelle rimaste bloccate."""
    now = time.time() if now is None else now
    dirty = False
    for job in chat_jobs.values():
        if (
            job.get("status") not in TERMINAL_JOB_STATUSES
            and now - job.get("updated_at", now) > CHAT_JOB_STALE_SECONDS
        ):
            job["status"] = "failed"
            job["error"] = (
                "Attività interrotta senza risposta per "
                f"{CHAT_JOB_STALE_SECONDS // 60} minuti. Riprova."
            )
            job["last_error"] = job["error"]
            job["finished_at"] = now
            started = job.get("started_at") or job.get("created_at")
            if isinstance(started, (int, float)):
                job["duration_seconds"] = round(max(0.0, now - started), 1)
            job["updated_at"] = now
            dirty = True
    expired = [
        key for key, job in chat_jobs.items()
        if job.get("status") in TERMINAL_JOB_STATUSES
        and now - job.get("updated_at", now) > CHAT_JOB_RETENTION_SECONDS
    ]
    for key in expired:
        del chat_jobs[key]
        dirty = True
    if len(chat_jobs) > MAX_STORED_CHAT_JOBS:
        finished = sorted(
            (
                (job.get("updated_at", 0), key)
                for key, job in chat_jobs.items()
                if job.get("status") in TERMINAL_JOB_STATUSES
            )
        )
        for _, key in finished[: len(chat_jobs) - MAX_STORED_CHAT_JOBS]:
            del chat_jobs[key]
            dirty = True
    if dirty:
        _save_chat_jobs_locked()


def _active_chat_job_count_locked(now=None):
    now = time.time() if now is None else now
    return sum(
        1 for job in chat_jobs.values()
        if job.get("status") not in TERMINAL_JOB_STATUSES
        and now - job.get("updated_at", now) <= CHAT_JOB_STALE_SECONDS
    )


JOB_METADATA_FIELDS = (
    "status", "created_at", "started_at", "finished_at", "updated_at",
    "duration_seconds", "provider", "model", "attempts", "error",
    "last_error", "hint", "cancelled", "user", "chat_id", "decided_by",
)


def _chat_jobs_path():
    return CONFIG_FILE.with_name("jobs.json")


def load_chat_jobs():
    """Legge i metadati delle attività salvati su disco."""
    try:
        raw = json.loads(_chat_jobs_path().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError, UnicodeDecodeError):
        return []
    items = raw.get("jobs") if isinstance(raw, dict) else raw
    if not isinstance(items, list):
        return []
    return items[:MAX_STORED_CHAT_JOBS]


def save_chat_jobs(jobs):
    """Salva i metadati delle attività; l'hosting sostituisce questa funzione."""
    save_json_file(_chat_jobs_path(), {"version": 1, "jobs": list(jobs)})


def _job_metadata(job_id, job):
    metadata = {"id": job_id}
    for key in JOB_METADATA_FIELDS:
        if key in job:
            metadata[key] = job[key]
    return metadata


def _save_chat_jobs_locked():
    try:
        save_chat_jobs([
            _job_metadata(job_id, job) for job_id, job in chat_jobs.items()
            if not job.get("ephemeral")
        ])
    except Exception as error:  # noqa: BLE001 - jobs must not break chat
        print(f"Impossibile salvare le attività: {error}")


def _ensure_chat_jobs_loaded_locked():
    global _chat_jobs_loaded
    if _chat_jobs_loaded:
        return
    _chat_jobs_loaded = True
    restored = False
    try:
        stored_jobs = load_chat_jobs()
    except Exception as error:  # noqa: BLE001 - jobs must not break chat
        print(f"Impossibile leggere le attività: {error}")
        stored_jobs = []
    for item in stored_jobs:
        if not isinstance(item, dict):
            continue
        job_id = item.get("id")
        if not isinstance(job_id, str) or not re.fullmatch(r"[a-f0-9]{32}", job_id):
            continue
        job = {key: item[key] for key in JOB_METADATA_FIELDS if key in item}
        if not isinstance(job.get("created_at"), (int, float)):
            continue
        job.setdefault("updated_at", job["created_at"])
        if job.get("status") not in TERMINAL_JOB_STATUSES:
            now = time.time()
            started = job.get("started_at") or job.get("created_at")
            job.update(
                status="failed",
                finished_at=now,
                updated_at=now,
                error=(
                    "Il server è stato riavviato mentre l'attività era in "
                    "corso. Riprova."
                ),
                last_error=(
                    "Il server è stato riavviato mentre l'attività era in "
                    "corso. Riprova."
                ),
            )
            if isinstance(started, (int, float)):
                job["duration_seconds"] = round(max(0.0, now - started), 1)
        job["cancelled"] = bool(job.get("cancelled"))
        chat_jobs[job_id] = job
        restored = True
    if restored:
        _save_chat_jobs_locked()


def _job_summary(job_id, job):
    started = job.get("started_at") or job.get("created_at")
    finished = job.get("finished_at")
    now = time.time()
    end = finished if isinstance(finished, (int, float)) else now
    duration = None
    if isinstance(started, (int, float)):
        duration = round(max(0.0, end - started), 1)
    return {
        "id": job_id,
        "status": job.get("status"),
        "provider": job.get("provider"),
        "model": job.get("model"),
        "created_at": job.get("created_at"),
        "started_at": started,
        "finished_at": finished,
        "duration_seconds": duration,
        "attempts": job.get("attempts", 0),
        "error": job.get("error"),
        "last_error": job.get("last_error"),
        "hint": job.get("hint"),
        "cancelled": bool(job.get("cancelled")),
        "action": dict(job["action"]) if isinstance(job.get("action"), dict) else None,
        "chat_id": job.get("chat_id"),
        "decided_by": job.get("decided_by"),
    }


def list_chat_jobs(limit=50, user=None):
    owner = personal_data.current_user() if user is None else user
    with chat_jobs_lock:
        _ensure_chat_jobs_loaded_locked()
        _prune_chat_jobs_locked()
        jobs = [
            _job_summary(job_id, job) for job_id, job in chat_jobs.items()
            if not job.get("ephemeral") and (job.get("user") or "") == owner
        ]
    jobs.sort(
        key=lambda item: item.get("created_at") or 0,
        reverse=True,
    )
    return jobs[: max(1, min(int(limit), MAX_STORED_CHAT_JOBS))]


def _wait_for_provider_retry(job_id, attempt, reason):
    delay = min(
        PROVIDER_RETRY_MAX_SECONDS,
        PROVIDER_RETRY_BASE_SECONDS * (2 ** max(0, attempt - 1)),
    )
    now = time.time()
    with chat_jobs_lock:
        job = chat_jobs.get(job_id)
        if job is None or job.get("cancelled"):
            return False
        job.update(
            status="retrying",
            attempts=attempt,
            last_error=reason,
            retry_at=now + delay,
            updated_at=now,
        )
        _save_chat_jobs_locked()
    deadline = time.monotonic() + delay
    while time.monotonic() < deadline:
        if _job_cancelled(job_id):
            return False
        time.sleep(min(0.2, max(0.0, deadline - time.monotonic())))
    with chat_jobs_lock:
        job = chat_jobs.get(job_id)
        if job is None or job.get("cancelled"):
            return False
        job.update(status="running", retry_at=None, updated_at=time.time())
        _save_chat_jobs_locked()
    return True


def fallback_chat_config(active_config):
    """Return the fallback provider settings, or None when unavailable."""
    provider = active_config.get("fallback_provider")
    model = active_config.get("fallback_model")
    if not provider or not model or provider == "custom":
        return None
    keys = active_config.get("api_keys") or {}
    key = keys.get(provider)
    if not key and provider == active_config.get("provider"):
        key = active_config.get("api_key") or ""
    if not key and provider not in API_KEY_OPTIONAL_PROVIDERS:
        return None
    return {
        "provider": provider,
        "model": model,
        "api_key": key,
        "base_url": "",
    }


def _open_provider_response(request, job_id):
    attempt = 1
    while True:
        if _job_cancelled(job_id):
            return None
        with chat_jobs_lock:
            job = chat_jobs.get(job_id)
            if job is not None:
                job["attempts"] = attempt
        try:
            return urlopen(request, timeout=60)
        except HTTPError as error:
            if error.code not in TRANSIENT_HTTP_CODES or attempt >= PROVIDER_RETRY_ATTEMPTS:
                raise
            reason = f"HTTP {error.code} dal provider."
            error.close()
            if not _wait_for_provider_retry(job_id, attempt, reason):
                return None
            attempt += 1
        except (URLError, TimeoutError) as error:
            if attempt >= PROVIDER_RETRY_ATTEMPTS:
                raise
            reason = f"Provider non raggiungibile: {error}"
            if not _wait_for_provider_retry(job_id, attempt, reason):
                return None
            attempt += 1


def _finish_job(job_id, status, **updates):
    with chat_jobs_lock:
        job = chat_jobs.get(job_id)
        if job:
            if job.get("cancelled") and status != "cancelled":
                return
            now = time.time()
            job.update(status=status, updated_at=now, **updates)
            if status in TERMINAL_JOB_STATUSES:
                job.setdefault("finished_at", now)
                started = job.get("started_at") or job.get("created_at")
                if isinstance(started, (int, float)):
                    job["duration_seconds"] = round(
                        max(0.0, job["finished_at"] - started), 1,
                    )
                if status == "failed" and job.get("error"):
                    job["last_error"] = job["error"]
            _save_chat_jobs_locked()


def _job_cancelled(job_id):
    with chat_jobs_lock:
        return bool(chat_jobs.get(job_id, {}).get("cancelled"))


def _set_job_partial(job_id, text):
    with chat_jobs_lock:
        job = chat_jobs.get(job_id)
        if job and not job.get("cancelled"):
            job["partial_reply"] = text[-100_000:]
            job["updated_at"] = time.time()


def _touch_chat_job_locked(job_id, now=None):
    """Rinnova l'attività di un job ancora in corso."""
    job = chat_jobs.get(job_id)
    if job is None or job.get("status") in TERMINAL_JOB_STATUSES:
        return False
    job["updated_at"] = time.time() if now is None else now
    return True


def _start_job_heartbeat(job_id):
    """Tiene vivo un job durante le operazioni lunghe, così la soglia di
    inattività non interrompe una risposta ancora in corso."""
    stop = threading.Event()

    def beat():
        while not stop.wait(CHAT_JOB_HEARTBEAT_SECONDS):
            with chat_jobs_lock:
                if not _touch_chat_job_locked(job_id):
                    break

    threading.Thread(
        target=beat, name=f"chat-heartbeat-{job_id[:8]}", daemon=True,
    ).start()
    return stop


def _wait_for_approval(job_id, command):
    action_id = uuid.uuid4().hex
    event = threading.Event()
    with chat_jobs_lock:
        job = chat_jobs[job_id]
        job.update(
            status="awaiting_approval",
            action={
                "id": action_id,
                "command": command,
                "workspace": job["workspace"],
            },
            approval_event=event,
            approved=None,
            updated_at=time.time(),
        )
        _save_chat_jobs_locked()
        approval = dict(job["action"])
        approval_chat = job.get("chat_id")
    with config_lock:
        timeout = fcm_push.approval_timeout(config)
    fcm_push.notify_approval(job_id, approval, approval_chat, config)
    if not event.wait(timeout):
        approved = False
    else:
        with chat_jobs_lock:
            approved = chat_jobs[job_id].get("approved") is True
    with chat_jobs_lock:
        job = chat_jobs[job_id]
        job["action"] = None
        job["approval_event"] = None
        job["status"] = "running"
        job["updated_at"] = time.time()
        _save_chat_jobs_locked()
    if not approved:
        return {
            "exit_code": 125,
            "output": "Comando rifiutato o approvazione scaduta; non è stato eseguito.",
            "executed": False,
        }
    result = execute_terminal_command(command, job["workspace"])
    result["executed"] = True
    return result


def run_chat_job(job_id, messages, active_config, mode=None):
    return _run_chat_job(_runtime(), job_id, messages, active_config, mode)


CHAT_JOB_STALE_SECONDS = 300
CHAT_JOB_HEARTBEAT_SECONDS = 30


def _run_chat_job_safely(job_id, messages, active_config, mode=None):
    """Never leave a job running when the worker dies unexpectedly."""
    personal_data.set_job_user(active_config)
    state_token = request_state.bind(active_config.get("__user") or "")
    heartbeat = _start_job_heartbeat(job_id)
    try:
        run_chat_job(job_id, messages, active_config, mode)
    except BaseException as error:  # noqa: BLE001 - includes SystemExit
        _finish_job(
            job_id,
            "failed",
            error=f"La richiesta si è interrotta senza risposta: {error}",
        )
        raise
    finally:
        request_state.unbind(state_token)
        heartbeat.set()
        with chat_jobs_lock:
            job = chat_jobs.get(job_id)
            if job is not None and job.get("status") in {"running", "retrying"}:
                now = time.time()
                job.update(
                    status="failed",
                    updated_at=now,
                    finished_at=now,
                    error=(
                        "La richiesta non ha prodotto una risposta. "
                        "Controlla il provider e riprova."
                    ),
                )
                started = job.get("started_at") or job.get("created_at")
                if isinstance(started, (int, float)):
                    job["duration_seconds"] = round(max(0.0, now - started), 1)
                job["last_error"] = job["error"]
                _save_chat_jobs_locked()


def _send_telegram_message(token, chat_id, text):
    if not isinstance(text, str) or not text.strip():
        return
    for chunk in _telegram_chunks(text, MAX_TELEGRAM_REPLY_LENGTH - 600):
        formatted = markdown_to_telegram_html(chunk)
        if formatted and len(formatted) <= MAX_TELEGRAM_REPLY_LENGTH:
            try:
                telegram_api_call(
                    token,
                    "sendMessage",
                    {
                        "chat_id": chat_id,
                        "text": formatted,
                        "parse_mode": "HTML",
                    },
                )
                continue
            except RuntimeError:
                pass
        for start in range(0, len(chunk), MAX_TELEGRAM_REPLY_LENGTH):
            telegram_api_call(
                token,
                "sendMessage",
                {
                    "chat_id": chat_id,
                    "text": chunk[start:start + MAX_TELEGRAM_REPLY_LENGTH],
                },
            )


def _normalize_weekday_name(value):
    return (
        unicodedata.normalize("NFKD", value)
        .encode("ascii", "ignore")
        .decode("ascii")
        .casefold()
    )


def _weekday_index(value):
    normalized = _normalize_weekday_name(value)
    for index, day in enumerate(TELEGRAM_WEEKDAYS):
        if _normalize_weekday_name(day) == normalized:
            return index
    raise ValueError("Giorno della settimana non valido.")


def _strip_memory_file_prefix(fact):
    fact = fact.strip()
    if fact.startswith("[") and "] " in fact:
        fact = fact.split("] ", 1)[1]
    return fact.lstrip("-•* ").strip()


def _memory_lines(facts):
    lines = []
    for fact in facts:
        if not isinstance(fact, str):
            continue
        for line in _strip_memory_file_prefix(fact).splitlines():
            line = line.strip()
            if line:
                lines.append(line)
    return lines


def _timetable_cells(line):
    return [
        cell.strip()
        for cell in re.split(r"\s*[|;,\t]\s*|\s{2,}", line)
    ]


def _is_weekday_cell(cell):
    match = TELEGRAM_WEEKDAY_PATTERN.search(cell)
    return bool(match and not cell[match.end():].strip(" .:-–—"))


def _is_timetable_header(line):
    return sum(1 for cell in _timetable_cells(line) if _is_weekday_cell(cell)) >= 3


def _split_subjects(text):
    subjects = []
    for part in re.split(r"\s*[|;]\s*|\s*,\s*|\s{2,}", text):
        subject = part.strip(" .:–—-")
        if subject:
            subjects.append(subject)
    return subjects


def _append_subjects(schedule, day, subjects, preserve_repeats=False):
    bucket = schedule.setdefault(day, [])
    known = {subject.casefold() for subject in bucket}
    for subject in subjects:
        normalized = subject.casefold() if subject else ""
        if subject and (
            preserve_repeats or normalized not in known
        ):
            bucket.append(subject)
            known.add(normalized)


def _timetable_from_flat_grid(lines):
    """Read a PDF grid that lost its headers and contains only subjects.

    The school timetable this parser was added for is exported as one flat
    sequence of 30 uppercase subjects, in reading order. Its five school days
    each contain six subjects, so groups of six are assigned to Monday through
    Friday.
    """
    if any(TELEGRAM_WEEKDAY_PATTERN.search(line) for line in lines):
        return {}
    subjects = []
    for line in lines:
        subjects.extend(re.findall(r"\b[A-Z][A-Z0-9.\-]{1,}\b", line))
    if len(subjects) != 30:
        return {}
    schedule = {}
    for day in range(5):
        # Keep repeated subjects: they represent double periods.
        schedule[day] = subjects[day * 6:(day + 1) * 6]
    return schedule


def _timetable_from_table(lines):
    header_index = None
    columns = {}
    for index, line in enumerate(lines):
        candidate = {}
        for column, cell in enumerate(_timetable_cells(line)):
            match = TELEGRAM_WEEKDAY_PATTERN.search(cell)
            if match and _is_weekday_cell(cell):
                candidate[column] = _weekday_index(match.group(1))
        if len(candidate) >= 3:
            header_index = index
            columns = candidate
            break
    if header_index is None:
        return {}
    schedule = {}
    for line in lines[header_index + 1:]:
        cells = _timetable_cells(line)
        for column, day in columns.items():
            if column >= len(cells):
                continue
            cell = cells[column].strip()
            if not cell or _is_weekday_cell(cell):
                continue
            _append_subjects(schedule, day, _split_subjects(cell))
    return schedule


def _timetable_from_positions(lines):
    for index, line in enumerate(lines):
        matches = list(TELEGRAM_WEEKDAY_PATTERN.finditer(line))
        if len(matches) < 3 or not re.search(r"\s{2,}", line):
            continue
        columns = [
            (match.start(), _weekday_index(match.group(1))) for match in matches
        ]
        schedule = {}
        for row in lines[index + 1:]:
            if not row.strip() or len(TELEGRAM_WEEKDAY_PATTERN.findall(row)) >= 3:
                continue
            for column_index, (start, day) in enumerate(columns):
                end = (
                    columns[column_index + 1][0]
                    if column_index + 1 < len(columns)
                    else len(row)
                )
                cell = row[start:end].strip(" |;,\t")
                if cell and not _is_weekday_cell(cell):
                    _append_subjects(schedule, day, _split_subjects(cell))
        if schedule:
            return schedule
    return {}


def _timetable_from_blocks(lines):
    schedule = {}
    current_day = None
    saw_day = False
    for line in lines:
        if _is_weekday_cell(line):
            current_day = _weekday_index(line)
            saw_day = True
            continue
        if current_day is None:
            continue
        if _is_timetable_header(line) or len(TELEGRAM_WEEKDAY_PATTERN.findall(line)) >= 2:
            current_day = None
            continue
        _append_subjects(schedule, current_day, _split_subjects(line))
    return schedule if saw_day else {}


def _timetable_from_line(line):
    schedule = {}
    matches = list(TELEGRAM_WEEKDAY_PATTERN.finditer(line))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(line)
        rest = line[match.end():end].strip(" \t:;,-–—|")
        if not rest:
            continue
        _append_subjects(
            schedule, _weekday_index(match.group(1)), _split_subjects(rest),
            preserve_repeats=True,
        )
    return schedule


def timetable_from_memories(facts):
    if not isinstance(facts, list):
        return {}
    lines = _memory_lines(facts)
    schedule = {}
    for parser in (
        _timetable_from_flat_grid,
        _timetable_from_table,
        _timetable_from_positions,
        _timetable_from_blocks,
    ):
        for day, subjects in parser(lines).items():
            if day in schedule:
                continue
            if parser is _timetable_from_flat_grid:
                # A flat grid preserves double periods as repeated subjects.
                schedule[day] = list(subjects)
            else:
                _append_subjects(schedule, day, subjects)
    for line in lines:
        if _is_timetable_header(line):
            continue
        for day, subjects in _timetable_from_line(line).items():
            schedule.setdefault(day, []).extend(subjects)
    return schedule


def build_timetable_reminder(now, facts):
    subjects = timetable_from_memories(facts).get(now.weekday(), [])
    if not subjects:
        return None
    date_label = (
        f"{TELEGRAM_WEEKDAYS[now.weekday()]} {now.day} "
        f"{TELEGRAM_MONTHS[now.month - 1]} {now.year}"
    )
    return "\n".join(
        [f"📚 Materie di oggi, {date_label}:", ""]
        + [f"• {subject}" for subject in subjects]
    )


def build_weekly_timetable(now, facts):
    schedule = timetable_from_memories(facts)
    if not schedule:
        return (
            "Non ho ancora un orario salvato. Carica il PDF dalla sezione "
            "Profilo per NOKK oppure dimmi le materie di ogni giorno."
        )
    date_label = (
        f"{TELEGRAM_WEEKDAYS[now.weekday()]} {now.day} "
        f"{TELEGRAM_MONTHS[now.month - 1]} {now.year}"
    )
    lines = [f"🗓️ Orario settimanale · {date_label}", ""]
    for day in range(6):
        subjects = schedule.get(day, [])
        if subjects:
            lines.append(
                f"{TELEGRAM_WEEKDAYS[day].capitalize()}: "
                + ", ".join(subjects)
            )
    lines.extend(["", "Scrivi /oggi per le materie di oggi."])
    return "\n".join(lines)


def _task_due_label(now, due_date):
    try:
        due = datetime.date.fromisoformat(due_date)
    except (TypeError, ValueError):
        return None
    days = (due - now.date()).days
    date_label = f"{due.day} {TELEGRAM_MONTHS[due.month - 1]}"
    if days == 0:
        return "oggi"
    if days == 1:
        return "domani"
    if days == -1:
        return f"scaduto ieri, {date_label}"
    if days < 0:
        return f"scaduto il {date_label}"
    if 2 <= days <= 6:
        return TELEGRAM_WEEKDAYS[due.weekday()]
    return date_label


def build_tasks_message(now, tasks):
    """List the open assignments the user still has to do."""
    dated = []
    undated = []
    for task in tasks:
        if not isinstance(task, dict) or task.get("completed"):
            continue
        title = " ".join(str(task.get("title") or "").split())
        if not title:
            continue
        due_date = task.get("due_date")
        label = _task_due_label(now, due_date)
        if label is None:
            undated.append(title)
        else:
            dated.append((str(due_date), label, title))
    if not dated and not undated:
        return (
            "✅ Nessun compito o verifica aperta. Scrivimi per esempio "
            "«verifica di matematica venerdì» e la aggiungo alle attività."
        )
    dated.sort(key=lambda item: (item[0], item[2]))
    lines = ["📝 Compiti e verifiche aperte:", ""]
    lines.extend(f"• {title} — {label}" for _, label, title in dated)
    if undated:
        if dated:
            lines.append("")
        lines.append("Senza scadenza:")
        lines.extend(f"• {title}" for title in undated)
    return "\n".join(lines)


def build_task_reminders(now, tasks):
    """Messages for tasks whose lead time matches today."""
    today = now.date()
    reminders = []
    for task in tasks:
        if not isinstance(task, dict) or task.get("completed"):
            continue
        due_date = task.get("due_date")
        days = task.get("remind_days_before")
        if due_date is None or days is None:
            continue
        try:
            due = datetime.date.fromisoformat(str(due_date))
        except ValueError:
            continue
        if (due - today).days != days:
            continue
        title = " ".join(str(task.get("title") or "").split()) or "Attività"
        if days == 0:
            when = "oggi"
        elif days == 1:
            when = "domani"
        else:
            when = f"tra {days} giorni"
        reminders.append({
            "id": task.get("id"),
            "key": f"{task.get('id')}:{due.isoformat()}",
            "message": (
                f"⏰ Promemoria: «{title}» scade {when} "
                f"({due.day} {TELEGRAM_MONTHS[due.month - 1]})."
            ),
        })
    reminders.sort(key=lambda item: item["message"])
    return reminders


def _maybe_send_task_reminders(now=None):
    with telegram_lock:
        bot = telegram_config.copy()
    if not bot.get("token") or not bot.get("reminder_enabled", True):
        return False
    chats = bot.get("authorized_chats") or []
    if not chats:
        return False
    now = now or _telegram_reminder_now()
    reminder_time = bot.get("reminder_time", TELEGRAM_REMINDER_DEFAULT_TIME)
    if (
        not isinstance(reminder_time, str)
        or not TELEGRAM_REMINDER_TIME_PATTERN.fullmatch(reminder_time)
    ):
        return False
    hour, minute = (int(part) for part in reminder_time.split(":"))
    scheduled = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    elapsed = (now - scheduled).total_seconds()
    if elapsed < 0 or elapsed > TELEGRAM_REMINDER_WINDOW_SECONDS:
        return False
    today = now.strftime("%Y-%m-%d")
    sent = bot.get("task_reminders_sent") or {}
    pending = [
        reminder
        for reminder in build_task_reminders(now, _telegram_planner_tasks())
        if sent.get(reminder["key"]) != today
    ]
    if not pending:
        return False
    updated_sent = {
        key: value for key, value in sent.items() if value == today
    }
    delivered = False
    for reminder in pending:
        for chat_id in chats:
            try:
                _send_telegram_message(
                    bot["token"], int(chat_id), reminder["message"],
                )
            except (RuntimeError, ValueError, OSError) as error:
                print(f"Telegram promemoria attività: invio non riuscito: {error}")
                continue
            delivered = True
            updated_sent[reminder["key"]] = today
    if not delivered:
        return False
    with telegram_lock:
        if telegram_config.get("token") != bot.get("token"):
            return True
        updated = telegram_config.copy()
        updated["task_reminders_sent"] = updated_sent
        try:
            save_telegram_file(updated)
        except Exception as error:
            print(f"Telegram promemoria attività: stato non salvato: {error}")
        telegram_config.update(updated)
    return True


def _maybe_send_due_soon_reminders(now=None):
    """Warn half an hour before a task that has a start time."""
    with telegram_lock:
        bot = telegram_config.copy()
    if not bot.get("token"):
        return False
    chats = bot.get("authorized_chats") or []
    if not chats:
        return False
    now = now or _telegram_reminder_now()
    today = now.strftime("%Y-%m-%d")
    sent = bot.get("task_reminders_sent") or {}
    pending = [
        reminder
        for reminder in _build_due_soon_reminders(now, _telegram_planner_tasks())
        if sent.get(reminder["key"]) != today
    ]
    if not pending:
        return False
    updated_sent = {
        key: value for key, value in sent.items() if value == today
    }
    delivered = False
    for reminder in pending:
        for chat_id in chats:
            try:
                _send_telegram_message(
                    bot["token"], int(chat_id), reminder["message"],
                )
            except (RuntimeError, ValueError, OSError) as error:
                print(f"Telegram promemoria in scadenza: invio non riuscito: {error}")
                continue
            delivered = True
            updated_sent[reminder["key"]] = today
    if not delivered:
        return False
    with telegram_lock:
        if telegram_config.get("token") != bot.get("token"):
            return True
        updated = telegram_config.copy()
        updated["task_reminders_sent"] = updated_sent
        try:
            save_telegram_file(updated)
        except Exception as error:
            print(f"Telegram promemoria in scadenza: stato non salvato: {error}")
        telegram_config.update(updated)
    return True


alert_last_sent = {}
alert_last_sent_lock = threading.Lock()


def machine_metrics():
    """Current disk and memory usage as percentages."""
    disk = shutil.disk_usage(APP_DIR)
    disk_percent = round(disk.used / disk.total * 100) if disk.total else 0
    status = machine_status()
    total = status.get("memory_total")
    available = status.get("memory_available")
    memory_percent = None
    if total and available is not None:
        memory_percent = round((total - available) / total * 100)
    return {"disk": disk_percent, "memory": memory_percent}


def build_machine_alerts(active_config, metrics):
    """Alert messages for thresholds that were exceeded."""
    alerts = []
    disk_threshold = active_config.get(
        "alerts_disk_percent", ALERT_DISK_PERCENT_DEFAULT
    )
    memory_threshold = active_config.get(
        "alerts_memory_percent", ALERT_MEMORY_PERCENT_DEFAULT
    )
    disk_percent = metrics.get("disk")
    if disk_percent is not None and disk_percent >= disk_threshold:
        alerts.append(
            (
                "disk",
                f"⚠️ NOKK: spazio disco al {disk_percent}% "
                f"(soglia {disk_threshold}%). Libera spazio."
            )
        )
    memory_percent = metrics.get("memory")
    if memory_percent is not None and memory_percent >= memory_threshold:
        alerts.append(
            (
                "memory",
                f"⚠️ NOKK: memoria in uso al {memory_percent}% "
                f"(soglia {memory_threshold}%)."
            )
        )
    return alerts


def _check_machine_alerts(now=None):
    with config_lock:
        active_config = config.copy()
    if not active_config.get("alerts_enabled"):
        return False
    with telegram_lock:
        bot = telegram_config.copy()
    chats = bot.get("authorized_chats") or []
    if not bot.get("token") or not chats:
        return False
    current = time.time() if now is None else now
    with alert_last_sent_lock:
        due = []
        for key, message in build_machine_alerts(
            active_config, machine_metrics()
        ):
            last = alert_last_sent.get(key, 0.0)
            if current - last >= ALERT_COOLDOWN_SECONDS:
                due.append((key, message))
        if not due:
            return False
        for key, _ in due:
            alert_last_sent[key] = current
    delivered = False
    for _, message in due:
        for chat_id in chats:
            try:
                _send_telegram_message(bot["token"], int(chat_id), message)
            except (RuntimeError, ValueError, OSError) as error:
                print(f"Avviso macchina: invio non riuscito: {error}")
                continue
            delivered = True
    return delivered


weather_cache = {"city": None, "fetched_at": 0.0, "data": None}
weather_cache_lock = threading.Lock()


def _is_weather_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _open_meteo_weather(place, city):
    latitude = place["latitude"]
    longitude = place["longitude"]
    forecast = _weather_json(
        WEATHER_FORECAST_URL,
        {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,weather_code",
            "daily": "temperature_2m_min,temperature_2m_max",
            "timezone": WEATHER_TIMEZONE,
            "forecast_days": 1,
        },
    )
    current = forecast.get("current") or {}
    daily = forecast.get("daily") or {}
    temperature = current.get("temperature_2m")
    code = current.get("weather_code")
    minimums = daily.get("temperature_2m_min") or []
    maximums = daily.get("temperature_2m_max") or []
    return {
        "city": place.get("name") or city,
        "country": place.get("country_code") or "",
        "temperature": round(temperature) if _is_weather_number(temperature) else None,
        "minimum": (
            round(minimums[0])
            if minimums and _is_weather_number(minimums[0])
            else None
        ),
        "maximum": (
            round(maximums[0])
            if maximums and _is_weather_number(maximums[0])
            else None
        ),
        "description": WEATHER_DESCRIPTIONS.get(code, "condizioni variabili"),
        "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(
            timespec="seconds"
        ),
    }


def _backup_weather(place, city):
    """met.no forecast, used when Open-Meteo refuses the request."""
    payload = _weather_json(
        WEATHER_BACKUP_FORECAST_URL,
        {
            "lat": round(float(place["latitude"]), 4),
            "lon": round(float(place["longitude"]), 4),
        },
    )
    properties = payload.get("properties") if isinstance(payload, dict) else None
    timeseries = (properties or {}).get("timeseries") or []
    if not timeseries or not isinstance(timeseries[0], dict):
        raise RuntimeError("Il servizio meteo ha risposto in modo non valido.")
    first = timeseries[0]
    details = (((first.get("data") or {}).get("instant")) or {}).get("details") or {}
    temperature = details.get("air_temperature")
    symbol = str(
        ((((first.get("data") or {}).get("next_1_hours")) or {}).get("summary") or {}).get(
            "symbol_code"
        )
        or ""
    ).split("_")[0]
    local_now = _local_now(WEATHER_TIMEZONE)
    offset = local_now.utcoffset() or datetime.timedelta()
    temperatures = []
    for entry in timeseries:
        if not isinstance(entry, dict):
            continue
        try:
            moment = datetime.datetime.fromisoformat(
                str(entry.get("time")).replace("Z", "+00:00")
            )
        except (TypeError, ValueError):
            continue
        if (moment.astimezone(datetime.timezone.utc) + offset).date() != local_now.date():
            continue
        value = (((entry.get("data") or {}).get("instant")) or {}).get("details") or {}
        value = value.get("air_temperature")
        if _is_weather_number(value):
            temperatures.append(value)
    return {
        "city": place.get("name") or city,
        "country": place.get("country_code") or "",
        "temperature": round(temperature) if _is_weather_number(temperature) else None,
        "minimum": round(min(temperatures)) if temperatures else None,
        "maximum": round(max(temperatures)) if temperatures else None,
        "description": WEATHER_BACKUP_DESCRIPTIONS.get(
            symbol, "condizioni variabili"
        ),
        "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(
            timespec="seconds"
        ),
    }


# The hub's "god's eye": live views drawn on request. Sources are public and
# keyless on purpose, so the same code serves the desktop and the hosted app.

WORLD_USER_AGENT = "NOKK/1.0 (personal assistant; +https://github.com/MrFranz2010/ai)"
WORLD_PLANE_RADIUS_KM = 60
WORLD_MAX_PLANES = 8
WORLD_MAX_IMAGES = 6
WORLD_CACHE_SECONDS = 30
WORLD_GEOCACHE_SECONDS = 3600
WORLD_PLANE_SOURCES = (
    "https://opendata.adsb.fi/api/v3/lat/{lat}/lon/{lon}/dist/{radius}",
    "https://api.adsb.lol/v2/point/{lat}/{lon}/{radius}",
)
WORLD_OPENSKY_URL = "https://opensky-network.org/api/states/all"
WORLD_IMAGES_URL = "https://commons.wikimedia.org/w/api.php"
WORLD_EMBED_URL = "https://embed.windy.com/embed2.html"
WORLD_WEBCAMS_PAGE = "https://www.windy.com/-Webcams/webcams"
WORLD_WEBCAMS_API = "https://api.windy.com/webcams/api/v3/webcams"
world_cache = {}
world_cache_lock = threading.Lock()


def _world_json(url, parameters=None, headers=None, timeout=15):
    """One call to a public world service, with NOKK's own error wording."""
    request_url = url if not parameters else f"{url}?{urlencode(parameters)}"
    request = Request(
        request_url,
        headers={"User-Agent": WORLD_USER_AGENT, **(headers or {})},
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        status = error.code
        error.close()
        raise RuntimeError(
            f"Il servizio ha rifiutato la richiesta (HTTP {status})."
        ) from None
    except URLError:
        raise RuntimeError("Impossibile raggiungere il servizio.") from None
    except (OSError, TimeoutError):
        raise RuntimeError("Il servizio non ha risposto in tempo.") from None
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise RuntimeError("Il servizio ha risposto in modo non valido.") from None


def _world_cached(key, builder, seconds=WORLD_CACHE_SECONDS):
    now = time.time()
    with world_cache_lock:
        cached = world_cache.get(key)
    if cached is not None and now - cached["at"] < seconds:
        return cached["value"]
    value = builder()
    with world_cache_lock:
        world_cache[key] = {"at": time.time(), "value": value}
    return value


def world_city(city=None):
    """Resolve a city name to coordinates, reusing the weather geocoder."""
    name = " ".join(str(city or "").split())
    if not name:
        with config_lock:
            name = " ".join(str(config.get("weather_city") or "").split())
    if not name:
        raise ValueError("Dimmi la città: non è impostata nelle preferenze.")
    if len(name) > 80:
        raise ValueError("Il nome della città è troppo lungo.")
    place = _world_cached(
        ("place", name.lower()),
        lambda: _weather_place([name]),
        WORLD_GEOCACHE_SECONDS,
    )
    if place is None:
        raise RuntimeError(f"Città non trovata: {name}.")
    return {
        "name": str(place.get("name") or name),
        "country": str(place.get("country_code") or "").upper(),
        "latitude": float(place["latitude"]),
        "longitude": float(place["longitude"]),
    }


def _world_distance_km(lat1, lon1, lat2, lon2):
    radius = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    value = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    return 2 * radius * math.asin(min(1.0, math.sqrt(value)))


def _plane_item(callsign, model, altitude_ft, speed_kmh, latitude, longitude, origin):
    return {
        "callsign": callsign or "Sconosciuto",
        "model": model,
        "altitude_ft": (
            int(round(altitude_ft)) if _is_weather_number(altitude_ft) else None
        ),
        "speed_kmh": (
            int(round(speed_kmh)) if _is_weather_number(speed_kmh) else None
        ),
        "distance_km": round(
            _world_distance_km(origin[0], origin[1], latitude, longitude), 1
        ),
    }


def _planes_view(planes, place):
    planes.sort(key=lambda plane: plane["distance_km"])
    return {
        "kind": "planes",
        "place": place["name"],
        "count": len(planes),
        "title": f"Aerei sopra {place['name']}",
        "subtitle": (
            f"{len(planes)} in volo entro {WORLD_PLANE_RADIUS_KM} km"
            if planes
            else f"Nessun aereo rilevato entro {WORLD_PLANE_RADIUS_KM} km"
        ),
        "items": planes[:WORLD_MAX_PLANES],
    }


def _planes_from_feed(payload, origin, place):
    """adsb.fi and adsb.lol both answer with readsb-style aircraft."""
    entries = payload.get("ac") if isinstance(payload, dict) else None
    planes = []
    for entry in entries or []:
        if not isinstance(entry, dict):
            continue
        latitude, longitude = entry.get("lat"), entry.get("lon")
        if not (_is_weather_number(latitude) and _is_weather_number(longitude)):
            continue
        altitude = entry.get("alt_baro")
        if not _is_weather_number(altitude):
            altitude = entry.get("alt_geom")
        speed = entry.get("gs")
        planes.append(_plane_item(
            str(entry.get("flight") or "").strip()
            or str(entry.get("hex") or "").upper(),
            str(entry.get("t") or entry.get("desc") or "").strip(),
            altitude if _is_weather_number(altitude) else None,
            speed * 1.852 if _is_weather_number(speed) else None,
            latitude, longitude, origin,
        ))
    return _planes_view(planes, place)


def _planes_from_opensky(payload, origin, place):
    states = payload.get("states") if isinstance(payload, dict) else None
    planes = []
    for state in states or []:
        if not isinstance(state, list) or len(state) < 14:
            continue
        longitude, latitude = state[5], state[6]
        if not (_is_weather_number(latitude) and _is_weather_number(longitude)):
            continue
        altitude = state[13] if _is_weather_number(state[13]) else state[7]
        speed = state[9]
        planes.append(_plane_item(
            str(state[1] or "").strip() or str(state[0] or "").upper(),
            "",
            altitude * 3.28084 if _is_weather_number(altitude) else None,
            speed * 3.6 if _is_weather_number(speed) else None,
            latitude, longitude, origin,
        ))
    return _planes_view(planes, place)


def planes_overhead(city=None):
    """Aircraft currently flying around a city, the nearest first."""
    place = world_city(city)
    origin = (place["latitude"], place["longitude"])

    def fetch():
        failures = []
        for template in WORLD_PLANE_SOURCES:
            url = template.format(
                lat=f"{origin[0]:.4f}", lon=f"{origin[1]:.4f}",
                radius=WORLD_PLANE_RADIUS_KM,
            )
            try:
                return _planes_from_feed(_world_json(url), origin, place)
            except RuntimeError as error:
                failures.append(str(error))
        latitude_span = WORLD_PLANE_RADIUS_KM / 111.0
        longitude_span = latitude_span / max(
            0.1, math.cos(math.radians(origin[0]))
        )
        try:
            payload = _world_json(WORLD_OPENSKY_URL, {
                "lamin": f"{origin[0] - latitude_span:.4f}",
                "lamax": f"{origin[0] + latitude_span:.4f}",
                "lomin": f"{origin[1] - longitude_span:.4f}",
                "lomax": f"{origin[1] + longitude_span:.4f}",
            })
        except RuntimeError as error:
            failures.append(str(error))
            raise RuntimeError(
                "Aerei non disponibili: " + " ".join(failures[:2])
            ) from None
        return _planes_from_opensky(payload, origin, place)

    return _world_cached(
        ("planes", round(origin[0], 2), round(origin[1], 2)), fetch
    )


def webcams_view(city=None):
    """A live map around the city, plus real webcams when a key is set."""
    place = world_city(city)
    latitude, longitude = place["latitude"], place["longitude"]
    view = {
        "kind": "webcams",
        "place": place["name"],
        "title": f"Webcam intorno a {place['name']}",
        "subtitle": "Mappa live. Aggiungi WINDY_WEBCAMS_KEY per le webcam.",
        "embed": (
            f"{WORLD_EMBED_URL}?lat={latitude:.4f}&lon={longitude:.4f}"
            "&zoom=6&overlay=radar&menu=&message=&marker=&calendar=now"
            "&pressure=&type=map&location=coordinates&detail="
            "&metricWind=default&metricTemp=default&radarRange=-1"
        ),
        "link": (
            f"{WORLD_WEBCAMS_PAGE}?webcams,{latitude:.4f},{longitude:.4f},7"
        ),
        "items": [],
    }
    key = os.environ.get("WINDY_WEBCAMS_KEY", "").strip()
    if not key:
        return view
    try:
        payload = _world_json(
            WORLD_WEBCAMS_API,
            {
                "near": f"{latitude:.4f},{longitude:.4f},{WORLD_PLANE_RADIUS_KM}",
                "limit": WORLD_MAX_IMAGES,
                "include": "images,location,urls",
            },
            headers={"x-windy-api-key": key},
        )
    except RuntimeError as error:
        view["subtitle"] = str(error)
        return view
    cams = payload.get("webcams") if isinstance(payload, dict) else None
    items = []
    for cam in cams or []:
        if not isinstance(cam, dict):
            continue
        images = cam.get("images") or {}
        thumbnail = (images.get("current") or {}).get("thumbnail") or (
            images.get("daylight") or {}
        ).get("thumbnail")
        if not isinstance(thumbnail, str):
            continue
        urls = cam.get("urls") or {}
        items.append({
            "url": thumbnail,
            "link": str(urls.get("detail") or view["link"]),
            "caption": str(cam.get("title") or "Webcam")[:120],
        })
    if items:
        view["items"] = items
        view["subtitle"] = f"{len(items)} webcam vicine"
    return view


def world_view(arguments):
    """The assistant's god's eye: images, planes or webcams for the hub."""
    action = arguments.get("action")
    city = arguments.get("city")
    query = arguments.get("query")
    if action == "images":
        target = " ".join(str(query or "").split()) or " ".join(
            str(city or "").split()
        )
        if not target:
            raise ValueError("Dimmi cosa cercare nelle immagini.")
        view = search_images(target)
        reply = (
            f"Ho trovato {len(view['items'])} immagini per {target}: "
            "le vedi nel hub."
        )
    elif action == "planes":
        view = planes_overhead(city)
        if view["count"]:
            nearest = view["items"][0]
            detail = nearest["callsign"]
            if nearest["altitude_ft"]:
                feet = f"{nearest['altitude_ft']:,}".replace(",", ".")
                detail += f" a {feet} ft"
            reply = (
                f"{view['count']} aerei in volo entro "
                f"{WORLD_PLANE_RADIUS_KM} km da {view['place']}: "
                f"il più vicino è {detail}."
            )
        else:
            reply = (
                f"Nessun aereo rilevato sopra {view['place']} in questo momento."
            )
    elif action == "webcams":
        view = webcams_view(city)
        reply = (
            f"Ho preparato la vista delle webcam intorno a {view['place']}."
        )
    else:
        raise ValueError("Scegli immagini, aerei o webcam.")
    return {"reply": reply, "view": view}


# The hub's own globe. God's Eye View is one app built on public, keyless
# feeds; NOKK reads the same feeds itself, so the hub needs no second server
# running. The browser draws the result on a MapLibre globe (web/vendor) and
# asks this server for the data, which also keeps the fetching and caching in
# one place and out of the page.

GLOBE_CACHE_SECONDS = 60
GLOBE_DEFAULT_RADIUS_KM = 180.0
GLOBE_MAX_RADIUS_KM = 900.0
globe_cache = {}
globe_cache_lock = threading.Lock()
GLOBE_ACTIONS = (
    "flights", "military", "satellites", "cameras",
    "earthquakes", "radio", "events", "radar", "starlink", "nearby",
)
# The main Overpass instance is the busiest one: it answers 502 for minutes at
# a time, so the mirrors that do answer are asked first, all at once.
OVERPASS_ENDPOINTS = (
    "https://overpass.openstreetmap.fr/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
)


# adsb.lol and adsb.fi answer with the same readsb rows. Both cap the calls per
# day, so one of them running out is the normal case, not an outage.
GLOBE_PLANE_SOURCES = (
    ("adsb.lol", "https://api.adsb.lol/v2/point/{lat:.4f}/{lon:.4f}/{nm}"),
    (
        "adsb.fi",
        "https://opendata.adsb.fi/api/v3/lat/{lat:.4f}/lon/{lon:.4f}/dist/{nm}",
    ),
)


def _overpass_race(query, timeout=8):
    """The first mirror that answers wins, but never later than the deadline:
    a mirror that trickles for half a minute must not hold the whole layer."""
    body = urlencode({"data": query})
    pool = ThreadPoolExecutor(max_workers=len(OVERPASS_ENDPOINTS))
    pending = {
        pool.submit(_globe_request, endpoint, body, timeout): endpoint
        for endpoint in OVERPASS_ENDPOINTS
    }
    try:
        for future in as_completed(pending, timeout=timeout):
            try:
                return json.loads(future.result())
            except Exception:  # noqa: BLE001 - the next mirror may answer
                continue
    except FuturesTimeout:
        pass
    finally:
        for future in pending:
            future.cancel()
        # No wait: the mirror that is still thinking must not delay the answer.
        pool.shutdown(wait=False)
    raise RuntimeError("La mappa delle telecamere non risponde.")


# Most surveillance nodes are plain poles, but the ones tagged contact:webcam
# (or url/image) publish a picture or a page: those are the cameras you can
# actually watch, so their stream travels with the point.
CAMERA_STREAM_TAGS = ("contact:webcam", "webcam", "camera:url")
CAMERA_PAGE_TAGS = ("url", "website", "image")


# Only the nodes that name an address are asked for. Asking for every
# man_made=surveillance node in the box filled the reply's limit with poles that
# publish nothing: in the Alps that is 2000+ poles against a few hundred cameras
# with a picture, so the watchable ones never fit and the layer looked empty.
CAMERA_QUERY_TAGS = (
    'nwr["contact:webcam"]',
    'nwr["webcam"]',
    'nwr["camera:url"]',
    'node["man_made"="surveillance"]["contact:webcam"]',
    'node["man_made"="surveillance"]["surveillance:type"="webcam"]',
    'node["man_made"="surveillance"]["url"]',
    'node["man_made"="surveillance"]["website"]',
    'node["man_made"="surveillance"]["image"]',
)

# A camera patch is a square of nodes only. The rail's radius picks its size, so
# 50 km and 600 km no longer show the same patch. The boxes are wider than they
# were: cameras with a picture are rare on the ground (a few hundred over the
# whole Alps), so a city-sized square only ever held a handful of them.
CAMERA_BOXES = (
    (60.0, 0.5, 250),
    (120.0, 0.75, 350),
    (250.0, 1.0, 450),
    (500.0, 1.2, 600),
    (GLOBE_MAX_RADIUS_KM, 1.35, 700),
)


# Some cameras publish a page, not a picture: OSM's contact:webcam often points
# at a site (viewsurf, webcam-ski, roundshot, balisemeteo) that builds the frame
# with its own scripts. Pointing an <img> at that address fails silently, an
# http:// picture is blocked by the page's own CSP, and a host the iPad cannot
# reach never loads at all. The hub fetches it instead and hands back the
# picture it found.
CAMERA_IMAGE_TYPES = {
    "image/jpeg", "image/jpg", "image/pjpeg", "image/png",
    "image/webp", "image/gif", "image/avif",
}
CAMERA_IMAGE_BYTES = 6 * 1024 * 1024
CAMERA_PICTURE_TIMEOUT = 8
CAMERA_PICTURE_FRESH_SECONDS = 25
# A failed address is remembered briefly: a broken camera must not be asked
# again on every refresh, but one slow answer must not hide it for ten minutes.
CAMERA_PICTURE_BROKEN_SECONDS = 90
CAMERA_PICTURE_TRIES = 8
CAMERA_PICTURE_AGENT = (
    "Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)
CAMERA_PICTURE_WORDS = re.compile(
    r"megacam|panoram|webcam|snapshot|camera|kamera|live", re.I
)
# A page is full of decoration: a logo shown as if it were the camera would be
# worse than saying the camera has no picture.
CAMERA_DECORATION = re.compile(
    r"logo|icon|favicon|sprite|avatar|banner|badge|spacer|pixel|social|flag|"
    r"spinner|loading|\.svg(?:$|\?)|\.gif(?:$|\?)",
    re.I,
)
# Smaller than this it is decoration, not a frame.
CAMERA_PICTURE_MIN_BYTES = 4096
camera_pictures = {}

# The layer has to check a few hundred addresses before it can keep the ones
# that answer: sixteen at a time kept an answer 30 seconds away, so the pool is
# wider and the whole check has a deadline of its own. A camera that answered is
# remembered for half an hour and no longer costs a fetch, which is what makes
# the next build of the same area quick.
CAMERA_LIVE_TARGET = 90
CAMERA_LIVE_WORKERS = 24
CAMERA_LIVE_SECONDS = 18
CAMERA_LIVE_GOOD_SECONDS = 1800
CAMERA_LIVE_BROKEN_SECONDS = 300
camera_live = {}


# Watching a camera: the viewer asks again and again, and the answer is only
# downloaded when it really changed. The picture address, its bytes and the
# validators the camera sends are kept here.
CAMERA_PROBE_INTERVAL = 0.8
CAMERA_STREAM_SECONDS = 600
camera_watch = {}
camera_streams = {}


# A tap on the globe is a question about a place: who is there and how high is
# the ground. Both answers come from public, keyless services.
GLOBE_POINT_REVERSE_URL = "https://nominatim.openstreetmap.org/reverse"
GLOBE_POINT_ELEVATION_URL = "https://api.open-meteo.com/v1/elevation"


# God's Eye View (github.com/bilawalsidhu/gods-eye-view) runs on the same
# machine and serves its tools over MCP at /mcp. NOKK asks it from the server,
# so the browser needs no MCP client and the local transport stays local.
# Its own globe is optional: the hub now draws the keyless feeds itself.

GODS_EYE_DEFAULT_URL = os.environ.get("GODS_EYE_URL", "http://localhost:4173").rstrip("/")
GODS_EYE_TIMEOUT = 30
GODS_EYE_ACTIONS = {
    "planes": "aircraft_in_area",
    "cameras": "find_cctv_cameras",
    "satellites": "satellites_overhead",
    "globe": "show_in_gods_eye_view",
    "situation": "situation_brief",
    "military": "military_awareness",
    "earthquakes": "get_earthquakes",
}
GODS_EYE_TITLES = {
    "aircraft_in_area": "Aerei in zona · God's Eye View",
    "find_cctv_cameras": "Telecamere pubbliche · God's Eye View",
    "satellites_overhead": "Satelliti sopra la zona · God's Eye View",
    "show_in_gods_eye_view": "Globo God's Eye View",
    "situation_brief": "Situazione della zona · God's Eye View",
    "military_awareness": "Traffico militare · God's Eye View",
    "get_earthquakes": "Terremoti · God's Eye View",
}
# The globe's own geocoder is not always reachable, so the bridge resolves the
# city here and sends coordinates: `area` for the area tools, `location` for
# the point tools (satellites_overhead, military_awareness).
GODS_EYE_AREA_ACTIONS = frozenset({"planes", "cameras", "globe", "situation"})
GODS_EYE_POINT_ACTIONS = frozenset({"satellites", "military"})
godseye_cache = {"at": 0.0, "tools": None}
godseye_cache_lock = threading.Lock()


def gods_eye_url():
    """Where God's Eye View runs: the hub setting wins over the env default.

    One address serves both sides, the server bridge and the iframe, so a phone
    on the same network can use the hub too (set the machine's LAN address).
    """
    with hub_lock:
        configured = hub_settings.get("gods_eye_url") or ""
    return configured or GODS_EYE_DEFAULT_URL


def gods_eye_frame_origin():
    parts = urlsplit(gods_eye_url())
    if parts.netloc:
        return f"{parts.scheme}://{parts.netloc}"
    return gods_eye_url()


def _url_host_name(value):
    """Hostname from a Host header or an origin: lowercase, without port."""
    raw = str(value or "").strip()
    if not raw:
        return ""
    if "://" in raw:
        raw = urlsplit(raw).netloc
    raw = raw.rsplit("@", 1)[-1]
    if raw.startswith("["):
        return raw[1:].split("]", 1)[0].lower()
    return raw.split(":", 1)[0].lower()


LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1", "0.0.0.0", "[::1]"})


def gods_eye_browser_url(request_host=None):
    """The globe address a browser can load.

    God's Eye View usually runs next to NOKK on 127.0.0.1, which is correct for
    the server bridge but means "this device" inside the browser: a phone or a
    second computer then frames a page that is not there. When the hub is
    opened from another device, its Host header is the address of this machine,
    so the frame gets that host with the globe's own port.
    """
    url = gods_eye_url()
    parts = urlsplit(url)
    page_host = _url_host_name(request_host)
    if not parts.netloc or not page_host or page_host in LOOPBACK_HOSTS:
        return url
    if _url_host_name(parts.netloc) not in LOOPBACK_HOSTS:
        return url
    host = f"[{page_host}]" if ":" in page_host else page_host
    return f"{parts.scheme}://{host}:{parts.port}" if parts.port else f"{parts.scheme}://{host}"


def gods_eye_embed_url(request_host=None):
    return f"{gods_eye_browser_url(request_host)}/?embed=1"


def _godseye_rpc(method, params, timeout=GODS_EYE_TIMEOUT):
    payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    request = Request(
        f"{gods_eye_url()}/mcp",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
    except HTTPError as error:
        status = error.code
        error.close()
        raise RuntimeError(
            f"God's Eye View ha rifiutato la richiesta (HTTP {status})."
        ) from None
    except (URLError, OSError, TimeoutError):
        raise RuntimeError(
            "God's Eye View non risponde: avvialo con npm run dev su "
            f"{gods_eye_url()} e riprova."
        ) from None
    try:
        answer = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise RuntimeError("God's Eye View ha risposto in modo non valido.") from None
    if not isinstance(answer, dict):
        raise RuntimeError("God's Eye View ha risposto in modo non valido.")
    failure = answer.get("error")
    if failure:
        if isinstance(failure, dict):
            failure = failure.get("message") or "errore sconosciuto"
        raise RuntimeError(f"God's Eye View: {failure}")
    result = answer.get("result")
    return result if isinstance(result, dict) else {}


def godseye_tools(refresh=False):
    now = time.time()
    with godseye_cache_lock:
        cached = dict(godseye_cache)
    if not refresh and cached["tools"] is not None and now - cached["at"] < 120:
        return cached["tools"]
    result = _godseye_rpc("tools/list", {})
    tools = [
        item.get("name")
        for item in result.get("tools") or []
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    ]
    with godseye_cache_lock:
        godseye_cache.update({"at": time.time(), "tools": tools})
    return tools


def godseye_status(request_host=None):
    with hub_lock:
        address = hub_settings.get("gods_eye_url") or ""
    url = gods_eye_url()
    browser_url = gods_eye_browser_url(request_host)
    embed = gods_eye_embed_url(request_host)
    try:
        tools = godseye_tools()
    except RuntimeError as error:
        return {
            "configured": True, "url": url, "address": address,
            "default_url": GODS_EYE_DEFAULT_URL, "browser_url": browser_url,
            "reachable": False, "embed": embed, "tools": 0,
            "error": str(error),
        }
    return {
        "configured": True, "url": url, "address": address,
        "default_url": GODS_EYE_DEFAULT_URL, "browser_url": browser_url,
        "reachable": True, "embed": embed, "tools": len(tools), "error": "",
    }


def _godseye_payload(result):
    """MCP answers carry the summary and the data structured or as JSON text."""
    data = result.get("structuredContent")
    summary = ""
    if isinstance(data, dict) and isinstance(data.get("summary"), str):
        summary = data["summary"]
    for item in result.get("content") or []:
        if not isinstance(item, dict) or item.get("type") != "text":
            continue
        text = item.get("text")
        if not isinstance(text, str):
            continue
        try:
            parsed = json.loads(text)
        except (json.JSONDecodeError, ValueError):
            continue
        if not isinstance(parsed, dict):
            continue
        if not summary and isinstance(parsed.get("summary"), str):
            summary = parsed["summary"]
        if not isinstance(data, dict) and isinstance(parsed.get("data"), dict):
            data = parsed["data"]
    return summary, data if isinstance(data, dict) else {}


def godseye_call(tool, arguments=None):
    if tool == "panel_request":
        raise ValueError("Quello strumento serve solo al pannello di God's Eye View.")
    if not isinstance(arguments, dict):
        raise ValueError("Gli argomenti per God's Eye View devono essere un oggetto.")
    result = _godseye_rpc("tools/call", {"name": tool, "arguments": arguments})
    summary, data = _godseye_payload(result)
    if result.get("isError"):
        raise RuntimeError(summary or f"God's Eye View non ha completato {tool}.")
    url = data.get("url") if isinstance(data.get("url"), str) else ""
    return {"tool": tool, "summary": summary, "data": data, "url": url}


def godseye_request(arguments, request_host=None):
    """Map a hub action to a God's Eye View tool and return its link."""
    action = arguments.get("action")
    tool = GODS_EYE_ACTIONS.get(action)
    if tool is None:
        raise ValueError(
            "Scegli aerei, telecamere, satelliti, globo, situazione, "
            "militare o terremoti."
        )
    call_arguments = {}
    place = ""
    if action in GODS_EYE_AREA_ACTIONS or action in GODS_EYE_POINT_ACTIONS:
        resolved = world_city(arguments.get("city"))
        place = resolved["name"]
        point = {"lat": resolved["latitude"], "lon": resolved["longitude"]}
        if action in GODS_EYE_POINT_ACTIONS:
            call_arguments = {"location": point}
        else:
            call_arguments = {
                "area": {**point, "radius_km": WORLD_PLANE_RADIUS_KM},
            }
    outcome = godseye_call(tool, call_arguments)
    summary = outcome["summary"] or ""
    view = {
        "kind": "godseye",
        "tool": tool,
        "place": place,
        "title": GODS_EYE_TITLES.get(tool, "God's Eye View"),
        "subtitle": summary or f"Vista pronta su {gods_eye_url()}",
        "url": outcome["url"],
    }
    globe = outcome["data"].get("view")
    view["globe"] = {
        "embed": gods_eye_embed_url(request_host),
        "view": globe if isinstance(globe, dict) else {},
    }
    reply = summary or (
        f"God's Eye View ha preparato {GODS_EYE_TITLES.get(tool, 'la vista')}."
    )
    if outcome["url"]:
        if not reply.endswith((".", "!", "?")):
            reply += "."
        reply += " Il link apre il globo sulla stessa vista."
    return {"reply": reply, "view": view, "url": outcome["url"], "tool": tool}


search_extra_provider = None


def collect_search_documents():
    """Everything the in-app search can look at, gathered once per query."""
    documents = []
    with config_lock:
        events = [dict(item) for item in planner["events"]]
        tasks = [dict(item) for item in planner["tasks"]]
        procedures = [dict(item) for item in workflows]
    for kind, items in (("event", events), ("task", tasks)):
        for item in items:
            documents.append(make_document(
                kind,
                item.get("id"),
                item.get("title", ""),
                item.get("description", "") or "",
                {"starts_at": item.get("starts_at"), "due_date": item.get("due_date")},
            ))
    for item in procedures:
        documents.append(make_document(
            "workflow", item.get("id"), item.get("name", ""), item.get("prompt", "")
        ))
    loader = user_memory_loader
    if callable(loader):
        try:
            for index, fact in enumerate(loader()):
                documents.append(make_document(
                    "nota", f"memory-{index}", _strip_memory_file_prefix(fact), fact
                ))
        except Exception:  # noqa: BLE001 - search must never fail on state
            pass
    provider = search_extra_provider
    if callable(provider):
        try:
            documents.extend(provider())
        except Exception:  # noqa: BLE001 - search must never fail on state
            pass
    return documents


briefing_sent_day = None


def build_daily_briefing(now=None):
    return build_briefing(_runtime(), now)


def _maybe_send_briefing(now=None):
    """Send the morning briefing once a day at the configured time."""
    global briefing_sent_day
    with config_lock:
        enabled = config["briefing_enabled"]
        briefing_time = config["briefing_time"]
    if not enabled:
        return False
    now = now or _telegram_reminder_now()
    today = now.strftime("%Y-%m-%d")
    if briefing_sent_day == today:
        return False
    hour, minute = (int(part) for part in briefing_time.split(":"))
    scheduled = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    elapsed = (now - scheduled).total_seconds()
    if elapsed < 0 or elapsed > TELEGRAM_REMINDER_WINDOW_SECONDS:
        return False
    message = build_daily_briefing(now)
    delivered = _send_push_notification(
        "NOKK · briefing", message, f"briefing-{today}"
    ) > 0
    with telegram_lock:
        bot = telegram_config.copy()
    chats = bot.get("authorized_chats") or []
    if bot.get("token") and chats:
        for chat_id in chats:
            try:
                _send_telegram_message(bot["token"], int(chat_id), message)
                delivered = True
            except (RuntimeError, ValueError, OSError) as error:
                print(f"Telegram briefing: invio non riuscito: {error}")
    if delivered:
        briefing_sent_day = today
    return delivered


def _maybe_send_telegram_reminder(now=None):
    global telegram_reminder_sent_day
    with telegram_lock:
        bot = telegram_config.copy()
    if not bot.get("token") or not bot.get("reminder_enabled", True):
        return False
    chats = bot.get("authorized_chats") or []
    if not chats:
        return False
    now = now or _telegram_reminder_now()
    today = now.strftime("%Y-%m-%d")
    if bot.get("reminder_last_sent") == today or telegram_reminder_sent_day == today:
        return False
    reminder_time = bot.get("reminder_time", TELEGRAM_REMINDER_DEFAULT_TIME)
    if (
        not isinstance(reminder_time, str)
        or not TELEGRAM_REMINDER_TIME_PATTERN.fullmatch(reminder_time)
    ):
        return False
    hour, minute = (int(part) for part in reminder_time.split(":"))
    scheduled = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    elapsed = (now - scheduled).total_seconds()
    if elapsed < 0 or elapsed > TELEGRAM_REMINDER_WINDOW_SECONDS:
        return False
    message = build_timetable_reminder(now, _telegram_memory_facts())
    if not message:
        return False
    delivered = False
    for chat_id in chats:
        try:
            _send_telegram_message(bot["token"], int(chat_id), message)
            delivered = True
        except (RuntimeError, ValueError, OSError) as error:
            print(f"Telegram promemoria: invio non riuscito: {error}")
    if not delivered:
        return False
    telegram_reminder_sent_day = today
    with telegram_lock:
        if telegram_config.get("token") != bot.get("token"):
            return True
        updated = telegram_config.copy()
        updated["reminder_last_sent"] = today
        try:
            save_telegram_file(updated)
        except Exception as error:
            print(f"Telegram promemoria: stato non salvato: {error}")
        telegram_config.update(updated)
    return True


def _handle_telegram_update(update):
    global telegram_pairing
    message = update.get("message") if isinstance(update, dict) else None
    if not isinstance(message, dict):
        return
    chat = message.get("chat")
    sender = message.get("from")
    text = message.get("text")
    if (
        not isinstance(chat, dict)
        or chat.get("type") != "private"
        or not isinstance(sender, dict)
        or sender.get("id") != chat.get("id")
        or isinstance(chat.get("id"), bool)
        or not isinstance(chat.get("id"), int)
        or not isinstance(text, str)
        or len(text) > MAX_TELEGRAM_MESSAGE_LENGTH
    ):
        return

    chat_id = str(chat["id"])
    with telegram_lock:
        bot = telegram_config.copy()
        pairing = telegram_pairing.copy() if telegram_pairing else None
    if not bot["token"]:
        return

    if chat_id not in bot["authorized_chats"]:
        command = text.strip().split(maxsplit=1)
        if (
            len(command) == 2
            and command[0].split("@", 1)[0] == "/pair"
            and pairing is not None
            and pairing["expires_at"] > time.time()
            and secrets.compare_digest(command[1].strip(), pairing["code"])
        ):
            with telegram_lock:
                if (
                    telegram_pairing is None
                    or telegram_pairing["expires_at"] <= time.time()
                    or not secrets.compare_digest(
                        command[1].strip(), telegram_pairing["code"]
                    )
                ):
                    return
                updated = telegram_config.copy()
                if chat_id not in updated["authorized_chats"]:
                    updated["authorized_chats"].append(chat_id)
                try:
                    save_telegram_file(updated)
                except OSError:
                    print("Telegram: impossibile salvare la chat autorizzata.")
                    return
                telegram_config.update(updated)
                telegram_pairing = None
            _send_telegram_message(
                bot["token"],
                chat["id"],
                "Chat collegata a NOKK. Ora puoi scrivermi qui in privato.",
            )
        return

    pipeline_reply = bot_pipelines.telegram_reply(text)
    if pipeline_reply is not None:
        _send_telegram_message(bot["token"], chat["id"], pipeline_reply)
        return
    workspace_reply = nokk_workspace.telegram_reply(text)
    if workspace_reply is not None:
        _send_telegram_message(bot["token"], chat["id"], workspace_reply)
        return

    command = text.strip().split(maxsplit=1)[0].split("@", 1)[0].casefold()
    if command in {"/briefing", "/orario", "/oggi", "/data", "/compiti", "/nuova"}:
        now = _telegram_reminder_now()
        if command == "/briefing":
            message = build_daily_briefing(now)
        elif command == "/data":
            message = build_current_datetime_message(now)
        elif command == "/orario":
            message = build_weekly_timetable(now, _telegram_memory_facts())
        elif command == "/compiti":
            message = build_tasks_message(now, _telegram_planner_tasks())
        elif command == "/nuova":
            with telegram_conversations_lock:
                telegram_conversations.pop(chat_id, None)
            message = (
                "Chat azzerata: riparto da zero. Orario e memoria restano "
                "salvati."
            )
        else:
            message = build_timetable_reminder(now, _telegram_memory_facts())
            if not message:
                message = (
                    "Non risultano materie per oggi. Controlla l'orario "
                    "salvato nella sezione Profilo per NOKK."
                )
        _send_telegram_message(bot["token"], chat["id"], message)
        return

    if not text.strip():
        return
    with config_lock:
        server_config = config.copy()
    # Il bot risponde con il provider, il modello e il prompt del proprietario.
    active_config = personal_data.effective_config(
        personal_data.current_user(), server_config
    )
    if not active_config["api_key"]:
        _send_telegram_message(
            bot["token"],
            chat["id"],
            "Configura prima un provider AI nelle impostazioni di NOKK.",
        )
        return
    active_config["terminal_enabled"] = False
    active_config["app_tools_enabled"] = True
    active_config["system_prompt"] = "\n\n".join(
        part for part in (
            active_config["system_prompt"],
            "Questa conversazione arriva da Telegram. Non hai accesso al terminale. "
            "Puoi usare le funzioni NOKK per calendario, attività e procedure.",
        ) if part
    )

    with telegram_conversations_lock:
        history = telegram_conversations.setdefault(chat_id, [])
        history.append({"role": "user", "content": text})
        history[:] = history[-38:]
        messages = [item.copy() for item in history]

    job_id = uuid.uuid4().hex
    with chat_jobs_lock:
        chat_jobs[job_id] = {
            "status": "running",
            "created_at": time.time(),
            "updated_at": time.time(),
            "tool_events": [],
            "workspace": active_config["workspace"],
            "approved": None,
            "ephemeral": True,
        }
    run_chat_job(job_id, messages, active_config)
    with chat_jobs_lock:
        job = chat_jobs.get(job_id, {}).copy()
        chat_jobs.pop(job_id, None)
    if job.get("status") != "complete":
        _send_telegram_message(
            bot["token"],
            chat["id"],
            f"NOKK non è riuscita a completare la richiesta: "
            f"{job.get('error', 'errore non specificato')}",
        )
        return
    reply = job.get("reply", "")
    with telegram_conversations_lock:
        telegram_conversations[chat_id].append({
            "role": "assistant", "content": reply,
        })
        telegram_conversations[chat_id][:] = telegram_conversations[chat_id][-38:]
    _send_telegram_message(bot["token"], chat["id"], reply)


def publish_telegram_commands(token):
    """Expose NOKK's commands in Telegram's "/" menu."""
    if not isinstance(token, str) or not token:
        return False
    try:
        telegram_api_call(
            token,
            "setMyCommands",
            {"commands": [dict(item) for item in TELEGRAM_BOT_COMMANDS]},
        )
    except RuntimeError as error:
        print(f"Telegram: comandi non pubblicati: {error}")
        return False
    return True


def start_telegram_polling():
    global telegram_polling_thread, telegram_reminder_thread, telegram_stop_event
    with telegram_lock:
        if telegram_polling_thread and telegram_polling_thread.is_alive():
            telegram_stop_event.set()
        telegram_stop_event = threading.Event()
        telegram_polling_thread = threading.Thread(
            target=_telegram_poll_loop,
            args=(telegram_stop_event,),
            name="nokk-telegram-poll",
            daemon=True,
        )
        telegram_polling_thread.start()
        telegram_reminder_thread = threading.Thread(
            target=_telegram_reminder_loop,
            args=(telegram_stop_event,),
            name="nokk-telegram-reminder",
            daemon=True,
        )
        telegram_reminder_thread.start()


def stop_telegram_polling():
    telegram_stop_event.set()


def store_workflow(data):
    action = data.get("action")
    with config_lock:
        updated = list(workflows)
        if action == "delete":
            workflow_id = data.get("id")
            if not isinstance(workflow_id, str) or not WORKFLOW_ID_PATTERN.fullmatch(
                workflow_id
            ):
                raise ValueError("Identificativo procedura non valido.")
            if not any(item["id"] == workflow_id for item in updated):
                raise ValueError("Procedura non trovata.")
            updated = [item for item in updated if item["id"] != workflow_id]
        elif action == "save":
            workflow_id = data.get("id")
            if workflow_id is None:
                workflow_id = uuid.uuid4().hex
            if not isinstance(workflow_id, str) or not WORKFLOW_ID_PATTERN.fullmatch(
                workflow_id
            ):
                raise ValueError("Identificativo procedura non valido.")
            existing_index = next(
                (
                    index for index, item in enumerate(updated)
                    if item["id"] == workflow_id
                ),
                None,
            )
            if existing_index is None and data.get("id") is not None:
                raise ValueError("Procedura non trovata.")
            existing = (
                updated[existing_index] if existing_index is not None else {}
            )
            replacement = {
                "id": workflow_id,
                "name": data.get("name"),
                "prompt": data.get("prompt"),
                "schedule_enabled": data.get(
                    "schedule_enabled", existing.get("schedule_enabled", False)
                ),
                "schedule_time": data.get(
                    "schedule_time", existing.get("schedule_time", "07:00")
                ),
                "schedule_days": data.get(
                    "schedule_days", existing.get("schedule_days", [])
                ),
                "parameters": data.get(
                    "parameters", existing.get("parameters", [])
                ),
                "last_run": existing.get("last_run"),
                "last_status": existing.get("last_status"),
                "last_result": existing.get("last_result"),
            }
            if existing_index is None:
                updated.append(replacement)
            else:
                updated[existing_index] = replacement
        else:
            raise ValueError("Azione procedura non valida.")

        updated = validate_workflows(updated)
        save_json_file(user_state.path("workflows.json", WORKFLOWS_FILE), updated)
        workflows[:] = updated
        return updated


def _workflow_now():
    if ZoneInfo is not None:
        try:
            return datetime.datetime.now(ZoneInfo(WORKFLOW_TIMEZONE))
        except Exception:
            pass
    return datetime.datetime.now().astimezone()


def _workflow_is_due(workflow, now):
    if workflow.get("schedule_enabled") is not True:
        return False
    if now.weekday() not in (workflow.get("schedule_days") or []):
        return False
    schedule_time = workflow.get("schedule_time")
    if (
        not isinstance(schedule_time, str)
        or not CLOCK_TIME_PATTERN.fullmatch(schedule_time)
    ):
        return False
    hour, minute = (int(part) for part in schedule_time.split(":"))
    scheduled = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    elapsed = (now - scheduled).total_seconds()
    if elapsed < 0 or elapsed > WORKFLOW_SCHEDULE_WINDOW_SECONDS:
        return False
    last_run = workflow.get("last_run")
    return not (
        isinstance(last_run, str)
        and last_run[:10] == now.strftime("%Y-%m-%d")
    )


def record_workflow_run(workflow_id, status, result):
    with config_lock:
        updated = [item.copy() for item in workflows]
        target = next(
            (item for item in updated if item["id"] == workflow_id), None
        )
        if target is None:
            return
        target["last_run"] = _workflow_now().isoformat(timespec="seconds")
        target["last_status"] = status
        target["last_result"] = (result or "")[:MAX_WORKFLOW_RESULT_LENGTH]
        updated = validate_workflows(updated)
        save_json_file(user_state.path("workflows.json", WORKFLOWS_FILE), updated)
        workflows[:] = updated


def start_workflow_run(workflow_id, values=None):
    with config_lock:
        workflow = next(
            (item.copy() for item in workflows if item["id"] == workflow_id),
            None,
        )
    if workflow is None:
        raise ValueError("Procedura non trovata.")
    render_workflow_prompt(workflow, values)
    thread = threading.Thread(
        target=run_scheduled_workflow,
        args=(workflow, values),
        name=f"nokk-workflow-run-{workflow_id[:8]}",
        daemon=True,
    )
    thread.start()
    return {"ok": True, "status": "running", "id": workflow_id}


def run_scheduled_workflow(workflow, values=None):
    with config_lock:
        active_config = config.copy()
    if not active_config["api_key"]:
        record_workflow_run(
            workflow["id"],
            "error",
            "Configura un provider AI per eseguire le procedure programmate.",
        )
        return
    active_config["terminal_enabled"] = False
    active_config["app_tools_enabled"] = True
    job_id = uuid.uuid4().hex
    now = time.time()
    with chat_jobs_lock:
        chat_jobs[job_id] = {
            "status": "running",
            "created_at": now,
            "updated_at": now,
            "tool_events": [],
            "workspace": active_config["workspace"],
            "approved": None,
            "ephemeral": True,
        }
    try:
        run_chat_job(
            job_id,
            [{"role": "user", "content": render_workflow_prompt(workflow, values)}],
            active_config,
        )
    except Exception as error:
        print(f"Procedura programmata: {error}")
    with chat_jobs_lock:
        job = chat_jobs.pop(job_id, {}).copy()
    if job.get("status") == "complete":
        record_workflow_run(workflow["id"], "ok", job.get("reply", ""))
    else:
        record_workflow_run(
            workflow["id"],
            "error",
            job.get("error") or "La procedura non ha prodotto un risultato.",
        )


def _workflow_scheduler_loop(stop_event):
    background_jobs.scheduler_loop(stop_event)


def start_workflow_scheduler():
    global workflow_scheduler_thread, workflow_scheduler_stop_event
    if workflow_scheduler_thread and workflow_scheduler_thread.is_alive():
        return
    workflow_scheduler_stop_event = threading.Event()
    workflow_scheduler_thread = threading.Thread(
        target=_workflow_scheduler_loop,
        args=(workflow_scheduler_stop_event,),
        name="nokk-workflow-scheduler",
        daemon=True,
    )
    workflow_scheduler_thread.start()


def stop_workflow_scheduler():
    workflow_scheduler_stop_event.set()


def store_planner_item(data):
    kind = data.get("kind")
    kind_key = {"event": "events", "task": "tasks"}.get(kind)
    if kind_key is None:
        raise ValueError("Seleziona un evento o un'attività.")
    action = data.get("action")
    with config_lock:
        updated = {
            key: [item.copy() for item in planner[key]]
            for key in ("events", "tasks")
        }
        if action == "delete":
            item_id = data.get("id")
            if (
                not isinstance(item_id, str)
                or not PLANNER_ID_PATTERN.fullmatch(item_id)
            ):
                raise ValueError("Identificativo elemento non valido.")
            if not any(item["id"] == item_id for item in updated[kind_key]):
                raise ValueError("Elemento non trovato.")
            updated[kind_key] = [
                item for item in updated[kind_key] if item["id"] != item_id
            ]
        elif action == "save":
            item_id = data.get("id")
            if item_id is None:
                item_id = uuid.uuid4().hex
            if (
                not isinstance(item_id, str)
                or not PLANNER_ID_PATTERN.fullmatch(item_id)
            ):
                raise ValueError("Identificativo elemento non valido.")
            replacement = {
                key: value
                for key, value in data.items()
                if key in {
                    "id", "title", "starts_at", "description",
                    "due_date", "completed", "remind_days_before",
                    "recurrence",
                }
            }
            replacement["id"] = item_id
            existing_index = next(
                (
                    index for index, item in enumerate(updated[kind_key])
                    if item["id"] == item_id
                ),
                None,
            )
            if existing_index is None:
                if data.get("id") is not None:
                    raise ValueError("Elemento non trovato.")
                updated[kind_key].append(replacement)
            else:
                updated[kind_key][existing_index] = replacement
        else:
            raise ValueError("Azione calendario non valida.")

        updated = validate_planner(updated)
        planner_scope.save(updated)
        planner.clear()
        planner.update(updated)
        return {
            key: [item.copy() for item in planner[key]]
            for key in ("events", "tasks")
        }


TIMETABLE_TOOL_DAY_KEYS = (
    "lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato",
)


def _timetable_tool_facts(days):
    if not isinstance(days, dict):
        raise ValueError("Orario non valido.")
    facts = []
    for key, label in zip(TIMETABLE_TOOL_DAY_KEYS, TELEGRAM_WEEKDAYS):
        subjects = days.get(key, [])
        if not isinstance(subjects, list) or len(subjects) > 12:
            raise ValueError(f"Materie non valide per {label}.")
        clean = []
        for subject in subjects:
            if not isinstance(subject, str):
                raise ValueError(f"Materia non valida per {label}.")
            subject = " ".join(subject.split()).strip()
            if not subject or len(subject) > 80:
                raise ValueError(f"Materia non valida per {label}.")
            clean.append(subject)
        if clean:
            facts.append(f"[orario] {label.capitalize()}: {', '.join(clean)}")
    if not facts:
        raise ValueError("L'orario non contiene materie.")
    return facts


def add_user_memory(text):
    """Store one personal fact, ignoring an exact duplicate."""
    if not isinstance(text, str):
        raise ValueError("Il fatto da ricordare deve essere testo.")
    fact = " ".join(text.split()).strip()
    if not fact:
        raise ValueError("Scrivi cosa vuoi che NOKK ricordi.")
    loader = user_memory_loader
    saver = user_memory_saver
    if not callable(loader) or not callable(saver):
        raise ValueError("La memoria personale non è disponibile.")
    current = validate_memories(loader())
    if any(item.casefold() == fact.casefold() for item in current):
        return {"ok": True, "already_saved": True, "fact": fact, "memories": current}
    updated = validate_memories(current + [fact])
    saver(updated)
    return {"ok": True, "already_saved": False, "fact": fact, "memories": updated}


def forget_user_memory(text):
    """Remove one personal fact by exact text."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Indica il fatto da dimenticare.")
    target = " ".join(text.split()).strip().casefold()
    loader = user_memory_loader
    saver = user_memory_saver
    if not callable(loader) or not callable(saver):
        raise ValueError("La memoria personale non è disponibile.")
    current = validate_memories(loader())
    kept = [item for item in current if item.casefold() != target]
    if len(kept) == len(current):
        raise ValueError("Questo fatto non è in memoria.")
    saver(kept)
    return {"ok": True, "fact": text.strip(), "memories": kept}


def home_assistant_request(arguments):
    """Call the configured Home Assistant REST API."""
    with config_lock:
        base_url = config.get("home_assistant_url", "")
        token = config.get("home_assistant_token", "")
    if not base_url or not token:
        raise ValueError(
            "Home Assistant non è collegato: inserisci indirizzo e token "
            "nelle impostazioni dei dati."
        )
    return _home_assistant_request(base_url, token, arguments)


def save_timetable_from_tool(days):
    facts = _timetable_tool_facts(days)
    loader = user_memory_loader
    saver = user_memory_saver
    if not callable(loader) or not callable(saver):
        raise ValueError("La memoria personale non è disponibile.")
    current = loader()
    if not isinstance(current, list):
        current = []
    kept = [
        fact for fact in current
        if not (
            isinstance(fact, str)
            and fact.lstrip().casefold().startswith("[orario")
        )
    ]
    saver(kept + facts)
    return {"ok": True, "days": len(facts), "facts": facts}


MACHINE_MUTATION_ACTIONS = {
    "volume", "volume_up", "volume_down", "mute", "media", "lock",
    "notify", "open_url",
}
MACHINE_INTENT_WORDS = {
    "volume", "audio", "musica", "silenzi", "silenzia", "muto", "muta",
    "blocca", "bloccare", "schermo", "notifica", "notificami", "apri",
    "aprire", "riproduci", "pausa", "ferma", "canzone", "brano", "player",
    "processi", "processo", "rete", "wifi", "connessione", "stato",
    "mute", "lock", "notify", "open", "play", "pause", "next", "previous",
}


def has_machine_control_intent(text):
    if not isinstance(text, str) or not text.strip():
        return False
    words = set(re.findall(r"[a-zà-ÿ0-9'-]+", text.casefold()))
    return bool(words & MACHINE_INTENT_WORDS)


PLANNER_MUTATION_ACTIONS = {"create", "update", "delete"}
PLANNER_MUTATION_WORDS = {
    "aggiungi", "aggiungere", "crea", "creare", "salva", "salvare", "metti",
    "mettere", "inserisci", "inserire", "segna", "segnare", "ricordami",
    "sposta", "spostare", "modifica", "modificare", "aggiorna", "aggiornare",
    "elimina", "eliminare", "cancella", "cancellare", "completa",
    "completare", "add", "create", "save", "schedule", "remind", "remove",
    "delete", "update", "mark",
}
PLANNER_INTENT_WORDS = {
    "calendario", "evento", "eventi", "appuntamento", "appuntamenti",
    "riunione", "riunioni", "impegno", "impegni", "compleanno", "promemoria",
    "scadenza", "scadenze", "task", "attività", "attivita", "compito",
    "compiti", "verifica", "verifiche", "interrogazione", "interrogazioni",
    "calendar", "event", "events", "appointment", "meeting", "deadline",
    "assignment", "homework", "exam", "reminder",
}
STRONG_PLANNER_WORDS = {
    "calendario", "evento", "eventi", "appuntamento", "appuntamenti",
    "riunione", "riunioni", "promemoria", "scadenza", "scadenze", "task",
    "attività", "attivita", "verifica", "verifiche", "interrogazione",
    "interrogazioni", "calendar", "event", "events", "appointment", "meeting",
    "deadline", "reminder",
}
TERMINAL_CONTEXT_WORDS = {
    "terminale", "comando", "comandi", "esegui", "eseguire", "script", "shell",
    "bash", "npm", "git", "python", "pytest", "docker", "build", "file",
    "cartella", "directory", "codice", "progetto", "funzione", "bug", "test",
}
APP_CODE_REFERENCES = {
    "nokk", "tui", "cli", "codice", "sorgente", "sorgenti", "repo",
    "repository", "interfaccia", "app", "applicazione", "programma",
    "versione", "funzionalità", "funzionalita", "feature", "pulsante",
    "menu", "progetto", "script",
}
APP_CODE_ACTIONS = {
    "aggiungi", "aggiungere", "crea", "creare", "modifica", "modificare",
    "cambia", "cambiare", "togli", "togliere", "elimina", "eliminare",
    "sistema", "sistemare", "correggi", "correggere", "implementa",
    "implementare", "aggiorna", "aggiornare", "migliora", "migliorare",
    "controlla", "controllare", "guarda", "guardare", "leggi", "leggere",
    "cerca", "cercare", "trova", "trovare", "rendi", "rendere", "fixa",
    "fixare", "dove", "come", "perché", "perche", "cosa", "quale",
}
AMBIGUOUS_TOPIC_WORDS = {"tema", "temi", "argomento", "argomenti"}
PLANNER_TOPIC_TOOL_NAMES = frozenset({
    "get_app_data", "manage_planner_item", "google_calendar",
    "save_timetable", "manage_workflow",
})


def has_app_code_intent(text):
    """Return True when the user is talking about NOKK's own software."""
    if not isinstance(text, str) or not text.strip():
        return False
    words = set(re.findall(r"[a-zà-ÿ0-9'-]+", text.casefold()))
    references = words & APP_CODE_REFERENCES
    return len(references) >= 2 or bool(
        references and words & APP_CODE_ACTIONS
    )


def has_ambiguous_topic_intent(text):
    """Return True for bare 'temi/argomenti', which may be code or study."""
    if not isinstance(text, str) or not text.strip():
        return False
    words = set(re.findall(r"[a-zà-ÿ0-9'-]+", text.casefold()))
    return bool(
        words & AMBIGUOUS_TOPIC_WORDS
        and not words & STRONG_PLANNER_WORDS
        and not has_app_code_intent(text)
    )


def has_explicit_planner_intent(text):
    """Return True only for an explicit request to change calendar or tasks."""
    if not isinstance(text, str) or not text.strip():
        return False
    words = set(re.findall(r"[a-zà-ÿ0-9'-]+", text.casefold()))
    if "ricordami" in words or "remind" in words:
        return True
    if not (words & PLANNER_MUTATION_WORDS and words & PLANNER_INTENT_WORDS):
        return False
    if words & TERMINAL_CONTEXT_WORDS and not (words & STRONG_PLANNER_WORDS):
        return False
    return True


def _is_planner_mutation(name, arguments):
    if not isinstance(arguments, dict):
        return False
    if name == "manage_planner_item":
        return arguments.get("action") in PLANNER_MUTATION_ACTIONS
    if name == "google_calendar":
        return arguments.get("action") in {"create", "delete"}
    return False


def execute_app_tool(name, arguments, user_text=None):
    return _execute_app_tool(_runtime(), name, arguments, user_text)


def import_calendar_events(data):
    """Merge VEVENT drafts from an uploaded .ics into the local planner."""
    content = data.get("content") if isinstance(data, dict) else None
    drafts = parse_ics(content)
    if not drafts:
        raise ValueError("Il file non contiene eventi importabili.")
    with config_lock:
        existing = [item.copy() for item in planner["events"]]
        fresh, skipped = merge_events(existing, drafts)
        if not fresh:
            return {"ok": True, "imported": 0, "skipped": skipped}
        event_limit = MAX_PLANNER_EVENTS
        if len(existing) + len(fresh) > event_limit:
            raise ValueError(
                f"Il calendario può contenere al massimo {event_limit} eventi."
            )
        for event in fresh:
            event["id"] = uuid.uuid4().hex
        updated = {
            "events": existing + fresh,
            "tasks": [item.copy() for item in planner["tasks"]],
        }
        updated = validate_planner(updated)
        planner_scope.save(updated)
        planner.clear()
        planner.update(updated)
        return {
            "ok": True,
            "imported": len(fresh),
            "skipped": skipped,
            "events": [item.copy() for item in fresh],
        }


def build_calendar_ics():
    with config_lock:
        events = [item.copy() for item in planner["events"]]
        tasks = [item.copy() for item in planner["tasks"]]
    return _build_calendar_ics(events, tasks)


def export_snapshot():
    with config_lock:
        safe_config = {
            "provider": config["provider"],
            "model": config["model"],
            "terminal_enabled": config["terminal_enabled"],
            "approval_mode": config["approval_mode"],
            "workspace": config["workspace"],
            "system_prompt": config["system_prompt"],
            "wake_phrase": config["wake_phrase"],
            "transcribe_model": config["transcribe_model"],
            "wake_window_seconds": config["wake_window_seconds"],
            "tts_auto_play": config["tts_auto_play"],
            "notifications_enabled": config["notifications_enabled"],
            "workflows": [item.copy() for item in workflows],
            "planner": {
                kind: [item.copy() for item in planner[kind]]
                for kind in ("events", "tasks")
            },
        }
    return {
        "app": "NOKK",
        "exported_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "config": safe_config,
    }


def restart_nokk(delay=0.8):
    """Riavvia il processo NOKK mantenendo gli stessi argomenti di avvio."""
    def _restart():
        time.sleep(delay)
        os.execv(sys.executable, [sys.executable, *sys.argv])

    print("Riavvio di NOKK in corso…", flush=True)
    threading.Thread(target=_restart, daemon=True).start()


def check_nokk_update():
    """Restituisce lo stato dell'aggiornamento Git senza applicarlo."""
    import updater

    try:
        status = updater.check_for_update(APP_DIR)
    except updater.UpdateError as error:
        raise ValueError(str(error)) from None
    return {
        "branch": status.branch,
        "behind": status.behind,
        "ahead": status.ahead,
        "dirty": status.dirty,
        "available": status.available,
        "head": status.local_sha[:8],
        "commits": list(status.commits),
        "recent": list(status.recent_commits),
        "changed_files": list(status.changed_files),
    }


def apply_nokk_update():
    """Applica un fast-forward già verificato e restituisce l'esito."""
    import updater

    try:
        status = updater.check_for_update(APP_DIR)
        if status.dirty:
            raise ValueError(
                "Ci sono modifiche locali non salvate: aggiornamento annullato."
            )
        if status.ahead:
            raise ValueError(
                "Il branch locale ha commit non pubblicati: "
                "aggiornamento annullato per non perdere lavoro."
            )
        if not status.available:
            raise ValueError("Nessun aggiornamento disponibile.")
        result = updater.apply_update(status)
    except updater.UpdateError as error:
        raise ValueError(str(error)) from None
    return {
        "previous_sha": result.previous_sha,
        "new_sha": result.new_sha,
        "applied": list(status.commits),
        "recent": list(updater.recent_commits(APP_DIR)),
        "changed_files": list(result.changed_files),
        "requirements_changed": result.requirements_changed,
    }


def build_doctor_report():
    """Controlli rapidi sullo stato di NOKK, senza chiamate di rete."""
    checks = []

    def add(status, name, detail):
        checks.append({"status": status, "name": name, "detail": detail})

    try:
        import updater
    except ImportError:
        updater = None

    repository = updater.find_repository(APP_DIR) if updater else None
    if repository:
        add(
            "ok",
            "Versione",
            f"commit {updater.current_sha(repository)} sul branch "
            f"{updater.current_branch(repository)}",
        )
    else:
        add(
            "warning",
            "Versione",
            "repository git non disponibile: aggiornamenti e changelog spenti",
        )

    try:
        mode = CONFIG_FILE.stat().st_mode & 0o777
        add("ok", "Configurazione", f"{CONFIG_FILE} presente (permessi {mode:o})")
        if os.name != "nt" and mode & 0o077:
            add(
                "warning",
                "Permessi configurazione",
                f"{CONFIG_FILE} è leggibile da altri utenti",
            )
    except FileNotFoundError:
        add(
            "warning",
            "Configurazione",
            "nessun config.json: NOKK usa i valori predefiniti",
        )
    except OSError as error:
        add("error", "Configurazione", f"impossibile leggere {CONFIG_FILE}: {error}")

    with config_lock:
        snapshot = {
            key: config.get(key)
            for key in (
                "provider", "model", "api_key", "workspace",
                "terminal_enabled", "approval_mode", "mcp_servers",
                "claude_plugins", "plugin_sources",
            )
        }
    provider = snapshot["provider"]
    model = snapshot["model"]
    if provider and model:
        if snapshot["api_key"] or provider in API_KEY_OPTIONAL_PROVIDERS:
            add("ok", "Provider AI", f"{provider} · {model}")
        else:
            add("error", "Provider AI", f"{provider} · {model} senza chiave API")
    else:
        add("warning", "Provider AI", "nessun provider configurato")

    if AUTH.enabled:
        detail = "password attiva"
        if not AUTH.editable:
            detail += " (gestita da NOKK_PASSWORD)"
        add("ok", "Accesso", detail)
    else:
        add(
            "warning",
            "Accesso",
            "nessuna password: chi raggiunge NOKK può entrare",
        )

    workspace = Path(snapshot["workspace"] or APP_DIR)
    if workspace.is_dir():
        writable = os.access(workspace, os.W_OK)
        add(
            "ok" if writable else "warning",
            "Cartella di lavoro",
            f"{workspace}" + ("" if writable else " (non scrivibile)"),
        )
    else:
        add("error", "Cartella di lavoro", f"{workspace} non esiste")

    servers = snapshot["mcp_servers"] or []
    add(
        "ok" if servers else "warning",
        "Server MCP",
        f"{len(servers)} configurati" if servers else "nessuno configurato",
    )
    add(
        "warning" if snapshot["approval_mode"] == "auto" else "ok",
        "Terminale",
        (
            f"attivo, approvazione "
            + {
                "auto": "assente: ogni comando viene eseguito senza conferma",
                "auto_readonly": "automatica per i comandi di sola lettura",
            }.get(snapshot["approval_mode"], "manuale")
            if snapshot["terminal_enabled"] else "disattivato"
        ),
    )

    catalog = load_claude_plugins(snapshot["claude_plugins"] or [])
    if catalog.plugins:
        add(
            "ok",
            "Plugin",
            f"{len(catalog.plugins)} configurati, {len(catalog.items)} elementi",
        )
    else:
        add("warning", "Plugin", "nessun plugin configurato")
    for warning in catalog.warnings:
        add("warning", "Plugin", warning)
    store_plugins = installed_plugins(plugin_store.STORE_DIR)
    if store_plugins:
        add("ok", "Store dei plugin", f"{len(store_plugins)} installati")

    disk = shutil.disk_usage(APP_DIR)
    free_percent = round(disk.free / disk.total * 100, 1) if disk.total else 0.0
    status = "error" if free_percent < 5 else "warning" if free_percent < 15 else "ok"
    add(
        status,
        "Disco",
        f"{free_percent}% libero su {disk.total / (1024 ** 3):.1f} GB",
    )

    errors = sum(1 for check in checks if check["status"] == "error")
    warnings = sum(1 for check in checks if check["status"] == "warning")
    return {
        "checks": checks,
        "errors": errors,
        "warnings": warnings,
        "generated_at": int(time.time()),
    }


class AppHandler(BaseHTTPRequestHandler):
    server_version = "AIStarter/1.0"

    def _auth_path(self):
        return self.path.split("?", 1)[0]

    def _client_identity(self):
        """Indirizzo del client, dietro il tunnel o in locale.

        CF-Connecting-IP lo imposta Cloudflare davanti a NOKK e il client non
        può cambiarlo, quindi ha priorità su X-Forwarded-For, che chi chiama
        può invece inviare a piacere per falsare il registro degli accessi.
        """
        cloudflare = self.headers.get("CF-Connecting-IP", "")
        if cloudflare and cloudflare.strip():
            return cloudflare.split(",")[0].strip()
        forwarded = self.headers.get("X-Forwarded-For", "")
        first = forwarded.split(",")[0].strip()
        if first:
            return first
        return self.client_address[0] if self.client_address else "unknown"

    def _request_is_secure(self):
        if self.headers.get("X-Forwarded-Proto", "").lower() == "https":
            return True
        visitor = self.headers.get("CF-Visitor", "")
        return '"scheme":"https"' in visitor.replace(" ", "")

    def _cookie_value(self, name):
        for part in self.headers.get("Cookie", "").split(";"):
            key, _, value = part.strip().partition("=")
            if key == name:
                return value
        return ""

    def _basic_user(self):
        """Utente autenticato con l'header Basic, per script e chiavi API."""
        header = self.headers.get("Authorization", "")
        scheme, _, value = header.partition(" ")
        if scheme.lower() != "basic" or not value.strip():
            return None
        try:
            decoded = base64.b64decode(value.strip(), validate=True).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError, ValueError):
            return None
        username, _, password = decoded.partition(":")
        return AUTH.authenticate(username, password)

    def _basic_credentials_ok(self):
        return self._basic_user() is not None

    def _current_user(self):
        """Utente della sessione; in locale senza password vale l'amministratore."""
        if not AUTH.enabled:
            return {
                "username": AUTH.username,
                "role": web_auth.ROLE_ADMIN,
                "permissions": list(web_auth.PERMISSIONS),
                "local": True,
            }
        user = AUTH.session_profile(
            self._cookie_value(web_auth.SESSION_COOKIE)
        )
        if user is not None:
            return user
        return self._basic_user()

    def _permissions(self):
        user = self._current_user()
        if not user:
            return set()
        if user.get("role") == web_auth.ROLE_ADMIN:
            return set(web_auth.PERMISSIONS)
        return {
            permission for permission in user.get("permissions") or []
            if permission in web_auth.PERMISSIONS
        }

    def _require_permission(self, permission):
        if permission in self._permissions():
            return True
        self._send_json(
            403,
            {
                "error": "Il tuo utente non ha il permesso per questa operazione.",
                "permission": permission,
            },
        )
        return False

    def _enforce_path_permission(self, mapping, path):
        permission = mapping.get(path)
        return permission is None or self._require_permission(permission)

    def _is_authenticated(self):
        if not AUTH.enabled:
            return True
        if AUTH.session_valid(self._cookie_value(web_auth.SESSION_COOKIE)):
            return True
        return self._basic_credentials_ok()

    def _is_public_path(self, path):
        return (
            path in PUBLIC_AUTH_PATHS
            or path.startswith("/oauth/")
            or path.startswith(API_PREFIX)
        )

    def _is_forwarded(self):
        """True quando la richiesta arriva da Internet (tunnel o proxy)."""
        return bool(
            self.headers.get("CF-Connecting-IP")
            or self.headers.get("X-Forwarded-For")
            or self.headers.get("X-Forwarded-Proto")
            or self.headers.get("Forwarded")
        )

    def _session_cookie(self, username=None):
        token = AUTH.issue_session(username)
        if not token:
            return ""
        value = (
            f"{web_auth.SESSION_COOKIE}={token}; Path=/; HttpOnly; "
            f"SameSite=Lax; Max-Age={web_auth.SESSION_TTL}"
        )
        if self._request_is_secure():
            value += "; Secure"
        return value

    def _expired_cookie(self):
        return (
            f"{web_auth.SESSION_COOKIE}=; Path=/; HttpOnly; "
            "SameSite=Lax; Max-Age=0"
        )

    def _redirect_page(self, location):
        self.send_response(303)
        self.send_header("Location", location)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _redirect_to_login(self):
        target = self.path if self.path.startswith("/") else "/"
        if target.startswith("//"):
            target = "/"
        location = "/login" if target == "/" else f"/login?next={quote(target, safe='')}"
        self._redirect_page(location)

    def _require_web_auth(self):
        """Blocca pagine e API finché non c'è una sessione valida."""
        path = self._auth_path()
        if self._is_public_path(path):
            return True
        if not AUTH.enabled:
            # Primo avvio: chi arriva da Internet crea la password prima di
            # entrare. In locale (nessun proxy davanti) resta aperto finché
            # la password non esiste, così non ci si chiude fuori.
            if not self._is_forwarded():
                return True
            if path.startswith("/api/"):
                self._send_json(
                    401,
                    {
                        "error": "Prima imposta la password di accesso.",
                        "setup": "/login?setup=1",
                    },
                )
                return False
            self._redirect_page("/login?setup=1")
            return False
        if self._is_authenticated():
            return True
        if path.startswith("/api/") or path.startswith(API_PREFIX):
            self._send_json(
                401,
                {"error": "Accesso richiesto: esegui il login.", "login": "/login"},
            )
            return False
        self._redirect_to_login()
        return False

    def _handle_setup(self, data):
        """Crea la password al primo accesso, poi apre la sessione."""
        if AUTH.enabled:
            self._send_json(
                409, {"error": "La password è già impostata: accedi con quella."}
            )
            return
        if not AUTH.editable:
            self._send_json(
                409, {"error": "La password è gestita da NOKK_PASSWORD."}
            )
            return
        try:
            AUTH.set_password(data.get("password"))
        except web_auth.PasswordError as error:
            self._send_json(400, {"error": str(error)})
            return
        self._record_login()
        self._send_json(
            200,
            {"ok": True, "message": "Password impostata: da ora serve per entrare."},
            [("Set-Cookie", self._session_cookie())],
        )

    def _handle_login(self, data):
        identity = self._client_identity()
        if not AUTH.allow(identity):
            self._send_json(
                429,
                {"error": "Troppi tentativi di accesso: riprova tra qualche minuto."},
            )
            return
        username = data.get("username") or AUTH.username
        password = data.get("password")
        if not isinstance(username, str) or not isinstance(password, str):
            self._send_json(400, {"error": "Richiesta di accesso non valida."})
            return
        user = AUTH.authenticate(username.strip(), password)
        if user is None:
            AUTH.fail(identity)
            self._send_json(401, {"error": "Nome utente o password errati."})
            return
        AUTH.reset(identity)
        self._record_login(user["username"])
        self._send_json(
            200,
            {
                "ok": True,
                "username": user["username"],
                "role": user["role"],
                "permissions": user["permissions"],
            },
            [("Set-Cookie", self._session_cookie(user["username"]))],
        )

    def _record_login(self, username=None):
        AUTH.record_login(
            self._client_identity(),
            web_auth.describe_platform(self.headers.get("User-Agent", "")),
            username=username,
        )

    def _handle_logout(self, data=None):
        everywhere = isinstance(data, dict) and data.get("all") in (True, 1, "1")
        if everywhere:
            AUTH.revoke_sessions()
        self._send_json(
            200,
            {
                "ok": True,
                "all": everywhere,
                "message": (
                    "Sessione chiusa su tutti i dispositivi."
                    if everywhere
                    else "Sessione chiusa."
                ),
            },
            [("Set-Cookie", self._expired_cookie())],
        )

    def _handle_session(self):
        authenticated = self._is_authenticated()
        user = self._current_user() if authenticated else None
        self._send_json(
            200,
            {
                "enabled": AUTH.enabled,
                "authenticated": authenticated,
                "username": user["username"] if user else AUTH.username,
                "user": user,
                "permissions": list(self._permissions()) if authenticated else [],
                "role": user.get("role") if user else None,
                "source": AUTH.source,
                "editable": AUTH.editable,
                "setup_required": not AUTH.enabled,
                "min_length": web_auth.MIN_PASSWORD_LENGTH,
                "roles": [
                    {"key": role, "label": web_auth.ROLE_LABELS[role]}
                    for role in web_auth.ROLES
                ],
                "permission_catalog": list(web_auth.PERMISSION_CATALOG),
                "logins": AUTH.login_history() if authenticated else [],
            },
        )

    def _users_payload(self):
        return {
            "users": AUTH.list_users(),
            "roles": [
                {"key": role, "label": web_auth.ROLE_LABELS[role]}
                for role in web_auth.ROLES
            ],
            "permission_catalog": list(web_auth.PERMISSION_CATALOG),
            "max_users": web_auth.MAX_USERS,
            "editable": AUTH.editable,
        }

    def _handle_users(self, data=None):
        if data is None:
            self._send_json(200, self._users_payload())
            return
        action = data.get("action")
        if action == "create":
            AUTH.create_user(
                data.get("username"),
                data.get("password"),
                data.get("role", web_auth.ROLE_USER),
                data.get("permissions"),
            )
        elif action == "update":
            username = data.get("username")
            if not isinstance(username, str) or not username.strip():
                raise ValueError("Indica l'utente da modificare.")
            AUTH.update_user(
                username.strip(),
                role=data.get("role"),
                permissions=(
                    data.get("permissions")
                    if "permissions" in data else None
                ),
                password=data.get("password") or None,
            )
        elif action == "delete":
            username = data.get("username")
            if not isinstance(username, str) or not username.strip():
                raise ValueError("Indica l'utente da eliminare.")
            current = self._current_user() or {}
            if username.strip() == current.get("username"):
                raise ValueError("Non puoi eliminare l'utente con cui sei entrato.")
            AUTH.delete_user(username.strip())
        else:
            raise ValueError("Azione sugli utenti non valida.")
        payload = self._users_payload()
        payload["ok"] = True
        self._send_json(200, payload)

    def _handle_password(self, data):
        action = data.get("action")
        current_user = self._current_user() or {}
        if action == "set":
            if not AUTH.editable and current_user.get("env"):
                raise ValueError(
                    "La password dell'amministratore è impostata dall'ambiente: "
                    "cambiala lì e riavvia NOKK."
                )
            try:
                AUTH.set_password(
                    data.get("password"), current_user.get("username")
                )
            except web_auth.PasswordError as error:
                raise ValueError(str(error)) from None
            self._send_json(
                200,
                {"ok": True, "message": "Password aggiornata."},
                [("Set-Cookie", self._session_cookie(current_user.get("username")))],
            )
            return
        if action == "clear":
            current = data.get("current_password")
            if not AUTH.verify(
                current_user.get("username"),
                current if isinstance(current, str) else "",
            ):
                raise ValueError("Password attuale non corretta.")
            AUTH.clear_password()
            self._send_json(
                200,
                {"ok": True, "message": "Protezione disattivata per tutti gli utenti."},
                [("Set-Cookie", self._expired_cookie())],
            )
            return
        raise ValueError("Azione sulla password non valida.")

    def _send_json(self, status, payload, extra_headers=None):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in extra_headers or ():
            self.send_header(name, value)
        if getattr(self, "_api_cors", False):
            for name, value in API_CORS_HEADERS.items():
                self.send_header(name, value)
        self.end_headers()
        if not getattr(self, "_head_only", False):
            self.wfile.write(body)

    def _send_download(self, body, content_type, filename):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Disposition", f'attachment; filename="{filename}"'
        )
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ValueError("Intestazione Content-Length non valida.") from None
        if length < 1 or length > MAX_BODY_SIZE:
            raise ValueError("Richiesta vuota o troppo grande.")
        try:
            return json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ValueError("Il corpo della richiesta deve essere JSON valido.") from None

    def do_OPTIONS(self):
        if local_apps_service.intercept(self, _runtime()) or not self._require_web_auth():
            return
        if self.path.startswith(API_PREFIX):
            self.send_response(204)
            for name, value in API_CORS_HEADERS.items():
                self.send_header(name, value)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self._send_json(404, {"error": "Endpoint non trovato."})

    def _effective_config(self):
        effective = personal_data.effective_for(self._current_user())
        effective["__user"] = personal_data.data_username(self._current_user())
        return effective


    def do_GET(self):
        if local_apps_service.intercept(self, _runtime()) or not self._require_web_auth():
            return
        token = request_state.bind(personal_data.data_username(self._current_user()))
        try:
            dispatch_get(self, _runtime())
        finally:
            request_state.unbind(token)

    def do_HEAD(self):
        """Risponde alle sonde HEAD senza scaricare la pagina."""
        if self.path.split("?", 1)[0] == "/api/health":
            self._head_only = True
            try:
                self.do_GET()
            finally:
                self._head_only = False
            return
        if self.path.split("?", 1)[0].startswith(API_PREFIX):
            self.send_response(405)
            self.send_header("Allow", "GET, POST")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self._head_only = True
        try:
            self.do_GET()
        finally:
            self._head_only = False

    def do_POST(self):
        token = request_state.bind(personal_data.data_username(self._current_user()))
        try:
            dispatch_post(self, _runtime())
        finally:
            request_state.unbind(token)

    def _maintenance(self, data):
        action = data.get("action")
        if action == "check":
            self._send_json(200, check_nokk_update())
            return
        if action == "update":
            result = apply_nokk_update()
            result["restarting"] = True
            self._send_json(200, result)
            print(
                "Aggiornamento di NOKK riuscito: "
                f"{result['previous_sha'][:8]} → {result['new_sha'][:8]}"
                f" ({len(result['changed_files'])} file modificati).",
                flush=True,
            )
            restart_nokk()
            return
        if action == "rollback":
            import updater

            try:
                result = updater.rollback_update(APP_DIR)
            except updater.UpdateError as error:
                raise ValueError(str(error)) from None
            result["restarting"] = True
            self._send_json(200, result)
            restart_nokk()
            return
        if action == "restart":
            self._send_json(200, {"restarting": True})
            restart_nokk()
            return
        raise ValueError("Azione di manutenzione non valida.")

    def _plugins_store(self):
        with config_lock:
            sources = list(config.get("plugin_sources") or [])
        self._send_json(200, store_snapshot(sources))

    def _persist_config_updates(self, updates):
        """Salva nella configurazione solo le chiavi indicate."""
        with config_lock:
            merged = dict(config)
            merged.update(updates)
            defaults = default_config()
            save_config_file({
                key: merged.get(key, default)
                for key, default in defaults.items()
            })
            config.update(updates)

    def _save_plugin_lists(self, claude_plugins=None, plugin_sources=None):
        """Salva solo gli elenchi dei plugin, senza toccare il resto."""
        updates = {}
        if claude_plugins is not None:
            updates["claude_plugins"] = normalize_claude_plugins(claude_plugins)
        if plugin_sources is not None:
            updates["plugin_sources"] = normalize_plugin_sources(plugin_sources)
        if updates:
            self._persist_config_updates(updates)

    def _plugins_action(self, data):
        action = data.get("action")
        with config_lock:
            sources = list(config.get("plugin_sources") or [])
            enabled = list(config.get("claude_plugins") or [])
        if action == "add_source":
            sources.append(data.get("source"))
            self._save_plugin_lists(plugin_sources=sources)
        elif action == "remove_source":
            candidate = data.get("source")
            self._save_plugin_lists(
                plugin_sources=[source for source in sources if source != candidate]
            )
        elif action == "install":
            source = data.get("source")
            if source not in sources:
                raise ValueError("Sorgente dei plugin non registrata.")
            path = install_plugin(source, data.get("name"))
            if path not in enabled:
                enabled.append(path)
            self._save_plugin_lists(claude_plugins=enabled)
        elif action == "uninstall":
            path = uninstall_plugin(data.get("name"))
            self._save_plugin_lists(
                claude_plugins=[item for item in enabled if item != path]
            )
        elif action == "update":
            update_plugin(data.get("name"))
        elif action == "update_all":
            for item in store_snapshot(sources)["installed"]:
                if not item.get("update_available"):
                    continue
                try:
                    update_plugin(item["name"])
                except PluginStoreError as error:
                    print(f"Plugin {item['name']}: {error}")
        elif action != "refresh":
            raise ValueError("Azione dello store non valida.")
        with config_lock:
            saved_sources = list(config.get("plugin_sources") or [])
        self._send_json(
            200, store_snapshot(saved_sources, refresh=action == "refresh")
        )

    def _mcp_public(self, servers):
        return [
            {
                "name": server["name"],
                "command": server["command"],
                "args": list(server.get("args") or []),
                "enabled": bool(server.get("enabled", True)),
                "env_keys": sorted((server.get("env") or {}).keys()),
            }
            for server in servers
        ]

    def _mcp_store(self):
        with config_lock:
            servers = list(config.get("mcp_servers") or [])
        self._send_json(200, {"servers": self._mcp_public(servers)})

    def _plugin_commands(self):
        with config_lock:
            paths = list(config.get("claude_plugins") or [])
        catalog = load_claude_plugins(paths)
        query = parse_qs(urlsplit(self.path).query)
        name = (query.get("name") or [""])[0].strip()
        if not name:
            self._send_json(200, {
                "commands": [
                    {
                        "id": item["id"],
                        "name": item["name"],
                        "plugin": item["plugin"],
                        "description": item["description"],
                    }
                    for item in catalog.items.values()
                    if item["kind"] == "command"
                ],
                "warnings": list(catalog.warnings),
            })
            return
        try:
            item = catalog.read(name)
        except PluginError as error:
            self._send_json(400, {"error": str(error)})
            return
        if item["kind"] != "command":
            self._send_json(400, {"error": "Questo elemento non è un comando."})
            return
        self._send_json(200, {"command": item})

    def _mcp_server_from_request(self, data):
        raw_args = data.get("args")
        if isinstance(raw_args, str):
            try:
                args = shlex.split(raw_args)
            except ValueError as error:
                raise ValueError(f"Argomenti del server non validi: {error}") from None
        elif isinstance(raw_args, list):
            args = raw_args
        else:
            args = []
        raw_env = data.get("env")
        environment = {}
        if isinstance(raw_env, str):
            for line in raw_env.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                key, separator, value = line.partition("=")
                if not separator or not key.strip():
                    raise ValueError(
                        f"Variabile d'ambiente non valida: {line[:60]}"
                    )
                environment[key.strip()] = value.strip()
        elif isinstance(raw_env, dict):
            environment = {
                str(key): str(value) for key, value in raw_env.items()
            }
        payload = {
            "name": data.get("name"),
            "command": data.get("command"),
            "args": args,
            "enabled": data.get("enabled", True),
        }
        if environment:
            payload["env"] = environment
        return normalize_mcp_servers([payload])[0]

    def _mcp_action(self, data):
        action = data.get("action")
        with config_lock:
            servers = list(config.get("mcp_servers") or [])
        if action == "test":
            name = data.get("name")
            target = next(
                (server for server in servers if server["name"] == name), None
            )
            if target is None:
                raise ValueError("Server MCP non trovato.")
            if not target.get("enabled", True):
                self._send_json(
                    200,
                    {"ok": False, "tools": [], "error": "Il server è disattivato."},
                )
                return
            server = McpServer(target)
            try:
                server.start()
                tools = [tool["name"] for tool in server.list_tools()]
            except McpError as error:
                self._send_json(200, {"ok": False, "tools": [], "error": str(error)})
                return
            finally:
                server.close()
            self._send_json(200, {"ok": True, "tools": tools, "error": ""})
            return
        if action == "add":
            entry = self._mcp_server_from_request(data)
            if any(server["name"] == entry["name"] for server in servers):
                raise ValueError(
                    f"Esiste già un server MCP chiamato {entry['name']}."
                )
            servers.append(entry)
            self._persist_config_updates({
                "mcp_servers": normalize_mcp_servers(servers),
            })
        elif action == "remove":
            name = data.get("name")
            remaining = [
                server for server in servers if server["name"] != name
            ]
            if len(remaining) == len(servers):
                raise ValueError("Server MCP non trovato.")
            self._persist_config_updates({
                "mcp_servers": normalize_mcp_servers(remaining),
            })
        else:
            raise ValueError("Azione MCP non valida.")
        self._mcp_store()

    def _extract_document(self, data):
        filename = data.get("name")
        encoded = data.get("data")
        if (
            not isinstance(filename, str)
            or len(filename) > 200
            or "/" in filename
            or "\\" in filename
            or Path(filename).name != filename
            or Path(filename).suffix.lower() not in {".pdf", ".docx"}
            or not isinstance(encoded, str)
            or len(encoded) > ((MAX_UPLOAD_SIZE + 2) // 3) * 4
        ):
            raise ValueError("File PDF o DOCX non valido o troppo grande.")
        try:
            content = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError):
            raise ValueError("Il file inviato non è valido.") from None
        if not content or len(content) > MAX_UPLOAD_SIZE:
            raise ValueError("Il file deve essere più piccolo di 4 MB.")
        extracted = extract_document_text(filename, content)
        self._send_json(200, {"text": extracted})

    def _send_search_results(self):
        query = (parse_qs(urlsplit(self.path).query).get("q") or [""])[0]
        query = " ".join(query.split()) if isinstance(query, str) else ""
        if not 2 <= len(query) <= 120:
            self._send_json(400, {"error": "Scrivi da 2 a 120 caratteri da cercare."})
            return
        if not search_tokens(query):
            self._send_json(400, {"error": "Scrivi almeno una parola da cercare."})
            return
        try:
            results = rank_documents(query, collect_search_documents())
        except Exception as error:  # noqa: BLE001 - the browser expects JSON
            self.log_error("Ricerca non riuscita: %r", error)
            self._send_json(500, {"error": "Ricerca non disponibile. Riprova."})
            return
        self._send_json(200, {"query": query, "results": results})

    def _send_weather(self):
        with config_lock:
            enabled = config["weather_enabled"]
            city = config["weather_city"]
        if not enabled or not city:
            self._send_json(200, {"configured": False})
            return
        try:
            weather = fetch_weather(city)
        except RuntimeError as error:
            self.log_error("Meteo non disponibile: %s", error)
            # The reason is written for the sidebar: hiding it left the reader
            # with a card that never said whether the city or the network failed.
            self._send_json(503, {
                "configured": True,
                "city": city,
                "error": str(error),
            })
            return
        self._send_json(200, {"configured": True, **weather})

    def _send_godseye(self, data):
        """Bridge to the local God's Eye View MCP server."""
        try:
            result = godseye_request(data, self.headers.get("Host"))
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return
        except RuntimeError as error:
            self.log_error("God's Eye View non disponibile: %s", error)
            self._send_json(503, {"error": str(error)})
            return
        self._send_json(200, result)

    def _send_world(self, data):
        """The hub's god's eye: images, planes or webcams on request."""
        try:
            result = world_view(data)
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return
        except RuntimeError as error:
            self.log_error("Vista del mondo non disponibile: %s", error)
            self._send_json(503, {"error": str(error)})
            return
        self._send_json(200, result)

    def _save_config(self, data):
        username = personal_data.data_username(self._current_user())
        current_config = self._effective_config()
        data, locked_fields = filter_config_submission(data, self._permissions())
        if username:
            # Un utente normale non cambia la configurazione del server.
            locked_fields = sorted(
                set(locked_fields)
                | {key for key in data if key not in personal_data.PERSONAL_FIELDS}
            )
            data.pop("workspace", None)
        provider = data.get("provider", current_config["provider"])
        model = data.get("model", current_config["model"])
        if provider not in PROVIDERS:
            raise ValueError("Seleziona un provider supportato.")
        if not isinstance(model, str) or not MODEL_PATTERN.fullmatch(model):
            raise ValueError("Inserisci un nome modello valido.")
        if provider == "openrouter" and model != OPENROUTER_FREE_MODEL:
            raise ValueError(
                "OpenRouter usa il router gratuito automatico; "
                "il modello deve essere openrouter/free."
            )
        base_url = data.get("base_url", current_config.get("base_url", ""))
        if base_url is not None and not isinstance(base_url, str):
            raise ValueError("Indirizzo API non valido.")
        submitted_key = data.get("api_key")
        if submitted_key is not None and not isinstance(submitted_key, str):
            raise ValueError("Chiave API non valida.")
        models = dict(current_config.get("models") or {})
        models[provider] = model
        api_keys = dict(current_config.get("api_keys") or {})
        if submitted_key and submitted_key.strip():
            api_keys[provider] = submitted_key.strip()
        api_key = api_keys.get(provider)
        if not api_key and provider == current_config["provider"]:
            api_key = current_config["api_key"]
        if not api_key and provider not in API_KEY_OPTIONAL_PROVIDERS:
            raise ValueError(
                "Inserisci la chiave API per il provider selezionato. "
                "Le chiavi degli altri provider restano salvate."
            )
        new_config = validate_config(
            provider,
            model,
            api_key,
            data.get("terminal_enabled", current_config["terminal_enabled"]),
            data.get("approval_mode", current_config["approval_mode"]),
            data.get("workspace", current_config["workspace"]),
            data.get("system_prompt", current_config["system_prompt"]),
            data.get("wake_phrase", current_config["wake_phrase"]),
            data.get(
                "transcribe_model", current_config.get("transcribe_model", "")
            ),
            data.get(
                "wake_window_seconds",
                current_config.get("wake_window_seconds", WAKE_WINDOW_DEFAULT),
            ),
            data.get("tts_auto_play", current_config["tts_auto_play"]),
            api_keys,
            data.get(
                "notifications_enabled",
                current_config.get("notifications_enabled", False),
            ),
            base_url=base_url,
            models=models,
            weather_enabled=data.get(
                "weather_enabled", current_config.get("weather_enabled", False)
            ),
            weather_city=data.get(
                "weather_city", current_config.get("weather_city", "")
            ),
            alerts_enabled=data.get(
                "alerts_enabled", current_config.get("alerts_enabled", False)
            ),
            alerts_disk_percent=data.get(
                "alerts_disk_percent",
                current_config.get(
                    "alerts_disk_percent", ALERT_DISK_PERCENT_DEFAULT
                ),
            ),
            alerts_memory_percent=data.get(
                "alerts_memory_percent",
                current_config.get(
                    "alerts_memory_percent", ALERT_MEMORY_PERCENT_DEFAULT
                ),
            ),
            mcp_servers=data.get(
                "mcp_servers", current_config.get("mcp_servers", [])
            ),
            context_token_budget=data.get(
                "context_token_budget",
                current_config.get("context_token_budget", CONTEXT_BUDGET_DEFAULT),
            ),
            daily_token_budget=data.get(
                "daily_token_budget",
                current_config.get("daily_token_budget", 0),
            ),
            fallback_provider=data.get(
                "fallback_provider", current_config.get("fallback_provider", "")
            ),
            fallback_model=data.get(
                "fallback_model", current_config.get("fallback_model", "")
            ),
            claude_plugins=data.get(
                "claude_plugins", current_config.get("claude_plugins", [])
            ),
            plugin_sources=data.get(
                "plugin_sources", current_config.get("plugin_sources", [])
            ),
            auto_compact=data.get(
                "auto_compact", current_config.get("auto_compact", AUTO_COMPACT_DEFAULT)
            ),
            auto_compact_threshold=data.get(
                "auto_compact_threshold",
                current_config.get(
                    "auto_compact_threshold", AUTO_COMPACT_THRESHOLD_DEFAULT
                ),
            ),
            briefing_enabled=data.get(
                "briefing_enabled", current_config.get("briefing_enabled", False)
            ),
            briefing_time=data.get(
                "briefing_time",
                current_config.get("briefing_time", BRIEFING_DEFAULT_TIME),
            ),
            home_assistant_url=data.get(
                "home_assistant_url",
                current_config.get("home_assistant_url", ""),
            ),
            home_assistant_token=(
                "" if not str(data.get("home_assistant_url", "")).strip()
                else (
                    data.get("home_assistant_token") or
                    current_config.get("home_assistant_token", "")
                )
            ),
            cicada_url=data.get("cicada_url", current_config.get("cicada_url", "")),
            cicada_token=("" if not str(data.get("cicada_url", current_config.get("cicada_url", ""))).strip() else (data.get("cicada_token") or current_config.get("cicada_token", ""))), cicada_playlists=data.get("cicada_playlists", current_config.get("cicada_playlists", [])), cicada_playlist_modes=data.get("cicada_playlist_modes", current_config.get("cicada_playlist_modes", {})), cicada_aliases=data.get("cicada_aliases", current_config.get("cicada_aliases", {})), circolari_url=data.get("circolari_url", current_config.get("circolari_url", "https://www.pacinotti.edu.it/circolare/")), circolari_enabled=data.get("circolari_enabled", current_config.get("circolari_enabled", True)), github_report_enabled=data.get("github_report_enabled", current_config.get("github_report_enabled", True)), github_report_day=data.get("github_report_day", current_config.get("github_report_day", 6)), github_report_time=data.get("github_report_time", current_config.get("github_report_time", "09:00")),
            public_url=data.get("public_url", current_config.get("public_url", "https://nokk.dpdns.org")),
            approval_timeout_seconds=data.get("approval_timeout_seconds", current_config.get("approval_timeout_seconds", 600)),
            fcm_service_account_json=data.get("fcm_service_account_json", current_config.get("fcm_service_account_json", "")),
            image_base_url=data.get(
                "image_base_url", current_config.get("image_base_url", "")
            ),
            image_model=data.get(
                "image_model", current_config.get("image_model", "")
            ),
            image_api_key=(
                "" if not str(data.get("image_model", "")).strip()
                else (
                    data.get("image_api_key") or
                    current_config.get("image_api_key", "")
                )
            ),
        )
        if username:
            personal_data.save_personal(
                username,
                {
                    key: new_config[key]
                    for key in personal_data.PERSONAL_FIELDS
                    if key in new_config
                },
            )
        else:
            with config_lock:
                try:
                    save_config_file(new_config)
                except OSError as error:
                    self.log_error("Configurazione non salvata: %s", error)
                    self._send_json(500, {
                        "error": (
                            "Impossibile salvare la configurazione su disco. "
                            "Controlla il percorso e i permessi."
                        ),
                    })
                    return
                config.update(new_config)
        self._send_json(
            200,
            {
                "ok": True,
                "locked": locked_fields,
                "message": (
                    "Alcune impostazioni non sono modificabili con il tuo "
                    "utente e sono rimaste invariate."
                    if locked_fields else "Impostazioni salvate."
                ),
            },
        )

    def _compact_chat(self, data):
        messages = data.get("messages")
        if not isinstance(messages, list) or not 1 <= len(messages) <= 200:
            raise ValueError("La conversazione deve contenere da 1 a 200 messaggi.")
        for message in messages:
            if (
                not isinstance(message, dict)
                or message.get("role") not in {"user", "assistant"}
                or not isinstance(message.get("content"), str)
            ):
                raise ValueError("Messaggio non valido nella conversazione.")
        active_config = self._effective_config()
        budget = data.get(
            "budget", active_config.get("context_token_budget", CONTEXT_BUDGET_DEFAULT)
        )
        threshold = data.get(
            "threshold",
            active_config.get(
                "auto_compact_threshold", AUTO_COMPACT_THRESHOLD_DEFAULT
            ),
        )
        result = compact_chat_messages(
            messages, budget, threshold, force=data.get("force") is True
        )
        self._send_json(200, result)

    def _save_hub(self, data):
        with hub_lock:
            current = dict(hub_settings)
        payload = {
            "stream_url": data.get("stream_url", current["stream_url"]),
            "stream_name": data.get("stream_name", current["stream_name"]),
            "gods_eye_url": data.get("gods_eye_url", current.get("gods_eye_url", "")),
        }
        try:
            clean = validate_hub_settings(payload)
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return
        with hub_lock:
            try:
                save_hub_file(clean)
            except OSError as error:
                self.log_error("Flusso audio non salvato: %s", error)
                self._send_json(500, {
                    "error": (
                        "Impossibile salvare l'indirizzo del flusso. "
                        "Controlla il percorso e i permessi."
                    ),
                })
                return
            hub_settings.clear()
            hub_settings.update(clean)
        with godseye_cache_lock:
            godseye_cache.update({"at": 0.0, "tools": None})
        self._send_json(200, {"ok": True, **clean})

    def _save_telegram(self, data):
        global telegram_pairing
        action = data.get("action")
        if action == "connect":
            token = data.get("token")
            if (
                not isinstance(token, str)
                or len(token) > 256
                or not TELEGRAM_TOKEN_PATTERN.fullmatch(token)
            ):
                raise ValueError("Il token Telegram non ha un formato valido.")
            bot = telegram_api_call(token, "getMe", {})
            if (
                not isinstance(bot, dict)
                or not isinstance(bot.get("username"), str)
                or not re.fullmatch(r"[A-Za-z0-9_]{5,32}", bot["username"])
            ):
                raise ValueError("Telegram non ha restituito un bot valido.")
            try:
                reminder = normalize_telegram_reminder(telegram_config)
            except ValueError:
                reminder = default_telegram_reminder()
            updated = {
                "token": token,
                "bot_username": bot["username"],
                "authorized_chats": [],
                "offset": 0,
                **reminder,
            }
            try:
                with telegram_lock:
                    save_telegram_file(updated)
                    telegram_config.clear()
                    telegram_config.update(updated)
                    telegram_pairing = None
                with telegram_conversations_lock:
                    telegram_conversations.clear()
            except OSError as error:
                self.log_error("Configurazione Telegram non salvata: %s", error)
                self._send_json(500, {
                    "error": (
                        "Impossibile salvare la configurazione Telegram. "
                        "Controlla il percorso e i permessi."
                    ),
                })
                return
            start_telegram_polling()
            self._send_json(200, {"ok": True, "bot_username": bot["username"]})
            return

        if action == "pair_code":
            with telegram_lock:
                if not telegram_config["token"]:
                    raise ValueError("Collega prima un bot Telegram.")
                code = f"{secrets.randbelow(1_000_000):06d}"
                telegram_pairing = {
                    "code": code,
                    "expires_at": time.time() + TELEGRAM_PAIRING_TTL_SECONDS,
                }
            self._send_json(200, {
                "code": code,
                "expires_in": TELEGRAM_PAIRING_TTL_SECONDS,
            })
            return

        if action == "reminder":
            enabled = data.get("enabled")
            if not isinstance(enabled, bool):
                raise ValueError("Impostazione promemoria non valida.")
            with telegram_lock:
                last_sent = telegram_config.get("reminder_last_sent")
            try:
                reminder = normalize_telegram_reminder({
                    "reminder_enabled": enabled,
                    "reminder_time": data.get("time"),
                    "reminder_last_sent": last_sent,
                    "task_reminders_sent": telegram_config.get(
                        "task_reminders_sent", {}
                    ),
                })
            except ValueError as error:
                raise ValueError(str(error)) from None
            try:
                with telegram_lock:
                    updated = telegram_config.copy()
                    updated.update(reminder)
                    save_telegram_file(updated)
                    telegram_config.update(updated)
            except OSError as error:
                self.log_error("Promemoria Telegram non salvato: %s", error)
                self._send_json(500, {
                    "error": "Impossibile salvare il promemoria Telegram.",
                })
                return
            self._send_json(200, {"ok": True, **reminder})
            return

        if action == "disconnect":
            empty_config = {
                "token": None,
                "bot_username": None,
                "authorized_chats": [],
                "offset": 0,
                **default_telegram_reminder(),
            }
            try:
                with telegram_lock:
                    save_telegram_file(empty_config)
                    telegram_config.clear()
                    telegram_config.update(empty_config)
                    telegram_pairing = None
                with telegram_conversations_lock:
                    telegram_conversations.clear()
            except OSError as error:
                self.log_error("Configurazione Telegram non rimossa: %s", error)
                self._send_json(500, {
                    "error": "Impossibile rimuovere la configurazione Telegram.",
                })
                return
            stop_telegram_polling()
            self._send_json(200, {"ok": True})
            return
        raise ValueError("Azione Telegram non valida.")

    def _google_redirect_uri(self):
        if GOOGLE_OAUTH_REDIRECT_URI:
            return GOOGLE_OAUTH_REDIRECT_URI
        host = str(self.headers.get("Host") or f"{HOST}:{PORT}").strip()
        if not re.fullmatch(r"[A-Za-z0-9.\-:\[\]]{1,255}", host):
            host = f"{HOST}:{PORT}"
        scheme = (
            (self.headers.get("X-Forwarded-Proto") or "http")
            .split(",")[0].strip().lower()
        )
        if scheme not in {"http", "https"}:
            scheme = "http"
        return f"{scheme}://{host}/oauth/google/callback"

    def _redirect(self, location):
        self.send_response(302)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def _save_google_calendar(self, data):
        action = data.get("action")
        try:
            if action == "save":
                update_google_calendar_settings(data)
            elif action == "disconnect":
                disconnect_google_calendar()
            else:
                raise ValueError("Azione Google Calendar non valida.")
        except OSError as error:
            self.log_error("Configurazione Google Calendar non salvata: %s", error)
            self._send_json(500, {
                "error": (
                    "Impossibile salvare la configurazione Google Calendar. "
                    "Controlla il percorso e i permessi."
                ),
            })
            return
        self._send_json(
            200, google_calendar_status(self._google_redirect_uri())
        )

    def _save_workflow(self, data):
        try:
            updated = store_workflow(data)
        except OSError as error:
            self.log_error("Procedure non salvate: %s", error)
            self._send_json(500, {
                "error": (
                    "Impossibile salvare le procedure su disco. "
                    "Controlla il percorso e i permessi."
                ),
            })
            return
        self._send_json(200, {"workflows": updated})

    def _save_planner(self, data):
        try:
            public_planner = store_planner_item(data)
        except OSError as error:
            self.log_error("Calendario e attività non salvati: %s", error)
            self._send_json(500, {
                "error": (
                    "Impossibile salvare calendario e attività su disco. "
                    "Controlla il percorso e i permessi."
                ),
            })
            return
        self._send_json(200, public_planner)

    def _save_reminder(self, data):
        text = data.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(
                "Scrivi il promemoria, per esempio «Riunione domani alle 10»."
            )
        if len(text) > 500:
            raise ValueError("Il promemoria è troppo lungo.")
        try:
            draft = _parse_reminder(
                text, _local_now(TELEGRAM_REMINDER_TIMEZONE)
            )
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return
        try:
            saved = store_planner_item({
                "kind": "task",
                "action": "save",
                "title": draft["title"],
                "starts_at": draft["starts_at"],
                "due_date": draft["due_date"],
                "completed": False,
                "remind_days_before": None,
            })
        except (ValueError, OSError) as error:
            self._send_json(400, {"error": str(error)})
            return
        tasks = saved.get("tasks") or []
        self._send_json(200, {
            "ok": True,
            "label": draft["label"],
            "item": tasks[-1] if tasks else None,
        })

    def _api_key_record(self):
        presented = self.headers.get("X-API-Key", "")
        if not presented:
            authorization = self.headers.get("Authorization", "")
            scheme, _, value = authorization.partition(" ")
            if scheme.lower() == "bearer":
                presented = value.strip()
        with api_lock:
            snapshot = {
                "enabled": api_config["enabled"],
                "keys": [dict(key) for key in api_config["keys"]],
            }
        owner, record = _resolve_api_key(
            snapshot, presented, CONFIG_FILE.parent, API_KEY_LOOKUP
        )
        if record is None:
            if not snapshot["enabled"]:
                self._send_json(403, {"error": "API disattivata. Attivala dalle impostazioni di NOKK."})
                return None
            self._send_json(401, {"error": "Chiave API mancante o non valida."})
            return None
        personal_data.use_api_owner(owner)
        if not api_rate_limiter.allow(record["id"]):
            self._send_json(429, {
                "error": "Troppe richieste: riprova tra un minuto.",
            })
            return None
        return record

    def _handle_api_get(self):
        self._api_cors = True
        path = self.path.split("?", 1)[0]
        if path == "/api/v1/health":
            self._send_json(200, {"ok": True, "service": "NOKK"})
            return
        if self._api_key_record() is None:
            return
        if path == "/api/v1/planner":
            with config_lock:
                payload = {
                    kind: [item.copy() for item in planner[kind]]
                    for kind in ("events", "tasks")
                }
            self._send_json(200, payload)
            return
        if path == "/api/v1/workflows":
            self._send_json(200, {
                "workflows": [item.copy() for item in workflows],
            })
            return
        if path == "/api/v1/memory":
            loader = user_memory_loader
            memories = loader() if callable(loader) else []
            self._send_json(200, {"memories": validate_memories(memories)})
            return
        if path == "/api/v1/usage":
            self._send_json(200, usage_today())
            return
        if path == "/api/v1/briefing":
            try:
                self._send_json(200, {"briefing": build_daily_briefing()})
            except Exception as error:  # noqa: BLE001 - API returns JSON
                self.log_error("Briefing API non riuscito: %r", error)
                self._send_json(502, {"error": "Briefing non disponibile."})
            return
        if path == "/api/v1/jobs":
            self._send_json(200, {"jobs": list_chat_jobs()})
            return
        job_match = re.fullmatch(r"/api/v1/jobs/([a-f0-9]{32})", path)
        if job_match:
            with chat_jobs_lock:
                _prune_chat_jobs_locked()
                job = chat_jobs.get(job_match.group(1))
                if job is None or (job.get("user") or "") != personal_data.current_user():
                    self._send_json(404, {"error": "Attività non trovata o scaduta."})
                    return
                public_job = {
                    key: job[key]
                    for key in (
                        "status", "action", "reply", "partial_reply",
                        "tool_events", "error", "details", "hint", "artifacts",
                        "view", "chat_id", "decided_by",
                    )
                    if key in job
                }
            self._send_json(200, public_job)
            return
        self._send_json(404, {"error": "Endpoint non trovato."})

    def _handle_api_post(self):
        self._api_cors = True
        path = self.path.split("?", 1)[0]
        if self._api_key_record() is None:
            return
        try:
            data = self._read_json()
            if not isinstance(data, dict):
                raise ValueError("Il corpo della richiesta deve essere un oggetto JSON.")
            approval_job = None
            approval_job = None
            cancel_job = None
            if path.startswith("/api/v1/jobs/") and path.endswith("/approval"):
                candidate = path[len("/api/v1/jobs/"):-len("/approval")]
                if re.fullmatch(r"[a-f0-9]{32}", candidate):
                    approval_job = candidate
            if path.startswith("/api/v1/jobs/") and path.endswith("/cancel"):
                candidate = path[len("/api/v1/jobs/"):-len("/cancel")]
                if re.fullmatch(r"[a-f0-9]{32}", candidate):
                    cancel_job = candidate
            if path == "/api/v1/chat":
                self._start_chat(data)
            elif path == "/api/v1/reminders":
                self._save_reminder(data)
            elif path == "/api/v1/planner":
                self._save_planner(data)
            elif path == "/api/v1/workflows":
                self._save_workflow(data)
            elif path == "/api/v1/memory":
                action = data.get("action", "add")
                if action == "add":
                    result = add_user_memory(data.get("fact"))
                elif action == "forget":
                    result = forget_user_memory(data.get("fact"))
                else:
                    raise ValueError("Azione memoria non valida: usa add o forget.")
                self._send_json(200, result)
            elif path == "/api/v1/attachments":
                self._extract_document(data)
            elif approval_job:
                self._approve_action(approval_job, data)
            elif cancel_job:
                self._cancel_job(cancel_job)
            else:
                self._send_json(404, {"error": "Endpoint non trovato."})
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
        except RuntimeError as error:
            self._send_json(502, {"error": str(error)})
        except Exception as error:  # noqa: BLE001 - the caller expects JSON
            self.log_error("Errore imprevisto su %s: %r", self.path, error)
            self._send_json(500, {"error": "Errore interno del server. Riprova."})

    def _save_api_keys(self, data):
        global api_config
        action = data.get("action")
        with api_lock:
            current = {
                "enabled": api_config["enabled"],
                "keys": [dict(key) for key in api_config["keys"]],
            }
            if action == "create":
                if len(current["keys"]) >= MAX_API_KEYS:
                    raise ValueError(
                        f"Puoi creare al massimo {MAX_API_KEYS} chiavi API."
                    )
                record, secret = _make_api_key_record(data.get("name"))
                current["keys"].append(record)
                save_api_file(current)
                api_config.clear(); api_config.update(current)
                self._send_json(200, {
                    "ok": True,
                    "key": secret,
                    "id": record["id"],
                    "name": record["name"],
                    "hint": record["hint"],
                })
                return
            if action == "revoke":
                key_id = data.get("id")
                if not isinstance(key_id, str):
                    raise ValueError("Identificativo della chiave non valido.")
                remaining = [
                    key for key in current["keys"] if key["id"] != key_id
                ]
                if len(remaining) == len(current["keys"]):
                    self._send_json(404, {"error": "Chiave API non trovata."})
                    return
                current["keys"] = remaining
                api_rate_limiter.reset(key_id)
            elif action == "set_enabled":
                enabled = data.get("enabled")
                if not isinstance(enabled, bool):
                    raise ValueError("Stato dell'API non valido.")
                current["enabled"] = enabled
            else:
                raise ValueError("Azione non riconosciuta.")
            save_api_file(current)
            api_config.clear(); api_config.update(current)
        self._send_json(200, {"ok": True, **_public_api_keys(current)})

    def _start_chat(self, data):
        messages = data.get("messages")
        mode = data.get("mode")
        if mode is not None and mode not in CHAT_MODES:
            raise ValueError("Modalità di risposta non supportata.")
        permissions = self._permissions()
        active_config = self._effective_config()
        requested_provider = data.get("provider")
        requested_model = data.get("model")
        if requested_provider is not None or requested_model is not None:
            if "connection" not in permissions:
                raise ValueError(
                    "Il tuo utente non può cambiare provider o modello."
                )
            if (
                not isinstance(requested_provider, str)
                or not isinstance(requested_model, str)
                or not requested_provider.strip()
                or not requested_model.strip()
            ):
                raise ValueError("Provider e modello devono essere indicati insieme.")
            requested_provider = requested_provider.strip()
            requested_model = requested_model.strip()
            if requested_provider not in PROVIDERS:
                raise ValueError("Provider non supportato.")
            if not MODEL_PATTERN.fullmatch(requested_model):
                raise ValueError("Nome modello non valido.")
            if (
                requested_provider == "openrouter"
                and requested_model != OPENROUTER_FREE_MODEL
            ):
                raise ValueError(
                    "OpenRouter usa il router gratuito automatico; "
                    "il modello deve essere openrouter/free."
                )
            api_keys = active_config.get("api_keys") or {}
            requested_key = api_keys.get(requested_provider)
            if not requested_key:
                raise ValueError("Nessuna chiave salvata per il provider richiesto.")
            active_config = dict(active_config)
            if requested_provider != active_config["provider"]:
                active_config["base_url"] = ""
            active_config["provider"] = requested_provider
            active_config["model"] = requested_model
            active_config["api_key"] = requested_key
        active_config = dict(active_config)
        # I permessi riducono ciò che l'assistente può fare per questo utente,
        # anche se la configurazione globale abilita terminale o plugin.
        if "tools" not in permissions:
            active_config["terminal_enabled"] = False
            active_config["local_terminal"] = False
            active_config["self_update_allowed"] = False
        else:
            active_config["self_update_allowed"] = True
        if "plugins" not in permissions:
            active_config["mcp_servers"] = []
            active_config["claude_plugins"] = []
        active_config["bot"] = bots.require_bot(data.get("bot_id"))
        # Lo streaming è il comportamento predefinito: il client può
        # disattivarlo solo inviando esplicitamente stream=false.
        active_config["stream"] = data.get("stream", True) is not False
        if data.get("terminal_enabled") is False:
            active_config["terminal_enabled"] = False
        if data.get("local_terminal") is True:
            active_config["terminal_enabled"] = False
            active_config["local_terminal"] = True
        if not active_config["api_key"]:
            self._send_json(409, {"error": "Configura prima provider e chiave API."})
            return
        if not isinstance(messages, list) or not 1 <= len(messages) <= 200:
            raise ValueError("La conversazione deve contenere da 1 a 200 messaggi.")
        for message in messages:
            if (
                not isinstance(message, dict)
                or message.get("role") not in {"user", "assistant", "system"}
                or not isinstance(message.get("content"), str)
                or len(message["content"]) > 12000
            ):
                raise ValueError("Messaggio non valido o troppo lungo.")
        total_image_bytes = 0
        total_attachment_text = 0
        for message in messages:
            attachments = message.get("attachments", [])
            if (
                not isinstance(attachments, list)
                or len(attachments) > MAX_ATTACHMENTS_PER_MESSAGE
                or (attachments and message["role"] != "user")
            ):
                raise ValueError("Elenco allegati non valido.")
            images_in_message = 0
            for attachment in attachments:
                if (
                    not isinstance(attachment, dict)
                    or not isinstance(attachment.get("name"), str)
                    or not attachment["name"]
                    or len(attachment["name"]) > 200
                    or "/" in attachment["name"]
                    or "\\" in attachment["name"]
                    or Path(attachment["name"]).name != attachment["name"]
                ):
                    raise ValueError("Nome allegato non valido.")
                if attachment.get("kind") == "text":
                    text = attachment.get("content")
                    extension = Path(attachment["name"]).suffix.lower()
                    if (
                        extension not in TEXT_ATTACHMENT_NAMES | {".pdf", ".docx"}
                        or not isinstance(text, str)
                        or not text.strip()
                        or len(text) > MAX_ATTACHMENT_TEXT_LENGTH
                    ):
                        raise ValueError("Contenuto allegato non valido o troppo lungo.")
                    total_attachment_text += len(text)
                elif attachment.get("kind") == "image":
                    mime_type = attachment.get("mime_type")
                    encoded = attachment.get("data")
                    if (
                        not isinstance(mime_type, str)
                        or mime_type not in IMAGE_MIME_TYPES
                        or not isinstance(encoded, str)
                        or len(encoded) > ((MAX_UPLOAD_SIZE + 2) // 3) * 4
                    ):
                        raise ValueError("Immagine allegata non valida o troppo grande.")
                    try:
                        image = base64.b64decode(encoded, validate=True)
                    except (binascii.Error, ValueError):
                        raise ValueError("I dati dell’immagine non sono validi.") from None
                    if not image or len(image) > MAX_UPLOAD_SIZE:
                        raise ValueError("Ogni immagine deve essere più piccola di 4 MB.")
                    if not image_matches_mime_type(image, mime_type):
                        raise ValueError("Il contenuto dell’immagine non corrisponde al formato.")
                    images_in_message += 1
                    if images_in_message > MAX_IMAGES_PER_MESSAGE:
                        raise ValueError(
                            "Puoi allegare al massimo "
                            f"{MAX_IMAGES_PER_MESSAGE} immagini per messaggio."
                        )
                    total_image_bytes += len(image)
                else:
                    raise ValueError("Tipo di allegato non supportato.")
        if total_attachment_text > 500_000 or total_image_bytes > MAX_IMAGE_BYTES_PER_MESSAGE:
            raise ValueError("Gli allegati della conversazione superano il limite.")
        if any(message["role"] == "system" for message in messages):
            raise ValueError("Istruzioni di sistema non accettate dal browser.")
        if active_config["terminal_enabled"]:
            active_config["workspace"] = str(
                Path(active_config["workspace"]).resolve()
            )
        context_budget = active_config.get(
            "context_token_budget", CONTEXT_BUDGET_DEFAULT
        )
        if active_config.get("auto_compact", AUTO_COMPACT_DEFAULT):
            messages = compact_chat_messages(
                messages,
                context_budget,
                active_config.get(
                    "auto_compact_threshold", AUTO_COMPACT_THRESHOLD_DEFAULT
                ),
            )["messages"]
        messages = trim_chat_context(messages, context_budget)
        job_id = uuid.uuid4().hex
        with chat_jobs_lock:
            _prune_chat_jobs_locked()
            _ensure_chat_jobs_loaded_locked()
            if _active_chat_job_count_locked() >= MAX_ACTIVE_CHAT_JOBS:
                self._send_json(503, {
                    "error": "Troppe attività in corso. Riprova tra poco.",
                })
                return
            now = time.time()
            chat_jobs[job_id] = {
                "status": "running",
                "created_at": now,
                "started_at": now,
                "updated_at": now,
                "workspace": active_config["workspace"],
                "provider": active_config.get("provider"),
                "model": active_config.get("model"),
                "attempts": 0,
                "cancelled": False,
                "user": active_config.get("__user") or "",
                "chat_id": fcm_push.clean_chat_id(data.get("chat_id")),
            }
            _save_chat_jobs_locked()
        worker = threading.Thread(
            target=_run_chat_job_safely,
            args=(job_id, messages, active_config, mode),
            daemon=True,
        )
        worker.start()
        self._send_json(202, {"job_id": job_id})

    def _transcribe_audio(self, data):
        mime_type = data.get("mime_type")
        encoded = data.get("audio")
        if not isinstance(mime_type, str) or not mime_type.strip():
            raise ValueError("Formato audio non supportato.")
        base_type = mime_type.split(";")[0].strip().lower()
        if base_type not in AUDIO_MIME_TYPES:
            raise ValueError(
                "Formato audio non supportato: registra in MP4, WebM, WAV o MP3."
            )
        if not isinstance(encoded, str) or not encoded:
            raise ValueError("Nessuna registrazione ricevuta.")
        if len(encoded) > ((MAX_AUDIO_SIZE + 2) // 3) * 4:
            raise ValueError("La registrazione è troppo lunga (massimo 10 MB).")
        try:
            audio = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError):
            raise ValueError("I dati audio non sono validi.") from None
        if not audio or len(audio) > MAX_AUDIO_SIZE:
            raise ValueError("La registrazione è troppo lunga (massimo 10 MB).")
        with config_lock:
            active_config = dict(config)
        text = transcribe_audio(active_config, audio, base_type)
        self._send_json(200, {"text": text})

    def _cancel_job(self, job_id):
        with chat_jobs_lock:
            job = chat_jobs.get(job_id)
            if job is None or (job.get("user") or "") != personal_data.current_user():
                self._send_json(404, {"error": "Attività non trovata o scaduta."})
                return
            if job.get("status") in {"complete", "failed", "cancelled"}:
                self._send_json(409, {"error": "Attività già conclusa."})
                return
            now = time.time()
            job["cancelled"] = True
            job["status"] = "cancelled"
            job["updated_at"] = now
            job["finished_at"] = now
            started = job.get("started_at") or job.get("created_at")
            if isinstance(started, (int, float)):
                job["duration_seconds"] = round(max(0.0, now - started), 1)
            job["approved"] = False
            event = job.get("approval_event")
            if event is not None:
                event.set()
            _save_chat_jobs_locked()
        self._send_json(200, {"ok": True, "status": "cancelled"})

    def _approve_action(self, job_id, data):
        action_id = data.get("action_id")
        approved = data.get("approved")
        if not isinstance(action_id, str) or not isinstance(approved, bool):
            raise ValueError("Risposta di approvazione non valida.")
        with chat_jobs_lock:
            job = chat_jobs.get(job_id)
            if job is None or (job.get("user") or "") != personal_data.current_user():
                self._send_json(404, {"error": "Attività non trovata o scaduta."})
                return
            if (
                job["status"] != "awaiting_approval"
                or job["action"]["id"] != action_id
            ):
                self._send_json(409, {
                    "error": "Questa richiesta non è più in attesa di approvazione.",
                })
                return
            source = fcm_push.approval_source(data.get("source"))
            job["approved"] = approved
            job["decided_by"] = source
            job["updated_at"] = time.time()
            event = job["approval_event"]
            event.set()
        self._send_json(200, {"ok": True})

    def log_message(self, format, *args):
        print(f"{self.address_string()} - {format % args}")


if __name__ == "__main__":
    start_telegram_polling(); local_apps_service.start_all(_runtime())
    start_workflow_scheduler()
    print(f"Apri http://{HOST}:{PORT} nel browser.")
    ThreadingHTTPServer((HOST, PORT), AppHandler).serve_forever()
