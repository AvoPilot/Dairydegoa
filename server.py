#!/usr/bin/env python3
"""Dairy de Goa web server: serves the site and the owner's admin API.

    python server.py            # serves on 0.0.0.0:8085
    python server.py 9000       # another port

Admin PIN: set DAIRY_ADMIN_PIN, or let the server create a random one in
.admin_pin on first run (that file is git-ignored). Open /admin.html to sign in.
"""
import hmac, json, os, re, secrets, sys, time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "slides.json"
CFG = ROOT / "data" / "config.json"
UPLOADS = ROOT / "img" / "uploads"
PIN_FILE = ROOT / ".admin_pin"
MAX_UPLOAD = 8 * 1024 * 1024
MAX_JSON = 256 * 1024
IMG_RE = re.compile(r"^img/(hd|uploads)/[A-Za-z0-9._-]+\.(jpg|png|webp)$")
LINK_RE = re.compile(r"^(#[a-z0-9-]*|https://[^\s]+|tel:\+?[0-9 ]+)$", re.I)
HIDDEN = {"server.py", ".admin_pin", "readme.md", ".gitignore"}
fails = {}  # ip -> (count, locked_until)


def load_pin():
    pin = os.environ.get("DAIRY_ADMIN_PIN")
    if pin:
        return pin
    if PIN_FILE.exists():
        return PIN_FILE.read_text().strip()
    pin = "".join(secrets.choice("0123456789") for _ in range(6))
    PIN_FILE.write_text(pin)
    print(f"[admin] created a new PIN in {PIN_FILE.name}")
    return pin


PIN = load_pin()


def clean(s, n):
    return str(s or "").strip()[:n]


def clean_slides(raw):
    if not isinstance(raw, list) or len(raw) > 12:
        raise ValueError("Provide a list of at most 12 slides")
    out = []
    for i, s in enumerate(raw):
        if not isinstance(s, dict):
            raise ValueError("Bad slide")
        img = clean(s.get("image"), 200)
        if not IMG_RE.match(img):
            raise ValueError(f"Slide {i + 1}: choose an uploaded or built-in image")
        link = clean((s.get("cta") or {}).get("link"), 300) or "#products"
        if not LINK_RE.match(link):
            raise ValueError(f"Slide {i + 1}: button link must start with #, https:// or tel:")
        stat = s.get("stat") or {}
        out.append({
            "id": clean(s.get("id"), 40) or secrets.token_hex(4),
            "visible": bool(s.get("visible", True)),
            "kicker": clean(s.get("kicker"), 40),
            "title": clean(s.get("title"), 90),
            "tag": clean(s.get("tag"), 24),
            "image": img,
            "focus": clean(s.get("focus"), 12) if re.match(r"^\d{1,3}% \d{1,3}%$", s.get("focus") or "") else "50% 50%",
            "stat": {"value": clean(stat.get("value"), 14), "label": clean(stat.get("label"), 70)},
            "usps": [clean(u, 80) for u in (s.get("usps") or [])[:5] if clean(u, 80)],
            "cta": {"label": clean((s.get("cta") or {}).get("label"), 30) or "Order now", "link": link},
            "accent": clean(s.get("accent"), 7) if re.match(r"^#[0-9a-fA-F]{6}$", s.get("accent") or "") else "#1741B5",
        })
    return out


