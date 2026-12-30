"""
Kamu Personel Rehberi — Kod Çizimli Broadcast Motion-Graphics Reels/Shorts Motoru (v3.0)
========================================================================================
Playwright Headless Chromium + HTML5/CSS/SVG + Deterministik Timeline +
Edge-TTS WordBoundary Karaoke Alt Yazı + Hibrit Video Klip Overlay + Doğrudan FFmpeg Pipe.

5 Motion-Design Şablonu (1080×1920 @ 30fps):
  0. cinematic_feed    — Sinematik Feed Motion (Varsayılan: V1 Master 9:16 + 2.5D Kamera / Video Klip)
  1. kinetic_showcase  — Kinetik İlan Vitrini (Yedek 3 Sahne)
  2. breaking_news     — Son Dakika Haber Bülteni (Yedek)
  3. minimal_editorial — İsviçre Minimalist Dergi (Yedek)
  4. data_spotlight    — Çoklu Kadro & Fırsat Akışı (Yedek)
"""

from __future__ import annotations

import base64
import html
import json
import math
import re
import subprocess
import threading
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
FONT_REGULAR = ROOT_DIR / "graphics" / "assets" / "fonts" / "font.ttf"
FONT_BOLD = ROOT_DIR / "graphics" / "assets" / "fonts" / "font_bold.ttf"
LOGO_PATH = ROOT_DIR / "graphics" / "assets" / "logo.png"
VIDEO_CLIPS_DIR = ROOT_DIR / "graphics" / "assets" / "video_clips"

CAMERA_MODES = ("gimbal_orbit", "drone_push", "editorial_pan", "subtle_breathe")

REELS_STYLES: Dict[str, str] = {
    "cinematic_feed": "Sinematik Feed Motion (V1 Master 9:16)",
    "kinetic_showcase": "Kinetik İlan Vitrini",
    "breaking_news": "Son Dakika Haber Bülteni",
    "minimal_editorial": "İsviçre Minimalist Editoryal",
    "data_spotlight": "Çoklu Kadro & Fırsat Akışı",
}


def resolve_camera_mode(camera_mode: str = "gimbal_orbit") -> str:
    m = str(camera_mode or "gimbal_orbit").strip().lower()
    return m if m in CAMERA_MODES else "gimbal_orbit"


def resolve_reels_style(style: str = "auto", is_news: bool = False, template_type: str = "") -> str:
    s = str(style or "auto").strip().lower()
    if s in REELS_STYLES:
        return s
    _ = (is_news, template_type)
    return "cinematic_feed"


@lru_cache(maxsize=2)
def _font_data_uri(font_path_str: str) -> str:
    p = Path(font_path_str)
    if not p.is_file():
        return ""
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:font/ttf;base64,{b64}"


def _file_to_data_uri(path: Optional[Path]) -> str:
    if not path or not path.is_file():
        return ""
    ext = path.suffix.lower().lstrip(".")
    mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp", "svg": "image/svg+xml"}.get(ext, "image/jpeg")
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def build_proportional_word_timings(
    text_script: str,
    speech_duration_sec: float,
    start_offset: float = 0.45,
) -> List[Dict[str, Any]]:
    """
    Edge-TTS WordBoundary zaman damgası yoksa kelimeleri karakter uzunluğuna orantılı
    olarak konuşma süresine dağıtır (karaoke alt yazı senkronizasyonu).
    """
    words = [w for w in re.split(r"\s+", str(text_script or "").strip()) if w]
    if not words:
        return []
    total_speech = max(1.8, float(speech_duration_sec or 6.0))
    weights = [max(2, len(re.sub(r"[^\wçğıöşüÇĞİÖŞÜ]", "", w))) + (2.5 if w.endswith((".", "!", "?")) else (1.0 if w.endswith((",", ":", ";")) else 0.0)) for w in words]
    sum_w = sum(weights) or 1.0
    cur = float(start_offset)
    out: List[Dict[str, Any]] = []
    for w, wt in zip(words, weights):
        dur = total_speech * (wt / sum_w)
        out.append({"text": w, "start": round(cur, 3), "end": round(cur + dur, 3)})
        cur += dur
    return out


def _group_subtitle_phrases(word_timings: List[Dict[str, Any]], max_words: int = 4) -> List[Dict[str, Any]]:
    """Kelime zamanlamalarını ekranda rahat okunan 3–4 kelimelik karaoke öbeklerine böler."""
    if not word_timings:
        return []
    phrases: List[Dict[str, Any]] = []
    buf: List[Dict[str, Any]] = []
    char_len = 0
    for item in word_timings:
        w = str(item.get("text") or "").strip()
        if not w:
            continue
        if buf and (len(buf) >= max_words or char_len + len(w) > 28):
            phrases.append({
                "start": float(buf[0]["start"]),
                "end": float(buf[-1]["end"]),
                "words": buf,
            })
            buf = []
            char_len = 0
        buf.append({"text": w, "start": float(item.get("start") or 0.0), "end": float(item.get("end") or 0.0)})
        char_len += len(w) + 1
        if w.endswith((".", "!", "?")) and len(buf) >= 2:
            phrases.append({
                "start": float(buf[0]["start"]),
                "end": float(buf[-1]["end"]),
                "words": buf,
            })
            buf = []
            char_len = 0
    if buf:
        phrases.append({
            "start": float(buf[0]["start"]),
            "end": float(buf[-1]["end"]),
            "words": buf,
        })
    return phrases


def _normalize_cards(payload: Dict[str, Any], is_news: bool) -> List[Dict[str, str]]:
    """Payload içindeki rows / strips / table_rows verilerini tutarlı Sahne 2 kartlarına çevirir."""
    cards: List[Dict[str, str]] = []
    strips = payload.get("strips") if isinstance(payload.get("strips"), list) else []
    rows = payload.get("rows") if isinstance(payload.get("rows"), list) else []
    table_rows = payload.get("table_rows") if isinstance(payload.get("table_rows"), list) else []

    if strips and len(strips) >= 2:
        for s in strips[:5]:
            if isinstance(s, dict):
                cards.append({
                    "label": str(s.get("meta") or "Resmî Kadro")[:42],
                    "value": str(s.get("title") or "")[:44],
                    "tag": str(s.get("quota") or "AKTİF")[:18],
                })
    elif rows:
        for r in rows[:5]:
            if isinstance(r, dict):
                cards.append({
                    "label": str(r.get("label") or "Bilgi")[:32],
                    "value": str(r.get("value") or "Resmî Kılavuzda")[:48],
                    "tag": "",
                })
    elif table_rows:
        for r in table_rows[:4]:
            if isinstance(r, dict):
                cards.append({
                    "label": str(r.get("label") or "Detay")[:32],
                    "value": str(r.get("value") or "")[:48],
                    "tag": "",
                })

    if not cards:
        cards = [
            {"label": "Durum", "value": "Resmî Duyuru Yayımlandı" if is_news else "Başvurular Aktif", "tag": "GÜNCEL"},
            {"label": "Kaynak", "value": str(payload.get("source_text") or "Resmî Portal")[:46], "tag": ""},
            {"label": "Detaylar", "value": "kamupersonelrehberiniz.me", "tag": "KILAVUZ"},
        ]
    return cards[:5]


