"""App locali: installazione, test, indirizzi pubblici e server MCP.

NOKK installa un'app (da GitHub o da una cartella locale) in ``local_apps/``,
la avvia su 127.0.0.1 in una porta libera, controlla che risponda e la rende
raggiungibile attraverso il tunnel Cloudflare di NOKK:

* ``<indirizzo pubblico>/proxy/<porta>/...``: funziona subito e richiede il
  login di NOKK;
* ``<nome>.<dominio pubblico>/?nokk_token=...``: richiede la regola wildcard
  nel tunnel; il token apre l'app e imposta un cookie per quel sottodominio.

Il proxy inoltra solo verso 127.0.0.1. Lo stato (app, porte, token) vive in
``local_apps.json``.
"""

from __future__ import annotations

import html
import http.client
import json
import os
import re
import secrets
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, unquote, urlencode, urlsplit, urlunsplit
from urllib.request import ProxyHandler, Request, build_opener

import tool_text

DEFAULT_PUBLIC_URL = "https://nokk.dpdns.org"
MAX_PUBLIC_URL_LENGTH = 300
MAX_BODY_BYTES = 64 * 1024 * 1024
MAX_SETUP_OUTPUT = 2000
MAX_README_CHARS = 60_000
MAX_MCP_CANDIDATES = 8
PROXY_PATH_PREFIX = "/proxy/"
COOKIE_NAME = "nokk_proxy"
COOKIE_MAX_AGE = 365 * 24 * 60 * 60
CLONE_TIMEOUT_SECONDS = 240
SETUP_TIMEOUT_SECONDS = 420
PROBE_TIMEOUT_SECONDS = 4
HOP_BY_HOP_HEADERS = frozenset({
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailers", "transfer-encoding", "upgrade", "host",
    "content-length", "content-encoding", "accept-encoding",
})
README_NAMES = (
    "README.md", "readme.md", "README.MD", "Readme.md", "README.txt",
    "readme.txt", "README.rst", "README",
)
MCP_CONFIG_FILES = (
    ".mcp.json", "mcp.json", "claude_desktop_config.json",
    ".cursor/mcp.json", ".vscode/mcp.json",
)
APP_ACTIONS = (
    "list", "install", "register", "start", "stop", "restart", "remove",
    "logs", "test", "readme", "mcp_discover", "mcp_add",
)
MANAGE_ACTIONS = frozenset({"install", "remove", "stop", "mcp_add"})
APP_SKIP_COPY = (".git", "node_modules", ".venv", "__pycache__", ".mypy_cache")
COMPOSE_FILES = (
    "docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml",
)
COMMAND_PATTERN = re.compile(
    r"^(?:[$>]\s*)?((?:npx|bunx|uvx|pipx\s+run|python3?\s+-m|docker\s+run)\s+.+)$",
    re.IGNORECASE,
)


# -- configurazione e indirizzi -----------------------------------------

def validate_public_url(value):
    """Valida l'indirizzo pubblico di NOKK usato per gli URL delle app."""
    if value is None:
        return DEFAULT_PUBLIC_URL
    if not isinstance(value, str):
        raise ValueError("Indirizzo pubblico di NOKK non valido.")
    text = value.strip().rstrip("/")
    if not text:
        return ""
    if len(text) > MAX_PUBLIC_URL_LENGTH or any(ord(ch) < 32 for ch in text):
        raise ValueError("Indirizzo pubblico di NOKK non valido o troppo lungo.")
    parts = urlsplit(text)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError(
            "L'indirizzo pubblico deve iniziare con https:// o http://."
        )
    if parts.username or parts.password or parts.query or parts.fragment:
        raise ValueError(
            "L'indirizzo pubblico non può contenere credenziali, parametri o ancore."
        )
    return urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip("/"), "", ""))


def _configured(runtime):
    import personal_data
    with runtime.config_lock:
        base = runtime.config.copy()
    return personal_data.effective_config(personal_data.current_user(), base)


def public_base(runtime):
    """Indirizzo pubblico configurato, senza barra finale (può essere vuoto)."""
    config = _configured(runtime)
    value = config.get("public_url")
    if value is None:
        return DEFAULT_PUBLIC_URL
    if not isinstance(value, str):
        return DEFAULT_PUBLIC_URL
    return value.strip().rstrip("/")


def build_urls(runtime, port, app=None):
    """URL locale, via path del proxy e via sottodominio (se configurato)."""
    base = public_base(runtime)
    result = {
        "local_url": f"http://127.0.0.1:{int(port)}/",
        "path_url": f"{base}/proxy/{int(port)}/" if base else f"/proxy/{int(port)}/",
    }
    if base and app and app.get("name") and app.get("token"):
        parts = urlsplit(base)
        scheme = parts.scheme or "https"
        netloc = parts.netloc
        if netloc and not netloc.startswith("["):
            result["host_base_url"] = (
                f"{scheme}://{app['name']}.{netloc}/"
            )
            result["host_url"] = (
                f"{scheme}://{app['name']}.{netloc}/"
                f"?nokk_token={app['token']}"
            )
    return result


# -- stato ----------------------------------------------------------------

def _state_path(runtime):
    return runtime.CONFIG_FILE.with_name("local_apps.json")


def _empty_state():
    return {"version": 1, "apps": {}}


def _normalize_state(raw):
    state = _empty_state()
    if not isinstance(raw, dict):
        return state
    apps = raw.get("apps")
    if not isinstance(apps, dict):
        return state
    for name, item in apps.items():
        if not isinstance(name, str) or not isinstance(item, dict):
            continue
        try:
            clean_name = _app_name(name)
        except ValueError:
            continue
        port = item.get("port")
        if isinstance(port, bool) or not isinstance(port, int):
            continue
        if not 1024 <= port <= 65535:
            continue
        clean = {
            "name": clean_name,
            "source": item.get("source") if isinstance(item.get("source"), str) else "",
            "root": item.get("root") if isinstance(item.get("root"), str) else "",
            "port": port,
            "command": item.get("command") if isinstance(item.get("command"), str) else "",
            "setup_commands": [
                value for value in (item.get("setup_commands") or [])
                if isinstance(value, str)
            ],
            "pid": item.get("pid") if isinstance(item.get("pid"), int) else None,
            "log_file": item.get("log_file") if isinstance(item.get("log_file"), str) else "",
            "token": item.get("token") if isinstance(item.get("token"), str) else "",
            "installed_at": item.get("installed_at") if isinstance(item.get("installed_at"), (int, float)) else 0,
            "readme_title": item.get("readme_title") if isinstance(item.get("readme_title"), str) else "",
            "readme_summary": item.get("readme_summary") if isinstance(item.get("readme_summary"), str) else "",
            "mcp_candidates": [
                candidate for candidate in (item.get("mcp_candidates") or [])
                if isinstance(candidate, dict) and isinstance(candidate.get("command"), str)
            ][:MAX_MCP_CANDIDATES],
            "run_hint": item.get("run_hint") if isinstance(item.get("run_hint"), str) else "",
        }
        state["apps"][clean_name] = clean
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


def _apps_root(runtime):
    return Path(runtime.APP_DIR) / "local_apps"


def _logs_root(runtime):
    return Path(runtime.APP_DIR) / "local_apps_logs"


def _app_name(value):
    if not isinstance(value, str):
        raise ValueError("Nome app non valido.")
    name = value.strip().lower()
    name = re.sub(r"[^a-z0-9._-]+", "-", name).strip("-._")
    if not name or len(name) > 40:
        raise ValueError(
            "Il nome app deve avere 1-40 caratteri tra lettere minuscole, "
            "numeri, punto, trattino e underscore."
        )
    return name


def _segment_name(value):
    text = str(value or "").rstrip("/").removesuffix(".git")
    base = text.rsplit("/", 1)[-1]
    if ":" in base and "/" not in base:
        base = base.rsplit(":", 1)[-1]
    return base or "app"


