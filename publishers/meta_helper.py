import re
import os
import time
from pathlib import Path
from typing import Dict, Any, Optional, Tuple, List
from datetime import datetime
import requests
from loguru import logger

from config.settings import settings


class MetaHelper:
    """
    Meta Graph API (Instagram Business & Facebook Pages) Entegrasyon Asistanı.
    - Token canlılık, geçerlilik ve son kullanma tarihi tespiti
    - User Token'dan otomatik Page Access Token çözümleme
    - Sayfaya bağlı Instagram Business hesaplarını otomatik keşfetme
    - 60 Günlük / Kalıcı Long-Lived Token dönüştürücü
    - Multi-Host Görsel Köprüsü (Instagram için kesintisiz CDN yükleme)
    """

    API_VERSION = "v19.0"
    BASE_URL = f"https://graph.facebook.com/{API_VERSION}"

    @classmethod
    def diagnose_token(cls, token: Optional[str]) -> Dict[str, Any]:
        """
        Herhangi bir Meta Access Token'ın durumunu, süresini ve geçerliliğini test eder.
        """
        if not token or not token.strip():
            return {
                "is_valid": False,
                "is_configured": False,
                "status_code": "EMPTY",
                "message": "Token tanımlanmamış.",
                "type": None,
                "expires_at": None,
                "scopes": []
            }

        token = token.strip()
        url = f"{cls.BASE_URL}/me"
        params = {"fields": "id,name", "access_token": token}

        try:
            r = requests.get(url, params=params, timeout=12)
            if r.status_code == 200:
                data = r.json()
                return {
                    "is_valid": True,
                    "is_configured": True,
                    "status_code": "ACTIVE",
                    "user_id": data.get("id"),
                    "name": data.get("name"),
                    "message": f"Token Aktif! Hesap: {data.get('name', 'Bilinmeyen')}",
                    "type": "USER"
                }
            else:
                err_data = {}
                try:
                    err_data = r.json().get("error", {})
                except Exception:
                    pass

                err_msg = err_data.get("message", r.text)
                err_code = err_data.get("code")
                err_subcode = err_data.get("error_subcode")

                is_expired = (
                    err_code == 190
                    or err_subcode == 463
                    or "expired" in err_msg.lower()
                    or "session has expired" in err_msg.lower()
                )

                # Süre bitiş tarihini mesajdan regex ile çek (Varsa: Monday, 05-Oct-26 09:00:00 PDT)
                exp_date_match = re.search(r"expired on ([^.]+)", err_msg, re.IGNORECASE)
                exp_str = exp_date_match.group(1).strip() if exp_date_match else None

                if is_expired:
                    msg = (
                        f"[UYARI] Meta Erisim Belirtecinin (Access Token) suresi dolmus! "
                        f"(Bitis: {exp_str or 'Az once'}). Meta for Developers panelinden yeni bir belirtec aliniz."
                    )
                    return {
                        "is_valid": False,
                        "is_configured": True,
                        "status_code": "EXPIRED",
                        "error_code": err_code,
                        "error_subcode": err_subcode,
                        "message": msg,
                        "raw_error": err_msg,
                        "expired_on": exp_str
                    }
                else:
                    return {
                        "is_valid": False,
                        "is_configured": True,
                        "status_code": "ERROR",
                        "error_code": err_code,
                        "error_subcode": err_subcode,
                        "message": f"Meta API Hatası (Kod {err_code}): {err_msg}",
                        "raw_error": err_msg
                    }
        except Exception as e:
            return {
                "is_valid": False,
                "is_configured": True,
                "status_code": "NETWORK_ERROR",
                "message": f"Meta sunucularına bağlanılamadı: {str(e)}",
                "raw_error": str(e)
            }

    @classmethod
    def resolve_page_access_token(cls, token: str, page_id: str) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Kullanıcı belirtecinden Facebook Sayfası için kalıcı veya geçerli Page Access Token üretir/alır.
        Dönüş: (Başarılı mı, Page Token, Sayfa Adı veya Hata Mesajı)
        """
        if not token or not page_id:
            return False, None, "Token veya Sayfa ID eksik."

        # 1. Önce doğrudan sayfa ID'sinden page token iste
        url = f"{cls.BASE_URL}/{page_id}"
        params = {"fields": "access_token,name,link", "access_token": token}

        try:
            r = requests.get(url, params=params, timeout=12)
            if r.status_code == 200:
                data = r.json()
                page_token = data.get("access_token")
                page_name = data.get("name", "Facebook Sayfası")
                if page_token:
                    return True, page_token, page_name
                # Eğer access_token dönmediyse ama 200 döndüyse, mevcut token zaten bir Page Token olabilir!
                return True, token, page_name
        except Exception as e:
            logger.debug(f"Direct page token sorgu hatası: {e}")

        # 2. Alternatif: /me/accounts üzerinden sayfaları tara
        try:
            acc_url = f"{cls.BASE_URL}/me/accounts"
            r_acc = requests.get(acc_url, params={"access_token": token}, timeout=12)
            if r_acc.status_code == 200:
                pages = r_acc.json().get("data", [])
                for p in pages:
                    if str(p.get("id")) == str(page_id):
                        return True, p.get("access_token"), p.get("name")
                if pages:
                    # İlk sayfayı alternatif olarak sun
                    p0 = pages[0]
                    return True, p0.get("access_token"), f"{p0.get('name')} (ID: {p0.get('id')})"
        except Exception as ae:
            logger.debug(f"/me/accounts sorgu hatası: {ae}")

        return False, None, "Sayfa Erişim Belirteci alınamadı. 'pages_manage_posts' veya 'pages_read_engagement' izninin açık olduğundan emin olun."

    @classmethod
    def discover_connected_assets(cls, token: str) -> Dict[str, Any]:
        """
        Verilen belirtece bağlı tüm Facebook Sayfalarını ve Instagram Business hesaplarını otomatik bulur.
        Kullanıcının manuel ID arama zahmetini ortadan kaldırır!
        """
        result = {"pages": [], "instagram_accounts": [], "error": None}
        if not token:
            result["error"] = "Token boş."
            return result

        try:
            url = f"{cls.BASE_URL}/me/accounts"
            params = {
                "fields": "id,name,access_token,instagram_business_account{id,username,name,profile_picture_url}",
                "access_token": token
            }
            r = requests.get(url, params=params, timeout=15)
            if r.status_code == 200:
                data = r.json().get("data", [])
                for item in data:
                    page_info = {
                        "id": item.get("id"),
                        "name": item.get("name"),
                        "page_token": item.get("access_token"),
                    }
                    result["pages"].append(page_info)

                    ig_acc = item.get("instagram_business_account")
                    if ig_acc:
                        result["instagram_accounts"].append({
                            "id": ig_acc.get("id"),
                            "username": ig_acc.get("username"),
                            "name": ig_acc.get("name"),
                            "page_id": item.get("id"),
                            "page_name": item.get("name")
                        })
            else:
                result["error"] = r.text
        except Exception as e:
            result["error"] = str(e)

        return result

    @classmethod
    def exchange_to_long_lived_token(
        cls,
        short_token: str,
        app_id: str,
        app_secret: str
    ) -> Tuple[bool, str, Optional[str]]:
        """
        Kısa ömürlü (1-2 saatlik) belirteci 60 günlük veya kalıcı Meta belirtecine dönüştürür.
        """
        if not short_token or not app_id or not app_secret:
            return False, "Kısa ömürlü Token, App ID ve App Secret alanları zorunludur.", None

        url = f"{cls.BASE_URL}/oauth/access_token"
        params = {
            "grant_type": "fb_exchange_token",
            "client_id": app_id.strip(),
            "client_secret": app_secret.strip(),
            "fb_exchange_token": short_token.strip()
        }

        try:
            r = requests.get(url, params=params, timeout=15)
            if r.status_code == 200:
                data = r.json()
                new_token = data.get("access_token")
                expires_in = data.get("expires_in", 5184000)  # ~60 gün
                days = int(expires_in) // 86400
                return True, f"Tebrikler! Belirteç başarıyla {days} günlük uzun ömürlü belirtece dönüştürüldü.", new_token
            else:
                err_msg = r.json().get("error", {}).get("message", r.text)
                return False, f"Dönüştürme Hatası: {err_msg}", None
        except Exception as e:
            return False, f"Bağlantı Hatası: {str(e)}", None

    @classmethod
    def verify_public_media_url(cls, url: str, expect_prefix: str = "image/") -> bool:
        """URL'nin gerçekten HTTP 200 ve beklenen medya Content-Type döndüğünü doğrular (404 HTML koruma)."""
        u = str(url or "").strip()
        if not u.startswith("http"):
            return False
        try:
            r = requests.head(u, allow_redirects=True, timeout=10)
            if r.status_code == 405:
                r = requests.get(u, stream=True, allow_redirects=True, timeout=10)
                r.close()
            if r.status_code != 200:
                return False
            ct = (r.headers.get("content-type") or "").lower()
            if expect_prefix and expect_prefix not in ct and "octet-stream" not in ct:
                return False
            return True
        except Exception:
            return False

    @classmethod
    def upload_via_facebook_cdn(
        cls,
        image_path: Path,
        fb_token: str = "",
        fb_page_id: str = "",
    ) -> Tuple[Optional[str], str]:
        """
        Görseli Facebook Graph API'ye geçici/yayınlanmamış fotoğraf (published=false, temporary=true)
        olarak yükleyip Meta'nın kendi scontent-*.fbcdn.net CDN bağlantısını döndürür.
        3. parti host (Catbox/Uguu) kesintilerinden ve IP engellerinden %100 bağımsızdır.
        """
        if not image_path or not image_path.exists():
            return None, "Dosya bulunamadı"
        if image_path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
            return None, "Sadece görseller için geçerli"
        tok = (fb_token or os.getenv("FACEBOOK_ACCESS_TOKEN") or settings.get_dynamic("FACEBOOK_ACCESS_TOKEN") or "").strip()
        pid = (fb_page_id or os.getenv("FACEBOOK_PAGE_ID") or settings.get_dynamic("FACEBOOK_PAGE_ID") or "").strip()
        if not tok or not pid:
            return None, "FB token/page_id eksik"
        try:
            ok_pt, page_tok, _ = cls.resolve_page_access_token(tok, pid)
            eff_tok = page_tok if (ok_pt and page_tok) else tok
            with open(image_path, "rb") as f:
                r_up = requests.post(
                    f"{cls.BASE_URL}/{pid}/photos",
                    data={"published": "false", "temporary": "true", "access_token": eff_tok},
                    files={"source": f},
                    timeout=25,
                )
            if r_up.status_code not in (200, 201):
                return None, f"FB temp upload HTTP {r_up.status_code}"
            photo_id = r_up.json().get("id")
            if not photo_id:
                return None, "FB photo_id dönmedi"
            r_meta = requests.get(
                f"{cls.BASE_URL}/{photo_id}",
                params={"fields": "images", "access_token": eff_tok},
                timeout=15,
            )
            if r_meta.status_code == 200:
                imgs = r_meta.json().get("images") or []
                if imgs:
                    best = max(imgs, key=lambda x: int(x.get("width") or 0) * int(x.get("height") or 0))
                    src = str(best.get("source") or "").strip()
                    if src.startswith("http"):
                        logger.info(f"[Medya Köprüsü 0: Meta fbcdn] Başarılı: {src[:80]}...")
                        return src, "Meta fbcdn (Native)"
            return None, "FB photo CDN URL okunamadı"
        except Exception as e:
            logger.warning(f"[Medya Köprüsü 0: Meta fbcdn] Başarısız: {e}")
            return None, str(e)[:120]

    @classmethod
    def create_and_upload_ig_reels_resumable(
        cls,
        ig_account_id: str,
        ig_token: str,
        video_path: Path,
        caption: str,
        share_to_feed: bool = True,
        thumb_offset: int = 0,
    ) -> Tuple[Optional[str], str]:
        """
        Instagram Graph API Native Resumable Upload (rupload.facebook.com):
        3. parti dosya hostlarına (Catbox/Uguu/tmpfiles) hiç ihtiyaç duymadan
        yerel MP4 baytlarını doğrudan Meta'nın kendi sunucusuna yükler ve container ID döndürür.
        thumb_offset=0 ile Frame-0 kapak görseli Reels & profil ızgarası kapağı olarak kilitlenir.
        """
        if not ig_account_id or not ig_token:
            return None, "Instagram token veya hesap ID eksik"
        if not video_path or not video_path.exists():
            return None, "Reels MP4 dosyası yerel diskte bulunamadı"
        file_size = video_path.stat().st_size
        if file_size < 1024:
            return None, f"Reels MP4 boyutu geçersiz ({file_size} byte)"

        try:
            # Aşama 1: Resumable Reels container başlat
            init_url = f"{cls.BASE_URL}/{ig_account_id}/media"
            init_res = requests.post(
                init_url,
                data={
                    "media_type": "REELS",
                    "upload_type": "resumable",
                    "caption": caption,
                    "share_to_feed": "true" if share_to_feed else "false",
                    "thumb_offset": str(max(0, int(thumb_offset))),
                    "access_token": ig_token,
                },
                timeout=30,
            )
            if init_res.status_code not in (200, 201):
                return None, f"Resumable init HTTP {init_res.status_code}: {init_res.text[:160]}"
            init_json = init_res.json()
            container_id = str(init_json.get("id") or "").strip()
            upload_uri = str(init_json.get("uri") or "").strip()
            if not container_id:
                return None, f"Resumable container_id alınamadı: {init_res.text[:140]}"
            if not upload_uri:
                upload_uri = f"https://rupload.facebook.com/ig-api-upload/{cls.API_VERSION}/{container_id}"

            # Aşama 2: MP4 ikili akışını doğrudan Meta rupload sunucusuna gönder
            with open(video_path, "rb") as vf:
                up_res = requests.post(
                    upload_uri,
                    headers={
                        "Authorization": f"OAuth {ig_token}",
                        "offset": "0",
                        "file_size": str(file_size),
                        "Content-Type": "application/octet-stream",
                    },
                    data=vf,
                    timeout=120,
                )
            if up_res.status_code not in (200, 201):
                return None, f"rupload HTTP {up_res.status_code}: {up_res.text[:160]}"
            try:
                up_json = up_res.json()
                if isinstance(up_json, dict) and up_json.get("success") is False:
                    return None, f"rupload reddedildi: {up_res.text[:160]}"
            except Exception:
                pass

            logger.info(f"[Reels Native rupload] Başarılı: container={container_id} ({file_size} byte)")
            return container_id, "Meta rupload (Native Resumable)"
        except Exception as exc:
            logger.warning(f"[Reels Native rupload] Başarısız: {exc}")
            return None, str(exc)[:160]

    @classmethod
    def upload_via_supabase_storage(
        cls,
        media_path: Path,
        bucket: str = "reels-media",
    ) -> Tuple[Optional[str], str, Optional[str]]:
        """
        Geçici medya dosyasını kendi Supabase Storage public bucket'ımıza yükleyip
        Meta'nın sorunsuz indirebileceği yüksek hızlı HTTPS CDN bağlantısı döndürür.
        Dönüş: (public_url, provider_label, object_path)
        """
        if not media_path or not media_path.exists():
            return None, "Dosya bulunamadı", None

        supa_url = (
            os.getenv("SUPABASE_URL")
            or settings.get_dynamic("SUPABASE_URL")
            or "https://lxffirosgbrfptnbjvdg.supabase.co"
        ).strip().rstrip("/")
        service_key = (
            os.getenv("SUPABASE_SECRET_KEY")
            or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
            or settings.get_dynamic("SUPABASE_SECRET_KEY")
            or settings.get_dynamic("SUPABASE_SERVICE_ROLE_KEY")
            or ""
        ).strip()
        if not supa_url or not service_key:
            return None, "Supabase service key tanımlı değil", None

        ext = media_path.suffix.lower()
        ct_map = {
            ".mp4": "video/mp4",
            ".mov": "video/quicktime",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".webp": "image/webp",
        }
        content_type = ct_map.get(ext, "application/octet-stream")
        expect_prefix = "video/" if content_type.startswith("video/") else "image/"
        headers = {
            "apikey": service_key,
            "Authorization": f"Bearer {service_key}",
        }

        try:
            # Public bucket yoksa oluştur (varsa 409 görmezden gel)
            b_res = requests.post(
                f"{supa_url}/storage/v1/bucket",
                headers={**headers, "Content-Type": "application/json"},
                json={"id": bucket, "name": bucket, "public": True},
                timeout=15,
            )
            if b_res.status_code not in (200, 201, 409) and "already exists" not in b_res.text.lower():
                logger.debug(f"Supabase bucket uyarısı ({b_res.status_code}): {b_res.text[:120]}")

            obj_name = f"tmp_{int(time.time())}_{os.getpid()}_{re.sub(r'[^a-zA-Z0-9_.-]+', '_', media_path.name)}"
            up_url = f"{supa_url}/storage/v1/object/{bucket}/{obj_name}"
            with open(media_path, "rb") as f:
                up_res = requests.post(
                    up_url,
                    headers={**headers, "Content-Type": content_type, "x-upsert": "true"},
                    data=f,
                    timeout=90,
                )
            if up_res.status_code not in (200, 201):
                return None, f"Supabase Storage HTTP {up_res.status_code}: {up_res.text[:120]}", None

            public_url = f"{supa_url}/storage/v1/object/public/{bucket}/{obj_name}"
            if cls.verify_public_media_url(public_url, expect_prefix=expect_prefix):
                logger.info(f"[Medya Köprüsü 0B: Supabase Storage] Başarılı: {public_url}")
                return public_url, "Supabase Storage CDN", obj_name
            cls.delete_from_supabase_storage(obj_name, bucket=bucket)
            return None, "Supabase Storage URL doğrulanamadı", None
        except Exception as exc:
            logger.warning(f"[Medya Köprüsü 0B: Supabase Storage] Başarısız: {exc}")
            return None, str(exc)[:120], None

    @classmethod
    def delete_from_supabase_storage(cls, obj_name: str, bucket: str = "reels-media") -> None:
        """Yayın tamamlandıktan sonra geçici Supabase Storage nesnesini temizler."""
        if not obj_name:
            return
        supa_url = (
            os.getenv("SUPABASE_URL")
            or settings.get_dynamic("SUPABASE_URL")
            or "https://lxffirosgbrfptnbjvdg.supabase.co"
        ).strip().rstrip("/")
        service_key = (
            os.getenv("SUPABASE_SECRET_KEY")
            or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
            or settings.get_dynamic("SUPABASE_SECRET_KEY")
            or settings.get_dynamic("SUPABASE_SERVICE_ROLE_KEY")
            or ""
        ).strip()
        if not supa_url or not service_key:
            return
        try:
            requests.delete(
                f"{supa_url}/storage/v1/object/{bucket}/{obj_name}",
                headers={"apikey": service_key, "Authorization": f"Bearer {service_key}"},
                timeout=15,
            )
        except Exception:
            pass

    @classmethod
    def upload_media_multi_host(cls, media_path: Path) -> Tuple[Optional[str], str]:
        """
        Instagram, Threads ve Reels için yerel görsel veya MP4 videoyu doğrulanmış çoklu
        sağlayıcı (Meta fbcdn -> Supabase Storage -> Catbox -> Litterbox -> tmpfiles -> Uguu -> ImgBB) zincirinden
        geçirerek Meta'nın anında indirebileceği direkt HTTPS URL'sine dönüştürür.
        Her dönen URL HTTP 200 + doğru Content-Type ile doğrulanır (HTML 404/502 engellenir).
        """
        if not media_path or not media_path.exists():
            return None, "Medya dosyası yerel diskte bulunamadı."

        is_image = media_path.suffix.lower() in [".png", ".jpg", ".jpeg", ".webp"]
        expect_ct = "image/" if is_image else "video/"

        # Sağlayıcı 0 (Görseller için en güvenilir): Meta'nın kendi fbcdn.net CDN'i
        if is_image:
            fb_url, fb_host = cls.upload_via_facebook_cdn(media_path)
            if fb_url and cls.verify_public_media_url(fb_url, expect_prefix="image/"):
                return fb_url, fb_host

        # Sağlayıcı 0B (Özellikle MP4 Video & yedek): Kendi Supabase Storage CDN'imiz
        supa_url, supa_host, _ = cls.upload_via_supabase_storage(media_path)
        if supa_url:
            return supa_url, supa_host

        # Sağlayıcı 1: Catbox (Kalıcı - Hem Görsel Hem Video)
        try:
            with open(media_path, "rb") as f:
                r = requests.post(
                    "https://catbox.moe/user/api.php",
                    data={"reqtype": "fileupload"},
                    files={"fileToUpload": f},
                    timeout=25
                )
                if r.status_code == 200:
                    link = r.text.strip()
                    if link.startswith("http") and cls.verify_public_media_url(link, expect_prefix=expect_ct):
                        logger.info(f"[Medya Köprüsü 1: Catbox] Başarılı: {link}")
                        return link, "Catbox CDN"
        except Exception as e:
            logger.warning(f"[Medya Köprüsü 1: Catbox] Başarısız: {e}")

        # Sağlayıcı 2: Litterbox (Catbox geçici 1 saatlik hızlı CDN - Hem Görsel Hem Video)
        try:
            with open(media_path, "rb") as f:
                r_lb = requests.post(
                    "https://litterbox.catbox.moe/resources/internals/api.php",
                    data={"reqtype": "fileupload", "time": "1h"},
                    files={"fileToUpload": f},
                    timeout=25
                )
                if r_lb.status_code == 200:
                    link_lb = r_lb.text.strip()
                    if link_lb.startswith("http") and cls.verify_public_media_url(link_lb, expect_prefix=expect_ct):
                        logger.info(f"[Medya Köprüsü 2: Litterbox] Başarılı: {link_lb}")
                        return link_lb, "Litterbox CDN"
        except Exception as lbe:
            logger.warning(f"[Medya Köprüsü 2: Litterbox] Başarısız: {lbe}")

        # Sağlayıcı 3: tmpfiles.org (Doğrudan /dl/ indirme bağlantısı - Hem Görsel Hem Video)
        try:
            with open(media_path, "rb") as f:
                r_tf = requests.post("https://tmpfiles.org/api/v1/upload", files={"file": f}, timeout=25)
                if r_tf.status_code == 200:
                    raw_u = str((r_tf.json().get("data") or {}).get("url") or "").strip()
                    if raw_u.startswith("http"):
                        dl_u = raw_u.replace("http://", "https://").replace("tmpfiles.org/", "tmpfiles.org/dl/", 1)
                        if cls.verify_public_media_url(dl_u, expect_prefix=expect_ct):
                            logger.info(f"[Medya Köprüsü 3: tmpfiles] Başarılı: {dl_u}")
                            return dl_u, "tmpfiles.org"
        except Exception as tfe:
            logger.warning(f"[Medya Köprüsü 3: tmpfiles] Başarısız: {tfe}")

        # Sağlayıcı 4: Uguu.se (Yedek Hızlı Host - Hem Görsel Hem Video)
        try:
            with open(media_path, "rb") as f:
                r_u = requests.post("https://uguu.se/upload?output=text", files={"files[]": f}, timeout=25)
                if r_u.status_code == 200:
                    link_u = r_u.text.strip()
                    if link_u.startswith("http") and cls.verify_public_media_url(link_u, expect_prefix=expect_ct):
                        logger.info(f"[Medya Köprüsü 4: Uguu] Başarılı: {link_u}")
                        return link_u, "Uguu.se"
        except Exception as ue:
            logger.warning(f"[Medya Köprüsü 4: Uguu] Başarısız: {ue}")

        # Sağlayıcı 5: ImgBB (Sadece Görseller İçin ve API Anahtarı Tanımlıysa)
        if is_image:
            imgbb_key = settings.get_dynamic("IMGBB_API_KEY")
            if imgbb_key:
                try:
                    with open(media_path, "rb") as f:
                        r_i = requests.post(
                            "https://api.imgbb.com/1/upload",
                            data={"key": imgbb_key},
                            files={"image": f},
                            timeout=20
                        )
                        if r_i.status_code == 200:
                            link_i = r_i.json().get("data", {}).get("url")
                            if link_i and cls.verify_public_media_url(link_i, expect_prefix="image/"):
                                logger.info(f"[Medya Köprüsü 5: ImgBB] Başarılı: {link_i}")
                                return link_i, "ImgBB Cloud"
                except Exception as ie:
                    logger.warning(f"[Medya Köprüsü 5: ImgBB] Başarısız: {ie}")

        # Sağlayıcı 6: Canlı Sunucu Genel URL'si (Varsa)
        server_url = settings.get_dynamic("SERVER_PUBLIC_URL")
        if server_url:
            public_link = f"{server_url.rstrip('/')}/static/{media_path.name}"
            if cls.verify_public_media_url(public_link, expect_prefix=expect_ct):
                return public_link, "Local Server"

        return None, "Hiçbir doğrulanmış medya sağlayıcıya ulaşılamadı."

    @classmethod
    def upload_image_multi_host(cls, image_path: Path) -> Tuple[Optional[str], str]:
        """Görsel yükleyici (upload_media_multi_host için geriye dönük uyumluluk takma adı)."""
        return cls.upload_media_multi_host(image_path)

    @classmethod
    def save_post_job_mapping(cls, post_id: str, job_id: int):
        """Instagram gönderi ID'si ile veritabanındaki ilan ID'sini kalıcı olarak eşleştirir."""
        import json
        map_f = Path("data/ig_post_job_map.json")
        map_f.parent.mkdir(parents=True, exist_ok=True)
        current = {}
        if map_f.exists():
            try:
                with open(map_f, "r", encoding="utf-8") as f:
                    current = json.load(f)
            except Exception:
                current = {}
        current[str(post_id)] = int(job_id)
        try:
            with open(map_f, "w", encoding="utf-8") as f:
                json.dump(current, f, indent=2)
        except Exception:
            pass

