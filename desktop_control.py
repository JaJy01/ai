"""Controllo del desktop Windows per NOKK.

Usato dallo strumento `desktop_control` di app.py: apre app e siti, scrive
testo (con gli appunti, così accenti ed emoji arrivano giusti), preme tasti,
fa clic, elenca le finestre aperte e invia messaggi da WhatsApp Desktop.

Non serve nessun pacchetto in più: si usano solo le API di Windows tramite
ctypes. Ogni azione restituisce un dizionario JSON con `ok` e un messaggio.
"""
import ctypes
import os
import re
import shutil
import subprocess
import time
import webbrowser
from difflib import SequenceMatcher

IS_WINDOWS = os.name == "nt"

if IS_WINDOWS:
    from ctypes import wintypes

    _user32 = ctypes.windll.user32
    _kernel32 = ctypes.windll.kernel32
    _user32.OpenClipboard.argtypes = [ctypes.c_void_p]
    _user32.GetClipboardData.restype = ctypes.c_void_p
    _user32.SetClipboardData.restype = ctypes.c_void_p
    _user32.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]
    _kernel32.GlobalAlloc.restype = ctypes.c_void_p
    _kernel32.GlobalLock.restype = ctypes.c_void_p
    _kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    _kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    _kernel32.GlobalSize.restype = ctypes.c_size_t
    _kernel32.GlobalSize.argtypes = [ctypes.c_void_p]
    _user32.GetForegroundWindow.restype = wintypes.HWND
    _user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    _user32.SetForegroundWindow.restype = wintypes.BOOL
    _user32.BringWindowToTop.argtypes = [wintypes.HWND]
    _user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    _user32.IsWindowVisible.argtypes = [wintypes.HWND]
    _user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    _user32.GetWindowTextLengthW.restype = ctypes.c_int
    _user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.c_void_p]
    _user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    _user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    _user32.GetWindowRect.restype = wintypes.BOOL
    _user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002
KEYEVENTF_KEYUP = 0x0002

VK = {
    "enter": 0x0D, "invio": 0x0D, "tab": 0x09, "esc": 0x1B, "escape": 0x1B,
    "backspace": 0x08, "delete": 0x2E, "canc": 0x2E, "space": 0x20, "spazio": 0x20,
    "up": 0x26, "su": 0x26, "down": 0x28, "giu": 0x28, "left": 0x25, "right": 0x27,
    "home": 0x24, "end": 0x23, "ctrl": 0x11, "control": 0x11, "alt": 0x12, "shift": 0x10,
    "f1": 0x70, "f2": 0x71, "f3": 0x72, "f4": 0x73, "f5": 0x74, "f6": 0x75,
    "f7": 0x76, "f8": 0x77, "f9": 0x78, "f10": 0x79, "f11": 0x7A, "f12": 0x7B,
}

# App conosciute: identificativo del menu Start oppure eseguibile.
APPS = {
    "whatsapp": ("appid", "5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App"),
    "telegram": ("appid", "38833FF26BA1D.UnigramPreview_g9c9v27vpyspw!App"),
    "spotify": ("appid", "SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify"),
    "discord": ("appid", "com.squirrel.Discord.Discord"),
    "chrome": ("appid", "Chrome"),
    "google chrome": ("appid", "Chrome"),
    "edge": ("appid", "MSEdge"),
    "microsoft edge": ("appid", "MSEdge"),
    "notepad": ("exe", "notepad.exe"),
    "blocco note": ("exe", "notepad.exe"),
    "calculator": ("exe", "calc.exe"),
    "calcolatrice": ("exe", "calc.exe"),
    "paint": ("exe", "mspaint.exe"),
    "esplora file": ("exe", "explorer.exe"),
    "file explorer": ("exe", "explorer.exe"),
    "cmd": ("exe", "cmd.exe"),
    "terminale": ("exe", "cmd.exe"),
    "impostazioni": ("appid", "windows.immersivecontrolpanel_cw5n1h2txyewy!microsoft.windows.immersivecontrolpanel"),
    "settings": ("appid", "windows.immersivecontrolpanel_cw5n1h2txyewy!microsoft.windows.immersivecontrolpanel"),
}


def _require_windows():
    if not IS_WINDOWS:
        raise RuntimeError("Il controllo del desktop funziona solo su Windows.")


# ---------------------------------------------------------------- appunti