def normalize_source(value):
    """Ritorna (tipo, percorso o URL git, nome suggerito)."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Indica il repository GitHub, l'indirizzo git o la cartella dell'app.")
    text = value.strip()
    if len(text) > 1000:
        raise ValueError("L'indirizzo dell'app è troppo lungo.")
    if text.startswith("git@github.com:"):
        text = "https://github.com/" + text[len("git@github.com:"):]
    elif re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", text):
        return "git", f"https://github.com/{text}.git", _segment_name(text)
    looks_local = text.startswith(("/", "./", "../", "~/"))
    parts = urlsplit(text)
    if looks_local or (not parts.scheme and parts.netloc == "" and Path(text).expanduser().is_dir()):
        folder = Path(text).expanduser()
        if not folder.is_absolute():
            raise ValueError("La cartella locale deve avere un percorso assoluto.")
        if not folder.is_dir():
            raise ValueError(f"Cartella non trovata: {text}")
        return "local", str(folder.resolve()), folder.name
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError(
            "Usa un repository GitHub (owner/repo), un indirizzo https:// o una cartella locale."
        )
    if parts.username or parts.password:
        raise ValueError("Non inserire credenziali nell'indirizzo dell'app.")
    if re.search(r"/(tree|blob|issues|pull)/", parts.path):
        raise ValueError("Indica il repository, non una sua pagina interna.")
    clean = text.rstrip("/")
    if not clean.endswith(".git"):
        clean += ".git"
    return "git", clean, _segment_name(parts.path)


# -- processi e porte -----------------------------------------------------

def _pid_alive(pid):
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes
            handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
            if not handle:
                return False
            code = ctypes.c_ulong()
            ok = ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
            ctypes.windll.kernel32.CloseHandle(handle)
            return bool(ok) and code.value == 259
        except Exception:
            return False
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _pid_owns_folder(pid, root):
    """Su Linux evita di fermare un processo diverso con lo stesso PID."""
    if os.name == "nt" or not root:
        return True
    try:
        return Path(os.readlink(f"/proc/{pid}/cwd")).resolve() == Path(root).resolve()
    except OSError:
        return True


def _port_open(port, timeout=0.5):
    try:
        with socket.create_connection(("127.0.0.1", int(port)), timeout=timeout):
            return True
    except (OSError, ValueError):
        return False


def _free_port(runtime, state):
    taken = {int(getattr(runtime, "PORT", 0) or 0)}
    taken.update(int(app.get("port") or 0) for app in state["apps"].values())
    for port in list(range(8100, 8999)) + list(range(3000, 3010)):
        if port in taken:
            continue
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise ValueError("Nessuna porta libera trovata tra 8100 e 8998.")


def _resolve_port(runtime, state, value):
    if value is None:
        return _free_port(runtime, state)
    value = _coerce_int(value)
    if value is None:
        raise ValueError("La porta deve essere un numero tra 1024 e 65535.")
    if not 1024 <= value <= 65535:
        raise ValueError("La porta deve essere un numero tra 1024 e 65535.")
    if value == int(getattr(runtime, "PORT", 0) or 0):
        raise ValueError("Quella porta è occupata da NOKK.")
    if any(int(app.get("port") or 0) == value for app in state["apps"].values()):
        raise ValueError(f"La porta {value} è già usata da un'altra app registrata.")
    if _port_open(value):
        raise ValueError(f"La porta {value} è già occupata da un altro programma.")
    return value


def _quote(value):
    text = str(value)
    if os.name == "nt":
        return f'"{text}"' if any(ch.isspace() for ch in text) else text
    return shlex.quote(text)


def _venv_python():
    return (
        ".venv\\Scripts\\python.exe" if os.name == "nt" else ".venv/bin/python"
    )


def _env_for(port):
    env = os.environ.copy()
    env["PORT"] = str(port)
    env["HOST"] = "127.0.0.1"
    env["BROWSER"] = "none"
    env["GRADIO_SERVER_PORT"] = str(port)
    env["GRADIO_SERVER_NAME"] = "127.0.0.1"
    env.setdefault("PYTHONUNBUFFERED", "1")
    return env


def _launch(root, command, port, log_file):
    command = tool_text.strip_tags(command)
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("ab") as log:
        kwargs = {
            "cwd": str(root),
            "stdin": subprocess.DEVNULL,
            "stdout": log,
            "stderr": subprocess.STDOUT,
            "env": _env_for(port),
            "shell": True,
            "close_fds": True,
        }
        if os.name == "nt":
            kwargs["creationflags"] = (
                getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                | getattr(subprocess, "DETACHED_PROCESS", 0)
            )
        else:
            kwargs["start_new_session"] = True
        process = subprocess.Popen(command, **kwargs)
    return process.pid


def _stop_pid(pid, root=None):
    if not _pid_alive(pid):
        return False
    if root and not _pid_owns_folder(pid, root):
        return False
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/T", "/F"],
                capture_output=True, timeout=15, check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            pass
        return True
    try:
        os.killpg(pid, signal.SIGTERM)
    except OSError:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    deadline = time.time() + 5
    while time.time() < deadline and _pid_alive(pid):
        time.sleep(0.2)
    if _pid_alive(pid):
        try:
            os.killpg(pid, signal.SIGKILL)
        except OSError:
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
    return True


def _tail_log(log_file, limit=4000):
    if not log_file:
        return ""
    try:
        data = Path(log_file).read_bytes()
    except OSError:
        return ""
    text = data[-max(limit * 2, 4000):].decode("utf-8", errors="replace")
    return text[-limit:]


def probe(port, path="/", timeout=PROBE_TIMEOUT_SECONDS):
    """Chiama l'app su 127.0.0.1 e riporta stato, titolo e tempo."""
    opener = build_opener(ProxyHandler({}))
    request = Request(
        f"http://127.0.0.1:{int(port)}{path}",
        headers={"User-Agent": "NOKK-local-app-test"},
    )
    started = time.time()
    try:
        with opener.open(request, timeout=timeout) as response:
            status = response.status
            content_type = response.headers.get("Content-Type", "")
            raw = response.read(200_000)
    except HTTPError as error:
        status = error.code
        content_type = error.headers.get("Content-Type", "") if error.headers else ""
        raw = error.read(50_000)
        error.close()
    except (URLError, OSError, TimeoutError) as error:
        raise ValueError(f"L'app non risponde su 127.0.0.1:{port}: {error}") from None
    title = ""
    if "html" in content_type.lower():
        match = re.search(rb"<title[^>]*>(.*?)</title>", raw, re.IGNORECASE | re.DOTALL)
        if match:
            title = html.unescape(re.sub(
                r"\s+", " ", match.group(1).decode("utf-8", errors="replace")
            )).strip()[:160]
    return {
        "ok": 200 <= status < 500,
        "status": status,
        "content_type": content_type,
        "title": title,
        "elapsed_ms": int((time.time() - started) * 1000),
    }


def _test_safe(port):
    try:
        return probe(port)
    except ValueError as error:
        return {"ok": False, "error": str(error)}


def _wait_ready(pid, port, timeout):
    timeout = max(3, min(int(timeout or 30), 180))
    deadline = time.time() + timeout
    while time.time() < deadline:
        if pid and not _pid_alive(pid) and not _port_open(port):
            return None
        try:
            return probe(port, timeout=2)
        except ValueError:
            time.sleep(0.4)
    return None


# -- README e server MCP --------------------------------------------------

def _read_readme(root):
    root = Path(root)
    for name in README_NAMES:
        path = root / name
        if path.is_file():
            try:
                return path.read_text(encoding="utf-8", errors="replace")[:MAX_README_CHARS]
            except OSError:
                continue
    return ""


def _json_objects(text):
    decoder = json.JSONDecoder()
    objects = []
    index = 0
    attempts = 0
    while attempts < 80:
        index = text.find("{", index)
        if index < 0:
            break
        attempts += 1
        try:
            obj, end = decoder.raw_decode(text, index)
        except ValueError:
            index += 1
            continue
        if isinstance(obj, dict):
            objects.append(obj)
        index = end
    return objects


def _mcp_mapping(data):
    if not isinstance(data, dict):
        return {}
    for key in ("mcpServers", "mcp_servers"):
        mapping = data.get(key)
        if isinstance(mapping, dict):
            return mapping
    return {}


def _clean_mcp_candidate(name, spec):
    if not isinstance(spec, dict):
        return None
    command = spec.get("command")
    if not isinstance(command, str) or not command.strip():
        return None
    raw_args = spec.get("args", [])
    if isinstance(raw_args, str):
        try:
            raw_args = shlex.split(raw_args)
        except ValueError:
            raw_args = [raw_args]
    if not isinstance(raw_args, list):
        return None
    args = [str(item) for item in raw_args if isinstance(item, (str, int, float))][:32]
    raw_env = spec.get("env") or {}
    env = {}
    if isinstance(raw_env, dict):
        for key, value in raw_env.items():
            if isinstance(key, str) and isinstance(value, (str, int, float, bool)):
                env[key] = str(value)
    clean_name = re.sub(r"[^A-Za-z0-9_-]", "_", str(name or "").strip())[:32] or "mcp"
    try:
        from mcp_client import normalize_mcp_servers
        return normalize_mcp_servers([{
            "name": clean_name,
            "command": command.strip(),
            "args": args,
            "env": env,
            "enabled": True,
        }])[0]
    except Exception:
        return None


def _mcp_commands(text):
    results = []
    for raw_line in text.splitlines():
        line = raw_line.strip().strip("`").strip()
        if not line or len(line) > 400:
            continue
        if "mcp" not in line.lower():
            continue
        lowered = line.lower()
        if any(word in lowered for word in ("install", "add ", "inspector", "--help")):
            continue
        match = COMMAND_PATTERN.match(line)
        if not match:
            continue
        command_line = match.group(1)
        if any(ch in command_line for ch in "<>{}") or "..." in command_line:
            continue
        if re.search(r"(your[_-]|example\.com|path/to|/absolute/)", command_line, re.IGNORECASE):
            continue
        try:
            tokens = shlex.split(command_line)
        except ValueError:
            continue
        if not tokens:
            continue
        if tokens[0] == "pipx" and len(tokens) >= 2 and tokens[1] == "run":
            command, args = "pipx", tokens[1:]
        else:
            command, args = tokens[0], tokens[1:]
        package = next((token for token in args if not token.startswith("-")), "")
        if not package:
            continue
        base = re.split(r"[/@]", package.rstrip("/"))[-1] or "mcp"
        name = re.sub(r"[^A-Za-z0-9_-]", "_", base)[:32] or "mcp"
        entry = _clean_mcp_candidate(name, {"command": command, "args": args})
        if entry:
            results.append(entry)
    return results


