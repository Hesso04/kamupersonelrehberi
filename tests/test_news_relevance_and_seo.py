"""
Kamu Alaka Filtresi v3.0, Resmî Haber Kaynakları ve NewsArticle SEO Doğrulama Testleri
"""
from datetime import datetime
from pathlib import Path
import json
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scrapers.content_filter import ContentFilterEngine
from scrapers.official_news import _parse_news_date, _smart_tr_title_case
from modules.content_hygiene import extract_embedded_tr_dates
from modules.editorial_pipeline import EditorialWriterAgent, ArticleFetcherAgent


REJECT_HEADLINES = [
    ("Navigasyona uydular, çamura saplandılar", "TRT Haber", "Jandarma ekipleri mahsur kalanları kurtardı."),
    ("THY'den avantajlı bilet kampanyası", "TRT Haber", "Yurt içi ve yurt dışı uçak biletlerinde indirim."),
    ("16 ilde siber suç operasyonu: 80 tutuklama", "TRT Haber", "Siber suçlarla mücadele kapsamında operasyon."),
    ("Mali suçlarla mücadelede 8 ilde operasyon: 55 tutuklama", "TRT Haber", "Vergi ve mali suç örgütlerine baskın."),
    ("Uluslararası seviyede aranan şahıs Antalya'da yakalandı", "TRT Haber", "Kırmızı bültenle aranan şahıs yakalandı."),
    ("İkinci el araç ticaretinde 6 bin kilometre şartı kaldırıldı", "TRT Haber", "Otomobil satışına ilişkin yönetmelik değişti."),
    ("Ticaret Bakanlığından AVMlere ibadet genelgesi", "TRT Haber", "AVM'lerde mescit düzenlemesi."),
    ("İçişleri Bakanlığından 12 il için 'sarı' kodlu uyarı", "TRT Haber", "Sağanak yağış ve fırtına bekleniyor."),
    ("Ziraat Türkiye Kupası'nda son 16 turu kura çekimi yapıldı", "Anadolu Ajansı", "Eşleşmeler belli oldu."),
    ("YÖK Başkanı Özvar: Mehmet Akif Ersoy hiç şüphesiz tarihimizin bizlere armağan ettiği müstesna şahsiyetlerden biridir", "Anadolu Ajansı", "Anma konuşması."),
    ("Akran zorbalığıyla mücadele çalışmalarında 6,2 milyon öğrenciye ulaşıldı", "TRT Haber", "Okullarda farkındalık eğitimi."),
    ("Cumhuriyet tarihinin en kapsamlı tarım sayımı sonuçları açıklanacak", "TRT Haber", "TÜİK tarım sayımı verilerini duyuracak."),
    ("Sosyal Güvenlik Kurumu 2027 Yılı Tıbbi Malzeme Sözleşmeleri Hakkında", "SGK", "Genel sağlık sigortası tıbbi malzeme sözleşmeleri."),
    ("Sağlık filosuna dev takviye: 600 ambulans ve UMKE aracı", "TRT Haber", "Sağlık Bakanlığı yeni araçları teslim aldı."),
    ("İstanbul 2 No'lu Barosu 5 bin üyeye ulaştı", "TRT Haber", "Baro başkanlığı üye sayısını açıkladı."),
    ("395 internet sitesine erişim engellendi", "TRT Haber", "BTK kararıyla erişim engeli."),
    ("Nilüfer Apartmanı davasının firari şüphelisi Irak'tan Türkiye'ye getirildi", "TRT Haber", "Adli süreç devam ediyor."),
    ("Sağlık turizminde yeni dönem", "TRT Haber", "Uluslararası sağlık turizmi yönetmeliği."),
    ("Akaryakıtta ÖTV artışı uygulanmayacak", "TRT Haber", "Hazine ve Maliye kararı."),
    ("Asgari ücret artışını fırsata çevirmek isteyenlere tavizsiz denetim", "TRT Haber", "Fahiş fiyat denetimi."),
    ("TABLO-1. 657 SAYILI DMK'NIN 4/B MADDESİ VE 663 SAYILI KHK'NIN 45/A", "ÖSYM", "Sözleşmeli personel pozisyonları tablosu."),
]

