"""YouTube Data API v3 ve YouTube Analytics API için küçük istemci.

Bağımlılık yok: istekler urllib ile gider. Testlerde `Transport` sahte bir
sınıfla değiştirilir, böylece Google'a hiç bağlanmadan bütün akış denenir.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

TOKEN_URL = "https://oauth2.googleapis.com/token"
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3"
ANALYTICS = "https://youtubeanalytics.googleapis.com/v2/reports"
TOKENINFO = "https://oauth2.googleapis.com/tokeninfo"

# youtube.force-ssl: yükleme, küçük resim, altyazı ve okuma (videos.insert, thumbnails.set,
# captions.insert, channels/playlistItems/videos.list). yt-analytics.readonly: izlenme raporu.
SCOPES = (
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
)

ENV_NAMES = ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")
# Aynı Google projesinden yönetilen kanallar: kanal adı → refresh token sırrı (istemci kimliği/anahtarı ortak).
KANAL_TOKENLARI = {"ana": "YT_REFRESH_TOKEN", "global": "YT_REFRESH_TOKEN_GLOBAL"}
RETRY_STATUSES = {500, 502, 503, 504}


class ApiError(RuntimeError):
    def __init__(self, status: int, body: bytes, where: str):
        self.status = status
        self.body = body
        self.where = where
        try:
            err = json.loads(body.decode("utf-8") or "{}").get("error", {})
        except (ValueError, UnicodeDecodeError, AttributeError):
            err = {}
        if isinstance(err, dict):
            reasons = [e.get("reason", "") for e in err.get("errors", []) if isinstance(e, dict)]
            self.reason = reasons[0] if reasons else str(err.get("status", ""))
            self.message = str(err.get("message", ""))
        else:  # OAuth token uç noktası: {"error": "invalid_grant", ...}
            self.reason = str(err)
            self.message = ""
        super().__init__(f"{where}: HTTP {status} {self.reason} {self.message}".strip())


class MissingCredentials(RuntimeError):
    pass


@dataclass
class Response:
    status: int
    headers: dict
    body: bytes

    def json(self):
        return json.loads(self.body.decode("utf-8")) if self.body else {}


class Transport:
    """Gerçek HTTP. `request` yönlendirme izlemez; 308 dahil her durumu olduğu gibi döndürür."""

    def request(self, method: str, url: str, headers: dict, body: bytes | None) -> Response:
        req = urllib.request.Request(url, data=body, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return Response(r.status, {k.lower(): v for k, v in r.headers.items()}, r.read())
        except urllib.error.HTTPError as e:
            return Response(e.code, {k.lower(): v for k, v in (e.headers or {}).items()}, e.read() or b"")


@dataclass
class Credentials:
    client_id: str
    client_secret: str
    refresh_token: str
    kanal: str = "ana"

    @classmethod
    def from_env(cls, env=None, kanal: str | None = None) -> "Credentials":
        """`kanal` (ya da YT_KANAL): "ana" (varsayılan, YT_REFRESH_TOKEN) ya da "global" (YT_REFRESH_TOKEN_GLOBAL)."""
        env = os.environ if env is None else env
        kanal = kanal or env.get("YT_KANAL") or "ana"
        if kanal not in KANAL_TOKENLARI:
            raise MissingCredentials(f"Bilinmeyen kanal: {kanal!r} ({', '.join(KANAL_TOKENLARI)})")
        names = ("YT_CLIENT_ID", "YT_CLIENT_SECRET", KANAL_TOKENLARI[kanal])
        missing = [n for n in names if not env.get(n)]
        if missing:
            raise MissingCredentials("Eksik ortam değişkeni: " + ", ".join(missing)
                                     + " (değerler GitHub'da depo sırları olarak tutulur; bkz. docs/YAYIN-KURULUM.md)")
        return cls(env["YT_CLIENT_ID"], env["YT_CLIENT_SECRET"], env[names[2]], kanal)

    def __repr__(self) -> str:  # sırlar yanlışlıkla günlüğe düşmesin
        return "Credentials(<gizli>)"


@dataclass
class Client:
    creds: Credentials
    transport: Transport = field(default_factory=Transport)
    sleep: callable = time.sleep
    _token: str | None = None
    _expires: float = 0.0

    # --- OAuth ---
    def token(self, force: bool = False) -> str:
        if force or not self._token or time.time() > self._expires - 60:
            body = urllib.parse.urlencode({
                "client_id": self.creds.client_id,
                "client_secret": self.creds.client_secret,
                "refresh_token": self.creds.refresh_token,
                "grant_type": "refresh_token",
            }).encode()
            r = self.transport.request("POST", TOKEN_URL, {"Content-Type": "application/x-www-form-urlencoded"}, body)
            if r.status != 200:
                err = ApiError(r.status, r.body, "token yenileme")
                if err.reason == "invalid_grant":
                    err.args = ("token yenileme: refresh token geçersiz ya da süresi dolmuş (uygulama 'Testing' "
                                "durumundaysa 7 günde düşer; bkz. docs/YAYIN-KURULUM.md, adım 3 ve 5)",)
                raise err
            data = r.json()
            self._token = data["access_token"]
            self._expires = time.time() + int(data.get("expires_in", 3600))
        return self._token

    # --- genel çağrı ---
    def call(self, method: str, url: str, params: dict | None = None, json_body=None, data: bytes | None = None,
             headers: dict | None = None, where: str = "", ok=(200, 201, 204), retries: int = 5) -> Response:
        if params:
            url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
        hdrs = dict(headers or {})
        body = data
        if json_body is not None:
            body = json.dumps(json_body, ensure_ascii=False).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json; charset=UTF-8")
        refreshed = False
        for attempt in range(retries + 1):
            hdrs["Authorization"] = "Bearer " + self.token()
            r = self.transport.request(method, url, hdrs, body)
            if r.status in ok:
                return r
            if r.status == 401 and not refreshed:
                self.token(force=True)
                refreshed = True
                continue
            if (r.status in RETRY_STATUSES or r.status == 429) and attempt < retries:
                self.sleep(min(60, 2 ** attempt))
                continue
            raise ApiError(r.status, r.body, where or f"{method} {url.split('?')[0]}")
        raise ApiError(r.status, r.body, where)

    def granted_scopes(self) -> set[str]:
        """Token'a gerçekten verilen izinler (Google tokeninfo)."""
        tok = self.token()
        r = self.transport.request("GET", TOKENINFO + "?" + urllib.parse.urlencode({"access_token": tok}), {}, None)
        if r.status != 200:
            raise ApiError(r.status, r.body, "tokeninfo")
        return set(r.json().get("scope", "").split())

    def get(self, url: str, params: dict, where: str = "") -> dict:
        return self.call("GET", url, params=params, where=where).json()