def inspect_readme(text, root=None):
    """Titolo, riassunto e candidati MCP trovati nel README e nei file dell'app."""
    title = ""
    summary = ""
    if isinstance(text, str) and text.strip():
        cleaned = []
        for raw in text.splitlines():
            stripped = raw.strip()
            if stripped.startswith("#"):
                heading = stripped.lstrip("#").strip()
                if not title and len(heading) >= 2:
                    title = heading[:120]
                continue
            cleaned.append(raw)
        for paragraph in re.split(r"\n\s*\n", "\n".join(cleaned)):
            line = " ".join(paragraph.split())
            if not line or len(line) < 20:
                continue
            if line.startswith(("```", "![", "[![", "<", "|", "---", "===", "[!", "http")):
                continue
            if re.fullmatch(r"[=\-~^.\s]+", line):
                continue
            if line.lower().startswith(("table of contents", "license", "badge")):
                continue
            summary = line[:400]
            break
    candidates = []
    seen = set()

    def add(entry):
        if not isinstance(entry, dict):
            return
        key = (
            entry.get("command"),
            tuple(entry.get("args") or []),
            tuple(sorted((entry.get("env") or {}).items())),
        )
        if key in seen:
            return
        seen.add(key)
        candidates.append(entry)

    if isinstance(text, str) and text.strip():
        for obj in _json_objects(text):
            for name, spec in _mcp_mapping(obj).items():
                add(_clean_mcp_candidate(name, spec))
        for entry in _mcp_commands(text):
            add(entry)
    if root is not None:
        for filename in MCP_CONFIG_FILES:
            path = Path(root) / filename
            try:
                data = json.loads(path.read_text(encoding="utf-8")[:MAX_README_CHARS])
            except (OSError, ValueError, UnicodeDecodeError):
                continue
            for name, spec in _mcp_mapping(data).items():
                add(_clean_mcp_candidate(name, spec))
    return {
        "title": title,
        "summary": summary,
        "mcp_candidates": candidates[:MAX_MCP_CANDIDATES],
    }


# -- rilevamento avvio e installazione ------------------------------------

def _compose_file(root):
    root = Path(root)
    for name in COMPOSE_FILES:
        if (root / name).is_file():
            return root / name
    return None


def _compose_ports(text):
    """Porte pubblicate sull'host trovate in un file Docker Compose."""
    ports = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("published:"):
            value = line.split(":", 1)[1].strip().strip("\"'")
            match = re.search(r"(\d{1,5})", value)
            if match:
                ports.append(int(match.group(1)))
            continue
        if not line.startswith("-"):
            continue
        value = line[1:].strip().strip("\"'")
        match = re.fullmatch(
            r"(?:\[[^\]]+\]:|[\d.]+:)?"
            r"(?:\$\{[^}]*:-(\d{1,5})\}|(\d{1,5}))"
            r":(\d{1,5})(?:/(?:tcp|udp))?",
            value,
        )
        if match:
            host = match.group(1) or match.group(2)
            ports.append(int(host))
            continue
        match = re.fullmatch(r"\d{1,5}:\d{1,5}(?:/(?:tcp|udp))?", value)
        if match:
            ports.append(int(value.split(":", 1)[0]))
    return ports


def _compose_port(root):
    """Prima porta host valida del file compose, oppure None."""
    path = _compose_file(root)
    if path is None:
        return None
    try:
        text = path.read_text(encoding="utf-8", errors="replace")[:20000]
    except OSError:
        return None
    for port in _compose_ports(text):
        if 1024 <= port <= 65535:
            return port
    return None


