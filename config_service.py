"""Default, validazione e persistenza della configurazione."""

import json
import os
import re
from pathlib import Path

import circolari_service
import local_apps_service


runtime = None

def collect_api_keys(provider, api_key, api_keys=None):
    """Return the saved key of every provider, keeping the active one in sync."""
    if api_keys is None:
        api_keys = {}
    if not isinstance(api_keys, dict):
        raise ValueError(
            "Archivio delle chiavi API non valido nel file di configurazione."
        )
    saved_keys = {}
    for name, value in api_keys.items():
        if name not in runtime.PROVIDERS or value is None:
            continue
        if not isinstance(value, str):
            raise ValueError("Chiave API non valida nel file di configurazione.")
        if value.strip():
            saved_keys[name] = value.strip()
    if isinstance(api_key, str) and api_key.strip():
        saved_keys[provider] = api_key.strip()
    if provider not in saved_keys and provider not in runtime.API_KEY_OPTIONAL_PROVIDERS:
        raise ValueError("Chiave API mancante nel file di configurazione.")
    return saved_keys


def configured_providers(saved):
    """List providers with a stored key without exposing the keys themselves."""
    names = {
        name for name, key in (saved.get("api_keys") or {}).items() if key
    }
    if saved.get("api_key") and saved.get("provider"):
        names.add(saved["provider"])
    return sorted(names)


def normalize_base_url(value):
    """Validate the base URL of an OpenAI-compatible endpoint."""
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("Indirizzo API non valido.")
    value = value.strip().rstrip("/")
    if not value:
        return ""
    if len(value) > runtime.MAX_BASE_URL_LENGTH:
        raise ValueError("L'indirizzo API è troppo lungo.")
    suffix = "/chat/completions"
    if value.endswith(suffix):
        value = value[: -len(suffix)].rstrip("/")
    if not runtime.BASE_URL_PATTERN.fullmatch(value):
        raise ValueError(
            "L'indirizzo API deve iniziare con https:// (o http:// per "
            "localhost) e non contenere parametri o credenziali."
        )
    if value.startswith("http://") and not runtime.LOOPBACK_BASE_URL_PATTERN.match(value):
        raise ValueError(
            "Usa https:// per gli indirizzi API remoti; http:// è consentito "
            "solo per localhost."
        )
    return value


def custom_chat_endpoint(base_url):
    base = runtime.normalize_base_url(base_url)
    if not base:
        raise ValueError(
            "Inserisci l'indirizzo API del provider personalizzato."
        )
    return f"{base}/chat/completions"


APPROVAL_TIMEOUT_DEFAULT = 600
APPROVAL_TIMEOUT_MIN = 30
APPROVAL_TIMEOUT_MAX = 3600


def normalize_approval_timeout(value):
    """Secondi di attesa per l'approvazione di un comando."""
    if value is None:
        return APPROVAL_TIMEOUT_DEFAULT
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("Tempo di attesa dell'approvazione non valido.")
    if not APPROVAL_TIMEOUT_MIN <= value <= APPROVAL_TIMEOUT_MAX:
        raise ValueError(
            "Il tempo di attesa dell'approvazione deve essere tra "
            f"{APPROVAL_TIMEOUT_MIN} e {APPROVAL_TIMEOUT_MAX} secondi."
        )
    return value


