"""
Kamu Personel Rehberi — V4.0 Prestij Editoryal Render Motoru (1080×1350)
========================================================================
Tek ve Zamansız Ana Kimlik ("V1 Master — Altın Çerçeve & Çizgisel Mimari"):
  - Eski kutulu/tablolu şablonlar tamamen kaldırılmıştır.
  - Tüm ilan (kurumsal_ilan, coklu_kadro) ve resmi haber/bülten (son_dakika_bulten)
    paylaşımları tam çerçeve 1080×1350 sinematik Türk stok fotoğrafı +
    kadifemsi siyah geçiş + saf düz Barlow Condensed 800 (#FFFFFF / #F5B82E)
    tipografi + İsviçre dergi çizgisel işçiliği + şeffaf KPR vektör filigranıyla üretilir.
  - Akıllı Anahtar Kelime Stok Eşleştirici: website/data/stock_library_manifest.json
    üzerinden 16 kategorilik küratörlü stok kütüphanesini kurum/başlık/konu
    anahtar kelimelerine göre otomatik seçer; Patron Panelinden gelen manuel
    photo_url seçimi her zaman önceliklidir.
"""

import base64
import html
import json
import os
import re
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from graphics.institution_logos import resolve_institution_brand

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
MANIFEST_PATH = ROOT_DIR / "website" / "data" / "stock_library_manifest.json"
LOGO_PATH = ROOT_DIR / "graphics" / "assets" / "logo.png"
FONT_REGULAR = ROOT_DIR / "graphics" / "assets" / "fonts" / "font.ttf"
FONT_BOLD = ROOT_DIR / "graphics" / "assets" / "fonts" / "font_bold.ttf"

TR_UPPER_MAP = str.maketrans({"i": "İ", "ı": "I", "ğ": "Ğ", "ü": "Ü", "ş": "Ş", "ö": "Ö", "ç": "Ç"})
TR_LOWER_MAP = str.maketrans({"İ": "i", "I": "ı", "Ğ": "ğ", "Ü": "ü", "Ş": "ş", "Ö": "ö", "Ç": "ç"})

# Garantili kontenjan kaynağı bağlanana kadar sosyal kartlarda hatalı "1 Kişi / 1 Personel" gösterimini kapatır
SHOW_QUOTA_IN_SOCIAL_CARDS = False

TR_MONTHS = [
    "OCAK", "ŞUBAT", "MART", "NİSAN", "MAYIS", "HAZİRAN",
    "TEMMUZ", "AĞUSTOS", "EYLÜL", "EKİM", "KASIM", "ARALIK",
]

WATERMARK_SVG = (
    '<svg viewBox="0 0 220 220" xmlns="http://www.w3.org/2000/svg" fill="none">'
    '<circle cx="110" cy="110" r="102" stroke="#ffffff" stroke-width="2.2" stroke-opacity="0.72"/>'
    '<circle cx="110" cy="110" r="93" stroke="#ffffff" stroke-width="0.9" stroke-opacity="0.35" stroke-dasharray="4 6"/>'
    '<path d="M62 46 H92 V90 L134 46 H170 L120 100 L174 166 H138 L100 118 L92 126 V114 L62 126 Z" fill="#ffffff"/>'
    '<path d="M46 140 L118 104 L80 158 L74 144 Z" fill="#ffffff" fill-opacity="0.88"/>'
    "</svg>"
)

GRAIN_DATA_URI = (
    "data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E"
    "%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E"
    "%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.45'/%3E%3C/svg%3E"
)

FONTS_LINK = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link href="https://fonts.googleapis.com/css2?'
    "family=Barlow+Condensed:wght@700;800&"
    "family=Montserrat:wght@500;600;700;800;900&"
    'family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">'
)


def tr_upper(text: Optional[str]) -> str:
    return (text or "").translate(TR_UPPER_MAP).upper()


def tr_lower(text: Optional[str]) -> str:
    return (text or "").translate(TR_LOWER_MAP).lower()


def _esc(s: Any) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def _word_safe_trunc(s: Any, max_len: int) -> str:
    txt = re.sub(r"\s+", " ", str(s or "")).strip()
    if len(txt) <= max_len:
        return txt
    cut = txt[:max_len]
    sp = cut.rfind(" ")
    if sp >= int(max_len * 0.45):
        cut = cut[:sp]
    return cut.rstrip(" ,;:-–—")


def _smart_inst_headline(inst: Any, max_len: int = 28) -> str:
    s = tr_upper(re.sub(r"\s+", " ", str(inst or "KAMU KURUMU")).strip())
    if len(s) > max_len:
        s = re.sub(r"^T\.?\s*C\.?\s+", "", s).strip()
    if len(s) > max_len:
        s = re.sub(r"\s+REKTÖRLÜĞÜ(?:NDEN)?$", "", s).strip()
    if len(s) > max_len:
        s = re.sub(r"\s+BELEDİYE\s+BAŞKANLIĞI(?:NDAN)?$", " BELEDİYESİ", s).strip()
    if len(s) > max_len:
        s = re.sub(r"\s+GENEL\s+MÜDÜRLÜĞÜ(?:NDEN)?$", " GM", s).strip()
    if len(s) > max_len:
        s = re.sub(
            r"\s+(?:BAŞKANLIĞI|BAKANLIĞI|MÜDÜRLÜĞÜ)(?:NDAN|NDEN)?$",
            lambda m: " BAK." if "BAKANLIĞ" in m.group(0) else "",
            s,
        ).strip()
    return _word_safe_trunc(s, max_len) or "KAMU KURUMU"


def _trunc(s: Any, max_len: int) -> str:
    txt = re.sub(r"\s+", " ", str(s or "")).strip()
    if len(txt) <= max_len:
        return txt
    cut = txt[: max_len - 1]
    if " " in cut and cut.rfind(" ") >= int(max_len * 0.55):
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ,;:-") + "…"


def _today_tr_label() -> str:
    now_tsi = datetime.now(timezone(timedelta(hours=3)))
    return f"{now_tsi.day} {TR_MONTHS[now_tsi.month - 1]} {now_tsi.year}"


def _clean_city(city: Any) -> str:
    c = re.sub(r"\s+", " ", str(city or "")).strip()
    c_l = tr_lower(c)
    if not c or "ilanda belirtil" in c_l or "belirtilmiştir" in c_l or "çeşitli" in c_l or "kılavuzda" in c_l:
        return "Türkiye Geneli"
    return _trunc(c, 24)


def _clean_inst_short(inst: str, brand: Dict[str, Any]) -> str:
    s = re.sub(r"\s+", " ", str(inst or "")).strip()
    if len(s) > 40 and brand.get("short_name"):
        return brand["short_name"]
    return _trunc(s or brand.get("short_name") or "Kamu Kurumu", 40)


def _file_data_uri(path: Path) -> str:
    if not path.exists() or path.stat().st_size < 100:
        return ""
    ext = path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else (f"image/{ext}" if ext in ("png", "webp", "svg") else "application/octet-stream")
    if ext == "svg":
        mime = "image/svg+xml"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _font_data_uri(path: Path) -> str:
    if path.exists() and path.stat().st_size > 1000:
        b64 = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:font/ttf;base64,{b64}"
    return ""


_CUSTOM_STOCK_CACHE: Optional[List[Dict[str, Any]]] = None


def _fetch_custom_stock_rows(force_refresh: bool = False) -> List[Dict[str, Any]]:
    """Supabase public.social_stock_custom tablosundaki özel stok görsellerini (fail-safe) çeker."""
    global _CUSTOM_STOCK_CACHE
    if _CUSTOM_STOCK_CACHE is not None and not force_refresh:
        return _CUSTOM_STOCK_CACHE
    rows: List[Dict[str, Any]] = []
    try:
        from sqlalchemy import text
        from core.database import engine
        with engine.connect() as conn:
            res = conn.execute(
                text(
                    "SELECT id, theme_key, theme_label, label, keywords, image_data_uri, size_kb "
                    "FROM public.social_stock_custom WHERE is_active = TRUE ORDER BY created_at DESC LIMIT 120"
                )
            ).fetchall()
            for r in res:
                rows.append({
                    "id": int(r[0]),
                    "theme_key": str(r[1] or "kamu_resmi"),
                    "theme_label": str(r[2] or r[1] or "Özel Tema"),
                    "label": str(r[3] or "Özel Görsel"),
                    "keywords": list(r[4] or []),
                    "image_data_uri": str(r[5] or ""),
                    "size_kb": float(r[6] or 0),
                })
    except Exception:
        rows = []
    _CUSTOM_STOCK_CACHE = rows
    return rows


