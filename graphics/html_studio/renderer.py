"""
Kamu Personel Rehberi — Ultra-HD HTML/CSS Sosyal Medya Render Motoru (1080×1350)
================================================================================
3 v3.0 Master Broadcast Şablon:
  1. kurumsal_ilan     -> Tek Kurum / Bakanlık İlan Kartı
  2. coklu_kadro       -> Çoklu Pozisyon & Kontenjan Vitrini
  3. son_dakika_bulten -> Son Dakika / ÖSYM / Resmi Bülten Tablosu

Çift Modlu Kurumsal Başlık:
  - MOD A (Görselsiz Kurumsal Mod): Doğrulanmış fotoğraf olmayan kurumlarda
    (Jandarma, MSB, Sahil Güvenlik, Enerji, AFAD, Genel Kamu) 124×124 arma +
    teyitli üst bant + rozet içeren prestijli kurumsal executive panel.
  - MOD B (Doğrulanmış Fotoğraf Modu): 265px yuvarlatılmış çerçeve + vignette +
    104×104 kurumsal arma + kurumsal etiket.

Playwright (headless Chromium) ile %100 Türkçe güvenli, 0 taşmalı 1080×1350 (4:5)
Instagram Feed görselleri üretir; ayrıca Instagram Algoritma Skoru + Caption üretir.
"""

import base64
import html
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from graphics.institution_logos import resolve_institution_brand

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
MANIFEST_PATH = ROOT_DIR / "website" / "data" / "stock_library_manifest.json"
FONT_REGULAR = ROOT_DIR / "graphics" / "assets" / "fonts" / "font.ttf"
FONT_BOLD = ROOT_DIR / "graphics" / "assets" / "fonts" / "font_bold.ttf"

TR_UPPER_MAP = str.maketrans({"i": "İ", "ı": "I", "ğ": "Ğ", "ü": "Ü", "ş": "Ş", "ö": "Ö", "ç": "Ç"})


def tr_upper(text: Optional[str]) -> str:
    return (text or "").translate(TR_UPPER_MAP).upper()


def _esc(s: Any) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def _trunc(s: Any, max_len: int) -> str:
    txt = re.sub(r"\s+", " ", str(s or "")).strip()
    if len(txt) <= max_len:
        return txt
    cut = txt[: max_len - 1]
    if " " in cut and cut.rfind(" ") >= int(max_len * 0.55):
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ,;:-") + "…"


def _clean_city(city: Any) -> str:
    c = re.sub(r"\s+", " ", str(city or "")).strip()
    if not c or "ilanda belirtilen" in c.lower():
        return "Türkiye Geneli (81 İl)"
    return _trunc(c, 48)


def _clean_inst_short(inst: str, brand: Dict[str, Any]) -> str:
    s = re.sub(r"\s+", " ", str(inst or "")).strip()
    if len(s) > 42 and brand.get("short_name"):
        return brand["short_name"]
    return _trunc(s or brand.get("short_name") or "Kamu Kurumu", 42)


def _font_data_uri(path: Path) -> str:
    if path.exists() and path.stat().st_size > 1000:
        b64 = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:font/ttf;base64,{b64}"
    return ""


def resolve_stock_photo_data_uri(photo_theme: str = "", seed: int = 0, explicit_rel_url: str = "") -> str:
    """
    website/data/stock_library_manifest.json üzerinden yalnızca doğrulanmış yerel .webp
    fotoğrafı base64 data URI olarak çözer.
    Sıfır Sahte Görsel İlkesi: Tema boşsa, '__NONE__' verilmişse veya temada 0 görsel varsa
    asla general.jpg ya da başka temaya düşmez; doğrudan "" (Görselsiz Mod) döner.
    """
    rel_url = (explicit_rel_url or "").strip()
    if rel_url == "__NONE__":
        return ""

    if not rel_url:
        theme_key = (photo_theme or "").strip()
        if not theme_key or not MANIFEST_PATH.exists():
            return ""
        try:
            manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            themes = manifest.get("themes", {})
            t_obj = themes.get(theme_key) or {}
            imgs = t_obj.get("images") or []
            if not imgs:
                return ""
            chosen = imgs[abs(int(seed)) % len(imgs)]
            rel_url = (chosen.get("url") or "").strip()
        except Exception:
            return ""

    if rel_url:
        cand = ROOT_DIR / "website" / rel_url.lstrip("/")
        if cand.exists() and cand.stat().st_size > 500:
            mime = "image/webp" if cand.suffix.lower() == ".webp" else "image/jpeg"
            b64 = base64.b64encode(cand.read_bytes()).decode("ascii")
            return f"data:{mime};base64,{b64}"

    return ""


_ROW_ICONS = [
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"><path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 00-3-3.87"/><path d="M16 3.13a4 4 0 010 7.75"/></svg>',
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"><circle cx="12" cy="8" r="6"/><path d="M15.477 12.89L17 22l-5-3-5 3 1.523-9.11"/></svg>',
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg>',
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"><path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/></svg>',
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 014 10 15.3 15.3 0 01-4 10 15.3 15.3 0 01-4-10 15.3 15.3 0 014-10z"/></svg>',
]


