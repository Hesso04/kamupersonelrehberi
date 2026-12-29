"""
KAMU VE ADAY KİTLESİ AKILLI İÇERİK FİLTRELEME MOTORU (Smart Content Filter v2.0)
================================================================================
Bu modül, resmi kaynaklardan ve portallardan toplanan içerik havuzunu tarayarak:
1. Memur ve aday kitlesinin ilgilenmediği rutin bürokratik, protokol ve tören haberlerini
   (başsağlığı, ziyaret, tebrik, büyükelçi kabulleri vb.) otomatik olarak eler (Kara Liste).
2. Kitlenin doğrudan cebine, atamasına, özlük haklarına ve barınma/sosyal haklarına dokunan
   içerikleri (maaş, KPSS şartsız, 35 yaş, sürekli işçi, TOKİ vb.) önceliklendirir (Beyaz Liste).
3. "Yeni Nesil Editoryal Motor v2.0" özelliği ile entegre çalışır.
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from loguru import logger

from core.database import get_system_setting
from modules.content_hygiene import tr_lower


@dataclass
class FilterResult:
    is_allowed: bool
    score: int  # 0 - 100 arası ilgi puanı
    category: str
    is_high_priority: bool
    matched_positive: List[str]
    matched_negative: List[str]
    reject_reason: Optional[str] = None


# 1. KARA LİSTE (Kitlemizi ilgilendirmeyen protokol, rutin bürokratik ve törensel haberler)
BLACKLIST_KEYWORDS = [
    "başsağlığı",
    "taziye",
    "şehit",
    "kabul etti",
    "kabulü",
    "ziyaret etti",
    "ziyarette bulundu",
    "nezaket ziyareti",
    "makamında ağırladı",
    "makamında kabul",
    "görüştü",
    "tebrik etti",
    "kutladı",
    "kutlama mesajı",
    "resepsiyon",
    "büyükelçi",
    "büyükelçisi",
    "büyükelçisini",
    "kınama",
    "kınadı",
    "lanetledi",
    "vefat",
    "anma töreni",
    "anıldı",
    "açılış töreni",
    "teftiş etti",
    "incelemelerde bulundu",
    "iftar programı",
    "yemek programı",
    "veda ziyareti",
    "plaket takdim",
    "heyet kabulü",
    "heyeti kabul etti",
    "basın toplantısı düzenledi",
    "açıklamalarda bulundu",
    "buluştu",
    "bir araya geldi",
    "ziyaret",
    "katıldı",
    "ziyareti",
    "toplantısına katıldı",
    "incelemede bulundu",
    "açılışını yaptı",
    "konuğu oldu",
    "programının konuğu",
    "yayınına katıldı",
    "canlı yayın konuğu",
    "zirvesi düzenlendi",
    "çalıştayı düzenlendi",
    "festivali başladı",
    "fuarı açıldı",
    "sempozyum düzenlendi",
    "imza töreni gerçekleştirildi",
    "mesajı",
    "kongresi",
    "sempozyumu",
    "konferansı",
    "konferansına",
    "röportaj",
    "madalya",
    "liseli şef",
    "kadına yönelik şiddet",
    "öğretmenler günü",
    "anıtkabir",
    "kabinesi",
    "külliyede",
    "cop31",
    "dirençli şehirler",
    "sıfır atık",
    "velileri",
    "özel öğretim kurumlarına",
    "dergisi",
    "teşekkür",
    "bursluluk sınavı",
    "ilkokullarda",
    "beceri temelli",
    "maarif kongresi",
    "eğitimin görünümü",
    "insani değerlerini",
    "evlatlarımızın güvenliği",
    "milli varlığımızın",
    "anahtar teslim",
    "teslim ediliyor",
    "hak sahiplerine teslim",
    "sanatçı edasıyla",
    "tarihi röper",
    "konut teslimatlarını açıkladı",
    # Siyasi parti ve teşkilat içi atama/gündem haberleri (kamu personeli alımı değildir)
    "ak parti",
    "akp",
    "chp",
    "mhp",
    "iyi parti",
    "dem parti",
    "yeniden refah",
    "zafer partisi",
    "saadet partisi",
    "deva partisi",
    "gelecek partisi",
    "siyasi parti",
    "siyasi ve hukuki işler",
    "parti sözcüsü",
    "parti teşkilatı",
    "parti içi",
    "il başkanı",
    "ilçe başkanı",
    "genel başkan yardımcısı",
    "milletvekili",
    "myk toplantısı",
    "mkyk",
    "seçim anketi",
    "belediye meclis üyesi",
    # Adli / spor / magazin / reklam içerikleri (kamu personeli gündemi dışı)
    "cinayet",
    "tutuklu",
    "katil",
    "uyuşturucu",
    "silahlı saldırı",
    "trafik kazası",
    "hayatını kaybetti",
    "yangın",
    "süper lig",
    "galatasaray",
    "fenerbahçe",
    "beşiktaş",
    "trabzonspor",
    "av görüntüleri",
    "ilandır",
    "reklam",
    "sponsorlu",
    # Adli / polis operasyonu / suç (v3.0)
    "tutuklama",
    "tutuklandı",
    "gözaltı",
    "gözaltına alındı",
    "siber suç operasyonu",
    "suç operasyonu",
    "mali suçlarla mücadele",
    "suç örgütü",
    "operasyonda yakalandı",
    "operasyonlarda",
    "aranan şahıs",
    "uluslararası seviyede aranan",
    "kırmızı bülten",
    "yakalandı",
    "yasa dışı içki",
    "kaçakçılık",
    "sahte içki",
    "dolandırıcılık",
    "hırsızlık",
    "fuhuş",
    "göçmen kaçakçılığı",
    "düzensiz göçmen",
    "terör operasyonu",
    "silah kaçakçılığı",
    "narkotik",
    "çete",
    "firari şüpheli",
    "firari şüphelisi",
    "erişim engellendi",
    # Kaza / doğa / meteoroloji (v3.0)
    "çamura saplandı",
    "çamura saplandılar",
    "navigasyona uy",
    "mahsur kaldı",
    "mahsur kalan",
    "sarı kodlu uyarı",
    "turuncu kodlu",
    "kırmızı kodlu",
    "sağanak yağış",
    "kar yağışı",
    "fırtına uyarısı",
    "çığ tehlikesi",
    "deprem meydana geldi",
    "heyelan",
    "sel baskını",
    "orman yangını",
    "ev yangını",
    "yangın çıktı",
    # Ticari kampanya / otomotiv / spor / yaşam / kurumsal PR gürültüsü (v3.0)
    "bilet kampanyası",
    "avantajlı bilet",
    "uçak bileti",
    "thy'den",
    "ikinci el araç",
    "6 bin kilometre",
    "otomobil satışı",
    "sıfır araç",
    "ibadet genelgesi",
    "avm'lere",
    "avmlere",
    "tarım sayımı",
    "ziraat türkiye kupası",
    "şampiyonlar ligi",
    "avrupa ligi",
    "milli takım",
    "teknik direktör",
    "transfer",
    "gol attı",
    "maç sonucu",
    "basketbol",
    "voleybol",
    "akran zorbalığı",
    "bitki çayları",
    "baldıran otu",
    "sigara bırakma",
    "diş muayenesi",
    "tıbbi malzeme sözleşmeleri",
    "sağlık turizmi",
    "ithalatta kota",
    "gümrük tarife",
    "ambalaj atığı",
    "hükümlüler için iş birliği",
    "ambulans ve umke aracı",
    "sağlık filosuna",
    "değerlendirme toplantısı",
    "tarihimizin bizlere armağan",
    "müstesna şahsiyet",
    "terörsüz türkiye",
    "kamu spotu",
    "gıda denetimi",
    "kuranı kerim",
    "yerli ultrason",
    "bağımsız bölümün dönüşümü",
    "asrın inşa",
    "ekonomi koordinasyon kurulu toplandı",
    "bilişim altyapısında bakım çalışması",
    "bakım çalışması",
    "ortak yazılı sınav",
    "ortak sınavlara ilişkin",
    "dinleme/izleme ve konuşma sınavlarına",
    "erken telafi eğitimi",
    "çalışma kitapları eba",
    "yabancı dil öğrenimi kolaylaşıyor",
    "oecdde örnek gösterildi",
    "yılbaşında 52 bin",
    "fırsata çevirmek",
    # Ham ÖSYM PDF tablo bağlantıları (ayrı kılavuz haberi mevcut)
    "tablo-1",
    "tablo-2",
    "tablo-3",
]

# 2. BEYAZ LİSTE / YÜKSEK İLGİ ANAHTARLARI (Kategori öncelik sırasıyla)
HIGH_INTEREST_PATTERNS: Dict[str, List[str]] = {
    "ATAMA_KADRO": [
        "kpss", "kpss-2026", "kpss-2027", "kpss şartsız", "kpsssiz", "ekpss", "ösym",
        "personel alımı", "personel alım", "personel alacak", "personel alınacak", "personel istihdam",
        "memur alımı", "memur alım", "memur alacak", "memur atama",
        "uzman yardımcısı", "uzman yardımcılığı", "müfettiş yardımcısı", "müfettiş yardımcılığı",
        "denetçi yardımcısı", "kaymakam aday", "hakim ve savcı",
        "zabıt katibi", "infaz koruma", "mübaşir", "büro personeli",
        "sağlık personeli alımı", "öğretmen atama", "öğretmen ataması",
        "öğretmenlerin mazerete bağlı", "öğretmenlik mesleği kariyer",
        "millî eğitim akademisi", "milli eğitim akademisi", "norm kadro",
        "polis alımı", "pomem", "pmyo", "paem", "bekçi alımı",
        "jandarma alımı", "jandarma personel", "jandarma astsubay", "jandarma subay",
        "subay alımı", "astsubay alımı", "uzman erbaş", "sözleşmeli er",
        "tercih kılavuzu", "tercihler başlıyor", "tercihler yarın",
        "yerleştirme sonuçları", "yerleştirilen adaylar", "kamu kurumlarına yerleştirilen",
        "atama kurası", "devlet hizmeti yükümlülüğü", "ilk defa ve yeniden atama",
        "kurumlararası naklen", "görevde yükselme", "unvan değişikliği", "ünvan değişikliği",
        "yer değiştirme", "mazeret tayini", "il içi atama", "iller arası atama",
        "branş dağılımı", "taban puan", "kadroya geçiş", "kamu personeli", "devlet memuru",
        "akademik kadro", "araştırma görevlisi", "öğretim üyesi", "öğretim görevlisi",
        "münhal kadro", "sınav takvimi", "seviye tespit sınavı", "kariyer basamakları",
        "giriş sınavı", "sözlü sınav", "eleme sınavı", "ales", "ydts", "e-ydts", "yds",
        "yabancı dil sınavları", "tus", "dus", "eus", "hmgs", "dhbt", "icra sınavı",
        "sayıştay", "kariyer kapısı", "ulusal staj programı", "sınav haklarına", "35 yaş sınırı",
        "kılavuz yayımlandı", "başvuru kılavuzu", "cevap kâğıtları", "cevap kağıtları",
        "sınav sonuçları", "tercih ücreti", "kadro dağılımı", "mülakat yeri", "mülakat tarihi",
        "kontenjan", "lisans alımında", "ön lisans alımında", "lise alımında", "kadro için ilana",
    ],
    "ISCI_SOZLESMELI": [
        "sürekli işçi", "daimi işçi", "işçi alımı", "işçi alım", "işçi alacak", "işçi alınacak",
        "4/b", "4/d", "657 sayılı dmk", "45/a",
        "sözleşmeli personel", "sözleşmeli bilişim", "sözleşmeli mühendis", "sözleşmeli pozisyon",
        "taşerona kadro", "belediye işçi", "işkur", "işkur programlar",
        "typ", "iup", "işgücü uyum",
        "temizlik görevlisi alım", "güvenlik görevlisi alım", "destek personeli alım",
        "koruma ve güvenlik görevlisi", "engelli ve eski hükümlü",
    ],
    "OZLUK_MAAS": [
        "memur maaşı", "memur maaşları", "memur ve emekli", "memur ve emeklinin",
        "memur zammı", "emekli maaşı", "emekli maaşları", "emekli zammı",
        "maaş farkı", "enflasyon farkı", "enflasyon rakamları",
        "3600 ek gösterge", "ek gösterge", "özlük hakları", "maaş katsayısı",
        "taban aylık", "seyyanen", "banka promosyonu", "maaş promosyonu",
        "bayram ikramiyesi", "emekli ikramiyesi", "ilave tediye", "tediye",
        "asgari ücret", "kıdem tazminatı", "ihbar tazminatı",
        "ek ders ücreti", "nöbet ücreti", "harcırah", "yolluk", "kira yardımı",
        "kamu konutları", "kamu konutlarının", "lojman kira", "toplu sözleşme",
        "memur-sen", "kamu-sen", "kesk",
        "bilirkişilik ücret", "bilirkişilik ücretleri", "bilirkişilik ücreti",
        "bilirkişi ücret", "bilirkişi ücretleri", "bilirkişi ücreti",
        "arabuluculuk asgari ücret", "arabuluculuğun yeni ücret",
        "tanıklık ücreti", "tanık ücretleri", "gider avansı",
        "sgk prim", "emeklilik şartları", "eyt", "bağ-kur prim",
        "genel sağlık sigortası", "gelir vergisi dilimi",
        "masraf karşılıkları ücret tablosu", "günlük ödeme", "cep harçlığı",
        "emekli öğretim üyesinin",
    ],
    "SOSYAL_HAK_TOKI": [
        "toki", "sosyal konut", "konut kurası", "konutun hak sahipleri", "konutun kurası",
        "ilk evim", "arsa kurası", "memur konut", "lojman",
    ],
    "MEVZUAT": [
        "657 sayılı", "399 sayılı", "4857 sayılı", "5510 sayılı", "5434 sayılı",
        "disiplin affı", "memur disiplin", "tayin yönetmeliği", "atama yönetmeliği",
        "personel yönetmeliği", "kamu görevlileri", "devlet memurları kanunu",
        "resmi gazete'de", "resmî gazete'de", "arabuluculuk", "bilirkişilik",
        "atama ve yer değiştirme yönetmeliği", "sağlık hizmetlerinin denetimine",
        "sertifika verilecek",
    ],
    "DEZENFORMASYON": [
        "dezenformasyon", "dmm", "iddia doğru değil", "asparagas",
        "yalan haber", "gerçeği yansıtmamaktadır",
    ],
}

_OFFICIAL_TRUSTED_INSTITUTIONS = (
    "ösym", "osym", "ölçme, seçme ve yerleştirme",
    "meb personel", "personel genel müdürlüğü",
    "yhgm", "yönetim hizmetleri genel müdürlüğü", "sağlık bakanlığı (yhgm)",
    "işkur", "iskur", "türkiye iş kurumu",
    "yök", "yok", "yükseköğretim kurulu",
    "afad", "afet ve acil durum",
)

_DMM_KAMU_SIGNAL_KEYWORDS = (
    "kamu", "memur", "emekli", "maaş", "zam", "atama", "kpss", "ösym",
    "toki", "sgk", "meb", "işçi", "sözleşmeli", "personel", "asgari ücret",
    "ikramiye", "bakanlık", "bakanlığı", "kurumu", "kadro",
)


class ContentFilterEngine:
    """
    Kamu Personel Rehberi Akıllı Editoryal Filtreleme ve Kitle Skorlama Motoru (v3.0).
    """

    @classmethod
    def is_engine_v2_active(cls) -> bool:
        """
        Yeni Nesil Editoryal Motor v2.0'ın aktif olup olmadığını döndürür.
        Patron panelinden açılıp kapatılabilir.
        Varsayılan: 'true' (aktif).
        """
        val = get_system_setting("EDITORIAL_ENGINE_V2_ENABLED", "true")
        return str(val).strip().lower() in ["true", "1", "yes", "on", "aktif"]

    @classmethod
    def filter_item(
        cls,
        title: str,
        content: str = "",
        summary: str = "",
        institution: str = "",
        strict_mode: bool = False
    ) -> FilterResult:
        """
        Verilen başlık ve içeriği analiz ederek kitlenin ilgisine uygunluğunu denetler.

        Dönüş:
            FilterResult: İzin durumu, uygunluk skoru (0-100), tespit edilen pozitif/negatif anahtarlar.
        """
        full_text = tr_lower(f"{title} {summary} {content}")
        title_lower = tr_lower(title)
        title_summary_lower = tr_lower(f"{title} {summary}")
        inst_lower = tr_lower(institution)

        matched_negative = []
        matched_positive = []
        best_category = "RESMI_HABER"
        highest_cat_score = 0
        title_positive_count = 0
        total_positive_count = 0

        # Eğer Editoryal Motor v2.0 kapalıysa ve zorunlu mod değilse filtreyi pasif tut
        if not strict_mode and not cls.is_engine_v2_active():
            return FilterResult(
                is_allowed=True,
                score=50,
                category="RESMI_HABER",
                is_high_priority=False,
                matched_positive=[],
                matched_negative=[],
                reject_reason=None
            )

        # 1. KARA LİSTE KONTROLÜ
        for bad_kw in BLACKLIST_KEYWORDS:
            pat = r"\b" + re.escape(bad_kw) + r"\b"
            if re.search(pat, title_lower):
                matched_negative.append(f"başlık:{bad_kw}")
            elif re.search(pat, full_text):
                matched_negative.append(f"metin:{bad_kw}")

        title_negatives = [n for n in matched_negative if n.startswith("başlık:")]
        if title_negatives:
            reason = f"Protokol/alakasız içerik kara listesine takıldı: {', '.join(title_negatives)}"
            logger.debug(f"[FİLTRE RED] '{title[:50]}' -> {reason}")
            return FilterResult(
                is_allowed=False,
                score=10,
                category="PROTOKOL_ELENDI",
                is_high_priority=False,
                matched_positive=[],
                matched_negative=matched_negative,
                reject_reason=reason
            )

        # 2. BEYAZ LİSTE / POZİTİF KATEGORİ PUANLAMASI (Öncelik sırası korunur)
        for cat, keywords in HIGH_INTEREST_PATTERNS.items():
            cat_score = 0
            for kw in keywords:
                pat = r"\b" + re.escape(kw) + r"\b"
                if re.search(pat, title_lower):
                    cat_score += 35
                    title_positive_count += 1
                    total_positive_count += 1
                    matched_positive.append(f"{cat}:{kw}(başlık)")
                elif re.search(pat, full_text):
                    cat_score += 10
                    total_positive_count += 1
                    matched_positive.append(f"{cat}:{kw}")

            if cat_score > highest_cat_score:
                highest_cat_score = cat_score
                best_category = cat

        # DMM / Dezenformasyon maddelerinde mutlaka kamu/personel/memur/kurum sinyali ara
        if best_category == "DEZENFORMASYON":
            if not any(re.search(r"\b" + re.escape(k) + r"\b", title_summary_lower) for k in _DMM_KAMU_SIGNAL_KEYWORDS):
                return FilterResult(
                    is_allowed=False,
                    score=15,
                    category="ALAKASIZ_ELENDI",
                    is_high_priority=False,
                    matched_positive=matched_positive,
                    matched_negative=matched_negative,
                    reject_reason="DMM bülteni kamu personeli, maaş, sınav veya sosyal hak gündemiyle ilgili değil.",
                )

        # Taban Puan Hesaplaması:
        # Pozitif kamu/istihdam/sınav/özlük eşleşmesi YOKSA haber doğrudan elenir
        if highest_cat_score == 0:
            reason = "Kamu personeli alımı, KPSS/sınav, atama, özlük veya mevzuat ile doğrudan ilgili bulunmadı."
            return FilterResult(
                is_allowed=False,
                score=20,
                category="ALAKASIZ_ELENDI",
                is_high_priority=False,
                matched_positive=[],
                matched_negative=matched_negative,
                reject_reason=reason,
            )

        # Başlık Öncelikli Kalkan (Title-First Grounding)
        is_trusted_inst = any(tok in inst_lower for tok in _OFFICIAL_TRUSTED_INSTITUTIONS)
        if title_positive_count == 0 and not (is_trusted_inst and total_positive_count >= 2):
            return FilterResult(
                is_allowed=False,
                score=25,
                category="ALAKASIZ_ELENDI",
                is_high_priority=False,
                matched_positive=matched_positive,
                matched_negative=matched_negative,
                reject_reason="baslikta_kamu_sinyali_yok",
            )

        base_score = min(100, 50 + highest_cat_score)

        # Metin içi negatif kelimelerin puan kırması
        body_negatives = [n for n in matched_negative if n.startswith("metin:")]
        if body_negatives:
            base_score -= len(body_negatives) * 15

        final_score = max(0, min(100, base_score))

        if final_score < 40:
            reason = f"Kitle ilgi skoru yetersiz ({final_score}/100). Memur/aday odaklı bulunmadı."
            return FilterResult(
                is_allowed=False,
                score=final_score,
                category=best_category,
                is_high_priority=False,
                matched_positive=matched_positive,
                matched_negative=matched_negative,
                reject_reason=reason
            )

        is_high_priority = final_score >= 75 or best_category in ["OZLUK_MAAS", "ATAMA_KADRO", "ISCI_SOZLESMELI", "SOSYAL_HAK_TOKI"]

        return FilterResult(
            is_allowed=True,
            score=final_score,
            category=best_category,
            is_high_priority=is_high_priority,
            matched_positive=matched_positive,
            matched_negative=matched_negative,
            reject_reason=None
        )


def check_audience_relevance(title: str, content: str = "", summary: str = "") -> Tuple[bool, str, int]:
    """
    Hızlı kontrol fonksiyonu: (Geçti mi, Kategori, Skor)
    """
    res = ContentFilterEngine.filter_item(title=title, content=content, summary=summary)
    return res.is_allowed, res.category, res.score
