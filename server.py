"""
Simple web server using ONLY Python's standard library (no Flask, no pip install).

    python server.py      then open  http://localhost:8000
"""
import json
import mimetypes
import os
import secrets
import sqlite3
import threading
import time
import webbrowser
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

import config
import engine
from repo import make_repo
from security import check_password

repo = make_repo()
repo.ensure_seeded()

STATIC = os.path.join(config.BASE_DIR, "static")
INDEX = os.path.join(config.BASE_DIR, "templates", "index.html")
SESSIONS = {}          # sid -> {"state": {...}, "student": roll_no or None}
FAILS = {}             # (ip, roll) -> [count, first_time]
LOCK = threading.Lock()


def locked(key):
    rec = FAILS.get(key)
    if not rec:
        return False
    if time.time() - rec[1] > config.LOGIN_LOCK_SECONDS:
        FAILS.pop(key, None)
        return False
    return rec[0] >= config.LOGIN_MAX_FAILS


class Handler(BaseHTTPRequestHandler):
    server_version = "SJCBot/1.0"

    def log_message(self, fmt, *args):            # keep the terminal quiet
        pass

    # ---------------------------------------------------------------- helpers
    def session(self):
        cookie = SimpleCookie(self.headers.get("Cookie", ""))
        sid = cookie["sid"].value if "sid" in cookie else None
        with LOCK:
            if sid not in SESSIONS:
                if len(SESSIONS) > 5000:
                    SESSIONS.clear()
                sid = secrets.token_urlsafe(24)
                SESSIONS[sid] = {"state": {}, "student": None}
                self.new_sid = sid
            return SESSIONS[sid]

    def send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        if self.new_sid:
            self.send_header("Set-Cookie", f"sid={self.new_sid}; HttpOnly; SameSite=Lax; Path=/")
        self.end_headers()
        self.wfile.write(data)

    def read_json(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 10_000:
                return {}
            return json.loads(self.rfile.read(n) or b"{}")
        except (ValueError, TypeError):
            return {}

    def send_file(self, path):
        if not os.path.isfile(path):
            return self.send(404, {"error": "not_found"})
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        with open(path, "rb") as f:
            self.send(200, f.read(), ctype)

    # ---------------------------------------------------------------- routes
    def do_GET(self):
        self.new_sid = None
        sess = self.session()
        path = urlparse(self.path).path
        try:
            if path in ("/", "/index.html"):
                return self.send_file(INDEX)
            if path.startswith("/static/"):
                full = os.path.realpath(os.path.join(STATIC, unquote(path[len("/static/"):])))
                if not full.startswith(os.path.realpath(STATIC) + os.sep):      # block ../ tricks
                    return self.send(404, {"error": "not_found"})
                return self.send_file(full)
            if path == "/api/locations":
                return self.send(200, repo.locations())
            if path == "/api/me":
                roll = sess["student"]
                student = repo.student(roll) if roll else None
                return self.send(200, {"logged_in": bool(student), "student": student})
            if path == "/api/health":
                repo.ping()
                return self.send(200, {"status": "ok", "database": "sqlite"})
            return self.send(404, {"error": "not_found"})
        except sqlite3.Error:
            return self.send(503, {"error": "database_unavailable"})

    def do_POST(self):
        self.new_sid = None
        sess = self.session()
        path = urlparse(self.path).path
        data = self.read_json()
        try:
            if path == "/api/chat":
                message = str(data.get("message") or "").strip()[:300]
                lang = data.get("lang") if data.get("lang") in ("en", "ta") else "en"
                if not message:
                    return self.send(400, {"error": "empty_message"})
                reply, new_state = engine.respond(message, lang, sess["state"], repo,
                                                  logged_in_roll=sess["student"],
                                                  results_enabled=config.RESULTS_ENABLED)
                sess["state"] = new_state
                return self.send(200, reply)

            if path == "/api/login":
                roll = str(data.get("roll_no") or "").strip().upper()[:20]
                password = str(data.get("password") or "")
                key = (self.client_address[0], roll)
                if locked(key):
                    return self.send(429, {"ok": False, "message": "Too many wrong attempts. Try again in a few minutes."})
                student = repo.student_with_hash(roll) if roll else None
                if not student or not check_password(student.get("password_hash", ""), password):
                    rec = FAILS.setdefault(key, [0, time.time()])
                    rec[0] += 1
                    return self.send(401, {"ok": False, "message": "Wrong user ID or password."})
                FAILS.pop(key, None)
                sess["student"] = student["roll_no"]
                student.pop("password_hash", None)
                return self.send(200, {"ok": True, "student": student})

            if path == "/api/logout":
                sess["student"] = None
                return self.send(200, {"ok": True})

            return self.send(404, {"error": "not_found"})
        except sqlite3.Error:
            return self.send(503, {"error": "database_unavailable"})


def main():
    server = ThreadingHTTPServer((config.HOST, config.PORT), Handler)
    url = f"http://localhost:{config.PORT}"
    print(f"\n  Chatbot is running ->  {url}\n  (press Ctrl+C to stop)\n")
    if os.getenv("NO_BROWSER") != "1":
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
