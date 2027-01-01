"""
Kamu Personel Rehberi — Çok Sayfalı Statik Site Üreticisi (SSG Builder)
=======================================================================
Mevcut Apple Glass / Fraunces tasarım dilini (%100 koruyarak) tüm site için
bağımsız, indekslenebilir, SEO & Google AdSense uyumlu statik HTML sayfaları
ve temiz sitemap.xml üretir.

Üretilen Sayfalar:
  - /hakkimizda/index.html
  - /iletisim/index.html
  - /gizlilik-politikasi/index.html
  - /cerez-politikasi/index.html
  - /kullanim-kosullari/index.html
  - /sss/index.html                  (FAQPage JSON-LD)
  - /araclar/                        (CollectionPage + FAQPage JSON-LD)
  - /araclar/kpss-puan-hesaplama/index.html
  - /araclar/memur-maas-hesaplama/index.html (WebApplication + FAQPage JSON-LD)
  - /araclar/emekli-ikramiyesi-ve-kidem-tazminati/index.html
  - /araclar/4b-kadro-ve-bekleme-suresi/index.html
  - /araclar/derece-kademe-hesaplama/index.html
  - /ilanlar/index.html              + /ilanlar/<il>/ + /kategori/<slug>/ (CollectionPage + FAQPage JSON-LD)
  - /rehber/index.html               + 20 bağımsız /rehber/<slug>/index.html (Article + FAQPage JSON-LD)
  - /haberler/index.html             + tüm onaylı /haber/<slug>/index.html  (NewsArticle JSON-LD)
  - /ilan/<slug>/index.html          + en güncel 40 açık & doğrulanmış ilan sayfası (JobPosting JSON-LD)
  - /index.html                      (Ana sayfa SSG ön-derleme blokları)
  - /sitemap.xml                     (Sadece gerçek, benzersiz statik URL'ler!)
"""

import argparse
import html
import json
import os
import re
import shutil
import sys
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from modules.editorial_pipeline import VisualCuratorAgent, load_patron_config, slugify
from modules.guides_data import GUIDES
from modules.career_knowledge_base import (
    COACHING_ACTION_GUIDES,
    EMPLOYMENT_REGIME_MATRIX,
    OSYM_CODES,
)
from modules.bio_hub_builder import build_bio_hub_page
from modules.public_tools_pages import build_public_tools_pages
from modules.seo_growth_pages import (
    CATEGORY_HUB_SPECS,
    TURKEY_PROVINCES,
    build_salary_calculator_page,
    build_seo_hub_pages,
    extract_job_city_slugs,
)

BASE_URL = "https://kamupersonelrehberiniz.me"
ADSENSE_CLIENT = "ca-pub-6698554585648483"
TR_MONTHS_LIST = [
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
]
_OSYM_TITLE_BY_CODE: Dict[str, str] = {c["code"]: c["title"] for c in OSYM_CODES}
_VAGUE_TITLE_RE = re.compile(
    r"(Rektörlüğünden|Bakanlığından|Başkanlığından|Müdürlüğünden|Genel Müdürlüğünden|Valiliğinden|Kaymakamlığından|İdaresinden|Kurumundan|Ajansından|Komutanlığından|Belediyesinden|Dairesinden|Genel Sekreterliğinden|Enstitüsünden)\.?$",
    re.I,
)
_EDU_LABEL_TR = {
    "lisans": "Lisans (4 Yıllık Fakülte)",
    "onlisans": "Ön Lisans (2 Yıllık MYO)",
    "ortaogretim": "Ortaöğretim (Lise)",
    "ilkogretim": "İlköğretim",
    "yukseklisans": "Yüksek Lisans",
    "yuksek_lisans": "Yüksek Lisans",
    "doktora": "Doktora",
    "karma": "Birden Fazla Öğrenim Düzeyi",
}


def esc(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def _seo_title(
    headline: str,
    suffix: str = " — Kamu Personel Rehberi",
    short_suffix: str = " | KPR",
    max_len: int = 66,
) -> str:
    clean = re.sub(r"\s+", " ", str(headline or "")).strip()
    if not clean:
        return "Kamu Personel Rehberi"
    if len(clean + suffix) <= max_len:
        return f"{clean}{suffix}"
    if len(clean + short_suffix) <= max_len:
        return f"{clean}{short_suffix}"
    budget = max(20, max_len - len(short_suffix) - 1)
    cut = clean[:budget]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    cut = cut.rstrip(" ,;:-–—")
    return f"{cut}…{short_suffix}"


def safe_json_ld(obj: Any) -> str:
    """JSON-LD serileştirirken script kırılımına yol açabilecek '</' dizisini '<\\/' olarak kaçırır."""
    return json.dumps(obj, ensure_ascii=False, indent=2).replace("</", "<\\/")


def _iso_date(val: Any) -> Optional[str]:
    if not val:
        return None
    s = str(val).strip()
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", s)
    return m.group(1) if m else None


def build_breadcrumb_ld(items: List[Tuple[str, str]]) -> Dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx,
                "name": name,
                "item": path if path.startswith("http") else f"{BASE_URL}{path}",
            }
            for idx, (name, path) in enumerate(items, start=1)
        ],
    }


def render_page_shell(
    *,
    title: str,
    description: str,
    canonical_path: str,
    body_html: str,
    og_type: str = "website",
    og_image: str = "/assets/img/og-banner.png",
    json_ld: Optional[Any] = None,
    active_nav: str = "",
    extra_script: str = "",
    include_adsense: bool = True,
    robots_meta: str = "index, follow, max-image-preview:large, max-snippet:-1",
    article_meta: Optional[Dict[str, str]] = None,
) -> str:
    canonical_url = f"{BASE_URL}{canonical_path}"
    full_og_image = og_image if og_image.startswith("http") else f"{BASE_URL}{og_image}"
    og_img_h = "630" if "og-banner.png" in full_og_image else "675"
    article_meta_tags = ""
    if og_type == "article" and article_meta:
        am_lines: List[str] = []
        if article_meta.get("published_time"):
            am_lines.append(f'  <meta property="article:published_time" content="{esc(article_meta["published_time"])}">')
        if article_meta.get("modified_time"):
            am_lines.append(f'  <meta property="article:modified_time" content="{esc(article_meta["modified_time"])}">')
        if article_meta.get("section"):
            am_lines.append(f'  <meta property="article:section" content="{esc(article_meta["section"])}">')
        if am_lines:
            article_meta_tags = "\n".join(am_lines) + "\n"
    ld_script = ""
    if json_ld:
        ld_items = json_ld if isinstance(json_ld, list) else [json_ld]
        ld_blocks = [
            f'<script type="application/ld+json">\n{safe_json_ld(item)}\n</script>'
            for item in ld_items
            if item
        ]
        ld_script = "\n  ".join(ld_blocks)

    adsense_tag = (
        f'  <!-- Google AdSense -->\n  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>\n'
        if include_adsense
        else ""
    )

    def nav_cls(key: str) -> str:
        return ' class="header-nav-link active"' if active_nav == key else ' class="header-nav-link"'

    def mob_cls(key: str) -> str:
        return ' class="mob-nav-btn active"' if active_nav == key else ' class="mob-nav-btn"'

    kpss_mob_cls = mob_cls("kpss")

    return f"""<!DOCTYPE html>
<html lang="tr" prefix="og: https://ogp.me/ns#">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <link rel="canonical" href="{esc(canonical_url)}">
  <meta name="description" content="{esc(description)}">
  <meta name="robots" content="{esc(robots_meta)}">
  <meta name="author" content="Kamu Personel Rehberi Editoryal Kurulu">
  <meta name="theme-color" content="#133B5C">

{adsense_tag}  <!-- Open Graph & Twitter -->
  <meta property="og:type" content="{esc(og_type)}">
  <meta property="og:url" content="{esc(canonical_url)}">
  <meta property="og:site_name" content="Kamu Personel Rehberi">
  <meta property="og:locale" content="tr_TR">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:image" content="{esc(full_og_image)}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="{og_img_h}">
  <meta property="og:image:alt" content="{esc(title)}">
{article_meta_tags}  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(description)}">
  <meta name="twitter:image" content="{esc(full_og_image)}">

  <link rel="icon" type="image/svg+xml" href="/assets/img/favicon.svg?v=2027">
  <link rel="icon" type="image/png" sizes="32x32" href="/assets/img/favicon-32x32.png?v=2027">
  <link rel="icon" type="image/png" sizes="192x192" href="/assets/img/favicon-192x192.png?v=2027">
  <link rel="shortcut icon" href="/favicon.ico?v=2027">
  <link rel="apple-touch-icon" sizes="180x180" href="/assets/img/apple-touch-icon.png?v=2027">
  <link rel="manifest" href="/site.webmanifest">
  <link rel="alternate" type="application/rss+xml" title="Kamu Personel Rehberi — Güncel Kamu İlanları ve Haberler" href="{BASE_URL}/rss.xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/assets/css/portal.css?v=9.4.0">
  <link rel="stylesheet" href="/assets/css/editorial.css?v=9.3.0">
  <link rel="stylesheet" href="/assets/css/member-auth.css?v=1.2.0">
  {ld_script}
  <script>
    (function(){{
      try {{
        if (localStorage.getItem('kpr_theme') === 'dark') {{
          document.documentElement.classList.add('dark');
        }}
      }} catch(e){{}}
    }})();
  </script>
</head>
<body>
  <div class="top-utility-bar">
    <div class="portal-container top-utility-inner">
      <span class="top-utility-date">{datetime.now().strftime("%d.%m.%Y")}</span>
      <nav class="top-utility-links" aria-label="Kurumsal Bağlantılar">
        <a href="/hakkimizda/">Hakkımızda</a>
        <a href="/iletisim/">İletişim</a>
        <a href="/gizlilik-politikasi/">Gizlilik &amp; KVKK</a>
        <a href="/cerez-politikasi/">Çerez Politikası</a>
      </nav>
    </div>
  </div>

  <header class="site-header">
    <div class="portal-container">
      <div class="header-main-row">
        <a href="/" class="brand-lockup">
          <div class="brand-emblem">
            <img src="/assets/img/logo.svg" alt="Kamu Personel Rehberi Logosu" width="46" height="46">
          </div>
          <div class="brand-text-wrap">
            <span class="brand-name">Kamu Personel Rehberi</span>
            <span class="brand-tagline">Kamu İlanlarının Güncel Adresi | KPSS'siz Alım, Atama &amp; Rehber</span>
          </div>
        </a>
        <div class="header-right-tools">
          <div class="notify-btn-wrap">
            <button type="button" class="icon-tool-btn" id="kpr-notify-btn" aria-label="Bildirimler" aria-expanded="false" aria-controls="kpr-notify-drawer" title="Yeni İlan Bildirimleri">
              <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>
            </button>
            <span class="notify-dot-badge" id="kpr-notify-badge" hidden></span>
          </div>
          <button type="button" class="header-auth-btn" id="kpr-auth-header-btn" aria-haspopup="dialog" aria-label="Üye Ol veya Giriş Yap" title="Ücretsiz Üye Ol / Giriş Yap">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
            <span class="header-auth-lbl-full">Üye Ol / Giriş</span>
            <span class="header-auth-lbl-short">Giriş</span>
          </button>
          <button class="icon-tool-btn" id="theme-toggle-btn" aria-label="Temayı Değiştir" title="Açık / Koyu Tema">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z"/></svg>
          </button>
        </div>
      </div>
    </div>
    <nav class="header-nav-bar" aria-label="Ana Navigasyon">
      <div class="portal-container">
        <div class="header-nav-list">
          <a href="/"{nav_cls("home")}>Güncel İlanlar</a>
          <a href="/ilanlar/"{nav_cls("ilanlar")}>İllere Göre</a>
          <a href="/kariyer-robotu/"{nav_cls("robot")} data-career-robot-entry="1" style="display:none;">Atama Robotu</a>
          <a href="/haberler/"{nav_cls("haberler")}>Kamu Haberleri</a>
          <a href="/rehber/"{nav_cls("rehber")}>İstihdam Rehberi</a>
          <a href="/araclar/"{nav_cls("araclar")}>Araçlar</a>
          <a href="/araclar/kpss-puan-hesaplama/"{nav_cls("kpss")}>KPSS Hesapla</a>
          <a href="/araclar/memur-maas-hesaplama/"{nav_cls("maas")}>Maaş Hesapla</a>
          <a href="/sss/"{nav_cls("sss")}>S.S.S.</a>
          <a href="/hakkimizda/"{nav_cls("hakkimizda")}>Hakkımızda</a>
          <a href="/iletisim/"{nav_cls("iletisim")}>İletişim</a>
        </div>
      </div>
    </nav>
  </header>

  <div class="breaking-strip-wrap">
    <div class="portal-container">
      <div class="breaking-strip-box">
        <span class="ticker-badge"><span class="ticker-dot"></span> SON DAKİKA</span>
        <div class="ticker-viewport">
          <span class="ticker-item ticker-static-item">T.C. Resmî Gazete, SBB Kamu İlan Portalı ve Kariyer Kapısı teyitli güncel alım duyuruları</span>
        </div>
      </div>
    </div>
  </div>

  <main class="editorial-main">
    <div class="editorial-container">
      {body_html}
    </div>
  </main>

  <footer class="portal-footer">
    <div class="portal-container">
      <div class="portal-footer-grid">
        <div>
          <div style="display:flex;align-items:center;gap:12px;margin-bottom:12px;">
            <img src="/assets/img/logo.svg" alt="Kamu Personel Rehberi" width="42" height="42" style="border-radius:50%;flex-shrink:0;">
            <div class="footer-brand" style="margin-bottom:0;">Kamu Personel Rehberi</div>
          </div>
          <p class="footer-desc">
            T.C. Resmî Gazete, SBB Kamu İlan Portalı, Kariyer Kapısı ve resmi bakanlık duyurularını tek merkezde sunan bağımsız kamu istihdam ve kariyer rehberlik portalı.
          </p>
        </div>
        <div>
          <div class="footer-col-h">İçerik &amp; Araçlar</div>
          <ul class="footer-col-list">
            <li><a href="/">Güncel Kamu İlanları</a></li>
            <li><a href="/ilanlar/">İl &amp; Kategori İlanları</a></li>
            <li><a href="/haberler/">Resmi Kamu Haberleri</a></li>
            <li><a href="/rehber/">KPSS &amp; İstihdam Rehberi</a></li>
            <li><a href="/araclar/">Tüm Hesaplama Araçları</a></li>
            <li><a href="/araclar/kpss-puan-hesaplama/">KPSS Puan Hesaplama</a></li>
            <li><a href="/araclar/memur-maas-hesaplama/">2027 Memur Maaş Hesaplama</a></li>
            <li><a href="/sss/">Sıkça Sorulan Sorular</a></li>
          </ul>
        </div>
        <div>
          <div class="footer-col-h">Popüler Rehberler</div>
          <ul class="footer-col-list">
            <li><a href="/rehber/2026-kpss-4b-sozlesmeli-personel-alim-sartlari/">2026 KPSS 4/B Şartları</a></li>
            <li><a href="/rehber/kariyer-kapisi-basvuru-rehberi-adim-adim/">Kariyer Kapısı Rehberi</a></li>
            <li><a href="/rehber/kpss-sartsiz-kamu-personeli-ve-isci-alimi-nasil-yapilir/">KPSS Şartsız Alımlar</a></li>
            <li><a href="/rehber/guvenlik-sorusturmasi-ve-arsiv-arastirmasi-rehberi/">Güvenlik Soruşturması</a></li>
          </ul>
        </div>
        <div>
          <div class="footer-col-h">Kurumsal &amp; Yasal</div>
          <ul class="footer-col-list">
            <li><a href="/hakkimizda/">Hakkımızda &amp; Künye</a></li>
            <li><a href="/iletisim/">İletişim &amp; Düzeltme</a></li>
            <li><a href="/gizlilik-politikasi/">Gizlilik Politikası &amp; KVKK</a></li>
            <li><a href="/cerez-politikasi/">Çerez Politikası</a></li>
            <li><a href="/kullanim-kosullari/">Kullanım Koşulları</a></li>
            <li><button type="button" class="footer-link-btn" data-open-member-support="support">Canlı Destek / Bildir</button></li>
            <li><button type="button" class="footer-link-btn" data-open-cookie-prefs="1">Çerez Tercihleri</button></li>
            <li><a href="https://t.me/kamupersonelrehberi" target="_blank" rel="noopener noreferrer">Telegram Kanalımız</a></li>
          </ul>
        </div>
      </div>
      <div class="footer-bottom">
        <div>© 2027 Kamu Personel Rehberi (kamupersonelrehberiniz.me) — Tüm Hakları Saklıdır.</div>
        <div>Resmî Gazete &amp; SBB Kamu İlan Portalı teyitli bağımsız bilgilendirme platformu.</div>
      </div>
    </div>
  </footer>

  <nav class="mobile-bottom-nav" aria-label="Mobil Alt Menü">
    <a href="/"{mob_cls("home")}>
      <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><line x1="7" y1="9" x2="17" y2="9"/><line x1="7" y1="13" x2="13" y2="13"/></svg>
      <span>İlanlar</span>
    </a>
    <a href="/ilanlar/"{mob_cls("ilanlar")} data-career-robot-fallback="1">
      <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0118 0z"/><circle cx="12" cy="10" r="3"/></svg>
      <span>İller</span>
    </a>
    <a href="/kariyer-robotu/"{mob_cls("robot")} data-career-robot-entry="1" style="display:none;">
      <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 2a4 4 0 0 1 4 4v2h2a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2V6a4 4 0 0 1 4-4z"/><circle cx="9" cy="13" r="1"/><circle cx="15" cy="13" r="1"/></svg>
      <span>Robot</span>
    </a>
    <a href="/haberler/"{mob_cls("haberler")}>
      <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 22h16a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v16a2 2 0 0 1-2 2zm0 0a2 2 0 0 1-2-2v-9c0-1.1.9-2 2-2h2"/><path d="M10 6h8M10 10h8M10 14h4"/></svg>
      <span>Haberler</span>
    </a>
    <a href="/rehber/"{mob_cls("rehber")}>
      <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>
      <span>Rehber</span>
    </a>
    <a href="/araclar/kpss-puan-hesaplama/"{kpss_mob_cls}>
      <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="4" y="2" width="16" height="20" rx="2"/><line x1="8" y1="6" x2="16" y2="6"/><line x1="8" y1="11" x2="10" y2="11"/><line x1="14" y1="11" x2="16" y2="11"/><line x1="8" y1="15" x2="10" y2="15"/><line x1="14" y1="15" x2="16" y2="15"/></svg>
      <span>KPSS</span>
    </a>
  </nav>

  <script>
    (function(){{
      var btn = document.getElementById('theme-toggle-btn');
      function syncIcon() {{
        if (!btn) return;
        var isDark = document.documentElement.classList.contains('dark');
        btn.innerHTML = isDark
          ? '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>'
          : '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z"/></svg>';
        btn.title = isDark ? 'Açık Temaya Geç' : 'Koyu Temaya Geç';
      }}
      syncIcon();
      if (btn) {{
        btn.addEventListener('click', function(){{
          var isDark = document.documentElement.classList.toggle('dark');
          try {{ localStorage.setItem('kpr_theme', isDark ? 'dark' : 'light'); }} catch(e){{}}
          syncIcon();
        }});
      }}
      // Hafif Canlı Analitik Takibi (Patron Paneli için Gerçek Sayfa İlgi Verisi — Çerez Onayına Saygılı)
      try {{
        var kprAllowAnalytics = true;
        try {{
          var rawCk = localStorage.getItem('kpr_cookie_consent_v1');
          if (rawCk) {{
            var parsedCk = JSON.parse(rawCk);
            if (parsedCk && parsedCk.decided && parsedCk.analytics === false) kprAllowAnalytics = false;
          }}
        }} catch(_ck){{}}
        var vid = null;
        try {{
          if (kprAllowAnalytics) {{
            vid = localStorage.getItem('kpr_vid');
            if (!vid || !/^v_[a-f0-9]{{12,24}}$/i.test(vid)) {{
              var rnd = new Uint8Array(8);
              if (window.crypto && window.crypto.getRandomValues) window.crypto.getRandomValues(rnd);
              else for (var ri = 0; ri < 8; ri++) rnd[ri] = Math.floor(Math.random() * 256);
              vid = 'v_' + Array.prototype.map.call(rnd, function(b){{ return ('0' + b.toString(16)).slice(-2); }}).join('');
              localStorage.setItem('kpr_vid', vid);
            }}
          }}
        }} catch(_e){{}}
        var p = location.pathname || '/';
        var cat = p.indexOf('/haber') === 0 ? 'Kamu Haberleri' : (p.indexOf('/rehber') === 0 ? 'İstihdam Rehberi' : ((p.indexOf('/ilanlar') === 0 || p.indexOf('/kategori') === 0 || p.indexOf('/mezuniyet') === 0) ? 'İl & Kategori Dizini' : (p.indexOf('/ilan') === 0 ? 'İlan Detay' : (p.indexOf('/araclar/memur-maas') === 0 ? 'Maaş Hesaplama Aracı' : (p.indexOf('/araclar/kpss') === 0 ? 'KPSS Aracı' : (p.indexOf('/araclar') === 0 ? 'Hesaplama Araçları' : 'Kurumsal'))))));
        var ref = (document.referrer || '').toLowerCase();
        var refLbl = ref.indexOf('t.me') !== -1 ? 'Telegram Kanalı' : (ref.indexOf('instagram') !== -1 ? 'Instagram' : (ref.indexOf('google.') !== -1 ? 'Google Arama' : (ref && ref.indexOf('kamupersonelrehberiniz.me') === -1 ? ref.replace(/^https?:\\/\\//,'').split('/')[0] : 'Doğrudan (Direct)')));
        if (kprAllowAnalytics) {{
          fetch('https://lxffirosgbrfptnbjvdg.supabase.co/rest/v1/site_analytics_events', {{
            method: 'POST',
            headers: {{
              'apikey': 'sb_publishable_VHW7Sg89AM9NV6DqOHLTzQ_BMO4BBV9',
              'Authorization': 'Bearer sb_publishable_VHW7Sg89AM9NV6DqOHLTzQ_BMO4BBV9',
              'Content-Type': 'application/json',
              'Prefer': 'return=minimal'
            }},
            body: JSON.stringify({{
              event_type: 'PAGEVIEW',
              job_id: null,
              job_title: document.title.slice(0, 160),
              category: cat,
              referrer: refLbl,
              ip_hash: vid,
              user_agent: (navigator.userAgent || '').slice(0, 240)
            }}),
            keepalive: true
          }}).catch(function(){{}});
        }}
        fetch('https://lxffirosgbrfptnbjvdg.supabase.co/rest/v1/rpc/rpc_public_get_career_robot_flag', {{
          method: 'POST',
          headers: {{
            'apikey': 'sb_publishable_VHW7Sg89AM9NV6DqOHLTzQ_BMO4BBV9',
            'Authorization': 'Bearer sb_publishable_VHW7Sg89AM9NV6DqOHLTzQ_BMO4BBV9',
            'Content-Type': 'application/json'
          }},
          body: '{{}}',
          cache: 'no-store'
        }}).then(function(r){{
          if (r.ok) return r.json();
          return fetch('https://lxffirosgbrfptnbjvdg.supabase.co/rest/v1/site_feature_flags?key=eq.career_robot&select=value', {{
            headers: {{
              'apikey': 'sb_publishable_VHW7Sg89AM9NV6DqOHLTzQ_BMO4BBV9',
              'Authorization': 'Bearer sb_publishable_VHW7Sg89AM9NV6DqOHLTzQ_BMO4BBV9'
            }},
            cache: 'no-store'
          }}).then(function(fr){{ return fr.ok ? fr.json() : []; }});
        }}).then(function(data){{
          var on = Array.isArray(data)
            ? Boolean(data.length && data[0].value && data[0].value.enabled)
            : Boolean(data && data.enabled);
          document.querySelectorAll('[data-career-robot-entry="1"]').forEach(function(el){{ el.style.display = on ? '' : 'none'; }});
          document.querySelectorAll('[data-career-robot-fallback="1"]').forEach(function(el){{ el.style.display = on ? 'none' : ''; }});
        }}).catch(function(){{}});
      }} catch(e){{}}
    }})();
  </script>
  {extra_script}
  <script defer src="/assets/js/member_auth.js?v=1.2.0"></script>
  <script defer src="/assets/js/notify_center.js?v=1.0.0"></script>
</body>
</html>
"""


def write_html(base_dir: Path, rel_path: str, content: str) -> None:
    target = base_dir / rel_path.lstrip("/")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