ACCEPT_HEADLINES = [
    ("KPSS-2026/3: Sağlık Bakanlığının Sözleşmeli Pozisyonlarına Yerleştirme Yapmak İçin Tercih Kılavuzu", "ÖSYM", "ATAMA_KADRO"),
    ("KPSS-2026/2: Bazı Kamu Kurum ve Kuruluşlarının Kadro ve Pozisyonlarına Yerleştirme Sonuçları Açıklandı", "ÖSYM", "ATAMA_KADRO"),
    ("Sağlık Bakanlığı'na 38 bin personel alınacak", "TRT Haber", "ATAMA_KADRO"),
    ("Sağlık Bakanlığı lisans alımında 16 bin 857 pozisyon: İşte kadrolar", "Sağlık Bakanlığı", "ATAMA_KADRO"),
    ("Taşra Teşkilatı Hizmet Birimlerinde İstihdam Edilmek Üzere 8.939 Sürekli İşçi Alım İlanı", "Sağlık Bakanlığı YHGM", "ISCI_SOZLESMELI"),
    ("2027 Yılı Öğretmenlik Mesleği Kariyer Basamaklarında İlerlemeye İlişkin Kılavuz", "MEB Personel", "ATAMA_KADRO"),
    ("2027 Yılı Yarıyıl Tatili Öğretmenlerin Mazerete Bağlı Yer Değiştirme Başvurusu", "MEB Personel", "ATAMA_KADRO"),
    ("Cumhurbaşkanlığı Strateji ve Bütçe Başkanlığı 38 uzman yardımcısı alacak", "Hazine ve Maliye Bakanlığı", "ATAMA_KADRO"),
    ("Hazine ve Maliye Bakanlığı 74 uzman yardımcısı alacak", "TRT Haber", "ATAMA_KADRO"),
    ("Türkşeker 259 sürekli işçi alacak", "TRT Haber", "ISCI_SOZLESMELI"),
    ("Kıyı Emniyeti 96 işçi alacak", "TRT Haber", "ISCI_SOZLESMELI"),
    ("Bakan Işıkhan duyurdu: İŞKUR programlarındaki günlük ödeme yüzde 30 arttı", "ÇSGB", "ISCI_SOZLESMELI"),
    ("Memur ve emeklinin gözü 4 Ocak'ta açıklanacak enflasyon rakamlarında", "TRT Haber", "OZLUK_MAAS"),
    ("Kamu konutlarının 2027 aylık kira bedelleri belirlendi", "TRT Haber", "OZLUK_MAAS"),
    ("Arabuluculuğun yeni ücret tarifesi belli oldu", "TRT Haber", "OZLUK_MAAS"),
    ("2027 yılı bilirkişilik ücretleri belli oldu", "TRT Haber", "OZLUK_MAAS"),
    ("Kahramanmaraş'ta 7 bin 655 konutun kurası çekildi", "TOKİ", "SOSYAL_HAK_TOKI"),
]


def test_reject_offtopic_headlines():
    for title, inst, summary in REJECT_HEADLINES:
        res = ContentFilterEngine.filter_item(
            title=title,
            summary=summary,
            content=summary,
            institution=inst,
            strict_mode=True,
        )
        assert not res.is_allowed, f"Off-topic should be rejected: {title!r} -> {res}"


def test_accept_kamu_headlines_and_categories():
    for title, inst, expected_cat in ACCEPT_HEADLINES:
        res = ContentFilterEngine.filter_item(
            title=title,
            summary=title,
            content=title,
            institution=inst,
            strict_mode=True,
        )
        assert res.is_allowed, f"Valid kamu headline rejected: {title!r} -> {res.reject_reason}"
        if expected_cat == "ISCI_SOZLESMELI" and "günlük ödeme" in title.lower():
            assert res.category in ("ISCI_SOZLESMELI", "OZLUK_MAAS"), f"Unexpected category for {title}: {res.category}"
        else:
            assert res.category == expected_cat, f"Expected {expected_cat} for {title!r}, got {res.category}"