def _common_css(template_type: str, primary_color: str = "#1E3A8A", accent_color: str = "#F5B82E") -> str:
    f_reg = _font_data_uri(FONT_REGULAR)
    f_bold = _font_data_uri(FONT_BOLD) or f_reg
    font_face = ""
    if f_reg:
        font_face += f"@font-face{{font-family:'KPRFont';src:url('{f_reg}') format('truetype');font-weight:400 600;}}\n"
    if f_bold:
        font_face += f"@font-face{{font-family:'KPRFont';src:url('{f_bold}') format('truetype');font-weight:700 900;}}\n"

    bg_grad = (
        "radial-gradient(circle at 50% -8%, rgba(37,99,235,0.34), transparent 52%),"
        "radial-gradient(circle at 90% 95%, rgba(245,184,46,0.12), transparent 42%),"
        "linear-gradient(170deg, #050B18 0%, #0A1832 52%, #0D2246 100%)"
    )
    top_accent_grad = "linear-gradient(90deg, #DC2626 0%, #F5B82E 50%, #38BDF8 100%)"
    if template_type == "son_dakika_bulten":
        bg_grad = (
            "radial-gradient(circle at 50% -5%, rgba(220,38,38,0.28), transparent 48%),"
            "radial-gradient(circle at 85% 92%, rgba(56,189,248,0.14), transparent 45%),"
            "linear-gradient(170deg, #060B16 0%, #0C162B 55%, #11213C 100%)"
        )
        top_accent_grad = "linear-gradient(90deg, #EF4444 0%, #DC2626 55%, #F5B82E 100%)"

    return f"""
    {font_face}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 1080px; height: 1350px; overflow: hidden;
      font-family: 'KPRFont', 'Segoe UI', 'DejaVu Sans', Arial, sans-serif;
      color: #ffffff;
      background: {bg_grad};
      -webkit-font-smoothing: antialiased;
    }}
    .canvas {{
      position: relative;
      width: 1080px; height: 1350px;
      padding: 34px 50px 30px 50px;
      display: flex; flex-direction: column; justify-content: space-between;
      gap: 16px;
    }}
    .canvas.imageless {{
      padding: 36px 50px 32px 50px;
      gap: 18px;
    }}
    .grid-overlay {{
      position: absolute; inset: 0; pointer-events: none;
      background-image:
        linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px);
      background-size: 44px 44px;
      mask-image: radial-gradient(ellipse at 50% 35%, black 25%, transparent 82%);
    }}
    .top-accent-line {{
      position: absolute; top: 0; left: 0; right: 0; height: 7px;
      background: {top_accent_grad};
    }}
    .topbar {{
      position: relative; z-index: 2;
      display: flex; align-items: center; justify-content: space-between;
      background: rgba(15, 29, 58, 0.78);
      border: 1px solid rgba(255,255,255,0.15);
      border-radius: 999px;
      padding: 9px 18px 9px 12px;
      box-shadow: 0 12px 30px rgba(0,0,0,0.35);
    }}
    .pill-live {{
      display: inline-flex; align-items: center; gap: 10px;
      background: linear-gradient(135deg, #EF4444, #B91C1C);
      color: #fff; font-weight: 800; font-size: 19px; letter-spacing: 0.9px;
      padding: 9px 22px; border-radius: 999px;
      box-shadow: 0 4px 18px rgba(220,38,38,0.55);
    }}
    .live-dot {{
      width: 10px; height: 10px; border-radius: 50%; background: #fff;
      box-shadow: 0 0 10px #fff;
    }}
    .top-right-tag {{
      font-size: 17px; font-weight: 800; letter-spacing: 1.3px;
      color: #93C5FD; text-transform: uppercase;
    }}
    .top-year-pill {{
      background: rgba(245,184,46,0.16);
      border: 1px solid rgba(245,184,46,0.55);
      color: #FCD34D; font-weight: 800; font-size: 18px;
      padding: 7px 18px; border-radius: 999px;
    }}

    /* --- MOD A: EXECUTIVE IMAGELESS HEADER --- */
    .hero-executive {{
      position: relative; z-index: 2;
      width: 100%;
      border-radius: 24px;
      padding: 26px 30px;
      display: flex; align-items: center; gap: 26px;
      background:
        radial-gradient(circle at 12% 50%, {primary_color}55 0%, transparent 55%),
        radial-gradient(circle at 92% 18%, {accent_color}26 0%, transparent 48%),
        linear-gradient(135deg, rgba(14,29,60,0.96) 0%, rgba(8,18,39,0.98) 100%);
      border: 1.5px solid rgba(245,184,46,0.42);
      box-shadow: inset 0 1px 0 rgba(255,255,255,0.14), 0 18px 42px rgba(0,0,0,0.48);
      overflow: hidden;
    }}
    .hero-executive.alert-mode {{
      border-color: rgba(239,68,68,0.52);
    }}
    .exec-crest-wrap {{
      position: relative; flex-shrink: 0;
      width: 124px; height: 124px; border-radius: 50%;
      background: #ffffff;
      padding: 4px;
      display: flex; align-items: center; justify-content: center;
      box-shadow:
        0 0 28px {primary_color}99,
        0 0 0 4px {accent_color}88,
        0 12px 26px rgba(0,0,0,0.55);
    }}
    .exec-crest-wrap img {{
      width: 100%; height: 100%; object-fit: contain; border-radius: 50%;
    }}
    .exec-body {{
      flex: 1; min-width: 0;
      display: flex; flex-direction: column; gap: 10px;
    }}
    .exec-eyebrow {{
      display: inline-flex; align-items: center; gap: 8px;
      font-size: 15px; font-weight: 800; letter-spacing: 1.2px;
      color: #34D399; text-transform: uppercase;
    }}
    .exec-eyebrow-dot {{
      width: 8px; height: 8px; border-radius: 50%; background: #34D399;
      box-shadow: 0 0 8px #34D399;
    }}
    .exec-inst {{
      font-size: 29px; font-weight: 900; line-height: 1.18;
      color: #FFFFFF; letter-spacing: -0.2px;
      word-break: break-word;
    }}
    .exec-callout {{
      align-self: flex-start;
      display: inline-flex; align-items: center; gap: 8px;
      background: linear-gradient(135deg, rgba(245,184,46,0.20), rgba(16,185,129,0.16));
      border: 1px solid rgba(245,184,46,0.52);
      border-radius: 999px;
      padding: 8px 18px;
      font-size: 17px; font-weight: 800; color: #FDE68A;
      max-width: 100%;
    }}

    /* --- MOD B: VERIFIED PHOTO HERO --- */
    .hero-wrap {{
      position: relative; z-index: 2;
      width: 100%; height: 265px;
      border-radius: 24px; overflow: hidden;
      border: 1.5px solid rgba(245,184,46,0.44);
      box-shadow: 0 20px 50px rgba(0,0,0,0.55);
      background: #0A152C;
    }}
    .hero-wrap.ice-border {{ border-color: rgba(125,211,252,0.48); }}
    .hero-img {{
      width: 100%; height: 100%; object-fit: cover; display: block;
      filter: contrast(1.05) brightness(0.92);
    }}
    .hero-vignette {{
      position: absolute; inset: 0;
      background: linear-gradient(180deg, rgba(5,11,24,0.06) 0%, rgba(5,11,24,0.28) 52%, rgba(5,11,24,0.88) 100%);
    }}
    .hero-caption-chip {{
      position: absolute; left: 20px; bottom: 18px;
      background: rgba(7,17,36,0.84);
      border: 1px solid rgba(255,255,255,0.24);
      border-radius: 999px;
      padding: 8px 18px;
      font-size: 17px; font-weight: 800; color: #F1F5F9;
      max-width: 720px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    }}
    .logo-badge {{
      position: absolute; right: 20px; bottom: 16px;
      width: 104px; height: 104px; border-radius: 50%;
      background: #ffffff;
      padding: 4px;
      box-shadow: 0 10px 28px rgba(0,0,0,0.65), 0 0 0 3px rgba(245,184,46,0.62);
      display: flex; align-items: center; justify-content: center;
      overflow: hidden;
    }}
    .logo-badge.left {{ right: auto; left: 20px; }}
    .logo-badge img {{ width: 100%; height: 100%; object-fit: contain; border-radius: 50%; }}

    .headline-box {{
      position: relative; z-index: 2;
      text-align: center; padding: 2px 6px;
    }}
    .headline-main {{
      font-weight: 900; line-height: 1.13; letter-spacing: -0.4px;
      color: #FFFFFF; text-shadow: 0 4px 18px rgba(0,0,0,0.45);
      margin-bottom: 8px;
      word-break: break-word;
    }}
    .headline-sub {{
      font-weight: 800; font-size: 30px; line-height: 1.2; letter-spacing: 0.35px;
      color: #F5B82E;
      text-shadow: 0 2px 14px rgba(245,184,46,0.25);
    }}
    .imageless .headline-sub {{
      font-size: 32px;
    }}

    /* --- TEMPLATE 1: KURUMSAL ILAN GLASS CARD --- */
    .glass-card {{
      position: relative; z-index: 2;
      background: linear-gradient(180deg, rgba(16,33,66,0.88) 0%, rgba(10,22,46,0.94) 100%);
      border: 1.5px solid rgba(147,197,253,0.30);
      border-radius: 22px;
      padding: 14px 26px;
      box-shadow: inset 0 1px 0 rgba(255,255,255,0.12), 0 18px 40px rgba(0,0,0,0.42);
    }}
    .info-row {{
      display: flex; align-items: center; gap: 16px;
      padding: 14px 10px;
      border-bottom: 1px solid rgba(255,255,255,0.09);
      border-radius: 12px;
    }}
    .imageless .info-row {{ padding: 17px 12px; }}
    .info-row:last-child {{ border-bottom: none; }}
    .info-row.is-highlight {{
      background: linear-gradient(90deg, rgba(245,184,46,0.10) 0%, rgba(16,185,129,0.08) 100%);
      border-bottom-color: rgba(245,184,46,0.18);
    }}
    .row-ico {{
      width: 44px; height: 44px; border-radius: 12px; flex-shrink: 0;
      background: rgba(245,184,46,0.14);
      border: 1px solid rgba(245,184,46,0.38);
      color: #FCD34D;
      display: flex; align-items: center; justify-content: center;
    }}
    .info-row.is-highlight .row-ico {{
      background: rgba(16,185,129,0.18);
      border-color: rgba(52,211,153,0.48);
      color: #34D399;
    }}
    .row-ico svg {{ width: 22px; height: 22px; }}
    .row-lbl {{
      width: 192px; flex-shrink: 0;
      font-size: 20px; font-weight: 700; color: #94A3B8;
    }}
    .row-val {{
      flex: 1; font-size: 22px; font-weight: 800; color: #F8FAFC;
      line-height: 1.24;
      word-break: break-word;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }}
    .info-row.is-highlight .row-val {{
      color: #FDE68A;
    }}

    /* --- TEMPLATE 2: COKLU KADRO STRIPS --- */
    .strip-stack {{
      position: relative; z-index: 2;
      display: flex; flex-direction: column; gap: 12px;
    }}
    .imageless .strip-stack {{ gap: 14px; }}
    .strip-card {{
      display: flex; align-items: center; justify-content: space-between; gap: 16px;
      background: linear-gradient(90deg, rgba(18,38,74,0.94) 0%, rgba(11,24,50,0.92) 100%);
      border: 1px solid rgba(255,255,255,0.14);
      border-left: 6px solid #F5B82E;
      border-radius: 16px;
      padding: 15px 22px;
      box-shadow: 0 8px 20px rgba(0,0,0,0.3);
    }}
    .imageless .strip-card {{ padding: 18px 24px; }}
    .strip-card:nth-child(even) {{ border-left-color: #38BDF8; }}
    .strip-idx {{
      width: 40px; height: 40px; border-radius: 11px; flex-shrink: 0;
      background: rgba(245,184,46,0.15);
      border: 1px solid rgba(245,184,46,0.45);
      color: #FCD34D; font-size: 18px; font-weight: 900;
      display: flex; align-items: center; justify-content: center;
    }}
    .strip-left {{ display: flex; flex-direction: column; gap: 4px; min-width: 0; flex: 1; }}
    .strip-title {{
      font-size: 23px; font-weight: 800; color: #FFFFFF; line-height: 1.22;
      word-break: break-word;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }}
    .strip-meta {{ font-size: 16px; font-weight: 600; color: #94A3B8; }}
    .strip-pill {{
      flex-shrink: 0;
      background: linear-gradient(135deg, #FCD34D, #D97706);
      color: #071124; font-weight: 900; font-size: 19px;
      padding: 9px 18px; border-radius: 999px;
      box-shadow: 0 4px 14px rgba(245,184,46,0.35);
    }}

    /* --- TEMPLATE 3: SON DAKIKA BULTEN TABLE --- */
    .data-table-card {{
      position: relative; z-index: 2;
      background: rgba(12,24,48,0.92);
      border: 1.5px solid rgba(125,211,252,0.34);
      border-radius: 22px; overflow: hidden;
      box-shadow: 0 18px 40px rgba(0,0,0,0.45);
    }}
    .dt-head {{
      display: grid; grid-template-columns: 0.9fr 1.4fr;
      background: linear-gradient(90deg, rgba(220,38,38,0.26), rgba(37,99,235,0.24));
      border-bottom: 1px solid rgba(125,211,252,0.32);
      padding: 15px 26px;
      font-size: 18px; font-weight: 800; color: #E0F2FE; letter-spacing: 0.8px; text-transform: uppercase;
    }}
    .dt-row {{
      display: grid; grid-template-columns: 0.9fr 1.4fr; align-items: center; gap: 14px;
      padding: 15px 26px;
      border-bottom: 1px solid rgba(255,255,255,0.08);
    }}
    .imageless .dt-row {{ padding: 18px 26px; }}
    .dt-row:last-child {{ border-bottom: none; }}
    .dt-k {{ font-size: 20px; font-weight: 700; color: #CBD5E1; }}
    .dt-v {{
      font-size: 21px; font-weight: 800; color: #FDE68A; text-align: right;
      line-height: 1.24; word-break: break-word;
    }}

    /* --- FOOTER --- */
    .footer-block {{
      position: relative; z-index: 2;
      display: flex; flex-direction: column; align-items: center; gap: 12px;
      padding-top: 2px;
    }}
    .cta-line {{
      font-size: 21px; font-weight: 800; letter-spacing: 0.7px;
      color: #FDE68A; text-transform: uppercase;
    }}
    .footer-bar {{
      width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 12px;
    }}
    .verified-seal {{
      display: inline-flex; align-items: center; gap: 7px;
      background: rgba(16,185,129,0.15);
      border: 1px solid rgba(52,211,153,0.45);
      border-radius: 999px;
      padding: 9px 16px;
      font-size: 16px; font-weight: 800; color: #6EE7B7;
      white-space: nowrap;
    }}
    .domain-pill {{
      background: rgba(255,255,255,0.10);
      border: 1.5px solid rgba(255,255,255,0.34);
      border-radius: 999px;
      padding: 10px 24px;
      font-size: 20px; font-weight: 800; color: #FFFFFF; letter-spacing: 0.3px;
      white-space: nowrap;
    }}
    .save-cue {{
      display: inline-flex; align-items: center; gap: 8px;
      background: rgba(245,184,46,0.14);
      border: 1px solid rgba(245,184,46,0.42);
      border-radius: 999px;
      padding: 9px 17px;
      font-size: 16px; font-weight: 800; color: #FCD34D;
      white-space: nowrap;
    }}
    """