def _set_clipboard(text):
    data = (text + "\0").encode("utf-16-le")
    handle = _kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
    if not handle:
        raise RuntimeError("Memoria insufficiente per gli appunti.")
    pointer = _kernel32.GlobalLock(handle)
    ctypes.memmove(pointer, data, len(data))
    _kernel32.GlobalUnlock(handle)
    for _ in range(20):
        if _user32.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        raise RuntimeError("Appunti occupati da un altro programma.")
    try:
        _user32.EmptyClipboard()
        _user32.SetClipboardData(CF_UNICODETEXT, handle)
    finally:
        _user32.CloseClipboard()


def _get_clipboard():
    if not _user32.OpenClipboard(None):
        return None
    try:
        handle = _user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return None
        pointer = _kernel32.GlobalLock(handle)
        if not pointer:
            return None
        try:
            return ctypes.wstring_at(pointer)
        finally:
            _kernel32.GlobalUnlock(handle)
    finally:
        _user32.CloseClipboard()


# ---------------------------------------------------------------- tastiera e mouse

def _vk(name):
    key = name.strip().lower()
    if key in VK:
        return VK[key]
    if len(key) == 1 and key.isascii() and key.isalnum():
        return ord(key.upper())
    raise ValueError(f"Tasto non riconosciuto: {name}")


def press_keys(combo):
    """Preme una combinazione: «enter», «ctrl+v», «ctrl+alt+n»..."""
    _require_windows()
    parts = [part.strip() for part in str(combo).split("+") if part.strip()]
    if not parts or len(parts) > 4:
        raise ValueError("Combinazione di tasti non valida.")
    codes = [_vk(part) for part in parts]
    for code in codes:
        _user32.keybd_event(code, 0, 0, 0)
        time.sleep(0.02)
    for code in reversed(codes):
        _user32.keybd_event(code, 0, KEYEVENTF_KEYUP, 0)
        time.sleep(0.02)


def _paste(text):
    """Scrive testo nella finestra attiva incollandolo dagli appunti."""
    previous = _get_clipboard()
    _set_clipboard(text)
    time.sleep(0.15)
    press_keys("ctrl+v")
    time.sleep(0.2)
    if previous is not None:
        try:
            _set_clipboard(previous)
        except Exception:
            pass


def click_at(x, y):
    _require_windows()
    _user32.SetCursorPos(int(x), int(y))
    time.sleep(0.1)
    _user32.mouse_event(0x0002, 0, 0, 0, 0)  # tasto sinistro giù
    time.sleep(0.05)
    _user32.mouse_event(0x0004, 0, 0, 0, 0)  # tasto sinistro su


# ---------------------------------------------------------------- finestre e app

def list_windows():
    _require_windows()
    windows = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def collect(hwnd, _lparam):
        if _user32.IsWindowVisible(hwnd):
            length = _user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buffer = ctypes.create_unicode_buffer(length + 1)
                _user32.GetWindowTextW(hwnd, buffer, length + 1)
                title = buffer.value.strip()
                if title:
                    windows.append((hwnd, title))
        return True

    _user32.EnumWindows(collect, 0)
    return windows


def _is_foreground(hwnd):
    return _user32.GetForegroundWindow() == hwnd


def _bring_to_front(hwnd):
    _user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    time.sleep(0.1)
    foreground = _user32.GetForegroundWindow()
    foreground_thread = _user32.GetWindowThreadProcessId(foreground, None)
    current_thread = _kernel32.GetCurrentThreadId()
    attached = False
    if foreground_thread and foreground_thread != current_thread:
        attached = bool(_user32.AttachThreadInput(current_thread, foreground_thread, True))
    try:
        _user32.BringWindowToTop(hwnd)
        _user32.SetForegroundWindow(hwnd)
    finally:
        if attached:
            _user32.AttachThreadInput(current_thread, foreground_thread, False)
    time.sleep(0.15)
    if not _is_foreground(hwnd):
        # Secondo tentativo: un tasto Alt sblocca il cambio di finestra in primo piano.
        _user32.keybd_event(0x12, 0, 0, 0)
        _user32.keybd_event(0x12, 0, KEYEVENTF_KEYUP, 0)
        _user32.SetForegroundWindow(hwnd)
        time.sleep(0.1)


def focus_window(title_part, timeout=8.0):
    """Porta in primo piano la prima finestra il cui titolo contiene il testo."""
    _require_windows()
    needle = str(title_part).strip().lower()
    if not needle:
        raise ValueError("Indica il titolo della finestra da mettere in primo piano.")
    deadline = time.time() + max(0.5, min(float(timeout), 20.0))
    while time.time() < deadline:
        for hwnd, title in list_windows():
            if needle in title.lower():
                _bring_to_front(hwnd)
                return title
        time.sleep(0.25)
    return None


