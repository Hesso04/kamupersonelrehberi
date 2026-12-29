"""
Kamu Personel Rehberi — Büyüme Araçları, Bildirim Merkezi, Bio Hub ve Yeni Rehber Testleri
===========================================================================================
1. JS sözdizimi (node --check): notify_center.js, bio_page.js, 3 yeni hesaplayıcı ve patron/index.html inline script'leri
2. Node.js vm üzerinden birebir mevzuat matematiği (HMB Temmuz 2026, ÇSGB Ek 70, 1475/4857, 7433, 657 m.36/43/64)
3. bio_links.json şema, boş URL koruması ve website <-> docs byte-parity
4. /bio/ ve /link/ sayfalarında sıfır AdSense + /link/ noindex kontrolü
5. 4 yeni evergreen rehberin kelime sayısı (>= 900w) ve FAQPage JSON-LD kontrolü
6. Ana sayfada portal.js?v=9.0.0 bütünlüğü, #kpr-notify-btn ve notify_center.js varlığı
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
WEBSITE_DIR = ROOT_DIR / "website"
DOCS_DIR = ROOT_DIR / "docs"

NEW_GUIDE_SLUGS = [
    "iskur-kamu-isci-alimi-basvuru-rehberi",
    "saglik-bakanligi-personel-ve-isci-alimi-rehberi",
    "cocuk-gelisimi-ve-sosyal-hizmetler-kamu-alimi-rehberi",
    "enerji-ve-kit-kurumlari-personel-alimi-rehberi",
]

CALC_PAGES = [
    "araclar/emekli-ikramiyesi-ve-kidem-tazminati/index.html",
    "araclar/4b-kadro-ve-bekleme-suresi/index.html",
    "araclar/derece-kademe-hesaplama/index.html",
]


def _extract_inline_scripts(html_text: str) -> list[str]:
    scripts: list[str] = []
    for m in re.finditer(r"<script\b([^>]*)>(.*?)</script>", html_text, flags=re.S | re.I):
        attrs = m.group(1)
        body = m.group(2).strip()
        if not body:
            continue
        if re.search(r"\bsrc\s*=", attrs, flags=re.I):
            continue
        if re.search(r'type\s*=\s*["\']application/ld\+json["\']', attrs, flags=re.I):
            continue
        scripts.append(body)
    return scripts


def _node_check_text(js_code: str, label: str) -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=True) as tmp:
        tmp.write(js_code)
        tmp.flush()
        proc = subprocess.run(["node", "--check", tmp.name], capture_output=True, text=True)
        if proc.returncode != 0:
            raise AssertionError(f"node --check başarısız ({label}):\n{proc.stderr or proc.stdout}")


def _word_count_main(html_raw: str) -> int:
    m = re.search(r"<main\b[^>]*>(.*?)</main>", html_raw, flags=re.S | re.I)
    chunk = m.group(1) if m else html_raw
    chunk = re.sub(r"<(script|style|noscript)\b[^>]*>.*?</\1>", " ", chunk, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", chunk)
    return len(re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşü0-9]+", text))


def test_js_syntax() -> None:
    for rel in ("assets/js/notify_center.js", "assets/js/bio_page.js"):
        js_path = WEBSITE_DIR / rel
        assert js_path.exists(), f"Eksik JS dosyası: {js_path}"
        proc = subprocess.run(["node", "--check", str(js_path)], capture_output=True, text=True)
        assert proc.returncode == 0, f"node --check hatası ({rel}): {proc.stderr}"

    for rel in CALC_PAGES:
        raw = (DOCS_DIR / rel).read_text(encoding="utf-8")
        scripts = _extract_inline_scripts(raw)
        assert scripts, f"{rel} içinde inline script bulunamadı."
        for idx, sc in enumerate(scripts):
            _node_check_text(sc, f"{rel}#script{idx}")

    patron_raw = (WEBSITE_DIR / "patron/index.html").read_text(encoding="utf-8")
    patron_scripts = _extract_inline_scripts(patron_raw)
    assert patron_scripts, "patron/index.html içinde inline script bulunamadı."
    for idx, sc in enumerate(patron_scripts):
        _node_check_text(sc, f"patron/index.html#script{idx}")
    print("[PASS] JS sözdizimi (notify_center, bio_page, 3 hesaplayıcı, patron/index.html)")


def test_calculator_math_via_node() -> None:
    emekli_scripts = _extract_inline_scripts((DOCS_DIR / CALC_PAGES[0]).read_text(encoding="utf-8"))
    fb_scripts = _extract_inline_scripts((DOCS_DIR / CALC_PAGES[1]).read_text(encoding="utf-8"))
    derece_scripts = _extract_inline_scripts((DOCS_DIR / CALC_PAGES[2]).read_text(encoding="utf-8"))

    emekli_js = next(s for s in emekli_scripts if "KPR_CALC_EMEKLI" in s)
    fb_js = next(s for s in fb_scripts if "KPR_CALC_4B" in s)
    derece_js = next(s for s in derece_scripts if "KPR_CALC_DERECE" in s)

    harness = r"""
