"""
Organik SEO Büyüme Sayfaları Test Paketi
========================================
2027 Memur Maaş Hesaplama Robotu, programmatik İl/Kategori SEO hub sayfaları,
thin-content eşiği (>=3 ilan), JSON-LD geçerliliği, JS sözdizimi ve sitemap/parity
denetimlerini harici bağımlılık olmadan (stdlib + node) doğrular.
"""

import json
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from modules.seo_growth_pages import (
    CATEGORY_HUB_SPECS,
    EDUCATION_HUB_SPECS,
    TURKEY_PROVINCES,
    _tr_locative,
    build_seo_hub_pages,
    extract_job_city_slugs,
)


def _extract_json_ld_blocks(html_text: str):
    blocks = re.findall(
        r'<script\s+type="application/ld\+json">\s*(.*?)\s*</script>',
        html_text,
        flags=re.S | re.I,
    )
    return [json.loads(b.replace("<\\/", "</")) for b in blocks]


class TestSeoGrowthHelpers(unittest.TestCase):
    def test_turkey_provinces_complete(self):
        self.assertEqual(len(TURKEY_PROVINCES), 81)
        self.assertEqual(TURKEY_PROVINCES["ankara"], "Ankara")
        self.assertEqual(TURKEY_PROVINCES["istanbul"], "İstanbul")
        self.assertEqual(TURKEY_PROVINCES["izmir"], "İzmir")
        self.assertEqual(TURKEY_PROVINCES["kahramanmaras"], "Kahramanmaraş")
        self.assertEqual(TURKEY_PROVINCES["sanliurfa"], "Şanlıurfa")

    def test_tr_locative_harmony(self):
        self.assertEqual(_tr_locative("Ankara"), "Ankara’da")
        self.assertEqual(_tr_locative("İstanbul"), "İstanbul’da")
        self.assertEqual(_tr_locative("İzmir"), "İzmir’de")
        self.assertEqual(_tr_locative("Gaziantep"), "Gaziantep’te")
        self.assertEqual(_tr_locative("Tokat"), "Tokat’ta")
        self.assertEqual(_tr_locative("Kars"), "Kars’ta")
        self.assertEqual(_tr_locative("Bursa"), "Bursa’da")
        self.assertEqual(_tr_locative("Düzce"), "Düzce’de")

    def test_extract_job_city_slugs_handles_single_multi_and_national(self):
        self.assertEqual(extract_job_city_slugs({"city": "Ankara", "institution": "Test"}), ["ankara"])
        self.assertEqual(
            extract_job_city_slugs({"city": "İstanbul, Ankara / İzmir", "institution": "Test"}),
            ["istanbul", "ankara", "izmir"],
        )
        # Eski ad / kısaltma normalizasyonu (İçel -> mersin, Afyon -> afyonkarahisar)
        self.assertEqual(
            extract_job_city_slugs({"city": "İçel, Afyon"}),
            ["mersin", "afyonkarahisar"],
        )
        # Türkiye Geneli boş döner (yalnızca yapısal şehirler)
        self.assertEqual(
            extract_job_city_slugs({"city": "Türkiye Geneli", "institution": "Sağlık Bakanlığı"}),
            [],
        )
        # req_v2.cities alanı desteklenir
        self.assertEqual(
            extract_job_city_slugs({"city": "Belirtilmemiş", "req_v2": {"cities": ["Konya"]}}),
            ["konya"],
        )

    def test_min_jobs_per_hub_thin_content_guard_and_stale_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            wdir = Path(tmp)
            # Eski / eşik altında kalacak yetim klasör simülasyonu
            stale_city = wdir / "ilanlar" / "bayburt"
            stale_city.mkdir(parents=True)
            (stale_city / "index.html").write_text("stale", encoding="utf-8")

            stale_cat = wdir / "kategori" / "eski-kategori"
            stale_cat.mkdir(parents=True)
            (stale_cat / "index.html").write_text("stale", encoding="utf-8")

            stale_edu = wdir / "mezuniyet" / "eski-mezuniyet"
            stale_edu.mkdir(parents=True)
            (stale_edu / "index.html").write_text("stale", encoding="utf-8")

            sample_jobs = [
                {
                    "id": 101,
                    "title": "Ankara Memur Alımı 1",
                    "institution": "Ankara Büyükşehir Belediyesi",
                    "city": "Ankara",
                    "category": "Belediye",
                    "category_slug": "belediye",
                    "total_positions": 10,
                    "inferred_is_kpss_free": True,
                    "inferred_education": ["lise"],
                },
                {
                    "id": 102,
                    "title": "Ankara Memur Alımı 2",
                    "institution": "Çankaya Belediyesi",
                    "city": "Ankara",
                    "category": "Belediye",
                    "category_slug": "belediye",
                    "total_positions": 5,
                    "inferred_is_kpss_free": True,
                    "inferred_education": ["lise"],
                },
                {
                    "id": 103,
                    "title": "Ankara Memur Alımı 3",
                    "institution": "Keçiören Belediyesi",
                    "city": "Ankara",
                    "category": "Belediye",
                    "category_slug": "belediye",
                    "total_positions": 8,
                    "inferred_is_kpss_free": True,
                    "inferred_education": ["lise"],
                },
                # Sadece 2 ilan alan il -> thin content eşiği (3) altında kalmalı!
                {
                    "id": 104,
                    "title": "Sinop İlanı 1",
                    "institution": "Sinop Üniversitesi",
                    "city": "Sinop",
                    "category": "Üniversite",
                    "category_slug": "akademik",
                    "total_positions": 2,
                    "inferred_education": ["lisans"],
                },
                {
                    "id": 105,
                    "title": "Sinop İlanı 2",
                    "institution": "Sinop Belediyesi",
                    "city": "Sinop",
                    "category": "Belediye",
                    "category_slug": "belediye",
                    "total_positions": 2,
                    "inferred_education": ["lisans"],
                },
            ]

            def dummy_shell(**kwargs):
                ld_json = json.dumps(kwargs.get("json_ld") or [], ensure_ascii=False)
                return f"<html><body><script type=\"application/ld+json\">{ld_json}</script>{kwargs['body_html']}</body></html>"

            def dummy_write(base_dir: Path, rel_path: str, content: str):
                target = base_dir / rel_path.lstrip("/")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")

            def dummy_match(job, cat):
                if cat == "kpss_sartsiz":
                    return bool(job.get("inferred_is_kpss_free"))
                return job.get("category_slug") == cat

            def dummy_edu_match(job, edu):
                return edu in (job.get("inferred_education") or [])

            # Geriye dönük uyumluluk: match_portal_edu olmadan çağrı çalışmalı
            build_seo_hub_pages(
                website_dir=wdir,
                open_jobs=sample_jobs,
                job_slug_map={101: "/ilan/ankara-101/"},
                match_portal_cat=dummy_match,
                render_page_shell=dummy_shell,
                write_html=dummy_write,
                min_jobs_per_hub=3,
                today="2026-12-25",
            )
            self.assertTrue(stale_edu.exists())

            urls, meta = build_seo_hub_pages(
                website_dir=wdir,
                open_jobs=sample_jobs,
                job_slug_map={101: "/ilan/ankara-101/"},
                match_portal_cat=dummy_match,
                render_page_shell=dummy_shell,
                write_html=dummy_write,
                min_jobs_per_hub=3,
                today="2026-12-25",
                match_portal_edu=dummy_edu_match,
            )

            # Ankara (>=3) üretilmeli, Sinop (<3) üretilmemeli, yetim klasörler silinmeli
            self.assertTrue((wdir / "ilanlar" / "ankara" / "index.html").exists())
            self.assertFalse((wdir / "ilanlar" / "sinop").exists())
            self.assertFalse(stale_city.exists())
            self.assertFalse(stale_cat.exists())
            self.assertFalse(stale_edu.exists())
            self.assertTrue((wdir / "kategori" / "belediye-ilanlari" / "index.html").exists())
            self.assertTrue((wdir / "kategori" / "kpss-sartsiz-ilanlar" / "index.html").exists())
            self.assertTrue((wdir / "mezuniyet" / "lise-mezunu-memur-alimlari" / "index.html").exists())
            self.assertFalse((wdir / "mezuniyet" / "lisans-memur-alimlari").exists())
            self.assertEqual([c["slug"] for c in meta["cities"]], ["ankara"])
            self.assertEqual([e["slug"] for e in meta["educations"]], ["lise-mezunu-memur-alimlari"])
            # /ilan/ankara-101/ çift /ilan/ önekine dönüşmemiş olmalı
            ankara_html = (wdir / "ilanlar" / "ankara" / "index.html").read_text(encoding="utf-8")
            self.assertIn('href="/ilan/ankara-101/"', ankara_html)
            self.assertNotIn("/ilan//ilan/", ankara_html)
            self.assertTrue(any(u[0] == "/ilanlar/" for u in urls))


