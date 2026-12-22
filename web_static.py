"""Servizio dei file statici dell'interfaccia web di NOKK."""

from pathlib import Path
from urllib.parse import urlsplit


WEB_DIR = Path(__file__).resolve().parent / "web"


def static_files():
    """Mappa i percorsi pubblici ai file e ai content type serviti."""
    return {
        "/": (WEB_DIR / "index.html", "text/html; charset=utf-8"),
        "/login": (WEB_DIR / "login.html", "text/html; charset=utf-8"),
        "/login.css": (WEB_DIR / "login.css", "text/css; charset=utf-8"),
        "/login.js": (WEB_DIR / "login.js", "text/javascript; charset=utf-8"),
        "/hub": (WEB_DIR / "hub.html", "text/html; charset=utf-8"),
        "/hub/": (WEB_DIR / "hub.html", "text/html; charset=utf-8"),
        "/hub.js": (WEB_DIR / "hub.js", "text/javascript; charset=utf-8"),
        "/hub.css": (WEB_DIR / "hub.css", "text/css; charset=utf-8"),
        "/globe": (WEB_DIR / "globe.html", "text/html; charset=utf-8"),
        "/globe/": (WEB_DIR / "globe.html", "text/html; charset=utf-8"),
        "/globe.js": (WEB_DIR / "globe.js", "text/javascript; charset=utf-8"),
        "/globe.css": (WEB_DIR / "globe.css", "text/css; charset=utf-8"),
        "/theme.js": (WEB_DIR / "theme.js", "text/javascript; charset=utf-8"),
        "/theme-boot.js": (
            WEB_DIR / "theme-boot.js", "text/javascript; charset=utf-8",
        ),
        "/favicon.svg": (WEB_DIR / "favicon.svg", "image/svg+xml"),
        "/manifest.webmanifest": (
            WEB_DIR / "manifest.webmanifest", "application/manifest+json",
        ),
        "/sw.js": (WEB_DIR / "sw.js", "text/javascript; charset=utf-8"),
        "/offline.html": (WEB_DIR / "offline.html", "text/html; charset=utf-8"),
        "/icon-192.png": (WEB_DIR / "icon-192.png", "image/png"),
        "/icon-512.png": (WEB_DIR / "icon-512.png", "image/png"),
        "/app.js": (WEB_DIR / "app.js", "text/javascript; charset=utf-8"),
        "/prompt-library.js": (
            WEB_DIR / "prompt-library.js", "text/javascript; charset=utf-8",
        ),
        "/bots.js": (WEB_DIR / "bots.js", "text/javascript; charset=utf-8"),
        "/shared-memory.js": (
            WEB_DIR / "shared-memory.js", "text/javascript; charset=utf-8",
        ),
        "/bots.css": (WEB_DIR / "bots.css", "text/css; charset=utf-8"),
        "/style.css": (WEB_DIR / "style.css", "text/css; charset=utf-8"),
        "/mono.css": (WEB_DIR / "mono.css", "text/css; charset=utf-8"),
        "/maplibre-gl.js": (
            WEB_DIR / "vendor" / "maplibre-gl.js",
            "text/javascript; charset=utf-8",
        ),
        "/maplibre-gl.css": (
            WEB_DIR / "vendor" / "maplibre-gl.css",
            "text/css; charset=utf-8",
        ),
        "/satellite.js": (
            WEB_DIR / "vendor" / "satellite.js",
            "text/javascript; charset=utf-8",
        ),
    }


def _content_security_policy(frame_origins, browser_url):
    origins = [item for item in frame_origins if item]
    browser_parts = urlsplit(browser_url or "")
    if browser_parts.netloc:
        browser_origin = f"{browser_parts.scheme}://{browser_parts.netloc}"
        if browser_origin not in origins:
            origins.append(browser_origin)
    return (
        "default-src 'self'; style-src 'self'; script-src 'self'; "
        "worker-src 'self' blob:; child-src 'self' blob:; "
        "connect-src 'self' https:; media-src 'self' https: http: blob:; "
        "img-src 'self' data: https:; "
        f"frame-src https://embed.windy.com {' '.join(origins)}; "
        "base-uri 'none'; frame-ancestors 'none'"
    )


def serve_static(handler, frame_origins=None, browser_url=""):
    """Serve una pagina o un asset, oppure risponde 404/500 come prima."""
    # La chat accetta un prompt nella query string, quindi il percorso viene
    # confrontato senza la query.
    asset = static_files().get(handler.path.split("?", 1)[0])
    if asset is None:
        handler._send_json(404, {"error": "Pagina non trovata."})
        return
    try:
        with asset[0].open("rb") as page:
            body = page.read()
    except OSError:
        handler._send_json(500, {"error": "Interfaccia web non disponibile."})
        return
    handler.send_response(200)
    handler.send_header("Content-Type", asset[1])
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("X-Content-Type-Options", "nosniff")
    handler.send_header(
        "Content-Security-Policy",
        _content_security_policy(frame_origins or [], browser_url),
    )
    handler.end_headers()
    if not getattr(handler, "_head_only", False):
        handler.wfile.write(body)
