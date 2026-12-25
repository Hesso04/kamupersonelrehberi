"""
Kamu Personel Rehberi — YouTube Shorts (YouTube Data API v3) Yayıncısı
======================================================================
Mevcut 1080×1920 (9:16) H.264 + AAC sesli/telifsiz müzikli Reels MP4 hattını
ekstra bağımlılık gerektirmeden YouTube Shorts olarak yükler.
- Kimlik doğrulama: Google OAuth 2.0 Refresh Token (kalıcı kullanım için
  Google Cloud OAuth Consent Screen 'In Production' olmalıdır).
- Yükleme: 2 aşamalı Resumable Upload (videos.insert?uploadType=resumable).
- Bağımlılık: `requests` kuruluysa onu, yoksa stdlib `urllib.request` kullanır.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import requests  # type: ignore
except ImportError:
    requests = None

OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token"
YT_CHANNELS_URL = "https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true"
YT_RESUMABLE_UPLOAD_URL = (
    "https://www.googleapis.com/upload/youtube/v3/videos"
    "?uploadType=resumable&part=snippet,status"
)

ALLOWED_PRIVACY = {"public", "unlisted", "private"}
DEFAULT_PRIVACY = "public"
DEFAULT_CATEGORY_ID = "25"  # Haber ve Politika (News & Politics)

BASE_JOB_TAGS = [
    "Shorts",
    "Kamu Personel Alımı",
    "Memur Alımı",
    "KPSS",
    "Kamu Personel Rehberi",
    "Resmi İlan",
]
BASE_NEWS_TAGS = [
    "Shorts",
    "Kamu Haberleri",
    "Memur",
    "KPSS",
    "Kamu Personel Rehberi",
    "Gündem",
]


def _resolve_setting(key: str, default: str = "") -> str:
    val = (os.getenv(key) or "").strip()
    if val:
        return val
    try:
        from core.database import get_system_setting

        db_val = get_system_setting(key)
        if db_val:
            return str(db_val).strip()
    except Exception:
        pass
    return default


def _http_request(
    method: str,
    url: str,
    *,
    headers: Optional[Dict[str, str]] = None,
    data: Optional[bytes] = None,
    form_data: Optional[Dict[str, str]] = None,
    json_data: Optional[Dict[str, Any]] = None,
    timeout: int = 30,
) -> Tuple[int, Dict[str, str], str]:
    """`requests` varsa onu, yoksa stdlib `urllib.request` kullanarak (status, headers, text) döner."""
    req_headers: Dict[str, str] = dict(headers or {})
    body: Optional[bytes] = data
    if form_data is not None:
        body = urllib.parse.urlencode(form_data).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
    elif json_data is not None:
        body = json.dumps(json_data, ensure_ascii=False).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/json; charset=UTF-8")

    if requests is not None:
        resp = requests.request(
            method=method.upper(),
            url=url,
            headers=req_headers,
            data=body,
            timeout=timeout,
        )
        return resp.status_code, {k.lower(): v for k, v in resp.headers.items()}, resp.text

    req = urllib.request.Request(url, data=body, headers=req_headers, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw_text = resp.read().decode("utf-8", errors="replace")
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            return int(resp.status), resp_headers, raw_text
    except urllib.error.HTTPError as err:
        err_text = err.read().decode("utf-8", errors="replace") if err.fp else str(err)
        err_headers = {k.lower(): v for k, v in err.headers.items()} if err.headers else {}
        return int(err.code), err_headers, err_text


class YouTubeShortsPublisher:
    """YouTube Data API v3 üzerinden otomatik Shorts yükleyici."""

    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        refresh_token: Optional[str] = None,
        privacy_status: Optional[str] = None,
        category_id: Optional[str] = None,
    ):
        self.client_id = (client_id if client_id is not None else _resolve_setting("YOUTUBE_CLIENT_ID")).strip()
        self.client_secret = (
            client_secret if client_secret is not None else _resolve_setting("YOUTUBE_CLIENT_SECRET")
        ).strip()
        self.refresh_token = (
            refresh_token if refresh_token is not None else _resolve_setting("YOUTUBE_REFRESH_TOKEN")
        ).strip()

        raw_priv = (
            privacy_status if privacy_status is not None else _resolve_setting("YOUTUBE_PRIVACY_STATUS", DEFAULT_PRIVACY)
        ).strip().lower()
        self.privacy_status = raw_priv if raw_priv in ALLOWED_PRIVACY else DEFAULT_PRIVACY

        raw_cat = (
            category_id if category_id is not None else _resolve_setting("YOUTUBE_CATEGORY_ID", DEFAULT_CATEGORY_ID)
        ).strip()
        self.category_id = raw_cat or DEFAULT_CATEGORY_ID
        self._last_access_token = ""

    def _mask_secrets(self, text_in: Any) -> str:
        out = str(text_in or "")
        for sec in (self.client_secret, self.refresh_token, self._last_access_token):
            if sec and len(sec) >= 6:
                out = out.replace(sec, "***")
        return out

    def has_credentials(self) -> bool:
        return bool(self.client_id and self.client_secret and self.refresh_token)

    def refresh_access_token(self) -> Tuple[bool, str]:
        """OAuth 2.0 refresh_token ile yeni access_token üretir."""
        if not self.has_credentials():
            return (
                False,
                "YouTube OAuth bilgileri eksik (YOUTUBE_CLIENT_ID / YOUTUBE_CLIENT_SECRET / YOUTUBE_REFRESH_TOKEN).",
            )
        try:
            status, _, text_body = _http_request(
                "POST",
                OAUTH_TOKEN_URL,
                form_data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "refresh_token": self.refresh_token,
                    "grant_type": "refresh_token",
                },
                timeout=25,
            )
            try:
                payload = json.loads(text_body) if text_body else {}
            except Exception:
                payload = {}

            if status == 200 and payload.get("access_token"):
                self._last_access_token = str(payload["access_token"])
                return True, self._last_access_token

            err_code = str(payload.get("error") or "")
            err_desc = str(payload.get("error_description") or text_body[:180])
            if err_code == "invalid_grant":
                return (
                    False,
                    "YouTube token geçersiz veya süresi dolmuş (invalid_grant). "
                    "Google Cloud OAuth ekranının 'In Production' olduğundan emin olup "
                    "`python scripts/setup_youtube_oauth.py` ile yeni refresh token alın.",
                )
            return False, self._mask_secrets(f"OAuth token hatası (HTTP {status}): {err_code} {err_desc}".strip())
        except Exception as exc:
            return False, self._mask_secrets(f"OAuth bağlantı hatası: {exc}")

    def test_connection(self) -> Tuple[bool, str]:
        """Bağlı YouTube kanalının adını ve ID'sini doğrulayarak bağlantı testi yapar."""
        ok, tok_or_err = self.refresh_access_token()
        if not ok:
            return False, tok_or_err
        try:
            status, _, text_body = _http_request(
                "GET",
                YT_CHANNELS_URL,
                headers={"Authorization": f"Bearer {tok_or_err}"},
                timeout=20,
            )
            if status != 200:
                return False, self._mask_secrets(f"YouTube kanal sorgusu başarısız (HTTP {status}): {text_body[:180]}")
            data = json.loads(text_body) if text_body else {}
            items = data.get("items") or []
            if not items:
                return False, "Bu Google hesabında bağlı bir YouTube kanalı bulunamadı."
            ch = items[0]
            ch_id = str(ch.get("id") or "")
            ch_title = str((ch.get("snippet") or {}).get("title") or "Bilinmeyen Kanal")
            return True, f"YouTube bağlantısı başarılı: {ch_title} (Kanal ID: {ch_id}, gizlilik={self.privacy_status})"
        except Exception as exc:
            return False, self._mask_secrets(f"YouTube kanal testi hatası: {exc}")

    @staticmethod
    def _clean_text(value: str) -> str:
        cleaned = str(value or "").replace("<", "").replace(">", "")
        cleaned = re.sub(r"[ \t\r\f\v]+", " ", cleaned)
        return cleaned.strip()

    @staticmethod
    def _sanitize_tags(tags: List[str], max_total_chars: int = 450) -> List[str]:
        out: List[str] = []
        seen: set = set()
        total_len = 0
        for raw_t in tags:
            t = re.sub(r"[<>#]+", "", str(raw_t or "")).strip()
            t = re.sub(r"\s+", " ", t)[:40].strip()
            if not t:
                continue
            key = t.lower()
            if key in seen:
                continue
            cost = len(t) + (1 if out else 0)
            if total_len + cost > max_total_chars:
                break
            seen.add(key)
            out.append(t)
            total_len += cost
        return out

    @classmethod
    def build_shorts_metadata(
        cls,
        title: str,
        caption: str,
        portal_link: str,
        is_news: bool = False,
        extra_tags: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """YouTube Shorts için <=100 karakter başlıklı, #Shorts ve linkli metadata üretir."""
        base_title = cls._clean_text(title) or "Kamu Personel Rehberi Duyurusu"
        base_title = re.sub(r"\s*#shorts\b", "", base_title, flags=re.IGNORECASE).strip(" -|•")
        suffix = " #Shorts"
        max_head = 100 - len(suffix)
        if len(base_title) > max_head:
            trimmed = base_title[: max_head - 1].rstrip()
            if " " in trimmed and len(trimmed) > 30:
                trimmed = trimmed.rsplit(" ", 1)[0].rstrip(" -|•,.;:")
            base_title = f"{trimmed}…"
        final_title = f"{base_title}{suffix}"

        clean_caption = str(caption or "").replace("<", "").replace(">", "").strip()
        safe_link = str(portal_link or "https://kamupersonelrehberiniz.me/").strip()
        hashtags_line = (
            "#Shorts #KamuHaberleri #Memur #KPSS #KamuPersonelRehberi"
            if is_news
            else "#Shorts #KamuPersonelAlımı #KPSS #MemurAlımı #KamuPersonelRehberi"
        )

        footer = f"\n\n🌐 Resmi Kılavuz ve Başvuru Detayları:\n{safe_link}\n\n{hashtags_line}"
        body = clean_caption
        if safe_link in body:
            footer = f"\n\n{hashtags_line}"

        max_body = max(0, 4800 - len(footer))
        if len(body) > max_body:
            body = body[: max(0, max_body - 1)].rstrip() + "…"
        description = f"{body}{footer}".strip() if body else footer.strip()

        raw_tags = list(BASE_NEWS_TAGS if is_news else BASE_JOB_TAGS)
        if extra_tags:
            raw_tags.extend(extra_tags)
        tags = cls._sanitize_tags(raw_tags, max_total_chars=450)

        return {
            "title": final_title,
            "description": description[:4800],
            "tags": tags,
        }

    def upload_short(
        self,
        video_path: Path,
        title: str,
        description: str,
        tags: Optional[List[str]] = None,
        privacy_status: Optional[str] = None,
        category_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """MP4 dosyasını YouTube Data API v3 Resumable Upload ile Shorts olarak yükler."""
        path_obj = Path(video_path)
        if not path_obj.exists() or not path_obj.is_file():
            return {"ok": False, "error": f"Video dosyası bulunamadı: {path_obj}"}
        file_size = path_obj.stat().st_size
        if file_size <= 1000:
            return {"ok": False, "error": f"Video dosyası geçersiz veya çok küçük ({file_size} bayt)."}

        ok_tok, tok_or_err = self.refresh_access_token()
        if not ok_tok:
            return {"ok": False, "error": tok_or_err}

        safe_title = self._clean_text(title)
        if "#shorts" not in safe_title.lower():
            suffix = " #Shorts"
            max_head = 100 - len(suffix)
            if len(safe_title) > max_head:
                safe_title = safe_title[: max_head - 1].rstrip() + "…"
            safe_title = f"{safe_title}{suffix}"
        safe_title = safe_title[:100]

        safe_desc = str(description or "").replace("<", "").replace(">", "")[:4800]
        safe_tags = self._sanitize_tags(list(tags or BASE_JOB_TAGS), max_total_chars=450)

        eff_priv = (privacy_status or self.privacy_status).strip().lower()
        if eff_priv not in ALLOWED_PRIVACY:
            eff_priv = DEFAULT_PRIVACY
        eff_cat = (category_id or self.category_id).strip() or DEFAULT_CATEGORY_ID

        meta_body = {
            "snippet": {
                "title": safe_title,
                "description": safe_desc,
                "tags": safe_tags,
                "categoryId": eff_cat,
                "defaultLanguage": "tr",
                "defaultAudioLanguage": "tr",
            },
            "status": {
                "privacyStatus": eff_priv,
                "selfDeclaredMadeForKids": False,
            },
        }

        try:
            init_status, init_headers, init_text = _http_request(
                "POST",
                YT_RESUMABLE_UPLOAD_URL,
                headers={
                    "Authorization": f"Bearer {tok_or_err}",
                    "X-Upload-Content-Length": str(file_size),
                    "X-Upload-Content-Type": "video/mp4",
                },
                json_data=meta_body,
                timeout=30,
            )
            if init_status not in (200, 201):
                return {
                    "ok": False,
                    "error": self._mask_secrets(
                        f"YouTube upload başlatılamadı (HTTP {init_status}): {init_text[:180]}"
                    ),
                }

            upload_url = init_headers.get("location") or ""
            if not upload_url:
                return {"ok": False, "error": "YouTube resumable upload Location başlığı alınamadı."}

            video_bytes = path_obj.read_bytes()
            up_status, _, up_text = _http_request(
                "PUT",
                upload_url,
                headers={
                    "Authorization": f"Bearer {tok_or_err}",
                    "Content-Type": "video/mp4",
                    "Content-Length": str(file_size),
                },
                data=video_bytes,
                timeout=180,
            )
            if up_status not in (200, 201):
                return {
                    "ok": False,
                    "error": self._mask_secrets(
                        f"YouTube video yükleme hatası (HTTP {up_status}): {up_text[:180]}"
                    ),
                }

            up_payload = json.loads(up_text) if up_text else {}
            vid = str(up_payload.get("id") or "").strip()
            if not vid:
                return {"ok": False, "error": self._mask_secrets(f"YouTube video ID alınamadı: {up_text[:160]}")}

            return {
                "ok": True,
                "id": vid,
                "url": f"https://youtube.com/shorts/{vid}",
                "privacy_status": eff_priv,
                "title": safe_title,
            }
        except Exception as exc:
            return {"ok": False, "error": self._mask_secrets(f"YouTube yükleme istisnası: {exc}")}