# =============================================================================
# 1. KURUMSAL SAYFALAR & SSS & KPSS HESAPLAMA ARACI
# =============================================================================
def build_static_core_pages(website_dir: Path) -> List[Tuple[str, str, str]]:
    """(url_path, lastmod, priority) listesi döner."""
    today = datetime.now().strftime("%Y-%m-%d")
    urls: List[Tuple[str, str, str]] = []

    # 1. HAKKIMIZDA
    about_body = """
    <nav class="breadcrumb-nav" aria-label="Konum"><a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span><span>Hakkımızda</span></nav>
    <section class="page-hero-card apple-glass">
      <span class="page-kicker">KURUMSAL &amp; EDİTORYAL İLKELER</span>
      <h1 class="page-h1">Hakkımızda — Kamu Personel Rehberi</h1>
      <p class="page-lead">Türkiye Cumhuriyeti kamu kurumlarının resmi personel alım duyurularını, mevzuat rehberlerini ve kariyer haberlerini doğru, şeffaf ve erişilebilir biçimde tek platformda sunuyoruz.</p>
    </section>
    <article class="article-body-card apple-glass prose">
      <h2>Misyonumuz ve Yayın Amacımız</h2>
      <p><strong>Kamu Personel Rehberi (kamupersonelrehberiniz.me)</strong>, memur, 4/B sözleşmeli personel, KİT (399 KHK) personeli, kamu işçisi ve akademik kadro adaylarının resmi duyurulara dağınık kaynaklarda kaybolmadan, bilgi kirliliğine veya yönlendirme tuzaklarına maruz kalmadan ulaşabilmesi amacıyla kurulmuş bağımsız bir dijital bilgilendirme ve rehberlik platformudur.</p>
      <p>Kamu istihdamı alanında bilgi arama sürecini sadeleştirmeyi hedefliyoruz. Adaylar her gün onlarca kurum web sitesini ayrı ayrı kontrol etmek zorunda kalmadan; kontenjan dağılımını, öğrenim ve KPSS puan şartlarını, yaş/ehliyet/sertifika gereksinimlerini ve doğrudan resmi başvuru kılavuzlarını tek bir doğrulama süzgecinden geçmiş biçimde inceleyebilir.</p>

      <h2>4 Aşamalı Veri Doğrulama ve Editoryal Metodolojimiz</h2>
      <p>Sitemizde yayımlanan her ilan, istihdam rehberi ve haber bülteni yalnızca Türkiye Cumhuriyeti’nin yetkili resmi kaynakları esas alınarak 4 aşamalı kontrol hattından geçirilir:</p>
      <ol>
        <li><strong>Resmi Kaynak Tarama:</strong> İlanlar ve bültenler yalnızca <em>T.C. Resmî Gazete</em> (resmigazete.gov.tr), <em>Cumhurbaşkanlığı Strateji ve Bütçe Başkanlığı Kamu İlan Portalı</em> (kamuilan.sbb.gov.tr), <em>Cumhurbaşkanlığı Kariyer Kapısı</em> (isealimkariyerkapisi.cbiko.gov.tr), <em>ÖSYM</em>, <em>İŞKUR</em>, <em>Basın İlan Kurumu</em> (ilan.gov.tr) ve T.C. bakanlık resmi portallarından derlenir. İkinci el dedikodu, teyitsiz sosyal medya söylentisi veya spekülatif kontenjan tahmini kesinlikle yayınlanmaz.</li>
        <li><strong>PDF Kılavuz ve Nitelik Kodu Ayrıştırması:</strong> Her ilanın resmi PDF kılavuzu veya API detay metni incelenerek unvan bazlı kadro sayıları, 4 haneli ÖSYM mezuniyet/sertifika kodları (4001, 3001, 6225, 6519 vb.) ve taban KPSS puan şartları yapısal olarak çıkarılır.</li>
        <li><strong>İçerik Hijyeni ve Mükerrer Temizliği:</strong> Aynı kurumun farklı portallarda yayımlanan kopya duyuruları birleştirilir; protokol ziyaretleri, ihale/satış ilanları ve geçersiz kaynaklar yayına alınmaz.</li>
        <li><strong>Günlük Güncelleme ve Süresi Dolan İlan Arşivleme:</strong> Başvuru süresi dolan ilanlar günde birkaç kez güncellenerek açık ilan listelerinden ayrıştırılır ve adayların süresi geçmiş ilanlara yanlışlıkla başvurması engellenir.</li>
      </ol>

      <h2>Editoryal Bağımsızlık ve Ücretsiz Erişim İlkesi</h2>
      <p>Kamu Personel Rehberi herhangi bir resmi devlet kurumu, bakanlık, belediye, siyasi parti veya özel istihdam bürosunun resmi temsilcisi değildir. Platformumuz adaylardan başvuru ücreti, evrak takip bedeli, komisyon veya üyelik zorunluluğu talep etmez. Tüm başvurular yalnızca ilgili resmi kurumların belirttiği e-Devlet, Kariyer Kapısı, İŞKUR veya resmi başvuru kanalları üzerinden gerçekleştirilir.</p>

      <h2>Düzeltme, Güncelleme ve Tekzip Politikamız</h2>
      <p>Resmi kurumlar tarafından ilanlarda sonradan yayımlanan iptal, ek süre veya kontenjan düzeltme duyuruları sitemizde hızla güncellenir. Bir ilan veya haber içeriğinde maddi hata fark eden ziyaretçilerimiz <a href="/iletisim/">İletişim</a> sayfamız üzerinden resmi kaynak bağlantısını paylaşarak düzeltme talep edebilir; editoryal kurulumuz tüm bildirimleri en geç 24 saat içinde sonuçlandırır.</p>

      <h2>Yayın Künyesi</h2>
      <ul>
        <li><strong>Platform Adı:</strong> Kamu Personel Rehberi</li>
        <li><strong>Alan Adı:</strong> https://kamupersonelrehberiniz.me</li>
        <li><strong>Sorumlu Birim:</strong> Kamu Personel Rehberi Editoryal Kurulu</li>
        <li><strong>İçerik Alanları:</strong> Kamu Personeli Alım İlanları, KPSS/EKPSS Mevzuat Rehberliği, Resmi Kamu Bültenleri</li>
        <li><strong>Resmi İletişim:</strong> iletisim@kamupersonelrehberiniz.me | <a href="/iletisim/">İletişim Formu &amp; Kanallar</a></li>
        <li><strong>Yasal Metinler:</strong> <a href="/gizlilik-politikasi/">Gizlilik &amp; KVKK</a> | <a href="/cerez-politikasi/">Çerez Politikası</a> | <a href="/kullanim-kosullari/">Kullanım Koşulları</a></li>
      </ul>
    </article>
    """
    about_ld = [
        {
            "@context": "https://schema.org",
            "@type": "AboutPage",
            "name": "Hakkımızda — Kamu Personel Rehberi",
            "description": "Kamu Personel Rehberi misyonu, 4 aşamalı resmi veri doğrulama metodolojisi, editoryal ilkeleri ve yayın künyesi.",
            "url": f"{BASE_URL}/hakkimizda/",
            "inLanguage": "tr-TR",
        },
        build_breadcrumb_ld([("Ana Sayfa", "/"), ("Hakkımızda", "/hakkimizda/")]),
    ]
    write_html(
        website_dir,
        "hakkimizda/index.html",
        render_page_shell(
            title="Hakkımızda & Yayın İlkeleri — Kamu Personel Rehberi",
            description="Kamu Personel Rehberi misyonu, 4 aşamalı resmi veri doğrulama metodolojisi, editoryal ilkeleri ve yayın künyesi.",
            canonical_path="/hakkimizda/",
            body_html=about_body,
            json_ld=about_ld,
            active_nav="hakkimizda",
            include_adsense=False,
        ),
    )
    urls.append(("/hakkimizda/", today, "0.7"))

    # 2. İLETİŞİM
    contact_body = """
    <nav class="breadcrumb-nav" aria-label="Konum"><a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span><span>İletişim</span></nav>
    <section class="page-hero-card apple-glass">
      <span class="page-kicker">DESTEK &amp; EDİTORYAL BİLDİRİM</span>
      <h1 class="page-h1">İletişim ve Düzeltme Talepleri</h1>
      <p class="page-lead">İlan düzeltme bildirimleri, resmi kurum duyuru paylaşımları, telif/tekzip talepleri ve önerileriniz için editoryal ekibimize doğrudan ulaşabilirsiniz.</p>
    </section>
    <article class="article-body-card apple-glass prose">
      <h2>Resmi İletişim Kanallarımız</h2>
      <p>Platformumuzla ilgili her türlü editoryal görüş, teknik bildirim, düzeltme talebi ve kurumsal iletişim için aşağıdaki resmi kanalları kullanabilirsiniz:</p>
      <ul>
        <li><strong>Editoryal E-posta:</strong> iletisim@kamupersonelrehberiniz.me</li>
        <li><strong>Resmi Telegram Kanalı:</strong> <a href="https://t.me/kamupersonelrehberi" target="_blank" rel="noopener noreferrer">t.me/kamupersonelrehberi</a></li>
        <li><strong>Instagram:</strong> <a href="https://instagram.com/kamupersonelrehberi" target="_blank" rel="noopener noreferrer">@kamupersonelrehberi</a></li>
      </ul>

      <h2>İlan Düzeltme ve Tekzip Prosedürü (24 Saat İnceleme)</h2>
      <p>Yayımlanan herhangi bir kamu ilanında kontenjan, son başvuru tarihi, öğrenim/KPSS şartı, PDF bağlantısı veya kurum bilgisinde eksiklik ya da sonradan yapılmış bir değişiklik fark ederseniz ilgili sayfa adresini (URL) ve resmi kaynak bağlantısını e-posta ile iletmeniz yeterlidir. Editoryal ekibimiz gelen düzeltme ve tekzip bildirimlerini mesai günlerinde en geç <strong>24 saat içinde</strong> inceleyerek gerekli güncellemeyi gerçekleştirir.</p>

      <h2>Resmi Kurumlar İçin Duyuru Paylaşımı</h2>
      <p>Belediyeler, devlet üniversiteleri, kalkınma ajansları ve kamu iktisadi teşebbüsleri; Resmî Gazete veya kendi resmi portallarında yayımladıkları güncel personel alım duyurularının daha hızlı arşivlenmesi için duyuru bağlantılarını e-posta adresimize gönderebilirler.</p>

      <h2>Adaylar İçin Hızlı Yardım Kaynakları</h2>
      <p>Başvuru süreci, belge temini veya KPSS puan hesaplama konularında sık sorulan soruların yanıtlarına aşağıdaki rehberlerden anında ulaşabilirsiniz:</p>
      <ul>
        <li><a href="/sss/">Sıkça Sorulan Sorular (KPSS, 4/B, İŞKUR ve Güvenlik Soruşturması)</a></li>
        <li><a href="/rehber/kariyer-kapisi-basvuru-rehberi-adim-adim/">Kariyer Kapısı Adım Adım Başvuru Rehberi</a></li>
        <li><a href="/araclar/kpss-puan-hesaplama/">2026 KPSS Puan ve Net Hesaplama Robotu</a></li>
        <li><a href="/araclar/memur-maas-hesaplama/">2027 Memur Maaş ve Zam Hesaplama Robotu</a></li>
      </ul>

      <h2>Önemli Bilgilendirme (CV ve İş Başvurusu Hakkında)</h2>
      <p>Platformumuz üzerinden <strong>iş başvurusu, özgeçmiş (CV) veya kişisel evrak kabul edilmemektedir</strong>. Lütfen e-posta yoluyla T.C. kimlik numarası, diploma veya adli sicil belgesi göndermeyiniz. Tüm başvurularınızı her ilanın detay sayfasında yer alan resmi kurum bağlantısı veya Kariyer Kapısı üzerinden gerçekleştiriniz.</p>
    </article>
    """
    contact_ld = [
        {
            "@context": "https://schema.org",
            "@type": "ContactPage",
            "name": "İletişim ve Düzeltme Talepleri — Kamu Personel Rehberi",
            "description": "Kamu Personel Rehberi iletişim bilgileri, ilan düzeltme talepleri, resmi kanallar ve editoryal destek.",
            "url": f"{BASE_URL}/iletisim/",
            "inLanguage": "tr-TR",
        },
        build_breadcrumb_ld([("Ana Sayfa", "/"), ("İletişim", "/iletisim/")]),
    ]
    write_html(
        website_dir,
        "iletisim/index.html",
        render_page_shell(
            title="İletişim — Kamu Personel Rehberi",
            description="Kamu Personel Rehberi iletişim bilgileri, ilan düzeltme talepleri, resmi kanallar ve editoryal destek.",
            canonical_path="/iletisim/",
            body_html=contact_body,
            json_ld=contact_ld,
            active_nav="iletisim",
            include_adsense=False,
        ),
    )
    urls.append(("/iletisim/", today, "0.6"))

    # 3. GİZLİLİK POLİTİKASI & KVKK
    privacy_body = """
    <nav class="breadcrumb-nav" aria-label="Konum"><a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span><span>Gizlilik Politikası</span></nav>
    <section class="page-hero-card apple-glass">
      <span class="page-kicker">6698 SAYILI KVKK &amp; GİZLİLİK POLİTİKASI</span>
      <h1 class="page-h1">Gizlilik Politikası ve Kişisel Verilerin Korunması</h1>
      <p class="page-lead">Son Güncelleme: 1 Ocak 2027. Ziyaretçilerimizin ve kayıtlı üyelerimizin gizliliğine saygı duyuyor, 6698 sayılı KVKK, 6563 sayılı ETK ve Google yayıncı politikalarına tam uyum sağlıyoruz.</p>
    </section>
    <article class="article-body-card apple-glass prose">
      <h2>1. Veri Sorumlusu ve Genel İlkeler</h2>
      <p><strong>Kamu Personel Rehberi (kamupersonelrehberiniz.me)</strong> olarak ziyaretçilerimizin T.C. kimlik numarası, diploma sureti veya hassas ödeme bilgilerini talep etmiyoruz. Portalımız üyeliksiz olarak da tamamen kullanılabilir; üyelik sistemi yalnızca kişiselleştirme ve yakında ücretsiz açılacak Atama Robotu ön hazırlığı için isteğe bağlı sunulmaktadır.</p>

      <h2>2. İşlenen Kişisel Veriler, Amaçlar ve Hukuki Sebepler</h2>
      <p>Kişisel verileriniz 6698 sayılı KVKK’nın 5. maddesinde öngörülen hukuki sebeplere dayanarak işlenir:</p>
      <ul>
        <li><strong>Üyelik ve Kimlik Doğrulama Verileri (md. 5/2-c Sözleşmenin İfası &amp; md. 5/2-f Meşru Menfaat):</strong> Sitemize ücretsiz üye olmanız halinde; <strong>Firebase Authentication</strong> (Google ile Giriş veya E-posta/Şifre) aracılığıyla ad-soyad, e-posta adresi, kimlik doğrulama sağlayıcı bilgisi, e-posta doğrulama durumu, sözleşme/KVKK onay sürümü ve onay zaman damgası güvenli <strong>Supabase</strong> bulut veritabanında saklanır.</li>
        <li><strong>Atama Robotu Ön Profil &amp; Kariyer Verileri (md. 5/1 Açık Rıza):</strong> Kayıt sonrasında kendi isteğiniz ve açık rızanızla paylaştığınız öğrenim düzeyi, mezuniyet bölümü/ÖSYM nitelik kodları, KPSS/YDS puanları, sınav tarihi, doğum yılı, belgeler ve şehir tercihleri yalnızca size özel kamu kadro eşleştirmesi ve atama stratejisi üretmek amacıyla işlenir. Bu adımı dilediğiniz zaman atlayabilirsiniz.</li>
        <li><strong>E-posta ve Bildirim İzinleri (6563 sayılı ETK):</strong> Ticari/bilgilendirici e-posta gönderimi yalnızca ayrıca verdiğiniz isteğe bağlı onay kapsamında gerçekleştirilir; onayı <em>Hesabım</em> menüsünden dilediğiniz an geri çekebilirsiniz.</li>
        <li><strong>Teknik ve Anonim İstatistik Verileri:</strong> Hizmet güvenliği ve içerik kalitesini ölçmek amacıyla anonim ziyaretçi kimliği (<code>kpr_vid</code>), sayfa kategorisi, yönlendiren kaynak ve tema tercihi işlenebilir. Analitik çerezleri reddetmeniz halinde bu ölçüm devre dışı bırakılır.</li>
      </ul>

      <h2>3. Veri Aktarımı ve Güvenlik</h2>
      <p>Üyelik kimlik doğrulama ve bulut depolama süreçlerinde <strong>Google Firebase Authentication</strong> ve <strong>Supabase</strong> altyapılarından yararlanılmaktadır; veriler şifreli iletişim (HTTPS/TLS) ve satır/kimlik doğrulamalı erişim politikalarıyla korunur. Kişisel verileriniz üçüncü şahıslara kesinlikle satılmaz veya izinsiz paylaşılmaz.</p>

      <h2>4. Çerezler (Cookies) ve Yerel Depolama</h2>
      <p>Sitemizde oturum sürekliliği, tema tercihi, çerez onay durumunuz ve kariyer profil taslağınız için çerezler ve tarayıcı yerel depolaması (<code>localStorage</code>) kullanılır. Detaylı kategori tablosu ve tercih yönetimi için <a href="/cerez-politikasi/">Çerez Politikası</a> sayfamızı ziyaret edebilirsiniz.</p>

      <h2>5. Üçüncü Taraf Reklamları ve Google AdSense</h2>
      <p>Ücretsiz kamu istihdam içeriklerinin sürdürülebilirliği amacıyla uygun sayfalarda <strong>Google AdSense</strong> reklamları gösterilebilir. Google dahil üçüncü taraf satıcılar reklam sunumu ve sıklık sınırlaması için çerezler kullanabilir. Reklam kişiselleştirme tercihlerinizi alt menüdeki <em>Çerez Tercihleri</em> düğmesinden veya <a href="https://adssettings.google.com/" target="_blank" rel="noopener noreferrer">Google Reklam Ayarları</a> sayfasından yönetebilirsiniz.</p>

      <h2>6. Dış Bağlantılar</h2>
      <p>İlan ve haber sayfalarımızda T.C. Resmî Gazete, Kariyer Kapısı, İŞKUR ve ilgili bakanlıkların resmi internet sitelerine yönlendiren dış bağlantılar yer almaktadır. Bu dış sitelerin gizlilik uygulamalarından ilgili kurumlar sorumludur.</p>

      <h2>7. KVKK md. 11 Kapsamındaki Haklarınız ve Tek Tıkla Hesap Silme</h2>
      <p>6698 sayılı Kanun’un 11. maddesi uyarınca verilerinize erişme, düzeltilmesini isteme, açık rızanızı geri alma ve verilerinizin kalıcı olarak silinmesini talep etme hakkına sahipsiniz. Kayıtlı üyelerimiz herhangi bir ekrandan sağ üstteki <strong>Hesabım &rarr; Hesabımı Kalıcı Sil (KVKK)</strong> düğmesine tıklayarak tüm bulut kayıtlarını anında silebilir; diğer tüm talepleriniz için <a href="/iletisim/">İletişim</a> sayfamızdan bize ulaşabilirsiniz.</p>
    </article>
    """
    write_html(
        website_dir,
        "gizlilik-politikasi/index.html",
        render_page_shell(
            title="Gizlilik Politikası, Çerezler ve KVKK — Kamu Personel Rehberi",
            description="Kamu Personel Rehberi gizlilik politikası, üyelik aydınlatma metni, 6698 sayılı KVKK hakları, çerez kullanımı ve Google AdSense bilgilendirmesi.",
            canonical_path="/gizlilik-politikasi/",
            body_html=privacy_body,
            include_adsense=False,
        ),
    )
    urls.append(("/gizlilik-politikasi/", today, "0.5"))

    # 3B. ÇEREZ POLİTİKASI
    cookie_body = """
    <nav class="breadcrumb-nav" aria-label="Konum"><a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span><span>Çerez Politikası</span></nav>
    <section class="page-hero-card apple-glass">
      <span class="page-kicker">ÇEREZ &amp; YEREL DEPOLAMA AYDINLATMASI</span>
      <h1 class="page-h1">Çerez (Cookie) Politikası</h1>
      <p class="page-lead">Son Güncelleme: 1 Ocak 2027. kamupersonelrehberiniz.me üzerinde kullanılan zorunlu, analitik ve reklam çerezleri ile tercih yönetim merkezi.</p>
    </section>
    <article class="article-body-card apple-glass prose">
      <h2>1. Çerez ve Yerel Depolama Nedir?</h2>
      <p>Çerezler, ziyaret ettiğiniz internet siteleri tarafından tarayıcınız aracılığıyla cihazınıza kaydedilen küçük metin dosyalarıdır. Benzer şekilde HTML5 yerel depolama (<code>localStorage</code> / <code>sessionStorage</code>) teknolojisi, tema, çerez onayı ve üyelik deneyiminizin kesintisiz çalışmasını sağlar.</p>

      <h2>2. Sitemizde Kullanılan Çerez ve Depolama Türleri</h2>
      <table>
        <thead>
          <tr>
            <th>Kategori</th>
            <th>Anahtar / Amaç</th>
            <th>Saklama Süresi</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Zorunlu ve İşlevsel</strong></td>
            <td>Tema tercihi (<code>kpr_theme</code>), çerez onay durumu (<code>kpr_cookie_consent_v1</code>), hızlı oturum göstergesi (<code>kpr_auth_hint_v1</code>) ve Google/Firebase oturum güvenliği.</td>
            <td>Oturum veya temizlenene kadar</td>
          </tr>
          <tr>
            <td><strong>Kariyer Ön Profil Taslağı</strong></td>
            <td>Atama Robotu için cihazınızda tutulan geçici profil taslağı (<code>kpr_career_profile_v1</code>). Hesabınızdan çıkış yaptığınızda veya sildiğinizde temizlenebilir.</td>
            <td>Kullanıcı temizleyene kadar</td>
          </tr>
          <tr>
            <td><strong>Performans ve Anonim Analitik</strong></td>
            <td>Popüler ilan ve rehberlerin ölçülmesi (<code>kpr_vid</code>). Kişisel kimlik veya iletişim bilgisi içermez; onay vermediğinizde devre dışı bırakılır.</td>
            <td>Oturum / Anonim kayıt</td>
          </tr>
          <tr>
            <td><strong>Google AdSense Reklam Çerezleri</strong></td>
            <td>Google ve yetkili reklam ortaklarının içerikle uyumlu veya ilgi alanına dayalı reklam sunması, sıklık sınırı ve geçersiz tıklama önleme.</td>
            <td>Google politikalarına tabidir</td>
          </tr>
        </tbody>
      </table>

      <h2>3. Çerez Tercihlerinizi Anında Yönetin</h2>
      <p>Zorunlu çerezler dışındaki tüm analitik ve reklam çerezi izinlerinizi dilediğiniz an aşağıdaki düğme ile veya her sayfanın alt bilgisindeki <em>Çerez Tercihleri</em> bağlantısından değiştirebilirsiniz:</p>
      <p><button type="button" class="btn-cookie-inline" data-open-cookie-prefs="1">Çerez Tercihlerimi Yönet</button></p>

      <h2>4. Google AdSense ve Üçüncü Taraf Reklam Çerezleri</h2>
      <p>Google’ın reklam çerezlerini nasıl kullandığı hakkında ayrıntılı bilgi almak için <a href="https://policies.google.com/technologies/ads" target="_blank" rel="noopener noreferrer">Google Reklam Teknolojileri Politikası</a> sayfasını ziyaret edebilirsiniz. Reklam çerezlerini kapattığınızda sitemiz Google Consent Mode v2 kapsamında kişiselleştirilmemiş reklam tercihini iletir. Kişiselleştirilmiş reklamları ayrıca <a href="https://adssettings.google.com/" target="_blank" rel="noopener noreferrer">Google Reklam Ayarları</a> üzerinden de kapatabilirsiniz.</p>

      <h2>5. Tarayıcı Üzerinden Çerez Kontrolü</h2>
      <p>Tercih panelimize ek olarak tarayıcı ayarlarınızdan da çerezleri engelleyebilir veya silebilirsiniz:</p>
      <ul>
        <li><strong>Google Chrome:</strong> Ayarlar &gt; Gizlilik ve güvenlik &gt; Üçüncü taraf çerezleri / Site verileri.</li>
        <li><strong>Mozilla Firefox:</strong> Ayarlar &gt; Gizlilik ve Güvenlik &gt; Çerezler ve Site Verileri.</li>
        <li><strong>Apple Safari:</strong> Tercihler &gt; Gizlilik &gt; Web Sitesi Verilerini Yönet.</li>
        <li><strong>Microsoft Edge:</strong> Ayarlar &gt; Çerezler ve site izinleri.</li>
      </ul>
      <p>KVKK kapsamındaki tüm haklarınız için <a href="/gizlilik-politikasi/">Gizlilik Politikası ve KVKK</a> sayfamızı inceleyebilir, sorularınız için <a href="/iletisim/">İletişim</a> kanallarımızdan bize ulaşabilirsiniz.</p>
    </article>
    """
    write_html(
        website_dir,
        "cerez-politikasi/index.html",
        render_page_shell(
            title="Çerez Politikası — Kamu Personel Rehberi",
            description="Kamu Personel Rehberi çerez politikası, localStorage kullanımı, çerez tercih yönetimi, Google AdSense reklam çerezleri ve tarayıcı ayarları.",
            canonical_path="/cerez-politikasi/",
            body_html=cookie_body,
            include_adsense=False,
        ),
    )
    urls.append(("/cerez-politikasi/", today, "0.5"))

    # 4. KULLANIM KOŞULLARI & YASAL UYARI
    terms_body = """
    <nav class="breadcrumb-nav" aria-label="Konum"><a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span><span>Kullanım Koşulları</span></nav>
    <section class="page-hero-card apple-glass">
      <span class="page-kicker">ÜYELİK SÖZLEŞMESİ &amp; YASAL UYARI</span>
      <h1 class="page-h1">Kullanım Koşulları ve Üyelik Sözleşmesi</h1>
      <p class="page-lead">Son Güncelleme: 1 Ocak 2027. Kamu Personel Rehberi platformunun kullanım şartları, üyelik koşulları, resmi kaynak teyit sorumluluğu ve Atama Robotu karar destek bilgilendirmesi.</p>
    </section>
    <article class="article-body-card apple-glass prose">
      <h2>1. Hizmet Kapsamı ve Bilgilendirme Niteliği</h2>
      <p><strong>kamupersonelrehberiniz.me</strong> üzerinde yayımlanan tüm kamu alım ilanları, haber bültenleri, mevzuat rehberleri ve KPSS puan hesaplama araçları yalnızca genel bilgilendirme ve adaylara yol gösterme amacıyla hazırlanmıştır. Sitemiz herhangi bir devlet kurumunun resmi yayın organı değildir; platform üzerinden iş başvurusu, evrak kabulü veya resmi yerleştirme işlemi yürütülmez.</p>

      <h2>2. Üyelik Koşulları ve Hesap Güvenliği</h2>
      <p>Sitemize isteğe bağlı olarak ücretsiz üye olan kullanıcılar, kayıt sırasında doğru ve güncel e-posta bilgisi sağlamayı, şifre güvenliğini korumayı ve hesabını üçüncü kişilerle paylaşmamayı kabul eder. Platform güvenliğini zedeleyen, otomatik tarama/istismar (scraping/spam) yapan veya kötüye kullanım tespit edilen hesaplar önceden bildirim yapılmaksızın askıya alınabilir veya sonlandırılabilir. Üyeler <em>Hesabım &rarr; Hesabımı Kalıcı Sil (KVKK)</em> seçeneğiyle üyeliklerini istedikleri an sonlandırabilir.</p>

      <h2>3. Atama Robotu ve Karar Destek Sorumluluk Reddi</h2>
      <p>Yakında ücretsiz olarak kullanıma sunulacak <strong>Akıllı Kamu Atama Robotu</strong> ve ön profil eşleştirme sistemi; resmî ÖSYM nitelik kodları ve kamu alım kılavuzlarına dayalı bir <strong>karar destek aracıdır</strong>. Kurumların yayımladığı ek duyuru, iptal, özel şart veya kılavuz değişikliklerinde kesinlikle ilgili kurumun resmî PDF kılavuzu ve T.C. Resmî Gazete yayımı esas alınmalıdır. Sistem çıktıları resmî yerleştirme garantisi veya hukuki danışmanlık niteliği taşımaz.</p>

      <h2>4. Resmi Kaynak Önceliği ve Aday Teyit Sorumluluğu</h2>
      <p>Sitemizdeki tüm özetler ve tablolar <strong>T.C. Resmî Gazete</strong>, SBB Kamu İlan Portalı, Kariyer Kapısı, ÖSYM ve İŞKUR resmi kaynaklarından derlenmektedir. Adayların başvuru işlemini tamamlamadan önce ilanda yer alan resmi PDF kılavuzunu incelemesi kendi sorumluluğundadır.</p>

      <h2>5. Sorumluluk Sınırları</h2>
      <p>Editoryal ekibimiz ve otomatik doğrulama sistemlerimiz verilerin güncelliği ve doğruluğu için azami özen göstermekle birlikte; internet altyapısından, kaynak kurum portallarındaki anlık kesintilerden veya kurum kaynaklı son dakika değişikliklerinden doğabilecek doğrudan ya da dolaylı hak kayıplarından Kamu Personel Rehberi sorumlu tutulamaz. KPSS puan hesaplama aracında üretilen skorlar son dönem ÖSYM standart sapma ortalamalarına dayalı tahmini değerlerdir; resmi sonuç yerine geçmez.</p>

      <h2>6. Fikri Mülkiyet ve Telif Hakları</h2>
      <p>Sitemizde yayımlanan özgün rehber makaleleri, editoryal analizler, özet tablolar, görsel tasarımlar, yazılım bileşenleri ve hesaplama araçları Kamu Personel Rehberi’ne aittir. Resmi mevzuat metinleri ve kamu duyuruları dışındaki özgün içeriklerin aktif kaynak bağlantısı verilmeden izinsiz kopyalanması veya otomatik araçlarla çoğaltılması yasaktır.</p>

      <h2>7. Üçüncü Taraf Bağlantılar</h2>
      <p>Sayfalarımızda adayları doğrudan başvuru ekranlarına ulaştırmak amacıyla <code>.gov.tr</code>, <code>.bel.tr</code> ve <code>.edu.tr</code> uzantılı resmi kurum sitelerine dış bağlantılar verilmektedir. Bu sitelerin erişilebilirliği, içerik güvenliği ve gizlilik politikaları ilgili kurumların sorumluluğundadır.</p>

      <h2>8. Koşullarda Değişiklik ve İletişim</h2>
      <p>Kamu Personel Rehberi, işbu Kullanım Koşulları ve Üyelik Sözleşmesini mevzuat veya platform güncellemeleri doğrultusunda güncelleme hakkını saklı tutar. Önemli değişikliklerde üyelerden yeniden onay talep edilebilir. Tüm bildirimleriniz için <a href="/iletisim/">İletişim</a> sayfamızdan bize ulaşabilirsiniz.</p>
    </article>
    """
    write_html(
        website_dir,
        "kullanim-kosullari/index.html",
        render_page_shell(
            title="Kullanım Koşulları ve Üyelik Sözleşmesi — Kamu Personel Rehberi",
            description="Kamu Personel Rehberi üyelik sözleşmesi, kullanım şartları, Atama Robotu karar destek uyarısı, resmi kaynak önceliği ve telif hakları.",
            canonical_path="/kullanim-kosullari/",
            body_html=terms_body,
            include_adsense=False,
        ),
    )
    urls.append(("/kullanim-kosullari/", today, "0.5"))

    # 5. SIKÇA SORULAN SORULAR (FAQPage JSON-LD)
    faq_items = [
        ("Kamu Personel Rehberi resmi bir devlet kurumu mudur?", "Hayır. Kamu Personel Rehberi, T.C. Resmî Gazete, SBB Kamu İlan Portalı, Kariyer Kapısı ve resmi bakanlık portallarında yayımlanan duyuruları tek çatı altında toplayan bağımsız bir bilgilendirme ve kariyer rehberliği platformudur."),
        ("İlanlara bu site üzerinden mi başvuru yapılıyor?", "Hayır. Sitemiz üzerinden başvuru veya kişisel evrak alınmaz. Her ilanın sayfasında yer alan 'Resmi Başvuru / Kılavuz' bağlantısı üzerinden doğrudan ilgili kamu kurumunun veya Kariyer Kapısı'nın resmi ekranına yönlendirilirsiniz."),
        ("4/B sözleşmeli personel kaç yıl sonra kadroya geçer?", "7433 sayılı Kanun ile kalıcı hale getirilen 3+1 modeli uyarınca, 4/B sözleşmeli personel aynı kurumda 3 yıl fiilen görev yaptıktan sonra talebi halinde 657 4/A memur kadrosuna atanır; ardından 1 yıl daha aynı görev yerinde çalışır."),
        ("4/B sözleşmeli personelin 1 yıl bekleme cezası nedir?", "Kendi isteğiyle 4/B sözleşmesini fesheden personel, unvan değişikliği veya mevzuattaki özel mazeret istisnaları hariç olmak üzere fesih tarihinden itibaren 1 yıl geçmeden başka bir 4/B pozisyonuna atanamaz."),
        ("KPSS şartsız devlet memuru veya kamu işçisi olunabilir mi?", "Devlet memurluğu (657 4/A) alımlarında kural olarak KPSS zorunludur. Ancak İŞKUR üzerinden yapılan 4857 sayılı İş Kanunu kapsamındaki daimi/sürekli kamu işçisi alımlarında, belediye iştirak şirketlerinde ve bazı akademik/bilişim kadrolarında KPSS şartı aranmaz."),
        ("KPSS puanı kaç yıl geçerlidir?", "KPSS B Grubu (P3, P93, P94) puanları sonuçların açıklandığı tarihten itibaren 2 yıl geçerlidir. Öğretmenlik (KPSS P10/P121) puanları 1 yıl geçerlidir."),
        ("Kariyer Kapısı başvurusu nasıl doğrulanır?", "isealimkariyerkapisi.cbiko.gov.tr adresine e-Devlet ile giriş yaptıktan sonra 'Başvurularım' sekmesinde ilgili ilan için 'Başvuru Alındı' ibaresini görmeniz ve alındı belgesini indirmeniz yeterlidir."),
        ("Güvenlik soruşturması ve arşiv araştırması ne kadar sürer?", "7315 sayılı Kanun gereğince arşiv araştırması en geç 30 iş günü, güvenlik soruşturması ise en geç 60 iş günü içinde sonuçlandırılır. Toplu alımlarda komisyon süreciyle birlikte 1,5-3 ay sürebilir."),
        ("Aynı anda birden fazla kamu kurumunun ilanına başvurabilir miyim?", "Evet, farklı kamu kurumlarının ilanlarına aynı dönemde başvuru yapabilirsiniz. Ancak tek bir kurumun aynı ilan metnindeki birden fazla pozisyonuna (kılavuzda aksi yazmadıkça) sadece tek tercih yapılabilir."),
        ("Zabıta ve itfaiye eri alımlarında yaş ve boy şartı nedir?", "Sınav tarihinde 30 yaşını doldurmamış olmak; erkeklerde en az 1.67 m, kadınlarda en az 1.60 m boyunda olmak ve boy-kilo farkının (+,-) 10 kg aralığında bulunması şarttır."),
    ]
    faq_html_items = "\n".join(
        f'<details class="faq-item"><summary>{esc(q)}</summary><div class="faq-answer">{esc(a)}</div></details>'
        for q, a in faq_items
    )
    faq_body = f"""
    <nav class="breadcrumb-nav" aria-label="Konum"><a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span><span>Sıkça Sorulan Sorular</span></nav>
    <section class="page-hero-card apple-glass">
      <span class="page-kicker">MEVZUAT & BAŞVURU KILAVUZU</span>
      <h1 class="page-h1">Sıkça Sorulan Sorular (KPSS & Kamu Alımları)</h1>
      <p class="page-lead">Kamu personeli alım süreçleri, 4/B sözleşmeli statüsü, Kariyer Kapısı, İŞKUR işçi kuraları ve güvenlik soruşturması hakkında en çok merak edilen soruların teyitli yanıtları.</p>
    </section>
    <section class="article-body-card apple-glass">
      {faq_html_items}
      <div class="editorial-actions">
        <a href="/rehber/" class="btn-editorial-primary">Tüm İstihdam Rehberlerini Oku</a>
        <a href="/araclar/kpss-puan-hesaplama/" class="btn-editorial-secondary">KPSS Puan Hesaplama Aracı</a>
      </div>
    </section>
    """
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in faq_items
        ],
    }
    write_html(
        website_dir,
        "sss/index.html",
        render_page_shell(
            title="Sıkça Sorulan Sorular — KPSS ve Kamu Alımları | Kamu Personel Rehberi",
            description="KPSS geçerlilik süresi, 4/B kadroya geçiş, 1 yıl bekleme kuralı, Kariyer Kapısı ve güvenlik soruşturması hakkında sıkça sorulan sorular.",
            canonical_path="/sss/",
            body_html=faq_body,
            json_ld=faq_ld,
            active_nav="sss",
        ),
    )
    urls.append(("/sss/", today, "0.8"))

    # 6. İNTERAKTİF ARAÇ: KPSS PUAN & NET HESAPLAMA ARACI
    urls.append(build_kpss_calculator_page(website_dir, today))

    # 7. İNTERAKTİF ARAÇ: 2027 MEMUR MAAŞ & ZAM HESAPLAMA ROBOTU
    urls.append(build_salary_calculator_page(website_dir, render_page_shell, write_html, today))

    # 8. ARAÇLAR MERKEZİ (/araclar/) & 3 YENİ MEVZUAT HESAPLAYICISI
    urls.extend(build_public_tools_pages(website_dir, render_page_shell, write_html, today))

    return urls