def _detect_run(root, port):
    """Sceglie i comandi di installazione e avvio per un'app scaricata."""
    root = Path(root)
    compose = _compose_file(root)
    if compose is not None:
        return [], "docker compose up", f"Docker Compose: {compose.name}"
    package_path = root / "package.json"
    if package_path.is_file():
        try:
            data = json.loads(package_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise ValueError(f"package.json non valido: {error}") from None
        data = data if isinstance(data, dict) else {}
        scripts = data.get("scripts") if isinstance(data.get("scripts"), dict) else {}
        manager = "npm"
        if (root / "pnpm-lock.yaml").is_file():
            manager = "pnpm"
        elif (root / "yarn.lock").is_file():
            manager = "yarn"
        elif (root / "bun.lockb").is_file() or (root / "bun.lock").is_file():
            manager = "bun"
        setup = [f"{manager} install"]
        script = next(
            (
                name for name in ("start", "dev", "preview", "serve")
                if isinstance(scripts.get(name), str)
            ),
            None,
        )
        if script is None:
            main_file = data.get("main") if isinstance(data.get("main"), str) else ""
            if main_file and (root / main_file).is_file():
                return setup, f"node {_quote(main_file)}", f"node {main_file}"
            raise ValueError(
                "package.json non ha uno script start, dev o preview: "
                "passa start_command con il comando giusto."
            )
        script_command = scripts.get(script) or ""
        dependencies = {}
        for key in (
            "dependencies", "devDependencies", "optionalDependencies",
            "peerDependencies",
        ):
            if isinstance(data.get(key), dict):
                dependencies.update(data[key])
        vite_config = any(
            (root / filename).is_file()
            for filename in (
                "vite.config.js", "vite.config.ts", "vite.config.mjs",
                "vite.config.cjs", "vite.config.mts", "vite.config.cts",
            )
        )
        runs_vite = bool(re.search(
            r"(^|[^a-z0-9_-])vite([^a-z0-9_-]|$)", script_command.lower(),
        ))
        uses_vite = "vite" in dependencies or vite_config
        command = f"{manager} run {script}"
        if runs_vite or (script in ("dev", "preview") and uses_vite):
            extra = f"--host 127.0.0.1 --port {port}"
            command += f" -- {extra}" if manager == "npm" else f" {extra}"
        return setup, command, f"package.json: {script}"

    entry = next(
        (
            name for name in ("app.py", "main.py", "server.py", "run.py", "bot.py", "manage.py")
            if (root / name).is_file()
        ),
        None,
    )
    requirements = root / "requirements.txt"
    pyproject = root / "pyproject.toml"
    if entry:
        source = ""
        try:
            source = (root / entry).read_text(encoding="utf-8", errors="replace")[:20000]
        except OSError:
            source = ""
        python = _quote(_venv_python())
        setup = [f"{_quote(sys.executable)} -m venv .venv"]
        if requirements.is_file():
            setup.append(f"{python} -m pip install -r requirements.txt")
        elif pyproject.is_file():
            setup.append(f"{python} -m pip install .")
        if re.search(r"^\s*(?:import\s+streamlit|from\s+streamlit)", source, re.MULTILINE):
            setup.append(f"{python} -m pip install streamlit")
            return (
                setup,
                f"{python} -m streamlit run {entry} --server.address 127.0.0.1 "
                f"--server.port {port} --server.headless true",
                f"Streamlit: {entry}",
            )
        fastapi = re.search(
            r"^\s*(?:from\s+fastapi\b|import\s+fastapi\b)|\bFastAPI\s*\(",
            source, re.MULTILINE,
        )
        if fastapi:
            app_var = re.search(
                r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*FastAPI\s*\(",
                source, re.MULTILINE,
            )
            app_name = app_var.group(1) if app_var else "app"
            declared = ""
            for manifest in (requirements, pyproject):
                if manifest.is_file():
                    try:
                        declared = manifest.read_text(
                            encoding="utf-8", errors="replace"
                        ).lower()
                    except OSError:
                        declared = ""
                    break
            missing = [
                package for package in ("fastapi", "uvicorn")
                if not re.search(rf"\b{package}\b", declared)
            ]
            if missing:
                setup.append(f"{python} -m pip install {' '.join(missing)}")
            module = Path(entry).stem
            return (
                setup,
                f"{python} -m uvicorn {module}:{app_name} --host 127.0.0.1 "
                f"--port {port}",
                f"FastAPI/uvicorn: {entry}",
            )
        if entry == "manage.py":
            return (
                setup,
                f"{python} manage.py runserver 127.0.0.1:{port} --noreload",
                "Django: manage.py",
            )
        return setup, f"{python} {entry}", f"Python: {entry}"

    if (root / "go.mod").is_file():
        return ["go mod download"], "go run .", "Go: go.mod"
    if (root / "index.html").is_file():
        return (
            [],
            f"{_quote(sys.executable)} -m http.server {port} --bind 127.0.0.1",
            "sito statico: index.html",
        )
    raise ValueError(
        "Non riconosco come avviare questa app (niente package.json, Python, Go o index.html). "
        "Passa start_command con il comando giusto."
    )


def _run_setup(command, root):
    command = tool_text.strip_tags(command)
    try:
        completed = subprocess.run(
            command, cwd=str(root), shell=True, capture_output=True, text=True,
            timeout=SETUP_TIMEOUT_SECONDS, env=os.environ.copy(),
            encoding="utf-8", errors="replace",
        )
    except FileNotFoundError as error:
        raise ValueError(f"Comando non trovato: {error}") from None
    except subprocess.TimeoutExpired:
        raise ValueError(
            f"Il comando di installazione ha impiegato troppo tempo: {command[:120]}"
        ) from None
    except OSError as error:
        raise ValueError(f"Comando di installazione non eseguito: {error}") from None
    if completed.returncode != 0:
        output = ((completed.stderr or "") + "\n" + (completed.stdout or "")).strip()
        detail = output[-600:] if output else "nessun output"
        raise ValueError(
            f"Installazione non riuscita (exit {completed.returncode}): {detail}"
        )


def _clone(url, destination):
    try:
        completed = subprocess.run(
            ["git", "clone", "--depth", "1", "--quiet", url, str(destination)],
            capture_output=True, text=True, timeout=CLONE_TIMEOUT_SECONDS,
            check=False,
        )
    except FileNotFoundError:
        raise ValueError("Git non è installato: impossibile scaricare l'app.") from None
    except subprocess.TimeoutExpired:
        raise ValueError("Il download dell'app ha impiegato troppo tempo.") from None
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()[-300:]
        raise ValueError(f"Download non riuscito: {detail or 'errore di git'}")


def _coerce_int(value):
    """Intero anche se il modello lo scrive come testo o con tag."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if not isinstance(value, str):
        return None
    text = re.sub(r"<[^>]*>", " ", value).strip().strip("\"'`")
    match = re.search(r"\d+", text)
    if not match:
        return None
    try:
        return int(match.group(0))
    except ValueError:
        return None


def _wait_seconds(value, default=30):
    if value is None:
        return default
    number = _coerce_int(value)
    if number is None:
        return default
    return max(3, min(180, number))


def _require_app(state, name):
    app = state["apps"].get(name)
    if app is None:
        raise ValueError(f"App locale non trovata: {name}. Usa action=list per vederle.")
    return app


def _public_app(runtime, app, test=None):
    port = int(app["port"])
    running = _pid_alive(app.get("pid")) or _port_open(port)
    result = {
        "name": app.get("name", ""),
        "port": port,
        "status": "running" if running else "stopped",
        "local_url": f"http://127.0.0.1:{port}/",
        "source": app.get("source", ""),
        "run_command": app.get("command", ""),
        "readme_title": app.get("readme_title", ""),
        "readme_summary": app.get("readme_summary", ""),
        "mcp_candidates": [
            {
                "name": item.get("name", ""),
                "command": item.get("command", ""),
                "args": list(item.get("args") or []),
            }
            for item in app.get("mcp_candidates") or []
        ],
    }
    result.update(build_urls(runtime, port, app))
    if test is not None:
        result["test"] = test
    return result


def install_app(runtime, arguments):
    kind, location, default_name = normalize_source(arguments.get("source"))
    name = _app_name(arguments.get("name") or default_name)
    state = load_state(runtime)
    if name in state["apps"]:
        raise ValueError(
            f"L'app {name} è già installata. Usa action=list, action=restart o action=remove."
        )
    apps_root = _apps_root(runtime)
    root = apps_root / name
    if root.exists():
        raise ValueError(
            f"La cartella {root.name} esiste già: scegli un altro nome o rimuovila."
        )
    start_command = arguments.get("start_command")
    if start_command is not None and (
        not isinstance(start_command, str) or len(start_command.strip()) > 1000
    ):
        raise ValueError("start_command non valido.")
    apps_root.mkdir(parents=True, exist_ok=True)
    try:
        if kind == "local":
            shutil.copytree(
                location, root, symlinks=True,
                ignore=shutil.ignore_patterns(*APP_SKIP_COPY),
            )
        else:
            _clone(location, root)
        info = inspect_readme(_read_readme(root), root)
        wait_seconds = _wait_seconds(
            arguments.get("wait"), default=120 if _compose_file(root) else 30
        )
        port_value = arguments.get("port")
        if port_value is None and not (
            isinstance(start_command, str) and start_command.strip()
        ):
            port_value = _compose_port(root)
        port = _resolve_port(runtime, state, port_value)
        if isinstance(start_command, str) and start_command.strip():
            setup, command, hint = [], start_command.strip(), "comando indicato dall'utente"
        else:
            setup, command, hint = _detect_run(root, port)
        for setup_command in setup:
            _run_setup(setup_command, root)
        log_file = root / ".nokk.log"
        log_file.write_text("", encoding="utf-8")
        pid = _launch(root, command, port, log_file)
        test = _wait_ready(pid, port, wait_seconds)
        if test is None:
            tail = _tail_log(log_file, 800)
            _stop_pid(pid, root)
            raise ValueError(
                f"L'app è stata avviata ma non risponde su 127.0.0.1:{port} "
                f"entro {wait_seconds}s. Log: {tail or 'vuoto'}. "
                "Riprova con start_command più preciso o wait più alto."
            )
    except Exception:
        shutil.rmtree(root, ignore_errors=True)
        raise
    app = {
        "name": name,
        "source": arguments.get("source") if isinstance(arguments.get("source"), str) else "",
        "root": str(root),
        "port": port,
        "command": command,
        "setup_commands": setup,
        "pid": pid,
        "log_file": str(log_file),
        "installed_at": int(time.time()),
        "token": secrets.token_urlsafe(16),
        "readme_title": info["title"],
        "readme_summary": info["summary"],
        "mcp_candidates": info["mcp_candidates"],
        "run_hint": hint,
    }
    state["apps"][name] = app
    save_state(runtime, state)
    result = _public_app(runtime, app, test=test)
    result["installed"] = True
    result["run_hint"] = hint
    return result


def register_existing(runtime, arguments):
    port = _coerce_int(arguments.get("port"))
    if port is None or not 1024 <= port <= 65535:
        raise ValueError("Indica una porta tra 1024 e 65535.")
    if port == int(getattr(runtime, "PORT", 0) or 0):
        raise ValueError("Quella porta è occupata da NOKK.")
    state = load_state(runtime)
    existing = next(
        (app for app in state["apps"].values() if int(app.get("port") or 0) == port),
        None,
    )
    if existing is None:
        name = _app_name(arguments.get("name") or f"porta-{port}")
        if name in state["apps"]:
            raise ValueError(f"Esiste già un'app chiamata {name}.")
        existing = {
            "name": name,
            "source": "",
            "root": "",
            "port": port,
            "command": "",
            "setup_commands": [],
            "pid": None,
            "log_file": "",
            "installed_at": int(time.time()),
            "token": secrets.token_urlsafe(16),
            "readme_title": "",
            "readme_summary": "",
            "mcp_candidates": [],
            "run_hint": "",
        }
        state["apps"][name] = existing
        save_state(runtime, state)
    result = _public_app(runtime, existing, test=_test_safe(port))
    return result


def start_app(runtime, arguments):
    state = load_state(runtime)
    name = _app_name(arguments.get("name"))
    app = _require_app(state, name)
    port = int(app["port"])
    if _pid_alive(app.get("pid")) or _port_open(port):
        return _public_app(runtime, app, test=_test_safe(port))
    command = app.get("command") or ""
    if not command.strip():
        raise ValueError(
            f"L'app {name} non è stata installata da NOKK: avviala tu, "
            "poi usa action=test o action=register."
        )
    root = Path(app.get("root") or "")
    if not root.is_dir():
        raise ValueError(f"La cartella dell'app {name} non esiste più: reinstalla l'app.")
    log_file = Path(app.get("log_file") or (root / ".nokk.log"))
    pid = _launch(root, command, port, log_file)
    app["pid"] = pid
    wait_seconds = _wait_seconds(arguments.get("wait"))
    test = _wait_ready(pid, port, wait_seconds)
    if test is None:
        tail = _tail_log(log_file, 800)
        _stop_pid(pid, root)
        app["pid"] = None
        save_state(runtime, state)
        raise ValueError(
            f"L'app {name} non risponde su 127.0.0.1:{port}. Log: {tail or 'vuoto'}"
        )
    save_state(runtime, state)
    return _public_app(runtime, app, test=test)


def stop_app(runtime, arguments):
    state = load_state(runtime)
    name = _app_name(arguments.get("name"))
    app = _require_app(state, name)
    pid = app.get("pid")
    stopped = _stop_pid(pid, app.get("root") or None) if pid else False
    app["pid"] = None
    save_state(runtime, state)
    return {
        "ok": True,
        "name": name,
        "stopped": stopped,
        "port_reachable": _port_open(int(app["port"])),
    }


def remove_app(runtime, arguments):
    state = load_state(runtime)
    name = _app_name(arguments.get("name"))
    app = _require_app(state, name)
    pid = app.get("pid")
    if pid:
        _stop_pid(pid, app.get("root") or None)
    root = app.get("root") or ""
    removed_folder = False
    if root:
        folder = Path(root).resolve()
        try:
            managed = folder.is_relative_to(_apps_root(runtime).resolve())
        except OSError:
            managed = False
        if managed and folder.is_dir():
            shutil.rmtree(folder, ignore_errors=True)
            removed_folder = True
    state["apps"].pop(name, None)
    save_state(runtime, state)
    return {"ok": True, "name": name, "removed_folder": removed_folder}


def list_apps(runtime):
    state = load_state(runtime)
    return {
        "public_base": public_base(runtime),
        "apps": [
            _public_app(runtime, app) for app in state["apps"].values()
        ],
    }


def start_all(runtime):
    """Avvia all'avvio di NOKK le app locali installate e ferme."""
    empty = {"version": 1, "apps": {}}
    try:
        state = load_state(runtime)
    except Exception:
        return empty
    changed = False
    for app in state["apps"].values():
        try:
            port = int(app.get("port") or 0)
            if not 1024 <= port <= 65535:
                continue
            if _pid_alive(app.get("pid")) or _port_open(port):
                continue
            command = app.get("command") or ""
            root = Path(app.get("root") or "")
            if not command.strip() or not root.is_dir():
                continue
            log_file = Path(app.get("log_file") or (root / ".nokk.log"))
            app["pid"] = _launch(root, command, port, log_file)
            changed = True
        except Exception:
            continue
    if changed:
        try:
            save_state(runtime, state)
        except Exception:
            pass
    return state


def test_app(runtime, arguments):
    state = load_state(runtime)
    name_arg = arguments.get("name")
    if name_arg:
        name = _app_name(name_arg)
        app = _require_app(state, name)
        port = int(app["port"])
        result = _public_app(runtime, app, test=_test_safe(port))
        result["ok"] = bool(result["test"].get("ok"))
        return result
    port = _coerce_int(arguments.get("port"))
    if port is None or not 1024 <= port <= 65535:
        raise ValueError("Indica il nome di un'app o una porta tra 1024 e 65535.")
    result = {
        "port": port,
        "local_url": f"http://127.0.0.1:{port}/",
        "test": _test_safe(port),
    }
    result.update(build_urls(runtime, port, None))
    result["ok"] = bool(result["test"].get("ok"))
    return result


def logs_app(runtime, arguments):
    state = load_state(runtime)
    name = _app_name(arguments.get("name"))
    app = _require_app(state, name)
    return {"name": name, "log": _tail_log(app.get("log_file") or "")}


def readme_app(runtime, arguments):
    state = load_state(runtime)
    name = _app_name(arguments.get("name"))
    app = _require_app(state, name)
    root = app.get("root") or ""
    if not root or not Path(root).is_dir():
        raise ValueError(f"La cartella dell'app {name} non è disponibile.")
    text = _read_readme(Path(root))
    info = inspect_readme(text, Path(root))
    if info["mcp_candidates"]:
        app["mcp_candidates"] = info["mcp_candidates"]
        if info["title"]:
            app["readme_title"] = info["title"]
        if info["summary"]:
            app["readme_summary"] = info["summary"]
        save_state(runtime, state)
    return {
        "name": name,
        "title": info["title"] or app.get("readme_title", ""),
        "summary": info["summary"] or app.get("readme_summary", ""),
        "readme_excerpt": text[:4000],
        "mcp_candidates": info["mcp_candidates"],
    }


def discover_app_mcp(runtime, arguments):
    data = readme_app(runtime, arguments)
    return {
        "name": data["name"],
        "title": data["title"],
        "summary": data["summary"],
        "mcp_candidates": data["mcp_candidates"],
    }


def add_mcp_server(runtime, arguments):
    server_name = arguments.get("server_name")
    command = arguments.get("command")
    if isinstance(command, str) and command.strip():
        raw_args = arguments.get("args")
        if isinstance(raw_args, str):
            try:
                raw_args = shlex.split(raw_args)
            except ValueError:
                raise ValueError("Argomenti del server MCP non validi.") from None
        if raw_args is None:
            raw_args = []
        if not isinstance(raw_args, list):
            raise ValueError("args deve essere una lista di stringhe.")
        raw_env = arguments.get("env")
        env = {}
        if isinstance(raw_env, dict):
            env = {str(key): str(value) for key, value in raw_env.items()}
        payload = {
            "name": server_name or re.sub(
                r"[^A-Za-z0-9_-]", "_", str(arguments.get("name") or "mcp")
            )[:32],
            "command": command.strip(),
            "args": [str(item) for item in raw_args][:32],
            "env": env,
            "enabled": True,
        }
    else:
        name = _app_name(arguments.get("name"))
        candidates = discover_app_mcp(runtime, {"name": name})["mcp_candidates"]
        if not candidates:
            raise ValueError(
                "Nel README di questa app non ho trovato server MCP: indica "
                "command, args ed env (ed eventualmente server_name)."
            )
        matches = [
            item for item in candidates
            if not server_name or item.get("name") == server_name
        ]
        if not matches:
            raise ValueError(
                "Server MCP non trovato tra i candidati: "
                + ", ".join(item.get("name", "") for item in candidates)
            )
        if len(matches) > 1 and not server_name:
            raise ValueError(
                "Ci sono più candidati MCP ("
                + ", ".join(item.get("name", "") for item in matches)
                + "): indica server_name."
            )
        payload = dict(matches[0])
        payload["env"] = dict(payload.get("env") or {})
    from mcp_client import McpError, McpServer, normalize_mcp_servers
    try:
        entry = normalize_mcp_servers([payload])[0]
    except ValueError as error:
        raise ValueError(f"Server MCP non valido: {error}") from None
    with runtime.config_lock:
        current = [dict(server) for server in (runtime.config.get("mcp_servers") or [])]
        if any(server["name"] == entry["name"] for server in current):
            raise ValueError(f"Esiste già un server MCP chiamato {entry['name']}.")
        current.append(entry)
        merged = dict(runtime.config)
        merged["mcp_servers"] = current
        defaults = runtime.default_config() if callable(getattr(runtime, "default_config", None)) else None
        if defaults:
            merged = {key: merged.get(key, value) for key, value in defaults.items()}
        runtime.save_config_file(merged)
        runtime.config["mcp_servers"] = current
    test = {"ok": False, "tools": [], "error": ""}
    server = McpServer(entry)
    try:
        server.start()
        test["tools"] = [item["name"] for item in server.list_tools()]
        test["ok"] = True
    except (McpError, OSError, ValueError) as error:
        test["error"] = str(error)
    finally:
        server.close()
    return {
        "ok": bool(test["ok"]),
        "server": {
            "name": entry["name"],
            "command": entry["command"],
            "args": list(entry.get("args") or []),
            "enabled": True,
        },
        "test": test,
        "message": (
            "Server MCP aggiunto e verificato."
            if test["ok"]
            else "Server MCP aggiunto, ma il test non è riuscito."
        ),
    }


def _normalize_action(value):
    """Azione valida anche con tag o righe aggiunti dal modello."""
    if not isinstance(value, str):
        return None
    text = value.strip().lower()
    if text in APP_ACTIONS or text == "status":
        return text
    text = re.sub(r"<[^>]*>", " ", text)
    for token in reversed(text.split()):
        token = re.sub(r"[^a-z_]", "", token)
        if token in APP_ACTIONS or token == "status":
            return token
    return None


def _can_manage_apps(runtime):
    """install, remove, stop e mcp_add: solo admin o permesso Strumenti."""
    import personal_data
    auth = getattr(runtime, "AUTH", None)
    if auth is None or not getattr(auth, "enabled", False):
        return True
    username = personal_data.current_user()
    if not username or username == (getattr(auth, "username", "") or ""):
        return True
    checker = getattr(auth, "permissions_for", None)
    if not callable(checker):
        return False
    try:
        return "tools" in (checker(username) or ())
    except Exception:
        return False


def run_action(runtime, arguments, user_text=None):
    if not isinstance(arguments, dict):
        raise ValueError("Argomenti delle app locali non validi.")
    arguments = tool_text.clean_args(arguments)
    action = _normalize_action(arguments.get("action"))
    if action in MANAGE_ACTIONS and not _can_manage_apps(runtime):
        raise ValueError(
            "Permesso mancante: install, remove, stop e mcp_add sono riservati "
            "all'amministratore o agli utenti con il permesso Strumenti."
        )
    if action in ("list", "status"):
        return list_apps(runtime)
    if action == "install":
        return install_app(runtime, arguments)
    if action == "register":
        return register_existing(runtime, arguments)
    if action == "start":
        return start_app(runtime, arguments)
    if action == "stop":
        return stop_app(runtime, arguments)
    if action == "restart":
        stop_app(runtime, arguments)
        return start_app(runtime, arguments)
    if action == "remove":
        return remove_app(runtime, arguments)
    if action == "logs":
        return logs_app(runtime, arguments)
    if action == "test":
        return test_app(runtime, arguments)
    if action == "readme":
        return readme_app(runtime, arguments)
    if action == "mcp_discover":
        return discover_app_mcp(runtime, arguments)
    if action == "mcp_add":
        return add_mcp_server(runtime, arguments)
    raise ValueError(
        "Azione delle app locali non valida: usa list, install, register, start, "
        "stop, restart, remove, logs, test, readme, mcp_discover o mcp_add."
    )


# -- proxy HTTP -----------------------------------------------------------

def _proxy_error(handler, status, message):
    try:
        handler._send_json(status, {"error": message})
    except Exception:
        try:
            body = message.encode("utf-8", errors="replace")
            handler.send_response(status)
            handler.send_header("Content-Type", "text/plain; charset=utf-8")
            handler.send_header("Content-Length", str(len(body)))
            handler.end_headers()
            if getattr(handler, "command", "GET") != "HEAD":
                handler.wfile.write(body)
        except Exception:
            pass


def _send_unauthorized(handler):
    body = (
        "<!doctype html><meta charset='utf-8'><title>Accesso richiesto</title>"
        "<h1>Accesso richiesto</h1><p>Apri questa app dal link fornito da NOKK "
        "(contiene il token di accesso).</p>"
    ).encode("utf-8")
    handler.send_response(401)
    handler.send_header("Content-Type", "text/html; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    if getattr(handler, "command", "GET") != "HEAD":
        handler.wfile.write(body)


def _send_listing(handler, runtime):
    state = load_state(runtime)
    base = public_base(runtime)
    rows = []
    for app in state["apps"].values():
        port = int(app["port"])
        running = _pid_alive(app.get("pid")) or _port_open(port)
        label = html.escape(app.get("name", ""))
        title = html.escape(app.get("readme_title", "") or app.get("name", ""))
        href = html.escape(f"/proxy/{port}/")
        host = build_urls(runtime, port, app).get("host_base_url", "")
        extra = (
            f' <span class="muted">· {html.escape(host)}</span>' if host else ""
        )
        state_label = "in esecuzione" if running else "ferma"
        rows.append(
            f"<li><a href=\"{href}\">{label}</a> — {title} "
            f"<span class=\"muted\">(porta {port}, {state_label})</span>{extra}</li>"
        )
    if not rows:
        rows.append(
            "<li>Nessuna app registrata. Chiedi a NOKK in chat di installarne una, "
            "oppure apri <code>/proxy/&lt;porta&gt;/</code>.</li>"
        )
    note = (
        f"<p class='muted'>Indirizzo pubblico: <code>{html.escape(base)}</code></p>"
        if base
        else "<p class='muted'>Imposta l'indirizzo pubblico nelle impostazioni per usare il tunnel.</p>"
    )
    body = (
        "<!doctype html><html lang='it'><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>App locali · NOKK</title>"
        "<style>body{font-family:system-ui,sans-serif;max-width:760px;margin:2rem auto;"
        "padding:0 1rem;line-height:1.5}li{margin:.5rem 0}.muted{color:#666}"
        "code{background:#f2f2f2;padding:0 .25rem;border-radius:4px}</style>"
        "<h1>App locali</h1>"
        "<p>App su localhost raggiungibili attraverso NOKK. Il proxy inoltra solo "
        "verso 127.0.0.1.</p>"
        f"{note}<ul>{''.join(rows)}</ul></html>"
    ).encode("utf-8")
    handler.send_response(200)
    handler.send_header("Content-Type", "text/html; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("X-Content-Type-Options", "nosniff")
    handler.send_header(
        "Content-Security-Policy",
        "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; "
        "frame-ancestors 'none'",
    )
    handler.end_headers()
    if getattr(handler, "command", "GET") != "HEAD":
        handler.wfile.write(body)


def _cookie_value(header, name):
    for part in str(header or "").split(";"):
        key, _, value = part.strip().partition("=")
        if key == name:
            return value.strip()
    return ""


def _host_route(runtime, host):
    """(True, app) se l'host è un sottodominio del dominio pubblico."""
    base = public_base(runtime)
    if not base or not host:
        return None
    host = str(host).strip().lower().rstrip(".")
    base_host = (urlsplit(base).hostname or "").lower().rstrip(".")
    if not base_host or host in (base_host, "www." + base_host) or not host.endswith("." + base_host):
        return None
    label = host[: -(len(base_host) + 1)]
    if not label or "." in label:
        return None
    state = load_state(runtime)
    if label in state["apps"]:
        return True, state["apps"][label]
    try:
        clean = _app_name(label)
    except ValueError:
        clean = ""
    if clean and clean in state["apps"]:
        return True, state["apps"][clean]
    match = re.fullmatch(r"(?:porta-)?(\d+)", label)
    if match:
        port = int(match.group(1))
        for app in state["apps"].values():
            if int(app.get("port") or 0) == port:
                return True, app
    return True, None


_HTML_ATTR = re.compile(
    r"(\b(?:src|href|action|poster|data-src)\s*=\s*)([\"'])(/(?!/)[^\"']*)",
    re.IGNORECASE,
)
_HTML_CSS_URL = re.compile(r"(url\(\s*[\"']?)(/(?!/)[^\"')]*)", re.IGNORECASE)


PROXY_SCRIPT_NAME = "__nokk_proxy.js"
PROXY_SCRIPT = r'''
(function () {
  var PREFIX = __PREFIX__;
  var PORT = __PORT__;
  var BASE = PREFIX.replace(/\/$/, "") + "/";
  var UPSTREAM = ["localhost:" + PORT, "127.0.0.1:" + PORT];
  function fix(value) {
    if (value === null || value === undefined) return value;
    var url = String(value);
    if (!url || /^(data|blob|javascript|mailto|tel):/i.test(url)) return value;
    if (url.charAt(0) === "/" && url.charAt(1) !== "/") {
      if (url === PREFIX || url.indexOf(BASE) === 0) return value;
      return BASE + url.slice(1);
    }
    if (url.indexOf("//") === 0) url = location.protocol + url;
    var parsed;
    try {
      parsed = new URL(url, document.baseURI || location.href);
    } catch (error) {
      return value;
    }
    var sameHost = parsed.host === location.host;
    if (!sameHost && UPSTREAM.indexOf(parsed.host) < 0) return value;
    if (parsed.pathname === PREFIX || parsed.pathname.indexOf(BASE) === 0) {
      if (sameHost) return value;
    }
    var path = parsed.pathname.replace(/^\/+/, "");
    if (parsed.pathname.indexOf(BASE) === 0) {
      path = parsed.pathname.slice(BASE.length);
    }
    return location.origin + BASE + path + parsed.search + parsed.hash;
  }
  var nativeFetch = window.fetch;
  if (nativeFetch) {
    window.fetch = function (input, init) {
      if (typeof input === "string") {
        input = fix(input);
      } else if (window.Request && input instanceof Request) {
        var fixed = fix(input.url);
        if (fixed !== input.url) input = new Request(fixed, input);
      } else if (input && input.url) {
        input = fix(input.url);
      }
      return nativeFetch.call(this, input, init);
    };
  }
  var nativeOpen = XMLHttpRequest.prototype.open;
  XMLHttpRequest.prototype.open = function () {
    var args = Array.prototype.slice.call(arguments);
    if (args.length > 1) args[1] = fix(args[1]);
    return nativeOpen.apply(this, args);
  };
  if (window.EventSource) {
    var NativeEventSource = window.EventSource;
    window.EventSource = function (url, config) {
      return new NativeEventSource(fix(url), config);
    };
    window.EventSource.prototype = NativeEventSource.prototype;
  }
  if (window.WebSocket) {
    var NativeWebSocket = window.WebSocket;
    window.WebSocket = function (url, protocols) {
      return new NativeWebSocket(fix(url), protocols);
    };
    window.WebSocket.prototype = NativeWebSocket.prototype;
    window.WebSocket.CONNECTING = NativeWebSocket.CONNECTING;
    window.WebSocket.OPEN = NativeWebSocket.OPEN;
    window.WebSocket.CLOSING = NativeWebSocket.CLOSING;
    window.WebSocket.CLOSED = NativeWebSocket.CLOSED;
  }
  if (navigator.sendBeacon) {
    var nativeBeacon = navigator.sendBeacon.bind(navigator);
    navigator.sendBeacon = function (url, data) {
      return nativeBeacon(fix(url), data);
    };
  }
  ["pushState", "replaceState"].forEach(function (name) {
    var nativeHistory = history[name];
    history[name] = function (state, title, url) {
      if (url !== null && url !== undefined) url = fix(url);
      return nativeHistory.call(this, state, title, url);
    };
  });
})();
'''


def _proxy_script(prefix, port):
    return (
        PROXY_SCRIPT.replace("__PREFIX__", json.dumps(prefix))
        .replace("__PORT__", json.dumps(str(int(port))))
    )


def _rewrite_js(data, prefix):
    """Riscrive solo import dinamici e new URL in JS."""
    base = prefix.rstrip("/") + "/"
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    proxy_prefix = PROXY_PATH_PREFIX.lstrip("/").rstrip("/") + "/"

    def _rewrite_import(match):
        quote = match.group(1)
        path = match.group(2).lstrip("/")
        if path.startswith(proxy_prefix) or not (
            path.startswith("assets/") or path.startswith("static/")
        ):
            return match.group(0)
        return 'import(' + quote + base + path + quote

    text = re.sub(
        r'import\(\s*(["\'`])/(?!/)([^"\'`]*)\1',
        _rewrite_import, text,
    )

    def _rewrite_url(match):
        quote = match.group(1)
        path = match.group(2).lstrip("/")
        if path.startswith(proxy_prefix) or not (
            path.startswith("assets/") or path.startswith("static/")
        ):
            return match.group(0)
        return 'new URL(' + quote + base + path + quote

    text = re.sub(
        r'new URL\(\s*(["\'`])/(?!/)([^"\'`]*)\1',
        _rewrite_url, text,
    )
    # n8n usa window.BASE_PATH per costruire URL: punta al proxy.
    text = re.sub(
        r"window\.BASE_PATH\s*=\s*['\"]/?['\"]",
        "window.BASE_PATH = '" + base + "'", text,
    )
    return text.encode("utf-8")


def _rewrite_html(data, prefix, port=0):
    """Riscrive i link assoluti della pagina sotto il prefisso del proxy."""
    base = prefix.rstrip("/") + "/"
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return data

    def fix_attr(match):
        value = match.group(3)
        if value.startswith(PROXY_PATH_PREFIX):
            return match.group(0)
        return f"{match.group(1)}{match.group(2)}{base}{value.lstrip('/')}"

    def fix_css(match):
        value = match.group(2)
        if value.startswith(PROXY_PATH_PREFIX):
            return match.group(0)
        return f"{match.group(1)}{base}{value.lstrip('/')}"

    text = _HTML_ATTR.sub(fix_attr, text)
    text = _HTML_CSS_URL.sub(fix_css, text)
    base_tag = f'<base href="{html.escape(base)}">'
    script_tag = (
        f'<script src="{html.escape(base)}{PROXY_SCRIPT_NAME}"></script>'
    )
    head = re.search(r"<head\b[^>]*>", text, re.IGNORECASE)
    if head is None:
        text = base_tag + script_tag + text
    elif "<base" not in text[:head.end() + 400].lower():
        text = (
            text[:head.end()] + base_tag + script_tag + text[head.end():]
        )
    elif PROXY_SCRIPT_NAME not in text:
        text = text[:head.end()] + script_tag + text[head.end():]
    return text.encode("utf-8")


def _forward_websocket(handler, runtime, method, port, upstream_path):
    """Inoltra una connessione WebSocket (upgrade) verso l'app locale."""
    original_origin = handler.headers.get("Origin")
    header_items = []
    for key, value in handler.headers.items():
        lowered = key.lower()
        if lowered == "host":
            continue
        if lowered in HOP_BY_HOP_HEADERS:
            if lowered in ("connection", "upgrade"):
                header_items.append((key, value))
            continue
        if lowered in ("x-forwarded-host",):
            continue
        header_items.append((key, value))
    header_items.append(("Host", f"127.0.0.1:{int(port)}"))
    if original_origin:
        header_items = [
            (key, value) for key, value in header_items
            if key.lower() != "origin"
        ]
        header_items.append(("Origin", f"http://localhost:{int(port)}"))
    request_bytes = (f"{method} {upstream_path} HTTP/1.1\r\n").encode("ascii")
    for key, value in header_items:
        request_bytes += f"{key}: {value}\r\n".encode("latin-1", errors="replace")
    request_bytes += b"\r\n"
    try:
        upstream = socket.create_connection(
            ("127.0.0.1", int(port)), timeout=10,
        )
    except (OSError, socket.error) as error:
        _proxy_error(
            handler, 502,
            f"L'app su 127.0.0.1:{port} non risponde: {error}",
        )
        return True
    handler.close_connection = True
    try:
        upstream.sendall(request_bytes)
        buffer = b""
        while b"\r\n\r\n" not in buffer:
            chunk = upstream.recv(4096)
            if not chunk:
                break
            buffer += chunk
        if b"\r\n\r\n" not in buffer:
            _proxy_error(handler, 502, "Risposta non valida dall'app.")
            return True
        header_bytes, leftover = buffer.split(b"\r\n\r\n", 1)
        handler.wfile.write(header_bytes + b"\r\n\r\n")
        if leftover:
            handler.wfile.write(leftover)
        handler.wfile.flush()
        client = handler.request
        client.settimeout(None)
        upstream.settimeout(None)
        import select as _select
        sockets = [client, upstream]
        while True:
            readable, _, exceptional = _select.select(sockets, [], sockets, 1)
            if exceptional:
                break
            progressed = False
            for sock in readable:
                other = upstream if sock is client else client
                try:
                    data = sock.recv(65536)
                except OSError:
                    data = b""
                if not data:
                    return True
                try:
                    other.sendall(data)
                except OSError:
                    return True
                progressed = True
            if not progressed and not readable:
                continue
    except (BrokenPipeError, ConnectionResetError, OSError):
        pass
    finally:
        try:
            upstream.close()
        except OSError:
            pass
    return True


def _forward(handler, runtime, method, port, upstream_path, prefix=""):
    upgrade = handler.headers.get("Upgrade")
    if isinstance(upgrade, str) and "websocket" in upgrade.lower():
        return _forward_websocket(
            handler, runtime, method, port, upstream_path,
        )
    original_origin = handler.headers.get("Origin")
    original_referer = handler.headers.get("Referer")
    headers = {}
    for key, value in handler.headers.items():
        lowered = key.lower()
        if lowered in HOP_BY_HOP_HEADERS:
            continue
        if lowered in ("x-forwarded-host",):
            continue
        headers[key] = value
    headers["Host"] = f"127.0.0.1:{int(port)}"
    headers["Accept-Encoding"] = "identity"
    # Riscrive Origin/Referer all'origine locale dell'app: molti backend
    # (es. Vikunja) rifiutano le richieste cross-origin con 403 quando
    # l'origine del browser non e' nella loro lista consentita. Il proxy
    # maschera cosi' la richiesta come proveniente da localhost.
    if original_origin:
        headers["Origin"] = f"http://localhost:{int(port)}"
    if original_referer:
        try:
            _ref = urlsplit(str(original_referer))
            _rewritten_ref = urlunsplit((
                "http", f"localhost:{int(port)}",
                _ref.path or "/", _ref.query, _ref.fragment,
            ))
            headers["Referer"] = _rewritten_ref
        except ValueError:
            pass
    body = None
    length = handler.headers.get("Content-Length")
    if length and method not in ("GET", "HEAD"):
        try:
            size = int(length)
        except ValueError:
            size = -1
        if size < 0 or size > MAX_BODY_BYTES:
            _proxy_error(handler, 413, "Corpo della richiesta troppo grande.")
            return True
        body = handler.rfile.read(size) if size else b""
    connection = http.client.HTTPConnection("127.0.0.1", int(port), timeout=60)
    try:
        try:
            connection.request(
                method, upstream_path, body=body, headers=headers,
            )
            response = connection.getresponse()
        except (OSError, http.client.HTTPException) as error:
            _proxy_error(
                handler, 502,
                f"L'app su 127.0.0.1:{port} non risponde: {error}",
            )
            return True
        try:
            handler.send_response(response.status, response.reason)
            content_type = ""
            content_encoding = ""
            for key, value in response.getheaders():
                lowered = key.lower()
                if lowered == "content-type":
                    content_type = str(value).lower()
                elif lowered == "content-encoding":
                    content_encoding = str(value).strip().lower()
            rewrite_html = (
                bool(prefix)
                and content_type.startswith("text/html")
                and content_encoding in ("", "identity")
                and method != "HEAD"
            )
            rewrite_js = (
                bool(prefix)
                and "javascript" in content_type
                and content_encoding in ("", "identity")
                and method != "HEAD"
            )
            for key, value in response.getheaders():
                lowered = key.lower()
                if lowered in HOP_BY_HOP_HEADERS:
                    continue
                # NOKK injects a <base> and a small proxy script into the HTML;
                # many apps (e.g. n8n 3.x) ship a strict CSP with base-uri 'none'
                # and nonce-only script-src, which would block both. The proxy
                # already controls this origin, so drop the CSP headers here.
                if lowered in ("content-security-policy", "content-security-policy-report-only"):
                    continue
                if (rewrite_html or rewrite_js) and lowered in (
                    "content-length", "etag",
                ):
                    continue
                if (
                    lowered == "location"
                    and prefix
                    and isinstance(value, str)
                    and value.startswith("/")
                    and not value.startswith("//")
                ):
                    value = prefix.rstrip("/") + value
                if (
                    lowered == "access-control-allow-origin"
                    and isinstance(value, str)
                    and original_origin
                    and value in (
                        f"http://localhost:{int(port)}",
                        f"http://127.0.0.1:{int(port)}",
                    )
                ):
                    value = str(original_origin)
                handler.send_header(key, value)
            if content_type.startswith("text/event-stream"):
                handler.send_header("Cache-Control", "no-cache")
                handler.send_header("Connection", "close")
                handler.close_connection = True
                handler.end_headers()
                while True:
                    chunk = response.read(4096)
                    if not chunk:
                        break
                    handler.wfile.write(chunk)
                    handler.wfile.flush()
            else:
                data = response.read(MAX_BODY_BYTES)
                if rewrite_html:
                    data = _rewrite_html(data, prefix, port)
                if rewrite_js:
                    data = _rewrite_js(data, prefix)
                handler.send_header("Content-Length", str(len(data)))
                handler.end_headers()
                if method != "HEAD":
                    handler.wfile.write(data)
        finally:
            response.close()
            connection.close()
    except (BrokenPipeError, ConnectionResetError, OSError):
        pass
    return True


def _handle_path_proxy(handler, runtime, method, parts, path):
    auth = getattr(handler, "_require_web_auth", None)
    if callable(auth) and not auth():
        return True
    if path in ("/proxy", "/proxy/"):
        if method not in ("GET", "HEAD"):
            _proxy_error(handler, 405, "Metodo non supportato.")
            return True
        _send_listing(handler, runtime)
        return True
    remainder = path[len(PROXY_PATH_PREFIX):]
    raw_target, separator, rest = remainder.partition("/")
    raw_target = unquote(raw_target)
    if raw_target.isdigit():
        port = int(raw_target)
        own_port = int(getattr(runtime, "PORT", 0) or 0)
        if not 1024 <= port <= 65535 or port == own_port:
            _proxy_error(handler, 400, "Porta non valida per il proxy.")
            return True
    else:
        state = load_state(runtime)
        app = state["apps"].get(raw_target.lower())
        if app is None:
            _proxy_error(
                handler, 404,
                f"App locale non registrata: {raw_target}. Usa /proxy/<porta>/.",
            )
            return True
        port = int(app["port"])
    if not separator:
        location = (
            f"{PROXY_PATH_PREFIX}{raw_target}/"
            + (f"?{parts.query}" if parts.query else "")
        )
        handler.send_response(302)
        handler.send_header("Location", location)
        handler.send_header("Content-Length", "0")
        handler.end_headers()
        return True
    prefix = f"{PROXY_PATH_PREFIX}{raw_target}"
    if rest == PROXY_SCRIPT_NAME:
        if method not in ("GET", "HEAD"):
            _proxy_error(handler, 405, "Metodo non supportato.")
            return True
        body = _proxy_script(prefix, port).encode("utf-8")
        handler.send_response(200)
        handler.send_header(
            "Content-Type", "application/javascript; charset=utf-8"
        )
        handler.send_header("Content-Length", str(len(body)))
        handler.send_header("Cache-Control", "no-store")
        handler.end_headers()
        if method != "HEAD":
            handler.wfile.write(body)
        return True
    upstream = "/" + rest
    if parts.query:
        upstream += "?" + parts.query
    return _forward(
        handler, runtime, method, port, upstream,
        prefix=f"{PROXY_PATH_PREFIX}{raw_target}",
    )


def _handle_host_proxy(handler, runtime, method, parts, path, app):
    token = str(app.get("token") or "")
    if not token:
        _proxy_error(handler, 403, "App senza token di accesso: registrala di nuovo.")
        return True
    query = parse_qs(parts.query, keep_blank_values=True)
    supplied = (query.get("nokk_token") or [""])[0]
    cookie = _cookie_value(handler.headers.get("Cookie", ""), COOKIE_NAME)
    secure = bool(getattr(handler, "_request_is_secure", lambda: False)())
    if supplied and secrets.compare_digest(str(supplied), token):
        params = {key: value for key, value in query.items() if key != "nokk_token"}
        location = path or "/"
        rebuilt = urlencode(params, doseq=True)
        if rebuilt:
            location += "?" + rebuilt
        cookie_value = (
            f"{COOKIE_NAME}={token}; Path=/; HttpOnly; SameSite=Lax; "
            f"Max-Age={COOKIE_MAX_AGE}"
        )
        if secure:
            cookie_value += "; Secure"
        handler.send_response(302)
        handler.send_header("Set-Cookie", cookie_value)
        handler.send_header("Location", location)
        handler.send_header("Content-Length", "0")
        handler.send_header("Cache-Control", "no-store")
        handler.end_headers()
        return True
    if not cookie or not secrets.compare_digest(str(cookie), token):
        _send_unauthorized(handler)
        return True
    upstream = (path or "/") + (f"?{parts.query}" if parts.query else "")
    return _forward(handler, runtime, method, int(app["port"]), upstream)


def _ensure_extra_methods(handler_class, runtime):
    if getattr(handler_class, "_nokk_local_proxy_methods", False):
        return
    for method in ("PUT", "DELETE", "PATCH"):
        attribute = "do_" + method
        if hasattr(handler_class, attribute):
            continue

        def handler_method(self, _method=method):
            if intercept(self, runtime):
                return
            self.send_response(405)
            self.send_header("Allow", "GET, HEAD, POST, OPTIONS")
            self.send_header("Content-Length", "0")
            self.end_headers()

        setattr(handler_class, attribute, handler_method)
    try:
        handler_class._nokk_local_proxy_methods = True
    except Exception:
        pass


def _handle_local_apps_api(handler, runtime, method):
    """API della sezione Impostazioni → Servizi."""
    auth = getattr(handler, "_require_web_auth", None)
    if callable(auth) and not auth():
        return True
    permission = getattr(handler, "_require_permission", None)
    if callable(permission) and not permission("tools"):
        return True
    if method == "GET":
        handler._send_json(200, list_apps(runtime))
        return True
    if method != "POST":
        handler._send_json(405, {"error": "Metodo non supportato."})
        return True
    try:
        data = handler._read_json()
        if not isinstance(data, dict):
            raise ValueError("Richiesta non valida.")
        action = _normalize_action(data.get("action"))
        name = tool_text.strip_tags(data.get("name"))
        if action == "start":
            start_app(runtime, {"name": name})
        elif action == "stop":
            stop_app(runtime, {"name": name})
        elif action == "restart":
            stop_app(runtime, {"name": name})
            start_app(runtime, {"name": name})
        else:
            raise ValueError("Azione non valida: usa start, stop o restart.")
        handler._send_json(200, {
            "ok": True, "apps": list_apps(runtime)["apps"],
        })
    except ValueError as error:
        handler._send_json(400, {"error": str(error)})
    except Exception:
        handler._send_json(500, {
            "error": "Operazione sui servizi non riuscita.",
        })
    return True


def _referer_proxy_target(runtime, referer):
    """(target, porta) se il Referer arriva da una pagina del proxy."""
    try:
        ref_path = urlsplit(str(referer or "")).path or ""
    except ValueError:
        return None
    if not ref_path.startswith(PROXY_PATH_PREFIX):
        return None
    remainder = ref_path[len(PROXY_PATH_PREFIX):]
    raw_target = unquote(remainder.split("/", 1)[0])
    if not raw_target:
        return None
    if raw_target.isdigit():
        port = int(raw_target)
    else:
        app = load_state(runtime)["apps"].get(raw_target.lower())
        if app is None:
            return None
        port = int(app.get("port") or 0)
    own_port = int(getattr(runtime, "PORT", 0) or 0)
    if not 1024 <= port <= 65535 or port == own_port:
        return None
    return raw_target, port


def intercept(handler, runtime):
    """Gestisce le richieste destinate al proxy; False se non è del proxy."""
    try:
        _ensure_extra_methods(type(handler), runtime)
        method = getattr(handler, "command", "GET") or "GET"
        raw_path = handler.path if isinstance(handler.path, str) else "/"
        parts = urlsplit(raw_path)
        path = parts.path or "/"
        if path == "/proxy" or path.startswith(PROXY_PATH_PREFIX):
            return _handle_path_proxy(handler, runtime, method, parts, path)
        if path == "/api/local-apps":
            return _handle_local_apps_api(handler, runtime, method)
        referer = handler.headers.get("Referer") or ""
        fallback = _referer_proxy_target(runtime, referer)
        if fallback is not None:
            auth = getattr(handler, "_require_web_auth", None)
            if callable(auth) and not auth():
                return True
            raw_target, port = fallback
            prefix = f"{PROXY_PATH_PREFIX}{raw_target}"
            query = f"?{parts.query}" if parts.query else ""
            if method in ("GET", "HEAD"):
                handler.send_response(302)
                handler.send_header("Location", f"{prefix}{path}{query}")
                handler.send_header("Content-Length", "0")
                handler.send_header("Cache-Control", "no-store")
                handler.end_headers()
                return True
            return _forward(
                handler, runtime, method, port, f"{path}{query}",
                prefix=prefix,
            )
        host_header = (handler.headers.get("Host") or "").strip().lower()
        host = host_header.rsplit(":", 1)[0] if ":" in host_header and not host_header.startswith("[") else host_header
        route = _host_route(runtime, host)
        if route is not None:
            found, app = route
            if app is None:
                _proxy_error(handler, 404, "App locale non trovata per questo indirizzo.")
                return True
            return _handle_host_proxy(handler, runtime, method, parts, path, app)
    except (ValueError, OSError) as error:
        _proxy_error(handler, 502, f"Proxy non riuscito: {error}")
        return True
    return False
