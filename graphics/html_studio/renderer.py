"""
Kamu Personel Rehberi — Ultra-HD HTML/CSS Sosyal Medya Render Motoru (1080×1350)
================================================================================
3 v2.0 Master Boş Şablon:
  1. kurumsal_ilan     -> Tek Kurum / Bakanlık İlan Kartı
  2. coklu_kadro       -> Çoklu Pozisyon & Kontenjan Vitrini
  3. son_dakika_bulten -> Son Dakika / ÖSYM / Resmi Bülten Tablosu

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
    return _trunc(c, 42)


def _clean_inst_short(inst: str, brand: Dict[str, Any]) -> str:
    s = re.sub(r"\s+", " ", str(inst or "")).strip()
    if len(s) > 40 and brand.get("short_name"):
        return brand["short_name"]
    return _trunc(s or brand.get("short_name") or "Kamu Kurumu", 40)


def _font_data_uri(path: Path) -> str:
    if path.exists() and path.stat().st_size > 1000:
        b64 = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:font/ttf;base64,{b64}"
    return ""


def resolve_stock_photo_data_uri(photo_theme: str = "kamu_resmi", seed: int = 0, explicit_rel_url: str = "") -> str:
    """website/data/stock_library_manifest.json üzerinden yerel .webp fotoğrafı base64 data URI olarak çözer."""
    rel_url = explicit_rel_url.strip()
    # Yabancı metin içerebilen görseller yerine temiz mimari/ofis görsellerini tercih et
    preferred_overrides = {
        "sinav_kpss": "/assets/img/stock_library/egitim/egitim_02.webp",
        "kamu_resmi": "/assets/img/stock_library/belediye_sehir/belediye_sehir_01.webp",
    }
    if not rel_url and photo_theme in preferred_overrides and (int(seed) % 2 == 0):
        rel_url = preferred_overrides[photo_theme]

    if not rel_url and MANIFEST_PATH.exists():
        try:
            manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            themes = manifest.get("themes", {})
            t_obj = themes.get(photo_theme) or themes.get("kamu_resmi") or {}
            imgs = t_obj.get("images") or []
            if imgs:
                chosen = imgs[abs(int(seed)) % len(imgs)]
                rel_url = chosen.get("url", "")
        except Exception:
            rel_url = ""

    if rel_url:
        cand = ROOT_DIR / "website" / rel_url.lstrip("/")
        if cand.exists() and cand.stat().st_size > 500:
            mime = "image/webp" if cand.suffix.lower() == ".webp" else "image/jpeg"
            b64 = base64.b64encode(cand.read_bytes()).decode("ascii")
            return f"data:{mime};base64,{b64}"

    # Fallback: graphics/assets/backgrounds/general.jpg
    bg = ROOT_DIR / "graphics" / "assets" / "backgrounds" / "general.jpg"
    if bg.exists():
        b64 = base64.b64encode(bg.read_bytes()).decode("ascii")
        return f"data:image/jpeg;base64,{b64}"
    return ""


_ROW_ICONS = [
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"><path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 00-3-3.87"/><path d="M16 3.13a4 4 0 010 7.75"/></svg>',
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"><circle cx="12" cy="8" r="6"/><path d="M15.477 12.89L17 22l-5-3-5 3 1.523-9.11"/></svg>',
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg>',
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"><path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/></svg>',
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 014 10 15.3 15.3 0 01-4 10 15.3 15.3 0 01-4-10 15.3 15.3 0 014-10z"/></svg>',
]


def _common_css(template_type: str) -> str:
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
    if template_type == "son_dakika_bulten":
        bg_grad = (
            "radial-gradient(circle at 50% -5%, rgba(220,38,38,0.24), transparent 48%),"
            "radial-gradient(circle at 85% 92%, rgba(56,189,248,0.14), transparent 45%),"
            "linear-gradient(170deg, #060B16 0%, #0C162B 55%, #11213C 100%)"
        )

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
      padding: 36px 52px 34px 52px;
      display: flex; flex-direction: column; justify-content: space-between;
    }}
    .grid-overlay {{
      position: absolute; inset: 0; pointer-events: none;
      background-image:
        linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px);
      background-size: 44px 44px;
      mask-image: radial-gradient(ellipse at 50% 35%, black 25%, transparent 80%);
    }}
    .top-accent-line {{
      position: absolute; top: 0; left: 0; right: 0; height: 6px;
      background: linear-gradient(90deg, #DC2626 0%, #F5B82E 50%, #38BDF8 100%);
    }}
    .topbar {{
      position: relative; z-index: 2;
      display: flex; align-items: center; justify-content: space-between;
      background: rgba(15, 29, 58, 0.72);
      border: 1px solid rgba(255,255,255,0.14);
      border-radius: 999px;
      padding: 10px 18px 10px 12px;
      box-shadow: 0 12px 30px rgba(0,0,0,0.35);
    }}
    .pill-live {{
      display: inline-flex; align-items: center; gap: 10px;
      background: linear-gradient(135deg, #EF4444, #B91C1C);
      color: #fff; font-weight: 800; font-size: 20px; letter-spacing: 0.9px;
      padding: 9px 22px; border-radius: 999px;
      box-shadow: 0 4px 18px rgba(220,38,38,0.55);
    }}
    .live-dot {{
      width: 11px; height: 11px; border-radius: 50%; background: #fff;
      box-shadow: 0 0 10px #fff;
    }}
    .top-right-tag {{
      font-size: 17px; font-weight: 700; letter-spacing: 1.4px;
      color: #93C5FD; text-transform: uppercase;
    }}
    .top-year-pill {{
      background: rgba(245,184,46,0.16);
      border: 1px solid rgba(245,184,46,0.55);
      color: #FCD34D; font-weight: 800; font-size: 18px;
      padding: 7px 18px; border-radius: 999px;
    }}
    .hero-wrap {{
      position: relative; z-index: 2;
      width: 100%; height: 320px;
      border-radius: 24px; overflow: hidden;
      border: 1.5px solid rgba(245,184,46,0.42);
      box-shadow: 0 20px 50px rgba(0,0,0,0.55);
      background: #0A152C;
    }}
    .hero-wrap.ice-border {{ border-color: rgba(125,211,252,0.45); }}
    .hero-wrap.compact {{ height: 278px; }}
    .hero-img {{
      width: 100%; height: 100%; object-fit: cover; display: block;
      filter: contrast(1.06) brightness(0.92);
    }}
    .hero-vignette {{
      position: absolute; inset: 0;
      background: linear-gradient(180deg, rgba(5,11,24,0.08) 0%, rgba(5,11,24,0.22) 55%, rgba(5,11,24,0.82) 100%);
    }}
    .hero-caption-chip {{
      position: absolute; left: 20px; bottom: 18px;
      background: rgba(7,17,36,0.78);
      border: 1px solid rgba(255,255,255,0.22);
      border-radius: 999px;
      padding: 7px 16px;
      font-size: 16px; font-weight: 700; color: #E2E8F0;
    }}
    .logo-badge {{
      position: absolute; right: 20px; bottom: 16px;
      width: 102px; height: 102px; border-radius: 50%;
      background: #ffffff;
      padding: 4px;
      box-shadow: 0 10px 28px rgba(0,0,0,0.65), 0 0 0 3px rgba(245,184,46,0.55);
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
      font-weight: 900; line-height: 1.12; letter-spacing: -0.4px;
      color: #FFFFFF; text-shadow: 0 4px 18px rgba(0,0,0,0.45);
      margin-bottom: 8px;
    }}
    .headline-sub {{
      font-weight: 800; font-size: 31px; line-height: 1.18; letter-spacing: 0.4px;
      color: #F5B82E;
      text-shadow: 0 2px 14px rgba(245,184,46,0.25);
    }}
    .glass-card {{
      position: relative; z-index: 2;
      background: linear-gradient(180deg, rgba(16,33,66,0.86) 0%, rgba(10,22,46,0.92) 100%);
      border: 1.5px solid rgba(147,197,253,0.28);
      border-radius: 22px;
      padding: 16px 26px;
      box-shadow: inset 0 1px 0 rgba(255,255,255,0.12), 0 18px 40px rgba(0,0,0,0.42);
    }}
    .info-row {{
      display: flex; align-items: center; gap: 16px;
      padding: 13px 0;
      border-bottom: 1px solid rgba(255,255,255,0.09);
    }}
    .info-row:last-child {{ border-bottom: none; }}
    .row-ico {{
      width: 42px; height: 42px; border-radius: 12px; flex-shrink: 0;
      background: rgba(245,184,46,0.14);
      border: 1px solid rgba(245,184,46,0.38);
      color: #FCD34D;
      display: flex; align-items: center; justify-content: center;
    }}
    .row-ico svg {{ width: 22px; height: 22px; }}
    .row-lbl {{
      width: 195px; flex-shrink: 0;
      font-size: 20px; font-weight: 600; color: #94A3B8;
    }}
    .row-val {{
      flex: 1; font-size: 22px; font-weight: 800; color: #F8FAFC;
      line-height: 1.25;
    }}
    .strip-stack {{
      position: relative; z-index: 2;
      display: flex; flex-direction: column; gap: 12px;
    }}
    .strip-card {{
      display: flex; align-items: center; justify-content: space-between; gap: 16px;
      background: linear-gradient(90deg, rgba(18,38,74,0.92) 0%, rgba(11,24,50,0.90) 100%);
      border: 1px solid rgba(255,255,255,0.13);
      border-left: 6px solid #F5B82E;
      border-radius: 16px;
      padding: 15px 22px;
      box-shadow: 0 8px 20px rgba(0,0,0,0.3);
    }}
    .strip-card:nth-child(even) {{ border-left-color: #EF4444; }}
    .strip-left {{ display: flex; flex-direction: column; gap: 3px; min-width: 0; flex: 1; }}
    .strip-title {{ font-size: 23px; font-weight: 800; color: #FFFFFF; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
    .strip-meta {{ font-size: 16px; font-weight: 600; color: #94A3B8; }}
    .strip-pill {{
      flex-shrink: 0;
      background: linear-gradient(135deg, #F5B82E, #D97706);
      color: #071124; font-weight: 900; font-size: 20px;
      padding: 8px 18px; border-radius: 999px;
      box-shadow: 0 4px 14px rgba(245,184,46,0.35);
    }}
    .data-table-card {{
      position: relative; z-index: 2;
      background: rgba(12,24,48,0.9);
      border: 1.5px solid rgba(125,211,252,0.32);
      border-radius: 22px; overflow: hidden;
      box-shadow: 0 18px 40px rgba(0,0,0,0.45);
    }}
    .dt-head {{
      display: grid; grid-template-columns: 0.95fr 1.35fr;
      background: linear-gradient(90deg, rgba(56,189,248,0.22), rgba(37,99,235,0.22));
      border-bottom: 1px solid rgba(125,211,252,0.3);
      padding: 15px 26px;
      font-size: 19px; font-weight: 800; color: #7DD3FC; letter-spacing: 0.8px; text-transform: uppercase;
    }}
    .dt-row {{
      display: grid; grid-template-columns: 0.95fr 1.35fr; align-items: center;
      padding: 15px 26px;
      border-bottom: 1px solid rgba(255,255,255,0.08);
    }}
    .dt-row:last-child {{ border-bottom: none; }}
    .dt-k {{ font-size: 20px; font-weight: 700; color: #CBD5E1; }}
    .dt-v {{ font-size: 21px; font-weight: 800; color: #FDE68A; text-align: right; }}
    .footer-block {{
      position: relative; z-index: 2;
      display: flex; flex-direction: column; align-items: center; gap: 12px;
      padding-top: 4px;
    }}
    .cta-line {{
      font-size: 22px; font-weight: 800; letter-spacing: 0.7px;
      color: #FDE68A; text-transform: uppercase;
    }}
    .footer-bar {{
      width: 100%; display: flex; align-items: center; justify-content: space-between;
    }}
    .domain-pill {{
      background: rgba(255,255,255,0.09);
      border: 1.5px solid rgba(255,255,255,0.34);
      border-radius: 999px;
      padding: 10px 26px;
      font-size: 21px; font-weight: 800; color: #FFFFFF; letter-spacing: 0.3px;
    }}
    .save-cue {{
      display: inline-flex; align-items: center; gap: 8px;
      background: rgba(245,184,46,0.14);
      border: 1px solid rgba(245,184,46,0.4);
      border-radius: 999px;
      padding: 9px 18px;
      font-size: 17px; font-weight: 700; color: #FCD34D;
    }}
    """