def build_kpss_calculator_page(website_dir: Path, today: Optional[str] = None) -> Tuple[str, str, str]:
    today = today or datetime.now().strftime("%Y-%m-%d")
    kpss_faqs = [
        ("KPSS hesaplamasında 4 yanlış 1 doğruyu götürüyor mu?", "Evet. ÖSYM tarafından uygulanan KPSS Genel Yetenek ve Genel Kültür testlerinin her birinde ayrı ayrı 4 yanlış cevap 1 doğru cevabı götürür ve net sayınız bu kesinti sonrası hesaplanır."),
        ("Aynı netle neden yıldan yıla farklı KPSS puanı gelir?", "ÖSYM puanı ham nete göre değil, sınava giren tüm adayların ortalama ve standart sapmasına dayalı Standart Puan formülüyle hesaplar. Sınavın zor olduğu yıllarda aynı netle 2–4 puan daha yüksek sonuç gelebilir."),
        ("KPSS P3, P93 ve P94 puanları kaç yıl geçerlidir?", "Tüm B Grubu puan türleri (P3, P93, P94) ve KPSS A Grubu puanları sonuçların açıklandığı tarihten itibaren 2 yıl geçerlidir; bir sonraki dönem KPSS sonucu açıklanana kadar tüm merkezi ve 4/B ilanlarında kullanılabilir."),
        ("Sınava girerken sadece Genel Yetenek veya sadece Genel Kültür çözmek yeterli mi?", "Hayır. ÖSYM kuralları gereği P3, P93 ve P94 puanlarının hesaplanabilmesi için her iki testten de en az 0.50 ham net çıkarılması gerekir; bir testten hiç doğru yoksa ilgili puan türü hesaplanmaz."),
    ]
    kpss_faq_html = "\n".join(
        f'<details class="faq-item"><summary>{esc(q)}</summary><div class="faq-answer">{esc(a)}</div></details>'
        for q, a in kpss_faqs
    )
    kpss_body = f"""
    <nav class="breadcrumb-nav" aria-label="Konum"><a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span><a href="/rehber/">Rehber</a><span class="breadcrumb-sep">/</span><span>KPSS Puan Hesaplama</span></nav>
    <section class="page-hero-card apple-glass">
      <span class="page-kicker">ÜCRETSİZ İNTERAKTİF ARAÇ</span>
      <h1 class="page-h1">2026 KPSS Puan ve Net Hesaplama Robotu (P3, P93, P94)</h1>
      <p class="page-lead">Genel Yetenek (60 soru) ve Genel Kültür (60 soru) doğru-yanlış sayılarınızı girerek 4 yanlışın 1 doğruyu götürdüğü sistemde tahmini KPSS Lisans (P3), Ön Lisans (P93) ve Ortaöğretim (P94) puanınızı anında hesaplayın.</p>
    </section>

    <section class="article-body-card apple-glass" style="margin-bottom:28px;">
      <div class="calc-grid">
        <div>
          <h2 style="font-family:var(--font-editorial);font-size:1.3rem;margin-bottom:16px;">Sınav Bilgilerinizi Girin</h2>
          <div style="margin-bottom:16px;">
            <label for="kpss-level" style="display:block;font-size:0.85rem;font-weight:600;margin-bottom:6px;">Sınav Düzeyi</label>
            <select id="kpss-level" class="calc-input">
              <option value="p3">KPSS Lisans (B Grubu — P3)</option>
              <option value="p93">KPSS Ön Lisans (P93)</option>
              <option value="p94">KPSS Ortaöğretim / Lise (P94)</option>
            </select>
          </div>
          <div class="calc-field-row">
            <span style="font-weight:600;font-size:0.92rem;align-self:center;">Genel Yetenek (60 Soru)</span>
            <div class="calc-input-group">
              <label for="gy-d" class="calc-sublabel">Doğru</label>
              <input type="number" id="gy-d" class="calc-input" min="0" max="60" value="42" placeholder="Doğru">
            </div>
            <div class="calc-input-group">
              <label for="gy-y" class="calc-sublabel">Yanlış</label>
              <input type="number" id="gy-y" class="calc-input" min="0" max="60" value="8" placeholder="Yanlış">
            </div>
          </div>
          <div class="calc-field-row">
            <span style="font-weight:600;font-size:0.92rem;align-self:center;">Genel Kültür (60 Soru)</span>
            <div class="calc-input-group">
              <label for="gk-d" class="calc-sublabel">Doğru</label>
              <input type="number" id="gk-d" class="calc-input" min="0" max="60" value="38" placeholder="Doğru">
            </div>
            <div class="calc-input-group">
              <label for="gk-y" class="calc-sublabel">Yanlış</label>
              <input type="number" id="gk-y" class="calc-input" min="0" max="60" value="10" placeholder="Yanlış">
            </div>
          </div>
          <p id="kpss-warn" style="color:var(--warning-text);font-size:0.84rem;min-height:20px;margin-top:6px;"></p>
        </div>
        <div class="calc-result-box">
          <div style="font-size:0.78rem;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:var(--text-secondary);" id="kpss-type-label">TAHMİNİ KPSS P3 PUANI</div>
          <div class="calc-score-big" id="kpss-score-out">81.45</div>
          <div style="font-size:0.88rem;color:var(--text-secondary);margin-bottom:14px;">
            GY Net: <strong id="gy-net-out">40.00</strong> &nbsp;|&nbsp; GK Net: <strong id="gk-net-out">35.50</strong><br>
            Toplam Net: <strong id="tot-net-out">75.50 / 120</strong>
          </div>
          <div style="font-size:0.78rem;color:var(--text-tertiary);">Son 3 sınav döneminin ÖSYM standart sapma ortalamalarına göre hesaplanan tahmini puandır.</div>
          <div style="margin-top:16px;display:none;" data-career-robot-entry="1">
            <a id="kpss-robot-cta" href="/kariyer-robotu/?edu=lisans&amp;score=81.45" class="btn-editorial-primary" style="display:inline-flex;align-items:center;justify-content:center;width:100%;text-align:center;">🎯 Bu Puanla Uygun İlanları Atama Robotunda Gör →</a>
          </div>
          <div style="margin-top:16px;" data-career-robot-fallback="1">
            <a href="/" class="btn-editorial-primary" style="display:inline-flex;align-items:center;justify-content:center;width:100%;text-align:center;">📋 Güncel Açık Kamu İlanlarını İncele →</a>
          </div>
        </div>
      </div>
    </section>

    <article class="article-body-card apple-glass prose">
      <h2>KPSS B Grubu Puanı Nasıl Hesaplanır? (Standart Sapma ve Katsayılar)</h2>
      <p>ÖSYM tarafından uygulanan KPSS Genel Yetenek ve Genel Kültür oturumlarında her testte <strong>60’ar soru</strong> (toplam 120 soru) yer alır. Genel Yetenek testi 30 Türkçe ve 30 Matematik/Geometri sorusundan; Genel Kültür testi ise 27 Tarih, 18 Coğrafya, 9 Vatandaşlık ve 6 Güncel Bilgiler sorusundan oluşur. Her iki test için ayrı ayrı <strong>4 yanlış cevap 1 doğru cevabı</strong> götürerek ham net sayısı bulunur.</p>
      <p>Ham netler bulunduktan sonra sınava giren tüm adayların test ortalamaları ve standart sapmaları kullanılarak <strong>Standart Puan (SP)</strong> elde edilir. Ardından KPSS P3 (Lisans), P93 (Ön Lisans) ve P94 (Ortaöğretim) puan türlerinde Genel Yetenek testinin ağırlığı <strong>%50</strong>, Genel Kültür testinin ağırlığı ise <strong>%50</strong> olarak uygulanıp 100 üzerinden KPSS puanı türetilir. Sınav ortalamasının düşük kaldığı zor oturumlarda aynı net sayısının getirdiği standart puan 1 ila 3 puan daha yüksek çıkabilmektedir.</p>

      <h2>KPSS P3, P93 ve P94 Puan Türleri Karşılaştırması</h2>
      <table>
        <thead>
          <tr>
            <th>Puan Türü</th>
            <th>Öğrenim Düzeyi</th>
            <th>Test Ağırlığı</th>
            <th>Geçerlilik Süresi</th>
            <th>Temel Kullanım Alanları</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>KPSS P3</strong></td>
            <td>Lisans (4 Yıllık)</td>
            <td>%50 GY + %50 GK</td>
            <td>2 Yıl</td>
            <td>Merkezi atama (4/A &amp; 399 KİT), bakanlık/üniversite 4/B, Adalet, POMEM, 375 Bilişim</td>
          </tr>
          <tr>
            <td><strong>KPSS P93</strong></td>
            <td>Ön Lisans (2 Yıllık)</td>
            <td>%50 GY + %50 GK</td>
            <td>2 Yıl (Çift Yıllar)</td>
            <td>Tekniker, sağlık teknikeri, 4/B büro personeli, İKM, koruma ve güvenlik görevlisi</td>
          </tr>
          <tr>
            <td><strong>KPSS P94</strong></td>
            <td>Ortaöğretim (Lise)</td>
            <td>%50 GY + %50 GK</td>
            <td>2 Yıl (Çift Yıllar)</td>
            <td>Destek personeli (şoför, aşçı, temizlik), teknisyen, zabıta ve itfaiye eri alımları</td>
          </tr>
        </tbody>
      </table>

      <h2>2024 – 2026 Dönemi Örnek Atama Taban Puan Bantları</h2>
      <p>Aşağıdaki tablo, son KPSS yerleştirme ve 4/B açıktan alım dönemlerinde farklı kadro gruplarında gözlenen gerçekçi puan aralıklarını özetlemektedir:</p>
      <table>
        <thead>
          <tr>
            <th>Kadro / Unvan Grubu</th>
            <th>Tipik İlan Barajı</th>
            <th>Fiili Yerleşme Taban Bandı</th>
            <th>Öne Çıkan Ek Şartlar</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Merkezi VHKİ / Memur (4001 / 3001)</strong></td>
            <td>Baraj Yok (Sıralama)</td>
            <td>85 – 92 Puan</td>
            <td>VHKİ için 6225 Bilgisayar Sertifikası</td>
          </tr>
          <tr>
            <td><strong>Mühendislik / Mimarlık (Merkezi &amp; KİT)</strong></td>
            <td>Baraj Yok / 70+</td>
            <td>82 – 91 Puan</td>
            <td>KİT’lerde YDS D/C (60–70) avantajı</td>
          </tr>
          <tr>
            <td><strong>Sağlık (Hemşire / Ebe / Tekniker)</strong></td>
            <td>50 – 60 Puan</td>
            <td>66 – 80 Puan</td>
            <td>Yüksek kontenjan dönemlerinde 65 bandına iner</td>
          </tr>
          <tr>
            <td><strong>Adalet Zabıt Katibi / İKM / KYK</strong></td>
            <td>60 – 70 Puan</td>
            <td>71 – 79 Puan</td>
            <td>Katip için klavye (6506), İKM için 30 yaş + boy-kilo</td>
          </tr>
          <tr>
            <td><strong>Belediye Zabıta &amp; İtfaiye Eri</strong></td>
            <td>55 – 65 Puan</td>
            <td>63 – 76 Puan</td>
            <td>30 yaş sınırı + B/C ehliyet + fiziki parkur</td>
          </tr>
        </tbody>
      </table>

      <h2>Netlerinizi Artırmak İçin Pratik Sınav Stratejisi</h2>
      <ul>
        <li><strong>Emin Olmadığınız Soruyu Boş Bırakın:</strong> 4 yanlış 1 doğruyu götürdüğü için iki şık arasında kararsız kalınmayan soruları işaretlemek net kaybına yol açabilir.</li>
        <li><strong>Genel Yetenek Hız Dengesi:</strong> Paragraf ve sayısal mantık sorularında zaman yönetimi yaparak Tarih ve Coğrafya sorularına en az 40 dakika ayırmak toplam neti 5–8 puan yukarı taşır.</li>
        <li><strong>Sınav Yılı ve Puan Geçerliliği Planlaması:</strong> KPSS B Grubu puanları genel olarak iki yıl süreyle geçerliliğini korur (lisans düzeyinde çift yıllarda alınan puanlar bir sonraki çift yıla kadar kullanılır). Hesapladığınız netler hedeflediğiniz barajın birkaç puan altındaysa sözleşmeli personel veya İŞKUR ilanlarına alternatif başvuru planı oluşturabilirsiniz.</li>
        <li><strong>Puan Türüne Uygun İlan Seçimi:</strong> Hesapladığınız puanın hangi kadrolara yettiğini görmek için <a href="/">Güncel Kamu İlanları Listesi</a>’ni, puan türlerinin tüm ayrıntıları için <a href="/rehber/kpss-puan-turleri-p3-p93-p94-hangi-kadrolar/">KPSS Puan Türleri Rehberi</a>’ni ve merkezi atama ipuçları için <a href="/rehber/osym-merkezi-atama-tercih-stratejisi-ve-nitelik-kodlari/">ÖSYM Merkezi Atama Stratejisi</a>’ni inceleyebilirsiniz.</li>
      </ul>

      <h2>Doğru Net Hesaplama ve Tercih Dönemi Takibi</h2>
      <p>KPSS puanınızı hesaplarken geçmiş yıllardaki standart sapma ortalamalarını baz almak gerçekçi bir öngörü sağlar; ancak ÖSYM yerleştirme dönemlerinde asıl belirleyici faktör ilgili unvana ayrılan kontenjan sayısıdır. Tercih kılavuzları yayımlandığında puanınızın yanında mutlaka nitelik kodlarını, belge ve sertifika koşullarını ve yaş sınırlarını da kontrol etmeniz önerilir.</p>

      <h2>Sıkça Sorulan Sorular</h2>
      {kpss_faq_html}
    </article>
    """
    kpss_script = """
    <script>
      (function(){
        var coeffs = {
          p3:  { label: 'TAHMİNİ KPSS P3 (LİSANS) PUANI',      edu: 'lisans',      base: 48.2, gy: 0.455, gk: 0.415 },
          p93: { label: 'TAHMİNİ KPSS P93 (ÖN LİSANS) PUANI',  edu: 'onlisans',    base: 50.1, gy: 0.435, gk: 0.405 },
          p94: { label: 'TAHMİNİ KPSS P94 (ORTAÖĞRETİM) PUANI',edu: 'ortaogretim', base: 51.4, gy: 0.425, gk: 0.395 }
        };
        function calc(){
          var lvl = document.getElementById('kpss-level').value;
          var gyd = Math.max(0, Math.min(60, parseFloat(document.getElementById('gy-d').value)||0));
          var gyy = Math.max(0, Math.min(60, parseFloat(document.getElementById('gy-y').value)||0));
          var gkd = Math.max(0, Math.min(60, parseFloat(document.getElementById('gk-d').value)||0));
          var gky = Math.max(0, Math.min(60, parseFloat(document.getElementById('gk-y').value)||0));
          var warn = '';
          if (gyd + gyy > 60) { warn = 'Genel Yetenek doğru + yanlış toplamı 60’ı geçemez.'; gyy = Math.max(0, 60 - gyd); }
          if (gkd + gky > 60) { warn = 'Genel Kültür doğru + yanlış toplamı 60’ı geçemez.'; gky = Math.max(0, 60 - gkd); }
          document.getElementById('kpss-warn').textContent = warn;
          var gyNet = gyd - (gyy * 0.25);
          var gkNet = gkd - (gky * 0.25);
          var c = coeffs[lvl] || coeffs.p3;
          var score = Math.max(40, Math.min(100, c.base + (gyNet * c.gy) + (gkNet * c.gk)));
          var scoreStr = score.toFixed(2);
          document.getElementById('kpss-type-label').textContent = c.label;
          document.getElementById('kpss-score-out').textContent = scoreStr;
          document.getElementById('gy-net-out').textContent = gyNet.toFixed(2);
          document.getElementById('gk-net-out').textContent = gkNet.toFixed(2);
          document.getElementById('tot-net-out').textContent = (gyNet + gkNet).toFixed(2) + ' / 120';
          var cta = document.getElementById('kpss-robot-cta');
          if (cta) {
            cta.href = '/kariyer-robotu/?edu=' + encodeURIComponent(c.edu) + '&score=' + encodeURIComponent(scoreStr);
          }
        }
        ['kpss-level','gy-d','gy-y','gk-d','gk-y'].forEach(function(id){
          var el = document.getElementById(id);
          if (el) {
            el.addEventListener('input', calc);
            el.addEventListener('change', calc);
          }
        });
        calc();
      })();
    </script>
    """
    tool_breadcrumb_ld = build_breadcrumb_ld([
        ("Ana Sayfa", "/"),
        ("Rehber", "/rehber/"),
        ("KPSS Puan Hesaplama", "/araclar/kpss-puan-hesaplama/"),
    ])
    kpss_webapp_ld = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": "2026 KPSS Puan ve Net Hesaplama Robotu (P3, P93, P94)",
        "url": f"{BASE_URL}/araclar/kpss-puan-hesaplama/",
        "applicationCategory": "EducationalApplication",
        "operatingSystem": "Web",
        "inLanguage": "tr-TR",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "TRY"},
        "publisher": {"@type": "Organization", "name": "Kamu Personel Rehberi"},
    }
    kpss_faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in kpss_faqs
        ],
    }
    write_html(
        website_dir,
        "araclar/kpss-puan-hesaplama/index.html",
        render_page_shell(
            title="2026 KPSS Puan Hesaplama Robotu (P3, P93, P94) | KPR",
            description="Genel Yetenek ve Genel Kültür doğru-yanlış sayılarınızı girerek 2026 KPSS Lisans P3, Ön Lisans P93 ve Ortaöğretim P94 puanınızı ücretsiz hesaplayın.",
            canonical_path="/araclar/kpss-puan-hesaplama/",
            body_html=kpss_body,
            json_ld=[kpss_webapp_ld, tool_breadcrumb_ld, kpss_faq_ld],
            active_nav="kpss",
            extra_script=kpss_script,
            include_adsense=True,
        ),
    )
    return ("/araclar/kpss-puan-hesaplama/", today, "0.9")


