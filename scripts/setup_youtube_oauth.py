"""
Kamu Personel Rehberi — Tek Seferlik YouTube OAuth 2.0 Kurulum Yardımcısı
=========================================================================
Saf Python stdlib kullanır (ekstra pip paketi gerekmez).

Ön Koşul (Google Cloud Console):
  1. YouTube Data API v3 etkinleştirin.
  2. Google Auth Platform / OAuth Consent Screen ayarını 'External' ve
     yayın durumunu MUTLAKA 'In Production' yapın (Testing modunda refresh
     token 7 günde bir düşer; yalnızca kendi kanalınız için tam doğrulama şart değil).
  3. OAuth 2.0 Client ID (Desktop app veya Web application) oluşturun.
     Web application seçtiyseniz redirect URI olarak:
       http://localhost:8765/callback
     adresini ekleyin.

Kullanım:
  python scripts/setup_youtube_oauth.py --client-secrets-json client_secret.json
  veya:
  python scripts/setup_youtube_oauth.py --client-id "..." --client-secret "..."
  (--save-db verilirse anahtarları doğrudan Supabase system_settings tablosuna da yazar.)
"""

from __future__ import annotations

import argparse
import html
import json
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Dict, Optional, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

AUTH_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
CHANNELS_ENDPOINT = "https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true"
SCOPES = " ".join([
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
])


def _load_client_creds(args: argparse.Namespace) -> Tuple[str, str]:
    if args.client_secrets_json:
        raw = json.loads(Path(args.client_secrets_json).read_text(encoding="utf-8"))
        section = raw.get("installed") or raw.get("web") or raw
        cid = str(section.get("client_id") or "").strip()
        csec = str(section.get("client_secret") or "").strip()
        if not cid or not csec:
            raise ValueError("JSON dosyasında client_id veya client_secret bulunamadı.")
        return cid, csec

    cid = str(args.client_id or "").strip() or input("YOUTUBE_CLIENT_ID: ").strip()
    csec = str(args.client_secret or "").strip() or input("YOUTUBE_CLIENT_SECRET: ").strip()
    if not cid or not csec:
        raise ValueError("client_id ve client_secret boş olamaz.")
    return cid, csec


def _post_form(url: str, data: Dict[str, str]) -> Tuple[int, Dict[str, object]]:
    body = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace") if err.fp else str(err)
        try:
            return int(err.code), json.loads(raw)
        except Exception:
            return int(err.code), {"error": raw}