def open_app(name):
    """Apre un'app conosciuta, un eseguibile o un file."""
    _require_windows()
    raw = str(name or "").strip()
    if not raw:
        raise ValueError("Indica quale app aprire.")
    key = raw.lower()
    if key in APPS:
        kind, target = APPS[key]
        if kind == "appid":
            subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{target}"])
        else:
            subprocess.Popen(["cmd", "/c", "start", "", target], close_fds=True)
        return key
    if os.path.exists(raw):
        os.startfile(raw)  # noqa: S606 - percorso scelto dall'utente
        return raw
    executable = shutil.which(raw)
    if executable:
        subprocess.Popen(["cmd", "/c", "start", "", executable], close_fds=True)
        return raw
    known = ", ".join(sorted(APPS))
    raise ValueError(
        f"App non conosciuta: {raw}. App disponibili: {known}. "
        "Puoi anche indicare il percorso completo di un programma."
    )


def open_url(url):
    _require_windows()
    value = str(url or "").strip()
    if not value.lower().startswith(("http://", "https://")):
        raise ValueError("Indirizzo web non valido: servono http:// o https://.")
    webbrowser.open(value)
    return value


# ---------------------------------------------------------------- schermo

class _BitmapInfoHeader(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


def _grab(x, y, width, height):
    """Copia i pixel di una zona dello schermo (BGRA, riga per riga)."""
    _require_windows()
    gdi32 = ctypes.windll.gdi32
    gdi32.CreateCompatibleDC.restype = ctypes.c_void_p
    gdi32.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
    gdi32.CreateCompatibleBitmap.restype = ctypes.c_void_p
    gdi32.CreateCompatibleBitmap.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
    gdi32.SelectObject.restype = ctypes.c_void_p
    gdi32.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    gdi32.BitBlt.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_void_p, ctypes.c_int, ctypes.c_int, wintypes.DWORD,
    ]
    gdi32.GetDIBits.argtypes = [
        ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT, wintypes.UINT,
        ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT,
    ]
    gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
    gdi32.DeleteDC.argtypes = [ctypes.c_void_p]
    _user32.GetDC.restype = ctypes.c_void_p
    _user32.GetDC.argtypes = [ctypes.c_void_p]
    _user32.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    screen = _user32.GetDC(None)
    memory = gdi32.CreateCompatibleDC(screen)
    bitmap = gdi32.CreateCompatibleBitmap(screen, int(width), int(height))
    previous = gdi32.SelectObject(memory, bitmap)
    try:
        gdi32.BitBlt(
            memory, 0, 0, int(width), int(height), screen, int(x), int(y),
            0x00CC0020 | 0x40000000,  # SRCCOPY | CAPTUREBLT
        )
        info = _BitmapInfoHeader()
        info.biSize = ctypes.sizeof(_BitmapInfoHeader)
        info.biWidth = int(width)
        info.biHeight = -int(height)  # dall'alto verso il basso
        info.biPlanes = 1
        info.biBitCount = 32
        info.biCompression = 0
        buffer = ctypes.create_string_buffer(int(width) * int(height) * 4)
        lines = gdi32.GetDIBits(memory, bitmap, 0, int(height), buffer, ctypes.byref(info), 0)
        if lines == 0:
            raise RuntimeError("Lettura dello schermo non riuscita.")
        return buffer.raw
    finally:
        gdi32.SelectObject(memory, previous)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory)
        _user32.ReleaseDC(None, screen)


def _difference(first, second):
    """Quota di pixel cambiati tra due immagini della stessa zona."""
    if not first or len(first) != len(second):
        return 1.0
    changed = 0
    total = len(first) // 4
    for offset in range(0, len(first), 4):
        delta = (
            abs(first[offset] - second[offset])
            + abs(first[offset + 1] - second[offset + 1])
            + abs(first[offset + 2] - second[offset + 2])
        )
        if delta > 60:
            changed += 1
    return changed / total if total else 0.0


def _window_rect(title_part):
    needle = str(title_part).lower()
    for hwnd, title in list_windows():
        if needle in title.lower():
            rect = wintypes.RECT()
            if _user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return hwnd, rect
            return None, None
    return None, None