const vm = require('vm');
const assert = require('assert');

function runScript(code) {
  const dummyEl = () => ({
    value: '', checked: false, textContent: '', innerHTML: '', hidden: false,
    style: {}, classList: { add(){}, remove(){}, toggle(){} },
    setAttribute(){}, getAttribute(){ return ''; }, addEventListener(){},
    appendChild(){}, remove(){}, querySelector(){ return null; }, querySelectorAll(){ return []; }
  });
  const win = {};
  const ctx = {
    window: win,
    document: {
      getElementById: () => dummyEl(),
      querySelectorAll: () => [],
      addEventListener: () => {},
      createElement: dummyEl,
      readyState: 'loading'
    },
    console,
    Math, Date, Number, String, parseInt, parseFloat, isFinite, isNaN,
    Intl, Array, Object, JSON
  };
  win.document = ctx.document;
  vm.runInNewContext(code, ctx);
  return win;
}

const emCode = process.env.EM_JS;
const fbCode = process.env.FB_JS;
const dkCode = process.env.DK_JS;

// 1. Emekli İkramiyesi & Kıdem/İhbar
const em = runScript(emCode).KPR_CALC_EMEKLI;
const m8000 = em.calcMemur({ degree: 1, step: 4, ekGosterge: 8000, years: 25, rate: 0 });
assert(Math.abs(m8000.yearAmt - 73729.87) < 0.05, '1/4 ek=8000 yearAmt expected ~73729.87, got ' + m8000.yearAmt);

const m3600 = em.calcMemur({ degree: 1, step: 4, ekGosterge: 3600, years: 30, rate: 0 });
assert(Math.abs(m3600.total - 1689613.80) < 1.5, '1/4 ek=3600 30y total expected ~1689613.80, got ' + m3600.total);

const m4800 = em.calcMemur({ degree: 1, step: 4, ekGosterge: 4800, years: 30, rate: 0 });
assert(Math.abs(m4800.total - 1836136.42) < 1.5, '1/4 ek=4800 30y total expected ~1836136.42, got ' + m4800.total);

const i1 = em.calcIsci({ years: 7, months: 5, days: 0, grossWage: 60000, rate: 0 });
assert(Math.abs(i1.grossKidem - 445000) < 0.05, 'grossKidem expected 445000, got ' + i1.grossKidem);
assert(Math.abs(i1.stampTax - 3377.55) < 0.05, 'stampTax expected 3377.55, got ' + i1.stampTax);
assert(Math.abs(i1.netKidem - 441622.45) < 0.05, 'netKidem expected 441622.45, got ' + i1.netKidem);

const i2 = em.calcIsci({ years: 0, months: 11, days: 29, grossWage: 50000, rate: 0 });
assert.strictEqual(i2.eligible, false, '<1y must be ineligible');
assert.strictEqual(i2.grossKidem, 0, '<1y grossKidem must be 0');

const i3 = em.calcIsci({ years: 10, months: 0, days: 0, grossWage: 95000, rate: 0 });
assert.strictEqual(i3.capped, true, '95000 must be capped at 73729.87');
assert(Math.abs(i3.grossKidem - 737298.70) < 0.1, 'capped 10y grossKidem expected 737298.70, got ' + i3.grossKidem);

assert.strictEqual(em.getNoticeDays(182).days, 14);
assert.strictEqual(em.getNoticeDays(183).days, 28);
assert.strictEqual(em.getNoticeDays(548).days, 28);
assert.strictEqual(em.getNoticeDays(549).days, 42);
assert.strictEqual(em.getNoticeDays(1095).days, 42);
assert.strictEqual(em.getNoticeDays(1096).days, 56);