# =============================================================================
# 2. REHBER MAKALELERİ (/rehber/ + /rehber/<slug>/)
# =============================================================================
def build_guides_pages(website_dir: Path, curator: VisualCuratorAgent, rebuild_covers: bool = False) -> List[Tuple[str, str, str]]:
    urls: List[Tuple[str, str, str]] = []
    today = datetime.now().strftime("%Y-%m-%d")

    cards_html = []
    for g in GUIDES:
        cover_url, alt_text, credit = curator.ensure_cover(
            slug=f"rehber-{g['slug']}",
            title=g["title"],
            institution="Kamu Personel Rehberi Editoryal Kurulu",
            category=g.get("category", "REHBER"),
            force_regen=rebuild_covers,
        )
        g["cover_image"] = cover_url
        g["cover_alt"] = alt_text
        g["cover_credit"] = credit

        cards_html.append(f"""
        <article class="editorial-card apple-glass">
          <a href="/rehber/{esc(g['slug'])}/">
            <img src="{esc(cover_url)}" alt="{esc(alt_text)}" class="editorial-card-thumb" loading="lazy" width="1200" height="675">
          </a>
          <div class="editorial-card-body">
            <span class="editorial-card-cat">{esc(g['category_label'])}</span>
            <h2 class="editorial-card-title"><a href="/rehber/{esc(g['slug'])}/">{esc(g['title'])}</a></h2>
            <p class="editorial-card-excerpt">{esc(g['excerpt'])}</p>
            <div class="editorial-card-footer">
              <span>{esc(g['date_formatted'])}</span>
              <a href="/rehber/{esc(g['slug'])}/" class="editorial-card-cta">Rehberi Oku →</a>
            </div>
          </div>
        </article>
        """)

        # İlişkili diğer rehberler
        related = [x for x in GUIDES if x["slug"] != g["slug"]][:5]
        rel_list = "".join(
            f'<li><a href="/rehber/{esc(r["slug"])}/">{esc(r["title"])}<small>{esc(r["category_label"])}</small></a></li>'
            for r in related
        )

        guide_faqs = g.get("faqs") or []
        faq_section_html = ""
        guide_faq_ld = None
        if guide_faqs:
            faq_items_html = "\n".join(
                f'<details class="faq-item"><summary>{esc(q)}</summary><div class="faq-answer">{esc(a)}</div></details>'
                for q, a in guide_faqs
            )
            faq_section_html = f"""
            <section class="guide-faq-section" style="margin-top:26px;">
              <h2>Sıkça Sorulan Sorular</h2>
              {faq_items_html}
            </section>
            """
            guide_faq_ld = {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in guide_faqs
                ],
            }

        detail_body = f"""
        <nav class="breadcrumb-nav" aria-label="Konum">
          <a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span>
          <a href="/rehber/">İstihdam Rehberi</a><span class="breadcrumb-sep">/</span>
          <span>{esc(g['category_label'])}</span>
        </nav>

        <div class="editorial-article-layout">
          <div>
            <section class="page-hero-card apple-glass">
              <span class="page-kicker">{esc(g['category_label'])}</span>
              <h1 class="page-h1">{esc(g['title'])}</h1>
              <p class="page-lead">{esc(g['excerpt'])}</p>
              <div class="article-meta-bar">
                <span class="article-meta-pill">Editör: <strong>Kamu Personel Rehberi Kurulu</strong></span>
                <span class="article-meta-pill">Güncelleme: <strong>{esc(g['date_formatted'])}</strong></span>
                <span class="article-meta-pill">Mevzuat Teyitli</span>
              </div>
            </section>

            <figure class="article-cover-wrap">
              <img src="{esc(cover_url)}" alt="{esc(alt_text)}" class="article-cover-img" width="1200" height="675" fetchpriority="high" decoding="async">
              <figcaption class="article-cover-caption">{esc(credit)}</figcaption>
            </figure>

            <article class="article-body-card apple-glass prose">
              {g['body_html']}
              {faq_section_html}
              <div class="editorial-actions">
                <a href="/" class="btn-editorial-primary">Güncel Kamu İlanlarını İncele</a>
                <a href="/araclar/kpss-puan-hesaplama/" class="btn-editorial-secondary">KPSS Puanını Hesapla</a>
              </div>
            </article>
          </div>

          <aside class="editorial-sidebar">
            <div class="sidebar-card apple-glass">
              <h3 class="sidebar-card-title">Diğer Kamu Rehberleri</h3>
              <ul class="sidebar-list">{rel_list}</ul>
            </div>
            <div class="sidebar-card apple-glass">
              <h3 class="sidebar-card-title">Hızlı Araçlar &amp; İlanlar</h3>
              <ul class="sidebar-list">
                <li><a href="/araclar/">Tüm Hesaplama Araçları<small>5 ücretsiz kamu mevzuatı aracı</small></a></li>
                <li><a href="/araclar/memur-maas-hesaplama/">2027 Memur Maaş Hesaplama<small>HMB katsayıları &amp; zam senaryoları</small></a></li>
                <li><a href="/araclar/kpss-puan-hesaplama/">2026 KPSS Puan &amp; Net Hesaplama<small>P3, P93, P94 canlı hesaplayıcı</small></a></li>
                <li><a href="/araclar/emekli-ikramiyesi-ve-kidem-tazminati/">Emekli İkramiyesi &amp; Kıdem–İhbar<small>5434/5510 ve 1475/4857 hesabı</small></a></li>
                <li><a href="/araclar/4b-kadro-ve-bekleme-suresi/">4/B 3+1 Kadro &amp; 1 Yıl Bekleme<small>7433 ve Ek m.1 kontrol aracı</small></a></li>
                <li><a href="/araclar/derece-kademe-hesaplama/">Derece–Kademe &amp; Gösterge<small>657 DMK m.36/43/64 simülatörü</small></a></li>
                <li><a href="/ilanlar/">İl &amp; Kategori İlan Dizini<small>Şehre ve mezuniyete göre açık ilanlar</small></a></li>
                <li><a href="/haberler/">Son Resmi Kamu Haberleri<small>Teyitli bakanlık &amp; ÖSYM duyuruları</small></a></li>
                <li><a href="/sss/">Sıkça Sorulan Sorular<small>Mevzuat ve başvuru yanıtları</small></a></li>
              </ul>
            </div>
          </aside>
        </div>
        """

        article_ld = {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": g["title"],
            "description": g["meta_description"],
            "inLanguage": "tr-TR",
            "isAccessibleForFree": True,
            "image": {
                "@type": "ImageObject",
                "url": f"{BASE_URL}{cover_url}",
                "width": 1200,
                "height": 675,
            },
            "datePublished": g["date"],
            "dateModified": today,
            "author": {
                "@type": "Organization",
                "name": "Kamu Personel Rehberi Editoryal Kurulu",
                "url": f"{BASE_URL}/hakkimizda/",
            },
            "publisher": {
                "@type": "Organization",
                "name": "Kamu Personel Rehberi",
                "logo": {
                    "@type": "ImageObject",
                    "url": f"{BASE_URL}/assets/img/logo.png",
                    "width": 512,
                    "height": 512,
                },
            },
            "mainEntityOfPage": f"{BASE_URL}/rehber/{g['slug']}/",
        }
        guide_breadcrumb_ld = build_breadcrumb_ld([
            ("Ana Sayfa", "/"),
            ("İstihdam Rehberi", "/rehber/"),
            (g["title"], f"/rehber/{g['slug']}/"),
        ])
        ld_list = [article_ld, guide_breadcrumb_ld]
        if guide_faq_ld:
            ld_list.append(guide_faq_ld)

        write_html(
            website_dir,
            f"rehber/{g['slug']}/index.html",
            render_page_shell(
                title=_seo_title(g["title"]),
                description=g["meta_description"],
                canonical_path=f"/rehber/{g['slug']}/",
                body_html=detail_body,
                og_type="article",
                og_image=cover_url,
                json_ld=ld_list,
                active_nav="rehber",
            ),
        )
        urls.append((f"/rehber/{g['slug']}/", g["date"], "0.85"))

    # Rehber Dizin Sayfası
    index_body = f"""
    <nav class="breadcrumb-nav" aria-label="Konum"><a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span><span>İstihdam Rehberi</span></nav>
    <section class="page-hero-card apple-glass">
      <span class="page-kicker">MEVZUAT & KARİYER KÜTÜPHANESİ</span>
      <h1 class="page-h1">Kamu Personeli ve KPSS İstihdam Rehberi</h1>
      <p class="page-lead">657 sayılı Kanun, 4/B sözleşmeli personel şartları, Kariyer Kapısı, İŞKUR işçi alımları, mülakat hazırlığı ve güvenlik soruşturması üzerine uzman rehber makaleleri.</p>
    </section>
    <section class="editorial-grid">
      {"".join(cards_html)}
    </section>
    """
    rehber_ld = [
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": "Kamu Personeli ve KPSS İstihdam Rehberi",
            "description": "2026 KPSS şartları, 4/B sözleşmeli personel, Kariyer Kapısı başvurusu, güvenlik soruşturması ve devlet memurluğu rehber makaleleri.",
            "url": f"{BASE_URL}/rehber/",
            "inLanguage": "tr",
            "dateModified": today,
            "numberOfItems": len(GUIDES),
        },
        build_breadcrumb_ld([("Ana Sayfa", "/"), ("İstihdam Rehberi", "/rehber/")]),
    ]
    write_html(
        website_dir,
        "rehber/index.html",
        render_page_shell(
            title="Kamu İstihdam ve KPSS Rehberi — Kamu Personel Rehberi",
            description="2026 KPSS şartları, 4/B sözleşmeli personel, Kariyer Kapısı başvurusu, güvenlik soruşturması ve devlet memurluğu rehber makaleleri.",
            canonical_path="/rehber/",
            body_html=index_body,
            json_ld=rehber_ld,
            active_nav="rehber",
        ),
    )
    urls.append(("/rehber/", today, "0.9"))
    return urls


# =============================================================================
# 3. OTONOM HABER MERKEZİ SAYFALARI (/haberler/ + /haber/<slug>/)
# =============================================================================
def _pick_related_jobs_for_news(
    article: Dict[str, Any],
    open_jobs: List[Dict[str, Any]],
    job_slug_map: Dict[int, str],
    limit: int = 4,
) -> List[Tuple[str, str, str]]:
    """Haberle aynı kurum/kategori/anahtar kelimelere sahip aktif /ilan/ sayfalarını (kırık-link sıfır) seçer."""
    from modules.content_hygiene import tr_lower

    hay = tr_lower(f"{article.get('headline', '')} {article.get('institution', '')} {article.get('category', '')}")
    tokens = {w for w in re.findall(r"[a-zçğıöşü]{4,}", hay) if w not in ("kamu", "resmi", "bakanlığı", "başkanlığı", "tarihinde", "olarak", "ilgili", "duyuru", "haber", "yeni")}

    scored: List[Tuple[int, int, str, str, str]] = []
    for j in open_jobs:
        jid = j.get("id")
        if jid is None or int(jid) not in job_slug_map:
            continue
        href = job_slug_map[int(jid)]
        if not href.startswith("/"):
            href = "/" + href
        j_hay = tr_lower(f"{j.get('institution', '')} {j.get('title', '')} {j.get('position', '')} {j.get('category', '')}")
        sc = 0
        if any(k in hay for k in ("sağlık", "saglik", "hemşire", "hekim")) and ("sağlık" in j_hay or "hastane" in j_hay):
            sc += 5
        if any(k in hay for k in ("işçi", "isci", "işkur", "iskur", "4/d")) and ("işçi" in j_hay or "sürekli" in j_hay):
            sc += 5
        if any(k in hay for k in ("sözleşmeli", "4/b", "kpss")) and ("sözleşmeli" in j_hay or "4/b" in j_hay):
            sc += 4
        if any(k in hay for k in ("üniversite", "akademik", "yök", "öğretim")) and ("üniversite" in j_hay or "öğretim" in j_hay):
            sc += 5
        if any(k in hay for k in ("uzman yardımcısı", "müfettiş", "denetçi")) and ("uzman" in j_hay or "müfettiş" in j_hay):
            sc += 5
        if any(k in hay for k in ("belediye", "zabıta")) and "belediye" in j_hay:
            sc += 5
        overlap = sum(1 for t in tokens if t in j_hay)
        sc += min(6, overlap * 2)
        inst = str(j.get("institution") or "Kamu Kurumu").strip()
        smart_title, smart_pos, quota_disp = _smart_job_title_and_pos(j)
        label = f"{inst} — {smart_pos} ({quota_disp})"
        meta = f"{j.get('city') or 'Türkiye Geneli'} • {j.get('date_interval') or 'Güncel'}"
        scored.append((sc, int(j.get("total_positions") or 0), href, label, meta))

    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    out: List[Tuple[str, str, str]] = []
    seen_hrefs: Set[str] = set()
    for _, _, href, label, meta in scored:
        if href in seen_hrefs:
            continue
        seen_hrefs.add(href)
        out.append((href, label, meta))
        if len(out) >= limit:
            break
    return out


def _pick_related_tools_for_news(article: Dict[str, Any]) -> List[Tuple[str, str, str]]:
    from modules.content_hygiene import tr_lower

    hay = tr_lower(f"{article.get('headline', '')} {article.get('category', '')} {article.get('institution', '')}")
    tools: List[Tuple[str, str, str]] = []
    if any(k in hay for k in ("maaş", "zam", "enflasyon", "ücret", "kira", "lojman", "sgk", "emekli", "ikramiye")):
        tools.append(("/araclar/memur-maas-hesaplama/", "2027 Memur Maaş Hesaplama", "Unvan & derece bazlı net maaş tahmini"))
        tools.append(("/araclar/emekli-ikramiyesi-ve-kidem-tazminati/", "Emekli İkramiyesi & Kıdem", "5434/5510 ve 4/D işçi tazminat hesabı"))
    if any(k in hay for k in ("kpss", "ösym", "tercih", "sınav", "puan", "yerleştirme")):
        tools.append(("/araclar/kpss-puan-hesaplama/", "KPSS Puan Hesaplama", "P3, P93 ve P94 puanınızı hemen görün"))
    if any(k in hay for k in ("4/b", "sözleşmeli", "45/a", "işçi", "işkur")):
        tools.append(("/araclar/4b-kadro-ve-bekleme-suresi/", "4/B 3+1 & 1 Yıl Bekleme", "Kadroya geçiş ve bekleme süresi hesabı"))
    if len(tools) < 2:
        for t in [
            ("/araclar/derece-kademe-hesaplama/", "Derece & Kademe Hesaplama", "657 DMK başlangıç ve ilerleme"),
            ("/araclar/kpss-puan-hesaplama/", "KPSS Puan Hesaplama", "Ücretsiz puan robotu"),
            ("/araclar/memur-maas-hesaplama/", "2027 Memur Maaş Hesaplama", "HMB katsayıları ve zam senaryosu"),
        ]:
            if all(existing[0] != t[0] for existing in tools):
                tools.append(t)
            if len(tools) >= 2:
                break
    return tools[:2]