def build_template_html(template_type: str, payload: Dict[str, Any]) -> str:
    """3 v2.0 Ultra-HD boş şablondan birini payload ile doldurup tam HTML döndürür."""
    tpl = template_type if template_type in ("kurumsal_ilan", "coklu_kadro", "son_dakika_bulten") else "kurumsal_ilan"
    badge = _esc(tr_upper(payload.get("top_badge") or ("SON DAKİKA" if tpl == "son_dakika_bulten" else ("GÜNCEL ALIM LİSTESİ" if tpl == "coklu_kadro" else "YENİ İLAN GELDİ"))))
    right_tag = _esc(payload.get("top_right_tag") or ("2026" if tpl == "coklu_kadro" else "KAMU PERSONEL REHBERİ"))
    headline = _esc(tr_upper(_trunc(payload.get("headline") or "KAMU PERSONEL ALIMI", 64)))
    subheadline = _esc(tr_upper(_trunc(payload.get("subheadline") or "RESMİ BAŞVURU DUYURUSU", 68)))
    cta_text = _esc(tr_upper(payload.get("cta_text") or "BAŞVURU LİNKİ HİKAYEMİZDE"))
    photo_uri = payload.get("photo_data_uri") or resolve_stock_photo_data_uri(payload.get("photo_theme", "kamu_resmi"))
    logo_uri = payload.get("logo_data_uri") or ""
    inst_chip = _esc(_trunc(payload.get("institution_chip") or "T.C. Resmi Kurumu", 36))

    h_len = len(payload.get("headline") or "")
    h_size = "35px" if h_len > 48 else ("39px" if h_len > 36 else ("44px" if h_len > 24 else "50px"))

    if tpl == "kurumsal_ilan":
        rows = (payload.get("rows") or [])[:5]
        rows_html = "".join(
            f'<div class="info-row">'
            f'<div class="row-ico">{_ROW_ICONS[idx % len(_ROW_ICONS)]}</div>'
            f'<div class="row-lbl">{_esc(_trunc(r.get("label", "Bilgi"), 18))}</div>'
            f'<div class="row-val">{_esc(_trunc(r.get("value", "Resmi Kılavuzda"), 44))}</div>'
            f'</div>'
            for idx, r in enumerate(rows)
        )
        center_html = f'<div class="glass-card">{rows_html}</div>'
        hero_cls = "hero-wrap"
        logo_cls = "logo-badge"
        right_top_html = f'<span class="top-right-tag">{right_tag}</span>'
    elif tpl == "coklu_kadro":
        strips = (payload.get("strips") or [])[:5]
        strips_html = "".join(
            f'<div class="strip-card">'
            f'<div class="strip-left"><div class="strip-title">{_esc(_trunc(s.get("title", "Personel Kadrosu"), 38))}</div>'
            f'<div class="strip-meta">{_esc(_trunc(s.get("meta", "Resmi Başvuru Şartları"), 48))}</div></div>'
            f'<div class="strip-pill">{_esc(_trunc(s.get("quota", "Detay"), 14))}</div>'
            f'</div>'
            for s in strips
        )
        center_html = f'<div class="strip-stack">{strips_html}</div>'
        hero_cls = "hero-wrap compact"
        logo_cls = "logo-badge left"
        right_top_html = f'<span class="top-year-pill">{right_tag}</span>'
    else:
        col_l = _esc(payload.get("table_col_left") or "KRİTER / BAŞLIK")
        col_r = _esc(payload.get("table_col_right") or "RESMİ DETAY")
        trows = (payload.get("table_rows") or [])[:6]
        trows_html = "".join(
            f'<div class="dt-row"><div class="dt-k">{_esc(_trunc(r.get("label", ""), 26))}</div>'
            f'<div class="dt-v">{_esc(_trunc(r.get("value", ""), 34))}</div></div>'
            for r in trows
        )
        center_html = f'<div class="data-table-card"><div class="dt-head"><div>{col_l}</div><div style="text-align:right;">{col_r}</div></div>{trows_html}</div>'
        hero_cls = "hero-wrap ice-border"
        logo_cls = "logo-badge"
        right_top_html = f'<span class="top-right-tag">{right_tag}</span>'

    chip_html = "" if tpl == "coklu_kadro" else f'<div class="hero-caption-chip">{inst_chip}</div>'
    logo_html = f'<div class="{logo_cls}"><img src="{logo_uri}" alt="Kurum Logosu"></div>' if logo_uri else ""

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<style>{_common_css(tpl)}</style>
</head>
<body>
  <div class="canvas">
    <div class="top-accent-line"></div>
    <div class="grid-overlay"></div>

    <div class="topbar">
      <div class="pill-live"><span class="live-dot"></span><span>{badge}</span></div>
      {right_top_html}
    </div>

    <div class="{hero_cls}">
      <img src="{photo_uri}" alt="Kurum Görseli" class="hero-img">
      <div class="hero-vignette"></div>
      {chip_html}
      {logo_html}
    </div>

    <div class="headline-box">
      <div class="headline-main" style="font-size:{h_size};">{headline}</div>
      <div class="headline-sub">{subheadline}</div>
    </div>

    {center_html}

    <div class="footer-block">
      <div class="cta-line">{cta_text}</div>
      <div class="footer-bar">
        <div class="domain-pill">www.kamupersonelrehberiniz.me</div>
        <div class="save-cue"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M19 21l-7-5-7 5V5a2 2 0 012-2h10a2 2 0 012 2z"/></svg><span>Kaydet &amp; Paylaş</span></div>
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


