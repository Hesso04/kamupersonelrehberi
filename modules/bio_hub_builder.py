"""
Kamu Personel Rehberi — Link-in-Bio (/bio/) Statik Ön-Derleyici
================================================================
- 192x192 WebP avatar üretir (~5 KB; 213 KB PNG yerine).
- ~1 KB boyutunda bio_summary.json üretir (1.3 MB jobs.json yerine).
- bio.css dosyasını güvenli biçimde küçültüp doğrudan <style> içine gömer (sıfır render-blocking CSS/font).
- bio_links.json içindeki profil, buton, sosyal medya ve opsiyonel bölümleri tam statik HTML olarak üretir.
- Sıfır AdSense.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

try:
    from PIL import Image
except ImportError:
    Image = None  # type: ignore[assignment]

BASE_URL = "https://kamupersonelrehberiniz.me"

THEME_COLORS: Dict[str, str] = {
    "indigo": "#6B60B4",
    "obsidian": "#111114",
    "snow": "#F4F4F6",
    "glass": "#F4F4F6",
    "forest": "#233D35",
    "emerald": "#233D35",
    "ocean": "#162B42",
    "midnight": "#162B42",
}

VALID_BTN_STYLES = {"rounded", "pill", "outline"}

TR_MONTHS_SHORT = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]

ICON_SVGS: Dict[str, str] = {
    "globe": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>',
    "telegram": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M22 2L11 13"/><path d="M22 2l-7 20-4-9-9-4 20-7z"/></svg>',
    "whatsapp": '<svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor"><path d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2 22l5.25-1.38a9.9 9.9 0 0 0 4.79 1.22h.01c5.46 0 9.91-4.45 9.91-9.91S17.5 2 12.04 2zm0 18.14h-.01a8.2 8.2 0 0 1-4.18-1.15l-.3-.18-3.11.82.83-3.04-.2-.31a8.18 8.18 0 0 1-1.26-4.37c0-4.54 3.69-8.23 8.23-8.23 2.2 0 4.27.86 5.82 2.41a8.18 8.18 0 0 1 2.41 5.82c0 4.54-3.69 8.23-8.23 8.23zm4.52-6.16c-.25-.12-1.47-.72-1.69-.81-.23-.08-.39-.12-.56.12-.16.25-.64.81-.79.97-.14.16-.29.19-.54.06-.25-.12-1.05-.39-1.99-1.23-.74-.66-1.23-1.47-1.38-1.72-.14-.25-.02-.38.11-.5.11-.11.25-.29.37-.43.12-.14.16-.25.25-.41.08-.16.04-.31-.02-.43-.06-.12-.56-1.34-.76-1.84-.2-.48-.41-.42-.56-.43h-.47c-.16 0-.43.06-.66.31-.23.25-.86.85-.86 2.07 0 1.22.89 2.4 1.01 2.56.12.16 1.75 2.67 4.24 3.74.59.26 1.05.41 1.41.52.59.19 1.13.16 1.56.1.48-.07 1.47-.6 1.67-1.18.21-.58.21-1.07.14-1.18-.06-.1-.22-.16-.47-.29z"/></svg>',
    "instagram": '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none"/></svg>',
    "youtube": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="5" width="20" height="14" rx="4"/><polygon points="10 9 15 12 10 15 10 9" fill="currentColor" stroke="none"/></svg>',
    "calculator": '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2" width="16" height="20" rx="2"/><line x1="8" y1="6" x2="16" y2="6"/><line x1="8" y1="11" x2="10" y2="11"/><line x1="14" y1="11" x2="16" y2="11"/><line x1="8" y1="15" x2="10" y2="15"/><line x1="14" y1="15" x2="16" y2="15"/></svg>',
    "wallet": '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12V7H5a2 2 0 0 1 0-4h14v4"/><path d="M3 5v14a2 2 0 0 0 2 2h16v-5"/><path d="M18 12a2 2 0 0 0 0 4h4v-4h-4z"/></svg>',
    "book": '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>',
    "bell": '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>',
    "briefcase": '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/></svg>',
    "link": '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>',
}


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def _safe_url(raw: Any) -> str:
    s = str(raw or "").strip()
    if not s:
        return ""
    if s.startswith("/") and not s.startswith("//"):
        return s
    try:
        parsed = urlparse(s)
        if parsed.scheme in {"https", "http", "mailto"} and (parsed.netloc or parsed.scheme == "mailto"):
            return s
    except ValueError:
        pass
    return ""


def _is_external(url: str) -> bool:
    return url.lower().startswith(("http://", "https://")) and "kamupersonelrehberiniz.me" not in url.lower()


def _minify_css(css_text: str) -> str:
    out = re.sub(r"/\*.*?\*/", "", css_text, flags=re.S)
    out = re.sub(r"\s+", " ", out)
    out = re.sub(r"\s*([{};,])\s*", r"\1", out)
    out = out.replace(";}", "}")
    return out.strip()


def _fmt_date_tr(iso: Any) -> str:
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", str(iso or ""))
    if not m:
        return str(iso or "")
    mi = int(m.group(2))
    return f"{int(m.group(3))} {TR_MONTHS_SHORT[mi - 1] if 1 <= mi <= 12 else m.group(2)}"


def _ensure_avatar_webp(website_dir: Path) -> None:
    src = website_dir / "assets" / "img" / "kpr_brand_logo.png"
    dst = website_dir / "assets" / "img" / "kpr_avatar_192.webp"
    if not src.exists() or Image is None:
        return
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return
    im = Image.open(src).convert("RGB")
    im = im.resize((192, 192), Image.Resampling.LANCZOS)
    im.save(dst, format="WEBP", quality=88, method=6)


def _write_bio_summary(
    website_dir: Path,
    open_jobs: List[Dict[str, Any]],
    job_slug_map: Dict[int, str],
    news_articles: List[Dict[str, Any]],
) -> Dict[str, Any]:
    top_jobs: List[Dict[str, Any]] = []
    for j in open_jobs[:6]:
        jid = j.get("id")
        if jid is None or not j.get("title"):
            continue
        slug = job_slug_map.get(int(jid))
        url = f"/ilan/{slug}/" if slug else (
            f"/{str(j['detail_url']).lstrip('/')}" if j.get("detail_url") else f"/?ilan={jid}"
        )
        top_jobs.append({
            "id": jid,
            "institution": str(j.get("institution") or "Kamu Kurumu")[:90],
            "title": str(j.get("title") or "")[:140],
            "end_date": str(j.get("application_end_date") or "")[:10],
            "url": url,
        })
    summary = {
        "open_jobs_count": len(open_jobs),
        "news_count": len(news_articles),
        "top_jobs": top_jobs,
    }
    summary_path = website_dir / "data" / "bio_summary.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return summary


def build_bio_hub_page(
    website_dir: Path,
    open_jobs: Optional[List[Dict[str, Any]]] = None,
    job_slug_map: Optional[Dict[int, str]] = None,
    news_articles: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """/bio/index.html sayfasını tam statik, inline CSS'li ve sıfır AdSense olarak üretir."""
    _ensure_avatar_webp(website_dir)
    summary = _write_bio_summary(
        website_dir,
        open_jobs or [],
        job_slug_map or {},
        news_articles or [],
    )

    cfg_path = website_dir / "data" / "bio_links.json"
    if not cfg_path.exists():
        return
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    profile = cfg.get("profile") or {}
    theme = str(profile.get("theme") or "indigo")
    if theme not in THEME_COLORS:
        theme = "indigo"
    btn_style = str(profile.get("button_style") or "rounded")
    if btn_style not in VALID_BTN_STYLES:
        btn_style = "rounded"
    theme_color = THEME_COLORS[theme]

    avatar_url = _safe_url(profile.get("avatar_url") or "/assets/img/kpr_avatar_192.webp") or "/assets/img/kpr_avatar_192.webp"
    name = str(profile.get("name") or "Kamu Personel Rehberi")
    handle = str(profile.get("handle") or "").strip()
    bio_text = str(profile.get("bio") or "").strip()
    verified = bool(profile.get("verified", False))
    updated_at = str(cfg.get("updated_at") or "")

    css_path = website_dir / "assets" / "css" / "bio.css"
    inline_css = _minify_css(css_path.read_text(encoding="utf-8")) if css_path.exists() else ""

    verified_html = (
        '<span class="bio-verified" title="Doğrulanmış" aria-label="Doğrulanmış">'
        '<svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.6" '
        'stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg></span>'
        if verified else ""
    )

    stats_html = ""
    if profile.get("show_live_stats") and (summary["open_jobs_count"] or summary["news_count"]):
        chips = []
        if summary["open_jobs_count"]:
            chips.append(f'<div class="bio-stat-chip">{summary["open_jobs_count"]} <span>açık ilan</span></div>')
        if summary["news_count"]:
            chips.append(f'<div class="bio-stat-chip">{summary["news_count"]} <span>haber</span></div>')
        stats_html = f'<div class="bio-stats-row">{"".join(chips)}</div>'

    links_parts: List[str] = []
    idx = 0
    for lnk in cfg.get("links") or []:
        if not isinstance(lnk, dict) or lnk.get("enabled") is False:
            continue
        url = _safe_url(lnk.get("url"))
        if not url:
            continue
        title = str(lnk.get("title") or lnk.get("id") or "Bağlantı")
        subtitle = str(lnk.get("subtitle") or "").strip()
        badge = str(lnk.get("badge") or "").strip()
        icon = ICON_SVGS.get(str(lnk.get("icon") or "link").lower(), ICON_SVGS["link"])
        ext_attrs = ' target="_blank" rel="noopener noreferrer"' if _is_external(url) else ""
        feat_cls = " featured" if lnk.get("featured") else ""
        badge_html = f'<span class="bio-link-badge">{_esc(badge)}</span>' if badge else ""
        sub_html = f'<span class="bio-link-sub">{_esc(subtitle)}</span>' if subtitle else ""
        links_parts.append(
            f'<div class="bio-link-row{feat_cls}" style="--i:{idx}">'
            f'<a href="{_esc(url)}" class="bio-link-btn" data-bio-click="{_esc(title)}"{ext_attrs}>'
            f'<span class="bio-link-icon" aria-hidden="true">{icon}</span>'
            f'<span class="bio-link-body">'
            f'<span class="bio-link-title">{_esc(title)}{badge_html}</span>'
            f'{sub_html}'
            f'</span>'
            f'<span aria-hidden="true"></span>'
            f'</a>'
            f'<button type="button" class="bio-link-more" aria-label="{_esc(title + " seçenekleri")}" '
            f'data-share-title="{_esc(title)}" data-share-url="{_esc(url)}">'
            f'<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
            f'<circle cx="12" cy="5" r="1.8"/><circle cx="12" cy="12" r="1.8"/><circle cx="12" cy="19" r="1.8"/></svg>'
            f'</button></div>'
        )
        idx += 1

    links_html = f'<nav class="bio-links-list" aria-label="Bağlantılar">{"".join(links_parts)}</nav>' if links_parts else ""

    tools_html = ""
    if profile.get("show_quick_tools"):
        tools_html = (
            '<section class="bio-section-block" aria-label="Hızlı Araçlar">'
            '<div class="bio-section-head"><h2 class="bio-section-title">Hızlı Araçlar</h2>'
            '<a href="/araclar/" class="bio-section-more" data-bio-click="Tüm Araçlar">Tümü →</a></div>'
            '<div class="bio-tools-grid">'
            '<a href="/araclar/kpss-puan-hesaplama/" class="bio-tool-pill" data-bio-click="KPSS Hesapla">KPSS Puan</a>'
            '<a href="/araclar/memur-maas-hesaplama/" class="bio-tool-pill" data-bio-click="Maaş Hesapla">2027 Maaş</a>'
            '<a href="/araclar/emekli-ikramiyesi-ve-kidem-tazminati/" class="bio-tool-pill" data-bio-click="İkramiye Kıdem">İkramiye &amp; Kıdem</a>'
            '<a href="/araclar/4b-kadro-ve-bekleme-suresi/" class="bio-tool-pill" data-bio-click="4B 3+1">4/B 3+1</a>'
            '</div></section>'
        )

    jobs_html = ""
    if profile.get("show_featured_jobs") and summary["top_jobs"]:
        cnt = max(1, min(6, int(profile.get("featured_jobs_count") or 3)))
        rows = []
        for j in summary["top_jobs"][:cnt]:
            dt = f"Son: {_fmt_date_tr(j['end_date'])}" if j.get("end_date") else "Aktif"
            rows.append(
                f'<a href="{_esc(j["url"])}" class="bio-job-row" data-bio-click="{_esc("İlan: " + j["institution"])}">'
                f'<div class="bio-job-meta"><span>{_esc(j["institution"])}</span><span>{_esc(dt)}</span></div>'
                f'<div class="bio-job-title">{_esc(j["title"])}</div></a>'
            )
        jobs_html = (
            '<section class="bio-section-block" aria-label="Son Açık İlanlar">'
            '<div class="bio-section-head"><h2 class="bio-section-title">Son Açık İlanlar</h2>'
            '<a href="/" class="bio-section-more" data-bio-click="Tüm İlanlar">Tümü →</a></div>'
            f'<div class="bio-jobs-list">{"".join(rows)}</div></section>'
        )

    socials_parts: List[str] = []
    for soc in cfg.get("socials") or []:
        if not isinstance(soc, dict) or soc.get("enabled") is False:
            continue
        url = _safe_url(soc.get("url"))
        if not url:
            continue
        plat = str(soc.get("platform") or "link").lower()
        lbl = str(soc.get("label") or plat.title())
        icon = ICON_SVGS.get(plat, ICON_SVGS["link"])
        socials_parts.append(
            f'<a href="{_esc(url)}" class="bio-social-btn" target="_blank" rel="noopener noreferrer" '
            f'aria-label="{_esc(lbl)}" title="{_esc(lbl)}" data-bio-click="{_esc("Sosyal: " + lbl)}">{icon}</a>'
        )
    socials_html = f'<div class="bio-socials-row" aria-label="Sosyal Medya">{"".join(socials_parts)}</div>' if socials_parts else ""

    page_html = f"""<!DOCTYPE html>
<html lang="tr" data-bio-theme="{_esc(theme)}" data-bio-btn="{_esc(btn_style)}" prefix="og: https://ogp.me/ns#">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <title>{_esc(name)} — Tüm Bağlantılar</title>
  <link rel="canonical" href="{BASE_URL}/bio/">
  <meta name="description" content="{_esc(bio_text or 'Kamu Personel Rehberi resmî bağlantı merkezi.')}">
  <meta name="robots" content="index, follow">
  <meta name="theme-color" content="{_esc(theme_color)}">
  <meta property="og:type" content="profile">
  <meta property="og:url" content="{BASE_URL}/bio/">
  <meta property="og:site_name" content="{_esc(name)}">
  <meta property="og:locale" content="tr_TR">
  <meta property="og:title" content="{_esc(name)}">
  <meta property="og:description" content="{_esc(bio_text or 'Güncel kamu ilanları ve duyuru kanallarımız.')}">
  <meta property="og:image" content="{BASE_URL}/assets/img/og-banner.png">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{_esc(name)}">
  <meta name="twitter:description" content="{_esc(bio_text or 'Güncel kamu ilanları ve duyuru kanallarımız.')}">
  <meta name="twitter:image" content="{BASE_URL}/assets/img/og-banner.png">
  <link rel="icon" type="image/svg+xml" href="/assets/img/favicon.svg?v=2027">
  <link rel="icon" type="image/png" sizes="32x32" href="/assets/img/favicon-32x32.png?v=2027">
  <link rel="icon" type="image/png" sizes="192x192" href="/assets/img/favicon-192x192.png?v=2027">
  <link rel="shortcut icon" href="/favicon.ico?v=2027">
  <link rel="apple-touch-icon" sizes="180x180" href="/assets/img/apple-touch-icon.png?v=2027">
  <link rel="preload" as="image" href="{_esc(avatar_url)}" fetchpriority="high">
  <style>{inline_css}</style>
</head>
<body>
  <main class="bio-shell" id="bio-root" data-bio-version="{_esc(updated_at)}">
    <div class="bio-topbar">
      <a href="/" class="bio-icon-circle" aria-label="Ana sayfaya git" title="Ana Sayfa" data-bio-click="Üst Logo Ana Sayfa">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 10.5L12 3l9 7.5"/><path d="M5 10v10h14V10"/></svg>
      </a>
      <button type="button" class="bio-icon-circle" id="bio-share-btn" aria-label="Sayfayı paylaş" title="Paylaş">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><polyline points="16 6 12 2 8 6"/><line x1="12" y1="2" x2="12" y2="15"/></svg>
      </button>
    </div>
    <header class="bio-profile">
      <img class="bio-avatar" src="{_esc(avatar_url)}" alt="{_esc(name)}" width="96" height="96" decoding="async" fetchpriority="high">
      <div class="bio-name-row">
        <h1 class="bio-name">{_esc(name)}</h1>
        {verified_html}
      </div>
      {f'<div class="bio-handle">{_esc(handle)}</div>' if handle else ''}
      {f'<p class="bio-desc">{_esc(bio_text)}</p>' if bio_text else ''}
      {stats_html}
    </header>
    {links_html}
    {tools_html}
    {jobs_html}
    {socials_html}
    <footer class="bio-footer">
      <a href="/" class="bio-footer-cta" data-bio-click="Alt Buton Siteye Git">kamupersonelrehberiniz.me</a>
      <div class="bio-footer-note">Bağımsız kamu istihdam &amp; ilan portalı</div>
    </footer>
  </main>
  <script defer src="/assets/js/bio_page.js?v=2.0.0"></script>
</body>
</html>
"""
    out_file = website_dir / "bio" / "index.html"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(page_html, encoding="utf-8")
    print(f"🔗 /bio/ statik ön-derlendi ({len(page_html.encode('utf-8')) // 1024} KB HTML+CSS, 0 AdSense, 0 harici font).")