def build_news_pages(
    website_dir: Path,
    cfg: Optional[Dict[str, Any]] = None,
    open_jobs: Optional[List[Dict[str, Any]]] = None,
    job_slug_map: Optional[Dict[int, str]] = None,
) -> List[Tuple[str, str, str]]:
    cfg = cfg or load_patron_config()
    hidden_slugs = set(cfg.get("hidden_news_slugs") or [])
    featured_slugs = list(cfg.get("featured_news_slugs") or [])
    editorial_path = website_dir / "data" / "editorial_news.json"
    today = datetime.now().strftime("%Y-%m-%d")
    urls: List[Tuple[str, str, str]] = []
    open_jobs = open_jobs or []
    job_slug_map = job_slug_map or {}

    articles: List[Dict[str, Any]] = []
    if editorial_path.exists():
        data = json.loads(editorial_path.read_text(encoding="utf-8"))
        articles = [a for a in data.get("articles", []) if a.get("slug") not in hidden_slugs]

    # Öne çıkarılan haberleri en üste al
    if featured_slugs:
        feat_set = set(featured_slugs)
        featured = [a for a in articles if a.get("slug") in feat_set]
        others = [a for a in articles if a.get("slug") not in feat_set]
        articles = featured + others

    # Gizlenen veya yayından kaldırılan yetim haberlerin eski HTML klasörlerini temizle
    haber_root = website_dir / "haber"
    active_slugs = {a.get("slug") for a in articles if a.get("slug")}
    if haber_root.exists():
        for hd in haber_root.iterdir():
            if hd.is_dir() and (hd.name in hidden_slugs or hd.name not in active_slugs):
                shutil.rmtree(hd, ignore_errors=True)

    cards_html = []
    cat_counts: Dict[str, int] = {}
    lead_card_html = ""
    for idx, a in enumerate(articles):
        slug = a["slug"]
        cover = a.get("cover_image") or "/assets/img/og-banner.png"
        alt = a.get("cover_alt") or a["headline"]
        pub_iso = (a.get("publish_date") or today)[:10]
        cat_label = str(a.get("category_label") or "Resmi Duyuru").strip()
        cat_code = str(a.get("category") or "RESMI_HABER").strip()
        cat_counts[cat_label] = cat_counts.get(cat_label, 0) + 1

        from modules.content_hygiene import sanitize_public_source

        pub_sn, pub_inst, pub_url = sanitize_public_source(
            source_name=a.get("source_name") or "",
            institution=a.get("institution") or "",
            source_url=a.get("source_url") or "",
            title=a.get("headline") or "",
        )
        a = dict(a)
        a["source_name"] = pub_sn
        a["institution"] = pub_inst
        a["source_url"] = pub_url

        if idx == 0:
            lead_card_html = f"""
            <article class="news-lead-card apple-glass" data-cat="{esc(cat_label)}">
              <a href="/haber/{esc(slug)}/" class="news-lead-media">
                <img src="{esc(cover)}" alt="{esc(alt)}" class="news-lead-img" width="1200" height="675" fetchpriority="high" decoding="async">
              </a>
              <div class="news-lead-body">
                <span class="page-kicker">MANŞET • {esc(cat_label)}</span>
                <h2 class="news-lead-title"><a href="/haber/{esc(slug)}/">{esc(a['headline'])}</a></h2>
                <p class="news-lead-excerpt">{esc(a.get('excerpt', ''))}</p>
                <div class="news-lead-meta">
                  <span>{esc(pub_inst)}</span>
                  <span>•</span>
                  <span>{esc(a.get('publish_date_formatted', pub_iso))}</span>
                  <span>•</span>
                  <span>~{a.get('reading_time_min', 2)} dk okuma</span>
                </div>
                <div class="editorial-actions" style="margin-top:16px;">
                  <a href="/haber/{esc(slug)}/" class="btn-editorial-primary">Haberi Oku →</a>
                </div>
              </div>
            </article>
            """
        else:
            cards_html.append(f"""
            <article class="editorial-card apple-glass" data-cat="{esc(cat_label)}">
              <a href="/haber/{esc(slug)}/">
                <img src="{esc(cover)}" alt="{esc(alt)}" class="editorial-card-thumb" loading="lazy" decoding="async" width="1200" height="675">
              </a>
              <div class="editorial-card-body">
                <span class="editorial-card-cat">{esc(cat_label)} • {esc(pub_inst)}</span>
                <h2 class="editorial-card-title"><a href="/haber/{esc(slug)}/">{esc(a['headline'])}</a></h2>
                <p class="editorial-card-excerpt">{esc(a.get('excerpt', ''))}</p>
                <div class="editorial-card-footer">
                  <span>{esc(a.get('publish_date_formatted', pub_iso))}</span>
                  <a href="/haber/{esc(slug)}/" class="editorial-card-cta">Haberi Oku →</a>
                </div>
              </div>
            </article>
            """)

        # Önce aynı kategori / category_label haberleri, sonra en güncellerle 5'e tamamla
        same_cat_news = [
            x for x in articles
            if x["slug"] != slug and (x.get("category") == cat_code or x.get("category_label") == cat_label)
        ]
        other_news = [x for x in articles if x["slug"] != slug and x not in same_cat_news]
        related_news = (same_cat_news + other_news)[:5]
        rel_list = "".join(
            f'<li><a href="/haber/{esc(r["slug"])}/">{esc(r["headline"])}<small>{esc(sanitize_public_source(r.get("source_name",""), r.get("institution",""), r.get("source_url",""), r.get("headline",""))[1])} • {esc(r.get("publish_date_formatted",""))}</small></a></li>'
            for r in related_news
        )

        # Bağlamsal aktif ilanlar ve hesaplama araçları
        rel_jobs = _pick_related_jobs_for_news(a, open_jobs, job_slug_map, limit=4) if open_jobs and job_slug_map else []
        rel_tools = _pick_related_tools_for_news(a)
        related_block_html = ""
        rel_cards: List[str] = []
        for j_href, j_lbl, j_meta in rel_jobs:
            rel_cards.append(
                f'<li><a href="{esc(j_href)}"><strong>{esc(j_lbl)}</strong> — <small>{esc(j_meta)}</small></a></li>'
            )
        for t_href, t_lbl, t_desc in rel_tools:
            rel_cards.append(
                f'<li><a href="{esc(t_href)}"><strong>[ARAÇ] {esc(t_lbl)}</strong> — <small>{esc(t_desc)}</small></a></li>'
            )
        if rel_cards:
            related_block_html = (
                '<section class="callout-box" style="margin-top:22px;">'
                '<div class="callout-box-title">İlgili Aktif Kamu İlanları &amp; Hesaplama Araçları</div>'
                f'<ul>{"".join(rel_cards)}</ul>'
                '</section>'
            )

        src_btn = ""
        if pub_url:
            src_btn = f'<a href="{esc(pub_url)}" target="_blank" rel="noopener noreferrer nofollow" class="btn-editorial-primary">Resmi Kaynağa Git ({esc(pub_sn)}) ↗</a>'

        detail_body = f"""
        <nav class="breadcrumb-nav" aria-label="Konum">
          <a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span>
          <a href="/haberler/">Kamu Haberleri</a><span class="breadcrumb-sep">/</span>
          <span>{esc(a.get('category_label','Resmi Duyuru'))}</span>
        </nav>

        <div class="editorial-article-layout">
          <div>
            <section class="page-hero-card apple-glass">
              <span class="page-kicker">{esc(a.get('category_label','Resmi Duyuru'))}</span>
              <h1 class="page-h1">{esc(a['headline'])}</h1>
              <div class="article-meta-bar">
                <span class="article-meta-pill">Kurum: <strong>{esc(a.get('institution',''))}</strong></span>
                <span class="article-meta-pill">Tarih: <strong>{esc(a.get('publish_date_formatted', pub_iso))}</strong></span>
                <span class="article-meta-pill">Okuma: <strong>~{a.get('reading_time_min', 2)} dk</strong></span>
              </div>
            </section>

            <figure class="article-cover-wrap">
              <img src="{esc(cover)}" alt="{esc(alt)}" class="article-cover-img" width="1200" height="675" fetchpriority="high" decoding="async">
              <figcaption class="article-cover-caption">{esc(a.get('cover_credit','Kamu Personel Rehberi'))}</figcaption>
            </figure>

            <article class="article-body-card apple-glass prose">
              {a['body_html']}
              {related_block_html}
              <div class="callout-box" style="margin-top:24px;">
                <div class="callout-box-title">Editoryal Doğrulama ve Kaynak Notu</div>
                <p>Bu haber <strong>Kamu Personel Rehberi Editoryal Kurulu</strong> tarafından <strong>{esc(pub_sn)}</strong> ({esc(pub_inst)}) kaynaklı resmi bülten esas alınarak {esc(a.get('publish_date_formatted', pub_iso))} tarihinde teyit edilmiştir. İçerik yalnızca bilgilendirme amaçlıdır; maddi hata veya güncelleme bildirimi için <a href="/iletisim/">İletişim</a> ve yayın ilkelerimiz için <a href="/hakkimizda/">Hakkımızda</a> sayfalarını ziyaret edebilirsiniz.</p>
              </div>
              <div class="editorial-actions">
                {src_btn}
                <a href="/haberler/" class="btn-editorial-secondary">Tüm Kamu Haberleri</a>
              </div>
            </article>
          </div>

          <aside class="editorial-sidebar">
            <div class="sidebar-card apple-glass">
              <h3 class="sidebar-card-title">İlgili Resmi Duyurular</h3>
              <ul class="sidebar-list">{rel_list}</ul>
            </div>
            <div class="sidebar-card apple-glass">
              <h3 class="sidebar-card-title">Öne Çıkan Rehber &amp; Araçlar</h3>
              <ul class="sidebar-list">
                <li><a href="/araclar/">Tüm Hesaplama Araçları<small>KPSS, Maaş, İkramiye, 4/B, Derece</small></a></li>
                <li><a href="/araclar/memur-maas-hesaplama/">2027 Memur Maaş Hesaplama<small>HMB katsayıları &amp; zam oranı</small></a></li>
                <li><a href="/araclar/kpss-puan-hesaplama/">KPSS Puan Hesaplama<small>Ücretsiz Robot</small></a></li>
                <li><a href="/ilanlar/">İl &amp; Kategori İlan Dizini<small>Güncel açık kadrolar</small></a></li>
                <li><a href="/rehber/2026-kpss-4b-sozlesmeli-personel-alim-sartlari/">2026 KPSS 4/B Şartları<small>Sözleşmeli İstihdam</small></a></li>
              </ul>
            </div>
          </aside>
        </div>
        """

        pub_date_raw = str(a.get("publish_date") or today).strip()
        if re.match(r"^\d{4}-\d{2}-\d{2}$", pub_date_raw):
            pub_date_iso = f"{pub_date_raw}T09:00:00+03:00"
        else:
            pub_date_iso = pub_date_raw

        kw_parts: List[str] = [cat_label, pub_inst, "kamu haberleri"]
        for tok in re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşü0-9/-]{4,}", a["headline"]):
            if tok.lower() not in ("için", "olan", "olarak", "yılı", "dair", "hakkında", "göre"):
                kw_parts.append(tok)
            if len(kw_parts) >= 10:
                break
        wc_val = int(a.get("word_count") or 0) or len(re.sub(r"<[^>]+>", " ", a.get("body_html") or "").split())

        news_ld = {
            "@context": "https://schema.org",
            "@type": "NewsArticle",
            "headline": a["headline"][:110],
            "description": a.get("meta_description") or a.get("excerpt") or a["headline"],
            "inLanguage": "tr-TR",
            "articleSection": cat_label,
            "keywords": ", ".join(dict.fromkeys(kw_parts)),
            "wordCount": wc_val,
            "about": {
                "@type": "Thing",
                "name": pub_inst,
            },
            "speakable": {
                "@type": "SpeakableSpecification",
                "cssSelector": [".page-h1", ".article-body-card > p:first-of-type"],
            },
            "isAccessibleForFree": True,
            "image": [
                {
                    "@type": "ImageObject",
                    "url": f"{BASE_URL}{cover}",
                    "width": 1200,
                    "height": 675,
                }
            ],
            "datePublished": pub_date_iso,
            "dateModified": pub_date_iso,
            "author": {
                "@type": "Organization",
                "name": "Kamu Personel Rehberi Editoryal Kurulu",
                "url": f"{BASE_URL}/hakkimizda/",
            },
            "publisher": {
                "@type": "Organization",
                "name": "Kamu Personel Rehberi",
                "logo": {
                    "@type": "ImageObject",
                    "url": f"{BASE_URL}/assets/img/logo.png",
                    "width": 512,
                    "height": 512,
                },
            },
            "mainEntityOfPage": f"{BASE_URL}/haber/{slug}/",
        }
        news_breadcrumb_ld = build_breadcrumb_ld([
            ("Ana Sayfa", "/"),
            ("Kamu Haberleri", "/haberler/"),
            (a["headline"][:70], f"/haber/{slug}/"),
        ])
        article_meta = {
            "published_time": pub_date_iso,
            "modified_time": pub_date_iso,
            "section": cat_label,
        }
        write_html(
            website_dir,
            f"haber/{slug}/index.html",
            render_page_shell(
                title=_seo_title(a["headline"]),
                description=a.get("meta_description") or a.get("excerpt") or a["headline"],
                canonical_path=f"/haber/{slug}/",
                body_html=detail_body,
                og_type="article",
                og_image=cover,
                json_ld=[news_ld, news_breadcrumb_ld],
                active_nav="haberler",
                article_meta=article_meta,
            ),
        )
        urls.append((f"/haber/{slug}/", pub_iso, "0.8"))

    # Artık editorial_news.json'da olmayan eski/elenmiş haber sayfalarını temizle
    valid_haber_slugs = {a.get("slug") for a in articles if a.get("slug")}
    for h_base in [website_dir / "haber", ROOT_DIR / "docs" / "haber"]:
        if h_base.exists():
            for child in list(h_base.iterdir()):
                if child.is_dir() and child.name not in valid_haber_slugs:
                    shutil.rmtree(child, ignore_errors=True)

    # Haberler Dizin Sayfası (Manşet + Kategori Filtre Çubuğu + Modern Haber Odası Izgarası)
    sorted_cats = sorted(cat_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    filter_pills = [f'<button type="button" class="news-filter-pill is-active" data-filter="ALL">Tümü <span>{len(articles)}</span></button>']
    for cname, cnt in sorted_cats:
        filter_pills.append(
            f'<button type="button" class="news-filter-pill" data-filter="{esc(cname)}">{esc(cname)} <span>{cnt}</span></button>'
        )
    filter_js = """
    <script>
      (function(){
        var pills = document.querySelectorAll('.news-filter-pill');
        var cards = document.querySelectorAll('[data-cat]');
        pills.forEach(function(btn){
          btn.addEventListener('click', function(){
            var f = btn.getAttribute('data-filter');
            pills.forEach(function(b){ b.classList.remove('is-active'); });
            btn.classList.add('is-active');
            cards.forEach(function(el){
              el.style.display = (f === 'ALL' || el.getAttribute('data-cat') === f) ? '' : 'none';
            });
          });
        });
      })();
    </script>
    """
    news_index_body = f"""
    <nav class="breadcrumb-nav" aria-label="Konum"><a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span><span>Kamu Haberleri</span></nav>
    <section class="page-hero-card apple-glass">
      <span class="page-kicker">TEYİTLİ KAMU HABER ODASI • {len(articles)} GÜNCEL HABER</span>
      <h1 class="page-h1">Güncel Kamu Haberleri ve Resmi Duyurular</h1>
      <p class="page-lead">ÖSYM, Millî Eğitim Bakanlığı, Sağlık Bakanlığı, İŞKUR, YÖK, SGK, TOKİ ve Resmî Gazete kaynaklarından derlenen; yalnızca memur, sözleşmeli personel, kamu işçisi ve adayları ilgilendiren doğrulanmış haber arşivi.</p>
    </section>
    {lead_card_html}
    <div class="news-filter-bar" role="tablist" aria-label="Haber Kategorileri">
      {"".join(filter_pills)}
    </div>
    <section class="editorial-grid">
      {"".join(cards_html) if cards_html else '<p>Güncel resmi haberler hazırlanıyor...</p>'}
    </section>
    {filter_js}
    """
    news_index_ld = [
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": "Güncel Kamu Haberleri ve Resmi Duyurular",
            "description": "ÖSYM, MEB, Sağlık Bakanlığı, İŞKUR, YÖK, SGK, TOKİ ve Resmî Gazete kaynaklı teyitli atama, sınav ve personel haberleri.",
            "url": f"{BASE_URL}/haberler/",
            "inLanguage": "tr-TR",
            "dateModified": today,
            "numberOfItems": len(articles),
        },
        build_breadcrumb_ld([("Ana Sayfa", "/"), ("Kamu Haberleri", "/haberler/")]),
    ]
    write_html(
        website_dir,
        "haberler/index.html",
        render_page_shell(
            title="Güncel Kamu Haberleri ve Resmi Duyurular | KPR",
            description="ÖSYM, MEB, Sağlık Bakanlığı, İŞKUR, YÖK, SGK, TOKİ ve Resmî Gazete kaynaklı teyitli atama, sınav ve personel haberleri.",
            canonical_path="/haberler/",
            body_html=news_index_body,
            json_ld=news_index_ld,
            active_nav="haberler",
        ),
    )
    urls.append(("/haberler/", today, "0.9"))
    return urls


# =============================================================================
# 4. EN GÜNCEL AÇIK & DOĞRULANMIŞ İLAN DETAY SAYFALARI (/ilan/<slug>/)
# =============================================================================
def _format_tr_date(dt: Optional[datetime] = None) -> str:
    d = dt or datetime.now()
    return f"{d.day} {TR_MONTHS_LIST[d.month - 1]} {d.year}"


def _smart_job_title_and_pos(job: Dict[str, Any]) -> Tuple[str, str, str]:
    """Vague ('...Rektörlüğünden') başlıkları kadro unvanlarıyla anlamlı H1 ve pozisyon adına dönüştürür."""
    inst = (job.get("institution") or "Kamu Kurumu").strip()
    raw_pos = (job.get("position") or "").strip()
    raw_title = (job.get("title") or "").strip()
    req_v2 = job.get("req_v2") or {}
    positions = req_v2.get("positions") or []

    unique_unvans: List[str] = []
    for p in positions:
        u = str(p.get("unvan") or "").strip()
        if u and u not in unique_unvans and not _VAGUE_TITLE_RE.search(u):
            unique_unvans.append(u)

    def _is_vague(txt: str) -> bool:
        if not txt or len(txt) < 6:
            return True
        if txt.lower() == inst.lower():
            return True
        return bool(_VAGUE_TITLE_RE.search(txt))

    if not _is_vague(raw_pos):
        smart_pos = raw_pos
    elif unique_unvans:
        if len(unique_unvans) == 1:
            smart_pos = unique_unvans[0]
        elif len(unique_unvans) == 2:
            smart_pos = f"{unique_unvans[0]} ve {unique_unvans[1]}"
        else:
            smart_pos = f"{unique_unvans[0]}, {unique_unvans[1]} ve Diğer Kadrolar"
    else:
        cat_name = (job.get("category") or "Kamu Personeli").strip()
        regime = (req_v2.get("employment_regime") or "").upper()
        if regime == "AKADEMIK" or job.get("category_slug") == "akademik":
            smart_pos = "Öğretim Üyesi ve Akademik Personel Alımı"
        elif regime == "4B_SOZLESMELI":
            smart_pos = "4/B Sözleşmeli Personel Alımı"
        elif regime == "375_BILISIM":
            smart_pos = "Sözleşmeli Bilişim Personeli Alımı"
        elif regime == "4D_ISCI":
            smart_pos = "Sürekli İşçi Alımı"
        else:
            smart_pos = f"{cat_name} Alımı"

    if not _is_vague(raw_title):
        smart_title = raw_title
    else:
        smart_title = f"{inst} — {smart_pos}"
        if "alım" not in smart_title.lower() and "sınav" not in smart_title.lower() and "ilan" not in smart_title.lower():
            smart_title += " İlanı"

    quota_disp = (job.get("quota_display") or "").strip()
    if (not quota_disp or quota_disp == "Resmi Kılavuzda") and positions:
        pos_sum = sum(int(p.get("adet") or 0) for p in positions if str(p.get("adet") or "").isdigit())
        if pos_sum > 0:
            quota_disp = f"{pos_sum} Kadro"
    if not quota_disp:
        tp = int(job.get("total_positions") or 1)
        quota_disp = f"{tp} Kadro" if tp > 0 else "Resmi Kılavuzda"

    return smart_title, smart_pos, quota_disp


def _build_regime_guidance_html(job: Dict[str, Any], inst: str, smart_pos: str) -> str:
    req_v2 = job.get("req_v2") or {}
    regime_code = str(req_v2.get("employment_regime") or "").upper().strip()
    matrix_entry = EMPLOYMENT_REGIME_MATRIX.get(regime_code)
    if matrix_entry:
        return (
            f"<h2>İstihdam Rejimi ve Özlük Hakları Analizi ({esc(matrix_entry['label'])})</h2>"
            f"<p>Bu ilanda yer alan <strong>{esc(smart_pos)}</strong> pozisyonu, "
            f"<strong>{esc(matrix_entry['legal_basis'])}</strong> kapsamında yürütülmektedir. "
            f"{esc(matrix_entry['summary'])}</p>"
            f"<ul>"
            f"<li><strong>Kadro Güvencesi ve Statü:</strong> {esc(matrix_entry['job_security'])}</li>"
            f"<li><strong>Kurumlar Arası Nakil / Tayin:</strong> {esc(matrix_entry['transfer_right'])}</li>"
            f"<li><strong>Mali Haklar ve Ücret Yapısı:</strong> {esc(matrix_entry['salary_level'])}</li>"
            f"<li><strong>İstifa ve Yaptırım Kuralı:</strong> {esc(matrix_entry['resignation_ban'])}</li>"
            f"</ul>"
        )
    if regime_code == "KPSS_A" or req_v2.get("track") == "KPSS_A_KARIYER":
        return (
            f"<h2>Kariyer Meslek ve Sınav Statüsü Analizi</h2>"
            f"<p><strong>{esc(inst)}</strong> bünyesindeki <strong>{esc(smart_pos)}</strong> alımı, "
            f"A Grubu (Kariyer Meslek) kadrolar kapsamında yarışma sınavı esasına göre yürütülmektedir. "
            f"Adaylar önce ilgili KPSS-A puan türünden (genellikle ilk 4 veya 5 katı kontenjan sınırı içinde) sıralamaya tabi tutulur; "
            f"ardından kurum tarafından düzenlenen yazılı alan sınavı ve/veya sözlü mülakat aşamalarını başarıyla tamamlamaları gerekir.</p>"
            f"<ul>"
            f"<li><strong>Stajyer / Yardımcılık Dönemi:</strong> A Grubu kadrolara atananlar genellikle 3 yıllık yardımcılık/stajyerlik ve yeterlik sınavı sürecine tabidir.</li>"
            f"<li><strong>Yaş ve Özel Şartlar:</strong> Yarışma sınavının yapıldığı yılın Ocak ayının birinci günü itibarıyla 35 yaşını doldurmamış olma şartı çoğu A Grubu yönetmeliğinde esastır.</li>"
            f"</ul>"
        )
    if regime_code == "AKADEMIK" or job.get("category_slug") == "akademik":
        return (
            f"<h2>Akademik İstihdam ve 2547 Sayılı Kanun Değerlendirmesi</h2>"
            f"<p><strong>{esc(inst)}</strong> tarafından ilan edilen <strong>{esc(smart_pos)}</strong> kadroları "
            f"2547 sayılı Yükseköğretim Kanunu ile Öğretim Üyeliğine Yükseltilme ve Atanma Yönetmeliği hükümlerine göre değerlendirilir. "
            f"Adayların üniversite senatosu tarafından belirlenmiş asgari akademik yayın/puan kriterlerini ve yabancı dil (YÖKDİL/YDS) taban şartlarını başvuru dosyasında belgelendirmesi zorunludur.</p>"
        )
    return (
        f"<h2>Statü ve Başvuru Değerlendirmesi</h2>"
        f"<p><strong>{esc(inst)}</strong> bünyesindeki <strong>{esc(smart_pos)}</strong> alımı kamu personel mevzuatı ve ilanda yayımlanan özel yönetmelik hükümleri çerçevesinde gerçekleştirilecektir. "
        f"Adayların başvuru tarihleri içinde mezuniyet, varsa KPSS taban puanı ve ek belge yükümlülüklerini eksiksiz ibraz etmeleri gerekmektedir.</p>"
    )


def _build_positions_table_html(positions: List[Dict[str, Any]], inst: str) -> str:
    if not positions:
        return ""
    total_cnt = sum(int(p.get("adet") or 0) for p in positions if str(p.get("adet") or "").isdigit())
    sample_names = [str(p.get("unvan") or "").strip() for p in positions[:4] if p.get("unvan")]
    rows_html: List[str] = []
    for idx, p in enumerate(positions[:25], 1):
        unvan = str(p.get("unvan") or "Kadro").strip()
        adet = p.get("adet")
        adet_str = f"{adet} Kişi" if adet else "Kılavuzda"
        edu_key = str(p.get("education_level") or "").lower().strip()
        edu_str = _EDU_LABEL_TR.get(edu_key, edu_key.title() if edu_key else "Belirtilmiştir")
        depts = [str(d).strip() for d in (p.get("departments") or []) if str(d).strip()]
        if p.get("accepts_any_department"):
            dept_txt = "Herhangi bir bölüm mezunu"
        elif depts:
            dept_txt = ", ".join(depts[:5]) + (" vd." if len(depts) > 5 else "")
        else:
            dept_txt = "Kılavuzdaki ilgili bölümler"
        dept_html = esc(dept_txt)
        osym_codes = [str(c).strip() for c in (p.get("osym_codes") or []) if str(c).strip()]
        osym_labels = [f"{c} ({_OSYM_TITLE_BY_CODE[c]})" if c in _OSYM_TITLE_BY_CODE else c for c in osym_codes[:3]]
        if osym_labels:
            dept_html += f'<span class="pos-osym-sub">ÖSYM Kodu: {esc(", ".join(osym_labels))}</span>'

        score_parts: List[str] = []
        st = p.get("score_type")
        mk = p.get("min_kpss")
        if st and st != "OZEL":
            score_parts.append(f"{st}" + (f" ≥ {mk}" if mk else ""))
        elif mk:
            score_parts.append(f"KPSS ≥ {mk}")
        if p.get("yds_min_score"):
            score_parts.append(f"YDS ≥ {p['yds_min_score']}")
        if p.get("max_age"):
            score_parts.append(f"En fazla {p['max_age']} yaş")
        notes = [str(n).strip() for n in (p.get("special_notes") or []) if str(n).strip()]
        if notes:
            score_parts.append(notes[0][:110])
        note_html = " • ".join(esc(x) for x in score_parts) if score_parts else "Resmi kılavuz genel ve özel şartları"

        rows_html.append(
            f"<tr>"
            f'<td data-label="Kadro / Unvan"><strong>{idx}. {esc(unvan)}</strong></td>'
            f'<td data-label="Kontenjan">{esc(adet_str)}</td>'
            f'<td data-label="Öğrenim &amp; Bölüm / Kod"><strong>{esc(edu_str)}</strong><br><small>{dept_html}</small></td>'
            f'<td data-label="Puan &amp; Özel Koşullar">{note_html}</td>'
            f"</tr>"
        )
    extra_note = (
        f"<p><small>Not: Tabloda ilk 25 pozisyon satırı gösterilmektedir; ilanda toplam {len(positions)} farklı kadro kalemi bulunmaktadır.</small></p>"
        if len(positions) > 25
        else ""
    )
    intro_names = ", ".join(esc(x) for x in sample_names)
    return f"""
    <h2>Kadro Dağılımı ve Nitelik Tablosu</h2>
    <p><strong>{esc(inst)}</strong> resmi PDF kılavuzundan ayrıştırılan verilere göre bu alımda {f'toplam <strong>{total_cnt}</strong> kontenjan için ' if total_cnt > 0 else ''}<strong>{len(positions)}</strong> kadro grubu ({intro_names}) yer almaktadır:</p>
    <div class="table-scroll-wrap">
      <table class="comparison-table">
        <thead>
          <tr>
            <th>Kadro / Unvan</th>
            <th>Kontenjan</th>
            <th>Öğrenim &amp; Bölüm / Kod</th>
            <th>Puan &amp; Özel Koşullar</th>
          </tr>
        </thead>
        <tbody>
          {"".join(rows_html)}
        </tbody>
      </table>
    </div>
    {extra_note}
    """