class TestBuiltSeoArtifacts(unittest.TestCase):
    DOCS_DIR = ROOT_DIR / "docs"

    def test_salary_calculator_page_and_js_syntax(self):
        sal_path = self.DOCS_DIR / "araclar" / "memur-maas-hesaplama" / "index.html"
        self.assertTrue(sal_path.exists(), "2027 Memur Maaş Hesaplama sayfası docs/ altında yok")
        raw = sal_path.read_text(encoding="utf-8")

        # Resmi HMB katsayısı ve 2027 formül doğrulaması
        self.assertIn("1,575512", raw)
        self.assertIn("73.729,87", raw)

        # JSON-LD doğrulaması
        lds = _extract_json_ld_blocks(raw)
        types = {d.get("@type") for d in lds if isinstance(d, dict)}
        self.assertIn("WebApplication", types)
        self.assertIn("BreadcrumbList", types)
        self.assertIn("FAQPage", types)

        # Inline JS sözdizimi doğrulaması (node --check)
        scripts = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", raw, flags=re.S | re.I)
        calc_scripts = [s for s in scripts if "BASE_COEFF_2026_H2" in s]
        self.assertEqual(len(calc_scripts), 1, "Maaş hesaplayıcı inline JS bloğu bulunamadı")
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=True) as tf:
            tf.write(calc_scripts[0])
            tf.flush()
            res = subprocess.run(["node", "--check", tf.name], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"Maaş hesaplayıcı JS sözdizimi hatası: {res.stderr}")

    def test_hub_pages_and_rehber_index_json_ld(self):
        targets = [
            self.DOCS_DIR / "ilanlar" / "index.html",
            self.DOCS_DIR / "ilanlar" / "ankara" / "index.html",
            self.DOCS_DIR / "kategori" / "kpss-sartsiz-ilanlar" / "index.html",
            self.DOCS_DIR / "rehber" / "index.html",
        ]
        for path in targets:
            self.assertTrue(path.exists(), f"Beklenen sayfa eksik: {path}")
            lds = _extract_json_ld_blocks(path.read_text(encoding="utf-8"))
            types = {d.get("@type") for d in lds if isinstance(d, dict)}
            self.assertIn("CollectionPage", types, f"{path} CollectionPage JSON-LD eksik")
            self.assertIn("BreadcrumbList", types, f"{path} BreadcrumbList JSON-LD eksik")
            if path.parent.name != "rehber":
                self.assertIn("FAQPage", types, f"{path} FAQPage JSON-LD eksik")

    def test_sitemap_contains_new_seo_pages_without_queries(self):
        sm_path = self.DOCS_DIR / "sitemap.xml"
        root = ET.fromstring(sm_path.read_text(encoding="utf-8"))
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = [el.text or "" for el in root.findall("s:url/s:loc", ns)]
        self.assertIn("https://kamupersonelrehberiniz.me/araclar/memur-maas-hesaplama/", locs)
        self.assertIn("https://kamupersonelrehberiniz.me/ilanlar/", locs)
        self.assertTrue(any("/ilanlar/ankara/" in loc for loc in locs))
        self.assertTrue(any("/kategori/kpss-sartsiz-ilanlar/" in loc for loc in locs))
        self.assertFalse(any("?" in loc for loc in locs))

    def test_homepage_links_to_new_tools_and_hubs(self):
        home = (self.DOCS_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="/araclar/memur-maas-hesaplama/"', home)
        self.assertIn('href="/ilanlar/"', home)
        self.assertIn('href="/ilanlar/ankara/"', home)
        self.assertIn('href="/kategori/kpss-sartsiz-ilanlar/"', home)

    def test_category_hub_specs_unique_slugs(self):
        slugs = [s["slug"] for s in CATEGORY_HUB_SPECS]
        self.assertEqual(len(slugs), len(set(slugs)))

    def test_education_hub_specs_unique_slugs(self):
        slugs = [s["slug"] for s in EDUCATION_HUB_SPECS]
        self.assertEqual(len(slugs), len(set(slugs)))
        self.assertGreaterEqual(len(slugs), 4)

    def test_education_hub_page_and_sitemap(self):
        edu_path = self.DOCS_DIR / "mezuniyet" / "lise-mezunu-memur-alimlari" / "index.html"
        self.assertTrue(edu_path.exists(), f"Beklenen mezuniyet hub eksik: {edu_path}")
        lds = _extract_json_ld_blocks(edu_path.read_text(encoding="utf-8"))
        types = {d.get("@type") for d in lds if isinstance(d, dict)}
        self.assertIn("CollectionPage", types)
        self.assertIn("BreadcrumbList", types)
        self.assertIn("FAQPage", types)

        sm_root = ET.fromstring((self.DOCS_DIR / "sitemap.xml").read_text(encoding="utf-8"))
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = [el.text or "" for el in sm_root.findall("s:url/s:loc", ns)]
        self.assertIn("https://kamupersonelrehberiniz.me/mezuniyet/lise-mezunu-memur-alimlari/", locs)

    def test_rss_feed_news_sitemap_and_llms_txt(self):
        rss_path = self.DOCS_DIR / "rss.xml"
        self.assertTrue(rss_path.exists())
        rss_raw = rss_path.read_text(encoding="utf-8")
        self.assertNotIn("/ilan//ilan/", rss_raw)
        rss_root = ET.fromstring(rss_raw)
        channel = rss_root.find("./channel")
        self.assertIsNotNone(channel)
        items = channel.findall("item")
        self.assertGreaterEqual(len(items), 1)

        nsm_path = self.DOCS_DIR / "news-sitemap.xml"
        self.assertTrue(nsm_path.exists())
        nsm_root = ET.fromstring(nsm_path.read_text(encoding="utf-8"))
        self.assertTrue(nsm_root.tag.endswith("urlset"))
        ns = {
            "s": "http://www.sitemaps.org/schemas/sitemap/0.9",
            "news": "http://www.google.com/schemas/sitemap-news/0.9",
        }
        now_tr = datetime.now(timezone(timedelta(hours=3)))
        for pub_el in nsm_root.findall("s:url/news:news/news:publication_date", ns):
            dt = datetime.fromisoformat((pub_el.text or "").strip())
            self.assertLessEqual(now_tr - dt, timedelta(hours=49), f"News sitemap 48s dışı haber: {pub_el.text}")

        llms_path = self.DOCS_DIR / "llms.txt"
        self.assertTrue(llms_path.exists())
        llms_txt = llms_path.read_text(encoding="utf-8")
        self.assertIn("/araclar/memur-maas-hesaplama/", llms_txt)
        self.assertIn("/rss.xml", llms_txt)

    def test_job_posting_and_news_and_kpss_schemas(self):
        ilan_files = sorted((self.DOCS_DIR / "ilan").glob("*/index.html"))
        self.assertGreater(len(ilan_files), 0)
        found_valid_job = False
        for jf in ilan_files:
            lds = _extract_json_ld_blocks(jf.read_text(encoding="utf-8"))
            for d in lds:
                if isinstance(d, dict) and d.get("@type") == "JobPosting":
                    self.assertIs(d.get("directApply"), False, f"{jf} directApply False olmalı")
                    if len(str(d.get("description") or "")) >= 220 and d.get("jobLocation"):
                        found_valid_job = True
        self.assertTrue(found_valid_job, "Zengin açıklamalı ve jobLocation içeren JobPosting bulunamadı")

        haber_files = sorted((self.DOCS_DIR / "haber").glob("*/index.html"))
        self.assertGreater(len(haber_files), 0)
        found_news_ld = False
        for hf in haber_files[:5]:
            lds = _extract_json_ld_blocks(hf.read_text(encoding="utf-8"))
            types = {d.get("@type") for d in lds if isinstance(d, dict)}
            if "NewsArticle" in types and "BreadcrumbList" in types:
                na = next(d for d in lds if isinstance(d, dict) and d.get("@type") == "NewsArticle")
                self.assertEqual(na.get("inLanguage"), "tr-TR")
                self.assertTrue(na.get("articleSection"))
                found_news_ld = True
                break
        self.assertTrue(found_news_ld)

        haberler_lds = _extract_json_ld_blocks((self.DOCS_DIR / "haberler" / "index.html").read_text(encoding="utf-8"))
        self.assertIn("CollectionPage", {d.get("@type") for d in haberler_lds if isinstance(d, dict)})

        kpss_lds = _extract_json_ld_blocks((self.DOCS_DIR / "araclar" / "kpss-puan-hesaplama" / "index.html").read_text(encoding="utf-8"))
        self.assertIn("WebApplication", {d.get("@type") for d in kpss_lds if isinstance(d, dict)})

    def test_homepage_semantic_h1_rss_and_portal_js_query(self):
        home = (self.DOCS_DIR / "index.html").read_text(encoding="utf-8")
        h1s = re.findall(r"<h1\b[^>]*>.*?</h1>", home, flags=re.S | re.I)
        self.assertEqual(len(h1s), 1, f"Ana sayfada tam 1 adet <h1> olmalı, bulundu: {len(h1s)}")
        self.assertIn('href="/mezuniyet/', home)
        self.assertIn('type="application/rss+xml"', home)

        portal_js = (self.DOCS_DIR / "assets" / "js" / "portal.js").read_text(encoding="utf-8")
        self.assertIn("deadline_asc", portal_js)
        self.assertIn("portalFilterUrgent", portal_js)
        self.assertIn("URLSearchParams", portal_js)


if __name__ == "__main__":
    unittest.main(verbosity=2)
