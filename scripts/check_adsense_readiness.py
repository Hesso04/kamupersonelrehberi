"""
Kamu Personel Rehberi — Google AdSense & Teknik SEO Hazırlık Denetimi (Quality Gate)
====================================================================================
Üretilen statik siteyi (docs/ ve website/) Google AdSense "Düşük Değere Sahip İçerik"
ve teknik SEO kalite kriterlerine göre denetler; ihlal varsa non-zero exit döner.
"""

import html as html_lib
import json
import re
import statistics
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Set, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
WEBSITE_DIR = ROOT_DIR / "website"
DOCS_DIR = ROOT_DIR / "docs"

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

VAGUE_H1_RE = re.compile(
    r"(Rektörlüğünden|Bakanlığından|Başkanlığından|Müdürlüğünden|Genel Müdürlüğünden|Valiliğinden|Kaymakamlığından)\.?$",
    re.I,
)


def strip_html_text(raw_html: str) -> str:
    """Script/style/nav/header/footer çıkararak görünür metni ve kelime sayısını döndürür."""
    cleaned = re.sub(r"<script\b[^>]*>.*?</script>", " ", raw_html, flags=re.S | re.I)
    cleaned = re.sub(r"<style\b[^>]*>.*?</style>", " ", cleaned, flags=re.S | re.I)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = html_lib.unescape(cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def extract_main_or_body(raw_html: str) -> str:
    m = re.search(r"<main\b[^>]*>(.*?)</main>", raw_html, flags=re.S | re.I)
    if m:
        return m.group(1)
    # Ana sayfa gibi <main> yerine <div class="portal-main-layout"> kullanan sayfalar için header/footer dışını al
    body_m = re.search(r"<body\b[^>]*>(.*?)</body>", raw_html, flags=re.S | re.I)
    body = body_m.group(1) if body_m else raw_html
    body = re.sub(r"<header\b[^>]*>.*?</header>", " ", body, flags=re.S | re.I)
    body = re.sub(r"<footer\b[^>]*>.*?</footer>", " ", body, flags=re.S | re.I)
    body = re.sub(r"<nav\b[^>]*>.*?</nav>", " ", body, flags=re.S | re.I)
    return body


def word_count_main(raw_html: str) -> int:
    txt = strip_html_text(extract_main_or_body(raw_html))
    return len(txt.split()) if txt else 0


def extract_h1(raw_html: str) -> str:
    m = re.search(r"<h1\b[^>]*>(.*?)</h1>", raw_html, flags=re.S | re.I)
    if not m:
        return ""
    return strip_html_text(m.group(1))


def shingles_5(text: str) -> Set[str]:
    words = [w.lower() for w in re.findall(r"[a-zA-ZçğıöşüÇĞIİÖŞÜ0-9]+", text)]
    if len(words) < 5:
        return set(words)
    return {" ".join(words[i : i + 5]) for i in range(len(words) - 4)}


def jaccard(a: Set[str], b: Set[str]) -> float:
    if not a and not b:
        return 0.0
    union = len(a | b)
    return (len(a & b) / union) if union else 0.0


def run_checks() -> int:
    errors: List[str] = []
    warnings: List[str] = []

    print("=" * 72)
    print("  AdSense & Teknik SEO Hazırlık Denetimi (docs/ & website/)")
    print("=" * 72)

    # 1. Ana Sayfa Denetimi
    idx_path = DOCS_DIR / "index.html"
    if not idx_path.exists():
        errors.append("docs/index.html bulunamadı.")
    else:
        idx_html = idx_path.read_text(encoding="utf-8")
        forbidden_home = [
            ("skeleton-card", "Ana sayfada skeleton-card kaldı"),
            ("Yükleniyor...", "Ana sayfada 'Yükleniyor...' placeholder'ı kaldı"),
            ("... ilan", "Ana sayfada '... ilan' placeholder'ı kaldı"),
            ("21 Kasım 2026", "Ana sayfada sabit eski tarih '21 Kasım 2026' kaldı"),
            ("Güncel resmi ilanlar yükleniyor...", "Ana sayfada 'Güncel resmi ilanlar yükleniyor...' kaldı"),
        ]
        for token, msg in forbidden_home:
            if token in idx_html:
                errors.append(msg)

        ilan_links = set(re.findall(r'href="(/ilan/[^"]+)"', idx_html))
        haber_links = set(re.findall(r'href="(/haber/[^"]+)"', idx_html))
        home_words = word_count_main(idx_html)
        if len(ilan_links) < 12:
            errors.append(f"Ana sayfada yetersiz /ilan/ bağlantısı: {len(ilan_links)} (beklenen >= 12)")
        if len(haber_links) < 6:
            errors.append(f"Ana sayfada yetersiz /haber/ bağlantısı: {len(haber_links)} (beklenen >= 6)")
        if home_words < 900:
            errors.append(f"Ana sayfa görünür kelime sayısı yetersiz: {home_words} (beklenen >= 900)")
        print(f"[1] Ana sayfa: {home_words} kelime, {len(ilan_links)} /ilan/ linki, {len(haber_links)} /haber/ linki")

    # 2. İlan Detay Sayfaları (/ilan/*/index.html)
    ilan_files = sorted((DOCS_DIR / "ilan").glob("*/index.html")) if (DOCS_DIR / "ilan").exists() else []
    if not (25 <= len(ilan_files) <= 45):
        errors.append(f"/ilan/ sayfa sayısı aralık dışında: {len(ilan_files)} (beklenen 25–45)")

    jobs_json = json.loads((DOCS_DIR / "data" / "jobs.json").read_text(encoding="utf-8"))
    expired_ids = {str(j["id"]) for j in jobs_json.get("jobs", []) if j.get("status") == "SÜRESİ DOLDU" or j.get("is_cancellation")}

    ilan_words: List[int] = []
    ilan_shingle_sets: List[Set[str]] = []
    table_or_summary_ok = 0
    vague_h1s: List[str] = []
    expired_pages: List[str] = []

    for f in ilan_files:
        raw = f.read_text(encoding="utf-8")
        slug_dir = f.parent.name
        m_id = re.search(r"-(\d+)$", slug_dir)
        if m_id and m_id.group(1) in expired_ids:
            expired_pages.append(slug_dir)
        wc = word_count_main(raw)
        ilan_words.append(wc)
        main_txt = strip_html_text(extract_main_or_body(raw))
        ilan_shingle_sets.append(shingles_5(main_txt))
        if "<table" in raw or "Resmi Kılavuz Analizi" in raw:
            table_or_summary_ok += 1
        h1 = extract_h1(raw)
        if VAGUE_H1_RE.search(h1):
            vague_h1s.append(f"{slug_dir}: {h1}")

    avg_ilan_words = statistics.mean(ilan_words) if ilan_words else 0.0
    pair_sims: List[float] = []
    for i in range(len(ilan_shingle_sets)):
        for j in range(i + 1, len(ilan_shingle_sets)):
            pair_sims.append(jaccard(ilan_shingle_sets[i], ilan_shingle_sets[j]))
    median_jaccard = statistics.median(pair_sims) if pair_sims else 0.0
    table_ratio = (table_or_summary_ok / len(ilan_files)) if ilan_files else 0.0

    if avg_ilan_words < 550:
        errors.append(f"/ilan/ ortalama kelime sayısı yetersiz: {avg_ilan_words:.1f} (beklenen >= 550)")
    if median_jaccard >= 0.45:
        errors.append(f"/ilan/ medyan Jaccard benzerliği çok yüksek: {median_jaccard:.3f} (beklenen < 0.45)")
    if table_ratio < 0.80:
        errors.append(f"/ilan/ kadro tablosu/PDF özet oranı düşük: {table_ratio:.1%} (beklenen >= 80%)")
    if expired_pages:
        errors.append(f"Süresi dolmuş/iptal edilmiş ilan detay sayfaları bulundu: {expired_pages[:5]}")
    if vague_h1s:
        errors.append(f"Muplak H1 başlıklı ilanlar bulundu: {vague_h1s[:5]}")
    print(f"[2] İlan detay ({len(ilan_files)} sayfa): ort {avg_ilan_words:.0f}w, medyan Jaccard {median_jaccard:.3f}, tablo/özet %{table_ratio*100:.0f}, belirsiz H1={len(vague_h1s)}, süresi dolan={len(expired_pages)}")

    # 3. Rehber Makaleleri (/rehber/*/index.html)
    if str(ROOT_DIR) not in sys.path:
        sys.path.insert(0, str(ROOT_DIR))
    from modules.guides_data import GUIDES as _EXPECTED_GUIDES
    guide_files = sorted(
        p for p in (DOCS_DIR / "rehber").glob("*/index.html")
    ) if (DOCS_DIR / "rehber").exists() else []
    if len(guide_files) != len(_EXPECTED_GUIDES) or len(guide_files) < 20:
        errors.append(f"/rehber/ makale sayısı beklenen {len(_EXPECTED_GUIDES)} (>=20) değil: {len(guide_files)}")
    short_guides: List[str] = []
    missing_faq_ld: List[str] = []
    guide_wcs: List[int] = []
    for gf in guide_files:
        raw = gf.read_text(encoding="utf-8")
        wc = word_count_main(raw)
        guide_wcs.append(wc)
        if wc < 900:
            short_guides.append(f"{gf.parent.name} ({wc}w)")
        if '"FAQPage"' not in raw:
            missing_faq_ld.append(gf.parent.name)
    if short_guides:
        errors.append(f"900 kelimenin altında kalan rehber(ler): {short_guides}")
    if missing_faq_ld:
        errors.append(f"FAQPage JSON-LD eksik rehber(ler): {missing_faq_ld}")
    print(f"[3] Rehberler ({len(guide_files)} adet): min={min(guide_wcs) if guide_wcs else 0}w, ort={statistics.mean(guide_wcs) if guide_wcs else 0:.0f}w, FAQPage={len(guide_files)-len(missing_faq_ld)}/{len(guide_files)}")

    # 4. KPSS Puan Hesaplama Aracı
    kpss_path = DOCS_DIR / "araclar" / "kpss-puan-hesaplama" / "index.html"
    if not kpss_path.exists():
        errors.append("docs/araclar/kpss-puan-hesaplama/index.html bulunamadı.")
    else:
        raw = kpss_path.read_text(encoding="utf-8")
        kwc = word_count_main(raw)
        if kwc < 800:
            errors.append(f"KPSS Puan Hesaplama kelime sayısı yetersiz: {kwc}w (beklenen >= 800)")
        if '"FAQPage"' not in raw:
            errors.append("KPSS Puan Hesaplama sayfasında FAQPage JSON-LD eksik.")
        print(f"[4] KPSS Hesaplama Aracı: {kwc}w, FAQPage={'FAQPage' in raw}")

    # 4b. 2027 Memur Maaş & Zam Hesaplama Robotu
    salary_path = DOCS_DIR / "araclar" / "memur-maas-hesaplama" / "index.html"
    if not salary_path.exists():
        errors.append("docs/araclar/memur-maas-hesaplama/index.html bulunamadı.")
    else:
        sraw = salary_path.read_text(encoding="utf-8")
        swc = word_count_main(sraw)
        if swc < 850:
            errors.append(f"2027 Memur Maaş Hesaplama kelime sayısı yetersiz: {swc}w (beklenen >= 850)")
        if '"FAQPage"' not in sraw or '"WebApplication"' not in sraw:
            errors.append("2027 Memur Maaş Hesaplama sayfasında FAQPage veya WebApplication JSON-LD eksik.")
        print(f"[4b] 2027 Maaş Hesaplama Robotu: {swc}w, WebApp={'WebApplication' in sraw}, FAQPage={'FAQPage' in sraw}")

    # 4d. Araçlar Merkezi (/araclar/) & 3 Yeni Mevzuat Hesaplayıcısı
    tools_specs = [
        ("araclar/index.html", 450, "CollectionPage"),
        ("araclar/emekli-ikramiyesi-ve-kidem-tazminati/index.html", 850, "WebApplication"),
        ("araclar/4b-kadro-ve-bekleme-suresi/index.html", 850, "WebApplication"),
        ("araclar/derece-kademe-hesaplama/index.html", 850, "WebApplication"),
    ]
    tools_summary: List[str] = []
    for t_rel, t_min, t_schema in tools_specs:
        tp = DOCS_DIR / t_rel
        if not tp.exists():
            errors.append(f"docs/{t_rel} bulunamadı.")
            continue
        traw = tp.read_text(encoding="utf-8")
        twc = word_count_main(traw)
        if twc < t_min:
            errors.append(f"{t_rel} kelime sayısı yetersiz: {twc}w (beklenen >= {t_min})")
        if f'"{t_schema}"' not in traw or '"FAQPage"' not in traw:
            errors.append(f"{t_rel} sayfasında {t_schema} veya FAQPage JSON-LD eksik.")
        tools_summary.append(f"{t_rel.split('/')[1] or 'hub'}={twc}w")
    print(f"[4d] Araçlar Merkezi & 3 Yeni Hesaplayıcı: {', '.join(tools_summary)}")

    # 4c. İl, Kategori & Mezuniyet SEO Hub Sayfaları (/ilanlar/, /ilanlar/<il>/, /kategori/<slug>/, /mezuniyet/<slug>/)
    hub_dir_path = DOCS_DIR / "ilanlar" / "index.html"
    city_hub_files = sorted((DOCS_DIR / "ilanlar").glob("*/index.html")) if (DOCS_DIR / "ilanlar").exists() else []
    cat_hub_files = sorted((DOCS_DIR / "kategori").glob("*/index.html")) if (DOCS_DIR / "kategori").exists() else []
    edu_hub_files = sorted((DOCS_DIR / "mezuniyet").glob("*/index.html")) if (DOCS_DIR / "mezuniyet").exists() else []
    if not hub_dir_path.exists():
        errors.append("docs/ilanlar/index.html bulunamadı.")
    if not city_hub_files:
        errors.append("Hiç /ilanlar/<il>/ hub sayfası üretilmedi.")
    if not cat_hub_files:
        errors.append("Hiç /kategori/<slug>/ hub sayfası üretilmedi.")
    if not edu_hub_files:
        errors.append("Hiç /mezuniyet/<slug>/ hub sayfası üretilmedi.")
    short_hubs: List[str] = []
    missing_hub_ld: List[str] = []
    hub_wcs: List[int] = []
    for hf in ([hub_dir_path] if hub_dir_path.exists() else []) + city_hub_files + cat_hub_files + edu_hub_files:
        raw = hf.read_text(encoding="utf-8")
        wc = word_count_main(raw)
        hub_wcs.append(wc)
        rel_h = str(hf.relative_to(DOCS_DIR))
        if wc < 350:
            short_hubs.append(f"{rel_h} ({wc}w)")
        if '"CollectionPage"' not in raw or '"FAQPage"' not in raw:
            missing_hub_ld.append(rel_h)
    if short_hubs:
        errors.append(f"350 kelimenin altında kalan SEO hub sayfa(ları): {short_hubs[:6]}")
    if missing_hub_ld:
        errors.append(f"CollectionPage/FAQPage JSON-LD eksik hub sayfa(ları): {missing_hub_ld[:6]}")
    print(
        f"[4c] SEO Hub Sayfaları: 1 dizin + {len(city_hub_files)} il + {len(cat_hub_files)} kategori + {len(edu_hub_files)} mezuniyet "
        f"(min={min(hub_wcs) if hub_wcs else 0}w, ort={statistics.mean(hub_wcs) if hub_wcs else 0:.0f}w)"
    )

    # 5. Haber Sayfaları (/haber/*/index.html)
    haber_files = sorted((DOCS_DIR / "haber").glob("*/index.html")) if (DOCS_DIR / "haber").exists() else []
    short_news: List[str] = []
    bad_news_h1: List[str] = []
    boilerplate_news: List[str] = []
    offtopic_news: List[str] = []
    news_wcs: List[int] = []
    for hf in haber_files:
        raw = hf.read_text(encoding="utf-8")
        wc = word_count_main(raw)
        news_wcs.append(wc)
        if wc < 350:
            short_news.append(f"{hf.parent.name} ({wc}w)")
        h1 = extract_h1(raw)
        if h1.endswith("...") or h1.endswith("…") or "Açladı" in h1:
            bad_news_h1.append(f"{hf.parent.name}: {h1}")
        if "önemli detaylar netleşti" in raw.lower():
            boilerplate_news.append(hf.parent.name)

    from scrapers.content_filter import ContentFilterEngine as _CFE
    ed_news_path = DOCS_DIR / "data" / "editorial_news.json"
    if ed_news_path.exists():
        ed_payload = json.loads(ed_news_path.read_text(encoding="utf-8"))
        for art in ed_payload.get("articles", []):
            art_hl = str(art.get("headline") or "").strip()
            art_ex = str(art.get("excerpt") or "").strip()
            art_inst = str(art.get("institution") or "").strip()
            f_res = _CFE.filter_item(
                title=art_hl,
                summary=art_ex,
                content=re.sub(r"<[^>]+>", " ", str(art.get("body_html") or ""))[:1400],
                institution=art_inst,
                strict_mode=True,
            )
            if not f_res.is_allowed:
                offtopic_news.append(f"{art.get('slug')}: {art_hl[:55]} ({f_res.reject_reason})")

    if len(haber_files) < 12:
        errors.append(f"Yetersiz kamu haberi sayısı: {len(haber_files)} (beklenen >= 12)")
    if short_news:
        errors.append(f"350 kelimenin altında kalan haber(ler): {short_news}")
    if bad_news_h1:
        errors.append(f"Kusurlu haber başlıkları: {bad_news_h1}")
    if boilerplate_news:
        errors.append(f"Eski klişe şablon ('önemli detaylar netleşti') kalan haber(ler): {boilerplate_news[:6]}")
    if offtopic_news:
        errors.append(f"Alakasız/kamu-dışı haber tespit edildi ({len(offtopic_news)}): {offtopic_news[:6]}")
    print(
        f"[5] Haberler ({len(haber_files)} adet): min={min(news_wcs) if news_wcs else 0}w, "
        f"ort={statistics.mean(news_wcs) if news_wcs else 0:.0f}w, kusurlu başlık={len(bad_news_h1)}, "
        f"klişe={len(boilerplate_news)}, alakasız={len(offtopic_news)}"
    )

    # 6. Güvenlik, Hijyen, Seçici AdSense, Link Bütünlüğü & Sitemap
    if (WEBSITE_DIR / "admin").exists() or (DOCS_DIR / "admin").exists():
        errors.append("website/admin veya docs/admin klasörü hâlâ mevcut.")

    robots_path = DOCS_DIR / "robots.txt"
    robots_txt = robots_path.read_text(encoding="utf-8") if robots_path.exists() else ""
    for req_r in ("Disallow: /admin/", "Disallow: /patron/", "Mediapartners-Google", "news-sitemap.xml"):
        if req_r not in robots_txt:
            errors.append(f"docs/robots.txt içinde '{req_r}' eksik.")

    ads_path = DOCS_DIR / "ads.txt"
    ads_txt = ads_path.read_text(encoding="utf-8") if ads_path.exists() else ""
    if "pub-6698554585648483" not in ads_txt:
        errors.append("docs/ads.txt içinde yayıncı kimliği eksik.")

    no_adsense_paths = [
        "gizlilik-politikasi/index.html",
        "cerez-politikasi/index.html",
        "kullanim-kosullari/index.html",
        "hakkimizda/index.html",
        "iletisim/index.html",
        "kariyer-robotu/index.html",
        "patron/index.html",
        "bio/index.html",
        "link/index.html",
    ]
    for rel in no_adsense_paths:
        p = DOCS_DIR / rel
        if not p.exists():
            errors.append(f"Zorunlu sayfa eksik: docs/{rel}")
        elif "adsbygoogle.js" in p.read_text(encoding="utf-8"):
            errors.append(f"AdSense scripti olmaması gereken sayfada tespit edildi: docs/{rel}")

    # Kariyer robotu kapalıysa noindex kontrolü
    if str(ROOT_DIR) not in sys.path:
        sys.path.insert(0, str(ROOT_DIR))
    from modules.editorial_pipeline import load_patron_config
    from scripts.ssg_builder import is_career_robot_enabled

    robot_enabled = is_career_robot_enabled(load_patron_config())
    robot_html = (DOCS_DIR / "kariyer-robotu" / "index.html").read_text(encoding="utf-8")
    if not robot_enabled and "noindex" not in robot_html.lower():
        errors.append("kariyer_robot.enabled=False iken docs/kariyer-robotu/index.html içinde noindex meta etiketi yok.")

    # Kırık iç link kontrolü ve sitemap bütünlüğü (<script> içindeki JS şablonları hariç)
    broken_links: List[str] = []
    empty_tg_btns: List[str] = []
    all_html_files = list(DOCS_DIR.rglob("*.html"))
    for hf in all_html_files:
        raw = hf.read_text(encoding="utf-8", errors="ignore")
        if not hf.name.startswith("google"):
            for m_tg in re.finditer(r'<a\b[^>]*class="[^"]*header-tg-btn[^"]*"[^>]*>(.*?)</a>', raw, flags=re.S | re.I):
                if "<svg" not in m_tg.group(1).lower():
                    empty_tg_btns.append(str(hf.relative_to(DOCS_DIR)))
        html_no_script = re.sub(r"<script\b[^>]*>.*?</script>", " ", raw, flags=re.S | re.I)
        for href in re.findall(r'href="(/[^"#?]*)"', html_no_script):
            if href.startswith("//"):
                continue
            rel_target = href.lstrip("/")
            if not rel_target:
                target_file = DOCS_DIR / "index.html"
            elif rel_target.endswith("/"):
                target_file = DOCS_DIR / rel_target / "index.html"
            else:
                target_file = DOCS_DIR / rel_target
                if target_file.is_dir():
                    target_file = target_file / "index.html"
            if not target_file.exists():
                broken_links.append(f"{hf.relative_to(DOCS_DIR)} -> {href}")
    if broken_links:
        errors.append(f"Kırık iç linkler ({len(broken_links)} adet): {broken_links[:8]}")
    if empty_tg_btns:
        errors.append(f"İkonu eksik (.header-tg-btn içinde <svg> yok) sayfalar ({len(empty_tg_btns)}): {empty_tg_btns[:6]}")

    # Sitemap kontrolü
    sm_path = DOCS_DIR / "sitemap.xml"
    if not sm_path.exists():
        errors.append("docs/sitemap.xml bulunamadı.")
    else:
        sm_raw = sm_path.read_text(encoding="utf-8")
        root = ET.fromstring(sm_raw)
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        sm_locs = [el.text or "" for el in root.findall("s:url/s:loc", ns)]
        if any("?" in loc for loc in sm_locs):
            errors.append("docs/sitemap.xml içinde query string ('?') içeren URL var.")
        for loc in sm_locs:
            rel_p = loc.replace("https://kamupersonelrehberiniz.me", "").lstrip("/")
            check_f = DOCS_DIR / "index.html" if not rel_p else (DOCS_DIR / rel_p.rstrip("/") / "index.html")
            if not check_f.exists():
                errors.append(f"Sitemap URL diskte yok: {loc}")

    # 6b. RSS 2.0, Google News Sitemap, llms.txt, directApply: true kontrolü
    rss_path = DOCS_DIR / "rss.xml"
    rss_items = 0
    if not rss_path.exists():
        errors.append("docs/rss.xml bulunamadı.")
    else:
        try:
            rss_root = ET.fromstring(rss_path.read_text(encoding="utf-8"))
            rss_items = len(rss_root.findall("./channel/item"))
            if rss_items < 1:
                errors.append("docs/rss.xml içinde hiç <item> yok.")
        except ET.ParseError as exc:
            errors.append(f"docs/rss.xml XML parse hatası: {exc}")

    news_sm_path = DOCS_DIR / "news-sitemap.xml"
    news_sm_count = 0
    if not news_sm_path.exists():
        errors.append("docs/news-sitemap.xml bulunamadı.")
    else:
        try:
            nsm_root = ET.fromstring(news_sm_path.read_text(encoding="utf-8"))
            if not nsm_root.tag.endswith("urlset"):
                errors.append("docs/news-sitemap.xml kök etiketi <urlset> değil.")
            news_sm_count = len(nsm_root.findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url"))
        except ET.ParseError as exc:
            errors.append(f"docs/news-sitemap.xml XML parse hatası: {exc}")

    llms_path = DOCS_DIR / "llms.txt"
    llms_len = 0
    if not llms_path.exists():
        errors.append("docs/llms.txt bulunamadı.")
    else:
        llms_len = len(llms_path.read_text(encoding="utf-8").strip())
        if llms_len < 200:
            errors.append(f"docs/llms.txt çok kısa ({llms_len} karakter, beklenen >= 200).")

    direct_apply_true_pages = [
        f.parent.name for f in ilan_files
        if re.search(r'"directApply"\s*:\s*true', f.read_text(encoding="utf-8"), flags=re.I)
    ]
    if direct_apply_true_pages:
        errors.append(f"Dış başvuru ilanlarında directApply:true bulundu: {direct_apply_true_pages[:5]}")

    # website/ <-> docs/ eşlik kontrolü
    for check_rel in [
        "index.html", "robots.txt", "ads.txt", "sitemap.xml", "news-sitemap.xml",
        "rss.xml", "llms.txt", "sw.js", "site.webmanifest",
        "assets/js/portal.js", "assets/js/notify_center.js", "assets/js/bio_page.js",
        "assets/css/portal.css", "assets/css/editorial.css", "assets/css/bio.css",
        "assets/js/vendor/mp4-muxer.min.js", "assets/js/mp4_webcodecs_exporter.js",
        "assets/js/reels_motion_canvas.js", "assets/js/yt_shorts_motion_canvas.js",
        "assets/js/social_studio_ui.js", "patron/index.html",
        "bio/index.html", "link/index.html", "data/bio_links.json", "data/bio_summary.json",
        "assets/img/kpr_avatar_192.webp",
        "cerez-politikasi/index.html", "gizlilik-politikasi/index.html",
        "kariyer-robotu/index.html",
        "araclar/index.html",
        "araclar/memur-maas-hesaplama/index.html",
        "araclar/emekli-ikramiyesi-ve-kidem-tazminati/index.html",
        "araclar/4b-kadro-ve-bekleme-suresi/index.html",
        "araclar/derece-kademe-hesaplama/index.html",
        "ilanlar/index.html", "data/jobs.json", "data/editorial_news.json",
    ]:
        w_f = WEBSITE_DIR / check_rel
        d_f = DOCS_DIR / check_rel
        if not w_f.exists() or not d_f.exists() or w_f.read_bytes() != d_f.read_bytes():
            errors.append(f"website/ <-> docs/ eşitsizliği: {check_rel}")

    # 6c. Veri Tutarlılığı & Sıfır Çelişki Denetimi (docs/data/jobs.json + HTML sayfaları)
    from datetime import datetime as _dt, timedelta as _td, timezone as _tz
    today_tsi_iso = (_dt.now(_tz.utc) + _td(hours=3)).date().isoformat()
    contradictions: List[str] = []
    date_verified_cnt = 0
    jobs_by_id: Dict[int, Dict[str, Any]] = {}
    for j in jobs_json.get("jobs", []):
        jid = j.get("id")
        if jid is not None:
            jobs_by_id[int(jid)] = j
        sd = str(j.get("application_start_date") or "")[:10]
        ed = str(j.get("application_end_date") or "")[:10]
        if j.get("date_verified"):
            date_verified_cnt += 1
            if not ed:
                contradictions.append(f"ID={jid}: date_verified=True ama application_end_date boş")
        if sd and ed and ed < sd:
            contradictions.append(f"ID={jid}: bitiş ({ed}) < başlangıç ({sd})")
        if ed and ed < today_tsi_iso and j.get("status") != "SÜRESİ DOLDU" and not j.get("is_cancellation"):
            contradictions.append(f"ID={jid}: süresi dolmuş ({ed}) ama status={j.get('status')}")
        if j.get("date_source") == "unverified_db" and sd and ed:
            try:
                span_d = (_dt.fromisoformat(ed) - _dt.fromisoformat(sd)).days
                if span_d == 15:
                    contradictions.append(f"ID={jid}: doğrulanmamış sentetik +15g tarih kalıntısı ({sd}..{ed})")
            except ValueError:
                pass
        if j.get("is_upcoming") and j.get("status") == "BAŞVURUYA AÇIK":
            contradictions.append(f"ID={jid}: is_upcoming=True ama status=BAŞVURUYA AÇIK")
        rv = j.get("req_v2") or {}
        if j.get("pdf_verified") and (rv.get("positions") or []) and (rv.get("education_allowed") or []):
            if "Belirtilmiştir" in str(j.get("education_level") or ""):
                contradictions.append(f"ID={jid}: pdf_verified=True ve education_allowed var ama education_level placeholder")
        if j.get("detail_url"):
            if j.get("is_cancellation") or j.get("is_non_recruitment") or j.get("status") == "SÜRESİ DOLDU":
                contradictions.append(f"ID={jid}: iptal/alım-dışı/süresi dolan ilanın /ilan/ sayfası var ({j.get('detail_url')})")

    forbidden_html_tokens = (
        "Son: Resmi Kılavuzda",
        "Son: Aktif İlan",
        "Resmi İlanda Belirtilmiştir",
        "Resmi Kılavuzda Belirtilmiştir",
        "pdf_explicit_range",
        "sbb_portal_listing",
        "neutralized_synthetic",
    )
    for html_p in all_html_files:
        if "patron/" in str(html_p).replace("\\", "/"):
            continue
        htxt = html_p.read_text(encoding="utf-8")
        for tok in forbidden_html_tokens:
            if tok in htxt:
                contradictions.append(f"{html_p.relative_to(DOCS_DIR)}: yasaklı yanıltıcı/teknik metin '{tok}'")
                break
        if "/ilan/" in str(html_p).replace("\\", "/") and re.search(r"münhal\s+(?:birinci|ikinci|üçüncü)\s+sınıf\s+noter", htxt, re.I):
            contradictions.append(f"{html_p.relative_to(DOCS_DIR)}: alım-dışı noterlik nakil ilanı")

    if contradictions:
        errors.append(f"Veri tutarsızlığı/çelişkisi tespit edildi ({len(contradictions)}): {contradictions[:8]}")

    print(f"[6] Hijyen & Bütünlük: kırık link={len(broken_links)}, ikonsuz TG={len(empty_tg_btns)}, HTML dosyası={len(all_html_files)}")
    print(f"[6b] Besleme & GEO: RSS={rss_items} öğe, NewsSitemap={news_sm_count} haber, llms.txt={llms_len} kar, directApply:true={len(direct_apply_true_pages)}")
    print(f"[6c] Veri Tutarlılığı: doğrulanmış tarih={date_verified_cnt}/{len(jobs_json.get('jobs', []))}, çelişki={len(contradictions)}")
    if warnings:
        print("\nUYARILAR:")
        for w in warnings:
            print(f"  - {w}")
    if errors:
        print("\n❌ BAŞARISIZ KAPILAR:")
        for e in errors:
            print(f"  - {e}")
        print("=" * 72)
        return 1

    print("\n✅ TÜM ADSENSE VE TEKNİK SEO KAPILARI %100 GEÇİLDİ!")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    sys.exit(run_checks())