def _build_eligibility_and_certs_html(job: Dict[str, Any], edu_disp: str, kpss_disp: str) -> str:
    req_v2 = job.get("req_v2") or {}
    edu_list = req_v2.get("education_allowed") or job.get("inferred_education") or []
    edu_labels = [_EDU_LABEL_TR.get(str(e).lower().strip(), str(e)) for e in edu_list if e]
    edu_text = ", ".join(dict.fromkeys(edu_labels)) if edu_labels else edu_disp

    items: List[str] = [
        f"<strong>Öğrenim Düzeyi:</strong> {esc(edu_text)} mezunu olmak ve mezuniyetini son başvuru tarihi itibarıyla belgelendirmek (yurt dışı mezuniyetlerde YÖK denklik belgesi zorunludur).",
        f"<strong>KPSS / Sınav Puanı Şartı:</strong> {esc(kpss_disp)}. Taban puanı aşmak tek başına atanma hakkı doğurmaz; ilan türüne göre merkezi sıralama veya sözlü/uygulamalı sınav başarı sırası esas alınır.",
    ]

    age_rule = req_v2.get("age_rule") or {}
    max_age = age_rule.get("max_age") or job.get("inferred_max_age")
    min_age = age_rule.get("min_age")
    if max_age:
        basis_txt = "sınavın/ilanın yapıldığı yılın Ocak ayının 1'i itibarıyla" if age_rule.get("basis") == "jan1" else "başvuru tarihi itibarıyla"
        items.append(f"<strong>Yaş Şartı:</strong> {basis_txt} <strong>{esc(max_age)} yaşını doldurmamış</strong> olmak (ve en az 18 yaşını tamamlamış bulunmak).")
    elif min_age:
        items.append(f"<strong>Yaş Şartı:</strong> En az {esc(min_age)} yaşını doldurmuş olmak.")

    yds = req_v2.get("yds") or {}
    if yds.get("required") or yds.get("min_score") or yds.get("min_level"):
        score_part = f" en az {yds['min_score']} puan" if yds.get("min_score") else ""
        lvl_part = f" ({yds['min_level']} düzeyi)" if yds.get("min_level") else ""
        items.append(f"<strong>Yabancı Dil (YDS / e-YDS) Şartı:</strong> ÖSYM tarafından yapılan YDS veya denkliği kabul edilen uluslararası dil sınavından{esc(score_part)}{esc(lvl_part)} almış olmak.")

    gender = req_v2.get("gender")
    if gender in ("E", "K", "erkek", "kadin", "Erkek", "Kadın"):
        g_lbl = "Erkek adaylar" if str(gender).lower().startswith(("e",)) else "Kadın adaylar"
        items.append(f"<strong>Cinsiyet / Kadro Özelliği:</strong> İlgili kadronun görevin niteliği gereği <strong>{g_lbl}</strong> için ayrılmış şartlarını karşılamak.")

    if req_v2.get("has_interview"):
        items.append("<strong>Mülakat / Uygulamalı Sınav Aşaması:</strong> Evrak incelemesi ve KPSS puan sıralamasının ardından adaylar ilan edilen kontenjanın katı oranında sözlü veya uygulamalı sınava davet edilecektir.")

    if req_v2.get("is_nationwide"):
        items.append("<strong>Görev Yeri Kapsamı:</strong> İlan Türkiye geneli veya kurumun belirlediği merkez/taşra teşkilatı birimleri için geçerlidir.")
    elif req_v2.get("cities"):
        cities_txt = ", ".join(str(c) for c in req_v2["cities"][:6])
        items.append(f"<strong>Görev İli / Bölge:</strong> Atamalar <strong>{esc(cities_txt)}</strong> il sınırları içindeki birimlere yapılacaktır.")

    items.extend([
        "<strong>657 DMK Genel Koşulları:</strong> Türkiye Cumhuriyeti vatandaşı olmak, kamu haklarından mahrum bulunmamak, kasten işlenen bir suçtan bir yıl veya daha fazla hapis cezasına mahkûm olmamak ve güvenlik soruşturması ile arşiv araştırmasından olumlu sonuç almak.",
        "<strong>Askerlik ve Sağlık Durumu:</strong> Erkek adaylar için askerlikle ilişiği bulunmamak (yapmış, muaf veya tecilli olmak) ve görevini devamlı yapmasına engel olabilecek akıl hastalığı veya sağlık engeli bulunmamak.",
    ])

    # Sertifika koçluk blokları (COACHING_ACTION_GUIDES)
    cert_blocks: List[str] = []
    certs = req_v2.get("certs_required") or []
    seen_codes = set()
    for c_obj in certs:
        code = str(c_obj.get("code") or "").strip() if isinstance(c_obj, dict) else str(c_obj).strip()
        if not code or code in seen_codes:
            continue
        seen_codes.add(code)
        guide = COACHING_ACTION_GUIDES.get(code)
        title_c = _OSYM_TITLE_BY_CODE.get(code, f"ÖSYM {code} Nitelik Kodu")
        if guide:
            steps_li = "".join(f"<li>{esc(s)}</li>" for s in (guide.get("steps") or [])[:3])
            cert_blocks.append(
                f"<div class=\"callout-box\" style=\"margin:14px 0;\">"
                f"<div class=\"callout-box-title\">Belge / Sertifika Rehberi: {esc(code)} — {esc(title_c)}</div>"
                f"<p><strong>Yetkili Kurum:</strong> {esc(guide.get('authority',''))} • <strong>Tahmini Süre:</strong> {esc(guide.get('weeks',''))} • <strong>Maliyet Bandı:</strong> {esc(guide.get('cost_band',''))}</p>"
                f"<ul>{steps_li}</ul>"
                f"<p><small>İpucu: {esc(guide.get('tip',''))}</small></p>"
                f"</div>"
            )
        else:
            cert_blocks.append(f"<p><strong>İstenen Nitelik Kodu ({esc(code)}):</strong> {esc(title_c)}</p>")

    return (
        "<h2>Kimler Başvurabilir? (Başvuru Şartları Kontrol Listesi)</h2>"
        f"<ul>{''.join(f'<li>{it}</li>' for it in items)}</ul>"
        f"{''.join(cert_blocks)}"
    )


def _build_channel_steps_html(channel: str, dates: str, source_name: str, inst: str) -> str:
    ch = (channel or "").lower().strip()
    is_guide_dates = (dates or "").strip() == "Resmi Kılavuzda"
    dates_phrase = (
        "resmî kılavuzda belirtilen başvuru tarihleri arasında"
        if is_guide_dates
        else f"<strong>{esc(dates)}</strong> tarihleri arasında"
    )
    dates_range_phrase = (
        "resmî kılavuzda belirtilen başvuru aralığında"
        if is_guide_dates
        else f"<strong>{esc(dates)}</strong> aralığında"
    )
    if ch == "kariyer_kapisi":
        return (
            "<h2>Kariyer Kapısı Üzerinden Adım Adım Başvuru Süreci</h2>"
            f"<p><strong>{esc(inst)}</strong> ilanına başvurular {dates_phrase} yalnızca dijital ortamda <strong>e-Devlet / Kariyer Kapısı Kamu İşe Alım Platformu</strong> üzerinden alınmaktadır. Şahsen, kargo veya e-posta yoluyla gönderilen evraklar işleme alınmaz.</p>"
            "<ol>"
            "<li><strong>e-Devlet Girişi:</strong> <em>isealimkariyerkapisi.cbiko.gov.tr</em> adresine T.C. Kimlik Numaranız ve e-Devlet şifrenizle oturum açın.</li>"
            "<li><strong>Otomatik Veri Teyidi:</strong> Sistem; mezuniyet (YÖKSİS), KPSS puanı, askerlik ve adli sicil kayıtlarınızı otomatik çeker. Bilgilerinizde eksiklik varsa ilgili kurumdan güncelleme yaptırın.</li>"
            "<li><strong>Ek Belge Yükleme ve Onay:</strong> İlana özel istenen sertifika, transkript veya dilekçeyi PDF olarak yükleyip başvuru özet formunu <em>Başvuruyu Tamamla</em> butonuyla onaylayın. Detaylar için <a href=\"/rehber/kariyer-kapisi-basvuru-rehberi-adim-adim/\">Kariyer Kapısı Başvuru Rehberi</a> sayfasını inceleyebilirsiniz.</li>"
            "</ol>"
        )
    if ch == "iskur":
        return (
            "<h2>İŞKUR Üzerinden İşçi Alımı Başvuru Süreci</h2>"
            f"<p>Bu alım {dates_phrase} Türkiye İş Kurumu (İŞKUR) e-Şube portalı veya ALO 170 / İŞKUR il müdürlükleri aracılığıyla yürütülmektedir.</p>"
            "<ol>"
            "<li><strong>İŞKUR Kaydı:</strong> <em>esube.iskur.gov.tr</em> adresinden İş Arayan girişi yaparak öğrenim ve iletişim bilgilerinizi güncelleyin.</li>"
            "<li><strong>İlan Arama ve Başvuru:</strong> Kamu İş İlanları sekmesinden ilanı bularak ikamet veya öğrenim şartını sağladığınız tek meslek koluna başvurun.</li>"
            f"<li><strong>Kura ve Evrak Teslimi:</strong> Başvuru sonrası noter kurası ve belge kontrol takvimini <strong>{esc(inst)}</strong> resmi duyurularından takip edin.</li>"
            "</ol>"
        )
    if ch == "osym_ais":
        return (
            "<h2>ÖSYM Aday İşlemleri Sistemi (AİS) Tercih Süreci</h2>"
            f"<p>Merkezi yerleştirme veya ÖSYM üzerinden yürütülen bu süreçte işlemler {dates_range_phrase} <em>ais.osym.gov.tr</em> adresi üzerinden yapılır. Adayların tercih yapmadan önce <a href=\"/rehber/osym-merkezi-atama-tercih-stratejisi-ve-nitelik-kodlari/\">ÖSYM Nitelik Kodları ve Tercih Rehberi</a> içeriğini incelemeleri önerilir.</p>"
        )
    return (
        "<h2>Resmi Başvuru Kanalı ve Evrak Hazırlığı</h2>"
        f"<p>Adayların başvurularını {dates_phrase} <strong>{esc(inst)}</strong> resmi internet sitesi veya <strong>{esc(source_name)}</strong> duyuru metninde belirtilen başvuru adresi üzerinden tamamlamaları gerekmektedir. Başvuru dilekçesi, nüfus kimlik belgesi fotokopisi, barkodlu e-Devlet mezuniyet belgesi, KPSS sonuç çıktısı (ilgiliyse) ve adli sicil kaydı gibi evrakların son başvuru tarihinden önce hazır edilmesi gecikmeleri önler.</p>"
    )


def build_top_job_pages(
    website_dir: Path,
    limit: int = 40,
    active_city_slugs: Optional[Set[str]] = None,
    active_cat_slugs: Optional[Set[str]] = None,
) -> Tuple[List[Tuple[str, str, str]], Dict[int, str]]:
    jobs_path = website_dir / "data" / "jobs.json"
    today = datetime.now().strftime("%Y-%m-%d")
    urls: List[Tuple[str, str, str]] = []
    job_slug_map: Dict[int, str] = {}
    if not jobs_path.exists():
        return urls, job_slug_map

    jobs_data = json.loads(jobs_path.read_text(encoding="utf-8"))
    all_raw_jobs = jobs_data.get("jobs", [])

    # Sadece süresi dolmamış, iptal olmayan ve PDF/pozisyon verisi doğrulanmış zengin ilanları seç
    candidates = [
        j
        for j in all_raw_jobs
        if not j.get("is_cancellation")
        and j.get("status") != "SÜRESİ DOLDU"
        and (j.get("pdf_verified") or (j.get("req_v2") or {}).get("positions"))
    ]

    # Öncelik: akademik olmayan doğrulanmış + pozisyon tablosu olan + doğrulanmış tarihli + yüksek kontenjanlı + güncel ilanlar
    candidates = [c for c in candidates if not c.get("is_non_recruitment")]
    candidates.sort(
        key=lambda x: (
            1 if x.get("category_slug") != "akademik" else 0,
            1 if x.get("date_verified") else 0,
            1 if (x.get("positions_count") or len((x.get("req_v2") or {}).get("positions") or [])) > 0 else 0,
            1 if x.get("pdf_verified") else 0,
            int(x.get("total_positions") or 0),
            int(x.get("sort_key") or 0),
        ),
        reverse=True,
    )
    selected = candidates[:limit]

    # Çapraz linkleme için önce slug ve akıllı başlıkları hazırla
    prepared: List[Dict[str, Any]] = []
    seen_slugs = set()
    for job in selected:
        inst = (job.get("institution") or "Kamu Kurumu").strip()
        smart_title, smart_pos, quota_disp = _smart_job_title_and_pos(job)
        j_id = job.get("id")
        base_slug = slugify(f"{inst}-{smart_pos}-{j_id}", max_len=78)
        if base_slug in seen_slugs:
            continue
        seen_slugs.add(base_slug)
        detail_path = f"/ilan/{base_slug}/"
        if j_id is not None:
            job_slug_map[int(j_id)] = detail_path
        prepared.append({
            "job": job,
            "inst": inst,
            "smart_title": smart_title,
            "smart_pos": smart_pos,
            "quota_disp": quota_disp,
            "slug": base_slug,
            "detail_path": detail_path,
        })

    for idx, item in enumerate(prepared):
        job = item["job"]
        inst = item["inst"]
        title = item["smart_title"]
        pos = item["smart_pos"]
        quota_disp = item["quota_disp"]
        base_slug = item["slug"]
        j_id = job.get("id")

        city = job.get("city") or "Türkiye Geneli"
        _raw_edu = str(job.get("education_level") or "").strip()
        edu = _raw_edu if (_raw_edu and "Belirtilmiştir" not in _raw_edu) else "Resmi Kılavuzda"
        _raw_kpss = str(job.get("kpss_requirement") or "").strip()
        kpss = _raw_kpss if (_raw_kpss and "Belirtilmiştir" not in _raw_kpss) else "Resmi Kılavuzda"
        dates = job.get("date_interval") or job.get("end_date_str") or "Resmi Kılavuzda"
        source_name = job.get("source_name") or "Resmi Kamu Portalı"
        pdf_url = job.get("pdf_url") or ""
        source_url = job.get("source_url") or ""
        cat = job.get("category") or "Kamu Personeli"
        req_v2 = job.get("req_v2") or {}
        pdf_summary = (job.get("pdf_summary") or "").strip()
        positions = req_v2.get("positions") or []
        channel = req_v2.get("application_channel") or ""
        regime_code = str(req_v2.get("employment_regime") or "").upper().strip()
        regime_label = (EMPLOYMENT_REGIME_MATRIX.get(regime_code) or {}).get("label") or regime_code or cat

        action_btns = []
        if pdf_url:
            href = pdf_url if pdf_url.startswith("http") else f"/{pdf_url.lstrip('/')}"
            action_btns.append(f'<a href="{esc(href)}" target="_blank" rel="noopener noreferrer" class="btn-editorial-primary">Resmi PDF Kılavuzunu Aç ↗</a>')
        if source_url:
            action_btns.append(f'<a href="{esc(source_url)}" target="_blank" rel="noopener noreferrer nofollow" class="btn-editorial-secondary">Resmi İlan Kaynağı ({esc(source_name)}) ↗</a>')

        # Benzer 4 açık ilan çapraz linkleri
        same_cat = [p for p in prepared if p["slug"] != base_slug and p["job"].get("category_slug") == job.get("category_slug")]
        other_cat = [p for p in prepared if p["slug"] != base_slug and p["job"].get("category_slug") != job.get("category_slug")]
        related_items = (same_cat + other_cat)[:4]
        related_links_html = "".join(
            f'<li><a href="{esc(r["detail_path"])}">{esc(r["smart_title"])}<small>{esc(r["quota_disp"])} • {esc(r["job"].get("end_date_str") or "Açık İlan")}</small></a></li>'
            for r in related_items
        )

        summary_block = (
            f"<p>{esc(pdf_summary)}</p>"
            if pdf_summary
            else f"<p><strong>{esc(inst)}</strong> tarafından <strong>{esc(source_name)}</strong> üzerinden yayımlanan resmi duyuruya göre <strong>{esc(pos)}</strong> pozisyonu için toplam <strong>{esc(quota_disp)}</strong> alım gerçekleştirilecektir.</p>"
        )

        positions_table_html = _build_positions_table_html(positions, inst)
        regime_html = _build_regime_guidance_html(job, inst, pos)
        eligibility_html = _build_eligibility_and_certs_html(job, edu, kpss)
        channel_steps_html = _build_channel_steps_html(channel, dates, source_name, inst)

        # Aktif il ve kategori hub eşleşmeleri
        job_city_slugs = extract_job_city_slugs(job)
        matched_city_hub = next(
            (cs for cs in job_city_slugs if active_city_slugs and cs in active_city_slugs and cs in TURKEY_PROVINCES),
            None,
        )
        matched_cat_hub = None
        if active_cat_slugs:
            for spec in CATEGORY_HUB_SPECS:
                if spec["slug"] in active_cat_slugs and _match_portal_cat(job, spec["portal_cat"]):
                    matched_cat_hub = spec
                    break

        hub_sidebar_li: List[str] = [
            '<li><a href="/araclar/">Tüm Hesaplama Araçları<small>5 ücretsiz kamu mevzuatı aracı</small></a></li>',
            '<li><a href="/araclar/memur-maas-hesaplama/">2027 Memur Maaş Hesaplama<small>HMB katsayıları &amp; net maaş</small></a></li>',
            '<li><a href="/araclar/kpss-puan-hesaplama/">KPSS Puan Hesaplama Robotu<small>P3, P93, P94</small></a></li>',
        ]
        if matched_city_hub:
            c_disp = TURKEY_PROVINCES[matched_city_hub]
            hub_sidebar_li.append(
                f'<li><a href="/ilanlar/{esc(matched_city_hub)}/">{esc(c_disp)} Kamu İlanları<small>İldeki tüm açık alımlar</small></a></li>'
            )
        if matched_cat_hub:
            hub_sidebar_li.append(
                f'<li><a href="/kategori/{esc(matched_cat_hub["slug"])}/">{esc(matched_cat_hub["short_name"])}<small>Kategorideki tüm ilanlar</small></a></li>'
            )
        hub_sidebar_li.append('<li><a href="/ilanlar/">İl &amp; Kategori İlan Dizini<small>Tüm şehirler ve mezuniyetler</small></a></li>')

        if matched_city_hub:
            bc_mid_name = f"{TURKEY_PROVINCES[matched_city_hub]} İlanları"
            bc_mid_url = f"/ilanlar/{matched_city_hub}/"
        else:
            bc_mid_name = "İl & Kategori İlanları"
            bc_mid_url = "/ilanlar/"

        pos_suffix = (
            "kapsamındaki"
            if re.search(r"(duyurusu|ilan[ıi]|al[ıi]m[ıi]|s[ıi]nav[ıi])\.?$", pos.strip(), re.I)
            else "alımına ilişkin"
        )
        job_body = f"""
        <nav class="breadcrumb-nav" aria-label="Konum">
          <a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span>
          <a href="{esc(bc_mid_url)}">{esc(bc_mid_name)}</a><span class="breadcrumb-sep">/</span>
          <span>{esc(inst)}</span>
        </nav>

        <div class="editorial-article-layout">
          <div>
            <section class="page-hero-card apple-glass">
              <span class="page-kicker">{esc(cat)} • TEYİTLİ RESMİ İLAN</span>
              <h1 class="page-h1">{esc(title)}</h1>
              <p class="page-lead"><strong>{esc(inst)}</strong> bünyesinde istihdam edilmek üzere yayımlanan <strong>{esc(pos)}</strong> {pos_suffix} kadro dağılımı, öğrenim ve KPSS şartları ile adım adım başvuru rehberi.</p>
            </section>

            <section class="article-body-card apple-glass prose">
              <div class="job-meta-grid">
                <div class="job-meta-box"><div class="job-meta-label">Kontenjan</div><div class="job-meta-val">{esc(quota_disp)}</div></div>
                <div class="job-meta-box"><div class="job-meta-label">Başvuru Tarihleri</div><div class="job-meta-val">{esc(dates)}</div></div>
                <div class="job-meta-box"><div class="job-meta-label">KPSS Şartı</div><div class="job-meta-val">{esc(kpss)}</div></div>
                <div class="job-meta-box"><div class="job-meta-label">Statü &amp; Şehir</div><div class="job-meta-val">{esc(regime_label)} • {esc(city)}</div></div>
                {f'<div class="job-meta-box"><div class="job-meta-label">Başvuru Şekli</div><div class="job-meta-val">{esc(job.get("application_method"))}</div></div>' if job.get("application_method") else ''}
                {f'<div class="job-meta-box"><div class="job-meta-label">Sınav / Kura Tarihi</div><div class="job-meta-val">{esc(job.get("exam_date_str"))}</div></div>' if job.get("exam_date_str") else ''}
              </div>

              <h2>İlan Özeti ve Resmi Kılavuz Analizi</h2>
              {summary_block}
              <p>Yayımlanan resmi ilana göre <strong>{esc(inst)}</strong> kadrolarında <strong>{esc(quota_disp)}</strong> kontenjan açılmıştır. Başvuru yapacak adayların eğitim düzeyinin <strong>{esc(edu)}</strong>, puan/sınav şartının ise <strong>{esc(kpss)}</strong> kriterine uygun olması beklenmektedir. Tüm değerlendirme ve yerleştirme süreçleri <strong>{esc(source_name)}</strong> kaynaklı resmi ilan metnine dayanmaktadır.</p>

              {positions_table_html}
              {regime_html}
              {eligibility_html}
              {channel_steps_html}

              <div class="callout-box">
                <div class="callout-box-title">Adaylar İçin Kritik Editör Notu</div>
                <p><strong>{esc(inst)}</strong> alımında {("resmi kılavuzda belirtilen başvuru süresi" if dates == "Resmi Kılavuzda" else f"başvuru penceresi (<strong>{esc(dates)}</strong>)")} kapanmadan önce resmi PDF kılavuzundaki özel nitelik kodlarını, belge formatlarını ve olası değişiklik duyurularını kontrol ediniz.{f' Resmi kılavuz doğrulama kaynağı: <strong>{esc({"pdf_explicit_range": "Resmi PDF İlan Kılavuzu", "pdf_explicit_deadline": "Resmi PDF İlan Kılavuzu", "pdf_relative_duration": "Resmi PDF İlan Kılavuzu", "sbb_portal_listing": "SBB Kamu İlan Portalı", "iskur_table": "İŞKUR Kamu İlan Tablosu", "verified_api_summary": "Resmi İlan Portalı (Doğrulanmış Özet)", "llm_grounded": "Resmi Belge Metin Doğrulaması"}.get(str(job.get("date_source") or ""), "Resmi İlan Belgesi"))}</strong>.' if job.get("date_verified") else ''} Evrak hazırlığı için <a href="/rehber/e-devlet-kamu-ilan-basvuru-belgeleri-kontrol-listesi/">e-Devlet Başvuru Belgeleri Kontrol Listesi</a>’ne ve atama sonrası süreç için <a href="/rehber/guvenlik-sorusturmasi-ve-arsiv-arastirmasi-rehberi/">Güvenlik Soruşturması Rehberi</a>’ne göz atabilirsiniz.</p>
              </div>

              <div class="editorial-actions">
                {"".join(action_btns)}
                <a href="/" class="btn-editorial-secondary">← Tüm İlanlara Dön</a>
              </div>
            </section>
          </div>

          <aside class="editorial-sidebar">
            <div class="sidebar-card apple-glass">
              <h3 class="sidebar-card-title">Benzer Açık Kamu İlanları</h3>
              <ul class="sidebar-list">{related_links_html}</ul>
            </div>
            <div class="sidebar-card apple-glass">
              <h3 class="sidebar-card-title">Faydalı Rehberler &amp; Araçlar</h3>
              <ul class="sidebar-list">
                {"".join(hub_sidebar_li)}
                <li><a href="/rehber/2026-kpss-4b-sozlesmeli-personel-alim-sartlari/">2026 KPSS 4/B Başvuru Şartları<small>Sözleşmeli İstihdam</small></a></li>
                <li><a href="/rehber/kariyer-kapisi-basvuru-rehberi-adim-adim/">Kariyer Kapısı Başvuru Rehberi<small>Adım Adım Kılavuz</small></a></li>
                <li><a href="/rehber/osym-merkezi-atama-tercih-stratejisi-ve-nitelik-kodlari/">ÖSYM Nitelik Kodları Rehberi<small>Merkezi Atama</small></a></li>
              </ul>
            </div>
          </aside>
        </div>
        """

        date_posted = (
            _iso_date(job.get("application_start_date"))
            or _iso_date(job.get("created_at"))
            or today
        )
        valid_through_iso = _iso_date(job.get("application_end_date"))

        # Zengin ve Google for Jobs politikalarına tam uyumlu HTML açıklama
        desc_parts = [
            f"<p><strong>{esc(inst)}</strong> tarafından <strong>{esc(source_name)}</strong> üzerinden yayımlanan <strong>{esc(pos)}</strong> alım ilanı.</p>",
        ]
        if pdf_summary:
            desc_parts.append(f"<p>{esc(pdf_summary[:520])}</p>")
        desc_parts.append(
            f"<ul>"
            f"<li><strong>Kontenjan:</strong> {esc(quota_disp)}</li>"
            f"<li><strong>Öğrenim Düzeyi:</strong> {esc(edu)}</li>"
            f"<li><strong>KPSS / Sınav Şartı:</strong> {esc(kpss)}</li>"
            f"<li><strong>Görev Yeri:</strong> {esc(city)}</li>"
            f"<li><strong>Başvuru Tarihleri:</strong> {esc(dates)}</li>"
            f"<li><strong>İstihdam Statüsü:</strong> {esc(regime_label)}</li>"
            f"</ul>"
        )
        if positions:
            unvan_sample = ", ".join(esc(str(p.get("unvan") or "").strip()) for p in positions[:6] if p.get("unvan"))
            if unvan_sample:
                desc_parts.append(f"<p><strong>Öne Çıkan Kadrolar:</strong> {unvan_sample}.</p>")
        desc_parts.append(
            f"<p>Başvurular ilgili kurumun resmi başvuru kanalından veya e-Devlet/Kariyer Kapısı/İŞKUR üzerinden yapılır.</p>"
        )
        job_desc_html = "".join(desc_parts)

        # Resmi kurum sameAs kökü (.gov.tr / .bel.tr / .edu.tr)
        hiring_org: Dict[str, Any] = {"@type": "Organization", "name": inst}
        if source_url:
            try:
                parsed_src = urlparse(source_url)
                host = (parsed_src.netloc or "").lower()
                if parsed_src.scheme in ("http", "https") and any(host.endswith(suf) for suf in (".gov.tr", ".bel.tr", ".edu.tr")):
                    hiring_org["sameAs"] = f"{parsed_src.scheme}://{parsed_src.netloc}"
            except Exception:
                pass

        # Temiz jobLocation (addressRegion zorunlu; Türkiye Geneli için applicantLocationRequirements)
        is_nationwide_job = not job_city_slugs
        if job_city_slugs:
            primary_city_name = TURKEY_PROVINCES[job_city_slugs[0]]
            job_loc_obj: Dict[str, Any] = {
                "@type": "Place",
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": primary_city_name,
                    "addressRegion": primary_city_name,
                    "addressCountry": "TR",
                },
            }
        else:
            job_loc_obj = {
                "@type": "Place",
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": "Türkiye",
                    "addressRegion": "Türkiye",
                    "addressCountry": "TR",
                },
            }

        emp_type: Any = (
            ["FULL_TIME", "CONTRACTOR"]
            if regime_code in ("4B_SOZLESMELI", "375_BILISIM", "399_KIT")
            else "FULL_TIME"
        )

        job_ld: Dict[str, Any] = {
            "@context": "https://schema.org",
            "@type": "JobPosting",
            "title": title,
            "description": job_desc_html,
            "identifier": {
                "@type": "PropertyValue",
                "name": "Kamu Personel Rehberi",
                "value": str(j_id),
            },
            "datePosted": date_posted,
            "directApply": False,
            "hiringOrganization": hiring_org,
            "jobLocation": job_loc_obj,
            "employmentType": emp_type,
        }
        if is_nationwide_job:
            job_ld["applicantLocationRequirements"] = {"@type": "Country", "name": "Türkiye"}
        if valid_through_iso:
            job_ld["validThrough"] = f"{valid_through_iso}T23:59:59+03:00"

        edu_allowed = req_v2.get("education_allowed") or []
        if isinstance(edu_allowed, list) and edu_allowed:
            edu_cred_map = {
                "lisans": "bachelor degree",
                "onlisans": "associate degree",
                "ortaogretim": "high school",
                "ilkogretim": "high school",
                "yuksek_lisans": "postgraduate degree",
                "doktora": "postgraduate degree",
            }
            creds: List[Dict[str, str]] = []
            seen_creds = set()
            for edu_key in edu_allowed:
                cat_val = edu_cred_map.get(str(edu_key).lower().strip(), str(edu_key).strip())
                if cat_val and cat_val not in seen_creds:
                    seen_creds.add(cat_val)
                    creds.append({
                        "@type": "EducationalOccupationalCredential",
                        "credentialCategory": cat_val,
                    })
            if len(creds) == 1:
                job_ld["educationRequirements"] = creds[0]
            elif len(creds) > 1:
                job_ld["educationRequirements"] = creds

        job_breadcrumb_ld = build_breadcrumb_ld([
            ("Ana Sayfa", "/"),
            (bc_mid_name, bc_mid_url),
            (inst, f"/ilan/{base_slug}/"),
        ])

        write_html(
            website_dir,
            f"ilan/{base_slug}/index.html",
            render_page_shell(
                title=_seo_title(title),
                description=f"{inst} {pos} alımı ({quota_disp}). Başvuru tarihleri: {dates}. KPSS: {kpss}. Resmi PDF kılavuzu, kadro tablosu ve başvuru şartları.",
                canonical_path=f"/ilan/{base_slug}/",
                body_html=job_body,
                json_ld=[job_ld, job_breadcrumb_ld],
                active_nav="home",
            ),
        )
        urls.append((f"/ilan/{base_slug}/", date_posted, "0.75"))

    # jobs.json içine detail_url alanını geri yaz (portal.js + SSG senkronizasyonu)
    updated_flag = False
    for job in all_raw_jobs:
        j_id = job.get("id")
        target_url = job_slug_map.get(int(j_id)) if j_id is not None else None
        if target_url:
            if job.get("detail_url") != target_url:
                job["detail_url"] = target_url
                updated_flag = True
        elif "detail_url" in job:
            del job["detail_url"]
            updated_flag = True
    if updated_flag:
        jobs_path.write_text(json.dumps(jobs_data, ensure_ascii=False, indent=2), encoding="utf-8")

    # Süresi dolmuş veya listeden düşmüş yetim /ilan/<slug>/ klasörlerini temizle
    for ilan_base in [website_dir / "ilan", ROOT_DIR / "docs" / "ilan"]:
        if ilan_base.exists():
            for child in list(ilan_base.iterdir()):
                if child.is_dir() and child.name not in seen_slugs:
                    shutil.rmtree(child, ignore_errors=True)

    return urls, job_slug_map


