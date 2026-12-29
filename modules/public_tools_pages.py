"""
Kamu Personel Rehberi — Hesaplama Araçları Merkezi ve 3 Yeni Mevzuat Hesaplayıcısı
====================================================================================
1. /araclar/                                   -> 5 aracın toplandığı Araçlar Merkezi (CollectionPage)
2. /araclar/emekli-ikramiyesi-ve-kidem-tazminati/ -> Memur Emekli İkramiyesi (5434/5510) + 4/D İşçi Kıdem & İhbar (1475/4857)
3. /araclar/4b-kadro-ve-bekleme-suresi/        -> 4/B 3+1 Kadroya Geçiş (7433) + 1 Yıl Bekleme Kuralı (Ek m.1)
4. /araclar/derece-kademe-hesaplama/           -> 657 DMK Derece, Kademe & Aylık Gösterge Hesaplayıcı

Tüm katsayı ve oranlar T.C. HMB Temmuz 2026 Genelgesi (1,575512 / 25,794915 / 73.729,87 TL tavan),
ÇSGB Tazminat Yansıtma Cetveli, 657 DMK m.36/43/64/67/68, 7433 sayılı Kanun, 1475 m.14 ve 4857 m.17'ye dayanır.
Ocak 2027 oranları açıkça tahmin/senaryo olarak etiketlenir.
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any, Callable, List, Tuple

BASE_URL = "https://kamupersonelrehberiniz.me"

# 657 sayılı Devlet Memurları Kanunu m.43/A (I) Sayılı Aylık Gösterge Tablosu
INDICATOR_TABLE_JSON = json.dumps(
    {
        "1": [1320, 1380, 1440, 1500],
        "2": [1155, 1210, 1265, 1320, 1380, 1440],
        "3": [1020, 1065, 1110, 1155, 1210, 1265, 1320, 1380],
        "4": [915, 950, 985, 1020, 1065, 1110, 1155, 1210, 1265],
        "5": [835, 865, 895, 915, 950, 985, 1020, 1065, 1110],
        "6": [760, 785, 810, 835, 865, 895, 915, 950, 985],
        "7": [705, 720, 740, 760, 785, 810, 835, 865, 895],
        "8": [660, 675, 690, 705, 720, 740, 760, 785, 810],
        "9": [620, 630, 645, 660, 675, 690, 705, 720, 740],
        "10": [590, 600, 610, 620, 630, 645, 660, 675, 690],
        "11": [560, 570, 580, 590, 600, 610, 620, 630, 645],
        "12": [545, 550, 555, 560, 570, 580, 590, 600, 610],
        "13": [530, 535, 540, 545, 550, 555, 560, 570, 580],
        "14": [515, 520, 525, 530, 535, 540, 545, 550, 555],
        "15": [500, 505, 510, 515, 520, 525, 530, 535, 540],
    },
    ensure_ascii=False,
)


def _esc(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def _breadcrumb_ld(items: List[Tuple[str, str]]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "name": name,
                "item": f"{BASE_URL}{path}",
            }
            for idx, (name, path) in enumerate(items)
        ],
    }


def _faq_html_and_ld(faqs: List[Tuple[str, str]]) -> Tuple[str, dict]:
    items_html = "\n".join(
        f'<details class="faq-item"><summary>{_esc(q)}</summary><div class="faq-answer">{_esc(a)}</div></details>'
        for q, a in faqs
    )
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faqs
        ],
    }
    return items_html, faq_ld


def _build_tools_hub(
    website_dir: Path,
    render_page_shell: Callable[..., str],
    write_html: Callable[[Path, str, str], None],
    today: str,
) -> Tuple[str, str, str]:
    tools = [
        (
            "SINAV & PUAN",
            "2026 KPSS Puan ve Net Hesaplama Robotu",
            "/araclar/kpss-puan-hesaplama/",
            "Genel Yetenek ve Genel Kültür doğru-yanlış sayılarından Lisans P3, Ön Lisans P93 ve Ortaöğretim P94 puanınızı anında hesaplayın.",
            "P3 / P93 / P94",
        ),
        (
            "MAAŞ & ZAM",
            "2027 Memur Maaş ve Zam Hesaplama Robotu",
            "/araclar/memur-maas-hesaplama/",
            "Resmî Temmuz–Aralık 2026 HMB katsayıları ve Ocak 2027 enflasyon farkı senaryolarıyla unvan, eş-çocuk ve YDS dahil net maaş hesabı.",
            "HMB Teyitli",
        ),
        (
            "EMEKLİLİK & KIDEM",
            "Memur Emekli İkramiyesi & 4/D Kıdem–İhbar Hesaplama",
            "/araclar/emekli-ikramiyesi-ve-kidem-tazminati/",
            "5434/5510 sayılı Kanuna göre ek göstergeli memur emekli ikramiyesi ve 1475/4857 sayılı Kanuna göre sürekli işçi kıdem–ihbar tazminatı.",
            "5434 & 4857",
        ),
        (
            "SÖZLEŞMELİ 4/B",
            "4/B 3+1 Kadroya Geçiş & 1 Yıl Bekleme Süresi Aracı",
            "/araclar/4b-kadro-ve-bekleme-suresi/",
            "7433 sayılı Kanun uyarınca kadroya geçiş ile tayin tarihinizi ve sözleşme feshi sonrası 1 yıl bekleme kısıtınızı kontrol edin.",
            "7433 & Ek m.1",
        ),
        (
            "DERECE & GÖSTERGE",
            "657 DMK Memur Derece–Kademe & Gösterge Hesaplama",
            "/araclar/derece-kademe-hesaplama/",
            "Öğrenim düzeyi giriş derece/kademesi, 8 yıllık disiplin kademesi, yüksek lisans/doktora intibakı ve güncel aylık gösterge tutarı.",
            "657 m.36 / m.43",
        ),
    ]
    cards_html = "".join(
        f'<a href="{_esc(url)}" class="hub-dir-card tool-hub-card">'
        f'<div class="hub-job-inst" style="margin-bottom:6px;">{_esc(kicker)}</div>'
        f'<h2 class="tool-hub-card-title">{_esc(title)}</h2>'
        f'<p class="tool-hub-card-desc">{_esc(desc)}</p>'
        f'<div class="tool-hub-card-foot"><span class="hub-pill"><strong>{_esc(badge)}</strong></span><span class="tool-hub-go">Aracı Aç →</span></div>'
        f'</a>'
        for kicker, title, url, desc, badge in tools
    )
    faqs = [
        ("Bu hesaplama araçları ücretsiz mi?", "Evet. Kamu Personel Rehberi’ndeki tüm KPSS, maaş, emekli ikramiyesi, kıdem–ihbar, 4/B süre ve derece–kademe araçları tamamen ücretsizdir ve üyelik gerektirmez."),
        ("Araçlardaki katsayı ve mevzuat bilgileri güncel mi?", "Tüm araçlar Temmuz–Aralık 2026 dönemine ait T.C. Hazine ve Maliye Bakanlığı resmî katsayıları (aylık 1,575512; taban aylık 25,794915; kıdem tavanı 73.729,87 TL) ve yürürlükteki 657, 5434, 7433, 1475 ve 4857 sayılı Kanun hükümleri esas alınarak güncellenmektedir. Ocak 2027 değerleri açıkça tahmin/senaryo olarak işaretlenir."),
        ("Hangi aracı ne zaman kullanmalıyım?", "Sınava hazırlanırken KPSS Puan Hesaplama, tercih öncesinde Memur Maaş Hesaplama ve Derece–Kademe, sözleşmeli çalışıyorsanız 4/B 3+1 & 1 Yıl Bekleme, emeklilik veya işten ayrılma planlıyorsanız Emekli İkramiyesi & Kıdem–İhbar aracını kullanabilirsiniz."),
        ("Hesaplanan tutarlar resmî bordro yerine geçer mi?", "Hayır. Hesaplamalar yürürlükteki kanun ve resmî katsayılara dayalı bilgilendirme amaçlı sonuç üretir; kesin ödeme ve intibak işlemleri kurumunuzun personel/tahakkuk birimi, HMB ve SGK kayıtlarına göre kesinleşir."),
    ]
    faq_html, faq_ld = _faq_html_and_ld(faqs)

    body_html = f"""
    <nav class="breadcrumb-nav" aria-label="Konum">
      <a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span>
      <span>Hesaplama Araçları</span>
    </nav>

    <section class="page-hero-card apple-glass">
      <span class="page-kicker">ÜCRETSİZ KAMU MEVZUAT ARAÇLARI</span>
      <h1 class="page-h1">Kamu Personeli ve KPSS Hesaplama Araçları Merkezi</h1>
      <p class="page-lead">KPSS puan tahmini, 2026–2027 memur maaş ve zam senaryoları, 5434 emekli ikramiyesi, 4/D işçi kıdem–ihbar tazminatı, 4/B 3+1 kadro takvimi ve 657 DMK derece–kademe hesaplamalarını güncel resmî katsayılarla tek merkezde yapın.</p>
      <div class="article-meta-bar">
        <span class="article-meta-pill">Toplam Araç: <strong>5 Canlı Robot</strong></span>
        <span class="article-meta-pill">Katsayı Bazı: <strong>Temmuz–Aralık 2026 HMB</strong></span>
        <span class="article-meta-pill">Erişim: <strong>Ücretsiz &amp; Üyeliksiz</strong></span>
      </div>
    </section>

    <section style="margin-bottom:30px;">
      <div class="hub-cards-grid tools-hub-grid">{cards_html}</div>
    </section>

    <article class="article-body-card apple-glass prose">
      <h2>Hangi Hesaplama Aracı Hangi Aşamada Kullanılır?</h2>
      <p>Bir kamu adayının sınav hazırlığından emekliliğine kadar geçen süreçte en sık hata yaptığı alanlar; puan türlerinin karıştırılması, 4/B fesih bekleme yasağının yanlış hesaplanması, 399 KİT ile 4/B statüsünün aynı sanılması ve kıdem/ikramiye tavanlarının güncel olmayan rakamlarla değerlendirilmesidir. Bu araçlar tüm bu kontrolleri mevzuata dayalı biçimde saniyeler içinde yapmanız için tasarlanmıştır.</p>
      <div class="table-scroll-wrap">
        <table>
          <thead>
            <tr>
              <th>İhtiyaç / Soru</th>
              <th>Önerilen Araç</th>
              <th>Yasal Dayanak</th>
            </tr>
          </thead>
          <tbody>
            <tr><td>KPSS netlerim P3, P93 veya P94’te kaç getirir?</td><td><a href="/araclar/kpss-puan-hesaplama/">KPSS Puan Hesaplama</a></td><td>ÖSYM KPSS B Grubu</td></tr>
            <tr><td>Atanınca ve Ocak 2027 zammıyla net maaşım ne olur?</td><td><a href="/araclar/memur-maas-hesaplama/">2027 Memur Maaş Hesaplama</a></td><td>HMB Genelgesi &amp; 2025/1 Hakem</td></tr>
            <tr><td>Emekli ikramiyem veya 4/D kıdem–ihbar tazminatım ne kadar?</td><td><a href="/araclar/emekli-ikramiyesi-ve-kidem-tazminati/">İkramiye &amp; Kıdem–İhbar</a></td><td>5434 Ek m.70, 1475 m.14, 4857 m.17</td></tr>
            <tr><td>4/B’de ne zaman kadroya geçerim / 1 yıl cezam var mı?</td><td><a href="/araclar/4b-kadro-ve-bekleme-suresi/">4/B 3+1 &amp; Bekleme Süresi</a></td><td>7433 sayılı Kanun &amp; Ek m.1</td></tr>
            <tr><td>Derece–kademem ve aylık göstergem kaç olmalı?</td><td><a href="/araclar/derece-kademe-hesaplama/">Derece–Kademe Hesaplama</a></td><td>657 DMK m.36, m.43, m.64</td></tr>
          </tbody>
        </table>
      </div>
      <p>Hesaplama yaptıktan sonra kendi öğrenim ve statünüze uygun güncel ilanlara <a href="/ilanlar/">İl &amp; Kategori İlan Dizini</a> üzerinden ulaşabilir, başvuru sürecinin tüm ayrıntılarını <a href="/rehber/">İstihdam Rehberi</a> makalelerimizde okuyabilirsiniz.</p>
      <h2>Sıkça Sorulan Sorular</h2>
      {faq_html}
    </article>
    """

    ld_list = [
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": "Kamu Personeli ve KPSS Hesaplama Araçları Merkezi",
            "description": "KPSS puan, 2027 memur maaş, emekli ikramiyesi, 4/D kıdem-ihbar, 4/B 3+1 kadro süresi ve 657 derece-kademe hesaplama araçları.",
            "url": f"{BASE_URL}/araclar/",
            "inLanguage": "tr-TR",
            "dateModified": today,
            "numberOfItems": len(tools),
        },
        _breadcrumb_ld([("Ana Sayfa", "/"), ("Hesaplama Araçları", "/araclar/")]),
        faq_ld,
    ]
    write_html(
        website_dir,
        "araclar/index.html",
        render_page_shell(
            title="Kamu Hesaplama Araçları (KPSS, Maaş, İkramiye, 4/B) | KPR",
            description="2026–2027 KPSS puan, memur maaş zammı, emekli ikramiyesi, 4/D işçi kıdem–ihbar tazminatı, 4/B 3+1 süre ve derece–kademe hesaplama araçları.",
            canonical_path="/araclar/",
            body_html=body_html,
            json_ld=ld_list,
            active_nav="araclar",
            include_adsense=True,
        ),
    )
    return ("/araclar/", today, "0.94")


def _build_retirement_severance_tool(
    website_dir: Path,
    render_page_shell: Callable[..., str],
    write_html: Callable[[Path, str, str], None],
    today: str,
) -> Tuple[str, str, str]:
    faqs = [
        ("2026 Temmuz–Aralık memur aylık katsayısı ve kıdem tazminatı tavanı kaçtır?", "Hazine ve Maliye Bakanlığı’nın 3 Temmuz 2026 tarihli Mali ve Sosyal Haklar Genelgesine göre aylık katsayısı 1,575512, taban aylık katsayısı 25,794915 ve yıllık kıdem tazminatı tavanı 73.729,87 TL’dir. Ocak 2027 rakamları resmî genelge yayımlandığında kesinleşir."),
        ("Memur emekli ikramiyesinde 30 yıl üst sınırı hâlâ var mı?", "Hayır. 5434 sayılı Kanun’un 89. maddesinde yer alan 30 fiili hizmet yılı sınırı Anayasa Mahkemesi tarafından iptal edilmiştir. 30 yılı aşan her tam hizmet yılı için de emekli ikramiyesi ödenir; yalnızca kıdem aylığı göstergesi 25. yılda (500) sabitlenir."),
        ("Memur emekli ikramiyesinden gelir veya damga vergisi kesilir mi?", "Hayır. Her tam hizmet yılı için hesaplanan memur emekli ikramiyesi vergiden muaftır. Yalnızca bir defaya mahsus ödenen Emeklilik Tazminatı (yolluk karşılığı; 13.558 × aylık katsayı) üzerinden binde 7,59 damga vergisi kesilir."),
        ("4/D sürekli işçi kıdem tazminatından hangi kesintiler yapılır?", "1475 sayılı Kanun m.14 uyarınca yıllık tavanı aşmayan kıdem tazminatından gelir vergisi ve SGK primi kesilmez; yalnızca binde 7,59 oranında damga vergisi kesilir. Kıdem tazminatı için aynı işverende en az 1 tam yıl (365 gün) çalışmış olmak şarttır."),
        ("İhbar süresi ve ihbar tazminatında hangi vergiler uygulanır?", "4857 sayılı İş Kanunu m.17 uyarınca ihbar süresi kıdeme göre 2 hafta (14 gün), 4 hafta (28 gün), 6 hafta (42 gün) veya 8 hafta (56 gün) olarak uygulanır. Kıdemden farklı olarak ihbar tazminatından hem gelir vergisi hem de binde 7,59 damga vergisi kesilir."),
    ]
    faq_html, faq_ld = _faq_html_and_ld(faqs)

    body_html = f"""
    <nav class="breadcrumb-nav" aria-label="Konum">
      <a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span>
      <a href="/araclar/">Araçlar</a><span class="breadcrumb-sep">/</span>
      <span>Emekli İkramiyesi &amp; Kıdem–İhbar</span>
    </nav>

    <section class="page-hero-card apple-glass">
      <span class="page-kicker">5434 / 5510 EMEKLİLİK &amp; 1475 / 4857 İŞÇİ TAZMİNATI</span>
      <h1 class="page-h1">Memur Emekli İkramiyesi ve 4/D İşçi Kıdem–İhbar Tazminatı Hesaplama</h1>
      <p class="page-lead">Hazine ve Maliye Bakanlığı’nın Temmuz–Aralık 2026 resmî katsayıları (aylık <strong>1,575512</strong>, taban aylık <strong>25,794915</strong>, kıdem tavanı <strong>73.729,87 TL</strong>) ve açıkça etiketlenmiş Ocak 2027 senaryolarıyla memur emekli ikramiyenizi ya da 4/D sürekli işçi kıdem ve ihbar tazminatınızı hesaplayın.</p>
    </section>

    <section class="article-body-card apple-glass" style="margin-bottom:28px;">
      <div class="tool-tab-bar" role="tablist" aria-label="Hesaplama Türü">
        <button type="button" class="tool-tab-btn active" role="tab" aria-selected="true" data-tool-tab="memur" id="tab-btn-memur">Memur Emekli İkramiyesi (5434/5510)</button>
        <button type="button" class="tool-tab-btn" role="tab" aria-selected="false" data-tool-tab="isci" id="tab-btn-isci">4/D İşçi Kıdem &amp; İhbar (1475/4857)</button>
      </div>

      <!-- TAB 1: MEMUR EMEKLİ İKRAMİYESİ -->
      <div id="panel-memur" class="tool-tab-panel active">
        <div class="calc-grid">
          <div>
            <h2 style="font-family:var(--font-editorial);font-size:1.25rem;margin:0 0 14px;">Derece, Ek Gösterge ve Hizmet Süresi</h2>
            <div style="margin-bottom:14px;">
              <label for="em-period" class="calc-field-label">Hesaplama Dönemi / Katsayı Bazı</label>
              <select id="em-period" class="calc-input">
                <option value="2026_h2" selected>Temmuz–Aralık 2026 (Resmî HMB Katsayısı)</option>
                <option value="2027_5ay">Ocak 2027 — 5 Aylık TÜİK Taban Tahmini (%7,44)</option>
                <option value="2027_tcmb">Ocak 2027 — TCMB Beklenti Senaryosu (%8,34)</option>
                <option value="custom">Özel Artış Oranı Gir (%)</option>
              </select>
            </div>
            <div id="em-custom-wrap" style="margin-bottom:14px;display:none;">
              <label for="em-custom-rate" class="calc-field-label">Özel Ocak 2027 Artış Oranı (%)</label>
              <input type="number" id="em-custom-rate" class="calc-input" min="0" max="60" step="0.01" value="8.34">
            </div>
            <div class="calc-row-2">
              <div>
                <label for="em-degree" class="calc-field-label">Emekliliğe Esas Derece</label>
                <select id="em-degree" class="calc-input">
                  <option value="1" selected>1. Derece</option>
                  <option value="2">2. Derece</option>
                  <option value="3">3. Derece</option>
                  <option value="4">4. Derece</option>
                  <option value="5">5. Derece</option>
                  <option value="6">6. Derece</option>
                  <option value="7">7. Derece</option>
                  <option value="8">8. Derece</option>
                  <option value="9">9. Derece</option>
                  <option value="10">10. Derece</option>
                  <option value="11">11. Derece</option>
                  <option value="12">12. Derece</option>
                  <option value="13">13. Derece</option>
                  <option value="14">14. Derece</option>
                  <option value="15">15. Derece</option>
                </select>
              </div>
              <div>
                <label for="em-step" class="calc-field-label">Kademe</label>
                <select id="em-step" class="calc-input">
                  <option value="1">1. Kademe</option>
                  <option value="2">2. Kademe</option>
                  <option value="3">3. Kademe</option>
                  <option value="4" selected>4. Kademe</option>
                </select>
              </div>
            </div>
            <div class="calc-row-2">
              <div>
                <label for="em-ekg" class="calc-field-label">Ek Gösterge</label>
                <select id="em-ekg" class="calc-input">
                  <option value="0">0 (Ek Göstergesiz)</option>
                  <option value="1400">1400</option>
                  <option value="2200">2200</option>
                  <option value="2800">2800</option>
                  <option value="3000">3000</option>
                  <option value="3600" selected>3600 (Öğretmen / Polis / Hemşire / Şube Md.)</option>
                  <option value="4200">4200</option>
                  <option value="4800">4800 (Müfettiş / Daire Bşk.)</option>
                  <option value="5400">5400</option>
                  <option value="6400">6400</option>
                  <option value="7600">7600 (Genel Müdür / Rektör)</option>
                  <option value="8000">8000 (Tavan Referans)</option>
                  <option value="8400">8400 (Bakan Yrd. / Vali)</option>
                </select>
              </div>
              <div>
                <label for="em-years" class="calc-field-label">Tam Hizmet Yılı (1–45)</label>
                <input type="number" id="em-years" class="calc-input" min="1" max="45" value="30">
              </div>
            </div>
            <p style="font-size:0.8rem;color:var(--text-secondary);line-height:1.55;margin:8px 0 0;">
              Not: İkramiye yalnızca tamamlanmış <strong>tam hizmet yılları</strong> üzerinden ödenir; ay ve gün kesirleri hesaba katılmaz. Kıdem aylığı göstergesi 25. yılda (500) sabitlenir.
            </p>
          </div>

          <div class="calc-result-box" style="display:flex;flex-direction:column;justify-content:space-between;">
            <div>
              <div style="font-size:0.78rem;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:var(--text-secondary);" id="em-out-label">TAHMİNİ TOPLAM EMEKLİ İKRAMİYESİ (VERGİSİZ)</div>
              <div class="calc-score-big" id="em-total-out">1.689.614 TL</div>
              <div style="font-size:0.88rem;color:var(--text-secondary);margin-bottom:14px;line-height:1.6;">
                1 Tam Hizmet Yılı Tutarı: <strong id="em-year-out">56.320,46 TL</strong><br>
                Tazminat Yansıtma Oranı: <strong id="em-rate-out">%145</strong>
              </div>
              <div class="calc-breakdown-card">
                <div class="calc-bd-row"><span>Aylık Gösterge (<span id="em-ind-lbl">1500</span>):</span><strong id="em-ind-tl">2.363,27 TL</strong></div>
                <div class="calc-bd-row"><span>Ek Gösterge Aylığı:</span><strong id="em-ekg-tl">5.671,84 TL</strong></div>
                <div class="calc-bd-row"><span>Kıdem Aylığı (<span id="em-kid-lbl">500</span>):</span><strong id="em-kid-tl">787,76 TL</strong></div>
                <div class="calc-bd-row"><span>Taban Aylığı (1000):</span><strong id="em-taban-tl">25.794,92 TL</strong></div>
                <div class="calc-bd-row"><span>Ek 70 Yansıtma Tutarı:</span><strong id="em-yans-tl">21.702,68 TL</strong></div>
                <div class="calc-bd-row calc-bd-sep"><span>Yolluk Emeklilik Tazm. (Net):</span><strong id="em-yolluk-out">21.198,64 TL</strong></div>
              </div>
            </div>
            <a href="/araclar/memur-maas-hesaplama/" class="btn-editorial-primary" style="width:100%;justify-content:center;margin-top:14px;">2027 Memur Maaş Hesapla →</a>
          </div>
        </div>
      </div>

      <!-- TAB 2: 4/D İŞÇİ KIDEM & İHBAR -->
      <div id="panel-isci" class="tool-tab-panel" style="display:none;">
        <div class="calc-grid">
          <div>
            <h2 style="font-family:var(--font-editorial);font-size:1.25rem;margin:0 0 14px;">Çalışma Süresi ve Giydirilmiş Brüt Ücret</h2>
            <div style="margin-bottom:14px;">
              <label for="sc-period" class="calc-field-label">Kıdem Tazminatı Tavan Dönemi</label>
              <select id="sc-period" class="calc-input">
                <option value="2026_h2" selected>Temmuz–Aralık 2026 (Resmî Tavan: 73.729,87 TL)</option>
                <option value="2027_5ay">Ocak 2027 — 5 Aylık Tahmin (79.215,37 TL)</option>
                <option value="2027_tcmb">Ocak 2027 — TCMB Beklenti (79.878,94 TL)</option>
              </select>
            </div>
            <div class="calc-row-2">
              <div>
                <label for="sc-start" class="calc-field-label">İşe Giriş Tarihi</label>
                <input type="date" id="sc-start" class="calc-input" value="2021-01-01">
              </div>
              <div>
                <label for="sc-end" class="calc-field-label">İşten Ayrılış Tarihi</label>
                <input type="date" id="sc-end" class="calc-input" value="2026-12-29">
              </div>
            </div>
            <div class="calc-row-3">
              <div>
                <label for="sc-years" class="calc-field-label">Yıl</label>
                <input type="number" id="sc-years" class="calc-input" min="0" max="50" value="5">
              </div>
              <div>
                <label for="sc-months" class="calc-field-label">Ay</label>
                <input type="number" id="sc-months" class="calc-input" min="0" max="11" value="11">
              </div>
              <div>
                <label for="sc-days" class="calc-field-label">Gün</label>
                <input type="number" id="sc-days" class="calc-input" min="0" max="30" value="28">
              </div>
            </div>
            <div style="margin-bottom:10px;">
              <label for="sc-gross" class="calc-field-label">Aylık Giydirilmiş Brüt Ücret (TL — maaş + düzenli yol/yemek/ikramiye)</label>
              <input type="number" id="sc-gross" class="calc-input" min="1" max="500000" step="100" value="60000">
            </div>
            <p style="font-size:0.8rem;color:var(--text-secondary);line-height:1.55;margin:0;" id="sc-cap-note">
              Not: Kıdem tazminatından yalnızca binde 7,59 damga vergisi kesilir. İhbar tazminatı ise brüt olarak gösterilir; ayrıca gelir vergisi ve damga vergisine tabidir.
            </p>
          </div>

          <div class="calc-result-box" style="display:flex;flex-direction:column;justify-content:space-between;">
            <div>
              <div style="font-size:0.78rem;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:var(--text-secondary);">NET KIDEM TAZMİNATI (1475 m.14)</div>
              <div class="calc-score-big" id="sc-net-out">0 TL</div>
              <div id="sc-cap-badge" style="display:none;margin-bottom:10px;font-size:0.78rem;font-weight:700;color:var(--accent-red);">Tavan Uygulandı</div>
              <div class="calc-breakdown-card">
                <div class="calc-bd-row"><span>Uygulanan Yıllık Tavan:</span><strong id="sc-ceil-out">73.729,87 TL</strong></div>
                <div class="calc-bd-row"><span>Brüt Kıdem Tazminatı:</span><strong id="sc-gross-out">0 TL</strong></div>
                <div class="calc-bd-row"><span>Damga Vergisi (‰7,59):</span><strong id="sc-stamp-out">0 TL</strong></div>
                <div class="calc-bd-row calc-bd-sep"><span>Yasal İhbar Süresi (4857 m.17):</span><strong id="sc-notice-days">56 Gün (8 Hafta)</strong></div>
                <div class="calc-bd-row"><span>Brüt İhbar Tazminatı*:</span><strong id="sc-notice-gross">0 TL</strong></div>
              </div>
              <p style="font-size:0.76rem;color:var(--text-secondary);margin:10px 0 0;line-height:1.45;" id="sc-warn-out">
                *İhbar tazminatı gelir vergisi diliminize ve binde 7,59 damga vergisine göre netleşir.
              </p>
            </div>
            <a href="/rehber/iskur-kamu-isci-alimi-basvuru-rehberi/" class="btn-editorial-primary" style="width:100%;justify-content:center;margin-top:14px;">İŞKUR 4/D Rehberini Oku →</a>
          </div>
        </div>
      </div>
    </section>

    <article class="article-body-card apple-glass prose">
      <h2>Memur Emekli İkramiyesi Nasıl Hesaplanır? (5434 Ek Madde 70)</h2>
      <p>Memurların bir tam hizmet yılı karşılığı emekli ikramiyesi beş resmî kalemin toplamından oluşur: <strong>Gösterge aylığı</strong> (657 m.43 göstergesi × aylık katsayı), <strong>ek gösterge aylığı</strong> (ek gösterge × aylık katsayı), <strong>kıdem aylığı</strong> (hizmet yılı × 20, en fazla 500 gösterge × aylık katsayı), <strong>taban aylığı</strong> (1.000 × taban aylık katsayısı) ve <strong>emeklilik tazminatı yansıtma tutarı</strong> (en yüksek devlet memuru aylığı olan 9.500 × aylık katsayı × ek gösterge yansıtma oranı). Bu toplam tam hizmet yılı ile çarpılır ve vergiden muaftır.</p>

      <div class="table-scroll-wrap">
        <table>
          <thead>
            <tr>
              <th>Ek Gösterge Aralığı</th>
              <th>Tazminat Yansıtma Oranı (ÇSGB)</th>
              <th>Örnek Kadrolar</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>8.400 ve üzeri</strong></td><td>%255</td><td>Bakan Yardımcısı, Vali</td></tr>
            <tr><td><strong>7.600 – 8.399</strong></td><td>%215</td><td>Genel Müdür, Rektör (8000 = Tavan referansı)</td></tr>
            <tr><td><strong>6.400 – 7.599</strong></td><td>%195</td><td>Bazı üst düzey kariyer ve yargı kadroları</td></tr>
            <tr><td><strong>4.800 – 6.399</strong></td><td>%165</td><td>Müfettiş, Daire Başkanı, Akademisyen</td></tr>
            <tr><td><strong>3.600 – 4.799</strong></td><td>%145</td><td>1. derece Öğretmen, Polis, Hemşire, Şube Müdürü</td></tr>
            <tr><td><strong>2.200 – 3.599</strong></td><td>%85</td><td>3600 altı teknik ve idari kadrolar</td></tr>
            <tr><td><strong>0 – 2.199</strong></td><td>%55</td><td>Ek göstergesiz veya düşük ek göstergeli kadrolar</td></tr>
          </tbody>
        </table>
      </div>

      <h2>2026 İkinci Dönem Örnek Referans Değerler (1. Derece 4. Kademe)</h2>
      <p>Hazine ve Maliye Bakanlığı’nın Temmuz 2026 resmî genelgesiyle doğrulanan kıdem tazminatı tavanı (<strong>73.729,87 TL</strong>), en yüksek devlet memurunun (1/4, ek gösterge 8.000, 25 yıl kıdem) 1 tam hizmet yılı ikramiyesine birebir eşittir. 3600 ek göstergeli 1/4 bir memur için 30 tam yılda brüt/net <strong>1.689.614 TL</strong>; 4800 ek göstergede 30 tam yılda <strong>1.836.136 TL</strong> ikramiye oluşur.</p>

      <h2>4/D Sürekli İşçi Kıdem ve İhbar Süreleri (1475 m.14 &amp; 4857 m.17)</h2>
      <p>İş Kanunu’na tabi sürekli işçilerde kıdem tazminatı, giydirilmiş brüt ücret (çıplak brüt + düzenli yemek, yol, ikramiye vb.) üzerinden her tam yıl için 30 günlük ücret olarak hesaplanır ve yıllık tavanı aşamaz. İhbar süreleri ise Yargıtay 9. Hukuk Dairesi sınır içtihatlarıyla birlikte şöyledir:</p>
      <div class="table-scroll-wrap">
        <table>
          <thead>
            <tr>
              <th>Aynı İşyerindeki Kıdem</th>
              <th>İhbar Süresi</th>
              <th>Gün Karşılığı</th>
            </tr>
          </thead>
          <tbody>
            <tr><td>6 aydan az</td><td>2 Hafta</td><td>14 Gün</td></tr>
            <tr><td>6 ay – 1,5 yıl (dâhil)</td><td>4 Hafta</td><td>28 Gün</td></tr>
            <tr><td>1,5 yıl üstü – 3 yıl (dâhil)</td><td>6 Hafta</td><td>42 Gün</td></tr>
            <tr><td>3 yıldan fazla</td><td>8 Hafta</td><td>56 Gün</td></tr>
          </tbody>
        </table>
      </div>
      <p><strong>Yasal Uyarı:</strong> Bu sayfadaki hesaplamalar Temmuz–Aralık 2026 resmî HMB katsayıları ve yürürlükteki kanun maddeleri kullanılarak bilgilendirme amacıyla sunulur. Ocak 2027 dönemine ait TÜİK ve TCMB bazlı seçenekler tahmindir; kesin ödeme tutarları HMB genelgesi, SGK kayıtları ve kurum bordronuz üzerinden belirlenir.</p>
      <h2>Sıkça Sorulan Sorular</h2>
      {faq_html}
    </article>
    """

    calc_script = f"""
    <script>
      (function () {{
        var IND = {INDICATOR_TABLE_JSON};
        var BASE_MONTHLY = 1.575512;
        var BASE_FLOOR = 25.794915;
        var STAMP_RATE = 0.00759;
        var RATES = {{ "2026_h2": 0.0, "2027_5ay": 0.0744, "2027_tcmb": 0.0834 }};

        function getReflection(ekg) {{
          if (ekg >= 8400) return 2.55;
          if (ekg >= 7600) return 2.15;
          if (ekg >= 6400) return 1.95;
          if (ekg >= 4800) return 1.65;
          if (ekg >= 3600) return 1.45;
          if (ekg >= 2200) return 0.85;
          return 0.55;
        }}

        function calcMemurPure(opts) {{
          var deg = String(opts.degree || 1);
          var arr = IND[deg] || IND["1"];
          var stepIdx = Math.max(0, Math.min(arr.length - 1, (parseInt(opts.step, 10) || 1) - 1));
          var ind = arr[stepIdx];
          var ekg = Math.max(0, parseInt(opts.ekGosterge, 10) || 0);
          var years = Math.max(1, Math.min(45, parseInt(opts.years, 10) || 1));
          var mult = 1 + (Number(opts.rate) || 0);
          var mCoeff = BASE_MONTHLY * mult;
          var fCoeff = BASE_FLOOR * mult;
          var kidInd = Math.min(years, 25) * 20;
          var refRate = getReflection(ekg);
          var indTl = ind * mCoeff;
          var ekgTl = ekg * mCoeff;
          var kidTl = kidInd * mCoeff;
          var tabanTl = 1000 * fCoeff;
          var yansTl = 9500 * mCoeff * refRate;
          var yearAmt = indTl + ekgTl + kidTl + tabanTl + yansTl;
          var total = yearAmt * years;
          var yollukNet = 13558 * mCoeff * (1 - STAMP_RATE);
          return {{
            ind: ind, kidInd: kidInd, refRate: refRate,
            indTl: indTl, ekgTl: ekgTl, kidTl: kidTl, tabanTl: tabanTl, yansTl: yansTl,
            yearAmt: yearAmt, total: total, yollukNet: yollukNet, mCoeff: mCoeff
          }};
        }}

        function getNoticeDays(totalDays) {{
          // Yargitay 9. HD boundary rules (365/2=182.5 -> 6 ay = 183 gun esigi, 1.5 yil = 548, 3 yil = 1095)
          if (totalDays < 183) return {{ days: 14, weeks: 2 }};
          if (totalDays <= 548) return {{ days: 28, weeks: 4 }};
          if (totalDays <= 1095) return {{ days: 42, weeks: 6 }};
          return {{ days: 56, weeks: 8 }};
        }}

        function calcIsciPure(opts) {{
          var years = Math.max(0, parseInt(opts.years, 10) || 0);
          var months = Math.max(0, Math.min(11, parseInt(opts.months, 10) || 0));
          var days = Math.max(0, Math.min(30, parseInt(opts.days, 10) || 0));
          var totalDays = (years * 365) + (months * (365 / 12)) + days;
          var ceiling = 73729.87 * (1 + (Number(opts.rate) || 0));
          var grossWage = Math.max(0, Number(opts.grossWage) || 0);
          var capped = grossWage > ceiling;
          var base = Math.min(grossWage, ceiling);
          var eligible = (years >= 1 || totalDays >= 365);
          var grossKidem = eligible ? base * (years + months / 12 + days / 365) : 0;
          var stampTax = grossKidem * STAMP_RATE;
          var netKidem = grossKidem - stampTax;
          var approxIntDays = (years * 365) + Math.round(months * 30.4375) + days;
          var notice = getNoticeDays(approxIntDays);
          var noticeGross = (grossWage / 30) * notice.days;
          return {{
            eligible: eligible, ceiling: ceiling, capped: capped,
            grossKidem: grossKidem, stampTax: stampTax, netKidem: netKidem,
            noticeDays: notice.days, noticeWeeks: notice.weeks, noticeGross: noticeGross
          }};
        }}

        window.KPR_CALC_EMEKLI = {{ calcMemur: calcMemurPure, calcIsci: calcIsciPure, getNoticeDays: getNoticeDays, IND: IND }};

        function fmtTL(n, dec) {{
          return n.toLocaleString("tr-TR", {{ minimumFractionDigits: dec || 0, maximumFractionDigits: dec || 0 }}) + " TL";
        }}

        function syncSteps() {{
          var degSel = document.getElementById("em-degree");
          var stepSel = document.getElementById("em-step");
          if (!degSel || !stepSel) return;
          var maxSteps = (IND[degSel.value] || IND["1"]).length;
          var cur = parseInt(stepSel.value, 10) || 1;
          stepSel.innerHTML = "";
          for (var i = 1; i <= maxSteps; i++) {{
            var opt = document.createElement("option");
            opt.value = String(i);
            opt.textContent = i + ". Kademe";
            stepSel.appendChild(opt);
          }}
          stepSel.value = String(Math.min(cur, maxSteps));
        }}

        function renderMemur() {{
          var pk = document.getElementById("em-period").value;
          var cw = document.getElementById("em-custom-wrap");
          var rate = 0;
          if (pk === "custom") {{
            cw.style.display = "block";
            rate = Math.max(0, Math.min(60, parseFloat(document.getElementById("em-custom-rate").value) || 0)) / 100;
          }} else {{
            cw.style.display = "none";
            rate = RATES[pk] || 0;
          }}
          var r = calcMemurPure({{
            degree: document.getElementById("em-degree").value,
            step: document.getElementById("em-step").value,
            ekGosterge: document.getElementById("em-ekg").value,
            years: document.getElementById("em-years").value,
            rate: rate
          }});
          document.getElementById("em-out-label").textContent = pk === "2026_h2"
            ? "TOPLAM EMEKLİ İKRAMİYESİ (RESMÎ 2026/2)"
            : "TAHMİNİ TOPLAM EMEKLİ İKRAMİYESİ (VERGİSİZ)";
          document.getElementById("em-total-out").textContent = fmtTL(Math.round(r.total), 0);
          document.getElementById("em-year-out").textContent = fmtTL(r.yearAmt, 2);
          document.getElementById("em-rate-out").textContent = "%" + Math.round(r.refRate * 100);
          document.getElementById("em-ind-lbl").textContent = String(r.ind);
          document.getElementById("em-kid-lbl").textContent = String(r.kidInd);
          document.getElementById("em-ind-tl").textContent = fmtTL(r.indTl, 2);
          document.getElementById("em-ekg-tl").textContent = fmtTL(r.ekgTl, 2);
          document.getElementById("em-kid-tl").textContent = fmtTL(r.kidTl, 2);
          document.getElementById("em-taban-tl").textContent = fmtTL(r.tabanTl, 2);
          document.getElementById("em-yans-tl").textContent = fmtTL(r.yansTl, 2);
          document.getElementById("em-yolluk-out").textContent = fmtTL(r.yollukNet, 2);
        }}

        function syncDatesToYMD() {{
          var s = document.getElementById("sc-start").value;
          var e = document.getElementById("sc-end").value;
          if (!s || !e) return;
          var sd = new Date(s + "T00:00:00");
          var ed = new Date(e + "T00:00:00");
          if (isNaN(sd) || isNaN(ed) || ed < sd) return;
          var y = ed.getFullYear() - sd.getFullYear();
          var m = ed.getMonth() - sd.getMonth();
          var d = ed.getDate() - sd.getDate();
          if (d < 0) {{
            m -= 1;
            var prev = new Date(ed.getFullYear(), ed.getMonth(), 0);
            d += prev.getDate();
          }}
          if (m < 0) {{ y -= 1; m += 12; }}
          document.getElementById("sc-years").value = String(Math.max(0, y));
          document.getElementById("sc-months").value = String(Math.max(0, m));
          document.getElementById("sc-days").value = String(Math.max(0, d));
        }}

        function renderIsci() {{
          var pk = document.getElementById("sc-period").value;
          var rate = RATES[pk] || 0;
          var r = calcIsciPure({{
            years: document.getElementById("sc-years").value,
            months: document.getElementById("sc-months").value,
            days: document.getElementById("sc-days").value,
            grossWage: document.getElementById("sc-gross").value,
            rate: rate
          }});
          document.getElementById("sc-ceil-out").textContent = fmtTL(r.ceiling, 2);
          document.getElementById("sc-gross-out").textContent = fmtTL(r.grossKidem, 2);
          document.getElementById("sc-stamp-out").textContent = fmtTL(r.stampTax, 2);
          document.getElementById("sc-net-out").textContent = r.eligible ? fmtTL(r.netKidem, 2) : "0 TL (1 yıl şartı)";
          document.getElementById("sc-cap-badge").style.display = r.capped ? "inline-block" : "none";
          document.getElementById("sc-notice-days").textContent = r.noticeDays + " Gün (" + r.noticeWeeks + " Hafta)";
          document.getElementById("sc-notice-gross").textContent = fmtTL(r.noticeGross, 2);
          document.getElementById("sc-warn-out").textContent = r.eligible
            ? "*İhbar tazminatı gelir vergisi diliminize ve binde 7,59 damga vergisine göre netleşir."
            : "1475 sayılı Kanun m.14 uyarınca kıdem tazminatı için en az 1 tam yıl (365 gün) çalışmış olmak şarttır.";
        }}

        document.querySelectorAll("[data-tool-tab]").forEach(function (btn) {{
          btn.addEventListener("click", function () {{
            var target = btn.getAttribute("data-tool-tab");
            document.querySelectorAll("[data-tool-tab]").forEach(function (b) {{
              var on = b === btn;
              b.classList.toggle("active", on);
              b.setAttribute("aria-selected", on ? "true" : "false");
            }});
            document.getElementById("panel-memur").style.display = target === "memur" ? "block" : "none";
            document.getElementById("panel-isci").style.display = target === "isci" ? "block" : "none";
          }});
        }});

        document.getElementById("em-degree").addEventListener("change", function () {{ syncSteps(); renderMemur(); }});
        ["em-period", "em-custom-rate", "em-step", "em-ekg", "em-years"].forEach(function (id) {{
          var el = document.getElementById(id);
          if (el) {{ el.addEventListener("input", renderMemur); el.addEventListener("change", renderMemur); }}
        }});
        ["sc-start", "sc-end"].forEach(function (id) {{
          var el = document.getElementById(id);
          if (el) {{ el.addEventListener("change", function () {{ syncDatesToYMD(); renderIsci(); }}); }}
        }});
        ["sc-period", "sc-years", "sc-months", "sc-days", "sc-gross"].forEach(function (id) {{
          var el = document.getElementById(id);
          if (el) {{ el.addEventListener("input", renderIsci); el.addEventListener("change", renderIsci); }}
        }});

        syncSteps();
        renderMemur();
        renderIsci();
      }})();
    </script>
    """

    ld_list = [
        {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": "Memur Emekli İkramiyesi ve 4/D İşçi Kıdem–İhbar Tazminatı Hesaplama",
            "url": f"{BASE_URL}/araclar/emekli-ikramiyesi-ve-kidem-tazminati/",
            "applicationCategory": "FinanceApplication",
            "operatingSystem": "Web",
            "inLanguage": "tr-TR",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "TRY"},
            "publisher": {"@type": "Organization", "name": "Kamu Personel Rehberi"},
        },
        _breadcrumb_ld([
            ("Ana Sayfa", "/"),
            ("Hesaplama Araçları", "/araclar/"),
            ("Emekli İkramiyesi & Kıdem–İhbar", "/araclar/emekli-ikramiyesi-ve-kidem-tazminati/"),
        ]),
        faq_ld,
    ]
    write_html(
        website_dir,
        "araclar/emekli-ikramiyesi-ve-kidem-tazminati/index.html",
        render_page_shell(
            title="2026–2027 Memur Emekli İkramiyesi ve Kıdem–İhbar Hesaplama | KPR",
            description="Resmî 2026 HMB katsayıları ve 5434/1475/4857 formülleriyle memur emekli ikramiyesi, 4/D sürekli işçi kıdem ve ihbar tazminatı hesaplama aracı.",
            canonical_path="/araclar/emekli-ikramiyesi-ve-kidem-tazminati/",
            body_html=body_html,
            json_ld=ld_list,
            active_nav="araclar",
            extra_script=calc_script,
            include_adsense=True,
        ),
    )
    return ("/araclar/emekli-ikramiyesi-ve-kidem-tazminati/", today, "0.93")


def _build_4b_tenure_tool(
    website_dir: Path,
    render_page_shell: Callable[..., str],
    write_html: Callable[[Path, str, str], None],
    today: str,
) -> Tuple[str, str, str]:
    faqs = [
        ("7433 sayılı Kanun 3+1 kadroya geçiş hakkı kimleri kapsar?", "657 sayılı Devlet Memurları Kanunu’nun 4/B maddesi kapsamında çalışan sözleşmeli personeli kapsar. Aynı kurumda 3 yıl fiilen görev yaptıktan sonra 30 gün içinde talep eden personel 4/A memur kadrosuna atanır; ardından 1 yıl daha aynı yerde görev yapıp nakil hakkı kazanır."),
        ("399 sayılı KHK’ye tabi KİT personeli 3+1 ile kadroya geçer mi?", "Hayır. 7433 sayılı Kanun’daki 3+1 düzenlemesi 399 sayılı KHK kapsamındaki KİT sözleşmeli personeline otomatik uygulanmaz; iki istihdam rejiminin mevzuatı ayrıdır."),
        ("4/B sözleşmeli personel istifa ederse ne kadar bekler?", "Sözleşmeli Personel Çalıştırılmasına İlişkin Esaslar Ek madde 1 uyarınca sözleşmesini tek taraflı fesheden personel, istisnalar hariç fesih tarihinden itibaren 1 yıl geçmeden yeniden 4/B pozisyonlarına atanamaz."),
        ("Hangi durumlarda 1 yıl bekleme kuralı uygulanmaz?", "Öğrenim durumu itibarıyla ihraz edilen üst veya farklı mesleki unvana geçişte, eş/sağlık mazeretiyle nakil imkânı bulunmaması nedeniyle fesihte, kısmi zamanlı/proje süreli görev bitiminde ve 4/A memuriyet ya da 399 KİT atamalarında 1 yıl bekleme kuralı uygulanmaz."),
        ("Aylıksız izin ve askerlik 3 yıllık fiili hizmet süresinden sayılır mı?", "Hayır. Ücretsiz doğum izni, muvazzaf askerlik nedeniyle ayrılış ve aylıksız izin süreleri 3 yıllık fiili çalışma süresine dâhil edilmez; kadroya hak ediş tarihi bu gün sayısı kadar ileri ötelenir."),
    ]
    faq_html, faq_ld = _faq_html_and_ld(faqs)

    body_html = f"""
    <nav class="breadcrumb-nav" aria-label="Konum">
      <a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span>
      <a href="/araclar/">Araçlar</a><span class="breadcrumb-sep">/</span>
      <span>4/B 3+1 &amp; 1 Yıl Bekleme Süresi</span>
    </nav>

    <section class="page-hero-card apple-glass">
      <span class="page-kicker">7433 SAYILI KANUN &amp; SÖZLEŞMELİ ESASLARI EK m.1</span>
      <h1 class="page-h1">4/B Sözleşmeli 3+1 Kadroya Geçiş ve 1 Yıl Bekleme Süresi Hesaplama</h1>
      <p class="page-lead">657 DMK 4/B sözleşmeli personel için 3 yıl kadroya geçiş, 30 günlük başvuru penceresi ve +1 yıl nakil tarihini hesaplayın; sözleşme feshi sonrası 1 yıl yeniden başvuru kısıtına takılıp takılmadığınızı mevzuata göre anında kontrol edin.</p>
    </section>

    <section class="article-body-card apple-glass" style="margin-bottom:28px;">
      <div class="tool-tab-bar" role="tablist" aria-label="4/B Hesaplama Türü">
        <button type="button" class="tool-tab-btn active" role="tab" aria-selected="true" data-fb-tab="kadro">3+1 Kadroya Geçiş &amp; Nakil Takvimi</button>
        <button type="button" class="tool-tab-btn" role="tab" aria-selected="false" data-fb-tab="bekleme">1 Yıl Fesih Bekleme Denetleyici</button>
      </div>

      <!-- TAB 1: 3+1 -->
      <div id="fb-panel-kadro" class="tool-tab-panel active">
        <div class="calc-grid">
          <div>
            <h2 style="font-family:var(--font-editorial);font-size:1.25rem;margin:0 0 14px;">Sözleşme Statüsü ve Başlangıç Bilgisi</h2>
            <div style="margin-bottom:14px;">
              <label for="fb-status" class="calc-field-label">İstihdam Statünüz</label>
              <select id="fb-status" class="calc-input">
                <option value="4b" selected>657 DMK 4/B Sözleşmeli Personel (3+1 Kapsamında)</option>
                <option value="kit399">399 sayılı KHK KİT Sözleşmeli Personeli</option>
              </select>
            </div>
            <div id="fb-kit-warn" class="callout-box" style="display:none;margin:0 0 14px;">
              <div class="callout-box-title">Mevzuat Uyarısı — 399 KHK KİT Kapsam Dışıdır</div>
              <p style="margin:0;font-size:0.86rem;">7433 sayılı Kanun’daki otomatik <strong>3+1 kadroya geçiş hakkı 399 sayılı KHK’ye tabi KİT personeline uygulanmaz.</strong> Aşağıdaki tarih yalnızca karşılaştırma amaçlı 4/B örneğidir.</p>
            </div>
            <div class="calc-row-2">
              <div>
                <label for="fb-start" class="calc-field-label">4/B Fiili Göreve Başlama Tarihi</label>
                <input type="date" id="fb-start" class="calc-input" value="2024-09-02">
              </div>
              <div>
                <label for="fb-unpaid" class="calc-field-label">Sayılmayan Süre (Gün — aylıksız/askerlik)</label>
                <input type="number" id="fb-unpaid" class="calc-input" min="0" max="1500" value="0">
              </div>
            </div>
            <p style="font-size:0.82rem;color:var(--text-secondary);line-height:1.55;margin:6px 0 0;">
              Yasal dayanak: 7433 sayılı Kanun (RG 26.01.2023) ile 657 DMK m.4/B’ye eklenen fıkra uyarınca 3 yıllık fiili çalışmanın ardından <strong>30 gün içinde</strong> kurumunuza yazılı başvuruda bulunulması gerekir.
            </p>
          </div>
          <div class="calc-result-box" style="display:flex;flex-direction:column;justify-content:space-between;">
            <div>
              <div style="font-size:0.78rem;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:var(--text-secondary);" id="fb-kadro-lbl">3 YIL KADRO HAK EDİŞ TARİHİ</div>
              <div class="calc-score-big" id="fb-kadro-date" style="font-size:2.15rem;">02.09.2027</div>
              <div class="tool-progress-wrap" aria-label="3 yıl ilerleme çubuğu">
                <div class="tool-progress-fill" id="fb-progress-bar" style="width:0%;"></div>
              </div>
              <div style="font-size:0.84rem;color:var(--text-secondary);margin-bottom:14px;" id="fb-progress-txt">—</div>
              <div class="calc-breakdown-card">
                <div class="calc-bd-row"><span>30 Günlük Dilekçe Son Günü:</span><strong id="fb-apply-end">—</strong></div>
                <div class="calc-bd-row"><span>+1 Yıl Tayin / Nakil Açılışı:</span><strong id="fb-tayin-date">—</strong></div>
                <div class="calc-bd-row"><span>Kadroya Kalan Gün:</span><strong id="fb-rem-days">—</strong></div>
              </div>
            </div>
            <a href="/rehber/sozlesmeli-personelden-kadroya-gecis-haklari-ve-tayin/" class="btn-editorial-primary" style="width:100%;justify-content:center;margin-top:14px;">Kadroya Geçiş Rehberi →</a>
          </div>
        </div>
      </div>

      <!-- TAB 2: 1 YIL BEKLEME -->
      <div id="fb-panel-bekleme" class="tool-tab-panel" style="display:none;">
        <div class="calc-grid">
          <div>
            <h2 style="font-family:var(--font-editorial);font-size:1.25rem;margin:0 0 14px;">Fesih Tarihi ve Geçiş Durumu</h2>
            <div style="margin-bottom:14px;">
              <label for="bw-date" class="calc-field-label">Sözleşme Fesih / Ayrılış Tarihi</label>
              <input type="date" id="bw-date" class="calc-input" value="2026-06-15">
            </div>
            <div style="margin-bottom:14px;">
              <label for="bw-reason" class="calc-field-label">Fesih Nedeni / Hedeflenen Kadro</label>
              <select id="bw-reason" class="calc-input">
                <option value="resign" selected>Tek taraflı fesih / istifa → Başka bir 4/B pozisyonu</option>
                <option value="title_change">Öğrenimle ihraz edilen üst/farklı mesleki unvana geçiş (Ek m.1/ç)</option>
                <option value="family_health">Eş durumu veya sağlık mazeretiyle nakil imkânı yokluğu</option>
                <option value="project_end">Kısmi zamanlı veya belirli süreli proje görevi bitimi</option>
                <option value="to_4a_kit">657 4/A Kadrolu Memur veya 399 KİT / Akademik kadroya geçiş</option>
              </select>
            </div>
            <p style="font-size:0.82rem;color:var(--text-secondary);line-height:1.55;margin:6px 0 0;">
              Sözleşmeli Personel Çalıştırılmasına İlişkin Esaslar Ek Madde 1 kapsamında tek taraflı fesih yasağı yalnızca <strong>yeni 4/B pozisyonlarına</strong> dönüşte uygulanır.
            </p>
          </div>
          <div class="calc-result-box" style="display:flex;flex-direction:column;justify-content:space-between;">
            <div>
              <div id="bw-verdict-badge" class="tool-verdict-pill warn">1 YIL BEKLEME UYGULANIR</div>
              <div class="calc-score-big" id="bw-elig-date" style="font-size:2.15rem;">15.06.2027</div>
              <div class="calc-breakdown-card">
                <div class="calc-bd-row"><span>Kalan Bekleme Süresi:</span><strong id="bw-rem-days">—</strong></div>
                <div class="calc-bd-row"><span>Hukuki Durum:</span><strong id="bw-rule-note" style="text-align:right;max-width:60%;">Ek m.1 Kısıtı</strong></div>
              </div>
              <p style="font-size:0.8rem;color:var(--text-secondary);margin:12px 0 0;line-height:1.5;" id="bw-detail-txt"></p>
            </div>
            <a href="/kategori/sozlesmeli-personel/" class="btn-editorial-primary" style="width:100%;justify-content:center;margin-top:14px;">Açık 4/B İlanlarını Gör →</a>
          </div>
        </div>
      </div>
    </section>

    <article class="article-body-card apple-glass prose">
      <h2>3+1 Modeli Nedir ve Takvim Nasıl İşler?</h2>
      <p>26 Ocak 2023 tarihli Resmî Gazete’de yayımlanan <strong>7433 sayılı Kanun</strong> ile 657 sayılı Devlet Memurları Kanunu’nun 4/B maddesinde köklü bir değişikliğe gidilerek sözleşmeli personelin 3 yıllık fiili hizmet sonrası kadroya geçişi kalıcı hale getirilmiştir. Göreve başlayan 4/B sözleşmeli personel aynı kurumda üç tam yıl çalıştıktan sonra 30 gün içinde yazılı talepte bulunursa bulunduğu ilde <strong>4/A memur kadrosuna</strong> atanır. Kadroya atandıktan sonra 1 yıl daha aynı görev yerinde çalışma yükümlülüğü sürer; toplam 4 yıl tamamlandığında kurum içi ve kurumlar arası nakil hakları açılır.</p>
      <div class="table-scroll-wrap">
        <table>
          <thead>
            <tr>
              <th>Aşama</th>
              <th>Süre / Kural</th>
              <th>Dikkat Edilecek Nokta</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>1. Sözleşmeli Hizmet</strong></td><td>3 tam yıl (1.095 gün+)</td><td>Aylıksız izin ve askerlik günleri süreyi öteler</td></tr>
            <tr><td><strong>2. Kadro Talebi</strong></td><td>Hak edişten itibaren 30 gün</td><td>Yazılı başvuru zorunludur; otomatik geçiş değildir</td></tr>
            <tr><td><strong>3. Kadrolu Görev</strong></td><td>+1 yıl aynı görev yeri</td><td>Can güvenliği ve sağlık/eş mazereti istisnaları saklıdır</td></tr>
            <tr><td><strong>4. Tam Haklar</strong></td><td>4. yıl sonunda</td><td>4/A nakil, tayin ve görevde yükselme hakları açılır</td></tr>
          </tbody>
        </table>
      </div>
      <h2>4/B 1 Yıl Bekleme Kısıtı ve 4 İstisna Hali</h2>
      <p>Sözleşmeli personel istifa ederken en sık “1 yıl başka yere atanamama” cezasıyla karşılaşır. Ancak aşağıdaki istisnalardan birine giren adaylar fesih tarihinden itibaren <strong>hiç beklemeden</strong> yeni görevine başlayabilir:</p>
      <ul>
        <li><strong>Unvan Değişikliği İstisnası:</strong> Çalıştığınız unvandan farklı ve öğrenim durumunuzla ihraz ettiğiniz mesleki bir unvana (örneğin büro personelinden mühendislik, hemşirelik, avukatlık veya öğretmenliğe) atanmak.</li>
        <li><strong>Eş ve Sağlık Mazereti:</strong> Kurumun başka ilde teşkilatı yoksa veya mazerete bağlı yer değişikliği fiilen mümkün değilse yapılan fesihler.</li>
        <li><strong>Kısmi Zamanlı / Proje Süreli Sözleşmeler:</strong> Tam zamanlı olmayan veya belirli süreli proje kapsamındaki sözleşmelerin doğal sona ermesi.</li>
        <li><strong>4/A Memuriyet ve 399 KİT Geçişi:</strong> 1 yıl kısıtı yalnızca 4/B pozisyonlarına yeniden atanmayı engeller; <a href="/rehber/osym-merkezi-atama-tercih-stratejisi-ve-nitelik-kodlari/">ÖSYM Merkezi Atama</a> ile kadrolu memurluğa veya KİT’lere geçiş serbesttir.</li>
      </ul>
      <p><strong>Uyarı:</strong> Bu araç mevzuat esaslarına dayalı planlama rehberi sunar; kesin kadro geçiş ve istisna değerlendirmesi kurumunuzun personel dairesince yapılır. Yeni alım şartları için <a href="/rehber/2026-kpss-4b-sozlesmeli-personel-alim-sartlari/">2026 KPSS 4/B Şartları Rehberi</a>’ni inceleyebilirsiniz.</p>
      <h2>Başvuru Sürecinde Dikkat Edilmesi Gereken Pratik Ayrıntılar</h2>
      <p>7433 sayılı Kanun kapsamında 3 yıllık fiili hizmet süresini tamamlayan personelin kadroya geçirilmesi kurum tarafından kendiliğinden başlatılmaz; ilgili personelin <strong>30 günlük hak düşürücü süre</strong> içinde bağlı bulunduğu birim amirliğine veya personel daire başkanlığına yazılı dilekçe vermesi şarttır. Dilekçenin evrak kayıt numarasıyla teslim alınması ve bir nüshasının saklanması ileride doğabilecek idari gecikmelere karşı en güvenli yöntemdir.</p>
      <ul>
        <li><strong>Ücretsiz İzin ve Askerlik Günleri:</strong> Doğum sonrası aylıksız izin, muvazzaf askerlik veya diğer ücretsiz izin dönemleri 3 yıllık fiili çalışma hesabına dahil edilmez; kullandığınız gün sayısı kadar kadro hak ediş tarihiniz ileriye ötelenir.</li>
        <li><strong>Yıllık İzin ve Raporlar:</strong> Sözleşme kapsamında hak edilen yıllık ücretli izinler ile yasal sınırlar içindeki hastalık/doğum istirahatleri genel uygulamada fiili hizmetten düşülmez.</li>
        <li><strong>Kadroya Geçişten Sonraki 1 Yıl (Mazeret Tayini):</strong> Kadroya atandıktan sonra 1 yıl aynı ilde görev yapma şartı vardır; ancak can güvenliği ile eş durumu/sağlık mazereti gibi yasal zorunluluk hallerinde 657 DMK ve ilgili yönetmelikler çerçevesinde istisnai değerlendirme yapılabilir.</li>
        <li><strong>399 KİT Sözleşmeli Personel Ayrımı:</strong> Kamu İktisadi Teşebbüslerinde (TCDD, EÜAŞ, DHMİ, PTT vb.) 399 sayılı KHK kapsamında çalışan sözleşmeli personel 7433 sayılı 3+1 düzenlemesinin doğrudan kapsamında değildir; bu kurumlarda özlük ve tayin esasları kendi teşkilat yönetmeliklerine göre yürütülür.</li>
        <li><strong>İstifa ve Yedek Liste Riski:</strong> Unvan değişikliği istisnasından yararlanmadan tek taraflı fesih yapan adayların 1 yıllık bekleme süresi fesih onay tarihini izleyen günden itibaren işler. Bu süre dolmadan başka bir 4/B ilanına başvurup yerleşseniz bile atamanız güvenlik/sicil kontrolünde iptal edilebilir.</li>
      </ul>
      <h2>Sıkça Sorulan Sorular</h2>
      {faq_html}
    </article>
    """

    calc_script = """
    <script>
      (function () {
        function parseISO(str) {
          if (!str) return null;
          var p = str.split("-");
          if (p.length !== 3) return null;
          return new Date(Number(p[0]), Number(p[1]) - 1, Number(p[2]));
        }
        function addYears(d, y) {
          var n = new Date(d.getFullYear() + y, d.getMonth(), d.getDate());
          if (n.getMonth() !== d.getMonth()) n.setDate(0);
          return n;
        }
        function addDays(d, days) {
          var n = new Date(d.getTime());
          n.setDate(n.getDate() + days);
          return n;
        }
        function fmtDate(d) {
          return String(d.getDate()).padStart(2, "0") + "." + String(d.getMonth() + 1).padStart(2, "0") + "." + d.getFullYear();
        }
        function diffDays(a, b) {
          return Math.round((new Date(b.getFullYear(), b.getMonth(), b.getDate()) - new Date(a.getFullYear(), a.getMonth(), a.getDate())) / 86400000);
        }

        function calcKadroPure(startISO, unpaidDays, refISO) {
          var sd = parseISO(startISO);
          if (!sd) return null;
          var ref = parseISO(refISO) || new Date();
          var up = Math.max(0, parseInt(unpaidDays, 10) || 0);
          var kadro = addDays(addYears(sd, 3), up);
          var applyEnd = addDays(kadro, 30);
          var tayin = addYears(kadro, 1);
          var totalSpan = Math.max(1, diffDays(sd, kadro));
          var elapsed = Math.max(0, Math.min(totalSpan, diffDays(sd, ref)));
          var pct = Math.round((elapsed / totalSpan) * 100);
          var rem = diffDays(ref, kadro);
          return { kadro: kadro, applyEnd: applyEnd, tayin: tayin, pct: pct, rem: rem };
        }

        function calcBeklemePure(resignISO, reason, refISO) {
          var rd = parseISO(resignISO);
          if (!rd) return null;
          var ref = parseISO(refISO) || new Date();
          var exempt = reason !== "resign";
          var elig = exempt ? rd : addYears(rd, 1);
          var rem = exempt ? 0 : Math.max(0, diffDays(ref, elig));
          return { exempt: exempt, elig: elig, rem: rem };
        }

        window.KPR_CALC_4B = { calcKadro: calcKadroPure, calcBekleme: calcBeklemePure };

        function renderKadro() {
          var st = document.getElementById("fb-status").value;
          document.getElementById("fb-kit-warn").style.display = st === "kit399" ? "block" : "none";
          var r = calcKadroPure(document.getElementById("fb-start").value, document.getElementById("fb-unpaid").value);
          if (!r) return;
          document.getElementById("fb-kadro-date").textContent = fmtDate(r.kadro);
          document.getElementById("fb-apply-end").textContent = fmtDate(r.applyEnd);
          document.getElementById("fb-tayin-date").textContent = fmtDate(r.tayin);
          document.getElementById("fb-rem-days").textContent = r.rem > 0 ? (r.rem + " Gün") : "Süre Doldu ✓";
          document.getElementById("fb-progress-bar").style.width = r.pct + "%";
          document.getElementById("fb-progress-txt").textContent = "%" + r.pct + " tamamlandı (" + (r.rem > 0 ? r.rem + " gün kaldı" : "kadro başvuru hakkı doğdu") + ")";
        }

        function renderBekleme() {
          var reason = document.getElementById("bw-reason").value;
          var r = calcBeklemePure(document.getElementById("bw-date").value, reason);
          if (!r) return;
          var badge = document.getElementById("bw-verdict-badge");
          var dateEl = document.getElementById("bw-elig-date");
          var noteEl = document.getElementById("bw-rule-note");
          var detEl = document.getElementById("bw-detail-txt");
          if (r.exempt) {
            badge.className = "tool-verdict-pill ok";
            badge.textContent = "İSTİSNA KAPSAMINDA — BEKLEME YOK";
            dateEl.textContent = "Hemen Başvurabilir";
            document.getElementById("bw-rem-days").textContent = "0 Gün";
            noteEl.textContent = "Ek m.1 İstisnası";
            detEl.textContent = "Seçilen durum Sözleşmeli Personel Çalıştırılmasına İlişkin Esaslar Ek m.1 istisnaları veya kapsam dışı kadro geçişidir. Belgenizle birlikte bekleme süresine takılmadan başvuru yapabilirsiniz.";
          } else {
            badge.className = "tool-verdict-pill warn";
            badge.textContent = r.rem > 0 ? "1 YIL BEKLEME UYGULANIR" : "1 YILLIK SÜRE DOLDU ✓";
            dateEl.textContent = fmtDate(r.elig);
            document.getElementById("bw-rem-days").textContent = r.rem > 0 ? (r.rem + " Gün") : "0 Gün (Açık)";
            noteEl.textContent = "Ek m.1 Kısıtı";
            detEl.textContent = r.rem > 0
              ? "Fesih tarihinden itibaren 1 tam yıl dolmadan başka bir 4/B pozisyonuna atama yapılamaz. 4/A memuriyet, 399 KİT veya akademik kadrolara ise bu süre içinde başvurabilirsiniz."
              : "1 yıllık yeniden istihdam kısıt süreniz dolmuştur; şartlarını sağladığınız tüm 4/B ilanlarına yeniden başvurabilirsiniz.";
          }
        }

        document.querySelectorAll("[data-fb-tab]").forEach(function (btn) {
          btn.addEventListener("click", function () {
            var t = btn.getAttribute("data-fb-tab");
            document.querySelectorAll("[data-fb-tab]").forEach(function (b) {
              var on = b === btn;
              b.classList.toggle("active", on);
              b.setAttribute("aria-selected", on ? "true" : "false");
            });
            document.getElementById("fb-panel-kadro").style.display = t === "kadro" ? "block" : "none";
            document.getElementById("fb-panel-bekleme").style.display = t === "bekleme" ? "block" : "none";
          });
        });
        ["fb-status", "fb-start", "fb-unpaid"].forEach(function (id) {
          var el = document.getElementById(id);
          if (el) { el.addEventListener("input", renderKadro); el.addEventListener("change", renderKadro); }
        });
        ["bw-date", "bw-reason"].forEach(function (id) {
          var el = document.getElementById(id);
          if (el) { el.addEventListener("input", renderBekleme); el.addEventListener("change", renderBekleme); }
        });
        renderKadro();
        renderBekleme();
      })();
    </script>
    """

    ld_list = [
        {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": "4/B Sözleşmeli 3+1 Kadroya Geçiş ve 1 Yıl Bekleme Süresi Hesaplama",
            "url": f"{BASE_URL}/araclar/4b-kadro-ve-bekleme-suresi/",
            "applicationCategory": "UtilitiesApplication",
            "operatingSystem": "Web",
            "inLanguage": "tr-TR",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "TRY"},
            "publisher": {"@type": "Organization", "name": "Kamu Personel Rehberi"},
        },
        _breadcrumb_ld([
            ("Ana Sayfa", "/"),
            ("Hesaplama Araçları", "/araclar/"),
            ("4/B 3+1 & 1 Yıl Bekleme", "/araclar/4b-kadro-ve-bekleme-suresi/"),
        ]),
        faq_ld,
    ]
    write_html(
        website_dir,
        "araclar/4b-kadro-ve-bekleme-suresi/index.html",
        render_page_shell(
            title="4/B 3+1 Kadroya Geçiş ve 1 Yıl Bekleme Süresi Hesaplama | KPR",
            description="7433 sayılı Kanun kapsamında 4/B sözleşmeli personelin 3+1 kadroya geçiş ve nakil tarihi ile istifa sonrası 1 yıl bekleme süresi denetleyici aracı.",
            canonical_path="/araclar/4b-kadro-ve-bekleme-suresi/",
            body_html=body_html,
            json_ld=ld_list,
            active_nav="araclar",
            extra_script=calc_script,
            include_adsense=True,
        ),
    )
    return ("/araclar/4b-kadro-ve-bekleme-suresi/", today, "0.92")


def _build_degree_step_tool(
    website_dir: Path,
    render_page_shell: Callable[..., str],
    write_html: Callable[[Path, str, str], None],
    today: str,
) -> Tuple[str, str, str]:
    faqs = [
        ("657 sayılı Kanun’a göre lisans mezunu memur kaçtan başlar?", "Dört yıllık yükseköğrenim (lisans) mezunu memur 9. derecenin 1. kademesinden (9/1) başlar ve öğrenim tavanı olan 1. derecenin 4. kademesine (1/4) kadar yükselebilir. Mühendis ve mimarlar Teknik Hizmetler Sınıfında 8/1’den başlar."),
        ("3 kademe 1 derece kuralı nasıl çalışır?", "Her tam hizmet yılında memur bir kademe ilerler. Üç kademe tamamlandığında üst derecenin 1. kademesine geçilir (örneğin 9/1 → 9/2 → 9/3 → 8/1). Üst derecelerde kademe sayıları 3. derecede 8, 2. derecede 6 ve 1. derecede 4 ile sınırlıdır."),
        ("8 yıl disiplin cezası almamak ne sağlar?", "657 sayılı Kanun madde 64/4 uyarınca son sekiz yıl içinde herhangi bir disiplin cezası almayan memurlara aylık derecelerinin yükseltilmesinde dikkate alınmak üzere bir kademe ilerlemesi uygulanır."),
        ("Yüksek lisans ve doktora derece–kademeye nasıl etki eder?", "657 sayılı Kanun m.36/A-9 uyarınca memuriyetten önce veya memuriyet sırasında yüksek lisans yapanlara 1 kademe, doktora (mesleğiyle ilgili) tamamlayanlara ise 1 derece ilerlemesi verilir."),
        ("Aylık gösterge ile ek gösterge aynı şey midir?", "Hayır. Aylık gösterge derece–kademe tablosundan (657 m.43) gelir ve tüm memurlarda aynıdır (ör. 9/1 = 620, 1/4 = 1.500). Ek gösterge ise unvan ve hizmet sınıfına göre ayrıca belirlenir (ör. öğretmen/polis/hemşire 1. derece = 3.600)."),
    ]
    faq_html, faq_ld = _faq_html_and_ld(faqs)

    body_html = f"""
    <nav class="breadcrumb-nav" aria-label="Konum">
      <a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span>
      <a href="/araclar/">Araçlar</a><span class="breadcrumb-sep">/</span>
      <span>Derece–Kademe &amp; Gösterge</span>
    </nav>

    <section class="page-hero-card apple-glass">
      <span class="page-kicker">657 DMK MADDE 36, 43, 64, 67 &amp; 68</span>
      <h1 class="page-h1">657 DMK Memur Derece–Kademe ve Gösterge Hesaplama Robotu</h1>
      <p class="page-lead">Öğrenim düzeyinize göre memuriyete giriş derece–kademenizi, 8 yıllık disiplin cezasız kademe hakkınızı, yüksek lisans/doktora intibakınızı ve Temmuz–Aralık 2026 resmî aylık katsayısıyla (<strong>1,575512</strong>) gösterge aylığınızı hesaplayın.</p>
    </section>

    <section class="article-body-card apple-glass" style="margin-bottom:28px;">
      <div class="calc-grid">
        <div>
          <h2 style="font-family:var(--font-editorial);font-size:1.25rem;margin:0 0 14px;">Öğrenim, Hizmet ve İntibak Bilgileri</h2>
          <div style="margin-bottom:14px;">
            <label for="dk-edu" class="calc-field-label">Öğrenim Düzeyi / Sınıf (657 m.36/A Giriş &amp; Tavan)</label>
            <select id="dk-edu" class="calc-input">
              <option value="ortaokul">Ortaokul (Giriş 14/2 → Tavan 5/9)</option>
              <option value="lise">Lise (Giriş 13/3 → Tavan 3/8)</option>
              <option value="meslek_lise">Meslek / Teknik Lise (Giriş 12/2 → Tavan 3/8)</option>
              <option value="onlisans">Ön Lisans — 2 Yıl (Giriş 10/2 → Tavan 1/4)</option>
              <option value="lisans" selected>Lisans — 4 Yıl (Giriş 9/1 → Tavan 1/4)</option>
              <option value="muhendis">Mühendis / Mimar — 4 Yıl (Giriş 8/1 → Tavan 1/4)</option>
              <option value="fak5">5 Yıllık Fakülte (Giriş 9/2 → Tavan 1/4)</option>
              <option value="tip6">Tıp Fakültesi — 6 Yıl (Giriş 9/3 → Tavan 1/4)</option>
            </select>
          </div>
          <div class="calc-row-2">
            <div>
              <label for="dk-start" class="calc-field-label">Memuriyete Başlama Tarihi</label>
              <input type="date" id="dk-start" class="calc-input" value="2018-09-01">
            </div>
            <div>
              <label for="dk-prior" class="calc-field-label">İntibak Edilen Önceki Hizmet (Yıl)</label>
              <input type="number" id="dk-prior" class="calc-input" min="0" max="30" value="0">
            </div>
          </div>
          <div class="calc-check-grid">
            <label class="calc-check-item"><input type="checkbox" id="dk-bonus8" checked> <span>8 yılda bir disiplin cezasız +1 kademe (m.64/4)</span></label>
            <label class="calc-check-item"><input type="checkbox" id="dk-prep"> <span>Hazırlık sınıfı (+1 kademe)</span></label>
            <label class="calc-check-item"><input type="checkbox" id="dk-msc"> <span>Yüksek lisans (+1 kademe)</span></label>
            <label class="calc-check-item"><input type="checkbox" id="dk-phd"> <span>Meslekle ilgili doktora (+1 derece)</span></label>
          </div>
        </div>

        <div class="calc-result-box" style="display:flex;flex-direction:column;justify-content:space-between;">
          <div>
            <div style="font-size:0.78rem;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:var(--text-secondary);">HESAPLANAN DERECE / KADEME</div>
            <div class="calc-score-big" id="dk-out-dk">6/1</div>
            <div style="font-size:0.86rem;color:var(--text-secondary);margin-bottom:14px;" id="dk-summary-sub">8 tam hizmet yılı + 1 kademe (8 yıl)</div>
            <div class="calc-breakdown-card">
              <div class="calc-bd-row"><span>Başlangıç Derece / Kademe:</span><strong id="dk-start-out">9/1</strong></div>
              <div class="calc-bd-row"><span>657 m.43 Aylık Gösterge:</span><strong id="dk-ind-out">760</strong></div>
              <div class="calc-bd-row"><span>2026/2 Gösterge Aylığı:</span><strong id="dk-ind-tl">1.197,39 TL</strong></div>
              <div class="calc-bd-row"><span>Öğrenim Tavanı:</span><strong id="dk-ceil-out">1/4</strong></div>
              <div class="calc-bd-row"><span>Bir Sonraki İlerleme:</span><strong id="dk-next-out">—</strong></div>
            </div>
          </div>
          <a href="/araclar/emekli-ikramiyesi-ve-kidem-tazminati/" class="btn-editorial-primary" style="width:100%;justify-content:center;margin-top:14px;">Emekli İkramiyesi Hesapla →</a>
        </div>
      </div>
    </section>

    <article class="article-body-card apple-glass prose">
      <h2>657 Sayılı Kanun’da Giriş Derece–Kademeleri ve Tavanlar</h2>
      <p>Memurların aylık ve emeklilik hesaplarına esas olan derece/kademe ilerlemesi <strong>657 sayılı Devlet Memurları Kanunu madde 36/A</strong> uyarınca öğrenim düzeyine göre belirlenir. Gösterge tutarları yalnızca taban/yan ödemeler öncesi temel “gösterge aylığını” oluşturur; toplam net maaşı görmek için <a href="/araclar/memur-maas-hesaplama/">2027 Memur Maaş Hesaplama Robotu</a>’nu kullanabilirsiniz.</p>
      <div class="table-scroll-wrap">
        <table>
          <thead>
            <tr>
              <th>Öğrenim Düzeyi</th>
              <th>Giriş Derece / Kademe</th>
              <th>Yükselinebilecek En Üst Derece</th>
              <th>Giriş Göstergesi</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Ortaokul</strong></td><td>14/2</td><td>5/9</td><td>520</td></tr>
            <tr><td><strong>Lise (Genel)</strong></td><td>13/3</td><td>3/8</td><td>540</td></tr>
            <tr><td><strong>Meslek / Teknik Lise</strong></td><td>12/2</td><td>3/8</td><td>550</td></tr>
            <tr><td><strong>Ön Lisans (2 Yıl)</strong></td><td>10/2</td><td>1/4</td><td>600</td></tr>
            <tr><td><strong>Lisans (4 Yıl)</strong></td><td>9/1</td><td>1/4</td><td>620</td></tr>
            <tr><td><strong>Mühendis / Mimar (4 Yıl)</strong></td><td>8/1</td><td>1/4</td><td>660</td></tr>
            <tr><td><strong>5 Yıllık Fakülte</strong></td><td>9/2</td><td>1/4</td><td>630</td></tr>
            <tr><td><strong>Tıp Fakültesi (6 Yıl)</strong></td><td>9/3</td><td>1/4</td><td>645</td></tr>
          </tbody>
        </table>
      </div>
      <h2>Kademe ve Derece İlerlemesinde Önemli Kurallar</h2>
      <ul>
        <li><strong>Yıllık İlerleme (m.64):</strong> Bulunduğu kademede en az 1 yıl fiilen çalışan memur bir ileri kademeye geçer; her 3 kademe 1 üst dereceye karşılık gelir.</li>
        <li><strong>Kademe Sayısı Sınırı:</strong> 1. derecede en fazla 4 kademe (1/4), 2. derecede 6 kademe (2/6), 3. derecede 8 kademe (3/8), 4–15. derecelerde 9 kademe bulunur.</li>
        <li><strong>Kazanılmış Hak Aylığı (m.67):</strong> Üst derecede boş kadro olmasa bile memurun kazanılmış hak aylığı öğrenim tavanını aşmamak kaydıyla üst dereceye yükseltilebilir.</li>
        <li><strong>Adaylık ve İstisnalar:</strong> 2016 yılında verilen ilave 1 derece (toplu sözleşme) gibi özel kanun/sözleşme artışları burada otomatik eklenmez; kesin kayıt için e-Devlet HİTAP hizmet belgeniz ve kurum personel biriminiz esastır.</li>
      </ul>
      <h2>Yüksek Lisans, Doktora, 8 Yıl Bonusu ve Torba Kadro (m.68/B)</h2>
      <p>Memuriyet süresince kazanılan akademik dereceler ve disiplin sicili, derece/kademe ilerlemesini doğrudan hızlandırır. <strong>657 sayılı Kanun m.36/A-9</strong> gereğince memuriyete girmeden önce veya memuriyet sırasında tamamlanan yüksek lisans eğitimi <strong>+1 kademe</strong>, doktora eğitimi ise toplam <strong>+1 derece (3 kademe)</strong> sağlar. Yüksek lisans nedeniyle daha önce 1 kademe alan personel doktorasını bitirdiğinde ilave 2 kademe daha ilerler; yani iki eğitim birlikte en fazla toplam 1 derece (3 kademe) olarak uygulanır.</p>
      <div class="table-scroll-wrap">
        <table>
          <thead>
            <tr>
              <th>Kural / Madde</th>
              <th>Sağladığı Hak</th>
              <th>Temel Şart / Sınır</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Hazırlık Sınıfı (m.36/A-6-b)</strong></td><td>+1 kademe</td><td>Lise/üniversitede zorunlu veya isteğe bağlı 1 yıl yabancı dil hazırlık</td></tr>
            <tr><td><strong>8 Yıl Kuralı (m.64/4)</strong></td><td>+1 kademe</td><td>Son 8 yıl içinde herhangi bir disiplin cezası almamış olmak</td></tr>
            <tr><td><strong>Yüksek Lisans (m.36/A-9)</strong></td><td>+1 kademe</td><td>Tezli/tezsiz ayrımı gözetmeksizin belge ibrazıyla (tek sefer)</td></tr>
            <tr><td><strong>Doktora (m.36/A-9)</strong></td><td>+1 derece (3 kademe)</td><td>Yüksek lisans +1 kademe dahil toplam tavan 3 kademedir</td></tr>
            <tr><td><strong>Torba Kadro (m.68/B)</strong></td><td>Erken üst derece ataması</td><td>3 ve 4. derece için en az 8 yıl, 1 ve 2. derece için en az 10 yıl hizmet</td></tr>
          </tbody>
        </table>
      </div>
      <h2>e-Devlet Üzerinden Resmî Derece ve Gösterge Kontrolü</h2>
      <p>Bu sayfadaki hesaplama planlama ve karşılaştırma amaçlıdır. Resmî kazanılmış hak aylığı dereceniz ile emekli keseneğine esas dereceniz (örneğin özel sektörde geçen SSK/Bağ-Kur hizmetlerinin birleştirilmesi veya ücretsiz izinler nedeniyle) birbirinden farklı olabilir. Kesin bilginizi doğrulamak için <strong>e-Devlet → HİTAP Hizmet Dökümü</strong> belgesinden “Kazanılmış Hak Aylığı (KHA)” ve “Emekliliğe Esas Aylık (EEA)” satırlarını kontrol edebilir; yükseköğrenim veya hizmet birleştirme intibakı için kurum personel biriminize dilekçe verebilirsiniz. Emeklilik ikramiyesine etkisini incelemek için <a href="/araclar/emekli-ikramiyesi-ve-kidem-tazminati/">Emekli İkramiyesi Hesaplama</a> aracını da kullanabilirsiniz.</p>
      <h2>Sıkça Sorulan Sorular</h2>
      {faq_html}
    </article>
    """

    calc_script = f"""
    <script>
      (function () {{
        var IND = {INDICATOR_TABLE_JSON};
        var MONTHLY_COEFF = 1.575512;
        var EDU = {{
          ortaokul:    {{ d: 14, k: 2, minD: 5 }},
          lise:        {{ d: 13, k: 3, minD: 3 }},
          meslek_lise: {{ d: 12, k: 2, minD: 3 }},
          onlisans:    {{ d: 10, k: 2, minD: 1 }},
          lisans:      {{ d: 9,  k: 1, minD: 1 }},
          muhendis:    {{ d: 8,  k: 1, minD: 1 }},
          fak5:        {{ d: 9,  k: 2, minD: 1 }},
          tip6:        {{ d: 9,  k: 3, minD: 1 }}
        }};

        function maxStepFor(deg) {{
          if (deg === 1) return 4;
          if (deg === 2) return 6;
          if (deg === 3) return 8;
          return 9;
        }}

        function advanceSteps(state, steps, minDeg) {{
          var d = state.d, k = state.k;
          for (var i = 0; i < steps; i++) {{
            if (d > minDeg) {{
              if (k >= 3) {{ d -= 1; k = k - 2; }}
              else {{ k += 1; }}
            }} else {{
              var mx = maxStepFor(d);
              if (k < mx) k += 1;
            }}
          }}
          return {{ d: d, k: k }};
        }}

        function calcDerecePure(opts) {{
          var e = EDU[opts.edu] || EDU.lisans;
          var startState = {{ d: e.d, k: e.k }};
          var bonusSteps = 0;
          if (opts.prep) bonusSteps += 1;
          if (opts.phd) bonusSteps += 3;
          else if (opts.msc) bonusSteps += 1;
          var svcYears = Math.max(0, Math.floor(Number(opts.serviceYears) || 0));
          var priorYears = Math.max(0, Math.floor(Number(opts.priorYears) || 0));
          var totalYears = svcYears + priorYears;
          var bonus8 = opts.bonus8 ? Math.floor(svcYears / 8) : 0;
          var st = advanceSteps(startState, totalYears + bonusSteps + bonus8, e.minD);
          var arr = IND[String(st.d)] || IND["9"];
          var indVal = arr[Math.min(st.k - 1, arr.length - 1)];
          var atCeiling = (st.d === e.minD && st.k === maxStepFor(e.minD));
          return {{
            startLabel: e.d + "/" + e.k,
            ceilLabel: e.minD + "/" + maxStepFor(e.minD),
            d: st.d, k: st.k, label: st.d + "/" + st.k,
            indicator: indVal,
            indicatorTl: indVal * MONTHLY_COEFF,
            svcYears: svcYears, totalYears: totalYears, bonus8: bonus8,
            atCeiling: atCeiling
          }};
        }}

        window.KPR_CALC_DERECE = {{ calc: calcDerecePure, IND: IND }};

        function parseISO(str) {{
          if (!str) return null;
          var p = str.split("-");
          if (p.length !== 3) return null;
          return new Date(Number(p[0]), Number(p[1]) - 1, Number(p[2]));
        }}

        function fmtDate(d) {{
          return String(d.getDate()).padStart(2, "0") + "." + String(d.getMonth() + 1).padStart(2, "0") + "." + d.getFullYear();
        }}

        function render() {{
          var sd = parseISO(document.getElementById("dk-start").value) || new Date(2018, 8, 1);
          var now = new Date();
          var svc = now.getFullYear() - sd.getFullYear();
          var anniv = new Date(now.getFullYear(), sd.getMonth(), sd.getDate());
          if (now < anniv) svc -= 1;
          svc = Math.max(0, svc);
          var nextProg = new Date(now >= anniv ? now.getFullYear() + 1 : now.getFullYear(), sd.getMonth(), sd.getDate());

          var r = calcDerecePure({{
            edu: document.getElementById("dk-edu").value,
            serviceYears: svc,
            priorYears: document.getElementById("dk-prior").value,
            bonus8: document.getElementById("dk-bonus8").checked,
            prep: document.getElementById("dk-prep").checked,
            msc: document.getElementById("dk-msc").checked,
            phd: document.getElementById("dk-phd").checked
          }});
          document.getElementById("dk-out-dk").textContent = r.label;
          document.getElementById("dk-start-out").textContent = r.startLabel;
          document.getElementById("dk-ind-out").textContent = String(r.indicator);
          document.getElementById("dk-ind-tl").textContent = r.indicatorTl.toLocaleString("tr-TR", {{ minimumFractionDigits: 2, maximumFractionDigits: 2 }}) + " TL";
          document.getElementById("dk-ceil-out").textContent = r.ceilLabel;
          document.getElementById("dk-next-out").textContent = r.atCeiling ? "Tavana Ulaşıldı" : fmtDate(nextProg);
          document.getElementById("dk-summary-sub").textContent =
            r.totalYears + " tam yıl hizmet" + (r.bonus8 > 0 ? " + " + r.bonus8 + " kademe (8 yıl hakkı)" : "");
        }}

        ["dk-edu", "dk-start", "dk-prior", "dk-bonus8", "dk-prep", "dk-msc", "dk-phd"].forEach(function (id) {{
          var el = document.getElementById(id);
          if (el) {{ el.addEventListener("input", render); el.addEventListener("change", render); }}
        }});
        render();
      }})();
    </script>
    """

    ld_list = [
        {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": "657 DMK Memur Derece–Kademe ve Gösterge Hesaplama Robotu",
            "url": f"{BASE_URL}/araclar/derece-kademe-hesaplama/",
            "applicationCategory": "UtilitiesApplication",
            "operatingSystem": "Web",
            "inLanguage": "tr-TR",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "TRY"},
            "publisher": {"@type": "Organization", "name": "Kamu Personel Rehberi"},
        },
        _breadcrumb_ld([
            ("Ana Sayfa", "/"),
            ("Hesaplama Araçları", "/araclar/"),
            ("Derece–Kademe Hesaplama", "/araclar/derece-kademe-hesaplama/"),
        ]),
        faq_ld,
    ]
    write_html(
        website_dir,
        "araclar/derece-kademe-hesaplama/index.html",
        render_page_shell(
            title="657 Memur Derece–Kademe ve Aylık Gösterge Hesaplama | KPR",
            description="657 sayılı Kanun m.36/43/64 uyarınca öğrenim giriş derecesi, 8 yıllık kademe hakkı, yüksek lisans/doktora intibakı ve güncel aylık gösterge tutarı.",
            canonical_path="/araclar/derece-kademe-hesaplama/",
            body_html=body_html,
            json_ld=ld_list,
            active_nav="araclar",
            extra_script=calc_script,
            include_adsense=True,
        ),
    )
    return ("/araclar/derece-kademe-hesaplama/", today, "0.91")


def build_public_tools_pages(
    website_dir: Path,
    render_page_shell: Callable[..., str],
    write_html: Callable[[Path, str, str], None],
    today: str,
) -> List[Tuple[str, str, str]]:
    return [
        _build_tools_hub(website_dir, render_page_shell, write_html, today),
        _build_retirement_severance_tool(website_dir, render_page_shell, write_html, today),
        _build_4b_tenure_tool(website_dir, render_page_shell, write_html, today),
        _build_degree_step_tool(website_dir, render_page_shell, write_html, today),
    ]