def validate_config(
    provider,
    model,
    api_key,
    terminal_enabled=False,
    approval_mode="manual",
    workspace=None,
    system_prompt="",
    wake_phrase="Nok",
    transcribe_model="",
    wake_window_seconds=None,
    tts_auto_play=False,
    api_keys=None,
    notifications_enabled=False,
    base_url=None,
    models=None,
    weather_enabled=False,
    weather_city="",
    alerts_enabled=False,
    alerts_disk_percent=None,
    alerts_memory_percent=None,
    mcp_servers=None,
    context_token_budget=None,
    daily_token_budget=0,
    fallback_provider="",
    fallback_model="",
    claude_plugins=None,
    plugin_sources=None,
    auto_compact=None,
    auto_compact_threshold=None,
    briefing_enabled=False,
    briefing_time="07:00",
    home_assistant_url="",
    home_assistant_token="",
    cicada_url="",
    cicada_token="",
    image_base_url="",
    image_model="",
    image_api_key="",
    cicada_playlists=None,
    cicada_playlist_modes=None,
    cicada_aliases=None,
    circolari_url=None,
    circolari_enabled=None,
    github_report_enabled=None,
    github_report_day=None,
    github_report_time=None,
    public_url=None,
    approval_timeout_seconds=None,
    fcm_service_account_json="",
):
    approval_timeout_seconds = normalize_approval_timeout(
        approval_timeout_seconds
    )
    if not isinstance(fcm_service_account_json, str):
        raise ValueError("Service account Firebase non valido.")
    fcm_service_account_json = fcm_service_account_json.strip()
    if len(fcm_service_account_json) > 20000:
        raise ValueError("Service account Firebase troppo lungo.")
    if wake_window_seconds is None:
        wake_window_seconds = runtime.WAKE_WINDOW_DEFAULT
    if alerts_disk_percent is None:
        alerts_disk_percent = runtime.ALERT_DISK_PERCENT_DEFAULT
    if alerts_memory_percent is None:
        alerts_memory_percent = runtime.ALERT_MEMORY_PERCENT_DEFAULT
    if context_token_budget is None:
        context_token_budget = runtime.CONTEXT_BUDGET_DEFAULT
    if auto_compact is None:
        auto_compact = runtime.AUTO_COMPACT_DEFAULT
    if home_assistant_url is None:
        home_assistant_url = ""
    if home_assistant_token is None:
        home_assistant_token = ""
    if not isinstance(home_assistant_url, str) or not isinstance(
        home_assistant_token, str
    ):
        raise ValueError("Collegamento Home Assistant non valido.")
    home_assistant_url = home_assistant_url.strip().rstrip("/")
    home_assistant_token = home_assistant_token.strip()
    if home_assistant_url:
        normalize_base_url(home_assistant_url)
    if len(home_assistant_token) > 4096:
        raise ValueError("Il token di Home Assistant è troppo lungo.")
    if bool(home_assistant_url) != bool(home_assistant_token):
        raise ValueError(
            "Per collegare Home Assistant servono sia l'indirizzo sia il token."
        )
    if cicada_url is None:
        cicada_url = ""
    if cicada_token is None:
        cicada_token = ""
    if not isinstance(cicada_url, str) or not isinstance(cicada_token, str):
        raise ValueError("Collegamento Cicada non valido.")
    cicada_url = cicada_url.strip().rstrip("/")
    cicada_token = cicada_token.strip()
    if len(cicada_url) > 300 or len(cicada_token) > 200:
        raise ValueError("Collegamento Cicada non valido.")
    if cicada_url and not re.fullmatch(
        r"https?://[A-Za-z0-9.-]+(:\d{1,5})?", cicada_url
    ):
        raise ValueError(
            "L'indirizzo di Cicada deve essere http:// o https:// con l'IP del telefono."
        )
    if bool(cicada_url) != bool(cicada_token):
        raise ValueError(
            "Per collegare Cicada servono sia l'indirizzo sia il token."
        )
    if cicada_playlists is None:
        cicada_playlists = []
    if not isinstance(cicada_playlists, (list, tuple)):
        raise ValueError("Elenco playlist Cicada non valido.")
    clean_playlists = []
    for item in cicada_playlists:
        if not isinstance(item, str):
            raise ValueError("Elenco playlist Cicada non valido.")
        name = item.strip()
        if not name or len(name) > 120 or any(ord(ch) < 32 for ch in name):
            raise ValueError("Elenco playlist Cicada non valido.")
        if name not in clean_playlists:
            clean_playlists.append(name)
    if len(clean_playlists) > 50:
        raise ValueError("Troppe playlist Cicada: il massimo è 50.")
    cicada_playlists = clean_playlists if cicada_url else []
    if cicada_playlist_modes is None:
        cicada_playlist_modes = {}
    if not isinstance(cicada_playlist_modes, dict):
        raise ValueError("Modalità playlist Cicada non valide.")
    clean_modes = {}
    for name, mode in cicada_playlist_modes.items():
        if not isinstance(name, str) or not isinstance(mode, dict):
            raise ValueError("Modalità playlist Cicada non valide.")
        if name not in cicada_playlists:
            continue
        shuffle = mode.get("shuffle", False)
        repeat = mode.get("repeat", "off")
        if not isinstance(shuffle, bool) or repeat not in ("off", "all", "one"):
            raise ValueError("Modalità playlist Cicada non valide.")
        if shuffle or repeat != "off":
            clean_modes[name] = {"shuffle": shuffle, "repeat": repeat}
    cicada_playlist_modes = clean_modes
    if cicada_aliases is None:
        cicada_aliases = {}
    if not isinstance(cicada_aliases, dict):
        raise ValueError("Parole chiave Cicada non valide.")
    clean_aliases = {}
    for alias, target in cicada_aliases.items():
        if not isinstance(alias, str) or not isinstance(target, str):
            raise ValueError("Parole chiave Cicada non valide.")
        alias = alias.strip()
        target = target.strip()
        if not alias or not target:
            continue
        if len(alias) > 60 or len(target) > 120:
            raise ValueError("Parole chiave Cicada non valide.")
        if target not in cicada_playlists:
            continue
        if len(clean_aliases) >= 50:
            raise ValueError("Troppe parole chiave Cicada: il massimo è 50.")
        clean_aliases[alias] = target
    cicada_aliases = clean_aliases if cicada_url else {}
    if circolari_url is None:
        circolari_url = circolari_service.DEFAULT_URL
    if not isinstance(circolari_url, str):
        raise ValueError("Indirizzo delle circolari non valido.")
    circolari_url = circolari_url.strip()
    if circolari_url:
        circolari_url = circolari_service.validate_url(circolari_url)
    if circolari_enabled is None:
        circolari_enabled = True
    if not isinstance(circolari_enabled, bool):
        raise ValueError("Impostazione delle circolari non valida.")
    if not circolari_url and circolari_enabled:
        raise ValueError(
            "Inserisci l'indirizzo della pagina delle circolari o disattiva l'avviso."
        )
    if github_report_enabled is None:
        github_report_enabled = True
    if not isinstance(github_report_enabled, bool):
        raise ValueError("Impostazione del report GitHub non valida.")
    if github_report_day is None:
        github_report_day = 6
    if (
        isinstance(github_report_day, bool)
        or not isinstance(github_report_day, int)
        or not 0 <= github_report_day <= 6
    ):
        raise ValueError("Giorno del report GitHub non valido.")
    if github_report_time is None:
        github_report_time = "09:00"
    if not isinstance(github_report_time, str) or not re.fullmatch(
        r"([01][0-9]|2[0-3]):[0-5][0-9]", github_report_time.strip()
    ):
        raise ValueError("Ora del report GitHub non valida: usa HH:MM.")
    github_report_time = github_report_time.strip()
    public_url = local_apps_service.validate_public_url(public_url)
    image_base_url = normalize_base_url(image_base_url)
    if image_model is None:
        image_model = ""
    if not isinstance(image_model, str):
        raise ValueError("Nome del modello immagini non valido.")
    image_model = image_model.strip()
    if image_model and (
        len(image_model) > 120 or not runtime.MODEL_PATTERN.fullmatch(image_model)
    ):
        raise ValueError("Nome del modello immagini non valido.")
    if image_api_key is None:
        image_api_key = ""
    if not isinstance(image_api_key, str) or len(image_api_key) > 4096:
        raise ValueError("Chiave API immagini non valida.")
    image_api_key = image_api_key.strip()
    if not image_model:
        image_api_key = ""
    if not isinstance(briefing_enabled, bool):
        raise ValueError("Impostazione del briefing non valida.")
    if (
        not isinstance(briefing_time, str)
        or not runtime.BRIEFING_TIME_PATTERN.fullmatch(briefing_time)
    ):
        raise ValueError("Orario del briefing non valido.")
    if auto_compact_threshold is None:
        auto_compact_threshold = runtime.AUTO_COMPACT_THRESHOLD_DEFAULT
    if not isinstance(provider, str) or provider not in runtime.PROVIDERS:
        raise ValueError("Provider non supportato nel file di configurazione.")
    if not isinstance(model, str) or not runtime.MODEL_PATTERN.fullmatch(model):
        raise ValueError("Nome modello non valido nel file di configurazione.")
    if provider == "openrouter" and model != runtime.OPENROUTER_FREE_MODEL:
        raise ValueError("Modello OpenRouter non valido nel file di configurazione.")
    base_url = runtime.normalize_base_url(base_url)
    if provider == "custom" and not base_url:
        raise ValueError(
            "Inserisci l'indirizzo API del provider personalizzato."
        )
    saved_keys = runtime.collect_api_keys(provider, api_key, api_keys)
    api_key = saved_keys.get(provider, "")
    saved_models = runtime.collect_models(provider, model, models)
    if not isinstance(terminal_enabled, bool):
        raise ValueError("Impostazione terminale non valida.")
    if not isinstance(approval_mode, str) or approval_mode not in {
        "manual", "auto_readonly", "auto"
    }:
        raise ValueError("Modalità di approvazione non valida.")
    if workspace is None:
        workspace = str(runtime.APP_DIR)
    if not isinstance(workspace, str) or not workspace.strip():
        raise ValueError("Specifica una cartella di lavoro valida.")
    if (
        not isinstance(system_prompt, str)
        or len(system_prompt) > runtime.MAX_SYSTEM_PROMPT_LENGTH
    ):
        raise ValueError(
            "Il prompt di sistema deve essere testo di massimo "
            f"{runtime.MAX_SYSTEM_PROMPT_LENGTH} caratteri."
        )
    if (
        not isinstance(wake_phrase, str)
        or not wake_phrase.strip()
        or len(wake_phrase.strip()) > runtime.MAX_WAKE_PHRASE_LENGTH
    ):
        raise ValueError(
            f"La wake word deve avere da 1 a {runtime.MAX_WAKE_PHRASE_LENGTH} caratteri."
        )
    transcribe_model = (
        transcribe_model.strip() if isinstance(transcribe_model, str) else None
    )
    if (
        transcribe_model is None
        or len(transcribe_model) > runtime.MAX_TRANSCRIBE_MODEL_LENGTH
        or (transcribe_model and not runtime.MODEL_PATTERN.fullmatch(transcribe_model))
    ):
        raise ValueError("Il modello di trascrizione non è valido.")
    if (
        not isinstance(wake_window_seconds, int)
        or isinstance(wake_window_seconds, bool)
        or not runtime.WAKE_WINDOW_MIN <= wake_window_seconds <= runtime.WAKE_WINDOW_MAX
    ):
        raise ValueError(
            "La finestra della wake word deve stare tra "
            f"{runtime.WAKE_WINDOW_MIN} e {runtime.WAKE_WINDOW_MAX} secondi."
        )

    if not isinstance(tts_auto_play, bool):
        raise ValueError("Impostazione di lettura vocale non valida.")
    if not isinstance(notifications_enabled, bool):
        raise ValueError("Impostazione notifiche non valida.")
    if not isinstance(weather_enabled, bool):
        raise ValueError("Impostazione meteo non valida.")
    if weather_city is None:
        weather_city = ""
    if not isinstance(weather_city, str):
        raise ValueError("Città del meteo non valida.")
    weather_city = " ".join(weather_city.split())
    if len(weather_city) > runtime.MAX_WEATHER_CITY_LENGTH:
        raise ValueError("Il nome della città è troppo lungo.")
    if weather_enabled and not weather_city:
        raise ValueError("Indica la città per mostrare il meteo.")
    if not isinstance(alerts_enabled, bool):
        raise ValueError("Impostazione avvisi macchina non valida.")
    for label, percent in (
        ("disco", alerts_disk_percent),
        ("memoria", alerts_memory_percent),
    ):
        if (
            not isinstance(percent, int)
            or isinstance(percent, bool)
            or not runtime.ALERT_PERCENT_MIN <= percent <= runtime.ALERT_PERCENT_MAX
        ):
            raise ValueError(
                f"La soglia {label} deve essere un numero tra "
                f"{runtime.ALERT_PERCENT_MIN} e {runtime.ALERT_PERCENT_MAX}."
            )
    saved_mcp_servers = runtime.normalize_mcp_servers(mcp_servers)
    saved_claude_plugins = runtime.normalize_claude_plugins(claude_plugins)
    saved_plugin_sources = runtime.normalize_plugin_sources(plugin_sources)
    if (
        not isinstance(context_token_budget, int)
        or isinstance(context_token_budget, bool)
        or not runtime.CONTEXT_BUDGET_MIN <= context_token_budget <= runtime.CONTEXT_BUDGET_MAX
    ):
        raise ValueError(
            "Il budget di contesto deve stare tra "
            f"{runtime.CONTEXT_BUDGET_MIN} e {runtime.CONTEXT_BUDGET_MAX} token."
        )
    if (
        not isinstance(daily_token_budget, int)
        or isinstance(daily_token_budget, bool)
        or not 0 <= daily_token_budget <= runtime.DAILY_TOKEN_BUDGET_MAX
    ):
        raise ValueError("Il limite token giornaliero non è valido.")
    if not isinstance(auto_compact, bool):
        raise ValueError("Impostazione di compattazione automatica non valida.")
    if (
        not isinstance(auto_compact_threshold, int)
        or isinstance(auto_compact_threshold, bool)
        or not runtime.AUTO_COMPACT_THRESHOLD_MIN
        <= auto_compact_threshold
        <= runtime.AUTO_COMPACT_THRESHOLD_MAX
    ):
        raise ValueError(
            "La soglia di compattazione deve stare tra "
            f"{runtime.AUTO_COMPACT_THRESHOLD_MIN} e {runtime.AUTO_COMPACT_THRESHOLD_MAX}%."
        )
    fallback_provider = (fallback_provider or "").strip()
    fallback_model = (fallback_model or "").strip()
    if bool(fallback_provider) != bool(fallback_model):
        raise ValueError(
            "Per il fallback indica sia il provider sia il modello, oppure lascia vuoto."
        )
    if fallback_provider:
        if fallback_provider not in runtime.PROVIDERS:
            raise ValueError("Provider di fallback non supportato.")
        if not runtime.MODEL_PATTERN.fullmatch(fallback_model):
            raise ValueError("Nome modello di fallback non valido.")
        if fallback_provider == "openrouter" and fallback_model != runtime.OPENROUTER_FREE_MODEL:
            raise ValueError("Il fallback OpenRouter deve usare openrouter/free.")
        if not saved_keys.get(fallback_provider) and fallback_provider not in runtime.API_KEY_OPTIONAL_PROVIDERS:
            raise ValueError(
                "Salva prima la chiave API del provider di fallback."
            )
    workspace_path = Path(workspace).expanduser()
    if not workspace_path.is_absolute() or not workspace_path.is_dir():
        raise ValueError("La cartella di lavoro deve esistere ed essere assoluta.")
    return {
        "provider": provider,
        "model": model,
        "api_key": api_key,
        "api_keys": saved_keys,
        "models": saved_models,
        "base_url": base_url,
        "terminal_enabled": terminal_enabled,
        "approval_mode": approval_mode,
        "workspace": str(workspace_path.resolve()),
        "system_prompt": system_prompt.strip(),
        "wake_phrase": wake_phrase.strip(),
        "transcribe_model": transcribe_model,
        "wake_window_seconds": wake_window_seconds,
        "tts_auto_play": tts_auto_play,
        "notifications_enabled": notifications_enabled,
        "weather_enabled": weather_enabled,
        "weather_city": weather_city,
        "alerts_enabled": alerts_enabled,
        "alerts_disk_percent": alerts_disk_percent,
        "alerts_memory_percent": alerts_memory_percent,
        "mcp_servers": saved_mcp_servers,
        "context_token_budget": context_token_budget,
        "daily_token_budget": daily_token_budget,
        "fallback_provider": fallback_provider,
        "fallback_model": fallback_model,
        "claude_plugins": saved_claude_plugins,
        "plugin_sources": saved_plugin_sources,
        "auto_compact": auto_compact,
        "auto_compact_threshold": auto_compact_threshold,
        "briefing_enabled": briefing_enabled,
        "briefing_time": briefing_time,
        "home_assistant_url": home_assistant_url,
        "home_assistant_token": home_assistant_token,
        "cicada_url": cicada_url,
        "cicada_token": cicada_token,
        "cicada_playlists": cicada_playlists,
        "cicada_playlist_modes": cicada_playlist_modes,
        "cicada_aliases": cicada_aliases,
        "circolari_url": circolari_url,
        "circolari_enabled": circolari_enabled,
        "github_report_enabled": github_report_enabled,
        "github_report_day": github_report_day,
        "github_report_time": github_report_time,
        "public_url": public_url,
        "approval_timeout_seconds": approval_timeout_seconds,
        "fcm_service_account_json": fcm_service_account_json,
        "image_base_url": image_base_url,
        "image_model": image_model,
        "image_api_key": image_api_key,
    }


