"""Rilevamento dell'hardware e scelta automatica del modello locale.

NOKK usa Ollama in locale quando il provider e' "custom" con un indirizzo
localhost:11434. In quel caso:

- con una GPU dedicata (NVIDIA, AMD Radeon RX/Pro, Intel Arc, Apple Silicon)
  si usa il modello completo `gemma4:e2b-8k`;
- senza GPU dedicata si usa un modello leggero per CPU (`qwen3.5:2b`, Q4_K_M,
  contesto 8192) che occupa circa 2 GB di RAM invece di 5 GB.

Per forzare una modalita':
- `NOKK_LIGHT_MODE=1` forza il modello leggero (utile anche per provarlo);
- `NOKK_LIGHT_MODE=0` forza il modello completo.

Tutto e' automatico: il modello leggero viene creato (o scaricato) da NOKK la
prima volta che serve.
"""
import functools
import json
import os
import platform
import re
import subprocess
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

FULL_MODEL = "gemma4:e2b-8k"
FULL_BASE = "gemma4:e2b"
LIGHT_MODEL = "qwen3.5:2b-8k"
LIGHT_BASE = "qwen3.5:2b-q4_K_M"
# Modelli locali che NOKK puo' sostituire da solo in base all'hardware.
MANAGED_MODELS = frozenset({
    FULL_MODEL, FULL_BASE, LIGHT_MODEL, LIGHT_BASE, "qwen3.5:2b", "auto",
})
OLLAMA_URL = "http://127.0.0.1:11434"
# Elenco dei modelli del server NOKK. Se il sito non risponde si usa Ollama locale.
MODELS_CATALOG_URL = "https://nokk.dpdns.org/api/models"

_INTEGRATED_GPU = re.compile(
    r"(Intel.*(UHD|HD Graphics|Iris)|Radeon(\(TM\)|\(R\))?\s+Graphics|"
    r"Radeon\s+(Vega|7\d0M|8\d0M|6\d0M)|Vega.*Graphics|Microsoft Basic|"
    r"Remote Display|VirtualBox|VMware|Hyper-V|QXL|llvmpipe|virtio|Cirrus|"
    r"Matrox|Parallels)",
    re.IGNORECASE,
)
_DEDICATED_GPU = re.compile(
    r"(NVIDIA|GeForce|RTX|GTX|Quadro|Tesla|Radeon\s+(RX|Pro|VII)|"
    r"RX\s?\d{3,4}|Intel.*Arc|Arc\s+[AB]\d{3}|Apple\s+M\d)",
    re.IGNORECASE,
)


def is_dedicated_gpu_name(name):
    """True se il nome della scheda video indica una GPU dedicata."""
    if not isinstance(name, str) or not name.strip():
        return False
    if _INTEGRATED_GPU.search(name):
        return False
    return bool(_DEDICATED_GPU.search(name))


def _run(command, timeout):
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return completed.stdout if completed.returncode == 0 else ""


def gpu_names():
    """Nomi delle schede video del PC (vuoto se non si riesce a leggerli)."""
    system = platform.system()
    if system == "Windows":
        output = _run(
            [
                "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                "(Get-CimInstance Win32_VideoController).Name",
            ],
            8,
        )
        return [line.strip() for line in output.splitlines() if line.strip()]
    if system == "Linux":
        names = []
        nvidia = _run(
            ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], 5,
        )
        names.extend(line.strip() for line in nvidia.splitlines() if line.strip())
        for line in _run(["lspci"], 5).splitlines():
            if re.search(r"\b(VGA|3D|Display)\b", line, re.IGNORECASE):
                name = line.split(":", 2)[-1].strip()
                if name:
                    names.append(name)
        return names
    if system == "Darwin" and platform.machine().lower() in {"arm64", "aarch64"}:
        return ["Apple Silicon GPU"]
    return []


@functools.lru_cache(maxsize=1)
def has_dedicated_gpu():
    """True se il PC ha una GPU dedicata utilizzabile da Ollama."""
    try:
        return any(is_dedicated_gpu_name(name) for name in gpu_names())
    except Exception:  # noqa: BLE001 - in dubbio si sceglie il modello leggero
        return False


def forced_light_mode():
    """True/False se l'utente forza la modalita', None per l'automatico."""
    value = os.environ.get("NOKK_LIGHT_MODE", "").strip().lower()
    if value in {"1", "true", "yes", "on", "light", "leggera", "leggero"}:
        return True
    if value in {"0", "false", "no", "off", "full", "completa", "completo"}:
        return False
    return None


def use_light_model():
    """True se a questo PC conviene il modello leggero per CPU."""
    forced = forced_light_mode()
    if forced is not None:
        return forced
    return not has_dedicated_gpu()


def model_for_local_ollama():
    return LIGHT_MODEL if use_light_model() else FULL_MODEL


def suggested_model():
    """Modello proposto al primo avvio in base all'hardware del PC."""
    return model_for_local_ollama()


def base_for_local_model(model):
    return LIGHT_BASE if model == LIGHT_MODEL else FULL_BASE