def clean_cfg(c):
    if not isinstance(c, dict):
        raise ValueError("Bad settings")
    num = re.sub(r"\D", "", str(c.get("whatsapp") or ""))
    if num and not 8 <= len(num) <= 15:
        raise ValueError("WhatsApp number must be 8 to 15 digits including country code, e.g. 919876543210")
    return {"enabled": bool(c.get("enabled", True)), "whatsapp": num,
            "welcome": clean(c.get("welcome"), 200) or "Hi! Choose what you would like and send your order to us on WhatsApp.",
            "areas": clean(c.get("areas"), 300) or "Panjim, Mapusa, Margao, Vasco, Other"}


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def log_message(self, fmt, *args):
        if args and "/api/" in str(args[0]):
            super().log_message(fmt, *args)

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        if self.path.startswith("/api/") or self.path.endswith(".json"):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def authed(self):
        ip = self.client_address[0]
        cnt, until = fails.get(ip, (0, 0))
        if until > time.time():
            self.send_json({"error": "Too many wrong PINs. Try again in a minute."}, 429)
            return False
        given = self.headers.get("X-Admin-Pin", "")
        if hmac.compare_digest(given.encode(), PIN.encode()):
            fails.pop(ip, None)
            return True
        cnt += 1
        fails[ip] = (cnt, time.time() + 60 if cnt >= 5 else 0)
        time.sleep(0.8)
        self.send_json({"error": "Wrong PIN"}, 401)
        return False

    def read_body(self, limit):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > limit:
            self.send_json({"error": "Bad or too large request"}, 413)
            return None
        return self.rfile.read(n)

    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/api/ping":
            return self.send_json({"ok": True})
        if p == "/api/slides":
            try:
                return self.send_json(json.loads(DATA.read_text(encoding="utf-8")))
            except Exception:
                return self.send_json([])
        if p == "/api/config":
            try:
                return self.send_json(json.loads(CFG.read_text(encoding="utf-8")))
            except Exception:
                return self.send_json({"enabled": True, "whatsapp": ""})
        parts = [x for x in p.split("/") if x]
        if any(x.startswith(".") or x.lower() in HIDDEN or x.endswith(".py") for x in parts):
            return self.send_error(404)
        super().do_GET()

    def list_directory(self, path):
        self.send_error(403)

    def do_POST(self):
        p = self.path.split("?")[0]
        if p == "/api/check":
            if self.authed():
                self.send_json({"ok": True})
            return
        if p == "/api/slides":
            if not self.authed():
                return
            body = self.read_body(MAX_JSON)
            if body is None:
                return
            try:
                slides = clean_slides(json.loads(body))
            except (ValueError, json.JSONDecodeError) as e:
                return self.send_json({"error": str(e)}, 400)
            DATA.parent.mkdir(exist_ok=True)
            tmp = DATA.with_suffix(".tmp")
            tmp.write_text(json.dumps(slides, indent=2, ensure_ascii=False), encoding="utf-8")
            tmp.replace(DATA)
            return self.send_json({"ok": True, "count": len(slides)})
        if p == "/api/config":
            if not self.authed():
                return
            body = self.read_body(MAX_JSON)
            if body is None:
                return
            try:
                cfg = clean_cfg(json.loads(body))
            except (ValueError, json.JSONDecodeError) as e:
                return self.send_json({"error": str(e)}, 400)
            tmp = CFG.with_suffix(".tmp")
            tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
            tmp.replace(CFG)
            return self.send_json({"ok": True})
        if p == "/api/upload":
            if not self.authed():
                return
            body = self.read_body(MAX_UPLOAD)
            if body is None:
                return
            if body[:3] == b"\xff\xd8\xff":
                ext = "jpg"
            elif body[:8] == b"\x89PNG\r\n\x1a\n":
                ext = "png"
            elif body[:4] == b"RIFF" and body[8:12] == b"WEBP":
                ext = "webp"
            else:
                return self.send_json({"error": "Only JPG, PNG or WebP images"}, 415)
            UPLOADS.mkdir(parents=True, exist_ok=True)
            name = f"{int(time.time())}-{secrets.token_hex(3)}.{ext}"
            (UPLOADS / name).write_bytes(body)
            return self.send_json({"path": f"img/uploads/{name}"})
        self.send_error(404)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8085
    srv = ThreadingHTTPServer(("0.0.0.0", port), H)
    print(f"Dairy de Goa on http://0.0.0.0:{port}  (admin: /admin.html)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