def build_template_html(template_type: str, payload: Dict[str, Any]) -> str:
    """3 v3.0 Ultra-HD şablondan birini payload ile doldurup tam HTML döndürür (MOD A Görselsiz / MOD B Görselli)."""
    tpl = template_type if template_type in ("kurumsal_ilan", "coklu_kadro", "son_dakika_bulten") else "kurumsal_ilan"
    badge = _esc(tr_upper(payload.get("top_badge") or ("SON DAKİKA" if tpl == "son_dakika_bulten" else ("GÜNCEL ALIM LİSTESİ" if tpl == "coklu_kadro" else "YENİ İLAN GELDİ"))))
    right_tag = _esc(payload.get("top_right_tag") or ("2026 İLAN" if tpl == "coklu_kadro" else "KAMU PERSONEL REHBERİ"))
    headline = _esc(tr_upper(_trunc(payload.get("headline") or "KAMU PERSONEL ALIMI", 64)))
    subheadline = _esc(tr_upper(_trunc(payload.get("subheadline") or "RESMİ BAŞVURU DUYURUSU", 68)))
    cta_text = _esc(tr_upper(payload.get("cta_text") or "BAŞVURU LİNKİ HİKAYEMİZDE"))

    if "photo_data_uri" in payload:
        photo_uri = (payload.get("photo_data_uri") or "").strip()
    elif payload.get("photo_theme"):
        photo_uri = resolve_stock_photo_data_uri(str(payload.get("photo_theme") or ""))
    else:
        photo_uri = ""

    logo_uri = (payload.get("logo_data_uri") or "").strip()
    inst_chip = _esc(_trunc(payload.get("institution_chip") or "T.C. Resmi Kurumu", 44))
    primary_color = str(payload.get("primary_color") or "#1E3A8A")
    accent_color = str(payload.get("accent_color") or "#F5B82E")

    has_photo = bool(photo_uri)
    h_len = len(payload.get("headline") or "")
    if has_photo:
        h_size = "35px" if h_len > 48 else ("39px" if h_len > 36 else ("44px" if h_len > 24 else "49px"))
    else:
        h_size = "37px" if h_len > 48 else ("42px" if h_len > 36 else ("47px" if h_len > 24 else "52px"))

    if tpl == "kurumsal_ilan":
        rows = (payload.get("rows") or [])[:5]
        rows_html = ""
        for idx, r in enumerate(rows):
            lbl_raw = str(r.get("label", "Bilgi"))
            lbl_low = lbl_raw.lower()
            hl_cls = " is-highlight" if ("kontenjan" in lbl_low or "son başvuru" in lbl_low) else ""
            rows_html += (
                f'<div class="info-row{hl_cls}">'
                f'<div class="row-ico">{_ROW_ICONS[idx % len(_ROW_ICONS)]}</div>'
                f'<div class="row-lbl">{_esc(_trunc(lbl_raw, 20))}</div>'
                f'<div class="row-val">{_esc(_trunc(r.get("value", "Resmi Kılavuzda"), 58))}</div>'
                f'</div>'
            )
        center_html = f'<div class="glass-card">{rows_html}</div>'
        hero_cls = "hero-wrap"
        logo_cls = "logo-badge"
        right_top_html = f'<span class="top-right-tag">{right_tag}</span>'
    elif tpl == "coklu_kadro":
        strips = (payload.get("strips") or [])[:5]
        strips_html = "".join(
            f'<div class="strip-card">'
            f'<div class="strip-idx">{idx + 1:02d}</div>'
            f'<div class="strip-left"><div class="strip-title">{_esc(_trunc(s.get("title", "Personel Kadrosu"), 46))}</div>'
            f'<div class="strip-meta">{_esc(_trunc(s.get("meta", "Resmi Başvuru Şartları"), 52))}</div></div>'
            f'<div class="strip-pill">{_esc(_trunc(s.get("quota") or s.get("badge") or "Detay", 16))}</div>'
            f'</div>'
            for idx, s in enumerate(strips)
        )
        center_html = f'<div class="strip-stack">{strips_html}</div>'
        hero_cls = "hero-wrap"
        logo_cls = "logo-badge left"
        right_top_html = f'<span class="top-year-pill">{right_tag}</span>'
    else:
        col_l = _esc(payload.get("table_col_left") or "KRİTER / BAŞLIK")
        col_r = _esc(payload.get("table_col_right") or "RESMİ DETAY")
        trows = (payload.get("table_rows") or [])[:6]
        trows_html = "".join(
            f'<div class="dt-row"><div class="dt-k">{_esc(_trunc(r.get("label", ""), 26))}</div>'
            f'<div class="dt-v">{_esc(_trunc(r.get("value", ""), 42))}</div></div>'
            for r in trows
        )
        center_html = f'<div class="data-table-card"><div class="dt-head"><div>{col_l}</div><div style="text-align:right;">{col_r}</div></div>{trows_html}</div>'
        hero_cls = "hero-wrap ice-border"
        logo_cls = "logo-badge"
        right_top_html = f'<span class="top-right-tag">{right_tag}</span>'

    if has_photo:
        chip_html = "" if tpl == "coklu_kadro" else f'<div class="hero-caption-chip">{inst_chip}</div>'
        logo_html = f'<div class="{logo_cls}"><img src="{logo_uri}" alt="Kurum Logosu"></div>' if logo_uri else ""
        hero_html = f"""
    <div class="{hero_cls}">
      <img src="{photo_uri}" alt="Kurum Görseli" class="hero-img">
      <div class="hero-vignette"></div>
      {chip_html}
      {logo_html}
    </div>"""
        canvas_cls = "canvas"
    else:
        eyebrow_txt = "T.C. RESMİ KAMU BÜLTENİ • TEYİTLİ KAYNAK" if tpl == "son_dakika_bulten" else "T.C. RESMİ KAMU İLANI • TEYİTLİ KAYNAK"
        callout_txt = _esc(_trunc(payload.get("executive_metric") or payload.get("subheadline") or payload.get("top_right_tag") or "Resmi Kılavuz & Başvuru Detayları", 52))
        exec_logo_html = f'<div class="exec-crest-wrap"><img src="{logo_uri}" alt="Kurum Logosu"></div>' if logo_uri else ""
        exec_cls = "hero-executive alert-mode" if tpl == "son_dakika_bulten" else "hero-executive"
        hero_html = f"""
    <div class="{exec_cls}">
      {exec_logo_html}
      <div class="exec-body">
        <div class="exec-eyebrow"><span class="exec-eyebrow-dot"></span><span>{eyebrow_txt}</span></div>
        <div class="exec-inst">{inst_chip}</div>
        <div class="exec-callout">{callout_txt}</div>
      </div>
    </div>"""
        canvas_cls = "canvas imageless"

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<style>{_common_css(tpl, primary_color=primary_color, accent_color=accent_color)}</style>
</head>
<body>
  <div class="{canvas_cls}">
    <div class="top-accent-line"></div>
    <div class="grid-overlay"></div>

    <div class="topbar">
      <div class="pill-live"><span class="live-dot"></span><span>{badge}</span></div>
      {right_top_html}
    </div>

    {hero_html}

    <div class="headline-box">
      <div class="headline-main" style="font-size:{h_size};">{headline}</div>
      <div class="headline-sub">{subheadline}</div>
    </div>

    {center_html}

    <div class="footer-block">
      <div class="cta-line">{cta_text}</div>
      <div class="footer-bar">
        <div class="verified-seal"><span>✓</span><span>Resmi Kaynak Teyitli</span></div>
        <div class="domain-pill">kamupersonelrehberiniz.me</div>
        <div class="save-cue"><svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M19 21l-7-5-7 5V5a2 2 0 012-2h10a2 2 0 012 2z"/></svg><span>Kaydet &amp; Paylaş</span></div>
      </div>
    </div>
  </div>