def test_turkish_abbreviated_dates_and_title_case():
    dt = _parse_news_date("28 Ara 2026")
    assert dt is not None and (dt.year, dt.month, dt.day) == (2026, 12, 28)
    emb = extract_embedded_tr_dates("15 Ara 2026 tarihli duyuru")
    assert len(emb) == 1 and (emb[0].year, emb[0].month, emb[0].day) == (2026, 12, 15)

    titled = _smart_tr_title_case("MİLLÎ EĞİTİM BAKANLIĞI KPSS VE İŞKUR SÜREKLİ İŞÇİ ALIMI DUYURUSU")
    assert "KPSS" in titled and "İŞKUR" in titled
    assert "Bakanlığı" in titled and "ve" in titled.split()


def test_near_duplicate_dedup():
    fetcher = ArticleFetcherAgent()
    items = [
        {"title": "Türkşeker 259 sürekli işçi alacak", "source_url": "https://www.trthaber.com/1", "summary": "Kısa özet"},
        {"title": "Türkiye Şeker Fabrikaları AŞ 259 sürekli işçi alacak", "source_url": "https://www.aa.com.tr/2", "summary": "Daha uzun ve detaylı resmi açıklama metni burada yer alıyor."},
    ]
    deduped = fetcher.deduplicate(items)
    assert len(deduped) == 1
    assert "Daha uzun" in deduped[0]["summary"]


def test_editorial_fallback_no_boilerplate_and_has_internal_links():
    writer = EditorialWriterAgent()
    writer.nvidia_key = ""
    writer.groq_key = ""
    item = {
        "clean_title": "KPSS-2026/3 Sağlık Bakanlığı Sözleşmeli Personel Tercih Kılavuzu Yayımlandı",
        "institution": "ÖSYM",
        "source_name": "ÖSYM Resmi Duyurular",
        "source_url": "https://www.osym.gov.tr/",
        "publish_date_formatted": "29 Aralık 2026",
        "category": "ATAMA_KADRO",
        "summary": "ÖSYM tarafından yayımlanan KPSS-2026/3 kılavuzu ile Sağlık Bakanlığının sözleşmeli pozisyonlarına yerleştirme tercih süreci başladı.",
    }
    res = writer.write_article(item, "")
    body = res["body_html"]
    assert "önemli detaylar netleşti" not in body.lower()
    assert "/araclar/" in body or "/rehber/" in body
    from bs4 import BeautifulSoup
    wc = len(BeautifulSoup(body, "html.parser").get_text(" ").split())
    assert wc >= 240, f"Fallback article too short: {wc}"


def test_generated_news_pages_have_seo_and_zero_offtopic():
    ed_path = ROOT_DIR / "docs" / "data" / "editorial_news.json"
    assert ed_path.exists()
    data = json.loads(ed_path.read_text(encoding="utf-8"))
    arts = data.get("articles", [])
    assert len(arts) >= 12, f"Expected >= 12 kamu news articles, got {len(arts)}"

    for a in arts:
        fres = ContentFilterEngine.filter_item(
            title=a["headline"],
            summary=a.get("excerpt", ""),
            content="",
            institution=a.get("institution", ""),
            strict_mode=True,
        )
        assert fres.is_allowed, f"Published news failed v3.0 filter: {a['headline']} -> {fres.reject_reason}"
        page = ROOT_DIR / "docs" / "haber" / a["slug"] / "index.html"
        assert page.exists(), f"Missing generated HTML page: {page}"
        html = page.read_text(encoding="utf-8")
        assert 'property="article:published_time"' in html
        assert '"NewsArticle"' in html
        assert '"speakable"' in html
        assert "önemli detaylar netleşti" not in html.lower()