# =============================================================================
# 4B. ANA SAYFA (/index.html) ÖN-DERLEME ENJEKSİYONU (SSG PRESEED)
# =============================================================================
def _replace_ssg_block(html_text: str, marker: str, content: str) -> str:
    pattern = re.compile(
        rf"(<!--\s*SSG:{re.escape(marker)}_START\s*-->).*?(<!--\s*SSG:{re.escape(marker)}_END\s*-->)",
        re.S,
    )
    if not pattern.search(html_text):
        return html_text
    return pattern.sub(lambda m: f"{m.group(1)}{content}{m.group(2)}", html_text, count=1)


def _match_portal_cat(job: Dict[str, Any], cat: str) -> bool:
    slug = str(job.get("category_slug") or "").lower()
    pos = str(job.get("position") or "").lower()
    inst = str(job.get("institution") or "").lower()
    title = str(job.get("title") or "").lower()
    kpss = str(job.get("kpss_requirement") or "").lower()
    text_all = f"{title} {inst} {pos} {job.get('category') or ''} {kpss}".lower()
    if cat == "all":
        return True
    if cat in ("kpss-siz", "kpss_sartsiz"):
        return bool(job.get("inferred_is_kpss_free")) or any(w in text_all for w in ("şartsız", "kpss'siz", "kpss yok", "aranmaz", "işkur"))
    if cat == "sozlesmeli":
        return slug == "sozlesmeli" or "sözleşmeli" in text_all or "4/b" in text_all or bool(job.get("inferred_is_4b"))
    if cat == "memur":
        return slug == "memur" or "memur" in pos or "uzman yard" in pos or "müfettiş" in pos or "denetmen" in pos or "kontrolör" in pos
    if cat == "isci":
        return slug == "isci" or "işçi" in pos or "işkur" in pos or "şoför" in pos or "temizlik" in pos
    if cat == "belediye":
        return slug == "belediye" or "belediye" in text_all or "zabıta" in text_all or "itfaiye" in text_all
    if cat == "akademik":
        return slug == "akademik" or "öğretim" in text_all or "akademik" in text_all or "araştırma görevlisi" in text_all or "öğretmen" in text_all
    if cat in ("askeri", "guvenlik"):
        return slug == "askeri" or any(w in text_all for w in ("güvenlik", "zabıta", "polis", "infaz", "bekçi", "msb", "savunma", "jandarma", "emniyet", "sahil"))
    if cat == "bilisim":
        return slug == "bilisim" or any(w in text_all for w in ("bilişim", "yazılım", "programcı", "çözümleyici"))
    if cat == "saglik":
        return slug == "saglik" or any(w in text_all for w in ("sağlık", "hemşire", "hastane", "doktor", "tabip", "eczacı"))
    if cat == "universite":
        return slug == "akademik" or "üniversite" in inst or "rektör" in inst
    return slug == cat


def _pick_portal_photo(job: Dict[str, Any]) -> str:
    if _match_portal_cat(job, "bilisim"):
        return "/assets/img/categories/bilisim.webp"
    if _match_portal_cat(job, "belediye"):
        return "/assets/img/categories/belediye.webp"
    if _match_portal_cat(job, "saglik"):
        return "/assets/img/categories/saglik.webp"
    if _match_portal_cat(job, "universite"):
        return "/assets/img/categories/universite.webp"
    if _match_portal_cat(job, "guvenlik"):
        return "/assets/img/categories/guvenlik.webp"
    if _match_portal_cat(job, "akademik"):
        return "/assets/img/categories/ogretmen.webp"
    if _match_portal_cat(job, "sozlesmeli"):
        return "/assets/img/categories/sozlesmeli.webp"
    return "/assets/img/categories/kamu-personel.webp"


def _match_portal_edu(job: Dict[str, Any], edu: str) -> bool:
    inferred = [str(e).lower() for e in (job.get("inferred_education") or [])]
    if inferred:
        if edu == "lise":
            return "ortaogretim" in inferred or "lise" in inferred
        if edu == "onlisans":
            return "onlisans" in inferred or "önlisans" in inferred
        if edu == "lisans":
            return "lisans" in inferred
        if edu == "ilkokul":
            return "ilkogretim" in inferred or "ilkokul" in inferred
    t = f"{job.get('education_level') or ''} {job.get('position') or ''} {job.get('title') or ''}".lower()
    if edu == "lise":
        return any(w in t for w in ("lise", "ortaöğretim", "ortaokul"))
    if edu == "onlisans":
        return any(w in t for w in ("önlisans", "ön lisans", "myo"))
    if edu == "lisans":
        return "lisans" in t and "önlisans" not in t
    if edu == "ilkokul":
        return "ilkokul" in t or "ilköğretim" in t
    return False


def _render_ssg_visual_card(job: Dict[str, Any], job_slug_map: Dict[int, str], card_type: str = "sozlesmeli") -> str:
    j_id = job.get("id")
    href = job_slug_map.get(int(j_id)) if j_id is not None else None
    if not href:
        href = f"/?ilan={j_id}"
    photo = _pick_portal_photo(job)
    is_upcoming = bool(job.get("is_upcoming") or job.get("status") == "YAKINDA BAŞLIYOR")
    inst = str(job.get("institution") or "Kamu Kurumu")
    smart_title, _, quota_disp = _smart_job_title_and_pos(job)
    if is_upcoming:
        deadline = f"Başl: {job.get('start_date_str') or 'Yakında'}"
    elif job.get("application_end_date"):
        end_label = str(job.get("end_date_str") or job.get("application_end_date"))[:18]
        deadline = f"Son: {end_label}"
    else:
        deadline = "Resmi Kılavuzda"
    city = job.get("city") or "Türkiye Geneli"
    _rk = str(job.get("kpss_requirement") or "").strip()
    kpss = _rk if (_rk and "Belirtilmiştir" not in _rk) else "Kılavuzda"
    is_kpss_free = _match_portal_cat(job, "kpss-siz")
    badge_right = "Yakında" if is_upcoming else ("KPSS'siz" if is_kpss_free else quota_disp)
    badge_right_cls = "badge-days-left urgent" if is_kpss_free else "badge-days-left"
    deadline_style = ' style="background:#b45309;color:#fff;"' if is_upcoming else ""
    return (
        f'<a class="job-visual-card" href="{esc(href)}" style="text-decoration:none;color:inherit;">'
        f'<div class="job-visual-media">'
        f'<img src="{esc(photo)}" alt="{esc(inst)}" loading="lazy" width="480" height="270">'
        f'<div class="job-badge-row">'
        f'<span class="badge-deadline"{deadline_style}>{esc(deadline)}</span>'
        f'<span class="{badge_right_cls}">{esc(badge_right)}</span>'
        f"</div>"
        f'<div class="job-media-inst">{esc(inst)}</div>'
        f"</div>"
        f'<div class="job-visual-body">'
        f'<h3 class="job-visual-title">{esc(smart_title)}</h3>'
        f'<div class="job-visual-meta">'
        f'<span class="meta-chip quota">{esc(quota_disp)}</span>'
        f'<span class="meta-chip">{esc(city)}</span>'
        f'<span class="meta-chip">{esc(kpss)}</span>'
        f"</div>"
        f"</div>"
        f"</a>"
    )


def _render_ssg_main_job_row(job: Dict[str, Any], job_slug_map: Dict[int, str]) -> str:
    j_id = job.get("id")
    href = job_slug_map.get(int(j_id)) if j_id is not None else None
    cta_href = href or f"/?ilan={j_id}"
    inst = str(job.get("institution") or "Kamu Kurumu")
    smart_title, _, quota_disp = _smart_job_title_and_pos(job)
    is_upcoming = bool(job.get("is_upcoming") or job.get("status") == "YAKINDA BAŞLIYOR")
    dates = (
        f"Başlangıç: {job.get('start_date_str') or 'Yakında'}"
        if is_upcoming
        else (job.get("date_interval") or job.get("end_date_str") or "Resmi Kılavuzda")
    )
    city = job.get("city") or "Türkiye Geneli"
    _rk2 = str(job.get("kpss_requirement") or "").strip()
    kpss = _rk2 if (_rk2 and "Belirtilmiştir" not in _rk2) else "Kılavuzda"
    source_name = job.get("source_name") or "Resmi Kaynak"
    return (
        f'<a class="job-row-item" href="{esc(cta_href)}" style="text-decoration:none;color:inherit;">'
        f'<div class="job-row-main">'
        f'<div class="job-row-inst">{esc(inst)}</div>'
        f'<div class="job-row-title">{esc(smart_title)}</div>'
        f'<div class="job-row-tags">'
        f'<span>{esc(city)}</span><span>•</span>'
        f'<span>{esc(kpss)}</span><span>•</span>'
        f'<span>{esc(source_name)}</span>'
        f"</div>"
        f"</div>"
        f'<div class="job-row-right">'
        f'<span class="job-row-quota">{esc(quota_disp)}</span>'
        f'<span class="job-row-date">{esc(dates)}</span>'
        f"</div>"
        f"</a>"
    )


def build_homepage_ssg(
    website_dir: Path,
    job_slug_map: Dict[int, str],
    cfg: Optional[Dict[str, Any]] = None,
    hub_meta: Optional[Dict[str, Any]] = None,
) -> None:
    """Ana sayfa index.html içindeki SSG bloklarını gerçek ve teyitli verilerle idempotent biçimde doldurur."""
    index_path = website_dir / "index.html"
    jobs_path = website_dir / "data" / "jobs.json"
    news_path = website_dir / "data" / "editorial_news.json"
    if not index_path.exists() or not jobs_path.exists():
        return

    cfg = cfg or load_patron_config()
    hidden_slugs = set(cfg.get("hidden_news_slugs") or [])
    featured_slugs = list(cfg.get("featured_news_slugs") or [])

    jobs_data = json.loads(jobs_path.read_text(encoding="utf-8"))
    all_jobs = jobs_data.get("jobs", [])
    open_jobs = [
        j for j in all_jobs
        if not j.get("is_cancellation") and j.get("status") != "SÜRESİ DOLDU"
    ]
    open_jobs.sort(key=lambda x: (int(x.get("sort_key") or 0), int(x.get("total_positions") or 0)), reverse=True)

    articles: List[Dict[str, Any]] = []
    if news_path.exists():
        ndata = json.loads(news_path.read_text(encoding="utf-8"))
        articles = [a for a in ndata.get("articles", []) if a.get("slug") not in hidden_slugs]
        if featured_slugs:
            feat_set = set(featured_slugs)
            articles = [a for a in articles if a.get("slug") in feat_set] + [
                a for a in articles if a.get("slug") not in feat_set
            ]

    today_tr = _format_tr_date()

    # Kategori ve öğrenim sayaçları
    cnt_all = len(open_jobs)
    cnt_kpss_siz = sum(1 for j in open_jobs if _match_portal_cat(j, "kpss-siz"))
    cnt_sozlesmeli = sum(1 for j in open_jobs if _match_portal_cat(j, "sozlesmeli"))
    cnt_belediye = sum(1 for j in open_jobs if _match_portal_cat(j, "belediye"))
    cnt_akademik = sum(1 for j in open_jobs if _match_portal_cat(j, "akademik"))
    cnt_guvenlik = sum(1 for j in open_jobs if _match_portal_cat(j, "guvenlik"))
    cnt_askeri = sum(1 for j in open_jobs if _match_portal_cat(j, "askeri"))
    cnt_bilisim = sum(1 for j in open_jobs if _match_portal_cat(j, "bilisim"))
    cnt_universite = sum(1 for j in open_jobs if _match_portal_cat(j, "universite"))
    cnt_saglik = sum(1 for j in open_jobs if _match_portal_cat(j, "saglik"))
    cnt_memur = sum(1 for j in open_jobs if _match_portal_cat(j, "memur"))
    cnt_isci = sum(1 for j in open_jobs if _match_portal_cat(j, "isci"))
    cnt_haber = len(articles)

    cnt_ilkokul = sum(1 for j in open_jobs if _match_portal_edu(j, "ilkokul"))
    cnt_lise = sum(1 for j in open_jobs if _match_portal_edu(j, "lise"))
    cnt_onlisans = sum(1 for j in open_jobs if _match_portal_edu(j, "onlisans"))
    cnt_lisans = sum(1 for j in open_jobs if _match_portal_edu(j, "lisans"))

    # Ticker öğeleri (ilk 8 açık ilan + ilk 4 haber)
    ticker_parts: List[str] = []
    for j in open_jobs[:8]:
        j_id = j.get("id")
        href = (job_slug_map.get(int(j_id)) if j_id is not None else None) or f"/?ilan={j_id}"
        _, smart_pos, quota_disp = _smart_job_title_and_pos(j)
        ticker_parts.append(
            f'<a class="ticker-item" href="{esc(href)}"><strong>{esc(j.get("institution",""))}</strong> — {esc(smart_pos)} ({esc(quota_disp)})</a>'
        )
    for a in articles[:4]:
        ticker_parts.append(
            f'<a class="ticker-item" href="/haber/{esc(a["slug"])}/"><strong>[HABER]</strong> {esc(a["headline"])}</a>'
        )

    # 3 Vitrin bloğu: memur, belediye, sozlesmeli (sahte dolgu YOK)
    memur_cards = "".join(
        _render_ssg_visual_card(j, job_slug_map, "memur")
        for j in [x for x in open_jobs if _match_portal_cat(x, "memur")][:3]
    )
    belediye_cards = "".join(
        _render_ssg_visual_card(j, job_slug_map, "belediye")
        for j in [x for x in open_jobs if _match_portal_cat(x, "belediye")][:3]
    )
    sozlesmeli_cards = "".join(
        _render_ssg_visual_card(j, job_slug_map, "sozlesmeli")
        for j in [x for x in open_jobs if _match_portal_cat(x, "sozlesmeli")][:3]
    )

    # Ana liste ilk 16 açık ilan (öncelik detay sayfası olanlara)
    ordered_main = sorted(
        open_jobs,
        key=lambda x: (
            1 if (x.get("id") is not None and int(x.get("id")) in job_slug_map) else 0,
            1 if x.get("category_slug") != "akademik" else 0,
            int(x.get("sort_key") or 0),
        ),
        reverse=True,
    )
    main_rows_html = "".join(_render_ssg_main_job_row(j, job_slug_map) for j in ordered_main[:16])

    # 6 Editoryal haber kartı (#grid-news — portal.css .job-visual-card yapısına tam uyumlu)
    news_cards_html = "".join(
        f'<a href="/haber/{esc(a["slug"])}/" class="job-visual-card">'
        f'<div class="job-visual-media">'
        f'<img src="{esc(a.get("cover_image") or "/assets/img/og-banner.png")}" alt="{esc(a.get("cover_alt") or a["headline"])}" loading="lazy" decoding="async" width="600" height="338">'
        f'<div class="job-badge-row"><span class="badge-deadline">{esc(a.get("publish_date_formatted","Güncel"))}</span></div>'
        f'<div class="job-media-inst">{esc(a.get("institution",""))}</div>'
        f"</div>"
        f'<div class="job-visual-body">'
        f'<h3 class="job-visual-title">{esc(a["headline"])}</h3>'
        f'<div class="job-visual-meta">'
        f'<span class="meta-chip">{esc(a.get("category_label","Resmi Duyuru"))}</span>'
        f'<span class="meta-chip quota">Haberi Oku →</span>'
        f"</div>"
        f"</div>"
        f"</a>"
        for a in articles[:6]
    )

    # Sidebar son 5 haber (<ul class="popular-list"> içinde <li> öğeleri)
    sidebar_news_html = "".join(
        f'<li class="popular-item"><a href="/haber/{esc(a["slug"])}/" style="font-size:0.84rem;line-height:1.4;font-weight:600;">{esc(a["headline"])}</a></li>'
        for a in articles[:5]
    )

    # Sidebar SEO İl & Kategori Hub Linkleri
    hub_items: List[str] = []
    if hub_meta:
        for cat_info in (hub_meta.get("categories") or [])[:6]:
            hub_items.append(
                f'<li class="popular-item"><a href="/kategori/{esc(cat_info["slug"])}/" '
                f'style="display:flex;justify-content:space-between;width:100%;align-items:center;font-size:0.84rem;font-weight:600;">'
                f'<span>{esc(cat_info["name"])}</span><span class="popular-count">{int(cat_info["count"])}</span></a></li>'
            )
        city_pills = "".join(
            f'<a href="/ilanlar/{esc(c["slug"])}/" class="hub-city-pill">'
            f'{esc(c["name"])} <span>({int(c["count"])})</span></a>'
            for c in (hub_meta.get("cities") or [])[:10]
        )
        if city_pills:
            hub_items.append(
                f'<li class="popular-item" style="display:block;padding-top:10px;">'
                f'<div class="hub-section-mini-label">İllere Göre İlanlar</div>'
                f'<div style="display:flex;flex-wrap:wrap;gap:6px;">{city_pills}</div>'
                f'</li>'
            )
    if not hub_items:
        hub_items.append('<li class="popular-item"><a href="/ilanlar/">İl &amp; Kategori İlan Dizini →</a></li>')
    hub_links_html = "".join(hub_items)

    # Öğrenim düzeyi SEO hub şeridi
    edu_hub_parts: List[str] = []
    if hub_meta and hub_meta.get("educations"):
        for edu_info in (hub_meta.get("educations") or []):
            edu_hub_parts.append(
                f'<a href="/mezuniyet/{esc(edu_info["slug"])}/">{esc(edu_info["name"])} ({int(edu_info["count"])})</a>'
            )
    edu_hub_parts.append('<a href="/ilanlar/">Tüm İlan Dizini →</a>')
    edu_hub_links_html = "".join(edu_hub_parts)

    footer_cat_items: List[str] = []
    if hub_meta and hub_meta.get("categories"):
        for cat_info in (hub_meta.get("categories") or [])[:5]:
            footer_cat_items.append(
                f'<li><a href="/kategori/{esc(cat_info["slug"])}/">{esc(cat_info["name"])}</a></li>'
            )
    if not footer_cat_items:
        footer_cat_items.append('<li><a href="/ilanlar/">Tüm İl &amp; Kategori İlanları</a></li>')
    footer_cat_links_html = "".join(footer_cat_items)

    def _fmt_cnt(n: int) -> str:
        return f"{n} ilan" if n > 0 else "Güncel yok"

    html_text = index_path.read_text(encoding="utf-8")
    replacements = {
        "TICKER_TRACK": ("".join(ticker_parts) * 2) if ticker_parts else '<span class="ticker-item">Resmî Gazete ve Kamu İlanları Güncel Arşivi</span>',
        "TODAY_DATE": today_tr,
        "CNT_KPSS_SIZ": _fmt_cnt(cnt_kpss_siz),
        "CNT_ALL_JOBS": _fmt_cnt(cnt_all),
        "CNT_SOZLESMELI": _fmt_cnt(cnt_sozlesmeli),
        "CNT_BELEDIYE": _fmt_cnt(cnt_belediye),
        "CNT_AKADEMIK": _fmt_cnt(cnt_akademik),
        "CNT_GUVENLIK": _fmt_cnt(cnt_guvenlik),
        "CNT_BILISIM": _fmt_cnt(cnt_bilisim),
        "CNT_UNIVERSITE": _fmt_cnt(cnt_universite),
        "CNT_HABERLER": f"{cnt_haber} haber",
        "CNT_SAGLIK": _fmt_cnt(cnt_saglik),
        "TRUST_UPDATED": f"Son Güncelleme: {today_tr} • {cnt_all} Açık İlan",
        "EDU_ILKOKUL": _fmt_cnt(cnt_ilkokul),
        "EDU_LISE": _fmt_cnt(cnt_lise),
        "EDU_ONLISANS": _fmt_cnt(cnt_onlisans),
        "EDU_LISANS": _fmt_cnt(cnt_lisans),
        "EDU_HUB_LINKS": edu_hub_links_html,
        "GRID_MEMUR": memur_cards,
        "GRID_BELEDIYE": belediye_cards,
        "GRID_SOZLESMELI": sozlesmeli_cards,
        "FILTERED_COUNT": f"{cnt_all} açık ilan listeleniyor",
        "MAIN_JOBS_LIST": main_rows_html,
        "GRID_NEWS": news_cards_html,
        "GUIDES_COUNT_CTA": f"{len(GUIDES)} Rehberin Tamamı →",
        "POP_KPSS_SIZ": str(cnt_kpss_siz),
        "POP_SOZLESMELI": str(cnt_sozlesmeli),
        "POP_MEMUR": str(cnt_memur),
        "POP_ISCI": str(cnt_isci),
        "POP_BILISIM": str(cnt_bilisim),
        "POP_UNIVERSITE": str(cnt_universite),
        "POP_BELEDIYE": str(cnt_belediye),
        "POP_AKADEMIK": str(cnt_akademik),
        "POP_ASKERI": str(cnt_askeri),
        "SIDEBAR_NEWS_LIST": sidebar_news_html,
        "HUB_LINKS": hub_links_html,
        "FOOTER_CAT_LINKS": footer_cat_links_html,
    }
    for marker, value in replacements.items():
        html_text = _replace_ssg_block(html_text, marker, value)

    index_path.write_text(html_text, encoding="utf-8")
    print(f"🏠 Ana sayfa SSG ön-derleme tamamlandı ({cnt_all} açık ilan, {len(job_slug_map)} detay linki, {cnt_haber} haber).")