def _build_cinematic_feed_html(
    payload: Dict[str, Any],
    *,
    duration_sec: float = 14.0,
    is_news: bool = False,
    camera_mode: str = "gimbal_orbit",
    word_timings: Optional[List[Dict[str, Any]]] = None,
    show_subtitles: bool = True,
    bg_data_uri: str = "",
    logo_data_uri: str = "",
    transparent_bg: bool = False,
    platform_profile: str = "reels",
) -> str:
    """
    V1 Master 9:16 Sinematik Feed Motion HTML sahnesi.
    - platform_profile="reels": Tam ekran IG Reels (frame 28..1052 x 58..1862), simetrik masthead,
      sağ ikon rayı korumalı (x<=936), 4:5 profil ızgarası uyumlu (y=285..1635), kapanış Takip/Kaydet hapı.
    - platform_profile="shorts": YouTube Shorts güvenli alanı (52..910 x 138..1498), kapanış Abone hapı.
    - t <= 0.18s: %100 okunaklı Frame-0 Kapak Karesi (Meta thumb_offset=0 ile kilitlenir).
    """
    from graphics.html_studio import renderer as v1_renderer

    dur = max(3.0, min(20.0, float(duration_sec or 14.0)))
    cam_mode = resolve_camera_mode(camera_mode)
    prof = "shorts" if str(platform_profile or "reels").strip().lower() == "shorts" else "reels"
    is_reels = prof == "reels"
    tpl = "son_dakika_bulten" if is_news else str(payload.get("template_type") or "kurumsal_ilan")

    # Payload alanlarını V1 renderer beklentisine normalize et (test payload'larıyla tam uyum)
    norm_p = dict(payload or {})
    if not norm_p.get("headline"):
        norm_p["headline"] = norm_p.get("institution_title") or norm_p.get("institution_chip") or "KAMU PERSONEL REHBERİ"
    if not norm_p.get("subheadline"):
        norm_p["subheadline"] = norm_p.get("subtitle") or "RESMİ PERSONEL ALIMI"
    if not norm_p.get("rows") and isinstance(norm_p.get("cards"), list):
        norm_p["rows"] = norm_p["cards"]
    if not norm_p.get("meta_items") and not norm_p.get("rows"):
        cands = []
        if norm_p.get("kpss_text"):
            cands.append(str(norm_p["kpss_text"]))
        if norm_p.get("deadline_text"):
            cands.append(str(norm_p["deadline_text"]))
        if norm_p.get("city_text"):
            cands.append(str(norm_p["city_text"]))
        if cands:
            norm_p["meta_items"] = cands

    line1_raw, line2_raw, line3_raw = v1_renderer._build_headline_lines_from_payload(tpl, norm_p)
    meta_items_raw = v1_renderer._extract_meta_items(tpl, norm_p)

    # Uzunluk güvenli satır kırpma
    line1_txt = line1_raw[:34]
    line2_txt = line2_raw[:32]
    line3_txt = line3_raw[:32]

    max_len = max(len(line1_txt), len(line2_txt), len(line3_txt), 1)
    if max_len <= 18:
        h_px = 76
    elif max_len <= 22:
        h_px = 68
    elif max_len <= 26:
        h_px = 60
    else:
        h_px = 52
    try:
        hs = max(0.84, min(1.14, float(norm_p.get("headline_scale") or 1.0)))
    except Exception:
        hs = 1.0
    h_px = int(min(78, max(48, round(h_px * hs))))

    accent = "#EF4444" if is_news else "#F5B82E"
    gold = "#F5B82E"
    badge_red = "#B91C1C" if is_news else "#C81E1E"
    tint_rgb = "12, 6, 8" if is_news else "6, 8, 12"
    bg_base = "#0C0608" if is_news else "#06080C"

    status_raw = str(norm_p.get("top_badge") or ("SON DAKİKA" if is_news else "YENİ İLAN")).strip()
    if status_raw.upper() == "YENİ İLAN GELDİ":
        status_raw = "YENİ İLAN"
    status_esc = html.escape(status_raw[:20].upper())
    eyebrow_esc = html.escape(str(norm_p.get("eyebrow_text") or norm_p.get("eyebrow") or ("RESMİ BÜLTEN" if is_news else "RESMİ PERSONEL ALIMI"))[:32].upper())
    date_esc = html.escape(str(norm_p.get("date_text") or "GÜNCEL DUYURU")[:32].upper())
    cue_prefix_esc = html.escape(str(norm_p.get("cue_prefix") or ("Resmî duyuru metni ve tüm detaylar" if is_news else "Tüm başvuru şartları ve resmî kılavuz"))[:56])
    cue_hi_raw = str(norm_p.get("cue_highlight") or "açıklamada ↓")[:22]
    has_arrow = "↓" in cue_hi_raw
    cue_hi_word_esc = html.escape(cue_hi_raw.replace("↓", "").strip() or "açıklamada")
    cue_arrow_html = ' <span id="cta-arrow" class="cta-arrow">↓</span>' if has_arrow else ""

    src_raw = str(norm_p.get("source_text") or norm_p.get("institution_chip") or "T.C. Resmî Kaynak").strip()
    if not src_raw.lower().startswith("kaynak:"):
        src_raw = "Kaynak: " + src_raw[:24]
    src_esc = html.escape(src_raw[:32])

    font_reg_uri = _font_data_uri(str(FONT_REGULAR))
    font_bold_uri = _font_data_uri(str(FONT_BOLD))
    font_faces = ""
    if font_reg_uri:
        font_faces += "@font-face { font-family: 'KPRBody'; src: url('" + font_reg_uri + "') format('truetype'); font-weight: 400 600; }\n"
    if font_bold_uri:
        font_faces += "@font-face { font-family: 'KPRDisplay'; src: url('" + font_bold_uri + "') format('truetype'); font-weight: 700 900; }\n"

    def _build_word_spans(text_val: str, line_idx: int, start_t: float, step_t: float) -> str:
        words = [w for w in text_val.split() if w]
        spans = []
        for wi, w in enumerate(words):
            wt = start_t + wi * step_t
            spans.append(
                '<span class="hw" data-line="' + str(line_idx) + '" data-t="' + f"{wt:.3f}" + '">'
                + html.escape(w)
                + "</span>"
            )
        return " ".join(spans)

    w1_count = max(1, len(line1_txt.split()))
    w2_count = max(1, len(line2_txt.split()))
    step_t = 0.22
    l1_start = 0.56
    l2_start = max(1.30, l1_start + w1_count * step_t + 0.14)
    l3_start = max(2.25, l2_start + w2_count * step_t + 0.16)
    l2_end = l2_start + w2_count * step_t

    l1_html = _build_word_spans(line1_txt, 1, l1_start, step_t)
    l2_html = _build_word_spans(line2_txt, 2, l2_start, step_t)
    l3_html = ('<div class="hl-line hl-l3">' + _build_word_spans(line3_txt, 3, l3_start, step_t) + "</div>") if line3_txt else ""

    meta_parts: List[str] = []
    for idx, m_txt in enumerate(meta_items_raw[:3]):
        if idx > 0:
            meta_parts.append('<span class="meta-sep" data-mi="' + str(idx) + '"></span>')
        meta_parts.append('<span class="meta-item" data-mi="' + str(idx) + '">' + html.escape(m_txt[:24]) + "</span>")
    meta_html = "".join(meta_parts)

    if logo_data_uri:
        logo_html = '<img class="brand-logo" src="' + logo_data_uri + '" alt="KPR" />'
    else:
        logo_html = '<div class="brand-logo brand-mono">K</div>'

    if transparent_bg:
        html_bg_css = "transparent"
        bg_layer_html = '<div id="bg-photo" style="display:none;"></div>'
    elif bg_data_uri:
        html_bg_css = bg_base
        bg_layer_html = '<img id="bg-photo" class="bg-photo" src="' + bg_data_uri + '" alt="" />'
    else:
        html_bg_css = bg_base
        bg_layer_html = '<div id="bg-photo" class="bg-photo bg-grad-fallback"></div>'

    bokeh_html = "".join(
        '<div class="bkh" data-bi="' + str(i) + '"></div>' for i in range(10)
    )
    phrases = _group_subtitle_phrases(word_timings or [], max_words=4) if show_subtitles else []
    phrases_json = json.dumps(phrases, ensure_ascii=False)
    watermark_display = "block" if norm_p.get("show_watermark", True) is not False else "none"
    watermark_svg = v1_renderer.WATERMARK_SVG

    if is_reels:
        geo = {
            "__SVG_X__": "28",
            "__SVG_Y__": "58",
            "__SVG_W__": "1024",
            "__SVG_H__": "1804",
            "__SVG_NOTCH_X__": "540",
            "__SVG_NOTCH_TOP_Y1__": "58",
            "__SVG_NOTCH_TOP_Y2__": "72",
            "__SVG_BOTTOM_NOTCH__": f'<line x1="540" y1="1848" x2="540" y2="1862" stroke="{gold}" stroke-width="2" />',
            "__C_TL_TOP__": "57px",
            "__C_TL_LEFT__": "27px",
            "__C_TR_TOP__": "57px",
            "__C_TR_RIGHT__": "27px",
            "__C_BL_BOT__": "57px",
            "__C_BL_LEFT__": "27px",
            "__C_BR_BOT__": "57px",
            "__C_BR_RIGHT__": "27px",
            "__WM_TOP__": "248px",
            "__WM_LEFT__": "922px",
            "__MAST_TOP__": "152px",
            "__MAST_LEFT__": "56px",
            "__MAST_W__": "968px",
            "__CZ_TOP__": "822px",
            "__CZ_LEFT__": "68px",
            "__CZ_W__": "868px",
            "__SUB_TOP__": "1324px",
            "__SUB_LEFT__": "68px",
            "__SUB_W__": "868px",
            "__FP_TOP__": "1414px",
            "__FP_LEFT__": "68px",
            "__FP_W__": "868px",
            "__FP_H__": "64px",
            "__FOOT_TOP__": "1528px",
            "__FOOT_LEFT__": "56px",
            "__FOOT_W__": "880px",
            "__PROG_TOP__": "1606px",
            "__PROG_LEFT__": "56px",
            "__PROG_W__": "968px",
            "__FP_INNER_CLASS__": "follow-inner reels",
        }
        follow_lead = "🔔 KAMU GÜNDEMİ İÇİN TAKİP ET" if is_news else "🔔 YENİ ALIMLAR İÇİN TAKİP ET"
        follow_pill_inner = (
            '<div class="follow-inner reels">'
            '<span class="fp-lead">' + follow_lead + '</span>'
            '<span class="fp-sep">•</span>'
            '<span class="fp-handle">@kamupersonelrehberi</span>'
            '<span class="fp-save">KAYDET</span>'
            '</div>'
        )
    else:
        geo = {
            "__SVG_X__": "36",
            "__SVG_Y__": "138",
            "__SVG_W__": "888",
            "__SVG_H__": "1360",
            "__SVG_NOTCH_X__": "480",
            "__SVG_NOTCH_TOP_Y1__": "138",
            "__SVG_NOTCH_TOP_Y2__": "152",
            "__SVG_BOTTOM_NOTCH__": "",
            "__C_TL_TOP__": "137px",
            "__C_TL_LEFT__": "35px",
            "__C_TR_TOP__": "137px",
            "__C_TR_RIGHT__": "155px",
            "__C_BL_BOT__": "421px",
            "__C_BL_LEFT__": "35px",
            "__C_BR_BOT__": "421px",
            "__C_BR_RIGHT__": "155px",
            "__WM_TOP__": "256px",
            "__WM_LEFT__": "814px",
            "__MAST_TOP__": "162px",
            "__MAST_LEFT__": "52px",
            "__MAST_W__": "858px",
            "__CZ_TOP__": "805px",
            "__CZ_LEFT__": "52px",
            "__CZ_W__": "858px",
            "__SUB_TOP__": "1304px",
            "__SUB_LEFT__": "52px",
            "__SUB_W__": "858px",
            "__FP_TOP__": "1368px",
            "__FP_LEFT__": "52px",
            "__FP_W__": "858px",
            "__FP_H__": "44px",
            "__FOOT_TOP__": "1426px",
            "__FOOT_LEFT__": "52px",
            "__FOOT_W__": "858px",
            "__PROG_TOP__": "1490px",
            "__PROG_LEFT__": "52px",
            "__PROG_W__": "858px",
            "__FP_INNER_CLASS__": "follow-inner shorts",
        }
        follow_pill_inner = (
            '<div class="follow-inner shorts">'
            '<span>🔔 YENİ ALIMLAR İÇİN ABONE OL • BİLDİRİMLERİ AÇ</span>'
            '</div>'
        )

    tpl_doc = """<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8" />
<style>
__FONT_FACES__
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1080px;
  height: 1920px;
  overflow: hidden;
  background: __HTML_BG__;
  font-family: 'KPRBody', 'DejaVu Sans', Arial, sans-serif;
  color: #FFFFFF;
}
.stage {
  position: relative;
  width: 1080px;
  height: 1920px;
  overflow: hidden;
  background: __HTML_BG__;
}
.bg-wrap {
  position: absolute;
  inset: 0;
  overflow: hidden;
  z-index: 0;
}
.bg-photo {
  position: absolute;
  inset: -4%;
  width: 108%;
  height: 108%;
  object-fit: cover;
  object-position: center 20%;
  transform-origin: 50% 34%;
  will-change: transform;
}
.bg-grad-fallback {
  background: radial-gradient(ellipse at 45% 28%, #1B2845 0%, __BG_BASE__ 68%);
}
.scrim {
  position: absolute;
  inset: 0;
  z-index: 1;
  background: linear-gradient(180deg,
    rgba(__TINT_RGB__, 0.90) 0%,
    rgba(__TINT_RGB__, 0.78) 11%,
    rgba(__TINT_RGB__, 0.24) 20%,
    rgba(__TINT_RGB__, 0.04) 32%,
    rgba(__TINT_RGB__, 0.56) 44%,
    rgba(__TINT_RGB__, 0.87) 56%,
    rgba(__TINT_RGB__, 0.95) 72%,
    __BG_BASE__ 100%);
}
.vignette {
  position: absolute;
  inset: 0;
  z-index: 2;
  background: radial-gradient(ellipse at 46% 31%, transparent 46%, rgba(0,0,0,0.48) 100%);
}
#sweep {
  position: absolute;
  top: -120px;
  left: -340px;
  width: 340px;
  height: 1120px;
  z-index: 3;
  transform: rotate(22deg);
  background: linear-gradient(90deg, transparent, rgba(245,184,46,0.08), transparent);
  pointer-events: none;
}
#flash {
  position: absolute;
  inset: 0;
  z-index: 15;
  background: rgba(255, 248, 220, 1);
  opacity: 0;
  pointer-events: none;
}
.bokeh-layer {
  position: absolute;
  inset: 0;
  z-index: 3;
  pointer-events: none;
}
.bkh {
  position: absolute;
  border-radius: 50%;
  background: rgba(245, 184, 46, 0.24);
  filter: blur(1px);
}
.frame-svg {
  position: absolute;
  inset: 0;
  width: 1080px;
  height: 1920px;
  z-index: 5;
  pointer-events: none;
}
.corner { position: absolute; width: 28px; height: 28px; z-index: 6; pointer-events: none; }
.c-tl { top: __C_TL_TOP__; left: __C_TL_LEFT__; border-top: 3px solid __GOLD__; border-left: 3px solid __GOLD__; }
.c-tr { top: __C_TR_TOP__; right: __C_TR_RIGHT__; border-top: 3px solid __GOLD__; border-right: 3px solid __GOLD__; }
.c-bl { bottom: __C_BL_BOT__; left: __C_BL_LEFT__; border-bottom: 3px solid __GOLD__; border-left: 3px solid __GOLD__; }
.c-br { bottom: __C_BR_BOT__; right: __C_BR_RIGHT__; border-bottom: 3px solid __GOLD__; border-right: 3px solid __GOLD__; }
.watermark {
  position: absolute;
  top: __WM_TOP__;
  left: __WM_LEFT__;
  width: 90px;
  height: 90px;
  opacity: 0.12;
  z-index: 4;
  display: __WM_DISPLAY__;
  pointer-events: none;
}
.masthead {
  position: absolute;
  top: __MAST_TOP__;
  left: __MAST_LEFT__;
  width: __MAST_W__;
  height: 76px;
  z-index: 7;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1.5px solid rgba(255,255,255,0.16);
  padding-bottom: 12px;
}
.masthead::before {
  content: "";
  position: absolute;
  left: 0;
  bottom: -1px;
  width: 68px;
  height: 2.5px;
  background: __ACCENT__;
}
.masthead::after {
  content: "";
  position: absolute;
  right: 0;
  bottom: -1px;
  width: 68px;
  height: 2.5px;
  background: __ACCENT__;
}
.brand { display: flex; align-items: center; gap: 13px; }
.brand-logo {
  width: 54px;
  height: 54px;
  border-radius: 50%;
  object-fit: cover;
  border: 2px solid rgba(255,255,255,0.34);
  background: #0F172A;
}
.brand-mono {
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: 'KPRDisplay', sans-serif;
  font-weight: 900;
  font-size: 24px;
  color: __GOLD__;
}
.brand-row { display: flex; align-items: center; gap: 8px; }
.brand-kpr {
  font-family: 'KPRDisplay', sans-serif;
  font-weight: 900;
  font-size: 22px;
  letter-spacing: 0.04em;
  color: #FFFFFF;
}
.brand-tag {
  background: __BADGE_RED__;
  color: #FFFFFF;
  font-family: 'KPRDisplay', sans-serif;
  font-weight: 800;
  font-size: 13px;
  letter-spacing: 0.08em;
  padding: 4px 9px;
  border-radius: 3px;
}
.brand-sub {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.22em;
  color: rgba(255,255,255,0.74);
  margin-top: 4px;
}
.status-wrap { text-align: right; }
.status-row {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-family: 'KPRDisplay', sans-serif;
  font-weight: 800;
  font-size: 19px;
  letter-spacing: 0.12em;
  color: __ACCENT__;
}
.status-dot {
  width: 11px;
  height: 11px;
  border-radius: 50%;
  background: #EF4444;
  box-shadow: 0 0 0 5px rgba(239,68,68,0.28);
}
.status-date {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.16em;
  color: rgba(255,255,255,0.68);
  margin-top: 4px;
}
.content-zone {
  position: absolute;
  top: __CZ_TOP__;
  left: __CZ_LEFT__;
  width: __CZ_W__;
  z-index: 8;
  text-align: center;
}
.eyebrow {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  font-family: 'KPRDisplay', sans-serif;
  font-weight: 700;
  font-size: 15px;
  letter-spacing: 0.24em;
  color: rgba(255,255,255,0.92);
  margin-bottom: 20px;
}
.eye-line {
  width: 44px;
  height: 1.8px;
  background: __ACCENT__;
}
.eye-sq {
  width: 6px;
  height: 6px;
  background: __ACCENT__;
  transform: rotate(45deg);
}
.headline-box {
  position: relative;
  font-family: 'KPRDisplay', 'DejaVu Sans', Arial, sans-serif;
  font-weight: 900;
  font-size: __HEADLINE_PX__px;
  line-height: 1.09;
  letter-spacing: 0.01em;
  text-transform: uppercase;
  text-shadow: 0 8px 28px rgba(0,0,0,0.82);
}
.hl-line { margin-bottom: 4px; }
.hl-l1, .hl-l3 { color: #FFFFFF; }
.hl-l2 { color: __GOLD__; position: relative; }
.hw {
  display: inline-block;
  will-change: transform, opacity;
}
#divider {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  width: 460px;
  margin: 26px auto 20px;
}
.div-line {
  flex: 1;
  height: 1.8px;
  background: linear-gradient(90deg, transparent, __GOLD__);
}
.div-line.r {
  background: linear-gradient(90deg, __GOLD__, transparent);
}
.div-tick { width: 1.5px; height: 10px; background: rgba(255,255,255,0.42); }
.div-diamond {
  width: 10px;
  height: 10px;
  border: 2px solid __GOLD__;
  transform: rotate(45deg);
}
.meta-strip {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: nowrap;
  gap: 16px;
  font-family: 'KPRDisplay', sans-serif;
  font-weight: 700;
  font-size: 18px;
  letter-spacing: 0.09em;
  color: rgba(255,255,255,0.95);
  margin-bottom: 18px;
}
.meta-sep {
  width: 1.6px;
  height: 16px;
  background: rgba(245,184,46,0.78);
}
.meta-item { white-space: nowrap; }
#cta-line {
  font-size: 18.5px;
  font-weight: 500;
  color: rgba(255,255,255,0.74);
  letter-spacing: 0.02em;
}
#cta-hi {
  color: __GOLD__;
  font-weight: 800;
}
.cta-arrow { display: inline-block; }
#subtitle-pill {
  position: absolute;
  top: __SUB_TOP__;
  left: __SUB_LEFT__;
  width: __SUB_W__;
  min-height: 52px;
  z-index: 9;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  pointer-events: none;
}
.sub-inner {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  padding: 10px 22px;
  border-radius: 999px;
  background: rgba(6,8,12,0.76);
  border: 1.4px solid rgba(255,255,255,0.20);
  font-size: 25px;
  font-weight: 700;
  color: rgba(255,255,255,0.92);
}
.sub-word.active { color: __GOLD__; }
#follow-pill {
  position: absolute;
  top: __FP_TOP__;
  left: __FP_LEFT__;
  width: __FP_W__;
  height: __FP_H__;
  z-index: 9;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  pointer-events: none;
  will-change: transform, opacity;
}
.follow-inner.reels {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  height: 64px;
  padding: 0 26px;
  border-radius: 999px;
  background: rgba(10, 14, 22, 0.92);
  border: 2px solid __GOLD__;
  box-shadow: 0 0 24px rgba(245,184,46,0.34);
  white-space: nowrap;
}
.fp-lead {
  font-family: 'KPRDisplay', sans-serif;
  font-weight: 800;
  font-size: 17px;
  letter-spacing: 0.04em;
  color: __GOLD__;
}
.fp-sep { color: rgba(255,255,255,0.45); font-weight: 700; }
.fp-handle { font-size: 16px; font-weight: 700; color: #FFFFFF; }
.fp-save {
  background: __GOLD__;
  color: #090D16;
  font-family: 'KPRDisplay', sans-serif;
  font-weight: 800;
  font-size: 12.5px;
  letter-spacing: 0.08em;
  padding: 6px 12px;
  border-radius: 999px;
  margin-left: 4px;
}
.follow-inner.shorts {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 44px;
  padding: 0 24px;
  border-radius: 999px;
  background: rgba(18, 8, 12, 0.90);
  border: 1.6px solid #EF4444;
  font-family: 'KPRDisplay', sans-serif;
  font-weight: 800;
  font-size: 15.5px;
  letter-spacing: 0.05em;
  color: #FFFFFF;
  white-space: nowrap;
}
.footer {
  position: absolute;
  top: __FOOT_TOP__;
  left: __FOOT_LEFT__;
  width: __FOOT_W__;
  height: 48px;
  z-index: 8;
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  border-top: 1.4px solid rgba(255,255,255,0.16);
  padding-top: 8px;
}
.footer::before {
  content: "";
  position: absolute;
  top: -1px;
  left: 50%;
  transform: translateX(-50%);
  width: 116px;
  height: 2.5px;
  background: __ACCENT__;
}
.foot-l { font-size: 13.5px; font-weight: 600; color: rgba(255,255,255,0.68); text-align: left; }
.foot-c {
  font-family: 'KPRDisplay', sans-serif;
  font-size: 15px;
  font-weight: 800;
  letter-spacing: 0.12em;
  color: #FFFFFF;
  padding: 0 18px;
}
.foot-r { font-size: 12.5px; font-weight: 600; color: rgba(255,255,255,0.58); text-align: right; }
.progress-track {
  position: absolute;
  top: __PROG_TOP__;
  left: __PROG_LEFT__;
  width: __PROG_W__;
  height: 5px;
  background: rgba(255,255,255,0.14);
  z-index: 9;
}
#progress-fill {
  height: 100%;
  width: 8%;
  background: linear-gradient(90deg, __ACCENT__, __GOLD__);
}
</style>
</head>
<body>
<div class="stage">
  <div class="bg-wrap">__BG_LAYER__</div>
  <div class="scrim"></div>
  <div class="vignette"></div>
  <div id="sweep"></div>
  <div class="bokeh-layer">__BOKEH_HTML__</div>
  <div class="watermark">__WATERMARK_SVG__</div>

  <svg class="frame-svg" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">
    <rect id="svg-frame-rect" x="__SVG_X__" y="__SVG_Y__" width="__SVG_W__" height="__SVG_H__" fill="none" stroke="rgba(255,255,255,0.16)" stroke-width="1.5" />
    <line x1="__SVG_NOTCH_X__" y1="__SVG_NOTCH_TOP_Y1__" x2="__SVG_NOTCH_X__" y2="__SVG_NOTCH_TOP_Y2__" stroke="__GOLD__" stroke-width="2" />
    __SVG_BOTTOM_NOTCH__
  </svg>
  <div class="corner c-tl"></div>
  <div class="corner c-tr"></div>
  <div class="corner c-bl"></div>
  <div class="corner c-br"></div>

  <div class="masthead" id="masthead">
    <div class="brand">
      __LOGO_HTML__
      <div>
        <div class="brand-row">
          <span class="brand-kpr">KAMU PERSONEL</span>
          <span class="brand-tag">REHBERİ</span>
        </div>
        <div class="brand-sub">GÜNCEL • DOĞRU • HIZLI</div>
      </div>
    </div>
    <div class="status-wrap">
      <div class="status-row"><span class="status-dot" id="status-dot"></span><span>__STATUS_ESC__</span></div>
      <div class="status-date">__DATE_ESC__</div>
    </div>
  </div>

  <div class="content-zone">
    <div class="eyebrow" id="eyebrow">
      <span class="eye-line"></span><span class="eye-sq"></span>
      <span>__EYEBROW_ESC__</span>
      <span class="eye-sq"></span><span class="eye-line"></span>
    </div>
    <div class="headline-box">
      <div class="hl-line hl-l1">__L1_HTML__</div>
      <div class="hl-line hl-l2">__L2_HTML__</div>
      __L3_HTML__
    </div>
    <div id="divider">
      <div class="div-line"></div>
      <div class="div-tick"></div>
      <div class="div-diamond"></div>
      <div class="div-tick"></div>
      <div class="div-line r"></div>
    </div>
    <div class="meta-strip">__META_HTML__</div>
    <div id="cta-line">__CTA_PREFIX__ <span id="cta-hi">__CTA_WORD__</span>__CTA_ARROW__</div>
  </div>

  <div id="subtitle-pill"></div>
  <div id="follow-pill">__FOLLOW_PILL_INNER__</div>

  <div class="footer">
    <div class="foot-l">@kamupersonelrehberi</div>
    <div class="foot-c" id="foot-domain">KAMUPERSONELREHBERINIZ.ME</div>
    <div class="foot-r">__SRC_ESC__</div>
  </div>
  <div class="progress-track"><div id="progress-fill"></div></div>
  <div id="flash"></div>
</div>
<script>
(function () {
  const DUR = __DUR__;
  const CAM_MODE = "__CAM_MODE__";
  const PROF = "__PROF__";
  const L2_END = __L2_END__;
  const GOLD = "__GOLD__";
  const PHRASES = __PHRASES_JSON__;
  const BOKEH = [
    [0.14, 0.28, 9, 0.28, 0.3], [0.78, 0.22, 12, 0.22, 1.4], [0.31, 0.42, 8, 0.34, 2.1],
    [0.63, 0.35, 10, 0.26, 3.2], [0.22, 0.56, 8, 0.31, 4.0], [0.84, 0.49, 11, 0.20, 0.9],
    [0.48, 0.26, 7, 0.37, 2.8], [0.55, 0.58, 9, 0.25, 5.1], [0.11, 0.45, 7, 0.29, 1.7],
    [0.71, 0.61, 8, 0.23, 3.9]
  ];

  const bgPhoto = document.getElementById("bg-photo");
  const sweep = document.getElementById("sweep");
  const flash = document.getElementById("flash");
  const mast = document.getElementById("masthead");
  const dot = document.getElementById("status-dot");
  const eyebrow = document.getElementById("eyebrow");
  const divider = document.getElementById("divider");
  const ctaLine = document.getElementById("cta-line");
  const ctaHi = document.getElementById("cta-hi");
  const ctaArrow = document.getElementById("cta-arrow");
  const followPill = document.getElementById("follow-pill");
  const followInner = followPill ? followPill.querySelector(".follow-inner") : null;
  const footDom = document.getElementById("foot-domain");
  const progFill = document.getElementById("progress-fill");
  const subPill = document.getElementById("subtitle-pill");
  const words = Array.prototype.slice.call(document.querySelectorAll(".hw"));
  const metaItems = Array.prototype.slice.call(document.querySelectorAll(".meta-item"));
  const metaSeps = Array.prototype.slice.call(document.querySelectorAll(".meta-sep"));
  const bokehEls = Array.prototype.slice.call(document.querySelectorAll(".bkh"));

  const clamp01 = (v) => Math.max(0, Math.min(1, v));
  const prog = (t, a, b) => clamp01((t - a) / Math.max(0.001, b - a));
  const easeOutCubic = (x) => 1 - Math.pow(1 - clamp01(x), 3);
  const easeInOutSine = (x) => -(Math.cos(Math.PI * clamp01(x)) - 1) / 2;

  function esc(s) {
    return String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  window.__setReelsTime = function (tRaw) {
    const t = Math.max(0, Math.min(DUR, Number(tRaw) || 0));
    const pAll = clamp01(t / Math.max(0.1, DUR));
    const isCover = t <= 0.18;

    // 1. 2.5D Sinematik Kamera Hareketi
    if (bgPhoto && bgPhoto.style.display !== "none") {
      let sc = 1.03, tx = 0, ty = -10;
      if (!isCover) {
        const e = easeInOutSine(pAll);
        if (CAM_MODE === "drone_push") {
          sc = 1.01 + 0.17 * e; tx = Math.sin(t * 0.42) * 10; ty = 14 - 38 * e;
        } else if (CAM_MODE === "editorial_pan") {
          sc = 1.14 + 0.02 * Math.sin(t * 0.55); tx = (e - 0.5) * -68; ty = Math.sin(t * 0.48) * 9 - 10;
        } else if (CAM_MODE === "subtle_breathe") {
          sc = 1.02 + 0.05 * e + 0.008 * Math.sin(t * 0.9); tx = Math.sin(t * 0.35) * 7; ty = Math.cos(t * 0.28) * 7 - 8;
        } else {
          sc = 1.03 + 0.12 * e + 0.008 * Math.sin(t * 0.85);
          tx = Math.sin(t * 0.52) * 20 + (e - 0.5) * -14;
          ty = Math.sin(t * 0.36) * 12 + (0.5 - e) * 18 - 10;
        }
      }
      bgPhoto.style.transform = "translate3d(" + tx.toFixed(1) + "px," + ty.toFixed(1) + "px,0) scale(" + sc.toFixed(4) + ")";
    }

    // 2. Işık Süpürmesi & Açılış Flaş Geçişi
    sweep.style.left = isCover ? "-480px" : (-380 + ((t * 150) % 1680)).toFixed(1) + "px";
    flash.style.opacity = (t > 0.18 && t < 0.30) ? (Math.sin(prog(t, 0.18, 0.30) * Math.PI) * 0.18).toFixed(3) : "0";

    // 3. Bokeh
    bokehEls.forEach((el, idx) => {
      const b = BOKEH[idx % BOKEH.length];
      const bx = (b[0] + Math.sin(t * b[3] + b[4]) * 0.025) * 1080;
      const by = (b[1] + Math.cos(t * b[3] * 0.8 + b[4]) * 0.020) * 1920;
      el.style.left = bx.toFixed(1) + "px";
      el.style.top = by.toFixed(1) + "px";
      el.style.width = b[2] + "px";
      el.style.height = b[2] + "px";
      el.style.opacity = (isCover ? 0.5 : 0.45 + 0.45 * Math.sin(t * 1.4 + b[4])).toFixed(2);
    });

    // 4. Masthead & Eyebrow
    const pMast = isCover ? 1 : easeOutCubic(prog(t, 0.20, 0.60));
    mast.style.opacity = pMast.toFixed(3);
    mast.style.transform = "translateY(" + (isCover ? 0 : (1 - pMast) * -16).toFixed(1) + "px)";
    dot.style.opacity = isCover ? "1" : (0.65 + 0.35 * Math.sin(t * 6.0)).toFixed(2);

    const pEye = isCover ? 1 : easeOutCubic(prog(t, 0.30, 0.72));
    eyebrow.style.opacity = pEye.toFixed(3);

    // 5. Kelime Kelime Haber Jeneriği Manşet
    const shimP = prog(t, L2_END + 0.10, L2_END + 0.90);
    words.forEach((wEl) => {
      const wt = Number(wEl.getAttribute("data-t")) || 0.5;
      const lineId = wEl.getAttribute("data-line");
      const p = isCover ? 1 : easeOutCubic(prog(t, wt, wt + 0.30));
      const sy = isCover ? 0 : (1 - p) * 28;
      const sc = isCover ? 1 : 1.10 - 0.10 * p;
      wEl.style.opacity = clamp01(p * 1.4).toFixed(3);
      wEl.style.transform = "translateY(" + sy.toFixed(1) + "px) scale(" + sc.toFixed(3) + ")";
      if (!isCover && lineId === "2" && shimP > 0 && shimP < 1) {
        wEl.style.color = (shimP > 0.35 && shimP < 0.65) ? "#FFF7D6" : GOLD;
      } else if (lineId === "2") {
        wEl.style.color = GOLD;
      }
    });

    // 6. Altın Elmas Ayırıcı
    const pDiv = isCover ? 1 : easeOutCubic(prog(t, 3.65, 4.20));
    divider.style.opacity = pDiv.toFixed(3);
    divider.style.transform = "scaleX(" + (isCover ? 1 : 0.25 + 0.75 * pDiv).toFixed(3) + ")";

    // 7. Tekrarsız 3'lü Meta Şeridi (5.45s'de tamamı oturur)
    metaItems.forEach((el, idx) => {
      const mStart = 4.05 + idx * 0.48;
      const pm = isCover ? 1 : easeOutCubic(prog(t, mStart, mStart + 0.42));
      const glow = (!isCover && t >= mStart && t <= mStart + 0.72) ? Math.sin(prog(t, mStart, mStart + 0.72) * Math.PI) : 0;
      el.style.opacity = pm.toFixed(3);
      el.style.transform = "translateY(" + (isCover ? 0 : (1 - pm) * 14).toFixed(1) + "px)";
      el.style.color = glow > 0.35 ? GOLD : "rgba(255,255,255,0.95)";
      el.style.textShadow = glow > 0.05 ? "0 0 14px rgba(245,184,46," + (glow * 0.85).toFixed(2) + ")" : "none";
    });
    metaSeps.forEach((el, idx) => {
      const pm = isCover ? 1 : easeOutCubic(prog(t, 4.05 + (idx + 1) * 0.48, 4.47 + (idx + 1) * 0.48));
      el.style.opacity = pm.toFixed(3);
    });

    // 8. CTA Satırı + Son 2.8s vurgu
    const pCta = isCover ? 1 : easeOutCubic(prog(t, 5.65, 6.20));
    const endStart = Math.max(6.8, DUR - 2.8);
    const pulse = (!isCover && t >= endStart) ? (0.5 + 0.5 * Math.sin((t - endStart) * 6.5)) : 0;
    ctaLine.style.opacity = pCta.toFixed(3);
    ctaLine.style.transform = "translateY(" + (isCover ? 0 : (1 - pCta) * 16).toFixed(1) + "px)";
    ctaHi.style.color = pulse > 0.35 ? "#FFF3B0" : GOLD;
    ctaHi.style.textShadow = pulse > 0.1 ? "0 0 16px rgba(245,184,46," + (pulse * 0.9).toFixed(2) + ")" : "none";
    if (ctaArrow) {
      ctaArrow.style.transform = "translateY(" + ((!isCover && t >= endStart) ? (Math.sin((t - endStart) * 7.5) * 4).toFixed(1) : "0") + "px)";
    }
    footDom.style.color = pulse > 0.4 ? GOLD : "#FFFFFF";

    // 8b. Kapanış Takip & Kaydet (Reels) / Abone (Shorts) Etkileşim Barı
    if (followPill) {
      const followStart = PROF === "reels" ? Math.max(6.8, DUR - 3.0) : Math.max(7.2, DUR - 2.6);
      if (isCover || t < followStart) {
        followPill.style.opacity = "0";
      } else {
        const pf = easeOutCubic(prog(t, followStart, followStart + 0.46));
        const fp = 0.5 + 0.5 * Math.sin((t - followStart) * 5.2);
        followPill.style.opacity = clamp01(pf * 1.4).toFixed(3);
        followPill.style.transform = "translateY(" + ((1 - pf) * 18).toFixed(1) + "px) scale(" + (0.90 + 0.10 * pf).toFixed(3) + ")";
        if (followInner && PROF === "reels") {
          followInner.style.borderColor = fp > 0.45 ? "#FDE68A" : GOLD;
          followInner.style.boxShadow = "0 0 " + (18 + fp * 14).toFixed(0) + "px rgba(245,184,46," + (0.28 + fp * 0.24).toFixed(2) + ")";
        }
      }
    }

    // 9. Karaoke Alt Yazı
    let active = null;
    if (!isCover) {
      for (let i = 0; i < PHRASES.length; i++) {
        const ph = PHRASES[i];
        if (t >= ph.start - 0.06 && t <= ph.end + 0.22) {
          active = ph;
          break;
        }
      }
    }
    if (active && active.words && active.words.length) {
      subPill.style.opacity = "1";
      subPill.innerHTML = '<div class="sub-inner">' + active.words.map((w) => {
        const isOn = t >= w.start - 0.04 && t <= w.end + 0.10;
        return '<span class="sub-word' + (isOn ? " active" : "") + '">' + esc(w.text) + "</span>";
      }).join(" ") + "</div>";
    } else {
      subPill.style.opacity = "0";
    }

    // 10. İlerleme Çubuğu
    progFill.style.width = ((isCover ? 0.08 : pAll) * 100).toFixed(2) + "%";
  };

  window.__setReelsTime(0);
})();
</script>
</body>
</html>"""

    replacements = {
        "__FONT_FACES__": font_faces,
        "__HTML_BG__": html_bg_css,
        "__BG_BASE__": bg_base,
        "__TINT_RGB__": tint_rgb,
        "__ACCENT__": accent,
        "__GOLD__": gold,
        "__BADGE_RED__": badge_red,
        "__HEADLINE_PX__": str(h_px),
        "__WM_DISPLAY__": watermark_display,
        "__BG_LAYER__": bg_layer_html,
        "__BOKEH_HTML__": bokeh_html,
        "__WATERMARK_SVG__": watermark_svg,
        "__LOGO_HTML__": logo_html,
        "__STATUS_ESC__": status_esc,
        "__DATE_ESC__": date_esc,
        "__EYEBROW_ESC__": eyebrow_esc,
        "__L1_HTML__": l1_html,
        "__L2_HTML__": l2_html,
        "__L3_HTML__": l3_html,
        "__META_HTML__": meta_html,
        "__CTA_PREFIX__": cue_prefix_esc,
        "__CTA_WORD__": cue_hi_word_esc,
        "__CTA_ARROW__": cue_arrow_html,
        "__FOLLOW_PILL_INNER__": follow_pill_inner,
        "__SRC_ESC__": src_esc,
        "__DUR__": f"{dur:.3f}",
        "__CAM_MODE__": cam_mode,
        "__PROF__": prof,
        "__L2_END__": f"{l2_end:.3f}",
        "__PHRASES_JSON__": phrases_json,
    }
    replacements.update(geo)
    doc = tpl_doc
    for k, v in replacements.items():
        doc = doc.replace(k, v)
    return doc