def _fetch_channel_info(access_token: str) -> Tuple[Optional[str], Optional[str]]:
    req = urllib.request.Request(
        CHANNELS_ENDPOINT,
        headers={"Authorization": f"Bearer {access_token}"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
            items = data.get("items") or []
            if not items:
                return None, None
            ch = items[0]
            return str((ch.get("snippet") or {}).get("title") or ""), str(ch.get("id") or "")
    except Exception:
        return None, None


def _wait_for_callback(port: int, expected_state: str) -> Tuple[Optional[str], Optional[str]]:
    result: Dict[str, Optional[str]] = {"code": None, "error": None}

    class CallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path != "/callback":
                self.send_response(404)
                self.end_headers()
                return
            qs = urllib.parse.parse_qs(parsed.query)
            err = (qs.get("error") or [None])[0]
            st = (qs.get("state") or [None])[0]
            code = (qs.get("code") or [None])[0]
            if err:
                result["error"] = err
                msg = f"Yetkilendirme iptal edildi/hata: {html.escape(err)}"
            elif st != expected_state:
                result["error"] = "state_mismatch"
                msg = "Güvenlik doğrulaması (state) eşleşmedi."
            elif code:
                result["code"] = code
                msg = "Yetkilendirme başarılı! Bu sekmeyi kapatıp terminale dönebilirsiniz."
            else:
                result["error"] = "missing_code"
                msg = "Yetki kodu (code) alınamadı."

            body = (
                "<!doctype html><html lang='tr'><head><meta charset='utf-8'>"
                "<title>YouTube OAuth</title></head><body style='font-family:sans-serif;padding:40px;'>"
                f"<h2>{msg}</h2></body></html>"
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            return

    server = HTTPServer(("127.0.0.1", port), CallbackHandler)
    try:
        while result["code"] is None and result["error"] is None:
            server.handle_request()
    finally:
        server.server_close()
    return result["code"], result["error"]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="YouTube Data API v3 için kalıcı OAuth 2.0 refresh token oluşturur."
    )
    parser.add_argument("--client-secrets-json", default="", help="Google Cloud'dan indirilen client_secret_*.json")
    parser.add_argument("--client-id", default="", help="OAuth 2.0 Client ID")
    parser.add_argument("--client-secret", default="", help="OAuth 2.0 Client Secret")
    parser.add_argument("--port", type=int, default=8765, help="Yerel callback portu (varsayılan: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="Tarayıcıyı otomatik açma, sadece link yazdır")
    parser.add_argument(
        "--save-db",
        action="store_true",
        help="Alınan anahtarları Supabase system_settings tablosuna da kaydet",
    )
    args = parser.parse_args()

    try:
        client_id, client_secret = _load_client_creds(args)
    except Exception as exc:
        print(f"❌ Hata: {exc}")
        return 1

    redirect_uri = f"http://localhost:{args.port}/callback"
    state = secrets.token_urlsafe(24)
    auth_params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": SCOPES,
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    auth_url = f"{AUTH_ENDPOINT}?{urllib.parse.urlencode(auth_params)}"

    print("\n⚠️  ÖNEMLİ HATIRLATMA:")
    print("    Google Cloud Console → Google Auth Platform / OAuth Consent Screen")
    print("    durumunun 'In Production' olduğundan emin olun. ('Testing' modundaki")
    print("    refresh token'lar 7 günde bir sona erer.)\n")
    print(f"🔗 Yetkilendirme URL'si ({redirect_uri} bekleniyor):\n{auth_url}\n")

    if not args.no_browser:
        try:
            webbrowser.open(auth_url)
        except Exception:
            pass

    code, err = _wait_for_callback(args.port, state)
    if err or not code:
        print(f"❌ Yetkilendirme başarısız: {err}")
        return 1

    status, tok_data = _post_form(
        TOKEN_ENDPOINT,
        {
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        },
    )
    refresh_token = str(tok_data.get("refresh_token") or "").strip()
    access_token = str(tok_data.get("access_token") or "").strip()
    if status != 200 or not refresh_token:
        print(f"❌ Refresh token alınamadı (HTTP {status}): {tok_data}")
        return 1

    ch_title, ch_id = _fetch_channel_info(access_token) if access_token else (None, None)
    print("\n✅ YouTube OAuth Yetkilendirmesi Başarılı!")
    if ch_title or ch_id:
        print(f"📺 Bağlı Kanal: {ch_title} (ID: {ch_id})")
    print("\nGitHub → Settings → Secrets and variables → Actions altına şu 3 değeri ekleyin:")
    print("-" * 72)
    print(f"YOUTUBE_CLIENT_ID={client_id}")
    print(f"YOUTUBE_CLIENT_SECRET={client_secret}")
    print(f"YOUTUBE_REFRESH_TOKEN={refresh_token}")
    print("-" * 72)

    if args.save_db:
        try:
            from core.database import set_system_setting

            set_system_setting("YOUTUBE_CLIENT_ID", client_id, is_secret=False)
            set_system_setting("YOUTUBE_CLIENT_SECRET", client_secret, is_secret=True)
            set_system_setting("YOUTUBE_REFRESH_TOKEN", refresh_token, is_secret=True)
            print("💾 Anahtarlar Supabase system_settings tablosuna da kaydedildi.")
        except Exception as db_exc:
            print(f"⚠️ DB kayıt uyarısı: {db_exc}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