def load_stock_manifest() -> Dict[str, Any]:
    base: Dict[str, Any] = {"themes": {}, "default_theme": "kamu_resmi"}
    if MANIFEST_PATH.exists():
        try:
            base = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        except Exception:
            base = {"themes": {}, "default_theme": "kamu_resmi"}

    themes = base.setdefault("themes", {})
    for c in _fetch_custom_stock_rows():
        tkey = c["theme_key"]
        if tkey not in themes:
            themes[tkey] = {
                "label": c["theme_label"] or tkey,
                "priority": 88,
                "keywords": list(c["keywords"]),
                "count": 0,
                "images": [],
            }
        else:
            existing_kws = {tr_lower(k) for k in (themes[tkey].get("keywords") or [])}
            for kw in c["keywords"]:
                if kw and tr_lower(kw) not in existing_kws:
                    themes[tkey].setdefault("keywords", []).append(kw)
                    existing_kws.add(tr_lower(kw))
        themes[tkey].setdefault("images", []).append({
            "file": f"custom_{c['id']}.webp",
            "url": f"custom:{c['id']}",
            "data_uri": c["image_data_uri"],
            "label": c["label"],
            "source": "custom_db",
            "size_kb": c["size_kb"],
        })
        themes[tkey]["count"] = len(themes[tkey]["images"])
    return base


def match_stock_theme(
    institution: str = "",
    title: str = "",
    position: str = "",
    category: str = "",
    item_type: str = "job",
    seed: int = 0,
) -> Tuple[str, str, str]:
    """
    Kurum, başlık, pozisyon ve kategori metinlerini stock_library_manifest.json'daki
    şifrelenmiş/küratörlü Türkçe anahtar kelimelerle puanlayarak en doğru arka plan temasını döner.
    Dönüş: (theme_key, rel_url, theme_label)
    """
    manifest = load_stock_manifest()
    themes = manifest.get("themes") or {}
    default_key = manifest.get("default_theme") or "kamu_resmi"

    inst_l = tr_lower(institution)
    title_l = tr_lower(title)
    pos_l = tr_lower(position)
    cat_l = tr_lower(category)

    best_key = ""
    best_score = 0

    for tkey, tobj in themes.items():
        imgs = tobj.get("images") or []
        if not imgs:
            continue
        kws = tobj.get("keywords") or []
        prio = int(tobj.get("priority") or 50)
        score = 0
        for kw in kws:
            kw_l = tr_lower(kw).strip()
            if not kw_l:
                continue
            hit = False
            if kw_l in inst_l:
                score += 36 + len(kw_l)
                hit = True
            if kw_l in title_l:
                score += 24 + len(kw_l)
                hit = True
            if kw_l in pos_l:
                score += 18 + len(kw_l)
                hit = True
            if kw_l in cat_l:
                score += 12
                hit = True
            if hit:
                score += prio // 10
        if score > best_score:
            best_score = score
            best_key = tkey

    if not best_key:
        if item_type == "news" and "sinav_kpss" in themes and (themes["sinav_kpss"].get("images") or []):
            best_key = "sinav_kpss"
        elif default_key in themes and (themes[default_key].get("images") or []):
            best_key = default_key
        else:
            best_key = next((k for k, v in themes.items() if v.get("images")), "")

    if not best_key:
        return "", "", "Varsayılan"

    tobj = themes[best_key]
    imgs = tobj.get("images") or []
    chosen = imgs[abs(int(seed)) % len(imgs)] if imgs else {}
    rel_url = (chosen.get("url") or "").strip()
    return best_key, rel_url, str(tobj.get("label") or best_key)


def resolve_stock_photo_data_uri(photo_theme: str = "", seed: int = 0, explicit_rel_url: str = "") -> str:
    """
    Yerel 1080×1350 WEBP/JPG stok arka planını base64 data URI olarak çözer.
    - Patron Panelinden manuel seçilen explicit_rel_url her zaman 1. önceliktir.
    - Tema boş veya bulunamazsa otomatik olarak kamu_resmi (Altın Saat Bakanlık) yedek görseline düşer.
    """
    rel_url = (explicit_rel_url or "").strip()
    if rel_url == "__NONE__":
        rel_url = ""

    manifest = load_stock_manifest()
    themes = manifest.get("themes") or {}
    default_key = manifest.get("default_theme") or "kamu_resmi"

    # Eski 'savunma_enerji' takma adını yeni temaya yönlendir
    theme_key = (photo_theme or "").strip()
    if theme_key == "savunma_enerji":
        theme_key = "savunma_tsk"

    if not rel_url:
        t_obj = themes.get(theme_key) or themes.get(default_key) or {}
        imgs = t_obj.get("images") or []
        if not imgs and default_key in themes:
            imgs = themes[default_key].get("images") or []
        if imgs:
            chosen = imgs[abs(int(seed)) % len(imgs)]
            rel_url = (chosen.get("url") or "").strip()

    if rel_url:
        if rel_url.startswith("data:image/"):
            return rel_url
        if rel_url.startswith("custom:"):
            cid_s = rel_url.split(":", 1)[1].strip()
            for c in _fetch_custom_stock_rows():
                if str(c["id"]) == cid_s and c["image_data_uri"]:
                    return c["image_data_uri"]
        if rel_url.startswith("https://") or rel_url.startswith("http://"):
            return rel_url
        cand = ROOT_DIR / "website" / rel_url.lstrip("/")
        if cand.exists() and cand.stat().st_size > 500:
            return _file_data_uri(cand)

    # Son güvence: kamu_resmi_01.webp
    fallback = ROOT_DIR / "website" / "assets" / "img" / "stock_library" / "kamu_resmi" / "kamu_resmi_01.webp"
    if fallback.exists():
        return _file_data_uri(fallback)
    return ""