def build_reels_motion_html(
    payload: Dict[str, Any],
    *,
    duration_sec: float = 14.0,
    is_news: bool = False,
    reels_style: str = "auto",
    camera_mode: str = "gimbal_orbit",
    word_timings: Optional[List[Dict[str, Any]]] = None,
    show_subtitles: bool = True,
    bg_data_uri: str = "",
    logo_data_uri: str = "",
    transparent_bg: bool = False,
    platform_profile: str = "reels",
) -> str:
    """
    Playwright Chromium için %100 bağımsız (CDN'siz), 1080×1920 deterministik
    motion-graphics HTML sahnesi üretir. window.__setReelsTime(tSec) ile her kare sürülür.
    """
    style = resolve_reels_style(reels_style, is_news=is_news, template_type=str(payload.get("template_type") or ""))
    if style == "cinematic_feed":
        return _build_cinematic_feed_html(
            payload,
            duration_sec=duration_sec,
            is_news=is_news,
            camera_mode=camera_mode,
            word_timings=word_timings,
            show_subtitles=show_subtitles,
            bg_data_uri=bg_data_uri,
            logo_data_uri=logo_data_uri,
            transparent_bg=transparent_bg,
            platform_profile=platform_profile,
        )
    dur = max(3.0, min(20.0, float(duration_sec or 12.0)))

    accent = "#EF4444" if style == "breaking_news" else ("#06B6D4" if style == "data_spotlight" else "#F5B82E")
    accent_gold = "#F5B82E"
    bg_tint = "rgba(18, 7, 10, 0.72)" if style == "breaking_news" else ("rgba(5, 11, 20, 0.74)" if style == "data_spotlight" else "rgba(6, 9, 16, 0.72)")

    font_reg_uri = _font_data_uri(str(FONT_REGULAR))
    font_bold_uri = _font_data_uri(str(FONT_BOLD))

    top_badge = html.escape(str(payload.get("top_badge") or ("SON DAKİKA" if is_news else "YENİ RESMÎ İLAN"))[:28])
    eyebrow = html.escape(str(payload.get("eyebrow_text") or ("RESMİ BÜLTEN" if is_news else "RESMİ PERSONEL ALIMI"))[:36])
    line1 = html.escape(str(payload.get("line1") or payload.get("headline") or "KAMU PERSONEL REHBERİ")[:34])
    line2 = html.escape(str(payload.get("line2") or payload.get("subheadline") or "RESMÎ PERSONEL ALIMI")[:36])
    line3 = html.escape(str(payload.get("line3") or ("DETAYLAR AÇIKLAMADA" if is_news else "BAŞVURULARI BAŞLADI"))[:34])
    inst_chip = html.escape(str(payload.get("institution_chip") or payload.get("headline") or "Kamu Kurumu")[:34])
    date_txt = html.escape(str(payload.get("date_text") or "GÜNCEL DUYURU")[:32])
    meta_items = [html.escape(str(m)[:26]) for m in (payload.get("meta_items") or []) if str(m).strip()][:3]
    cards = _normalize_cards(payload, is_news=is_news)

    phrases = _group_subtitle_phrases(word_timings or [], max_words=4) if show_subtitles else []
    phrases_json = json.dumps(phrases, ensure_ascii=False)

    cards_html_parts: List[str] = []
    for idx, c in enumerate(cards):
        lbl = html.escape(c["label"])
        val = html.escape(c["value"])
        tag = html.escape(c["tag"])
        tag_html = f'<span class="card-tag">{tag}</span>' if tag else ""
        cards_html_parts.append(
            f'<div class="info-card" data-card-idx="{idx}">'
            f'  <div class="card-accent-bar"></div>'
            f'  <div class="card-body">'
            f'    <div class="card-top-row"><span class="card-lbl">{lbl}</span>{tag_html}</div>'
            f'    <div class="card-val">{val}</div>'
            f'  </div>'
            f'</div>'
        )
    cards_html = "\n".join(cards_html_parts)

    meta_pills_html = "".join(f'<span class="meta-pill" data-meta-idx="{i}">{m}</span>' for i, m in enumerate(meta_items))

    logo_block = (
        f'<div class="logo-ring" id="hero-logo"><img src="{logo_data_uri}" alt="" /></div>'
        if logo_data_uri
        else '<div class="logo-ring logo-monogram" id="hero-logo"><span>KPR</span></div>'
    )
    mini_logo = (
        f'<img class="s2-mini-logo" src="{logo_data_uri}" alt="" />'
        if logo_data_uri
        else '<div class="s2-mini-mono">K</div>'
    )
    bg_img_html = f'<img id="bg-photo" src="{bg_data_uri}" alt="" />' if bg_data_uri else '<div id="bg-photo" class="bg-grad-fallback"></div>'

    ticker_html = (
        '<div class="breaking-ticker" id="breaking-ticker">'
        '  <div class="ticker-track" id="ticker-track">'
        '    <span>🔴 SON DAKİKA</span><span>•</span><span>KAMU PERSONEL REHBERİ</span><span>•</span>'
        '    <span>RESMÎ DUYURU &amp; ATAMA BÜLTENİ</span><span>•</span><span>KAMUPERSONELREHBERİNİZ.ME</span><span>•</span>'
        '    <span>🔴 SON DAKİKA</span><span>•</span><span>KAMU PERSONEL REHBERİ</span><span>•</span>'
        '    <span>RESMÎ DUYURU &amp; ATAMA BÜLTENİ</span>'
        '  </div>'
        '</div>'
        if style == "breaking_news"
        else ""
    )

    eq_bars_html = "".join(f'<div class="eq-bar" data-eq="{i}"></div>' for i in range(24))
    cta_site = "kamupersonelrehberiniz.me/haberler" if is_news else "kamupersonelrehberiniz.me"

    font_faces = ""
    if font_reg_uri:
        font_faces += f"@font-face {{ font-family: 'KPRBody'; src: url('{font_reg_uri}') format('truetype'); font-weight: 400 600; }}\n"
    if font_bold_uri:
        font_faces += f"@font-face {{ font-family: 'KPRDisplay'; src: url('{font_bold_uri}') format('truetype'); font-weight: 700 900; }}\n"

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<style>
{font_faces}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{
  width: 1080px; height: 1920px; overflow: hidden;
  background: #05070c; color: #ffffff;
  font-family: 'KPRBody', 'Segoe UI', system-ui, sans-serif;
}}
#stage {{
  position: relative; width: 1080px; height: 1920px; overflow: hidden;
  background: #05070c;
}}
#bg-photo {{
  position: absolute; inset: -60px; width: 1200px; height: 2040px;
  object-fit: cover; transform-origin: center center;
  filter: brightness(0.36) contrast(1.12) saturate(1.08);
}}
.bg-grad-fallback {{
  background: radial-gradient(circle at 25% 20%, #1b2845 0%, #070b14 68%, #04060b 100%);
}}
#bg-scrim {{
  position: absolute; inset: 0;
  background:
    radial-gradient(circle at 50% 24%, rgba(245,184,46,0.14) 0%, transparent 55%),
    linear-gradient(180deg, rgba(5,7,12,0.72) 0%, {bg_tint} 45%, rgba(4,6,11,0.96) 100%);
}}
#bg-grid {{
  position: absolute; inset: 0; pointer-events: none;
  background-image:
    linear-gradient(rgba(255,255,255,0.032) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255,255,255,0.032) 1px, transparent 1px);
  background-size: 90px 90px;
  mask-image: radial-gradient(circle at 50% 45%, rgba(0,0,0,0.85) 20%, transparent 82%);
  -webkit-mask-image: radial-gradient(circle at 50% 45%, rgba(0,0,0,0.85) 20%, transparent 82%);
}}
#bg-vignette {{
  position: absolute; inset: 0; pointer-events: none;
  background: radial-gradient(circle at 50% 50%, transparent 48%, rgba(2,4,9,0.72) 100%);
}}
.ambient-orb {{
  position: absolute; border-radius: 50%; pointer-events: none;
  filter: blur(28px); will-change: transform, opacity;
}}
#orb-0 {{ width: 280px; height: 280px; background: rgba(245,184,46,0.16); left: 120px; top: 340px; }}
#orb-1 {{ width: 340px; height: 340px; background: rgba(56,189,248,0.12); right: 80px; top: 680px; }}
#orb-2 {{ width: 240px; height: 240px; background: rgba(99,102,241,0.14); left: 180px; top: 1120px; }}
#orb-3 {{ width: 200px; height: 200px; background: rgba(16,185,129,0.11); right: 160px; top: 260px; }}
#orb-4 {{ width: 300px; height: 300px; background: rgba(245,184,46,0.10); left: 390px; top: 1360px; }}
#light-sweep {{
  position: absolute; top: -200px; left: -500px; width: 420px; height: 2400px;
  background: linear-gradient(90deg, transparent, rgba(245,184,46,0.15), transparent);
  transform: rotate(18deg); pointer-events: none;
}}
#scene-wipe {{
  position: absolute; top: -260px; left: -700px; width: 560px; height: 2500px;
  background: linear-gradient(90deg, transparent, rgba(245,184,46,0.28), rgba(255,255,255,0.22), transparent);
  transform: rotate(16deg); pointer-events: none; opacity: 0; z-index: 26;
}}
.hero-line-clip {{
  overflow: hidden; max-width: 960px; padding: 2px 10px;
}}
.logo-halo {{
  position: relative; display: flex; align-items: center; justify-content: center; margin-bottom: 36px;
}}
#logo-pulse {{
  position: absolute; width: 224px; height: 224px; border-radius: 50%;
  border: 2.5px solid {accent_gold}; opacity: 0.45; pointer-events: none;
}}
.logo-halo .logo-ring {{ margin-bottom: 0; }}
.info-card {{
  position: relative;
  transition: none;
}}
.info-card.is-focus {{
  border-color: {accent_gold};
  background: rgba(18, 27, 48, 0.94);
  box-shadow: 0 22px 54px rgba(0,0,0,0.62), 0 0 28px rgba(245,184,46,0.22);
}}
.phone-btn-wrap {{ position: relative; }}
#phone-tap-ripple {{
  position: absolute; right: 44px; top: 50%; width: 54px; height: 54px; margin-top: -27px;
  border-radius: 50%; border: 3px solid #FFFFFF; background: rgba(255,255,255,0.25);
  pointer-events: none; opacity: 0;
}}
#svg-decor {{
  position: absolute; inset: 0; width: 1080px; height: 1920px; pointer-events: none;
}}
.top-segments {{
  position: absolute; top: 52px; left: 56px; right: 56px; display: flex; gap: 12px; z-index: 25;
}}
.seg-track {{
  flex: 1; height: 6px; border-radius: 99px; background: rgba(255,255,255,0.18); overflow: hidden;
}}
.seg-fill {{
  height: 100%; width: 0%; background: {accent}; border-radius: 99px;
}}
.breaking-ticker {{
  position: absolute; top: 82px; left: 0; right: 0; height: 54px;
  background: linear-gradient(90deg, #991B1B, #DC2626, #991B1B);
  border-top: 2px solid rgba(255,255,255,0.28); border-bottom: 2px solid rgba(245,184,46,0.75);
  display: flex; align-items: center; overflow: hidden; z-index: 24;
}}
.ticker-track {{
  display: flex; gap: 28px; white-space: nowrap;
  font-family: 'KPRDisplay', sans-serif; font-size: 26px; font-weight: 800; letter-spacing: 1.4px;
  padding-left: 40px;
}}
.brand-top-chip {{
  position: absolute; top: {'158px' if style == 'breaking_news' else '92px'}; left: 64px; right: 64px;
  display: flex; align-items: center; justify-content: space-between; z-index: 20;
}}
.brand-mark {{
  display: flex; align-items: center; gap: 14px;
  background: rgba(9,13,22,0.72); border: 1.5px solid rgba(255,255,255,0.16);
  padding: 12px 22px; border-radius: 999px;
}}
.brand-dot {{
  width: 14px; height: 14px; border-radius: 50%; background: {accent};
  box-shadow: 0 0 18px {accent};
}}
.brand-mark span {{
  font-family: 'KPRDisplay', sans-serif; font-size: 24px; letter-spacing: 1.2px; font-weight: 800; color: #F8FAFC;
}}
.date-chip {{
  font-size: 22px; font-weight: 700; color: rgba(255,255,255,0.82); letter-spacing: 0.8px;
  background: rgba(9,13,22,0.62); border: 1px solid rgba(255,255,255,0.14);
  padding: 10px 20px; border-radius: 999px;
}}

/* === SAHNE 1: KANCA & MARKA VURGUSU === */
.scene {{
  position: absolute; inset: 0; padding: 240px 68px 340px 68px;
  display: flex; flex-direction: column; justify-content: center;
  opacity: 0; pointer-events: none;
}}
#scene-1 {{ align-items: center; text-align: center; }}
.logo-ring {{
  width: 196px; height: 196px; border-radius: 50%;
  background: rgba(255,255,255,0.96);
  border: 5px solid {accent};
  box-shadow: 0 24px 68px rgba(0,0,0,0.65), 0 0 42px rgba(245,184,46,0.28);
  display: flex; align-items: center; justify-content: center;
  overflow: hidden; margin-bottom: 36px;
}}
.logo-ring img {{ width: 146px; height: 146px; object-fit: contain; }}
.logo-monogram {{
  background: linear-gradient(135deg, #1E293B, #0F172A);
  font-family: 'KPRDisplay', sans-serif; font-size: 56px; font-weight: 900; color: {accent_gold};
}}
.hero-badge {{
  display: inline-flex; align-items: center; gap: 12px;
  padding: 14px 32px; border-radius: 999px;
  background: {accent}; color: {'#FFFFFF' if style == 'breaking_news' else '#090D16'};
  font-family: 'KPRDisplay', sans-serif; font-size: 30px; font-weight: 900; letter-spacing: 2px;
  margin-bottom: 26px; box-shadow: 0 12px 36px rgba(0,0,0,0.45);
}}
.hero-eyebrow {{
  font-size: 28px; font-weight: 700; letter-spacing: 3px; color: rgba(255,255,255,0.78);
  margin-bottom: 22px; text-transform: uppercase;
}}
.hero-line {{
  font-family: 'KPRDisplay', sans-serif; font-weight: 900; line-height: 1.06;
  letter-spacing: 0.5px; text-transform: uppercase; max-width: 940px;
}}
#hero-l1 {{ font-size: 74px; color: #FFFFFF; margin-bottom: 12px; text-shadow: 0 8px 32px rgba(0,0,0,0.65); }}
#hero-l2 {{ font-size: 86px; color: {accent_gold}; margin-bottom: 16px; text-shadow: 0 10px 40px rgba(0,0,0,0.75); }}
#hero-l3 {{ font-size: 62px; color: #F8FAFC; text-shadow: 0 6px 28px rgba(0,0,0,0.65); }}
.hero-divider {{
  width: 340px; height: 7px; border-radius: 99px; margin: 34px auto 30px auto;
  background: linear-gradient(90deg, transparent, {accent}, transparent);
}}
.meta-row {{
  display: flex; flex-wrap: wrap; justify-content: center; gap: 16px; max-width: 920px;
}}
.meta-pill {{
  background: rgba(15, 23, 42, 0.78); border: 1.5px solid rgba(255,255,255,0.22);
  padding: 14px 26px; border-radius: 14px;
  font-family: 'KPRDisplay', sans-serif; font-size: 27px; font-weight: 800; color: #F8FAFC;
}}

/* === SAHNE 2: DETAY & CAM KARTLAR === */
#scene-2 {{ justify-content: flex-start; padding-top: 230px; }}
.s2-header {{
  display: flex; align-items: center; gap: 22px; margin-bottom: 34px;
  background: rgba(11, 16, 28, 0.82); border: 1.5px solid rgba(255,255,255,0.16);
  padding: 22px 28px; border-radius: 24px;
}}
.s2-mini-logo {{
  width: 78px; height: 78px; border-radius: 50%; background: #fff; padding: 8px;
  object-fit: contain; border: 3px solid {accent}; flex-shrink: 0;
}}
.s2-mini-mono {{
  width: 78px; height: 78px; border-radius: 50%; background: #1E293B; border: 3px solid {accent};
  display: flex; align-items: center; justify-content: center;
  font-family: 'KPRDisplay', sans-serif; font-size: 38px; font-weight: 900; color: {accent_gold}; flex-shrink: 0;
}}
.s2-head-txt {{ min-width: 0; }}
.s2-kicker {{ font-size: 22px; font-weight: 700; color: {accent}; letter-spacing: 1.6px; text-transform: uppercase; }}
.s2-title {{
  font-family: 'KPRDisplay', sans-serif; font-size: 40px; font-weight: 900; color: #FFFFFF;
  line-height: 1.12; margin-top: 4px;
}}
.cards-stack {{ display: flex; flex-direction: column; gap: 20px; }}
.info-card {{
  display: flex; align-items: stretch; gap: 0;
  background: rgba(13, 19, 34, 0.86);
  border: 1.5px solid rgba(255,255,255,0.14);
  border-radius: 22px; overflow: hidden;
  box-shadow: 0 18px 42px rgba(0,0,0,0.45);
}}
.card-accent-bar {{ width: 10px; background: {accent}; flex-shrink: 0; }}
.card-body {{ flex: 1; padding: 22px 28px; }}
.card-top-row {{ display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 6px; }}
.card-lbl {{ font-size: 23px; font-weight: 700; color: rgba(203, 213, 225, 0.88); text-transform: uppercase; letter-spacing: 1.1px; }}
.card-tag {{
  font-family: 'KPRDisplay', sans-serif; font-size: 21px; font-weight: 800;
  padding: 5px 14px; border-radius: 999px; background: rgba(245,184,46,0.18);
  color: {accent_gold}; border: 1px solid rgba(245,184,46,0.48);
}}
.card-val {{
  font-family: 'KPRDisplay', sans-serif; font-size: 38px; font-weight: 800; color: #FFFFFF; line-height: 1.18;
}}

/* === SAHNE 3: MOBİL SİTE ÖNİZLEME & CTA === */
#scene-3 {{ align-items: center; text-align: center; justify-content: center; padding-top: 200px; }}
.phone-mock {{
  width: 760px; border-radius: 44px; padding: 28px;
  background: linear-gradient(160deg, #131B2E 0%, #090E1A 100%);
  border: 3px solid rgba(245,184,46,0.55);
  box-shadow: 0 32px 90px rgba(0,0,0,0.72), 0 0 55px rgba(245,184,46,0.16);
  margin-bottom: 34px;
}}
.phone-bar {{
  display: flex; align-items: center; justify-content: space-between;
  background: rgba(255,255,255,0.08); border-radius: 999px;
  padding: 14px 26px; margin-bottom: 24px;
  font-size: 26px; font-weight: 700; color: #E2E8F0;
}}
.phone-lock {{ color: #10B981; font-weight: 800; }}
.phone-card {{
  background: rgba(255,255,255,0.06); border: 1.5px solid rgba(255,255,255,0.14);
  border-radius: 24px; padding: 28px; text-align: left;
}}
.phone-badge {{
  display: inline-block; padding: 7px 16px; border-radius: 8px;
  background: rgba(16,185,129,0.2); color: #34D399; font-weight: 800; font-size: 22px; margin-bottom: 14px;
}}
.phone-inst {{ font-family: 'KPRDisplay', sans-serif; font-size: 38px; font-weight: 900; color: #FFFFFF; margin-bottom: 8px; }}
.phone-sub {{ font-size: 27px; color: {accent_gold}; font-weight: 700; margin-bottom: 20px; }}
.phone-btn {{
  display: block; text-align: center; padding: 18px; border-radius: 16px;
  background: linear-gradient(90deg, {accent_gold}, #F59E0B); color: #090D16;
  font-family: 'KPRDisplay', sans-serif; font-size: 30px; font-weight: 900; letter-spacing: 0.8px;
}}
.cta-title {{
  font-family: 'KPRDisplay', sans-serif; font-size: 56px; font-weight: 900; color: #FFFFFF;
  line-height: 1.1; margin-bottom: 14px;
}}
.cta-sub {{
  font-size: 31px; font-weight: 700; color: {accent_gold}; letter-spacing: 0.6px; margin-bottom: 16px;
}}
.cta-comment-pill {{
  display: inline-flex; align-items: center; gap: 14px;
  padding: 16px 34px; border-radius: 999px;
  background: rgba(245,184,46,0.16); border: 2px solid {accent_gold};
  font-family: 'KPRDisplay', sans-serif; font-size: 30px; font-weight: 800; color: #FEF08A;
}}

/* === KARAOKE ALT YAZI & SES DALGASI (IG GÜVENLİ ALAN) === */
#subtitle-wrap {{
  position: absolute; left: 56px; right: 130px; bottom: 252px;
  display: flex; justify-content: center; z-index: 30; pointer-events: none;
}}
#subtitle-pill {{
  background: rgba(7, 10, 18, 0.86);
  border: 1.5px solid rgba(245, 184, 46, 0.45);
  border-radius: 20px; padding: 18px 30px;
  text-align: center; line-height: 1.3;
  box-shadow: 0 14px 36px rgba(0,0,0,0.6);
  opacity: 0;
}}
.sub-word {{
  display: inline-block; margin: 0 5px; padding: 2px 6px; border-radius: 10px;
  font-family: 'KPRDisplay', sans-serif; font-size: 40px; font-weight: 800; color: #F1F5F9;
}}
.sub-word.active {{
  color: {accent_gold}; background: rgba(245, 184, 46, 0.22);
  border: 1px solid rgba(245, 184, 46, 0.68);
  transform: scale(1.07);
  text-shadow: 0 0 22px rgba(245,184,46,0.55);
}}
#eq-wrap {{
  position: absolute; left: 68px; bottom: 176px;
  display: flex; align-items: flex-end; gap: 5px; height: 44px; z-index: 28;
}}
.eq-bar {{
  width: 6px; height: 10px; border-radius: 99px;
  background: linear-gradient(180deg, {accent_gold}, {accent});
  opacity: 0.9;
}}
.footer-brand {{
  position: absolute; right: 68px; bottom: 176px; z-index: 28;
  font-family: 'KPRDisplay', sans-serif; font-size: 25px; font-weight: 800;
  color: rgba(255,255,255,0.72); letter-spacing: 1px;
}}
#bottom-progress-track {{
  position: absolute; left: 0; right: 0; bottom: 0; height: 10px;
  background: rgba(255,255,255,0.12); z-index: 35;
}}
#bottom-progress-fill {{
  height: 100%; width: 0%; background: linear-gradient(90deg, {accent}, {accent_gold});
}}
</style>
</head>
<body>
<div id="stage">
  {bg_img_html}
  <div id="bg-scrim"></div>
  <div id="bg-grid"></div>
  <div id="bg-vignette"></div>
  <div class="ambient-orb" id="orb-0"></div>
  <div class="ambient-orb" id="orb-1"></div>
  <div class="ambient-orb" id="orb-2"></div>
  <div class="ambient-orb" id="orb-3"></div>
  <div class="ambient-orb" id="orb-4"></div>
  <div id="light-sweep"></div>
  <div id="scene-wipe"></div>

  <svg id="svg-decor" viewBox="0 0 1080 1920" fill="none" xmlns="http://www.w3.org/2000/svg">
    <rect id="svg-frame-rect" x="34" y="34" width="1012" height="1852" rx="34"
          stroke="{accent}" stroke-width="{'3' if style == 'minimal_editorial' else '2'}"
          stroke-opacity="{'0.72' if style == 'minimal_editorial' else '0.32'}"
          stroke-dasharray="5760" stroke-dashoffset="5760"/>
    <path id="hud-tl" d="M 54 114 L 54 54 L 114 54" stroke="{accent_gold}" stroke-width="4" stroke-linecap="round" stroke-dasharray="120" stroke-dashoffset="120"/>
    <path id="hud-tr" d="M 966 54 L 1026 54 L 1026 114" stroke="{accent_gold}" stroke-width="4" stroke-linecap="round" stroke-dasharray="120" stroke-dashoffset="120"/>
    <path id="hud-bl" d="M 54 1806 L 54 1866 L 114 1866" stroke="{accent_gold}" stroke-width="4" stroke-linecap="round" stroke-dasharray="120" stroke-dashoffset="120"/>
    <path id="hud-br" d="M 966 1866 L 1026 1866 L 1026 1806" stroke="{accent_gold}" stroke-width="4" stroke-linecap="round" stroke-dasharray="120" stroke-dashoffset="120"/>
    <circle id="svg-radar-1" cx="540" cy="640" r="240" stroke="{accent}" stroke-opacity="0.24" stroke-width="2" stroke-dasharray="1508" stroke-dashoffset="1508"/>
    <circle id="svg-radar-2" cx="540" cy="640" r="360" stroke="{accent_gold}" stroke-opacity="0.16" stroke-width="1.5" stroke-dasharray="14 14"/>
  </svg>

  <div class="top-segments">
    <div class="seg-track"><div class="seg-fill" id="seg-0"></div></div>
    <div class="seg-track"><div class="seg-fill" id="seg-1"></div></div>
    <div class="seg-track"><div class="seg-fill" id="seg-2"></div></div>
  </div>

  {ticker_html}

  <div class="brand-top-chip">
    <div class="brand-mark"><div class="brand-dot" id="live-dot"></div><span>KAMU PERSONEL REHBERİ</span></div>
    <div class="date-chip">{date_txt}</div>
  </div>

  <!-- SAHNE 1 -->
  <section class="scene" id="scene-1">
    <div class="logo-halo"><div id="logo-pulse"></div>{logo_block}</div>
    <div class="hero-badge" id="hero-badge">{top_badge}</div>
    <div class="hero-eyebrow" id="hero-eyebrow">{eyebrow}</div>
    <div class="hero-line-clip"><div class="hero-line" id="hero-l1">{line1}</div></div>
    <div class="hero-line-clip"><div class="hero-line" id="hero-l2">{line2}</div></div>
    <div class="hero-line-clip"><div class="hero-line" id="hero-l3">{line3}</div></div>
    <div class="hero-divider" id="hero-divider"></div>
    <div class="meta-row">{meta_pills_html}</div>
  </section>

  <!-- SAHNE 2 -->
  <section class="scene" id="scene-2">
    <div class="s2-header" id="s2-header">
      {mini_logo}
      <div class="s2-head-txt">
        <div class="s2-kicker">{top_badge} • DETAYLAR</div>
        <div class="s2-title">{inst_chip}</div>
      </div>
    </div>
    <div class="cards-stack">
      {cards_html}
    </div>
  </section>

  <!-- SAHNE 3 -->
  <section class="scene" id="scene-3">
    <div class="phone-mock" id="phone-mock">
      <div class="phone-bar">
        <span class="phone-lock">🔒 {cta_site}</span>
        <span>RESMÎ KILAVUZ</span>
      </div>
      <div class="phone-card">
        <div class="phone-badge">✓ DOĞRULANMIŞ KAMU DUYURUSU</div>
        <div class="phone-inst">{inst_chip}</div>
        <div class="phone-sub">{line2}</div>
        <div class="phone-btn-wrap"><div class="phone-btn">BAŞVURU ŞARTLARI &amp; KILAVUZ →</div><div id="phone-tap-ripple"></div></div>
      </div>
    </div>
    <div class="cta-title" id="cta-title">TÜM DETAYLAR SİTEMİZDE</div>
    <div class="cta-sub" id="cta-sub">👉 {cta_site}</div>
    <div class="cta-comment-pill" id="cta-pill">💬 YORUMA “KILAVUZ” YAZ • PROFİLDEKİ LİNKE TIKLA</div>
  </section>

  <div id="subtitle-wrap"><div id="subtitle-pill"></div></div>
  <div id="eq-wrap">{eq_bars_html}</div>
  <div class="footer-brand">@kamupersonelrehberi</div>
  <div id="bottom-progress-track"><div id="bottom-progress-fill"></div></div>