def default_config():
    return {
        "provider": None,
        "model": None,
        "api_key": None,
        "api_keys": {},
        "models": {},
        "base_url": "",
        "terminal_enabled": False,
        "approval_mode": "manual",
        "workspace": str(runtime.APP_DIR),
        "system_prompt": "",
        "wake_phrase": "Nok",
        "transcribe_model": "",
        "wake_window_seconds": runtime.WAKE_WINDOW_DEFAULT,
        "tts_auto_play": False,
        "notifications_enabled": False,
        "weather_enabled": False,
        "weather_city": "",
        "alerts_enabled": False,
        "alerts_disk_percent": runtime.ALERT_DISK_PERCENT_DEFAULT,
        "alerts_memory_percent": runtime.ALERT_MEMORY_PERCENT_DEFAULT,
        "mcp_servers": [],
        "context_token_budget": runtime.CONTEXT_BUDGET_DEFAULT,
        "daily_token_budget": 0,
        "fallback_provider": "",
        "fallback_model": "",
        "claude_plugins": [],
        "plugin_sources": [],
        "auto_compact": runtime.AUTO_COMPACT_DEFAULT,
        "auto_compact_threshold": runtime.AUTO_COMPACT_THRESHOLD_DEFAULT,
        "briefing_enabled": False,
        "briefing_time": runtime.BRIEFING_DEFAULT_TIME,
        "home_assistant_url": "",
        "home_assistant_token": "",
        "cicada_url": "",
        "cicada_token": "",
        "cicada_playlists": [],
        "cicada_playlist_modes": {},
        "cicada_aliases": {},
        "circolari_url": circolari_service.DEFAULT_URL,
        "circolari_enabled": True,
        "github_report_enabled": True,
        "github_report_day": 6,
        "github_report_time": "09:00",
        "public_url": local_apps_service.DEFAULT_PUBLIC_URL,
        "approval_timeout_seconds": APPROVAL_TIMEOUT_DEFAULT,
        "fcm_service_account_json": "",
        "image_base_url": "",
        "image_model": "",
        "image_api_key": "",
    }