// 2. 4/B 3+1 Kadro & 1 Yıl Bekleme
const fb = runScript(fbCode).KPR_CALC_4B;
const isoLocal = d => `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
const k1 = fb.calcKadro('2024-03-01', 0, '2026-12-29');
assert.strictEqual(isoLocal(k1.kadro), '2027-03-01', 'kadro date mismatch: ' + isoLocal(k1.kadro));
assert.strictEqual(isoLocal(k1.tayin), '2028-03-01', 'tayin date mismatch: ' + isoLocal(k1.tayin));
assert(k1.rem > 0, 'k1 rem must be > 0');

const k2 = fb.calcKadro('2024-03-01', 60, '2026-12-29');
assert.strictEqual(isoLocal(k2.kadro), '2027-04-30', 'kadro +60d mismatch: ' + isoLocal(k2.kadro));

const b1 = fb.calcBekleme('2026-06-01', 'resign', '2026-12-29');
assert.strictEqual(b1.exempt, false);
assert.strictEqual(isoLocal(b1.elig), '2027-06-01');
assert(b1.rem > 0);

const b2 = fb.calcBekleme('2026-06-01', 'unvan', '2026-12-29');
assert.strictEqual(b2.exempt, true);
assert.strictEqual(b2.rem, 0);

// 3. Derece–Kademe (657 DMK m.36/43/64)
const dk = runScript(dkCode).KPR_CALC_DERECE;
const d1 = dk.calc({ edu: 'lisans', serviceYears: 9, priorYears: 0, bonus8: false, prep: false, msc: false, phd: false });
assert.strictEqual(d1.label, '6/1', 'lisans 9y expected 6/1, got ' + d1.label);
assert.strictEqual(d1.indicator, 760, '6/1 indicator expected 760, got ' + d1.indicator);

const d2 = dk.calc({ edu: 'lisans', serviceYears: 8, priorYears: 0, bonus8: true, prep: false, msc: false, phd: false });
assert.strictEqual(d2.label, '6/1', 'lisans 8y + bonus8 expected 6/1, got ' + d2.label);
assert.strictEqual(d2.bonus8, 1);
assert.strictEqual(d2.indicator, 760);

const d3 = dk.calc({ edu: 'lisans', serviceYears: 50, priorYears: 0, bonus8: true, prep: false, msc: false, phd: false });
assert.strictEqual(d3.label, '1/4', 'lisans 50y must cap at 1/4, got ' + d3.label);
assert.strictEqual(d3.atCeiling, true);
assert.strictEqual(d3.indicator, 1500);

const d4 = dk.calc({ edu: 'lisans', serviceYears: 0, priorYears: 0, bonus8: false, prep: false, msc: true, phd: true });
assert.strictEqual(d4.label, '8/1', 'lisans msc+phd must be 8/1 (+3 kademe cap), got ' + d4.label);

console.log('MATH_OK');
"""
    import os
    env = dict(os.environ)
    env["EM_JS"] = emekli_js
    env["FB_JS"] = fb_js
    env["DK_JS"] = derece_js
    proc = subprocess.run(["node", "-e", harness], env=env, capture_output=True, text=True)
    assert proc.returncode == 0, f"Matematik testi başarısız:\n{proc.stderr or proc.stdout}"
    assert "MATH_OK" in proc.stdout
    print("[PASS] Mevzuat hesaplama matematiği (HMB 2026, ÇSGB Ek 70, 1475/4857, 7433, 657 m.36/43/64)")


def test_bio_and_adsense_hygiene() -> None:
    w_bio = WEBSITE_DIR / "data/bio_links.json"
    d_bio = DOCS_DIR / "data/bio_links.json"
    assert w_bio.exists() and d_bio.exists(), "bio_links.json eksik."
    assert w_bio.read_bytes() == d_bio.read_bytes(), "website/ <-> docs/ bio_links.json eşitsiz."

    w_sum = WEBSITE_DIR / "data/bio_summary.json"
    d_sum = DOCS_DIR / "data/bio_summary.json"
    assert w_sum.exists() and d_sum.exists(), "bio_summary.json eksik."
    assert w_sum.read_bytes() == d_sum.read_bytes(), "website/ <-> docs/ bio_summary.json eşitsiz."
    assert w_sum.stat().st_size < 10_240, f"bio_summary.json çok büyük: {w_sum.stat().st_size}B"

    w_av = WEBSITE_DIR / "assets/img/kpr_avatar_192.webp"
    d_av = DOCS_DIR / "assets/img/kpr_avatar_192.webp"
    assert w_av.exists() and d_av.exists(), "kpr_avatar_192.webp eksik."
    assert w_av.read_bytes() == d_av.read_bytes(), "website/ <-> docs/ kpr_avatar_192.webp eşitsiz."
    assert w_av.stat().st_size < 25_600, f"kpr_avatar_192.webp çok büyük: {w_av.stat().st_size}B"

    data = json.loads(w_bio.read_text(encoding="utf-8"))
    assert "profile" in data and "links" in data and "socials" in data
    assert isinstance(data["links"], list) and len(data["links"]) >= 3

    for l in data["links"]:
        if l.get("enabled"):
            u = str(l.get("url") or "").strip()
            assert u and (u.startswith("/") or u.startswith("https://") or u.startswith("http://")), f"Aktif bio linkinde geçersiz/boş URL var: {l}"

    wa_slots = [l for l in data["links"] if l.get("icon") == "whatsapp"]
    assert wa_slots, "WhatsApp kanal slotu bulunamadı."
    assert wa_slots[0]["url"].startswith("https://whatsapp.com/channel/"), f"WhatsApp kanal URL hatalı: {wa_slots[0]}"

    bio_html = (DOCS_DIR / "bio/index.html").read_text(encoding="utf-8")
    bio_js = (DOCS_DIR / "assets/js/bio_page.js").read_text(encoding="utf-8")
    link_html = (DOCS_DIR / "link/index.html").read_text(encoding="utf-8")
    assert "adsbygoogle.js" not in bio_html, "/bio/ sayfasında AdSense olmamalı."
    assert "adsbygoogle.js" not in link_html, "/link/ sayfasında AdSense olmamalı."
    assert "fonts.googleapis.com" not in bio_html, "/bio/ sayfasında harici Google Fonts olmamalı."
    bio_js_code = re.sub(r"/\*.*?\*/", "", bio_js, flags=re.S)
    bio_js_code = re.sub(r"//.*", "", bio_js_code)
    assert "jobs.json" not in bio_html and "jobs.json" not in bio_js_code, "/bio/ sayfası 1.3MB jobs.json indirmemeli."
    assert "<style>" in bio_html and "bio-link-btn" in bio_html, "/bio/ inline CSS ile tam ön-derlenmiş olmalı."
    import html as _html
    for l in data["links"]:
        if l.get("enabled"):
            assert _html.escape(l["title"], quote=True) in bio_html or l["title"] in bio_html, f"Ön-derlenmiş /bio/ içinde link eksik: {l['title']}"
    assert "noindex" in link_html.lower(), "/link/ sayfasında noindex olmalı."
    print("[PASS] Bio Hub hız, ön-derleme, şema, WhatsApp URL ve sıfır AdSense/font/jobs.json")


def test_guides_and_homepage_wiring() -> None:
    for slug in NEW_GUIDE_SLUGS:
        gp = DOCS_DIR / "rehber" / slug / "index.html"
        assert gp.exists(), f"Yeni rehber eksik: {gp}"
        raw = gp.read_text(encoding="utf-8")
        wc = _word_count_main(raw)
        assert wc >= 900, f"Rehber kelime sayısı düşük ({slug}): {wc}w"
        assert '"FAQPage"' in raw, f"Rehber FAQPage JSON-LD eksik: {slug}"

    home_raw = (WEBSITE_DIR / "index.html").read_text(encoding="utf-8")
    assert '<script src="/assets/js/portal.js?v=9.0.0"></script>' in home_raw, "portal.js?v=9.0.0 satırı değişmiş!"
    assert 'id="kpr-notify-btn"' in home_raw, "Ana sayfada #kpr-notify-btn eksik."
    assert "notify_center.js" in home_raw, "Ana sayfada notify_center.js eksik."
    assert (DOCS_DIR / "index.html").read_bytes() == (WEBSITE_DIR / "index.html").read_bytes(), "index.html parity hatası."
    print("[PASS] 4 yeni rehber (>=900w + FAQPage) ve ana sayfa bildirim/portal.js bütünlüğü")


def main() -> int:
    test_js_syntax()
    test_calculator_math_via_node()
    test_bio_and_adsense_hygiene()
    test_guides_and_homepage_wiring()
    print("✅ TÜM BÜYÜME, ARAÇ, BİLDİRİM VE BIO TESTLERİ BAŞARILI!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