</div>

<script>
(function() {{
  const DURATION = {dur:.3f};
  const STYLE = {json.dumps(style)};
  const PHRASES = {phrases_json};

  const clamp01 = (v) => Math.max(0, Math.min(1, v));
  const prog = (t, t0, t1) => clamp01((t - t0) / Math.max(0.001, t1 - t0));
  const easeOutCubic = (x) => 1 - Math.pow(1 - clamp01(x), 3);
  const easeOutBack = (x) => {{
    const t = clamp01(x);
    const c1 = 1.70158, c3 = c1 + 1;
    return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
  }};

  const elBg = document.getElementById("bg-photo");
  const elSweep = document.getElementById("light-sweep");
  const elWipe = document.getElementById("scene-wipe");
  const elFrame = document.getElementById("svg-frame-rect");
  const elHudBrackets = ["hud-tl", "hud-tr", "hud-bl", "hud-br"].map((id) => document.getElementById(id));
  const elOrbs = [0, 1, 2, 3, 4].map((i) => document.getElementById("orb-" + i));
  const elRadar1 = document.getElementById("svg-radar-1");
  const elRadar2 = document.getElementById("svg-radar-2");
  const elLogoPulse = document.getElementById("logo-pulse");
  const elTapRipple = document.getElementById("phone-tap-ripple");
  const elS1 = document.getElementById("scene-1");
  const elS2 = document.getElementById("scene-2");
  const elS3 = document.getElementById("scene-3");
  const elSegs = [document.getElementById("seg-0"), document.getElementById("seg-1"), document.getElementById("seg-2")];
  const elSub = document.getElementById("subtitle-pill");
  const elBotFill = document.getElementById("bottom-progress-fill");
  const elLiveDot = document.getElementById("live-dot");
  const elTicker = document.getElementById("ticker-track");
  const eqBars = Array.from(document.querySelectorAll(".eq-bar"));
  const infoCards = Array.from(document.querySelectorAll(".info-card"));
  const metaPills = Array.from(document.querySelectorAll(".meta-pill"));

  const heroLogo = document.getElementById("hero-logo");
  const heroBadge = document.getElementById("hero-badge");
  const heroEyebrow = document.getElementById("hero-eyebrow");
  const heroL1 = document.getElementById("hero-l1");
  const heroL2 = document.getElementById("hero-l2");
  const heroL3 = document.getElementById("hero-l3");
  const heroDiv = document.getElementById("hero-divider");
  const s2Header = document.getElementById("s2-header");
  const phoneMock = document.getElementById("phone-mock");
  const ctaTitle = document.getElementById("cta-title");
  const ctaSub = document.getElementById("cta-sub");
  const ctaPill = document.getElementById("cta-pill");

  const s1End = DURATION * 0.28;
  const s2End = DURATION * 0.77;

  window.__setReelsTime = function(tRaw) {{
    const t = Math.max(0, Math.min(DURATION, Number(tRaw) || 0));
    const pAll = clamp01(t / DURATION);

    // 1. Arka plan, ortam bokeh küreleri & SVG köşe HUD çizimi
    const bgScale = 1.02 + 0.09 * pAll;
    const bgBlur = t >= s1End && t <= s2End ? 6.5 * easeOutCubic(prog(t, s1End, s1End + 0.5)) : 2;
    elBg.style.transform = "scale(" + bgScale.toFixed(4) + ") translateY(" + (-22 * pAll).toFixed(1) + "px)";
    elBg.style.filter = "brightness(" + (t >= s1End && t <= s2End ? 0.25 : 0.36) + ") contrast(1.14) blur(" + bgBlur.toFixed(1) + "px)";

    elOrbs.forEach((orb, idx) => {{
      if (!orb) return;
      const dx = Math.sin(t * (0.45 + idx * 0.12) + idx * 1.4) * (28 + idx * 6);
      const dy = Math.cos(t * (0.38 + idx * 0.10) + idx * 1.1) * (24 + idx * 5);
      const op = 0.55 + 0.4 * Math.sin(t * 1.3 + idx);
      orb.style.transform = "translate(" + dx.toFixed(1) + "px, " + dy.toFixed(1) + "px)";
      orb.style.opacity = op.toFixed(2);
    }});

    const sweepX = -520 + 2100 * ((t * 0.22) % 1);
    elSweep.style.left = sweepX.toFixed(1) + "px";

    // Diyagonal sahne geçiş süpürmesi (s1End ve s2End etrafında)
    let wipeOp = 0, wipeX = -700;
    const w1 = prog(t, s1End - 0.26, s1End + 0.22);
    const w2 = prog(t, s2End - 0.26, s2End + 0.22);
    if (w1 > 0 && w1 < 1) {{
      wipeOp = Math.sin(w1 * Math.PI) * 0.92;
      wipeX = -650 + 2100 * easeOutCubic(w1);
    }} else if (w2 > 0 && w2 < 1) {{
      wipeOp = Math.sin(w2 * Math.PI) * 0.92;
      wipeX = -650 + 2100 * easeOutCubic(w2);
    }}
    if (elWipe) {{
      elWipe.style.opacity = wipeOp.toFixed(3);
      elWipe.style.left = wipeX.toFixed(1) + "px";
    }}

    const frameDraw = easeOutCubic(prog(t, 0.05, 1.8));
    elFrame.setAttribute("stroke-dashoffset", String((5760 * (1 - frameDraw)).toFixed(1)));
    const hudDraw = easeOutCubic(prog(t, 0.05, 0.75));
    elHudBrackets.forEach((b) => {{ if (b) b.setAttribute("stroke-dashoffset", String((120 * (1 - hudDraw)).toFixed(1))); }});
    const radarDraw = easeOutCubic(prog(t, 0.1, 1.4));
    elRadar1.setAttribute("stroke-dashoffset", String((1508 * (1 - radarDraw)).toFixed(1)));
    elRadar2.setAttribute("transform", "rotate(" + (t * 16).toFixed(1) + " 540 640)");

    if (elLiveDot) {{
      const pulse = 0.65 + 0.35 * Math.sin(t * 6.5);
      elLiveDot.style.opacity = pulse.toFixed(2);
    }}
    if (elTicker) {{
      elTicker.style.transform = "translateX(" + (-(t * 135) % 980).toFixed(1) + "px)";
    }}

    // Üst 3 sahne segment barı + alt ilerleme
    elSegs[0].style.width = (prog(t, 0, s1End) * 100).toFixed(2) + "%";
    elSegs[1].style.width = (prog(t, s1End, s2End) * 100).toFixed(2) + "%";
    elSegs[2].style.width = (prog(t, s2End, DURATION) * 100).toFixed(2) + "%";
    elBotFill.style.width = (pAll * 100).toFixed(2) + "%";

    // 2. SAHNE 1 (0 -> s1End): Derinlik Zoom-Through & Kinetik Mask Reveal
    const s1In = easeOutCubic(prog(t, 0.0, 0.35));
    const s1ExitP = easeOutCubic(prog(t, s1End - 0.35, s1End));
    const s1Out = 1 - s1ExitP;
    const s1Op = s1In * s1Out;
    elS1.style.opacity = s1Op.toFixed(3);
    elS1.style.transform = "scale(" + (0.96 + 0.04 * s1In + 0.06 * s1ExitP).toFixed(4) + ")";
    if (s1Op > 0.005) {{
      const pLogo = easeOutBack(prog(t, 0.05, 0.65));
      heroLogo.style.transform = "scale(" + (0.45 + 0.55 * pLogo).toFixed(3) + ")";
      heroLogo.style.opacity = clamp01(prog(t, 0.05, 0.35)).toFixed(3);
      if (elLogoPulse) {{
        const lp = (t * 0.85) % 1;
        elLogoPulse.style.transform = "scale(" + (1 + 0.28 * lp).toFixed(3) + ")";
        elLogoPulse.style.opacity = ((1 - lp) * 0.55).toFixed(3);
      }}

      const pB = easeOutCubic(prog(t, 0.2, 0.6));
      heroBadge.style.transform = "translateY(" + (34 * (1 - pB)).toFixed(1) + "px)";
      heroBadge.style.opacity = pB.toFixed(3);

      const pE = easeOutCubic(prog(t, 0.32, 0.72));
      heroEyebrow.style.opacity = pE.toFixed(3);

      [heroL1, heroL2, heroL3].forEach((el, idx) => {{
        const pL = easeOutBack(prog(t, 0.38 + idx * 0.14, 0.86 + idx * 0.14));
        el.style.transform = "translateY(" + (96 * (1 - pL)).toFixed(1) + "px)";
        el.style.opacity = clamp01(prog(t, 0.38 + idx * 0.14, 0.66 + idx * 0.14)).toFixed(3);
      }});

      const pD = easeOutCubic(prog(t, 0.88, 1.42));
      heroDiv.style.transform = "scaleX(" + pD.toFixed(3) + ")";
      heroDiv.style.opacity = pD.toFixed(3);

      metaPills.forEach((pill, i) => {{
        const pm = easeOutCubic(prog(t, 1.02 + i * 0.13, 1.45 + i * 0.13));
        pill.style.transform = "translateY(" + (26 * (1 - pm)).toFixed(1) + "px)";
        pill.style.opacity = pm.toFixed(3);
      }});
    }}

    // 3. SAHNE 2 (s1End -> s2End): Kademeli Kart Girişi + Aktif Odak Taraması
    const s2In = easeOutCubic(prog(t, s1End - 0.16, s1End + 0.36));
    const s2ExitP = easeOutCubic(prog(t, s2End - 0.35, s2End));
    const s2Out = 1 - s2ExitP;
    const s2Op = s2In * s2Out;
    elS2.style.opacity = s2Op.toFixed(3);
    elS2.style.transform = "scale(" + (0.95 + 0.05 * s2In + 0.05 * s2ExitP).toFixed(4) + ")";
    if (s2Op > 0.005) {{
      const ph = easeOutCubic(prog(t, s1End, s1End + 0.48));
      s2Header.style.transform = "translateY(" + (-30 * (1 - ph)).toFixed(1) + "px)";
      s2Header.style.opacity = ph.toFixed(3);

      const s2Span = Math.max(1.2, (s2End - s1End) - 0.9);
      const focusIdx = infoCards.length ? Math.min(infoCards.length - 1, Math.floor(((t - (s1End + 0.45)) / s2Span) * infoCards.length)) : -1;

      infoCards.forEach((card, idx) => {{
        const tStart = s1End + 0.18 + idx * 0.24;
        const pc = easeOutBack(prog(t, tStart, tStart + 0.50));
        const dir = (STYLE === "data_spotlight" && idx % 2 === 1) ? 1 : -1;
        const shiftX = STYLE === "data_spotlight" ? dir * 70 * (1 - pc) : 0;
        const shiftY = STYLE === "data_spotlight" ? 0 : 44 * (1 - pc);
        const isFocus = (idx === focusIdx && t >= s1End + 0.45);
        const focusScale = isFocus ? 1.022 : 1.0;
        card.classList.toggle("is-focus", isFocus);
        card.style.transform = "translate(" + shiftX.toFixed(1) + "px, " + shiftY.toFixed(1) + "px) scale(" + focusScale.toFixed(3) + ")";
        card.style.opacity = clamp01(prog(t, tStart, tStart + 0.26)).toFixed(3);
      }});
    }}

    // 4. SAHNE 3 (s2End -> DURATION): Süzülen Telefon & CTA Tap-Ripple Halkası
    const s3In = easeOutCubic(prog(t, s2End - 0.16, s2End + 0.42));
    elS3.style.opacity = s3In.toFixed(3);
    if (s3In > 0.005) {{
      const pp = easeOutBack(prog(t, s2End, s2End + 0.65));
      const floatY = Math.sin((t - s2End) * 2.8) * 7 * clamp01(pp);
      phoneMock.style.transform = "translateY(" + (90 * (1 - pp) + floatY).toFixed(1) + "px) scale(" + (0.9 + 0.1 * pp).toFixed(3) + ")";
      if (elTapRipple) {{
        const rp = ((t - s2End) * 1.15) % 1;
        elTapRipple.style.transform = "scale(" + (0.6 + 1.25 * rp).toFixed(2) + ")";
        elTapRipple.style.opacity = (Math.max(0, 1 - rp) * 0.72 * clamp01(pp)).toFixed(3);
      }}
      const pt = easeOutCubic(prog(t, s2End + 0.26, s2End + 0.70));
      ctaTitle.style.opacity = pt.toFixed(3);
      ctaTitle.style.transform = "translateY(" + (24 * (1 - pt)).toFixed(1) + "px)";
      const ps = easeOutCubic(prog(t, s2End + 0.42, s2End + 0.88));
      ctaSub.style.opacity = ps.toFixed(3);
      const pc = easeOutBack(prog(t, s2End + 0.56, s2End + 1.02));
      ctaPill.style.opacity = clamp01(pc).toFixed(3);
      ctaPill.style.transform = "scale(" + (0.85 + 0.15 * pc).toFixed(3) + ")";
    }}

    // 5. Karaoke Alt Yazı & 24 Çubuklu Simetrik Ses Dalgası
    let isSpeaking = false;
    let activePhrase = null;
    for (let i = 0; i < PHRASES.length; i++) {{
      const ph = PHRASES[i];
      if (t >= ph.start - 0.06 && t <= ph.end + 0.18) {{
        activePhrase = ph;
        isSpeaking = true;
        break;
      }}
    }}
    if (activePhrase && t < s2End + 0.35) {{
      elSub.style.opacity = "1";
      elSub.innerHTML = activePhrase.words.map((w) => {{
        const isOn = t >= w.start - 0.04 && t <= w.end + 0.08;
        return '<span class="sub-word' + (isOn ? ' active' : '') + '">' + w.text.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;') + '</span>';
      }}).join(" ");
    }} else {{
      elSub.style.opacity = "0";
    }}

    const halfEq = eqBars.length / 2;
    eqBars.forEach((bar, idx) => {{
      const dist = Math.abs(idx - halfEq + 0.5) / halfEq;
      const env = 1.0 - 0.52 * dist;
      const wave = isSpeaking
        ? (10 + 32 * env * Math.abs(Math.sin(t * 11.2 + idx * 0.58)) * (0.65 + 0.35 * Math.cos(t * 4.7 + idx)))
        : (6 + 10 * env * Math.abs(Math.sin(t * 3.8 + idx * 0.45)));
      bar.style.height = wave.toFixed(1) + "px";
    }});
  }};

  window.__setReelsTime(0);
}})();
</script>
</body>
</html>"""


def _resolve_clean_bg_and_theme(
    payload: Dict[str, Any],
    is_news: bool,
    cover_image_path: Optional[Path],
) -> tuple[str, str]:
    """
    Çift-yazı önleme: Önce temiz ham stok fotoğrafını (photo_data_uri -> photo_url/photo_theme -> match_stock_theme)
    çözümler; ancak hiçbiri bulunamazsa cover_image_path yedeğine düşer.
    Dönüş: (bg_data_uri, theme_key)
    """
    theme_key = str(payload.get("photo_theme") or "").strip()
    bg_uri = str(payload.get("photo_data_uri") or "").strip()
    if bg_uri:
        return bg_uri, theme_key or ("sinav_kpss" if is_news else "kamu_resmi")

    try:
        from graphics.html_studio import renderer as v1_renderer

        explicit_url = str(payload.get("photo_url") or "").strip()
        if not explicit_url and not theme_key:
            matched_theme, matched_url, _ = v1_renderer.match_stock_theme(
                institution=str(payload.get("institution_chip") or payload.get("headline") or payload.get("institution_title") or ""),
                title=str(payload.get("headline") or payload.get("institution_title") or ""),
                position=str(payload.get("subheadline") or payload.get("subtitle") or ""),
                item_type="news" if is_news else "job",
            )
            theme_key = matched_theme
            explicit_url = matched_url
        resolved = v1_renderer.resolve_stock_photo_data_uri(
            photo_theme=theme_key,
            seed=int(payload.get("seed") or 1),
            explicit_rel_url=explicit_url,
        )
        if resolved:
            return resolved, theme_key or ("sinav_kpss" if is_news else "kamu_resmi")
    except Exception:
        pass

    if cover_image_path and cover_image_path.is_file():
        return _file_to_data_uri(cover_image_path), theme_key or ("sinav_kpss" if is_news else "kamu_resmi")
    return "", theme_key or ("sinav_kpss" if is_news else "kamu_resmi")


def _resolve_bg_video_clip(
    bg_video_path: Optional[Path],
    payload: Dict[str, Any],
    theme_key: str,
) -> Optional[Path]:
    candidates: List[Path] = []
    if bg_video_path:
        candidates.append(Path(bg_video_path))
    p_clip = str(payload.get("bg_video_path") or "").strip()
    if p_clip:
        candidates.append(Path(p_clip))
    if theme_key:
        for ext in (".mp4", ".webm"):
            candidates.append(VIDEO_CLIPS_DIR / f"{theme_key}{ext}")
    for c in candidates:
        try:
            if c.is_file() and c.stat().st_size > 10_000:
                return c
        except Exception:
            continue
    return None


def render_motion_reels_mp4(
    *,
    payload: Dict[str, Any],
    output_mp4_path: Path,
    audio_path: Path,
    voice_mp3_path: Optional[Path] = None,
    word_timings: Optional[List[Dict[str, Any]]] = None,
    duration_sec: int = 14,
    is_news: bool = False,
    reels_style: str = "auto",
    camera_mode: str = "gimbal_orbit",
    bg_video_path: Optional[Path] = None,
    show_subtitles: bool = True,
    music_volume: float = 0.16,
    cover_image_path: Optional[Path] = None,
    ffmpeg_bin: str = "ffmpeg",
    fps: int = 30,
    platform_profile: str = "reels",
) -> Dict[str, Any]:
    """
    Playwright headless Chromium ile 1080×1920 deterministik motion-graphics karelerini
    doğrudan FFmpeg stdin borusuna aktararak H.264 + AAC 128k FastStart MP4 üretir.
    Hibrit mod: tema/gönderi video klibi varsa PNG alpha overlay ile birleştirir,
    yoksa temiz ham stok fotoğraf üzerinde 2.5D sinematik kamera hareketi uygular.
    """
    from playwright.sync_api import sync_playwright

    dur = max(3, min(18, int(duration_sec or 14)))
    eff_profile = "shorts" if str(platform_profile or "reels").strip().lower() == "shorts" else "reels"
    vol = max(0.04, min(0.55, float(music_volume if music_volume is not None else 0.16)))
    eff_style = resolve_reels_style(reels_style, is_news=is_news, template_type=str(payload.get("template_type") or ""))
    eff_cam = resolve_camera_mode(camera_mode)
    output_mp4_path.parent.mkdir(parents=True, exist_ok=True)

    bg_uri, theme_key = _resolve_clean_bg_and_theme(payload, is_news=is_news, cover_image_path=cover_image_path)
    logo_uri = str(payload.get("logo_data_uri") or "").strip()
    if not logo_uri and LOGO_PATH.is_file():
        logo_uri = _file_to_data_uri(LOGO_PATH)

    eff_bg_video = _resolve_bg_video_clip(bg_video_path, payload, theme_key) if eff_style == "cinematic_feed" else None
    use_video_overlay = eff_bg_video is not None

    html_doc = build_reels_motion_html(
        payload,
        duration_sec=float(dur),
        is_news=is_news,
        reels_style=eff_style,
        camera_mode=eff_cam,
        word_timings=word_timings or [],
        show_subtitles=show_subtitles,
        bg_data_uri="" if use_video_overlay else bg_uri,
        logo_data_uri=logo_uri,
        transparent_bg=use_video_overlay,
        platform_profile=eff_profile,
    )

    total_frames = dur * fps
    fade_out_start = max(1.0, dur - 1.3)
    has_voice = bool(voice_mp3_path and voice_mp3_path.is_file() and voice_mp3_path.stat().st_size > 1000)

    vf_broadcast = "scale=1080:1920:in_range=full:out_range=tv,format=yuv420p"

    if use_video_overlay:
        # Input 0: şeffaf PNG overlay pipe, Input 1: looping arka plan klibi, Input 2: müzik, (Input 3: spiker)
        v_chain = (
            "[1:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,setsar=1,fps=" + str(fps) + "[bgv];"
            "[bgv][0:v]overlay=shortest=1:format=auto," + vf_broadcast + "[vout]"
        )
        if has_voice:
            filter_complex = (
                v_chain + ";"
                + f"[3:a]aformat=sample_rates=44100:channel_layouts=stereo,"
                + f"highpass=f=80,"
                + f"equalizer=f=185:width_type=o:width=1.2:g=2.4,"
                + f"equalizer=f=3200:width_type=o:width=1.1:g=1.6,"
                + f"acompressor=threshold=-18dB:ratio=2.8:attack=12:release=140:makeup=2,"
                + f"adelay=450|450,alimiter=limit=0.92,asplit=2[vo_mix][vo_sc];"
                + f"[2:a]aformat=sample_rates=44100:channel_layouts=stereo,"
                + f"volume={vol:.3f},afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_start:.2f}:d=1.3[bg_base];"
                + f"[bg_base][vo_sc]sidechaincompress=threshold=0.022:ratio=5.5:attack=35:release=420:makeup=1[bg_ducked];"
                + f"[bg_ducked][vo_mix]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                + f"alimiter=limit=0.95[aout]"
            )
            cmd = [
                ffmpeg_bin, "-y", "-nostats", "-loglevel", "error",
                "-f", "image2pipe", "-vcodec", "png", "-framerate", str(fps), "-i", "pipe:0",
                "-stream_loop", "-1", "-i", str(eff_bg_video),
                "-stream_loop", "-1", "-i", str(audio_path),
                "-i", str(voice_mp3_path),
                "-t", str(dur),
                "-filter_complex", filter_complex,
                "-map", "[vout]", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                "-profile:v", "main", "-level", "4.0", "-pix_fmt", "yuv420p",
                "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                "-r", str(fps),
                "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
                "-movflags", "+faststart",
                str(output_mp4_path),
            ]
        else:
            filter_complex = (
                v_chain + ";"
                + f"[2:a]aformat=sample_rates=44100:channel_layouts=stereo,"
                + f"volume={max(vol, 0.32):.3f},"
                + f"afade=t=in:st=0:d=0.7,afade=t=out:st={fade_out_start:.2f}:d=1.3[aout]"
            )
            cmd = [
                ffmpeg_bin, "-y", "-nostats", "-loglevel", "error",
                "-f", "image2pipe", "-vcodec", "png", "-framerate", str(fps), "-i", "pipe:0",
                "-stream_loop", "-1", "-i", str(eff_bg_video),
                "-stream_loop", "-1", "-i", str(audio_path),
                "-t", str(dur),
                "-filter_complex", filter_complex,
                "-map", "[vout]", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                "-profile:v", "main", "-level", "4.0", "-pix_fmt", "yuv420p",
                "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                "-r", str(fps),
                "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
                "-movflags", "+faststart",
                str(output_mp4_path),
            ]
    elif has_voice:
        filter_complex = (
            f"[0:v]{vf_broadcast}[vout];"
            f"[2:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"highpass=f=80,"
            f"equalizer=f=185:width_type=o:width=1.2:g=2.4,"
            f"equalizer=f=3200:width_type=o:width=1.1:g=1.6,"
            f"acompressor=threshold=-18dB:ratio=2.8:attack=12:release=140:makeup=2,"
            f"adelay=450|450,alimiter=limit=0.92,asplit=2[vo_mix][vo_sc];"
            f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"volume={vol:.3f},afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_start:.2f}:d=1.3[bg_base];"
            f"[bg_base][vo_sc]sidechaincompress=threshold=0.022:ratio=5.5:attack=35:release=420:makeup=1[bg_ducked];"
            f"[bg_ducked][vo_mix]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
            f"alimiter=limit=0.95[aout]"
        )
        cmd = [
            ffmpeg_bin, "-y", "-nostats", "-loglevel", "error",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "pipe:0",
            "-stream_loop", "-1", "-i", str(audio_path),
            "-i", str(voice_mp3_path),
            "-t", str(dur),
            "-filter_complex", filter_complex,
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-profile:v", "main", "-level", "4.0", "-pix_fmt", "yuv420p",
            "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-r", str(fps),
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            "-movflags", "+faststart",
            str(output_mp4_path),
        ]
    else:
        af = (
            f"aformat=sample_rates=44100:channel_layouts=stereo,"
            f"volume={max(vol, 0.32):.3f},"
            f"afade=t=in:st=0:d=0.7,afade=t=out:st={fade_out_start:.2f}:d=1.3"
        )
        cmd = [
            ffmpeg_bin, "-y", "-nostats", "-loglevel", "error",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "pipe:0",
            "-stream_loop", "-1", "-i", str(audio_path),
            "-t", str(dur),
            "-map", "0:v", "-map", "1:a",
            "-vf", vf_broadcast,
            "-af", af,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-profile:v", "main", "-level", "4.0", "-pix_fmt", "yuv420p",
            "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-r", str(fps),
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            "-movflags", "+faststart",
            str(output_mp4_path),
        ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    stderr_chunks: List[bytes] = []

    def _drain_stderr() -> None:
        assert proc.stderr is not None
        try:
            while True:
                chunk = proc.stderr.read(4096)
                if not chunk:
                    break
                stderr_chunks.append(chunk)
        except Exception:
            pass

    err_thread = threading.Thread(target=_drain_stderr, daemon=True)
    err_thread.start()

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            page.set_content(html_doc, wait_until="load")
            for frame_idx in range(total_frames):
                t_sec = frame_idx / float(fps)
                page.evaluate("window.__setReelsTime", t_sec)
                if use_video_overlay:
                    frame_bytes = page.screenshot(type="png", omit_background=True)
                else:
                    frame_bytes = page.screenshot(type="jpeg", quality=90)
                proc.stdin.write(frame_bytes)
            browser.close()
        proc.stdin.close()
        proc.wait(timeout=180)
        err_thread.join(timeout=5)
    except Exception:
        try:
            proc.stdin.close()
        except Exception:
            pass
        proc.kill()
        proc.wait(timeout=10)
        err_thread.join(timeout=2)
        raise

    stderr_bytes = b"".join(stderr_chunks)

    if proc.returncode != 0 or not output_mp4_path.exists():
        err_txt = (stderr_bytes or b"").decode("utf-8", errors="ignore")[-360:]
        raise RuntimeError(f"Motion Reels FFmpeg render hatası: {err_txt}")

    return {
        "output_path": str(output_mp4_path),
        "duration_sec": dur,
        "fps": fps,
        "total_frames": total_frames,
        "engine_mode": "motion_v3" if eff_style == "cinematic_feed" else "motion_v2",
        "reels_style": eff_style,
        "platform_profile": eff_profile,
        "camera_mode": eff_cam,
        "bg_video_used": use_video_overlay,
        "show_subtitles": bool(show_subtitles),
        "music_track": audio_path.name,
        "voiceover_used": has_voice,
        "size_bytes": output_mp4_path.stat().st_size,
    }
