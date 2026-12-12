"""Standalone local LPIC coach, using only the Python standard library."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
import json
import os
from urllib.parse import urlsplit, parse_qs

import cards
import course
import practice

ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = int(os.environ.get("LPIC_COACH_PORT", "8766"))
LOCK = Lock()


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, value):
        self.send_body(status, json.dumps(value, ensure_ascii=False).encode(),
                       "application/json; charset=utf-8")

    def send_body(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path)
        if path.path == "/api/practice":
            try:
                self.send_json(200, practice.public_state(parse_qs(path.query).get("exercise", [None])[0]))
            except ValueError as error:
                self.send_json(404, {"error": str(error)})
        elif path.path == "/api/practice/export":
            self.send_json(200, practice.read_data())
        elif path.path == "/api/cards":
            self.send_json(200, cards.read_cards())
        elif path.path in {"/api/course", "/api/course/report"}:
            try:
                state = course.public_state(parse_qs(path.query).get("stage", [None])[0])
                if path.path.endswith("/report"):
                    report = state["record"].get("report")
                    self.send_json(200 if report else 404, report or {"error": "گزارش هنوز آماده نیست"})
                else:
                    self.send_json(200, state)
            except ValueError as error:
                self.send_json(404, {"error": str(error)})
        elif self.path == "/api/course/export":
            self.send_json(200, course.read_progress())
        elif path.path in {"/", "/index.html", "/exercise.html"}:
            self.send_body(200, (ROOT / "pages" / "index.html").read_bytes(),
                           "text/html; charset=utf-8")
        elif path.path == "/catalog.html":
            self.send_body(200, (ROOT / "pages" / "catalog.html").read_bytes(),
                           "text/html; charset=utf-8")
        elif path.path == "/cards.html":
            self.send_body(200, (ROOT / "pages" / "cards.html").read_bytes(),
                           "text/html; charset=utf-8")
        elif path.path == "/archive.html":
            self.send_body(200, (ROOT / "pages" / "archive.html").read_bytes(),
                           "text/html; charset=utf-8")
        elif path.path == "/catalog.mjs":
            self.send_body(200, (ROOT / "pages" / "catalog.mjs").read_bytes(),
                           "text/javascript; charset=utf-8")
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path not in {"/api/cards/save", "/api/cards/delete", "/api/practice/open", "/api/practice/attempt", "/api/practice/status", "/api/course/draft", "/api/course/submit", "/api/course/answer", "/api/course/feedback"}:
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 131072:
                raise ValueError("اندازهٔ درخواست نامعتبر است")
            if self.path.startswith("/api/cards/") and self.headers.get_content_type() != "application/json":
                raise ValueError("فرمت درخواست نامعتبر است.")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("دادهٔ نامعتبر")
            with LOCK:
                if self.path == "/api/practice/attempt":
                    result = practice.submit(payload)
                elif self.path == "/api/practice/open":
                    result = practice.open_exercise(payload.get("exercise_id"))
                elif self.path == "/api/practice/status":
                    result = practice.set_status(payload)
                elif self.path == "/api/cards/save":
                    result = cards.save_card(payload)
                elif self.path == "/api/cards/delete":
                    result = cards.delete_card(payload.get("id"))
                else:
                    result = course.update(payload, self.path.rsplit("/", 1)[-1])
            self.send_json(200, result)
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
        except OSError:
            self.send_json(500, {"error": "ذخیره در فایل انجام نشد."})


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"مربی LPIC: http://{HOST}:{PORT}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