def _foreground_title():
    hwnd = _user32.GetForegroundWindow()
    if not hwnd:
        return ""
    length = _user32.GetWindowTextLengthW(hwnd)
    if length <= 0:
        return ""
    buffer = ctypes.create_unicode_buffer(length + 1)
    _user32.GetWindowTextW(hwnd, buffer, length + 1)
    return buffer.value


# ---------------------------------------------------------------- nomi dei contatti

_ACCENTS = str.maketrans(
    "àáâäèéêëìíîïòóôöùúûüçñ", "aaaaeeeeiiiioooouuuucn"
)


def _fold(text):
    return str(text).lower().translate(_ACCENTS)


def _name_tokens(text):
    folded = _fold(text)
    cleaned = "".join(character if character.isalnum() else " " for character in folded)
    return cleaned.split()


def _edit_distance(first, second):
    previous = list(range(len(second) + 1))
    for i, left_char in enumerate(first, 1):
        current = [i]
        for j, right_char in enumerate(second, 1):
            current.append(min(
                previous[j] + 1,
                current[j - 1] + 1,
                previous[j - 1] + (left_char != right_char),
            ))
        previous = current
    return previous[-1]


def _name_score(requested, candidate):
    """Quanto il testo letto assomiglia al nome chiesto: (punteggio, somiglianza).

    100 = stesso nome; 65 è la soglia minima per accettare un contatto.
    """
    wanted = _name_tokens(requested)
    heard = _name_tokens(candidate)
    if not wanted or not heard:
        return (0.0, 0.0)
    req = " ".join(wanted)
    cand = " ".join(heard)
    sequence = SequenceMatcher(None, req, cand).ratio()
    if req == cand:
        return (100.0, 1.0)
    matched = 0.0
    total = 0.0
    for word in wanted:
        total += len(word)
        best = 0.0
        for other in heard:
            if other == word:
                best = max(best, 1.0)
            elif other.startswith(word) or word.startswith(other):
                best = max(
                    best,
                    0.55 + 0.35 * min(len(word), len(other)) / max(len(word), len(other)),
                )
            elif len(word) >= 4 and len(other) >= 4:
                # Refuso piccolo: una lettera sbagliata (due se la parola è lunga).
                allowed = 1 if max(len(word), len(other)) < 7 else 2
                distance = _edit_distance(word, other)
                if distance <= allowed:
                    best = max(best, 0.8 - 0.05 * (distance - 1))
        matched += best * len(word)
    token_score = matched / total * 100 if total else 0.0
    if req in cand:
        token_score = max(token_score, 88.0 + 12.0 * len(req) / max(len(cand), 1))
    return (max(token_score, sequence * 90.0), sequence)


def _display_name(text):
    """Nome letto dall'OCR senza ora, data e giorni attaccati dal titolo."""
    time_words = {
        "ieri", "oggi", "lun", "mar", "mer", "gio", "ven", "sab", "dom",
        "lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica",
    }
    words = [
        word for word in str(text).split()
        if not re.fullmatch(r"\d{1,2}[:.]\d{2}", word)
        and not re.fullmatch(r"\d{1,2}/\d{1,2}(/\d{2,4})?", word)
        and not word.isdigit()
        and _fold(word) not in time_words
    ]
    return " ".join(words) or str(text).strip()


def _ocr_lines(x, y, width, height):
    """Legge il testo in una zona dello schermo con l'OCR di Windows.

    Restituisce righe (x1, y1, x2, y2, testo) in coordinate dello schermo.
    """
    _require_windows()
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "desktop_ocr.ps1")
    if not os.path.isfile(script):
        return []
    try:
        result = subprocess.run(
            [
                "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script,
                str(int(x)), str(int(y)), str(int(width)), str(int(height)),
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=25,
            check=False,
            creationflags=0x08000000,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    lines = []
    for line in (result.stdout or "").splitlines():
        parts = line.split("\t", 4)
        if len(parts) != 5:
            continue
        try:
            x1, y1, x2, y2 = (int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3]))
        except ValueError:
            continue
        text = parts[4].strip()
        if text:
            lines.append((x1, y1, x2, y2, text))
    return lines


# ---------------------------------------------------------------- WhatsApp

def _whatsapp_in_front():
    return "whatsapp" in _foreground_title().lower()


def _whatsapp_clear_search(left, top):
    click_at(left + 232, top + 142)
    time.sleep(0.25)
    press_keys("ctrl+a")
    time.sleep(0.1)
    press_keys("backspace")
    time.sleep(0.2)
    press_keys("esc")


