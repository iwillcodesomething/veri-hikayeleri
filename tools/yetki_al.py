#!/usr/bin/env python3
"""Tek seferlik: YouTube için refresh token alır (Mac'te çalıştırılır, ek kurulum gerekmez).

Kullanım:
    python3 yetki_al.py

İstemci kimliği ve gizli anahtarı sorar (Google Cloud → Kimlik bilgileri → "Masaüstü uygulaması"
türündeki OAuth istemcisi), tarayıcıyı açar, siz kanalın bağlı olduğu Google hesabıyla izin
verirsiniz, refresh token ekrana yazılır. Token hiçbir yere kaydedilmez ve hiçbir yere gönderilmez;
yalnız GitHub'daki YT_REFRESH_TOKEN sırrına yapıştırılır.
"""
from __future__ import annotations

import base64
import getpass
import hashlib
import http.server
import json
import secrets
import sys
import threading
import urllib.parse
import urllib.request
import webbrowser

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
SCOPES = (
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
)


def pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)[:96]
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return verifier, challenge


def auth_url(client_id: str, redirect: str, state: str, challenge: str) -> str:
    return AUTH_URL + "?" + urllib.parse.urlencode({
        "client_id": client_id,
        "redirect_uri": redirect,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent",  # her seferinde refresh token verilsin
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    })


def exchange(client_id: str, client_secret: str, code: str, redirect: str, verifier: str, opener=None) -> dict:
    body = urllib.parse.urlencode({
        "client_id": client_id, "client_secret": client_secret, "code": code, "redirect_uri": redirect,
        "grant_type": "authorization_code", "code_verifier": verifier,
    }).encode()
    req = urllib.request.Request(TOKEN_URL, data=body, method="POST",
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    with (opener or urllib.request.urlopen)(req) as r:
        return json.loads(r.read().decode())


class _Handler(http.server.BaseHTTPRequestHandler):
    result: dict = {}

    def do_GET(self):  # noqa: N802
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
        if "code" not in q and "error" not in q:
            self.send_response(404)
            self.end_headers()
            return
        _Handler.result = q
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write("<p>Tamam. Bu sekmeyi kapatıp terminale dönebilirsiniz.</p>".encode())

    def log_message(self, *a):
        pass


def main() -> int:
    print("YouTube yetkisi (tek seferlik). Değerler yalnız bu bilgisayarda kalır.\n")
    client_id = input("İstemci kimliği (Client ID): ").strip()
    client_secret = getpass.getpass("İstemci gizli anahtarı (Client secret, ekranda görünmez): ").strip()
    server = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    redirect = f"http://127.0.0.1:{server.server_port}/"
    verifier, challenge = pkce_pair()
    state = secrets.token_urlsafe(16)
    url = auth_url(client_id, redirect, state, challenge)
    threading.Thread(target=server.handle_request, daemon=True).start()
    print("\nTarayıcı açılıyor. Açılmazsa bu adresi tarayıcıya yapıştırın:\n" + url + "\n")
    webbrowser.open(url)
    print("Google'da kanalın bağlı olduğu hesabı seçin. 'Google bu uygulamayı doğrulamadı' uyarısı çıkarsa:")
    print("'Gelişmiş' → '... uygulamasına git (güvenli değil)' → iki izin kutusunu da işaretleyip 'Devam'.\n")
    while not _Handler.result:
        threading.Event().wait(0.5)
    res = _Handler.result
    server.server_close()
    if res.get("state") != state:
        print("HATA: güvenlik denetimi tutmadı (state). Yeniden deneyin.")
        return 1
    if "error" in res:
        print("HATA: Google izin vermedi:", res["error"])
        return 1
    tok = exchange(client_id, client_secret, res["code"], redirect, verifier)
    if "refresh_token" not in tok:
        print("HATA: refresh token gelmedi. myaccount.google.com/permissions'tan uygulamanın erişimini kaldırıp yeniden deneyin.")
        return 1
    granted = set(tok.get("scope", "").split())
    missing = [s for s in SCOPES if s not in granted]
    if missing:
        print("UYARI: şu izinler verilmedi, ilgili özellik çalışmaz:", ", ".join(missing))
    print("\nYT_REFRESH_TOKEN (GitHub sırrına yapıştırın, başka yerde paylaşmayın):\n")
    print(tok["refresh_token"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