def load_config_file():
    try:
        if os.name != "nt":
            os.chmod(runtime.CONFIG_FILE, 0o600)
        with runtime.CONFIG_FILE.open("r", encoding="utf-8") as config_file:
            saved = json.load(config_file)
    except FileNotFoundError:
        return runtime.first_start_config()
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(
            f"Impossibile leggere il file di configurazione {runtime.CONFIG_FILE}: {error}"
        ) from error
    if not isinstance(saved, dict):
        raise RuntimeError(f"File di configurazione non valido: {runtime.CONFIG_FILE}")
    try:
        return runtime.apply_hardware_model_policy(runtime.validate_config(
            saved.get("provider"),
            saved.get("model"),
            saved.get("api_key"),
            saved.get("terminal_enabled", False),
            saved.get("approval_mode", "manual"),
            saved.get("workspace", str(runtime.APP_DIR)),
            saved.get("system_prompt", ""),
            saved.get("wake_phrase", "Nok"),
            saved.get("transcribe_model", ""),
            saved.get("wake_window_seconds", runtime.WAKE_WINDOW_DEFAULT),
            saved.get("tts_auto_play", False),
            saved.get("api_keys", {}),
            saved.get("notifications_enabled", False),
            base_url=saved.get("base_url", ""),
            models=saved.get("models", {}),
            weather_enabled=saved.get("weather_enabled", False),
            weather_city=saved.get("weather_city", ""),
            alerts_enabled=saved.get("alerts_enabled", False),
            alerts_disk_percent=saved.get(
                "alerts_disk_percent", runtime.ALERT_DISK_PERCENT_DEFAULT
            ),
            alerts_memory_percent=saved.get(
                "alerts_memory_percent", runtime.ALERT_MEMORY_PERCENT_DEFAULT
            ),
            mcp_servers=saved.get("mcp_servers", []),
            context_token_budget=saved.get(
                "context_token_budget", runtime.CONTEXT_BUDGET_DEFAULT
            ),
            daily_token_budget=saved.get("daily_token_budget", 0),
            fallback_provider=saved.get("fallback_provider", ""),
            fallback_model=saved.get("fallback_model", ""),
            claude_plugins=saved.get("claude_plugins", []),
            plugin_sources=saved.get("plugin_sources", []),
            auto_compact=saved.get("auto_compact", runtime.AUTO_COMPACT_DEFAULT),
            auto_compact_threshold=saved.get(
                "auto_compact_threshold", runtime.AUTO_COMPACT_THRESHOLD_DEFAULT
            ),
            briefing_enabled=saved.get("briefing_enabled", False),
            briefing_time=saved.get("briefing_time", runtime.BRIEFING_DEFAULT_TIME),
            home_assistant_url=saved.get("home_assistant_url", ""),
            home_assistant_token=saved.get("home_assistant_token", ""),
            cicada_url=saved.get("cicada_url", ""),
            cicada_token=saved.get("cicada_token", ""),
            cicada_playlists=saved.get("cicada_playlists", []),
            cicada_playlist_modes=saved.get("cicada_playlist_modes", {}),
            cicada_aliases=saved.get("cicada_aliases", {}),
            circolari_url=saved.get("circolari_url", circolari_service.DEFAULT_URL),
            circolari_enabled=saved.get("circolari_enabled", True),
            github_report_enabled=saved.get("github_report_enabled", True),
            github_report_day=saved.get("github_report_day", 6),
            github_report_time=saved.get("github_report_time", "09:00"),
            public_url=saved.get("public_url", local_apps_service.DEFAULT_PUBLIC_URL),
            approval_timeout_seconds=saved.get(
                "approval_timeout_seconds", APPROVAL_TIMEOUT_DEFAULT
            ),
            fcm_service_account_json=saved.get("fcm_service_account_json", ""),
            image_base_url=saved.get("image_base_url", ""),
            image_model=saved.get("image_model", ""),
            image_api_key=saved.get("image_api_key", ""),
        ))
    except ValueError as error:
        raise RuntimeError(f"File di configurazione non valido: {error}") from error


def save_config_file(new_config):
    runtime.save_json_file(runtime.CONFIG_FILE, new_config)