def _split_headline_3_lines(text: str, max_chars_per_line: int = 22) -> Tuple[str, str, str]:
    """Uzun haber veya ilan başlığını V1 Master için dengeli 3 satıra böler (orta satır altın vurgu)."""
    words = [w for w in re.sub(r"\s+", " ", tr_upper(text)).strip().split(" ") if w]
    if not words:
        return ("KAMU PERSONEL", "YENİ RESMİ DUYURU", "DETAYLAR AÇIKLANDI")
    if len(words) <= 3:
        return (words[0], words[1] if len(words) > 1 else "RESMİ DUYURU", words[2] if len(words) > 2 else "YAYIMLANDI")

    lines: List[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip() if cur else w
        if len(cand) <= max_chars_per_line or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
            if len(lines) == 2:
                break
    if cur:
        lines.append(cur)

    # Kalan kelimeleri 3. satıra makul biçimde ekle
    used_words = sum(len(l.split()) for l in lines)
    rem = words[used_words:]
    if rem and len(lines) == 3:
        lines[2] = _trunc(f"{lines[2]} {' '.join(rem)}", max_chars_per_line + 4)

    # Başlık zaten aksiyon fiiliyle bitiyorsa (BAŞLADI, AÇILDI, YAYIMLANDI vb.) gereksiz 3. satır ekleme
    action_endings = ("BAŞLADI", "AÇILDI", "YAYIMLANDI", "AÇIKLANDI", "NETLEŞTİ", "DUYURULDU", "ERTELENDİ", "TAMAMLANDI", "PLANLANIYOR")
    full_joined = " ".join(lines).strip()
    if len(lines) == 2:
        if any(full_joined.endswith(a) for a in action_endings):
            return (lines[0], lines[1], "")
        lines.append("DETAYLAR AÇIKLAMADA")
    elif len(lines) == 1:
        lines.extend(["RESMİ DUYURU", ""])
    return (lines[0], lines[1], lines[2])


_TR_MONTHS_LIST = [
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
]
_TR_MONTH_LOC_UPPER = {
    1: "OCAK'TA", 2: "ŞUBAT'TA", 3: "MART'TA", 4: "NİSAN'DA",
    5: "MAYIS'TA", 6: "HAZİRAN'DA", 7: "TEMMUZ'DA", 8: "AĞUSTOS'TA",
    9: "EYLÜL'DE", 10: "EKİM'DE", 11: "KASIM'DA", 12: "ARALIK'TA",
}
_TR_MONTH_REV = {tr_lower(m): idx + 1 for idx, m in enumerate(_TR_MONTHS_LIST)}
_TR_MONTH_REV.update({"subat": 2, "mayis": 5, "agustos": 8, "eylul": 9, "kasim": 11, "aralik": 12})


def resolve_job_start_state(item: Dict[str, Any]) -> Dict[str, Any]:
    """
    İlanın başvuru başlangıç tarihini TSİ bugüne göre analiz eder.
    Başlangıç tarihi gelecekteyse `is_upcoming=True` ve doğru Türkçe ifadeleri döner;
    böylece henüz alıma başlanmayan ilanlar asla 'BAŞVURULARI BAŞLADI' olarak basılmaz.
    """
    today_tsi = (datetime.now(timezone.utc) + timedelta(hours=3)).date()
    start_dt: Optional[date] = None

    raw_iso = str(item.get("application_start_date") or "").strip()[:10]
    if len(raw_iso) == 10 and re.match(r"^\d{4}-\d{2}-\d{2}$", raw_iso):
        try:
            start_dt = date.fromisoformat(raw_iso)
        except ValueError:
            start_dt = None

    # date_interval içinde '14.12.2026 - ...' veya '14 Aralık 2026 - ...' varsa karşılaştır
    interval = str(item.get("date_interval") or "").strip()
    if interval and "-" in interval:
        first_part = interval.split("-", 1)[0].strip()
        m_dot = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", first_part)
        if m_dot:
            try:
                parsed = date(int(m_dot.group(3)), int(m_dot.group(2)), int(m_dot.group(1)))
                if start_dt is None or parsed > start_dt:
                    start_dt = parsed
            except ValueError:
                pass
        else:
            m_tr = re.search(r"(\d{1,2})\s+([A-Za-zÇĞİÖŞÜçğıöşü]+)(?:\s+(\d{4}))?", first_part)
            if m_tr:
                m_num = _TR_MONTH_REV.get(tr_lower(m_tr.group(2)))
                if m_num:
                    yr = int(m_tr.group(3)) if m_tr.group(3) else today_tsi.year
                    try:
                        parsed = date(yr, m_num, int(m_tr.group(1)))
                        if start_dt is None or parsed > start_dt:
                            start_dt = parsed
                    except ValueError:
                        pass

    is_upcoming = bool(
        (start_dt and start_dt > today_tsi)
        or item.get("is_upcoming") is True
        or tr_upper(str(item.get("status") or "")) == "YAKINDA BAŞLIYOR"
    )

    if start_dt:
        m_name = _TR_MONTHS_LIST[start_dt.month - 1]
        m_loc = _TR_MONTH_LOC_UPPER[start_dt.month]
        short_tr = f"{start_dt.day} {m_name}"
        full_tr = f"{start_dt.day:02d} {m_name} {start_dt.year}"
        line3_upcoming = f"{start_dt.day} {m_loc} BAŞLIYOR"
        meta_upcoming = f"BAŞL: {start_dt.day} {tr_upper(m_name)}"
    else:
        short_tr = ""
        full_tr = str(item.get("start_date_str") or "").strip()
        line3_upcoming = "BAŞVURULARI YAKINDA"
        meta_upcoming = "BAŞVURU YAKINDA"

    return {
        "is_upcoming": is_upcoming,
        "start_iso": start_dt.isoformat() if start_dt else "",
        "start_short_tr": short_tr,
        "start_full_tr": full_tr,
        "line3_upcoming": line3_upcoming,
        "meta_upcoming": meta_upcoming,
    }


def _build_headline_lines_from_payload(tpl: str, payload: Dict[str, Any]) -> Tuple[str, str, str]:
    """Payload içinden V1 Master'ın 3 satırlık keskin vitrin başlığını üretir."""
    l1 = str(payload.get("line1") or "").strip()
    l2 = str(payload.get("line2") or "").strip()
    l3 = str(payload.get("line3") or "").strip()
    if l1 and l2:
        return (tr_upper(l1), tr_upper(l2), tr_upper(l3))

    headline = re.sub(r"\s+", " ", str(payload.get("headline") or "")).strip()
    sub = re.sub(r"\s+", " ", str(payload.get("subheadline") or "")).strip()

    if tpl == "son_dakika_bulten":
        return _split_headline_3_lines(headline or sub or "RESMİ KAMU DUYURUSU YAYIMLANDI", max_chars_per_line=22)

    # İlan modu: Satır 1 = Kurum (kelime-güvenli kısaltma), Satır 2 (Altın) = Kontenjan / Ana Kanca, Satır 3 = Aksiyon
    inst_u = _smart_inst_headline(headline or payload.get("institution_chip") or "T.C. KAMU KURUMU", 28)
    sub_u = re.sub(r"^['’]?(?:NDEN|NDAN|DEN|DAN|TEN|TAN)\b[\s\-–—:,.]*", "", tr_upper(sub)).strip()
    if len(sub_u) < 4:
        sub_u = ""
    is_upcoming_p = bool(payload.get("is_upcoming")) or ("YAKLAŞAN" in tr_upper(payload.get("top_badge") or ""))
    has_verified_p = bool(payload.get("date_verified") or str(payload.get("application_end_date") or "").strip())
    upcoming_tail = tr_upper(str(payload.get("line3_upcoming") or "BAŞVURULARI YAKINDA"))
    neutral_tail = "BAŞVURULARI BAŞLADI" if has_verified_p else "RESMİ DUYURU YAYIMLANDI"

    # "1.170 PERSONEL ALIMI BAŞLADI!" veya "8 PERSONEL ALIMI YAKINDA"
    m_start = re.match(r"^(.+?)\s+(BAŞLADI!?|BAŞLIYOR!?|YAKINDA!?|AÇILDI!?|YAYIMLANDI!?|YAPILACAK!?|AÇIKLANDI!?)$", sub_u)
    if m_start:
        mid = _word_safe_trunc(m_start.group(1).strip(), 26) or "PERSONEL ALIMI"
        end_word = m_start.group(2).rstrip("!")
        if is_upcoming_p or end_word in ("BAŞLIYOR", "YAKINDA"):
            tail = upcoming_tail
        elif "BAŞLA" in end_word:
            tail = neutral_tail
        else:
            tail = f"RESMEN {end_word}" if len(end_word) <= 12 else end_word
        return (inst_u, mid, tail)

    default_tail = upcoming_tail if is_upcoming_p else (tr_upper(str(payload.get("line3") or "").strip()) or neutral_tail)
    if sub_u and sub_u != inst_u:
        return (inst_u, _word_safe_trunc(sub_u, 26) or "PERSONEL ALIMI", default_tail)
    return (inst_u, "PERSONEL ALIMI", default_tail)


def _dedupe_meta_items(items: List[str], fallbacks: List[str]) -> List[str]:
    """Meta şeridindeki tekrarlı etiketleri (ör. RESMÎ KILAVUZDA | RESMÎ KILAVUZDA) ayrıştırır."""
    def _norm(val: str) -> str:
        s = tr_lower(val).replace("î", "i").replace("â", "a").replace("û", "u")
        s = re.sub(r"[^a-z0-9çğışöü]", "", s)
        return s

    out: List[str] = []
    seen = set()
    for idx, raw in enumerate(items[:3]):
        cand = tr_upper(_trunc(str(raw or "").strip(), 24))
        key = _norm(cand)
        if not key or key in seen:
            alt = tr_upper(_trunc(fallbacks[idx] if idx < len(fallbacks) else "GÜNCEL DUYURU", 24))
            alt_key = _norm(alt)
            if alt_key and alt_key not in seen:
                cand, key = alt, alt_key
            else:
                # Yedek havuzdan kullanılmamış ilk etiketi al
                picked = ""
                for fb in ("KPSS / KILAVUZ", "GÜNCEL DUYURU", "DETAYLAR AÇIKLAMADA", "TÜRKİYE GENELİ"):
                    fk = _norm(fb)
                    if fk not in seen:
                        picked, key = fb, fk
                        break
                cand = picked
        if cand and key not in seen:
            seen.add(key)
            out.append(cand)
    return out


def _extract_meta_items(tpl: str, payload: Dict[str, Any]) -> List[str]:
    """V1 Master'ın alttaki tek satır ince dikey çizgili tekrarsız 3'lü bilgi şeridini oluşturur."""
    fallbacks = (
        ["RESMİ BÜLTEN", _today_tr_label(), "KILAVUZ YAYINDA"]
        if tpl == "son_dakika_bulten"
        else ["KPSS / KILAVUZ", "GÜNCEL DUYURU", "TÜRKİYE GENELİ"]
    )
    explicit = payload.get("meta_items")
    if isinstance(explicit, list) and explicit:
        cleaned = [tr_upper(_trunc(str(x), 24)) for x in explicit if str(x).strip()]
        if cleaned:
            return _dedupe_meta_items(cleaned[:3], fallbacks)

    if tpl == "son_dakika_bulten":
        trows = payload.get("table_rows") or []
        vals = {tr_lower(r.get("label")): str(r.get("value") or "").strip() for r in trows if isinstance(r, dict)}
        cat = vals.get("kategori") or "RESMİ BÜLTEN"
        dt = vals.get("yayın tarihi") or _today_tr_label()
        return _dedupe_meta_items([cat, dt, "KILAVUZ YAYINDA"], fallbacks)

    rows = payload.get("rows") or []
    vals = {tr_lower(r.get("label")): str(r.get("value") or "").strip() for r in rows if isinstance(r, dict)}
    kpss = vals.get("kpss şartı") or "KPSS / KILAVUZ"
    if "aranmıyor" in tr_lower(kpss) or "şartsız" in tr_lower(kpss):
        kpss = "KPSS ŞARTSIZ"
    else:
        m_p = re.search(r"(\d{2})", kpss)
        if m_p:
            kpss = f"KPSS {m_p.group(1)}+"
        elif len(kpss) > 18 or "kılavuz" in tr_lower(kpss):
            kpss = "KPSS / KILAVUZ"

    dl = vals.get("son başvuru") or "GÜNCEL DUYURU"
    if "kılavuz" in tr_lower(dl):
        dl = "GÜNCEL DUYURU"
    elif "güncel" not in tr_lower(dl):
        dl = f"SON: {dl}"

    city = vals.get("görev yeri") or "TÜRKİYE GENELİ"
    if "81 il" in tr_lower(city) or "belirtil" in tr_lower(city) or "kılavuz" in tr_lower(city):
        city = "TÜRKİYE GENELİ"

    return _dedupe_meta_items([kpss, dl, city], fallbacks)


def build_template_html(template_type: str, payload: Dict[str, Any]) -> str:
    """
    V1 Master — Altın Çerçeve & Çizgisel Mimari 1080×1350 HTML şablonunu üretir.
    Tüm eski kutulu/tablolu şablonların yerini alır (template_type geriye dönük uyumlu tutulur).
    """
    tpl = template_type if template_type in ("kurumsal_ilan", "coklu_kadro", "son_dakika_bulten") else "kurumsal_ilan"
    is_news = tpl == "son_dakika_bulten"

    # Arka plan görseli: manuel photo_data_uri / photo_url > photo_theme > otomatik keyword eşleme > varsayılan bakanlık
    photo_uri = str(payload.get("photo_data_uri") or "").strip()
    if not photo_uri:
        explicit_url = str(payload.get("photo_url") or "").strip()
        theme_key = str(payload.get("photo_theme") or "").strip()
        if not explicit_url and not theme_key:
            theme_key, explicit_url, _ = match_stock_theme(
                institution=str(payload.get("institution_chip") or payload.get("headline") or ""),
                title=str(payload.get("headline") or ""),
                position=str(payload.get("subheadline") or ""),
                item_type="news" if is_news else "job",
            )
        photo_uri = resolve_stock_photo_data_uri(
            photo_theme=theme_key,
            seed=int(payload.get("seed") or 1),
            explicit_rel_url=explicit_url,
        )

    logo_uri = _file_data_uri(LOGO_PATH)
    accent_hex = "#F5B82E"

    status_raw = str(payload.get("top_badge") or ("SON DAKİKA" if is_news else ("ÇOKLU ALIM" if tpl == "coklu_kadro" else "YENİ İLAN"))).strip()
    if tr_upper(status_raw) == "YENİ İLAN GELDİ":
        status_raw = "YENİ İLAN"
    elif tr_upper(status_raw) == "GÜNCEL ALIM LİSTESİ":
        status_raw = "ÇOKLU ALIM"
    status_text = _esc(tr_upper(_trunc(status_raw, 18)))

    date_text = _esc(tr_upper(str(payload.get("date_text") or f"{_today_tr_label()} • {'BÜLTEN' if is_news else 'RESMİ'}")))
    eyebrow_default = "ÖSYM & KAMU GÜNDEMİ" if is_news else ("ÇOKLU KADRO DUYURUSU" if tpl == "coklu_kadro" else "RESMİ PERSONEL ALIMI")
    eyebrow_text = _esc(tr_upper(_trunc(str(payload.get("eyebrow_text") or eyebrow_default), 32)))

    line1, line2, line3 = _build_headline_lines_from_payload(tpl, payload)
    if payload.get("line3_manual") and not str(payload.get("line3") or "").strip():
        line3 = ""
    max_line_len = max(len(line1), len(line2), len(line3))
    if max_line_len <= 20:
        base_h = 92
    elif max_line_len <= 24:
        base_h = 82
    elif max_line_len <= 28:
        base_h = 72
    else:
        base_h = 64
    try:
        h_scale = max(0.75, min(1.30, float(payload.get("headline_scale") or 1.0)))
    except Exception:
        h_scale = 1.0
    h_size = f"{round(base_h * h_scale)}px"

    try:
        bg_pos_y = max(0, min(80, int(round(float(payload.get("bg_pos_y") if payload.get("bg_pos_y") is not None else 20)))))
    except Exception:
        bg_pos_y = 20
    try:
        scrim_k = max(0.70, min(1.25, float(payload.get("scrim_strength") or 1.0)))
    except Exception:
        scrim_k = 1.0
    s_top = min(0.92, round(0.72 * scrim_k, 3))
    s_mid1 = min(0.55, round(0.22 * scrim_k, 3))
    s_mid2 = min(0.65, round(0.34 * scrim_k, 3))
    s_bot1 = min(0.98, round(0.88 * scrim_k, 3))
    s_bot2 = min(1.00, round(0.98 * scrim_k, 3))
    watermark_opacity = "0.11" if payload.get("show_watermark", True) is not False else "0"

    meta_items = _extract_meta_items(tpl, payload)
    meta_html = '<span class="meta-tick"></span>'.join(f"<span>{_esc(m)}</span>" for m in meta_items)

    cue_prefix = _esc(
        str(
            payload.get("cue_prefix")
            or ("Resmi duyuru metni ve tüm detaylar" if is_news else "Tüm başvuru şartları ve resmi kılavuz bağlantısı")
        )
    )
    cue_highlight = _esc(str(payload.get("cue_highlight") or "açıklamada ↓"))

    src_name = str(payload.get("source_text") or payload.get("institution_chip") or "T.C. Resmi Kaynak").strip()
    if not src_name.lower().startswith("kaynak:"):
        src_name = f"Kaynak: {_trunc(src_name, 28)}"
    source_text = _esc(src_name)

    f_reg = _font_data_uri(FONT_REGULAR)
    f_bold = _font_data_uri(FONT_BOLD) or f_reg
    local_fonts_css = ""
    if f_reg:
        local_fonts_css += f"@font-face{{font-family:'KPRFallback';src:url('{f_reg}') format('truetype');font-weight:400 600;}}\n"
    if f_bold:
        local_fonts_css += f"@font-face{{font-family:'KPRFallback';src:url('{f_bold}') format('truetype');font-weight:700 900;}}\n"

    logo_img_html = f'<img class="brand-logo" src="{logo_uri}" alt="KPR">' if logo_uri else ""
    bg_img_html = f'<img class="bg" src="{photo_uri}" alt="Kapak">' if photo_uri else ""
    line3_html = f"<br>{_esc(line3)}" if line3 else ""

    return f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="UTF-8">{FONTS_LINK}
<style>
  {local_fonts_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1080px; height: 1350px; overflow: hidden;
    background: #06080c;
    font-family: 'Plus Jakarta Sans', 'KPRFallback', 'Segoe UI', Arial, sans-serif;
    color: #ffffff;
    -webkit-font-smoothing: antialiased;
  }}
  .canvas {{ position: relative; width: 1080px; height: 1350px; overflow: hidden; background: #06080c; }}
  .bg {{
    position: absolute; inset: 0; width: 100%; height: 100%;
    object-fit: cover; object-position: center {bg_pos_y}%;
    filter: contrast(1.06) saturate(1.04);
  }}
  .scrim {{
    position: absolute; inset: 0;
    background:
      linear-gradient(180deg,
        rgba(6,8,12,{s_top}) 0%,
        rgba(6,8,12,{s_mid1}) 18%,
        rgba(6,8,12,0.02) 40%,
        rgba(6,8,12,{s_mid2}) 55%,
        rgba(6,8,12,{s_bot1}) 72%,
        rgba(6,8,12,{s_bot2}) 87%,
        #06080c 100%);
  }}
  .vignette {{
    position: absolute; inset: 0; pointer-events: none; z-index: 2;
    background: radial-gradient(ellipse at 50% 34%, transparent 54%, rgba(0,0,0,0.42) 100%);
  }}
  .grain {{
    position: absolute; inset: 0; opacity: 0.036; mix-blend-mode: overlay;
    pointer-events: none; z-index: 3;
    background-image: url("{GRAIN_DATA_URI}");
  }}

  /* Mimari İnce Çizgisel İşçilik */
  .frame {{
    position: absolute; inset: 28px;
    border: 1px solid rgba(255,255,255,0.16);
    pointer-events: none; z-index: 4;
  }}
  .frame-inner-top {{
    position: absolute; top: 34px; left: 56px; right: 56px; height: 1px;
    background: linear-gradient(90deg, transparent 0%, rgba(245,184,46,0.28) 20%, rgba(245,184,46,0.28) 80%, transparent 100%);
    pointer-events: none; z-index: 4;
  }}
  .corner {{ position: absolute; width: 22px; height: 22px; z-index: 5; pointer-events: none; }}
  .c-tl {{ top: 27px; left: 27px; border-top: 2px solid {accent_hex}; border-left: 2px solid {accent_hex}; }}
  .c-tr {{ top: 27px; right: 27px; border-top: 2px solid {accent_hex}; border-right: 2px solid {accent_hex}; }}
  .c-bl {{ bottom: 27px; left: 27px; border-bottom: 2px solid {accent_hex}; border-left: 2px solid {accent_hex}; }}
  .c-br {{ bottom: 27px; right: 27px; border-bottom: 2px solid {accent_hex}; border-right: 2px solid {accent_hex}; }}

  .side-tick {{
    position: absolute; top: 50%; width: 12px; height: 1px;
    background: rgba(245,184,46,0.55); z-index: 5; pointer-events: none;
  }}
  .st-l {{ left: 28px; }}
  .st-r {{ right: 28px; }}
  .top-center-tick {{
    position: absolute; top: 28px; left: 50%; transform: translateX(-50%);
    width: 1px; height: 11px; background: rgba(245,184,46,0.65); z-index: 5; pointer-events: none;
  }}
  .watermark {{
    position: absolute; right: 56px; top: 152px; width: 102px; height: 102px;
    opacity: {watermark_opacity}; pointer-events: none; z-index: 4;
  }}

  /* Üst Masthead */
  .masthead {{
    position: absolute; top: 52px; left: 56px; right: 56px; z-index: 6;
    display: flex; align-items: center; justify-content: space-between;
    padding-bottom: 18px;
    border-bottom: 1px solid rgba(255,255,255,0.14);
  }}
  .masthead::before {{
    content: ""; position: absolute; left: 0; bottom: -1px; width: 72px; height: 2px;
    background: {accent_hex};
  }}
  .masthead::after {{
    content: ""; position: absolute; right: 0; bottom: -1px; width: 72px; height: 2px;
    background: {accent_hex};
  }}
  .brand {{ display: flex; align-items: center; gap: 14px; }}
  .brand-logo {{
    width: 54px; height: 54px; border-radius: 50%; object-fit: cover;
    border: 1.5px solid rgba(255,255,255,0.3);
    box-shadow: 0 6px 22px rgba(0,0,0,0.48);
  }}
  .brand-row {{ display: flex; align-items: center; gap: 8px; }}
  .brand-kpr {{
    font-family: 'Montserrat', 'KPRFallback', sans-serif; font-weight: 900; font-size: 21px;
    letter-spacing: 0.045em; line-height: 1; color: #fff;
  }}
  .brand-tag {{
    background: #c81e1e; color: #fff;
    font-family: 'Montserrat', 'KPRFallback', sans-serif;
    font-weight: 800; font-size: 14px; letter-spacing: 0.1em; padding: 4px 9px;
    border-radius: 2px; line-height: 1;
  }}
  .brand-sub {{
    font-size: 10.5px; font-weight: 700; letter-spacing: 0.26em;
    color: rgba(255,255,255,0.74); margin-top: 6px;
  }}

  .status-wrap {{ text-align: right; }}
  .status {{
    display: inline-flex; align-items: center; gap: 10px;
    font-family: 'Montserrat', 'KPRFallback', sans-serif; font-weight: 800; font-size: 18px;
    letter-spacing: 0.14em; color: {accent_hex}; text-transform: uppercase;
  }}
  .status-dot {{
    width: 11px; height: 11px; border-radius: 50%; background: #ef4444;
    box-shadow: 0 0 0 4px rgba(239,68,68,0.28), 0 0 14px rgba(239,68,68,0.8);
  }}
  .status-date {{
    font-size: 11px; font-weight: 600; letter-spacing: 0.2em;
    color: rgba(255,255,255,0.62); margin-top: 5px; text-transform: uppercase;
  }}

  /* Saf V1 Vitrin Tipografisi */
  .content {{
    position: absolute; left: 66px; right: 66px; bottom: 112px;
    text-align: center; z-index: 6;
  }}
  .eyebrow {{
    display: inline-flex; align-items: center; gap: 14px; margin-bottom: 18px;
    font-family: 'Montserrat', 'KPRFallback', sans-serif; font-weight: 700; font-size: 14px;
    letter-spacing: 0.28em; color: rgba(255,255,255,0.88); text-transform: uppercase;
  }}
  .eyebrow-arm {{ display: inline-flex; align-items: center; gap: 6px; }}
  .eyebrow-line {{ width: 52px; height: 1px; background: linear-gradient(90deg, transparent, {accent_hex}); }}
  .eyebrow-line.r {{ background: linear-gradient(90deg, {accent_hex}, transparent); }}
  .eyebrow-sq {{ width: 5px; height: 5px; background: {accent_hex}; transform: rotate(45deg); }}

  .headline {{
    font-family: 'Barlow Condensed', 'KPRFallback', sans-serif; font-weight: 800;
    font-size: {h_size}; line-height: 1.01; letter-spacing: 0.015em;
    text-transform: uppercase; color: #ffffff;
    text-shadow: 0 8px 30px rgba(0,0,0,0.68);
  }}
  .headline .accent {{ color: {accent_hex}; }}

  .divider {{
    display: flex; align-items: center; justify-content: center; gap: 14px;
    margin: 28px auto 22px; width: 560px;
  }}
  .div-line {{ flex: 1; height: 1px; background: linear-gradient(90deg, transparent, rgba(245,184,46,0.82)); }}
  .div-line.r {{ background: linear-gradient(90deg, rgba(245,184,46,0.82), transparent); }}
  .div-tick {{ width: 1px; height: 10px; background: rgba(255,255,255,0.35); }}
  .div-diamond {{
    width: 8px; height: 8px; border: 1.5px solid {accent_hex};
    transform: rotate(45deg); background: transparent;
  }}

  .meta-strip {{
    display: inline-flex; align-items: center; justify-content: center; gap: 18px;
    font-family: 'Montserrat', 'KPRFallback', sans-serif; font-weight: 700; font-size: 15.5px;
    letter-spacing: 0.13em; color: rgba(255,255,255,0.92); text-transform: uppercase;
  }}
  .meta-tick {{ width: 1px; height: 14px; background: rgba(245,184,46,0.65); }}

  .cue {{
    margin-top: 16px;
    display: inline-flex; align-items: center; gap: 8px;
    font-size: 16px; font-weight: 500; letter-spacing: 0.04em;
    color: rgba(255,255,255,0.64);
  }}
  .cue strong {{ color: {accent_hex}; font-weight: 700; }}

  /* Hassas Alt Bilgi Şeridi */
  .footer {{
    position: absolute; bottom: 48px; left: 56px; right: 56px; z-index: 6;
    display: grid; grid-template-columns: 1fr auto 1fr; align-items: center;
    padding-top: 15px; border-top: 1px solid rgba(255,255,255,0.14);
  }}
  .footer::before {{
    content: ""; position: absolute; left: 50%; top: -1px; transform: translateX(-50%);
    width: 120px; height: 2px; background: {accent_hex};
  }}
  .foot-left {{ font-size: 14px; font-weight: 600; color: rgba(255,255,255,0.62); letter-spacing: 0.04em; }}
  .foot-center {{
    display: inline-flex; align-items: center; gap: 9px;
    padding: 0 24px;
    border-left: 1px solid rgba(255,255,255,0.16);
    border-right: 1px solid rgba(255,255,255,0.16);
    font-family: 'Montserrat', 'KPRFallback', sans-serif; font-size: 15px; font-weight: 800;
    letter-spacing: 0.14em; color: #ffffff; text-transform: uppercase;
  }}
  .foot-right {{ text-align: right; font-size: 13px; font-weight: 600; color: rgba(255,255,255,0.56); letter-spacing: 0.02em; }}
</style></head>
<body>
<div class="canvas">
  {bg_img_html}
  <div class="scrim"></div>
  <div class="vignette"></div>
  <div class="grain"></div>

  <div class="frame"></div>
  <div class="frame-inner-top"></div>
  <div class="corner c-tl"></div><div class="corner c-tr"></div>
  <div class="corner c-bl"></div><div class="corner c-br"></div>
  <div class="side-tick st-l"></div><div class="side-tick st-r"></div>
  <div class="top-center-tick"></div>
  <div class="watermark">{WATERMARK_SVG}</div>

  <div class="masthead">
    <div class="brand">
      {logo_img_html}
      <div>
        <div class="brand-row">
          <span class="brand-kpr">KAMU PERSONEL</span>
          <span class="brand-tag">REHBERİ</span>
        </div>
        <div class="brand-sub">GÜNCEL • DOĞRU • HIZLI</div>
      </div>
    </div>
    <div class="status-wrap">
      <div class="status"><span class="status-dot"></span>{status_text}</div>
      <div class="status-date">{date_text}</div>
    </div>
  </div>

  <div class="content">
    <div class="eyebrow">
      <span class="eyebrow-arm"><span class="eyebrow-line"></span><span class="eyebrow-sq"></span></span>
      {eyebrow_text}
      <span class="eyebrow-arm"><span class="eyebrow-sq"></span><span class="eyebrow-line r"></span></span>
    </div>
    <div class="headline">
      {_esc(line1)}<br>
      <span class="accent">{_esc(line2)}</span>{line3_html}
    </div>
    <div class="divider">
      <div class="div-line"></div>
      <div class="div-tick"></div>
      <div class="div-diamond"></div>
      <div class="div-tick"></div>
      <div class="div-line r"></div>
    </div>
    <div class="meta-strip">{meta_html}</div>
    <div class="cue">{cue_prefix} <strong>{cue_highlight}</strong></div>
  </div>

  <div class="footer">
    <div class="foot-left">@kamupersonelrehberi</div>
    <div class="foot-center">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="{accent_hex}" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>
      KAMUPERSONELREHBERINIZ.ME
    </div>
    <div class="foot-right">{source_text}</div>
  </div>
</div>
</body></html>"""


def _find_browser_executable() -> Optional[str]:
    for cand in [
        os.getenv("CHROME_PATH", ""),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/usr/bin/google-chrome",
    ]:
        if cand and Path(cand).exists():
            return cand
    return None


def render_html_to_image(html_str: str, output_path: Path) -> Path:
    """Verilen V1 Master HTML şablonunu Playwright Chromium ile 1080×1350 HD JPEG olarak kaydeder."""
    from playwright.sync_api import sync_playwright

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        launch_kwargs: Dict[str, Any] = {"headless": True, "args": ["--no-sandbox", "--disable-gpu"]}
        try:
            browser = p.chromium.launch(**launch_kwargs)
        except Exception:
            exe = _find_browser_executable()
            if not exe:
                raise
            launch_kwargs["executable_path"] = exe
            browser = p.chromium.launch(**launch_kwargs)

        try:
            page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
            try:
                page.set_content(html_str, wait_until="networkidle", timeout=12000)
                page.evaluate("document.fonts.ready")
            except Exception:
                page.set_content(html_str, wait_until="load")
            page.screenshot(path=str(output_path), type="jpeg", quality=94)
        finally:
            browser.close()
    return output_path


def compute_algorithm_score(payload: Dict[str, Any], caption: str = "") -> Dict[str, Any]:
    """Instagram/Threads Algoritma Skoru (0-100): Hook, rakam vurgusu, stok eşleme, okunabilirlik ve etiket dengesi."""
    score = 58
    tips: List[str] = []
    sub = payload.get("subheadline") or payload.get("line2") or ""
    head = payload.get("headline") or payload.get("line1") or ""
    if re.search(r"\d+", sub) or re.search(r"\d+", head):
        score += 14
    else:
        tips.append("Vurgu satırında kontenjan veya yıl/puan sayısı geçirin (+14)")
    if payload.get("photo_url") or payload.get("photo_data_uri"):
        score += 10
    if len(head) <= 44:
        score += 8
    else:
        tips.append("Ana başlığı 44 karakter altında tutun (+8)")
    if "açıklamada" in (payload.get("cue_highlight") or "").lower() or "kılavuz" in caption.lower():
        score += 5
    if "#" in caption and 4 <= caption.count("#") <= 10:
        score += 5
    else:
        tips.append("Açıklamaya 4-10 arası alakalı hashtag ekleyin (+5)")
    return {"score": min(100, score), "tips": tips}


def _extract_kpss_line(item: Dict[str, Any]) -> str:
    k = str(item.get("kpss_requirement") or "").strip()
    if k and "belirtil" not in tr_lower(k):
        return _trunc(k, 40)
    if item.get("inferred_is_kpss_free"):
        return "KPSS Şartı Aranmıyor"
    min_sc = item.get("inferred_min_kpss")
    if min_sc:
        return f"En Az {min_sc} KPSS Puanı"
    return "KPSS / Resmi Kılavuz"


def _split_multi_positions(pos_text: str, inst_text: str = "") -> List[str]:
    txt = str(pos_text or "").strip()
    inst = str(inst_text or "").strip()
    if inst and tr_lower(txt).startswith(tr_lower(inst)) and len(txt) > len(inst) + 4:
        txt = txt[len(inst):].strip(" -–—:")
    txt = re.sub(r"\b4\s*/\s*[bB]\b", "4B", txt)
    return [p.strip(" .,-:;") for p in re.split(r"[,/;•|]+", txt) if len(p.strip()) >= 3]


def _category_fallback_headline(category: str = "") -> str:
    c = tr_lower(category)
    if "sözleşmeli" in c:
        return "Sözleşmeli Personel Alımı"
    if "memur" in c:
        return "Kadrolu Memur Alımı"
    if "belediye" in c:
        return "Belediye Personel Alımı"
    if "işçi" in c:
        return "Sürekli İşçi Alımı"
    if "akademik" in c:
        return "Akademik Kadro İlanı"
    if "bilişim" in c:
        return "Bilişim Personeli Alımı"
    if "askeri" in c or "emniyet" in c:
        return "Askeri / Emniyet Alımı"
    return "Resmî Personel Alımı"


def _clean_social_position_headline(pos: str, inst: str = "", category: str = "") -> str:
    s = re.sub(r"\s+", " ", str(pos or "")).strip()
    inst_s = re.sub(r"\s+", " ", str(inst or "")).strip()
    inst_low = tr_lower(inst_s)
    cat_low = tr_lower(category)

    def _fallback() -> str:
        if ("üniversite" in inst_low or "rektörlü" in inst_low) and "sözleşmeli" not in cat_low and "işçi" not in cat_low:
            return "Akademik / Personel Alımı"
        return _category_fallback_headline(category)

    if inst_s and tr_lower(s).startswith(inst_low):
        s = s[len(inst_s):]
    elif inst_low:
        stem = re.sub(r"(?:ği|ğu|ğı|gü)$", "", inst_low)
        if len(stem) >= 8 and tr_lower(s).startswith(stem):
            s = s[len(stem):]
    s = re.sub(
        r"^['’]?(?:nden|ndan|ğünden|ğından|den|dan|ten|tan|nin|nın|nün|nun|yi|yı|yu|yü|ye|ya)\b[\s\-–—:,.]*",
        "",
        s,
        flags=re.IGNORECASE,
    )
    s = s.strip(" -–—:,")
    if not SHOW_QUOTA_IN_SOCIAL_CARDS:
        s = re.sub(r"(?<!/)\b\d[\d\.]*\s*(?:kişilik|kişi|adet)\b", "", s, flags=re.IGNORECASE)
        s = re.sub(
            r"(?<!/)\b\d[\d\.]*(?=\s+(?:sözleşmeli|kadrolu|personel|memur|işçi|mühendis|uzman|müfettiş|hemşire|büro|destek|koruma)\b)",
            "",
            s,
            flags=re.IGNORECASE,
        )
        s = re.sub(r"^\d[\d\.]*(?!/|\s*(?:KİT|KHK|SAYILI))\s*[-–—:]?\s*", "", s, flags=re.IGNORECASE)
        s = re.sub(r"\(\s*[-–—,]?\s*\)", "", s)
        s = re.sub(r"\s+", " ", s).strip(" -–—:,.")
    bad_remnants = {"nden", "ndan", "den", "dan", "ten", "tan", "alım", "alımı", "alım ilanı", "ilan", "ilanı", "personel", "personel alım", "alacak", "duyurusu"}
    is_bare_inflected = bool(re.search(
        r"(?:rektörlüğünden|rektörlüğü['’]?nden|başkanlığından|başkanlığı['’]?ndan|bakanlığından|bakanlığı['’]?ndan|müdürlüğünden|müdürlüğü['’]?nden|valiliğinden|kaymakamlığından|komutanlığından)$",
        s,
        flags=re.IGNORECASE,
    ))
    if not s or len(s) < 4 or tr_lower(s) in bad_remnants or is_bare_inflected:
        return _fallback()
    return s


def _build_multi_rows(item: Dict[str, Any]) -> List[Dict[str, str]]:
    pos_text = str(item.get("position") or item.get("title") or "")
    parts = _split_multi_positions(pos_text, str(item.get("institution") or ""))
    total_q = int(item.get("total_positions") or 0) if SHOW_QUOTA_IN_SOCIAL_CARDS else 0
    edu = _trunc(item.get("education_level") or "Resmi Kılavuz", 28)
    kpss = _extract_kpss_line(item)
    rows: List[Dict[str, str]] = []
    for idx, p in enumerate(parts[:5]):
        clean_p = _clean_social_position_headline(p, "", item.get("category") or "")
        quota_lbl = f"{total_q} Toplam" if (SHOW_QUOTA_IN_SOCIAL_CARDS and idx == 0 and total_q > 0 and len(parts) > 1) else ("Kadrolu / 4B" if SHOW_QUOTA_IN_SOCIAL_CARDS else "Resmî Kadro")
        rows.append({"title": _trunc(clean_p, 36), "meta": f"{edu} • {kpss}", "quota": quota_lbl})
    if len(rows) < 3:
        city = _trunc(item.get("city") or "Türkiye Geneli", 24)
        deadline = _trunc(item.get("end_date_str") or "Resmi Kılavuzda", 22)
        dl_meta = f"Başvuru Takvimi: {deadline}" if "kılavuz" in tr_lower(deadline) else f"Son Başvuru: {deadline}"
        rows.append({"title": f"Görev Yeri: {city}", "meta": dl_meta, "quota": f"{total_q} Kişi" if (SHOW_QUOTA_IN_SOCIAL_CARDS and total_q > 0) else "Aktif"})
        rows.append({"title": "Başvuru Kanalı & Şartlar", "meta": _trunc(item.get("source_name") or "Kariyer Kapısı / Resmi Portal", 36), "quota": "Detay"})
    return rows[:5]


def _clean_hashtag_token(raw: str) -> str:
    return re.sub(r"[^A-Za-z0-9ÇĞİÖŞÜçğıöşü]", "", str(raw or ""))


def select_best_template_and_payload(item: Dict[str, Any], item_type: str = "job") -> Dict[str, Any]:
    """İlan veya haber kaydını analiz edip V1 Master şablon payload'ı, akıllı stok eşlemesi, caption ve skor döner."""
    if item_type == "news":
        from modules.content_hygiene import sanitize_public_source, scrub_competitor_mentions

        headline = scrub_competitor_mentions(item.get("headline") or item.get("title") or "Kamu Personel Gündemi")
        pub_src_name, inst_raw, pub_src_url = sanitize_public_source(
            source_name=item.get("source_name") or "",
            institution=item.get("institution") or "",
            source_url=item.get("source_url") or "",
            title=headline,
        )
        cat_lbl = item.get("category_label") or "RESMİ BÜLTEN"
        brand = resolve_institution_brand(inst_raw, headline)
        inst = _clean_inst_short(inst_raw, brand)

        theme_key, rel_url, theme_label = match_stock_theme(
            institution=inst_raw,
            title=headline,
            category=cat_lbl,
            item_type="news",
            seed=int(item.get("id") or 2),
        )
        photo_uri = resolve_stock_photo_data_uri(theme_key, seed=int(item.get("id") or 2), explicit_rel_url=rel_url)

        pub_dt = item.get("publish_date_formatted") or _today_tr_label()
        src_clean = re.sub(r"\s*[—–-]\s*.*$", "", str(pub_src_name or inst)).strip() or inst
        excerpt = scrub_competitor_mentions(item.get("excerpt") or item.get("summary") or "")
        l1, l2, l3 = _split_headline_3_lines(headline, max_chars_per_line=22)

        payload = {
            "template_type": "son_dakika_bulten",
            "top_badge": "SON DAKİKA",
            "date_text": f"{tr_upper(pub_dt)} • BÜLTEN",
            "eyebrow_text": tr_upper(_trunc(cat_lbl, 28)),
            "headline": _trunc(headline, 62),
            "subheadline": _trunc(f"{inst} • Resmi Duyuru", 54),
            "line1": l1,
            "line2": l2,
            "line3": l3,
            "meta_items": [tr_upper(_trunc(cat_lbl, 20)), tr_upper(_trunc(src_clean, 20)), "KILAVUZ YAYINDA"],
            "cue_prefix": "Resmi duyuru metni ve tüm detaylar",
            "cue_highlight": "açıklamada ↓",
            "source_text": f"Kaynak: {_trunc(src_clean, 26)}",
            "institution_chip": brand["short_name"],
            "photo_theme": theme_key,
            "photo_theme_label": theme_label,
            "photo_url": rel_url,
            "photo_data_uri": photo_uri,
            "logo_data_uri": brand["logo_data_uri"],
            "institution_slug": brand["slug"],
            "table_rows": [
                {"label": "Kurum / Kaynak", "value": _trunc(inst, 38)},
                {"label": "Kategori", "value": _trunc(cat_lbl, 34)},
                {"label": "Yayın Tarihi", "value": _trunc(pub_dt, 30)},
            ],
        }
        slug_part = str(item.get("slug") or "").strip()
        news_link = f"https://kamupersonelrehberiniz.me/haber/{slug_part}/" if slug_part else "https://kamupersonelrehberiniz.me/haberler/"
        tag_slug = _clean_hashtag_token(brand["slug"].upper()) or "KAMU"
        caption = (
            f"🚨 {headline}\n\n"
            f"🏛 Kurum: {inst}\n"
            f"🗓 Tarih: {pub_dt}\n"
            f"📝 Özet: {_trunc(excerpt, 240)}\n\n"
            f"🔗 Tam metin ve resmi kılavuz için:\n"
            f"👉 {news_link}\n\n"
            f"#SonDakika #KamuPersoneli #KPSS #Atama #MemurHaber #{tag_slug}"
        )
        algo = compute_algorithm_score(payload, caption)
        return {"template_type": "son_dakika_bulten", "payload": payload, "caption": caption, "algo": algo, "brand": brand}

    # JOB
    inst = item.get("institution") or "Kamu Kurumu"
    title = item.get("title") or "Personel Alım İlanı"
    pos = item.get("position") or title
    cat = item.get("category") or ""
    brand = resolve_institution_brand(inst, title)

    theme_key, rel_url, theme_label = match_stock_theme(
        institution=inst,
        title=title,
        position=pos,
        category=cat,
        item_type="job",
        seed=int(item.get("id") or 2),
    )
    photo_uri = resolve_stock_photo_data_uri(theme_key, seed=int(item.get("id") or 2), explicit_rel_url=rel_url)

    start_state = resolve_job_start_state(item)
    is_upcoming = start_state["is_upcoming"]

    quota = int(item.get("total_positions") or 0) if SHOW_QUOTA_IN_SOCIAL_CARDS else 0
    quota_num_fmt = f"{quota:,}".replace(",", ".") if quota > 0 else ""
    line1 = _smart_inst_headline(_clean_inst_short(inst, brand), 28)
    clean_pos_headline = _clean_social_position_headline(pos, inst, cat)
    if SHOW_QUOTA_IN_SOCIAL_CARDS and quota > 0:
        line2 = f"{quota_num_fmt} PERSONEL ALIMI"
    else:
        line2 = _word_safe_trunc(tr_upper(clean_pos_headline), 26) or "PERSONEL ALIMI"
    has_verified_date = bool(item.get("date_verified") or str(item.get("application_end_date") or "").strip())
    line3 = start_state["line3_upcoming"] if is_upcoming else ("BAŞVURULARI BAŞLADI" if has_verified_date else "RESMİ DUYURU YAYIMLANDI")

    if SHOW_QUOTA_IN_SOCIAL_CARDS:
        quota_str = str(item.get("quota_display") or "").strip() or (f"{quota_num_fmt} Personel" if quota > 0 else _category_fallback_headline(cat))
    else:
        quota_str = _category_fallback_headline(cat)
    raw_deadline = re.sub(r"\s+", " ", str(item.get("end_date_str") or "")).strip()
    deadline = _trunc(raw_deadline, 30) if (raw_deadline and "belirtil" not in tr_lower(raw_deadline)) else "Resmi Kılavuzda"
    raw_edu = re.sub(r"\s+", " ", str(item.get("education_level") or "")).strip()
    edu = _trunc(raw_edu, 44) if (raw_edu and "belirtil" not in tr_lower(raw_edu)) else "Resmi Kılavuzda"
    kpss = _extract_kpss_line(item)
    city = _clean_city(item.get("city"))
    app_method = str(item.get("application_method") or "").strip()
    exam_date_str = str(item.get("exam_date_str") or "").strip()

    multi_parts = _split_multi_positions(str(pos), str(inst))
    use_multi = len(multi_parts) >= 3
    tpl = "coklu_kadro" if use_multi else "kurumsal_ilan"

    row1 = (
        {"label": "Kontenjan", "value": f"{quota_num_fmt} Kişi (Resmi Kılavuz)"}
        if (SHOW_QUOTA_IN_SOCIAL_CARDS and quota > 0)
        else {"label": "Kadro / Pozisyon", "value": _trunc(clean_pos_headline, 46)}
    )
    rows = [
        row1,
        {"label": "KPSS Şartı", "value": kpss},
        {"label": "Son Başvuru", "value": deadline},
        {"label": "Öğrenim Düzeyi", "value": edu},
        {"label": "Görev Yeri", "value": city},
    ]
    if is_upcoming and start_state["start_full_tr"]:
        dl_range = f"{start_state['start_full_tr']} — {deadline}" if (has_verified_date and "kılavuz" not in tr_lower(deadline)) else start_state["start_full_tr"]
        rows[2] = {"label": "Başvuru Tarihleri", "value": dl_range}

    def _fmt_kpss_num(val: Any) -> str:
        try:
            f = float(val)
            return str(int(f)) if f.is_integer() else f"{f:.1f}"
        except Exception:
            return str(val)

    _kpss_clean_for_score = re.sub(r"\bP\d{1,3}\b|\b20\d{2}\b", "", kpss, flags=re.I)
    _kpss_m = re.search(r"\b([5-9]\d)\b", _kpss_clean_for_score)
    if item.get("inferred_is_kpss_free"):
        kpss_short = "KPSS ŞARTSIZ"
    elif item.get("inferred_min_kpss"):
        kpss_short = f"KPSS {_fmt_kpss_num(item.get('inferred_min_kpss'))}+"
    elif _kpss_m:
        kpss_short = f"KPSS {_kpss_m.group(1)}+"
    else:
        kpss_short = "KPSS / KILAVUZ"
    if is_upcoming:
        dl_short = start_state["meta_upcoming"]
    else:
        dl_short = f"SON: {tr_upper(deadline)}" if "kılavuz" not in tr_lower(deadline) else "RESMİ KILAVUZDA"
    meta_items = [kpss_short, _trunc(dl_short, 24), tr_upper(_trunc(city, 20))]

    sub_suffix = "YAKINDA" if is_upcoming else ("BAŞLADI" if has_verified_date else "DUYURUSU")
    payload = {
        "template_type": tpl,
        "top_badge": "YAKLAŞAN İLAN" if is_upcoming else ("ÇOKLU ALIM" if use_multi else "YENİ İLAN"),
        "date_text": f"{_today_tr_label()} • RESMİ",
        "eyebrow_text": "BAŞVURU TAKVİMİ AÇIKLANDI" if is_upcoming else ("ÇOKLU KADRO DUYURUSU" if use_multi else ("RESMİ PERSONEL ALIMI" if has_verified_date else "RESMİ KILAVUZDA DETAYLAR")),
        "headline": _trunc(inst, 48),
        "subheadline": _trunc(f"{line2} {sub_suffix}", 52),
        "line1": line1,
        "line2": line2,
        "line3": line3,
        "date_verified": has_verified_date,
        "application_end_date": str(item.get("application_end_date") or "").strip(),
        "is_upcoming": is_upcoming,
        "application_start_date": start_state["start_iso"],
        "start_date_str": start_state["start_full_tr"],
        "line3_upcoming": start_state["line3_upcoming"],
        "meta_items": meta_items,
        "cue_prefix": "Tüm başvuru şartları ve resmi kılavuz bağlantısı",
        "cue_highlight": "açıklamada ↓",
        "source_text": f"Kaynak: {_trunc(brand['short_name'] or inst, 26)}",
        "institution_chip": brand["short_name"],
        "photo_theme": theme_key,
        "photo_theme_label": theme_label,
        "photo_url": rel_url,
        "photo_data_uri": photo_uri,
        "logo_data_uri": brand["logo_data_uri"],
        "institution_slug": brand["slug"],
        "rows": rows,
        "strips": _build_multi_rows(item) if use_multi else [],
    }

    jid = item.get("id")
    link = f"https://kamupersonelrehberiniz.me/?ilan={jid}" if jid else "https://kamupersonelrehberiniz.me/"
    inst_tag = _clean_hashtag_token(brand["abbr"]) or "KamuKurumu"
    kpss_tag = "#KPSSsizAlım" if item.get("inferred_is_kpss_free") else "#KPSS"
    start_caption_line = (
        f"🕒 Başvuru Başlangıcı: {start_state['start_full_tr']} (Henüz başlamadı)\n"
        if (is_upcoming and start_state["start_full_tr"])
        else ""
    )
    deadline_caption_line = (
        "🗓 Başvuru Takvimi: Resmi Kılavuzda\n"
        if "kılavuz" in tr_lower(deadline)
        else f"🗓 Son Başvuru: {deadline}\n"
    )
    method_caption_line = f"🖥️ Başvuru Şekli: {app_method}\n" if app_method else ""
    exam_caption_line = f"📝 Sınav Tarihi: {exam_date_str}\n" if exam_date_str else ""
    cap_pos = _trunc(pos, 110) if SHOW_QUOTA_IN_SOCIAL_CARDS else _trunc(clean_pos_headline, 110)
    caption = (
        f"📢 {inst} — {quota_str}\n\n"
        f"📌 Kadro / Pozisyon: {cap_pos}\n"
        f"🎓 Öğrenim: {edu}\n"
        f"📊 KPSS Şartı: {kpss}\n"
        f"📍 Şehir: {city}\n"
        f"{start_caption_line}"
        f"{deadline_caption_line}"
        f"{method_caption_line}"
        f"{exam_caption_line}\n"
        f"👉 Resmi kılavuz ve başvuru bağlantısı: {link}\n\n"
        f"#KamuPersoneli #MemurAlımı {kpss_tag} #Yeniİlan #İşİlanları #{inst_tag}"
    )
    algo = compute_algorithm_score(payload, caption)
    return {"template_type": tpl, "payload": payload, "caption": caption, "algo": algo, "brand": brand}