def _build_multi_rows(item: Dict[str, Any]) -> List[Dict[str, str]]:
    pos_text = str(item.get("position") or item.get("title") or "")
    parts = [p.strip(" .,-:;") for p in re.split(r"[,/;]+|\bve\b", pos_text) if len(p.strip()) >= 3]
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


def select_best_template_and_payload(item: Dict[str, Any], item_type: str = "job") -> Dict[str, Any]:
    """İlan veya haber kaydını analiz edip en uygun v2.0 şablonu, logo, fotoğraf, caption ve skoru döner."""
    if item_type == "news":
        inst_raw = item.get("institution") or "Resmi Kurum"
        headline = item.get("headline") or item.get("title") or "Kamu Personel Gündemi"
        brand = resolve_institution_brand(inst_raw, headline)
        inst = _clean_inst_short(inst_raw, brand)
        photo_uri = resolve_stock_photo_data_uri(brand["photo_theme"], seed=int(item.get("id") or 2))
        cat_lbl = item.get("category_label") or "RESMİ BÜLTEN"
        pub_dt = item.get("publish_date_formatted") or "Güncel Duyuru"
        src = item.get("source_name") or "Resmi Kaynak"
        excerpt = item.get("excerpt") or item.get("summary") or ""
        trows = [
            {"label": "Kurum / Kaynak", "value": _trunc(inst, 34)},
            {"label": "Kategori", "value": _trunc(cat_lbl, 30)},
            {"label": "Yayın Tarihi", "value": _trunc(pub_dt, 28)},
            {"label": "Doğrulama", "value": f"Teyitli ({_trunc(src, 22)})"},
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
            "photo_theme": brand["photo_theme"],
            "photo_data_uri": photo_uri,
            "logo_data_uri": brand["logo_data_uri"],
            "institution_slug": brand["slug"],
            "table_col_left": "BİLGİ ALANI",
            "table_col_right": "RESMİ DETAY",
            "table_rows": trows,
            "cta_text": "DETAYLI KILAVUZ HİKAYEMİZDE",
        }
        slug_part = str(item.get("slug") or "").strip()
        news_link = f"https://kamupersonelrehberiniz.me/haber/{slug_part}/" if slug_part else "https://kamupersonelrehberiniz.me/haberler/"
        caption = (
            f"🚨 {headline}\n\n"
            f"🏛 Kurum: {inst}\n"
            f"🗓 Tarih: {pub_dt}\n"
            f"📝 Özet: {_trunc(excerpt, 240)}\n\n"
            f"🔗 Tam metin ve resmi kılavuz için sitemizi ziyaret edin:\n"
            f"👉 {news_link}\n\n"
            f"#SonDakika #KamuPersoneli #KPSS #Atama #MemurHaber #{brand['slug'].upper()}"
        )
        algo = compute_algorithm_score(payload, caption)
        return {"template_type": "son_dakika_bulten", "payload": payload, "caption": caption, "algo": algo, "brand": brand}

    # JOB
    inst = item.get("institution") or "Kamu Kurumu"
    title = item.get("title") or "Personel Alım İlanı"
    pos = item.get("position") or title
    brand = resolve_institution_brand(inst, title)
    photo_uri = resolve_stock_photo_data_uri(brand["photo_theme"], seed=int(item.get("id") or 2))
    quota = int(item.get("total_positions") or 0)
    quota_num_fmt = f"{quota:,}".replace(",", ".") if quota > 0 else ""
    sub_hero = f"{quota_num_fmt} PERSONEL ALIMI BAŞLADI!" if quota > 0 else _trunc(pos, 52)
    quota_str = item.get("quota_display") or (f"{quota_num_fmt} Personel".replace(",", ".") if quota > 0 else "Sözleşmeli / Kadrolu Alım")
    deadline = item.get("end_date_str") or "Resmi Kılavuzda"
    edu = _trunc(item.get("education_level") or "Resmi Kılavuzda Belirtilmiştir", 38)
    kpss = _extract_kpss_line(item)
    city = _clean_city(item.get("city"))

    multi_parts = [p for p in re.split(r"[,/;]+|\bve\b", str(pos)) if len(p.strip()) >= 3]
    use_multi = len(multi_parts) >= 3

    if use_multi:
        strips = _build_multi_rows(item)
        payload = {
            "template_type": "coklu_kadro",
            "top_badge": "GÜNCEL ALIM LİSTESİ",
            "top_right_tag": "2026 İLAN",
            "headline": _trunc(inst, 48),
            "subheadline": _trunc(sub_hero.upper(), 56),
            "institution_chip": brand["short_name"],
            "photo_theme": brand["photo_theme"],
            "photo_data_uri": photo_uri,
            "logo_data_uri": brand["logo_data_uri"],
            "institution_slug": brand["slug"],
            "strips": strips,
            "cta_text": "TÜM ŞARTLAR VE KADROLAR HİKAYEMİZDE",
        }
        tpl = "coklu_kadro"
    else:
        rows = [
            {"label": "Kontenjan", "value": f"{quota_num_fmt} Kişi (Resmi Kılavuz)" if quota > 0 else _trunc(pos, 38)},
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
            "subheadline": _trunc(sub_hero.upper(), 56),
            "institution_chip": brand["short_name"],
            "photo_theme": brand["photo_theme"],
            "photo_data_uri": photo_uri,
            "logo_data_uri": brand["logo_data_uri"],
            "institution_slug": brand["slug"],
            "rows": rows,
            "cta_text": "BAŞVURU VE DETAYLAR HİKAYEMİZDE",
        }
        tpl = "kurumsal_ilan"

    jid = item.get("id")
    link = f"https://kamupersonelrehberiniz.me/?ilan={jid}" if jid else "https://kamupersonelrehberiniz.me/"
    caption = (
        f"📢 {inst} — {quota_str}\n\n"
        f"📌 Kadro / Pozisyon: {_trunc(pos, 110)}\n"
        f"🎓 Öğrenim: {edu}\n"
        f"📊 KPSS Şartı: {kpss}\n"
        f"📍 Şehir: {city}\n"
        f"🗓 Son Başvuru: {deadline}\n\n"
        f"👉 Resmi kılavuz ve başvuru bağlantısı: {link}\n"
        f"💬 Yoruma KILAVUZ yazarak da ilana hızlıca ulaşabilirsiniz.\n\n"
        f"#KamuPersoneli #MemurAlımı #KPSS #Yeniİlan #İşİlanları #{brand['abbr'].replace('/', '')}"
    )
    algo = compute_algorithm_score(payload, caption)
    return {"template_type": tpl, "payload": payload, "caption": caption, "algo": algo, "brand": brand}
