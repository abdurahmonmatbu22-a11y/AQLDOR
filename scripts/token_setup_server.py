"""Telegram tokenni chatda yozmasdan .env fayliga qo'yish uchun vaqtinchalik sahifa.

Ishlatish:
    python3 scripts/token_setup_server.py --port 8010

Sahifa faqat bir marta token qabul qiladi. Token logga yozilmaydi.
"""

from __future__ import annotations

import argparse
import os
import re
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT / ".env"
TOKEN_PATTERN = re.compile(r"^\d{8,10}:[A-Za-z0-9_-]{30,}$")


class SetupServer(ThreadingHTTPServer):
    def __init__(self, address: tuple[str, int], setup_key: str):
        super().__init__(address, SetupHandler)
        self.setup_key = setup_key
        self.setup_used = False


class SetupHandler(BaseHTTPRequestHandler):
    server: SetupServer

    def log_message(self, format: str, *args: object) -> None:
        # Token yoki form ma'lumotlari logga tushmasligi uchun faqat status yoziladi.
        print("Token setup so'rovi qabul qilindi.", flush=True)

    def _send(self, status: int, body: str, content_type: str = "text/html; charset=utf-8") -> None:
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        key = query.get("key", [""])[0]

        if parsed.path != "/" or key != self.server.setup_key or self.server.setup_used:
            self._send(404, "<h1>Sahifa topilmadi</h1>")
            return

        html = """<!doctype html>
<html lang="uz">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Aqldor bot token sozlamasi</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #f3f7f4; margin: 0; padding: 24px; }
    main { max-width: 520px; margin: 40px auto; background: white; padding: 28px; border-radius: 18px; box-shadow: 0 10px 30px #0001; }
    h1 { color: #16794a; margin-top: 0; }
    p { line-height: 1.5; color: #374151; }
    input { width: 100%; box-sizing: border-box; padding: 14px; border: 1px solid #cbd5e1; border-radius: 10px; font-size: 16px; }
    button { width: 100%; margin-top: 14px; padding: 14px; border: 0; border-radius: 10px; background: #16794a; color: white; font-size: 16px; font-weight: 700; cursor: pointer; }
    .note { font-size: 14px; color: #6b7280; }
  </style>
</head>
<body>
  <main>
    <h1>Aqldor bot tokeni</h1>
    <p>Tokenni pastdagi maydonga joylashtiring. U chatga yozilmaydi va faqat <code>.env</code> fayliga saqlanadi.</p>
    <form method="post" action="/save">
      <input type="hidden" name="key" value="__SETUP_KEY__">
      <input name="token" type="password" placeholder="123456789:AA..." autocomplete="off" required>
      <button type="submit">Tokenni saqlash</button>
    </form>
    <p class="note">Token BotFather → /token orqali olinadi. Sahifa faqat bir marta ishlatiladi.</p>
  </main>
</body>
</html>"""
        self._send(200, html.replace("__SETUP_KEY__", self.server.setup_key))

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/save" or self.server.setup_used:
            self._send(404, "<h1>Sahifa topilmadi</h1>")
            return

        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 4096:
            self._send(400, "<h1>Noto'g'ri so'rov</h1>")
            return

        form = parse_qs(self.rfile.read(length).decode("utf-8"))
        key = form.get("key", [""])[0]
        token = form.get("token", [""])[0].strip()

        if key != self.server.setup_key:
            self._send(404, "<h1>Sahifa topilmadi</h1>")
            return

        if not TOKEN_PATTERN.fullmatch(token):
            self._send(400, "<h1>Token formati noto'g'ri</h1><p>BotFather bergan tokenni to'liq joylashtiring.</p>")
            return

        if not ENV_PATH.exists():
            self._send(500, "<h1>.env fayli topilmadi</h1>")
            return

        text = ENV_PATH.read_text()
        new_text, replacements = re.subn(
            r"^TELEGRAM_BOT_TOKEN=.*$",
            f"TELEGRAM_BOT_TOKEN={token}",
            text,
            flags=re.M,
        )
        if replacements != 1:
            self._send(500, "<h1>.env faylidagi token qatori topilmadi</h1>")
            return

        temporary_path = ENV_PATH.with_suffix(".env.tmp")
        temporary_path.write_text(new_text)
        os.chmod(temporary_path, 0o600)
        temporary_path.replace(ENV_PATH)
        self.server.setup_used = True

        self._send(
            200,
            "<h1>Token muvaffaqiyatli saqlandi ✅</h1><p>Endi bu oynani yopishingiz va chatga «tayyor» deb yozishingiz mumkin.</p>",
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8010)
    args = parser.parse_args()

    setup_key = secrets.token_urlsafe(18)
    server = SetupServer(("0.0.0.0", args.port), setup_key)
    print(f"TOKEN_SETUP_PATH=/?key={setup_key}", flush=True)
    print("Token kutilmoqda... Token logga yozilmaydi.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