def describe():
    forced = forced_light_mode()
    gpu = has_dedicated_gpu()
    label = "GPU dedicata" if gpu else "nessuna GPU dedicata"
    if forced is True:
        label += ", modalita' leggera forzata"
    elif forced is False:
        label += ", modello completo forzato"
    return f"{label} -> modello locale {model_for_local_ollama()}"


def ollama_models(timeout=2.0, root=None):
    """Nomi dei modelli installati in Ollama, o None se Ollama non risponde."""
    target = str(root or OLLAMA_URL).rstrip("/")
    try:
        with urlopen(f"{target}/api/tags", timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (OSError, URLError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    return {
        str(item.get("name", "")).strip() for item in data.get("models", [])
        if isinstance(item, dict) and str(item.get("name", "")).strip()
    }


def model_catalog_url():
    """Indirizzo dell'elenco modelli: NOKK_LIGHT_MODE no, NOKK_MODELS_URL lo cambia."""
    return os.environ.get("NOKK_MODELS_URL", "").strip() or MODELS_CATALOG_URL


def _clean_model_name(value):
    if not isinstance(value, str):
        return ""
    name = value.strip()
    if not name or len(name) > 120:
        return ""
    return name


def parse_model_list(payload):
    """Nomi modello da un elenco JSON (lista, {"models": [...]}, {"data": [...]})."""
    items = []
    if isinstance(payload, dict):
        for key in ("models", "data", "items", "results"):
            value = payload.get(key)
            if isinstance(value, list):
                items = value
                break
            if isinstance(value, dict) and key == "models":
                items = [
                    item if isinstance(item, str) else key_name
                    for key_name, item in value.items()
                ]
                break
    elif isinstance(payload, list):
        items = payload
    names = []
    for item in items:
        if isinstance(item, str):
            name = _clean_model_name(item)
        elif isinstance(item, dict):
            name = _clean_model_name(
                item.get("name")
                or item.get("id")
                or item.get("model")
                or item.get("model_name")
            )
        else:
            name = ""
        if name and name not in names:
            names.append(name)
    return sorted(names)


def remote_models(url=None, timeout=2.5, opener=None):
    """Elenco modelli dal sito nokk.dpdns.org, o None se non raggiungibile."""
    target = url or model_catalog_url()
    if not target:
        return None
    if opener is None:
        opener = urlopen
    request = Request(
        target, headers={"Accept": "application/json", "User-Agent": "NOKK"}
    )
    try:
        with opener(request, timeout=timeout) as response:
            raw = response.read(512 * 1024)
        payload = json.loads(raw.decode("utf-8", "replace"))
    except (OSError, URLError, ValueError):
        return None
    models = parse_model_list(payload)
    return models or None


def _ollama_root(base_url):
    try:
        parsed = urlsplit(str(base_url or "").strip())
    except ValueError:
        return ""
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return f"{parsed.scheme}://{parsed.netloc}"
    return ""


def available_models(base_url=None, timeout=2.5, opener=None):
    """Modelli disponibili per NOKK: prima il sito, poi Ollama locale."""
    models = remote_models(timeout=timeout, opener=opener)
    if models:
        return {"models": models, "source": "nokk"}
    root = _ollama_root(base_url) or OLLAMA_URL
    tags = ollama_models(timeout=min(timeout, 2.0), root=root)
    if tags is None and root != OLLAMA_URL:
        tags = ollama_models(timeout=min(timeout, 2.0))
    if tags:
        return {"models": sorted(tags), "source": "ollama"}
    return {"models": [], "source": "none"}


def _post_stream(path, payload, timeout, log, label=None):
    request = Request(
        f"{OLLAMA_URL}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    last_step = -1
    try:
        with urlopen(request, timeout=timeout) as response:
            for raw_line in response:
                line = raw_line.decode("utf-8", "replace").strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if event.get("error"):
                    raise RuntimeError(str(event["error"]))
                total = event.get("total")
                completed = event.get("completed")
                if label and isinstance(total, (int, float)) and total > 0 and isinstance(completed, (int, float)):
                    step = int(completed * 10 / total)
                    if step > last_step:
                        last_step = step
                        log(f"{label}: {min(step * 10, 100)}%")
    except HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:200]
        raise RuntimeError(f"Ollama ha risposto {error.code}: {detail}") from error


def ensure_local_model(model, base, log=print):
    """Crea (o scarica) il modello Ollama derivato con contesto 8192."""
    tags = ollama_models()
    if tags is None:
        log("hardware: Ollama non raggiungibile su 127.0.0.1:11434, niente da preparare.")
        return False
    if model in tags:
        return True
    try:
        if base not in tags:
            log(f"hardware: scarico il modello {base} (solo la prima volta)...")
            _post_stream(
                "/api/pull", {"model": base, "stream": True}, 120,
                log, f"hardware: download {base}",
            )
        log(f"hardware: preparo {model} (contesto 8192)...")
        _post_stream(
            "/api/create",
            {
                "model": model,
                "from": base,
                "parameters": {"num_ctx": 8192},
                "stream": True,
            },
            600, log,
        )
    except (OSError, URLError, RuntimeError) as error:
        log(f"hardware: impossibile preparare {model}: {error}")
        return False
    tags = ollama_models()
    return bool(tags and model in tags)