# =============================================================================
# 5. TEMİZ SITEMAP.XML, RSS 2.0, GOOGLE NEWS SITEMAP & LLMS.TXT ÜRETİCİLERİ
# =============================================================================
TZ_TR = timezone(timedelta(hours=3))


def _xml_esc(text: Any) -> str:
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(text or ""))
    return html.escape(cleaned, quote=True)


def _parse_tr_iso(raw: Any, fallback: datetime) -> datetime:
    s = str(raw or "").strip()
    if not s:
        return fallback
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            return dt.replace(tzinfo=TZ_TR)
        return dt.astimezone(TZ_TR)
    except Exception:
        m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
        if m:
            try:
                return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), 9, 0, tzinfo=TZ_TR)
            except Exception:
                return fallback
        return fallback


def write_clean_sitemap(website_dir: Path, all_urls: List[Tuple[str, str, str]]) -> None:
    today = datetime.now().strftime("%Y-%m-%d")
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        "  <url>",
        f"    <loc>{BASE_URL}/</loc>",
        f"    <lastmod>{today}</lastmod>",
        "    <changefreq>daily</changefreq>",
        "    <priority>1.0</priority>",
        "  </url>",
    ]
    seen = {"/"}
    for path, lastmod, prio in all_urls:
        if path in seen:
            continue
        seen.add(path)
        changefreq = (
            "daily"
            if (
                path in ("/", "/haberler/", "/ilanlar/")
                or path.startswith("/ilan/")
                or path.startswith("/ilanlar/")
                or path.startswith("/kategori/")
                or path.startswith("/mezuniyet/")
            )
            else "weekly"
        )
        lines.extend([
            "  <url>",
            f"    <loc>{BASE_URL}{path}</loc>",
            f"    <lastmod>{lastmod}</lastmod>",
            f"    <changefreq>{changefreq}</changefreq>",
            f"    <priority>{prio}</priority>",
            "  </url>",
        ])
    lines.append("</urlset>")
    sitemap_xml = "\n".join(lines) + "\n"
    (website_dir / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")
    print(f"🗺️  Temiz Sitemap üretildi: {len(seen)} benzersiz statik HTML sayfası (0 query kopyası!)")


def write_rss_feed(
    website_dir: Path,
    open_jobs: List[Dict[str, Any]],
    job_slug_map: Dict[int, str],
    articles: List[Dict[str, Any]],
) -> None:
    """Haber ve öne çıkan açık ilanlardan oluşan geçerli RSS 2.0 + MRSS beslemesi üretir."""
    now_tr = datetime.now(TZ_TR)
    entries: List[Tuple[datetime, str]] = []

    for a in articles[:20]:
        slug = str(a.get("slug") or "").strip()
        headline = str(a.get("headline") or "").strip()
        if not slug or not headline:
            continue
        link = f"{BASE_URL}/haber/{slug}/"
        pub_dt = _parse_tr_iso(a.get("publish_date"), now_tr)
        desc = str(a.get("meta_description") or a.get("excerpt") or headline).strip()
        cat_label = str(a.get("category_label") or "Kamu Haberleri").strip()
        cover = str(a.get("cover_image") or "/assets/img/og-banner.png").strip()
        abs_cover = cover if cover.startswith("http") else f"{BASE_URL}{cover if cover.startswith('/') else '/' + cover}"
        item_xml = (
            "    <item>\n"
            f"      <title>{_xml_esc(headline)}</title>\n"
            f"      <link>{_xml_esc(link)}</link>\n"
            f'      <guid isPermaLink="true">{_xml_esc(link)}</guid>\n'
            f"      <pubDate>{format_datetime(pub_dt)}</pubDate>\n"
            f"      <category>{_xml_esc(cat_label)}</category>\n"
            f"      <description>{_xml_esc(desc)}</description>\n"
            f'      <media:content url="{_xml_esc(abs_cover)}" medium="image" width="1200" height="675"/>\n'
            "    </item>"
        )
        entries.append((pub_dt, item_xml))

    jobs_added = 0
    for j in open_jobs:
        if jobs_added >= 20:
            break
        j_id = j.get("id")
        if j_id is None or int(j_id) not in job_slug_map:
            continue
        detail_path = job_slug_map[int(j_id)]
        if not detail_path.startswith("/"):
            detail_path = "/" + detail_path
        link = f"{BASE_URL}{detail_path}"
        smart_title, smart_pos, quota_disp = _smart_job_title_and_pos(j)
        inst = str(j.get("institution") or "Kamu Kurumu").strip()
        city = str(j.get("city") or "Türkiye Geneli").strip()
        dates = str(j.get("date_interval") or "Güncel").strip()
        desc = f"{inst} — {smart_pos} ({quota_disp}). Görev yeri: {city}. Başvuru tarihleri: {dates}."
        cat_label = str(j.get("category") or "Kamu İlanları").strip()
        pub_dt = _parse_tr_iso(j.get("created_at"), now_tr)
        photo = _pick_portal_photo(j)
        abs_photo = photo if photo.startswith("http") else f"{BASE_URL}{photo if photo.startswith('/') else '/' + photo}"
        item_xml = (
            "    <item>\n"
            f"      <title>{_xml_esc(f'{inst}: {smart_title}')}</title>\n"
            f"      <link>{_xml_esc(link)}</link>\n"
            f'      <guid isPermaLink="true">{_xml_esc(link)}</guid>\n'
            f"      <pubDate>{format_datetime(pub_dt)}</pubDate>\n"
            f"      <category>{_xml_esc(cat_label)}</category>\n"
            f"      <description>{_xml_esc(desc)}</description>\n"
            f'      <media:content url="{_xml_esc(abs_photo)}" medium="image" width="960" height="540"/>\n'
            "    </item>"
        )
        entries.append((pub_dt, item_xml))
        jobs_added += 1

    entries.sort(key=lambda x: x[0], reverse=True)
    rss_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:media="http://search.yahoo.com/mrss/">\n'
        "  <channel>\n"
        "    <title>Kamu Personel Rehberi — Güncel Kamu İlanları ve Haberler</title>\n"
        f"    <link>{BASE_URL}/</link>\n"
        "    <description>Resmî Gazete, Kariyer Kapısı, İŞKUR ve belediyelerden doğrulanmış kamu personeli, memur ve işçi alım ilanları ile mevzuat haberleri.</description>\n"
        "    <language>tr-TR</language>\n"
        f"    <lastBuildDate>{format_datetime(now_tr)}</lastBuildDate>\n"
        f'    <atom:link href="{BASE_URL}/rss.xml" rel="self" type="application/rss+xml"/>\n'
        + ("\n".join(xml for _, xml in entries) + "\n" if entries else "")
        + "  </channel>\n"
        "</rss>\n"
    )
    (website_dir / "rss.xml").write_text(rss_xml, encoding="utf-8")
    print(f"📡 RSS 2.0 beslemesi üretildi: {len(entries)} öğe.")


def write_news_sitemap(website_dir: Path, articles: List[Dict[str, Any]]) -> None:
    """Google News politikası gereği yalnızca son 48 saatte yayımlanan haberleri içeren news-sitemap.xml üretir."""
    now_tr = datetime.now(TZ_TR)
    cutoff_tr = now_tr - timedelta(hours=48)
    upper_tr = now_tr + timedelta(hours=2)
    url_blocks: List[str] = []

    for a in articles:
        slug = str(a.get("slug") or "").strip()
        headline = str(a.get("headline") or "").strip()
        if not slug or not headline:
            continue
        pub_dt = _parse_tr_iso(a.get("publish_date"), datetime(2000, 1, 1, tzinfo=TZ_TR))
        if not (cutoff_tr <= pub_dt <= upper_tr):
            continue
        loc = f"{BASE_URL}/haber/{slug}/"
        url_blocks.append(
            "  <url>\n"
            f"    <loc>{_xml_esc(loc)}</loc>\n"
            "    <news:news>\n"
            "      <news:publication>\n"
            "        <news:name>Kamu Personel Rehberi</news:name>\n"
            "        <news:language>tr</news:language>\n"
            "      </news:publication>\n"
            f"      <news:publication_date>{pub_dt.isoformat(timespec='seconds')}</news:publication_date>\n"
            f"      <news:title>{_xml_esc(headline)}</news:title>\n"
            "    </news:news>\n"
            "  </url>"
        )

    news_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n'
        + ("\n".join(url_blocks) + "\n" if url_blocks else "")
        + "</urlset>\n"
    )
    (website_dir / "news-sitemap.xml").write_text(news_xml, encoding="utf-8")
    print(f"📰 Google News Sitemap üretildi: {len(url_blocks)} güncel haber (son 48 saat).")


def write_llms_txt(
    website_dir: Path,
    open_jobs: List[Dict[str, Any]],
    hub_meta: Optional[Dict[str, Any]],
) -> None:
    """Yapay zekâ arama motorları (GEO) için temiz ve özet /llms.txt dosyası üretir."""
    today_str = datetime.now(TZ_TR).strftime("%Y-%m-%d")
    lines = [
        "# Kamu Personel Rehberi",
        "",
        "> Türkiye'deki kamu personeli alım ilanları, KPSS puan/maaş hesaplama araçları ve kamu mevzuatı rehberlerini Resmî Gazete, Kariyer Kapısı, İŞKUR ve kurum duyurularından derleyen bağımsız bilgilendirme portalı.",
        "",
        f"- Güncelleme Tarihi: {today_str}",
        f"- Aktif Açık İlan Sayısı: {len(open_jobs)}",
        f"- Ana Sayfa: {BASE_URL}/",
        "",
        "## İnteraktif Araçlar",
        f"- [Tüm Kamu Hesaplama Araçları Merkezi]({BASE_URL}/araclar/): Ücretsiz 5 kamu mevzuatı ve sınav hesaplayıcısı.",
        f"- [2027 Memur Maaş ve Zam Hesaplama Robotu]({BASE_URL}/araclar/memur-maas-hesaplama/): Güncel HMB katsayıları ve enflasyon senaryolarına göre unvan bazlı net maaş tahmini.",
        f"- [2026 KPSS Puan Hesaplama Robotu]({BASE_URL}/araclar/kpss-puan-hesaplama/): GY/GK netlerinden KPSS P3, P93 ve P94 puan hesaplama.",
        f"- [Memur Emekli İkramiyesi ve 4/D Kıdem–İhbar Hesaplama]({BASE_URL}/araclar/emekli-ikramiyesi-ve-kidem-tazminati/): 5434/5510 ve 1475/4857 mevzuatına göre ikramiye, kıdem ve ihbar tazminatı.",
        f"- [4/B 3+1 Kadroya Geçiş ve 1 Yıl Bekleme Süresi Aracı]({BASE_URL}/araclar/4b-kadro-ve-bekleme-suresi/): 7433 sayılı Kanun kadro/tayin takvimi ve Ek m.1 bekleme süresi denetimi.",
        f"- [657 DMK Derece–Kademe ve Gösterge Hesaplama]({BASE_URL}/araclar/derece-kademe-hesaplama/): Giriş/tavan derece, 8 yıl bonusu ve aylık gösterge hesaplayıcı.",
        "",
        "## İlan Dizinleri ve Hub Sayfaları",
        f"- [Tüm İl, Kategori ve Mezuniyet İlan Dizini]({BASE_URL}/ilanlar/)",
    ]
    if hub_meta:
        cats = hub_meta.get("categories") or []
        if cats:
            lines.append("")
            lines.append("### Kategorilere Göre İlanlar")
            for c in cats:
                lines.append(f"- [{c['name']}]({BASE_URL}/kategori/{c['slug']}/): {int(c['count'])} açık ilan")
        edus = hub_meta.get("educations") or []
        if edus:
            lines.append("")
            lines.append("### Mezuniyet Düzeyine Göre İlanlar")
            for e in edus:
                lines.append(f"- [{e['name']}]({BASE_URL}/mezuniyet/{e['slug']}/): {int(e['count'])} açık ilan")
        cities = hub_meta.get("cities") or []
        if cities:
            lines.append("")
            lines.append("### Öne Çıkan İllere Göre İlanlar")
            for ci in cities[:15]:
                lines.append(f"- [{ci['name']}]({BASE_URL}/ilanlar/{ci['slug']}/): {int(ci['count'])} açık ilan")

    lines.extend([
        "",
        "## İçerik ve Beslemeler",
        f"- [Kamu Başvuru ve Mevzuat Rehberleri]({BASE_URL}/rehber/): {len(GUIDES)} detaylı rehber makale.",
        f"- [Kamu Haberleri]({BASE_URL}/haberler/): Onaylı resmi duyuru ve mevzuat haberleri.",
        f"- [Resmî Bağlantı Merkezi (Bio)]({BASE_URL}/bio/): Güncel duyuru kanalları ve hızlı araç bağlantıları.",
        f"- [RSS 2.0 Beslemesi]({BASE_URL}/rss.xml)",
        f"- [Ana Site Haritası]({BASE_URL}/sitemap.xml)",
        f"- [Google News Site Haritası (Son 48 Saat)]({BASE_URL}/news-sitemap.xml)",
        "",
        "## Kaynak İlkeleri",
        "- Başvurular bu site üzerinden alınmaz; her ilan ilgili resmi kurum bağlantısına (.gov.tr, Kariyer Kapısı, İŞKUR) yönlendirilir.",
        f"- İletişim & Künye: {BASE_URL}/hakkimizda/ ve {BASE_URL}/iletisim/",
    ])
    (website_dir / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("🤖 llms.txt üretildi.")


def sync_website_to_docs(website_dir: Path, docs_dir: Path) -> None:
    """Yeni üretilen tüm SSG klasörlerini ve dosyalarını docs/ içine senkronize eder."""
    dirs_to_sync = [
        "hakkimizda", "iletisim", "gizlilik-politikasi", "cerez-politikasi", "kullanim-kosullari",
        "sss", "araclar", "rehber", "haberler", "haber", "ilan", "ilanlar", "kategori", "mezuniyet",
        "patron", "kariyer-robotu", "bio", "link",
        "assets/css", "assets/js", "assets/img", "assets/audio", "data",
    ]
    # docs/admin mevcutsa temizle
    if (docs_dir / "admin").exists():
        shutil.rmtree(docs_dir / "admin", ignore_errors=True)
    # docs/haber, docs/ilan, docs/ilanlar, docs/kategori ve docs/mezuniyet içinde website tarafında artık olmayan yetim klasörleri temizle
    for orphan_dir in ("haber", "ilan", "ilanlar", "kategori", "mezuniyet"):
        w_sub = website_dir / orphan_dir
        d_sub = docs_dir / orphan_dir
        if w_sub.exists() and d_sub.exists():
            w_names = {p.name for p in w_sub.iterdir() if p.is_dir()}
            for dh in d_sub.iterdir():
                if dh.is_dir() and dh.name not in w_names:
                    shutil.rmtree(dh, ignore_errors=True)
    for rel in dirs_to_sync:
        src = website_dir / rel
        dst = docs_dir / rel
        if not src.exists():
            continue
        dst.mkdir(parents=True, exist_ok=True)
        for item in src.rglob("*"):
            rel_item = item.relative_to(src)
            target = dst / rel_item
            if item.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, target)

    for fname in ["sitemap.xml", "news-sitemap.xml", "rss.xml", "llms.txt", "index.html", "robots.txt", "ads.txt", "sw.js", "site.webmanifest", "favicon.ico"]:
        src_f = website_dir / fname
        if src_f.exists():
            shutil.copy2(src_f, docs_dir / fname)
    print("🔄 website/ -> docs/ senkronizasyonu tamamlandı.")


def clean_orphan_non_ascii_covers(website_dir: Path, docs_dir: Path) -> int:
    """Eski non-ASCII slug'lardan kalan millî-*.webp yetim kapak dosyalarını temizler."""
    removed = 0
    for d in [website_dir / "assets" / "img" / "covers", docs_dir / "assets" / "img" / "covers"]:
        if not d.exists():
            continue
        for f in d.glob("*.webp"):
            if not f.name.isascii():
                try:
                    f.unlink()
                    removed += 1
                except Exception:
                    pass
    if removed:
        print(f"🧹 {removed} adet eski non-ASCII yetim kapak görseli temizlendi.")
    return removed


def is_career_robot_enabled(cfg: Dict[str, Any]) -> bool:
    """Atama Robotu'nun canlı DB bayrağına veya patron_config.json ayarına göre aktif olup olmadığını döner."""
    try:
        from sqlalchemy import text
        from core.database import engine

        with engine.connect() as conn:
            val = conn.execute(
                text("SELECT COALESCE((value ->> 'enabled')::boolean, false) FROM public.site_feature_flags WHERE key = 'career_robot'")
            ).scalar()
            if val is not None:
                return bool(val)
    except Exception:
        pass
    return bool((cfg.get("career_robot") or {}).get("enabled", False))


def _sync_career_robot_robots_meta(website_dir: Path, robot_enabled: bool) -> None:
    """Atama Robotu kapalıyken /kariyer-robotu/ sayfasını noindex, açıkken index olarak ayarlar."""
    robot_html = website_dir / "kariyer-robotu" / "index.html"
    if not robot_html.exists():
        return
    txt = robot_html.read_text(encoding="utf-8")
    target_meta = "index, follow" if robot_enabled else "noindex, nofollow"
    new_txt, n = re.subn(
        r'<meta\s+name="robots"\s+content="[^"]*"\s*/?>',
        f'<meta name="robots" content="{target_meta}">',
        txt,
        count=1,
        flags=re.I,
    )
    if n > 0 and new_txt != txt:
        robot_html.write_text(new_txt, encoding="utf-8")


def build_all(sync_docs: bool = True, rebuild_covers: bool = False) -> None:
    cfg = load_patron_config()
    if not cfg.get("agents_enabled", {}).get("publisher", True):
        print("⏸️ SSG Yayıncı Ajanı patron_config.json üzerinden duraklatılmış; atlanıyor.")
        return

    website_dir = ROOT_DIR / "website"
    docs_dir = ROOT_DIR / "docs"
    covers_dir = website_dir / "assets" / "img" / "covers"
    clean_orphan_non_ascii_covers(website_dir, docs_dir)
    curator = VisualCuratorAgent(covers_dir, cfg)

    robot_enabled = is_career_robot_enabled(cfg)
    _sync_career_robot_robots_meta(website_dir, robot_enabled)

    all_urls: List[Tuple[str, str, str]] = []
    if robot_enabled:
        all_urls.append(("/kariyer-robotu/", datetime.now().strftime("%Y-%m-%d"), "0.95"))
    all_urls.extend(build_static_core_pages(website_dir))
    all_urls.extend(build_guides_pages(website_dir, curator, rebuild_covers=rebuild_covers))
    # Açık ilanları önceden yükle (ilan detay breadcrumb/hub linkleri + haber içi ilgili ilanlar + SEO hub + RSS + llms.txt için)
    open_jobs_for_hubs: List[Dict[str, Any]] = []
    active_city_slugs: Set[str] = set()
    active_cat_slugs: Set[str] = set()
    jobs_path = website_dir / "data" / "jobs.json"
    if jobs_path.exists():
        jobs_payload = json.loads(jobs_path.read_text(encoding="utf-8"))
        open_jobs_for_hubs = [
            j for j in jobs_payload.get("jobs", [])
            if not j.get("is_cancellation") and j.get("status") != "SÜRESİ DOLDU"
        ]
        city_counts: Dict[str, int] = {}
        for oj in open_jobs_for_hubs:
            for c_slug in set(extract_job_city_slugs(oj)):
                if c_slug in TURKEY_PROVINCES:
                    city_counts[c_slug] = city_counts.get(c_slug, 0) + 1
        active_city_slugs = {cs for cs, cnt in city_counts.items() if cnt >= 3}
        active_cat_slugs = {
            spec["slug"]
            for spec in CATEGORY_HUB_SPECS
            if sum(1 for oj in open_jobs_for_hubs if _match_portal_cat(oj, spec["portal_cat"])) >= 3
        }

    job_urls, job_slug_map = build_top_job_pages(
        website_dir,
        limit=40,
        active_city_slugs=active_city_slugs,
        active_cat_slugs=active_cat_slugs,
    )
    all_urls.extend(job_urls)
    all_urls.extend(
        build_news_pages(
            website_dir,
            cfg,
            open_jobs=open_jobs_for_hubs,
            job_slug_map=job_slug_map,
        )
    )

    # Programmatik İl, Kategori & Mezuniyet SEO Hub sayfaları (min >= 3 açık ilan)
    hub_meta: Optional[Dict[str, Any]] = None
    if open_jobs_for_hubs:
        hub_urls, hub_meta = build_seo_hub_pages(
            website_dir=website_dir,
            open_jobs=open_jobs_for_hubs,
            job_slug_map=job_slug_map,
            match_portal_cat=_match_portal_cat,
            render_page_shell=render_page_shell,
            write_html=write_html,
            min_jobs_per_hub=3,
            match_portal_edu=_match_portal_edu,
        )
        all_urls.extend(hub_urls)
        print(
            f"🏙️  SEO Hub sayfaları üretildi: {len(hub_meta['categories'])} kategori + "
            f"{len(hub_meta['educations'])} mezuniyet + {len(hub_meta['cities'])} il + /ilanlar/ dizini."
        )

    build_homepage_ssg(website_dir, job_slug_map, cfg, hub_meta=hub_meta)
    write_clean_sitemap(website_dir, all_urls)

    # RSS 2.0, Google News Sitemap (son 48 saat) ve GEO llms.txt
    news_path = website_dir / "data" / "editorial_news.json"
    hidden_slugs = set(cfg.get("hidden_news_slugs") or [])
    articles_for_feeds: List[Dict[str, Any]] = []
    if news_path.exists():
        ndata = json.loads(news_path.read_text(encoding="utf-8"))
        articles_for_feeds = [
            a for a in ndata.get("articles", [])
            if a.get("slug") not in hidden_slugs
        ]
        articles_for_feeds.sort(
            key=lambda a: _parse_tr_iso(a.get("publish_date"), datetime(2000, 1, 1, tzinfo=TZ_TR)),
            reverse=True,
        )
    jobs_for_rss = sorted(
        open_jobs_for_hubs,
        key=lambda j: (
            _parse_tr_iso(j.get("created_at"), datetime(2000, 1, 1, tzinfo=TZ_TR)),
            int(j.get("sort_key") or 0),
        ),
        reverse=True,
    )
    write_rss_feed(website_dir, jobs_for_rss, job_slug_map, articles_for_feeds)
    write_news_sitemap(website_dir, articles_for_feeds)
    write_llms_txt(website_dir, open_jobs_for_hubs, hub_meta)
    build_bio_hub_page(website_dir, jobs_for_rss, job_slug_map, articles_for_feeds)

    if sync_docs:
        sync_website_to_docs(website_dir, docs_dir)
    print(f"✅ SSG Build Tamamlandı! Toplam {len(all_urls) + 1} benzersiz statik sayfa yayına hazır.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Kamu Personel Rehberi SSG Builder")
    parser.add_argument("--rebuild-covers", action="store_true", help="Rehber kapak görsellerini yeni motorla yenile")
    args = parser.parse_args()
    build_all(sync_docs=True, rebuild_covers=args.rebuild_covers)
