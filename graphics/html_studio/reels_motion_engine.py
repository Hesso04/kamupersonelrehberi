"""
Kamu Personel Rehberi — Kod Çizimli Broadcast Motion-Graphics Reels Motoru (v2.0)
=================================================================================
Playwright Headless Chromium + HTML5/CSS/SVG + Deterministik Spring Timeline +
Edge-TTS WordBoundary Karaoke Alt Yazı + Doğrudan FFmpeg Pipe (sıfır geçici kare diski).

4 Profesyonel Motion-Design Şablonu (1080×1920 @ 30fps):
  1. kinetic_showcase  — Kinetik İlan Vitrini (3 Sahne: Kanca → Cam Kartlar → Mobil Site CTA)
  2. breaking_news     — Son Dakika Haber Bülteni (Kırmızı/Altın canlı ticker + editöryal kartlar)
  3. minimal_editorial — İsviçre Minimalist Dergi (SVG altın çerçeve çizimi + saf tipografi)
  4. data_spotlight    — Çoklu Kadro & Fırsat Akışı (3 segmentli şerit + dönüşümlü kadro kartları)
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

REELS_STYLES: Dict[str, str] = {
    "kinetic_showcase": "Kinetik İlan Vitrini",
    "breaking_news": "Son Dakika Haber Bülteni",
    "minimal_editorial": "İsviçre Minimalist Editoryal",
    "data_spotlight": "Çoklu Kadro & Fırsat Akışı",
}


def resolve_reels_style(style: str = "auto", is_news: bool = False, template_type: str = "") -> str:
    s = str(style or "auto").strip().lower()
    if s in REELS_STYLES:
        return s
    if is_news or template_type == "son_dakika_bulten":
        return "breaking_news"
    if template_type == "coklu_kadro":
        return "data_spotlight"
    return "kinetic_showcase"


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


def build_reels_motion_html(
    payload: Dict[str, Any],
    *,
    duration_sec: float = 12.0,
    is_news: bool = False,
    reels_style: str = "auto",
    word_timings: Optional[List[Dict[str, Any]]] = None,
    show_subtitles: bool = True,
    bg_data_uri: str = "",
    logo_data_uri: str = "",
) -> str:
    """
    Playwright Chromium için %100 bağımsız (CDN'siz), 1080×1920 deterministik
    motion-graphics HTML sahnesi üretir. window.__setReelsTime(tSec) ile her kare sürülür.
    """
    style = resolve_reels_style(reels_style, is_news=is_news, template_type=str(payload.get("template_type") or ""))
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


def render_motion_reels_mp4(
    *,
    payload: Dict[str, Any],
    output_mp4_path: Path,
    audio_path: Path,
    voice_mp3_path: Optional[Path] = None,
    word_timings: Optional[List[Dict[str, Any]]] = None,
    duration_sec: int = 12,
    is_news: bool = False,
    reels_style: str = "auto",
    show_subtitles: bool = True,
    music_volume: float = 0.16,
    cover_image_path: Optional[Path] = None,
    ffmpeg_bin: str = "ffmpeg",
    fps: int = 30,
) -> Dict[str, Any]:
    """
    Playwright headless Chromium ile 1080×1920 deterministik motion-graphics karelerini
    doğrudan FFmpeg stdin borusuna aktararak H.264 + AAC 128k Meta Reels MP4 üretir.
    """
    from playwright.sync_api import sync_playwright

    dur = max(3, min(18, int(duration_sec or 12)))
    vol = max(0.04, min(0.55, float(music_volume if music_volume is not None else 0.16)))
    eff_style = resolve_reels_style(reels_style, is_news=is_news, template_type=str(payload.get("template_type") or ""))
    output_mp4_path.parent.mkdir(parents=True, exist_ok=True)

    bg_uri = str(payload.get("photo_data_uri") or "").strip()
    if not bg_uri and cover_image_path and cover_image_path.is_file():
        bg_uri = _file_to_data_uri(cover_image_path)
    logo_uri = str(payload.get("logo_data_uri") or "").strip()

    html_doc = build_reels_motion_html(
        payload,
        duration_sec=float(dur),
        is_news=is_news,
        reels_style=eff_style,
        word_timings=word_timings or [],
        show_subtitles=show_subtitles,
        bg_data_uri=bg_uri,
        logo_data_uri=logo_uri,
    )

    total_frames = dur * fps
    fade_out_start = max(1.0, dur - 1.3)
    has_voice = bool(voice_mp3_path and voice_mp3_path.is_file() and voice_mp3_path.stat().st_size > 1000)

    vf_broadcast = "scale=1080:1920:in_range=full:out_range=tv,format=yuv420p"

    if has_voice:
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
                jpg_bytes = page.screenshot(type="jpeg", quality=90)
                proc.stdin.write(jpg_bytes)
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
        "engine_mode": "motion_v2",
        "reels_style": eff_style,
        "show_subtitles": bool(show_subtitles),
        "music_track": audio_path.name,
        "voiceover_used": has_voice,
        "size_bytes": output_mp4_path.stat().st_size,
    }