</body>
</html>"""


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
    """Verilen HTML şablonunu Playwright Chromium ile tam 1080×1350 HD JPEG olarak kaydeder."""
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
            page.set_content(html_str, wait_until="load")
            page.screenshot(path=str(output_path), type="jpeg", quality=94)
        finally:
            browser.close()
    return output_path


def compute_algorithm_score(payload: Dict[str, Any], caption: str = "") -> Dict[str, Any]:
    """Instagram Algoritma Skoru (0-100): Hook, rakam vurgusu, okunabilirlik, CTA ve etiket dengesi."""
    score = 55
    tips: List[str] = []
    sub = payload.get("subheadline") or ""
    head = payload.get("headline") or ""
    if re.search(r"\d+", sub) or re.search(r"\d+", head):
        score += 15
    else:
        tips.append("Alt başlıkta kontenjan/puan sayısı vurgulayın (+15)")
    if payload.get("logo_data_uri"):
        score += 10
    if len(head) <= 44:
        score += 8
    else:
        tips.append("Ana başlığı 44 karakter altında tutun (+8)")
    if "hikaye" in (payload.get("cta_text") or "").lower() or "kılavuz" in caption.lower():
        score += 7
    if "#" in caption and 4 <= caption.count("#") <= 10:
        score += 5
    else:
        tips.append("Açıklamaya 4-10 arası alakalı hashtag ekleyin (+5)")
    return {"score": min(100, score), "tips": tips}


def _extract_kpss_line(item: Dict[str, Any]) -> str:
    k = str(item.get("kpss_requirement") or "").strip()
    if k and "belirtil" not in k.lower():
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
    if inst and txt.lower().startswith(inst.lower()) and len(txt) > len(inst) + 4:
        txt = txt[len(inst):].strip(" -–—:")
    txt = re.sub(r"\b4\s*/\s*[bB]\b", "4B", txt)
    return [p.strip(" .,-:;") for p in re.split(r"[,/;•|]+", txt) if len(p.strip()) >= 3]


def _build_multi_rows(item: Dict[str, Any]) -> List[Dict[str, str]]:
    pos_text = str(item.get("position") or item.get("title") or "")
    parts = _split_multi_positions(pos_text, str(item.get("institution") or ""))
    total_q = int(item.get("total_positions") or 0)
    edu = _trunc(item.get("education_level") or "Resmi Kılavuz", 28)
    kpss = _extract_kpss_line(item)
    rows: List[Dict[str, str]] = []
    for idx, p in enumerate(parts[:5]):
        quota_lbl = f"{total_q} Toplam" if (idx == 0 and total_q > 0 and len(parts) > 1) else "Kadrolu / 4B"
        rows.append({"title": _trunc(p, 36), "meta": f"{edu} • {kpss}", "quota": quota_lbl})
    if len(rows) < 3:
        city = _trunc(item.get("city") or "Türkiye Geneli", 24)
        deadline = _trunc(item.get("end_date_str") or "Resmi Kılavuzda", 22)
        rows.append({"title": f"Görev Yeri: {city}", "meta": f"Son Başvuru: {deadline}", "quota": f"{total_q} Kişi" if total_q else "Aktif"})
        rows.append({"title": "Başvuru Kanalı & Şartlar", "meta": _trunc(item.get("source_name") or "Kariyer Kapısı / Resmi Portal", 36), "quota": "Detay"})
    return rows[:5]


def _clean_hashtag_token(raw: str) -> str:
    return re.sub(r"[^A-Za-z0-9ÇĞİÖŞÜçğıöşü]", "", str(raw or ""))


def select_best_template_and_payload(item: Dict[str, Any], item_type: str = "job") -> Dict[str, Any]:
    """İlan veya haber kaydını analiz edip en uygun v3.0 şablonu, logo, fotoğraf, caption ve skoru döner."""
    if item_type == "news":
        inst_raw = item.get("institution") or "Resmi Kurum"
        headline = item.get("headline") or item.get("title") or "Kamu Personel Gündemi"
        brand = resolve_institution_brand(inst_raw, headline)
        inst = _clean_inst_short(inst_raw, brand)
        raw_theme = (brand.get("photo_theme") or "").strip()
        photo_uri = resolve_stock_photo_data_uri(raw_theme, seed=int(item.get("id") or 2)) if raw_theme else ""
        eff_theme = raw_theme if photo_uri else ""
        cat_lbl = item.get("category_label") or "RESMİ BÜLTEN"
        pub_dt = item.get("publish_date_formatted") or "Güncel Duyuru"
        src_clean = re.sub(r"\s*[—–-]\s*.*$", "", str(item.get("source_name") or "Resmi Kaynak")).strip() or "Resmi Kaynak"
        excerpt = item.get("excerpt") or item.get("summary") or ""
        trows = [
            {"label": "Kurum / Kaynak", "value": _trunc(inst, 38)},
            {"label": "Kategori", "value": _trunc(cat_lbl, 34)},
            {"label": "Yayın Tarihi", "value": _trunc(pub_dt, 30)},
            {"label": "Doğrulama", "value": f"Teyitli ({_trunc(src_clean, 30)})"},
            {"label": "Detay & Kılavuz", "value": "kamupersonelrehberiniz.me"},
        ]
        sub_txt = f"{inst} • Resmi Açıklama & Detaylar" if len(excerpt) > 58 else (excerpt or f"{inst} Resmi Açıklaması")
        payload = {
            "template_type": "son_dakika_bulten",
            "top_badge": "SON DAKİKA",
            "top_right_tag": f"RESMİ BÜLTEN • {brand['abbr']}",
            "headline": _trunc(headline, 62),
            "subheadline": _trunc(sub_txt, 58),
            "institution_chip": brand["short_name"],
            "executive_metric": f"{cat_lbl} • {pub_dt}",
            "primary_color": brand["primary_color"],
            "accent_color": brand["accent_color"],
            "photo_theme": eff_theme,
            "photo_data_uri": photo_uri if photo_uri else "",
            "logo_data_uri": brand["logo_data_uri"],
            "institution_slug": brand["slug"],
            "table_col_left": "BİLGİ ALANI",
            "table_col_right": "RESMİ DETAY",
            "table_rows": trows,
            "cta_text": "DETAYLI KILAVUZ HİKAYEMİZDE",
        }
        slug_part = str(item.get("slug") or "").strip()
        news_link = f"https://kamupersonelrehberiniz.me/haber/{slug_part}/" if slug_part else "https://kamupersonelrehberiniz.me/haberler/"
        tag_slug = _clean_hashtag_token(brand["slug"].upper()) or "KAMU"
        caption = (
            f"🚨 {headline}\n\n"
            f"🏛 Kurum: {inst}\n"
            f"🗓 Tarih: {pub_dt}\n"
            f"📝 Özet: {_trunc(excerpt, 240)}\n\n"
            f"🔗 Tam metin ve resmi kılavuz için sitemizi ziyaret edin:\n"
            f"👉 {news_link}\n\n"
            f"#SonDakika #KamuPersoneli #KPSS #Atama #MemurHaber #{tag_slug}"
        )
        algo = compute_algorithm_score(payload, caption)
        return {"template_type": "son_dakika_bulten", "payload": payload, "caption": caption, "algo": algo, "brand": brand}

    # JOB
    inst = item.get("institution") or "Kamu Kurumu"
    title = item.get("title") or "Personel Alım İlanı"
    pos = item.get("position") or title
    brand = resolve_institution_brand(inst, title)
    raw_theme = (brand.get("photo_theme") or "").strip()
    photo_uri = resolve_stock_photo_data_uri(raw_theme, seed=int(item.get("id") or 2)) if raw_theme else ""
    eff_theme = raw_theme if photo_uri else ""

    quota = int(item.get("total_positions") or 0)
    quota_num_fmt = f"{quota:,}".replace(",", ".") if quota > 0 else ""
    sub_hero = f"{quota_num_fmt} PERSONEL ALIMI BAŞLADI!" if quota > 0 else _trunc(pos, 52)
    quota_str = str(item.get("quota_display") or "").strip() or (f"{quota_num_fmt} Personel" if quota > 0 else "Sözleşmeli / Kadrolu Alım")
    raw_deadline = re.sub(r"\s+", " ", str(item.get("end_date_str") or "")).strip()
    deadline = _trunc(raw_deadline, 36) if (raw_deadline and "belirtil" not in raw_deadline.lower()) else "Resmi Kılavuzda"
    raw_edu = re.sub(r"\s+", " ", str(item.get("education_level") or "")).strip()
    edu = _trunc(raw_edu, 44) if raw_edu else "Resmi Kılavuzda Belirtilmiştir"
    kpss = _extract_kpss_line(item)
    city = _clean_city(item.get("city"))
    exec_metric = f"Kontenjan: {quota_num_fmt} Kişi • Son Başvuru: {deadline}" if quota > 0 else f"Son Başvuru: {deadline} • {city}"

    multi_parts = _split_multi_positions(str(pos), str(inst))
    use_multi = len(multi_parts) >= 3

    if use_multi:
        strips = _build_multi_rows(item)
        payload = {
            "template_type": "coklu_kadro",
            "top_badge": "GÜNCEL ALIM LİSTESİ",
            "top_right_tag": f"2026 İLAN • {brand['abbr']}",
            "headline": _trunc(inst, 48),
            "subheadline": _trunc(tr_upper(sub_hero), 56),
            "institution_chip": brand["short_name"],
            "executive_metric": exec_metric,
            "primary_color": brand["primary_color"],
            "accent_color": brand["accent_color"],
            "photo_theme": eff_theme,
            "photo_data_uri": photo_uri if photo_uri else "",
            "logo_data_uri": brand["logo_data_uri"],
            "institution_slug": brand["slug"],
            "strips": strips,
            "cta_text": "TÜM ŞARTLAR VE KADROLAR HİKAYEMİZDE",
        }
        tpl = "coklu_kadro"
    else:
        rows = [
            {"label": "Kontenjan", "value": f"{quota_num_fmt} Kişi (Resmi Kılavuz)" if quota > 0 else _trunc(pos, 46)},
            {"label": "KPSS Şartı", "value": kpss},
            {"label": "Son Başvuru", "value": deadline},
            {"label": "Öğrenim Düzeyi", "value": edu},
            {"label": "Görev Yeri", "value": city},
        ]
        payload = {
            "template_type": "kurumsal_ilan",
            "top_badge": "YENİ İLAN GELDİ",
            "top_right_tag": f"TEYİTLİ • {brand['abbr']}",
            "headline": _trunc(inst, 48),
            "subheadline": _trunc(tr_upper(sub_hero), 56),
            "institution_chip": brand["short_name"],
            "executive_metric": exec_metric,
            "primary_color": brand["primary_color"],
            "accent_color": brand["accent_color"],
            "photo_theme": eff_theme,
            "photo_data_uri": photo_uri if photo_uri else "",
            "logo_data_uri": brand["logo_data_uri"],
            "institution_slug": brand["slug"],
            "rows": rows,
            "cta_text": "BAŞVURU VE DETAYLAR HİKAYEMİZDE",
        }
        tpl = "kurumsal_ilan"

    jid = item.get("id")
    link = f"https://kamupersonelrehberiniz.me/?ilan={jid}" if jid else "https://kamupersonelrehberiniz.me/"
    inst_tag = _clean_hashtag_token(brand["abbr"]) or "KamuKurumu"
    kpss_tag = "#KPSSsizAlım" if item.get("inferred_is_kpss_free") else "#KPSS"
    caption = (
        f"📢 {inst} — {quota_str}\n\n"
        f"📌 Kadro / Pozisyon: {_trunc(pos, 110)}\n"
        f"🎓 Öğrenim: {edu}\n"
        f"📊 KPSS Şartı: {kpss}\n"
        f"📍 Şehir: {city}\n"
        f"🗓 Son Başvuru: {deadline}\n\n"
        f"👉 Resmi kılavuz ve başvuru bağlantısı: {link}\n"
        f"💬 Yoruma KILAVUZ yazarak da ilana hızlıca ulaşabilirsiniz.\n\n"
        f"#KamuPersoneli #MemurAlımı {kpss_tag} #Yeniİlan #İşİlanları #{inst_tag}"
    )
    algo = compute_algorithm_score(payload, caption)
    return {"template_type": tpl, "payload": payload, "caption": caption, "algo": algo, "brand": brand}