def _whatsapp_header_matches(left, top, names):
    """Vero se il titolo della chat aperta (in alto a destra) è uno dei nomi."""
    for _x1, _y1, _x2, _y2, text in _ocr_lines(left + 400, top + 20, 430, 95):
        for name in names:
            if _name_score(name, text)[0] >= 65.0:
                return True
    return False


def _drop_preview_lines(lines):
    """Toglie le anteprime dei messaggi: restano i titoli delle chat.

    In ogni riga della lista WhatsApp il titolo sta sopra e l'anteprima
    dell'ultimo messaggio sta 16-38 pixel più giù.
    """
    kept = []
    for line in lines:
        y1 = line[1]
        has_title_above = any(
            16 <= y1 - other[1] <= 38 for other in lines if other is not line
        )
        if not has_title_above:
            kept.append(line)
    return kept


def _whatsapp_open_contact(contact):
    """Cerca il contatto in WhatsApp e apre il risultato col nome più simile.

    Restituisce (left, bottom, nome_scelto). Non scrive nessun messaggio.
    """
    if not _whatsapp_in_front():
        raise RuntimeError(
            "WhatsApp non è in primo piano: nessun messaggio è stato inviato."
        )
    _hwnd, rect = _window_rect("whatsapp")
    if rect is None:
        raise RuntimeError("Finestra di WhatsApp non trovata.")
    left, top, bottom = rect.left, rect.top, rect.bottom
    # 1. Scrive il contatto nella barra di ricerca della lista chat.
    click_at(left + 232, top + 142)
    time.sleep(0.4)
    if not _whatsapp_in_front():
        raise RuntimeError(
            "WhatsApp non è più in primo piano: nessun messaggio è stato inviato."
        )
    # Si seleziona quello che c'è già nella barra (es. una ricerca vecchia)
    # così il testo nuovo prende il suo posto.
    press_keys("ctrl+a")
    time.sleep(0.1)
    _paste(contact)
    time.sleep(1.8)
    if not _whatsapp_in_front():
        raise RuntimeError(
            "WhatsApp non è più in primo piano: nessun messaggio è stato inviato."
        )
    # 3. Legge i risultati della ricerca e tiene le righe delle chat (non le
    #    anteprime dei messaggi). Qualche tentativo: l'OCR a volte non legge
    #    niente se la lista si sta ancora aggiornando.
    list_x, list_y = left + 95, top + 222
    list_width = 290
    list_height = max(120, min(bottom - list_y - 8, 720))
    candidates = []
    for _attempt in range(3):
        lines = _drop_preview_lines(_ocr_lines(list_x, list_y, list_width, list_height))
        for _x1, y1, _x2, y2, text in lines:
            score, sequence = _name_score(contact, text)
            if score >= 65.0:
                candidates.append((score, sequence, text, y1, y2))
        if candidates:
            break
        time.sleep(0.8)
    if not candidates:
        _whatsapp_clear_search(left, top)
        raise RuntimeError(
            "Non ho trovato nessun contatto che assomigli a «" + contact + "»: "
            "nessun messaggio è stato inviato. Chiedi all'utente di controllare "
            "il nome del contatto in WhatsApp."
        )
    # 4. Prova i risultati dal nome più simile: clicca la riga e controlla il
    #    titolo della conversazione aperta. Se non è quella giusta, passa al
    #    risultato successivo.
    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    chosen_name = None
    for _score, _sequence, text, y1, y2 in candidates[:3]:
        chosen_name = _display_name(text)
        click_at(left + 232, (y1 + y2) // 2)
        time.sleep(1.3)
        if not _whatsapp_in_front():
            raise RuntimeError(
                "WhatsApp non è più in primo piano: nessun messaggio è stato inviato."
            )
        # 5. Il titolo in alto a destra dice qual è la chat aperta. Così va
        #    bene anche se la chat era già aperta prima della ricerca.
        names = (contact, chosen_name)
        opened = _whatsapp_header_matches(left, top, names)
        if not opened:
            time.sleep(0.7)
            opened = _whatsapp_header_matches(left, top, names)
        if opened:
            return left, bottom, chosen_name
    _whatsapp_clear_search(left, top)
    raise RuntimeError(
        "Ho trovato «" + (chosen_name or contact) + "» ma la conversazione non "
        "si è aperta: nessun messaggio è stato inviato. Chiedi all'utente di "
        "provare da WhatsApp."
    )


def whatsapp_send(contact, message):
    """Apre WhatsApp Desktop e invia un messaggio al contatto più simile.

    Cerca il nome nella barra di ricerca della lista chat, legge i risultati
    con l'OCR di Windows, sceglie quello col nome più compatibile con quello
    chiesto, apre la conversazione, controlla che sia cambiata davvero
    (altrimenti non invia nulla), scrive il messaggio e preme Invio.
    """
    _require_windows()
    contact = " ".join(str(contact or "").split())
    message = str(message or "").strip()
    if not contact:
        raise ValueError("Indica a chi inviare il messaggio.")
    if not message:
        raise ValueError("Indica il testo del messaggio.")
    if len(message) > 3000:
        raise ValueError("Il messaggio è troppo lungo (massimo 3000 caratteri).")
    if len(contact) > 120:
        raise ValueError("Il nome del contatto è troppo lungo.")
    open_app("whatsapp")
    title = focus_window("whatsapp", timeout=15)
    if title is None:
        raise RuntimeError(
            "WhatsApp Desktop non si è aperto. Controlla che sia installato e "
            "con l'accesso già fatto."
        )
    time.sleep(1.2)
    left, bottom, chosen = _whatsapp_open_contact(contact)
    # Scrive il messaggio nel campo in fondo alla chat.
    click_at(left + 887, bottom - 59)
    time.sleep(0.4)
    if not _whatsapp_in_front():
        raise RuntimeError(
            "WhatsApp non è più in primo piano: nessun messaggio è stato inviato."
        )
    _paste(message)
    time.sleep(0.4)
    if not _whatsapp_in_front():
        press_keys("ctrl+a")
        press_keys("backspace")
        raise RuntimeError(
            "WhatsApp non è più in primo piano: il messaggio non è stato inviato."
        )
    press_keys("enter")  # invia
    time.sleep(0.5)
    return {
        "ok": True,
        "contact": chosen,
        "requested": contact,
        "sent": True,
        "note": (
            "Messaggio inviato con Invio a «" + chosen + "», il contatto più "
            "compatibile con «" + contact + "» tra i risultati della ricerca."
        ),
    }


# ---------------------------------------------------------------- azione

def run_desktop_action(arguments):
    """Esegue l'azione chiesta dallo strumento `desktop_control`."""
    if not isinstance(arguments, dict):
        raise ValueError("Argomenti dello strumento non validi.")
    action = str(arguments.get("action") or "").strip().lower()
    if action == "open_app":
        name = open_app(arguments.get("app"))
        return {"ok": True, "opened": name}
    if action == "open_url":
        url = open_url(arguments.get("url"))
        return {"ok": True, "opened": url}
    if action == "focus_window":
        title = focus_window(
            arguments.get("title") or arguments.get("app") or "",
            arguments.get("seconds") or 8,
        )
        if title is None:
            raise RuntimeError("Finestra non trovata.")
        return {"ok": True, "focused": title}
    if action == "list_windows":
        titles = [title for _hwnd, title in list_windows()]
        return {"ok": True, "windows": titles[:40]}
    if action == "type_text":
        text = arguments.get("text")
        if not isinstance(text, str) or not text:
            raise ValueError("Indica il testo da scrivere.")
        if len(text) > 4000:
            raise ValueError("Testo troppo lungo (massimo 4000 caratteri).")
        _paste(text)
        if arguments.get("submit"):
            time.sleep(0.15)
            press_keys("enter")
        return {"ok": True, "typed": text[:200]}
    if action == "press_key":
        key = arguments.get("key")
        if not isinstance(key, str) or not key.strip():
            raise ValueError("Indica il tasto da premere.")
        press_keys(key)
        return {"ok": True, "pressed": key}
    if action == "click":
        x, y = arguments.get("x"), arguments.get("y")
        if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            raise ValueError("Servono le coordinate x e y per il clic.")
        click_at(x, y)
        return {"ok": True, "clicked": [int(x), int(y)]}
    if action == "wait":
        seconds = float(arguments.get("seconds") or 1)
        time.sleep(max(0.0, min(seconds, 15.0)))
        return {"ok": True, "waited": min(max(seconds, 0.0), 15.0)}
    if action == "whatsapp_send":
        return whatsapp_send(arguments.get("contact"), arguments.get("message"))
    raise ValueError(
        "Azione desktop non valida. Azioni: open_app, open_url, focus_window, "
        "list_windows, type_text, press_key, click, wait, whatsapp_send."
    )
