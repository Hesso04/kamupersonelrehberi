"""
Kamu Personel Rehberi — Organik SEO Büyüme Sayfaları & 2027 Memur Maaş Aracı
=============================================================================
1. /araclar/memur-maas-hesaplama/  -> 2027 Memur Maaş & Zam Hesaplama Robotu
                                      (Resmi Temmuz–Aralık 2026 HMB katsayıları +
                                       Ocak 2027 %5 + enflasyon farkı senaryoları,
                                       WebApplication + FAQPage + BreadcrumbList JSON-LD)
2. /ilanlar/                       -> İl & Kategori İlan Dizini (CollectionPage JSON-LD)
3. /ilanlar/<sehir>/               -> En az 3 açık ilanı olan iller için programmatik SEO hub'ları
4. /kategori/<slug>/               -> En az 3 açık ilanı olan kategoriler için programmatik SEO hub'ları
"""

from __future__ import annotations

import html
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

BASE_URL = "https://kamupersonelrehberiniz.me"

# 81 İl Kanonik Slug -> Doğru Türkçe İsim Eşlemesi
TURKEY_PROVINCES: Dict[str, str] = {
    "adana": "Adana",
    "adiyaman": "Adıyaman",
    "afyonkarahisar": "Afyonkarahisar",
    "agri": "Ağrı",
    "aksaray": "Aksaray",
    "amasya": "Amasya",
    "ankara": "Ankara",
    "antalya": "Antalya",
    "ardahan": "Ardahan",
    "artvin": "Artvin",
    "aydin": "Aydın",
    "balikesir": "Balıkesir",
    "bartin": "Bartın",
    "batman": "Batman",
    "bayburt": "Bayburt",
    "bilecik": "Bilecik",
    "bingol": "Bingöl",
    "bitlis": "Bitlis",
    "bolu": "Bolu",
    "burdur": "Burdur",
    "bursa": "Bursa",
    "canakkale": "Çanakkale",
    "cankiri": "Çankırı",
    "corum": "Çorum",
    "denizli": "Denizli",
    "diyarbakir": "Diyarbakır",
    "duzce": "Düzce",
    "edirne": "Edirne",
    "elazig": "Elazığ",
    "erzincan": "Erzincan",
    "erzurum": "Erzurum",
    "eskisehir": "Eskişehir",
    "gaziantep": "Gaziantep",
    "giresun": "Giresun",
    "gumushane": "Gümüşhane",
    "hakkari": "Hakkari",
    "hatay": "Hatay",
    "igdir": "Iğdır",
    "isparta": "Isparta",
    "istanbul": "İstanbul",
    "izmir": "İzmir",
    "kahramanmaras": "Kahramanmaraş",
    "karabuk": "Karabük",
    "karaman": "Karaman",
    "kars": "Kars",
    "kastamonu": "Kastamonu",
    "kayseri": "Kayseri",
    "kilis": "Kilis",
    "kirikkale": "Kırıkkale",
    "kirklareli": "Kırklareli",
    "kirsehir": "Kırşehir",
    "kocaeli": "Kocaeli",
    "konya": "Konya",
    "kutahya": "Kütahya",
    "malatya": "Malatya",
    "manisa": "Manisa",
    "mardin": "Mardin",
    "mersin": "Mersin",
    "mugla": "Muğla",
    "mus": "Muş",
    "nevsehir": "Nevşehir",
    "nigde": "Niğde",
    "ordu": "Ordu",
    "osmaniye": "Osmaniye",
    "rize": "Rize",
    "sakarya": "Sakarya",
    "samsun": "Samsun",
    "sanliurfa": "Şanlıurfa",
    "siirt": "Siirt",
    "sinop": "Sinop",
    "sirnak": "Şırnak",
    "sivas": "Sivas",
    "tekirdag": "Tekirdağ",
    "tokat": "Tokat",
    "trabzon": "Trabzon",
    "tunceli": "Tunceli",
    "usak": "Uşak",
    "van": "Van",
    "yalova": "Yalova",
    "yozgat": "Yozgat",
    "zonguldak": "Zonguldak",
}

_TR_SLUG_MAP = str.maketrans({
    "ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g", "ı": "i", "İ": "i", "I": "i",
    "ö": "o", "Ö": "o", "ş": "s", "Ş": "s", "ü": "u", "Ü": "u",
})

# İl adına göre Türkçe bulunma eki (-da / -de / -ta / -te)
_BACK_VOWELS = set("aıouAIOU")
_HARD_CONSONANTS = set("fstkçşhpFSTKÇŞHP")


def _esc(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def _norm_city_slug(raw: str) -> str:
    s = str(raw or "").strip().translate(_TR_SLUG_MAP).lower()
    s = re.sub(r"[^a-z]+", "", s)
    if s == "icel":
        return "mersin"
    if s == "afyon":
        return "afyonkarahisar"
    return s


def _tr_locative(name: str) -> str:
    """Türkçe yer adına uygun apostroflu bulunma eki üretir (Ankara'da, İstanbul'da, Düzce'de, Siirt'te)."""
    clean = str(name or "").strip()
    if not clean:
        return ""
    last_char = clean[-1]
    last_vowel = "e"
    for ch in reversed(clean):
        if ch in "aeıioöuüAEIİOÖUÜ":
            last_vowel = ch
            break
    cons = "t" if last_char in _HARD_CONSONANTS else "d"
    vow = "a" if last_vowel in _BACK_VOWELS else "e"
    return f"{clean}’{cons}{vow}"


def extract_job_city_slugs(job: Dict[str, Any]) -> List[str]:
    """Bir ilanın açıkça hedeflendiği kanonik il slug'larını (81 il sözlüğüne göre) döndürür."""
    found: List[str] = []
    seen: set = set()

    req_cities = (job.get("req_v2") or {}).get("cities") or []
    candidates: List[str] = [str(c) for c in req_cities if c]

    raw_city = str(job.get("city") or "")
    if raw_city and "türkiye" not in raw_city.lower() and "belirtil" not in raw_city.lower():
        for part in re.split(r"[,/|;-]+", raw_city):
            if part.strip():
                candidates.append(part.strip())

    for cand in candidates:
        slug = _norm_city_slug(cand)
        if slug in TURKEY_PROVINCES and slug not in seen:
            seen.add(slug)
            found.append(slug)

    return found


# Kategori Hub Tanımları
CATEGORY_HUB_SPECS: List[Dict[str, Any]] = [
    {
        "slug": "kpss-sartsiz-ilanlar",
        "portal_cat": "kpss_sartsiz",
        "name": "KPSS Şartsız Kamu İlanları",
        "short_name": "KPSS Şartsız Alımlar",
        "h1": "2026–2027 KPSS Şartsız Kamu Personeli ve İşçi Alım İlanları",
        "kicker": "SINAVSIZ KAMU İSTİHDAMI",
        "meta_desc": "KPSS puanı aranmayan güncel İŞKUR sürekli işçi, belediye iştiraki, akademik ve kamu personeli alım ilanları; kura ve başvuru rehberi.",
        "intro": (
            "KPSS puanı bulunmayan veya sınava girmeden kamu kurumlarında görev almak isteyen adaylar için "
            "İŞKUR sürekli işçi (4/D), belediye şirketleri, özel yetenek ve mesleki uygulama sınavıyla yapılan güncel alımlar "
            "tek merkezde derlenmektedir. Bu sayfadaki tüm ilanlar Resmî Gazete, İŞKUR, SBB ve kurum portallarından günlük doğrulanır."
        ),
        "guidance_title": "KPSS Şartsız Alımlarda Başvuru ve Kura Süreci Nasıl İşler?",
        "guidance_paragraphs": [
            "4/D sürekli işçi alımlarında başvurular ağırlıklı olarak İŞKUR e-Şube (esube.iskur.gov.tr) ve e-Devlet üzerinden ikamet edilen il veya ilçe şartına bağlı olarak alınır. Kontenjanın 4 katı kadar asıl ve yedek aday noter huzurunda çekilen kura ile belirlenir.",
            "KPSS şartı aramayan bazı sözleşmeli ve teknik pozisyonlarda ise mesleki yeterlilik belgesi, ustalık/kalfalık sertifikası, sürücü belgesi veya belirli süreli SGK hizmet dökümü ön koşul olarak istenir. İlan son başvuru tarihinden önce belgelerin e-Devlet barkodlu biçimde hazır bulundurulması süreci hızlandırır.",
        ],
        "related_guides": [
            ("/rehber/kpss-sartsiz-kamu-personeli-ve-isci-alimi-nasil-yapilir/", "KPSS Şartsız Alım ve Kura Rehberi"),
            ("/rehber/e-devlet-kamu-ilan-basvuru-belgeleri-kontrol-listesi/", "e-Devlet Başvuru Belgeleri Kontrol Listesi"),
        ],
        "faqs": [
            ("KPSS olmadan hangi kamu kadrolarına başvurulabilir?", "İŞKUR sürekli işçi (temizlik, güvenlik, şoför, bakım-onarım, teknisyen), belediye iştirak şirketleri, EKPSS kura kadroları ve bazı özel yetenekli sözleşmeli unvanlara KPSS puanı olmadan başvurulabilir."),
            ("KPSS'siz alımlarda ikamet şartı zorunlu mu?", "İŞKUR üzerinden yayımlanan il düzeyindeki sürekli işçi alımlarında genellikle ilan yayım tarihinde adrese dayalı nüfus kayıt sisteminde ilgili il/ilçede ikamet etme şartı aranır; ulusal düzey ilanlarda Türkiye genelinden başvuru yapılabilir."),
            ("Noter kurasında isim çıkmazsa yedek listeden çağrılma şansı var mı?", "Evet. Asıl listedeki adaylardan evrak teslim etmeyen, güvenlik soruşturmasını geçemeyen veya şartları taşımadığı anlaşılanların yerine noter kurasındaki sıra gözetilerek yedek adaylar davet edilir."),
            ("KPSS şartsız alımlarda yaş sınırı kaçtır?", "İlanın niteliğine göre 18 yaşını doldurmuş olmak temel şarttır; üst yaş sınırı sürekli işçi alımlarında çoğunlukla 35–40 yaş bandında belirlenir, ancak kurum kılavuzuna göre değişiklik gösterebilir."),
        ],
    },
    {
        "slug": "sozlesmeli-personel",
        "portal_cat": "sozlesmeli",
        "name": "4/B Sözleşmeli Personel İlanları",
        "short_name": "4/B Sözleşmeli Personel",
        "h1": "2026–2027 4/B Sözleşmeli Personel Alım İlanları (Bakanlık & Üniversite)",
        "kicker": "657 DMK 4/B SÖZLEŞMELİ",
        "meta_desc": "Bakanlıklar, üniversite hastaneleri ve genel müdürlüklerin güncel 657 4/B sözleşmeli personel alım ilanları, KPSS taban şartları ve 3+1 kadro rehberi.",
        "intro": (
            "657 sayılı Devlet Memurları Kanunu'nun 4/B maddesi kapsamında yapılan sözleşmeli personel alımları; büro personeli, "
            "destek personeli, koruma ve güvenlik görevlisi, tekniker, mühendis ve sağlık personeli kadrolarında en yüksek kontenjanı sunar. "
            "Başvuruların büyük çoğunluğu KPSS B grubu puan sıralamasıyla mülakatsız olarak Kariyer Kapısı üzerinden tamamlanır."
        ),
        "guidance_title": "4/B Sözleşmeli Alımlarda 1 Yıl Bekleme Kuralı ve 3+1 Kadro Hakkı",
        "guidance_paragraphs": [
            "7433 sayılı Kanun düzenlemesi uyarınca 4/B sözleşmeli pozisyona atanan personel 3 yıl görev yaptıktan sonra kadroya (4/A) geçiş talebinde bulunabilir ve ardından 1 yıl daha aynı kurumda çalışarak nakil hakkı kazanır.",
            "Hâlihazırda 4/B sözleşmeli statüde çalışırken sözleşmesini tek taraflı fesheden adaylar, fesih tarihinden itibaren 1 yıl geçmedikçe yeniden 4/B pozisyonlarına atanamaz (istisnai unvan değişiklikleri hariç). Tercih yapmadan önce görev yeri ve unvan şartlarının dikkatle incelenmesi gerekir.",
        ],
        "related_guides": [
            ("/rehber/2026-kpss-4b-sozlesmeli-personel-alim-sartlari/", "2026 KPSS 4/B Sözleşmeli Alım Şartları"),
            ("/rehber/sozlesmeli-personelden-kadroya-gecis-haklari-ve-tayin/", "4/B'den Kadroya Geçiş ve Tayin Hakları"),
        ],
        "faqs": [
            ("4/B sözleşmeli personel alımlarında mülakat yapılıyor mu?", "Bakanlıkların ve üniversitelerin 4/B büro, destek, güvenlik ve sağlık personeli alımlarının büyük çoğunluğunda sözlü sınav yapılmaz; adaylar doğrudan KPSS P3, P93 veya P94 puan üstünlüğüne göre yerleştirilir."),
            ("4/B alımlarına başvurular nereden yapılır?", "Merkezi bakanlıklar ve çoğu devlet üniversitesi başvuruları e-Devlet entegreli Kariyer Kapısı (isealimkariyerkapisi.cbiko.gov.tr) üzerinden alır; bazı üniversiteler kendi başvuru portallarını kullanır."),
            ("4/B sözleşmeli personel maaşları kadrolu memurdan farklı mı?", "Benzer derece ve unvanlarda 4/B sözleşmeli brüt ücretleri ile 4/A memur maaşları büyük ölçüde paraleldir; ancak sözleşmeli personelde SGK primi kesintisi ve ek ödeme kalemleri nedeniyle ufak farklılıklar görülebilir."),
            ("Aynı anda birden fazla 4/B ilanına başvurulabilir mi?", "Farklı kurumların 4/B ilanlarına aynı dönemde başvuru yapmanın önünde yasal engel yoktur; ancak aynı kurumun ilanında genellikle yalnızca tek bir pozisyon koduna başvuru izni verilir."),
        ],
    },
    {
        "slug": "belediye-ilanlari",
        "portal_cat": "belediye",
        "name": "Belediye, Zabıta ve İtfaiye İlanları",
        "short_name": "Belediye & Zabıta",
        "h1": "2026–2027 Belediye Memur, Zabıta ve İtfaiye Eri Alım İlanları",
        "kicker": "YEREL YÖNETİM KADROLARI",
        "meta_desc": "Büyükşehir, il ve ilçe belediyelerinin güncel kadrolu memur, zabıta memuru, itfaiye eri ve mühendis alım ilanları; boy-kilo, yaş ve KPSS şartları.",
        "intro": (
            "Büyükşehir, il ve ilçe belediye başkanlıkları ile su-kanalizasyon idarelerinin (İSKİ, ASKİ, BUSKİ vb.) "
            "657 sayılı Kanun kapsamındaki ilk defa atanacak memur, zabıta memuru, itfaiye eri, mimar ve mühendis alımları bu sayfada "
            "güncel olarak listelenir. Belediye alımları doğrudan kadrolu (4/A) statüde olduğu için adaylar tarafından yoğun ilgi görmektedir."
        ),
        "guidance_title": "Belediye Zabıta ve İtfaiye Alımlarında Özel Şartlar",
        "guidance_paragraphs": [
            "Mahalli İdarelere İlk Defa Atanacaklara Dair Sınav ve Atama Yönetmeliği uyarınca zabıta ve itfaiye eri kadrolarına başvurabilmek için sınav tarihinde 30 yaşını doldurmamış olmak, erkeklerde en az 1,67 m ve kadınlarda en az 1,60 m boy şartını sağlamak ve boy-kilo dengesinde (+/− 10 kg) bulunmak zorunludur.",
            "Zabıta ve itfaiye başvuruları boy-kilo ölçümü nedeniyle çoğunlukla ilgili belediyeye şahsen yapılırken; düz memur, VHKİ, mühendis ve tahsildar kadroları elektronik ortamda veya posta yoluyla başvuru kabul edebilmektedir.",
        ],
        "related_guides": [
            ("/rehber/belediye-memur-ve-zabita-alimi-sartlari/", "Belediye Memur ve Zabıta Alımı Rehberi"),
            ("/rehber/kamu-mulakat-sinavi-hazirlik-ve-degerlendirme-kriterleri/", "Kamu Sözlü ve Uygulamalı Sınav Rehberi"),
        ],
        "faqs": [
            ("Belediye memur alımlarında KPSS taban puanı kaçtır?", "Belediye alımlarında ilan başvuru barajı genellikle 55, 60 veya 70 KPSS puanı olarak belirlenir; ancak sözlü/uygulamalı sınava kontenjanın 5 katı aday çağrıldığı için fiili sıralama puanı başvuruya göre değişir."),
            ("Zabıta ve itfaiye eri alımlarında hangi ehliyet istenir?", "Zabıta memuru kadrolarında genellikle en az B sınıfı sürücü belgesi, itfaiye eri kadrolarında ise büyük araç kullanımı için en az C sınıfı sürücü belgesi şartı aranır."),
            ("Belediye memuru olduktan sonra başka kuruma nakil olunabilir mi?", "Belediyelerde 657 DMK 4/A kadrosuna atanan memurlar, adaylık sürecini tamamladıktan sonra kurumlar arası muvafakat almak şartıyla diğer kamu kurumlarına veya belediyelere naklen geçebilir."),
            ("Belediye ilanlarına şahsen başvuru zorunlu mu?", "Zabıta memuru ve itfaiye eri ilanlarında sağlık personeli gözetiminde boy-kilo ölçümü yapıldığı için şahsen başvuru zorunludur; diğer memur kadrolarında ise ilanda belirtilen e-posta veya elektronik portal kullanılabilir."),
        ],
    },
    {
        "slug": "memur-alimlari",
        "portal_cat": "memur",
        "name": "Kadrolu Memur ve Uzman Yardımcılığı İlanları",
        "short_name": "Memur & Uzman Yrd.",
        "h1": "2026–2027 Kadrolu Memur, Müfettiş ve Uzman Yardımcılığı İlanları",
        "kicker": "657 4/A & KPSS-A KARİYER",
        "meta_desc": "Bakanlıklar, düzenleyici kurullar ve kamu kurumlarının güncel kadrolu memur, VHKİ, uzman yardımcısı, müfettiş yardımcısı ve kontrolör alım ilanları.",
        "intro": (
            "Devlet memurluğuna doğrudan 657 DMK 4/A kadrolu statüde veya KPSS-A kariyer meslek (uzman yardımcısı, müfettiş yardımcısı, "
            "denetmen ve kontrolör) yarışma sınavlarıyla atanmak isteyen adaylar için güncel resmi ilanlar bu sayfada toplanmıştır. "
            "Her ilanda KPSS puan türü, YDS dil şartı, yaş sınırı ve yazılı/sözlü sınav aşamaları doğrulanarak sunulur."
        ),
        "guidance_title": "KPSS-A Kariyer Meslekleri ve 4/A Memur Alımı Farkları",
        "guidance_paragraphs": [
            "KPSS B grubu memur ve VHKİ kadrolarında yerleştirme genellikle ÖSYM merkezi ataması (P3, P93, P94) ile mülakatsız yapılırken, KPSS A grubu uzman yardımcılığı ve müfettişlik ilanlarında kurumlar kendi yazılı ve sözlü yarışma sınavlarını düzenler.",
            "Kariyer meslek giriş sınavlarında çoğunlukla 35 yaşını doldurmamış olmak, İİBF/SBF/Hukuk veya ilgili mühendislik fakültelerinden mezun olmak ve kurumun belirttiği KPSS alan puan türünden (P4, P14, P35, P48 gibi) 70–80 bandında taban puan almak gerekir.",
        ],
        "related_guides": [
            ("/rehber/657-devlet-memurlari-kanunu-genel-basvuru-sartlari/", "657 DMK Genel Başvuru Şartları"),
            ("/rehber/osym-merkezi-atama-tercih-stratejisi-ve-nitelik-kodlari/", "ÖSYM Merkezi Atama ve Nitelik Kodları"),
        ],
        "faqs": [
            ("Kadrolu memur (4/A) alımlarında yaş sınırı var mı?", "ÖSYM merkezi B grubu memur yerleştirmelerinde genel bir üst yaş sınırı yoktur; ancak KPSS A grubu uzman yardımcılığı, müfettişlik ve kontrolörlük sınavlarında 1 Ocak itibarıyla 35 yaşını doldurmamış olmak şartı aranır."),
            ("KPSS A grubu sınavları için YDS şartı zorunlu mu?", "Birçok bakanlık ve düzenleyici kurul uzman yardımcılığı ilanında YDS'den en az C veya D düzeyi (60–70 puan) dil şartı ister; ancak bazı kurumlar dil puanını yalnızca sıralama katsayısında ek avantaj olarak kullanır."),
            ("VHKİ ve bilgisayar işletmeni kadroları için hangi sertifika gerekir?", "ÖSYM 6225 nitelik kodu kapsamında MEB onaylı bilgisayar işletmeni sertifikası veya üniversite transkriptinde bilgisayar dersi alındığını gösteren belge yeterlidir."),
            ("Kariyer meslek yazılı sınavına kaç katı aday çağrılır?", "Kurum yönetmeliklerine göre yazılı sınav yapılacaksa genellikle ilan edilen kadronun 20 katı, yalnızca sözlü sınav yapılacaksa kadronun 4 katı aday KPSS puan sıralamasına göre davet edilir."),
        ],
    },
    {
        "slug": "universite-personeli",
        "portal_cat": "universite",
        "name": "Üniversite Personel ve Hastane Alımları",
        "short_name": "Üniversite Personeli",
        "h1": "2026–2027 Devlet Üniversitesi 4/B Personel ve Akademik İlanları",
        "kicker": "YÜKSEKÖĞRETİM & HASTANE KADROLARI",
        "meta_desc": "Devlet üniversiteleri ve üniversite hastanelerinin güncel 4/B sözleşmeli personel, hemşire, büro, tekniker ve öğretim elemanı alım ilanları.",
        "intro": (
            "Türkiye genelindeki devlet üniversiteleri ve araştırma hastaneleri yıl boyunca Resmî Gazete ve SBB üzerinden hem "
            "657 DMK 4/B idari/sağlık/destek personeli hem de 2547 sayılı Kanun kapsamında öğretim görevlisi, araştırma görevlisi "
            "ve öğretim üyesi alımları gerçekleştirmektedir."
        ),
        "guidance_title": "Üniversite 4/B İlanlarına Başvururken Dikkat Edilmesi Gerekenler",
        "guidance_paragraphs": [
            "Üniversite 4/B ilanlarında başvuru süresi genellikle Resmî Gazete yayımından itibaren 15 gündür ve adayların yalnızca tek bir ilan koduna başvurmasına izin verilir. Adayların hemşirelik, laborantlık, teknikerlik veya büro pozisyonlarında istenen özel mesleki deneyim/SGK şartlarını dikkatle kontrol etmesi gerekir.",
            "Üniversite 4/B kadroları tek il ve tek yerleşke bazlı olduğundan görev yeri baştan bellidir; bu da şehir odaklı tercih yapan adaylar için büyük öngörülebilirlik sağlar.",
        ],
        "related_guides": [
            ("/rehber/universite-4b-personel-ve-akademik-kadro-basvuru-rehberi/", "Üniversite 4/B ve Akademik Başvuru Rehberi"),
            ("/rehber/2026-kpss-4b-sozlesmeli-personel-alim-sartlari/", "2026 KPSS 4/B Sözleşmeli Alım Şartları"),
        ],
        "faqs": [
            ("Üniversite 4/B personel alımlarında mülakat var mı?", "Hayır. Üniversitelerin 657 4/B sözleşmeli personel alımlarında yazılı veya sözlü sınav yapılmaz; adaylar yalnızca geçerli KPSS (B) grubu puan sırasına göre asıl ve yedek olarak belirlenir."),
            ("Üniversite hastanelerinde çalışan 4/B personel tayin isteyebilir mi?", "Üniversiteler özerk kamu tüzel kişiliğine sahip olduğu için bakanlıklar gibi geniş taşra teşkilatına sahip değildir; nakil işlemleri 3+1 kadroya geçiş sonrasında karşılıklı muvafakat yoluyla değerlendirilir."),
            ("Akademik kadrolarda ALES ve YDS barajı kaçtır?", "Öğretim görevlisi ve araştırma görevlisi ilanlarında kural olarak en az 70 ALES puanı ile (ilgili alana göre) en az 50 YDS/YÖKDİL yabancı dil puanı aranır."),
            ("Üniversite ilanları sonuçları nereden duyurulur?", "Başvuru bitimini izleyen 10–15 iş günü içinde ilgili üniversitenin resmi web sitesindeki Duyurular / Personel Daire Başkanlığı sayfasında ilan edilir ve tebligat yerine geçer."),
        ],
    },
    {
        "slug": "akademik-kadrolar",
        "portal_cat": "akademik",
        "name": "Akademik Kadro İlanları (Öğretim Üyesi & Elemanı)",
        "short_name": "Akademik Kadrolar",
        "h1": "2026–2027 Akademik Kadro İlanları (Arş. Gör., Öğr. Gör., Dr. Öğr. Üyesi)",
        "kicker": "2547 SAYILI KANUN AKADEMİK",
        "meta_desc": "Devlet ve vakıf üniversitelerinin Resmî Gazete'de yayımlanan güncel araştırma görevlisi, öğretim görevlisi, Dr. Öğr. Üyesi, Doçent ve Profesör ilanları.",
        "intro": (
            "2547 sayılı Yükseköğretim Kanunu uyarınca Resmî Gazete'de yayımlanan araştırma görevlisi, öğretim görevlisi, "
            "doktor öğretim üyesi, doçent ve profesör kadro ilanları günlük olarak derlenmektedir. Her duyurunun resmi kaynak "
            "bağlantısı, başvuru bitiş tarihi ve üniversite bilgisi doğrulanarak sunulur."
        ),
        "guidance_title": "Öğretim Elemanı Ön Değerlendirme ve Giriş Sınavı Puan Hesabı",
        "guidance_paragraphs": [
            "Araştırma görevlisi ve öğretim görevlisi alımlarında ön değerlendirmede ALES puanının %60'ı ve yabancı dil puanının %40'ı alınarak kadro sayısının 10 katı aday yazılı/sözlü giriş sınavına davet edilir.",
            "Nihai yerleştirmede ise ALES %30, lisans mezuniyet notu %30, yabancı dil %10 ve giriş sınavı %30 ağırlıkla hesaplanır; araştırma görevlisi kadrolarında 35 yaşını doldurmamış olmak ve tezli yüksek lisans/doktora öğrencisi olmak temel koşuldur.",
        ],
        "related_guides": [
            ("/rehber/universite-4b-personel-ve-akademik-kadro-basvuru-rehberi/", "Üniversite ve Akademik Kadro Rehberi"),
            ("/rehber/2026-memur-ve-sozlesmeli-personel-maas-hesaplama-rehberi/", "2026–2027 Kamu Maaş Hesaplama Rehberi"),
        ],
        "faqs": [
            ("Araştırma görevlisi ilanlarında 35 yaş sınırı nasıl hesaplanır?", "İlanın son başvuru tarihi itibarıyla 35 yaşını doldurmamış olmak gerekir; ayrıca ilgili bilim dalında tezli yüksek lisans, doktora veya sanatta yeterlik eğitimine devam ediyor olmak şarttır."),
            ("Öğretim görevlisi alımlarında meslek yüksekokulları için dil şartı var mı?", "Meslek yüksekokullarının YÖK tarafından belirlenen uzmanlık alanlarındaki öğretim görevlisi kadrolarında yabancı dil puanı muafiyeti uygulanabilir; ancak yabancı dille eğitim yapan bölümlerde en az 85 puan gerekir."),
            ("ALES puanı kaç yıl geçerlidir?", "ÖSYM tarafından yapılan ALES sınav sonuçları açıklandığı tarihten itibaren 5 yıl boyunca tüm akademik kadro ve lisansüstü başvurularında geçerlidir."),
            ("Akademik ilanlara kaç gün içinde başvuru yapılmalıdır?", "Resmî Gazete'de yayımlanan akademik kadro ilanlarında başvuru süresi yayım tarihinden itibaren en az 15 gün olarak uygulanır; evraklar şahsen veya posta yoluyla ilgili fakülte/rektörlüğe teslim edilir."),
        ],
    },
    {
        "slug": "bilisim-personeli",
        "portal_cat": "bilisim",
        "name": "Sözleşmeli Bilişim Personeli İlanları (375 KHK)",
        "short_name": "Bilişim Personeli",
        "h1": "2026–2027 Sözleşmeli Bilişim Personeli (375 KHK) ve Mühendis Alımları",
        "kicker": "375 KHK BİLİŞİM & YAZILIM",
        "meta_desc": "Bakanlıklar ve kamu kurumlarının 375 KHK kapsamındaki 2–4 kat tavan ücretli sözleşmeli bilişim personeli, yazılım, siber güvenlik ve sistem uzmanı ilanları.",
        "intro": (
            "375 sayılı KHK'nın Ek 6. maddesi kapsamında büyük ölçekli bilgi işlem birimlerine alınan sözleşmeli bilişim personeli "
            "(yazılım geliştirici, siber güvenlik uzmanı, ağ/sistem yöneticisi, veri tabanı uzmanı ve DevOps) ilanları, kamuda "
            "en yüksek maaş skalasına (2, 3 ve 4 kat brüt ücret tavanı) sahip pozisyonlardır."
        ),
        "guidance_title": "375 KHK Bilişim Alımlarında KPSS + YDS Formülü ve Deneyim Şartı",
        "guidance_paragraphs": [
            "Sözleşmeli bilişim personeli alımlarında ön eleme puanı kural olarak KPSS P3 puanının %70'i ile YDS/eşdeğeri yabancı dil puanının %30'unun toplamıyla hesaplanır. KPSS puanı olmayan adayların KPSS puanı 70, yabancı dil belgesi olmayanların dil puanı ise 0 kabul edilerek sıralamaya dâhil edilir.",
            "Adayların başvurduğu ücret katına göre 3 ile 5 yıl arasında mesleki tecrübe (SGK hizmet dökümü ve çalışma belgesiyle belgelenmiş) ile en az iki güncel programlama dilini bildiklerini belgelemeleri zorunludur.",
        ],
        "related_guides": [
            ("/rehber/375-khk-sozlesmeli-bilisim-personeli-alim-ve-sinav-rehberi/", "375 KHK Sözleşmeli Bilişim Rehberi"),
            ("/rehber/kariyer-kapisi-basvuru-rehberi-adim-adim/", "Kariyer Kapısı Başvuru Rehberi"),
        ],
        "faqs": [
            ("KPSS puanı olmadan 375 KHK bilişim personeli ilanına başvurulabilir mi?", "Evet. Yönetmelik gereği KPSS P3 puanı bulunmayan adayların puanı 70 olarak hesaplanır; ancak yüksek KPSS + YDS kombinasyonuna sahip adaylar sözlü/uygulamalı sınav listesinde öne geçer."),
            ("375 KHK bilişim personeli maaşları nasıl belirlenir?", "Bilişim personeli ücret tavanı, 657 4/B sözleşmeli personel tavan ücretinin deneyim ve pozisyona göre 2 katı, 3 katı veya 4 katı olarak belirlenir."),
            ("Hangi bölüm mezunları 375 KHK bilişim kadrolarına başvurabilir?", "Bilgisayar, yazılım, elektrik-elektronik ve endüstri mühendisliği mezunları tüm katlara; diğer mühendislik ve fen-edebiyat fakültelerinin ilgili bölümleri genellikle 2 kat ücret tavanına kadar olan pozisyonlara başvurabilir."),
            ("Programlama dili bilgisi nasıl belgelenir?", "Üniversite transkriptinde ilgili derslerin görünmesi, resmi eğitim/kurs sertifikaları veya önceki iş yerlerinden alınan onaylı görev tanımı belgeleri geçerli kabul edilir."),
        ],
    },
    {
        "slug": "surekli-isci-alimlari",
        "portal_cat": "isci",
        "name": "İŞKUR Kamu Sürekli İşçi Alımları (4/D)",
        "short_name": "Sürekli İşçi (İŞKUR)",
        "h1": "2026–2027 İŞKUR Kamu Sürekli İşçi (4/D) Alım İlanları",
        "kicker": "İŞKUR 4/D SÜREKLİ İŞÇİ",
        "meta_desc": "Sağlık Bakanlığı, TCDD, OGM ve kamu kurumlarının İŞKUR üzerinden yayımladığı güncel 4/D sürekli işçi alımları, kura tarihleri ve başvuru şartları.",
        "intro": (
            "Kamu kurum ve kuruluşlarının 4857 sayılı İş Kanunu kapsamında istihdam ettiği 4/D sürekli işçi kadroları (temizlik, "
            "klinik destek, koruma-güvenlik, bakım-onarım, şoför, operatör, teknisyen) ağırlıklı olarak İŞKUR üzerinden ilan edilir. "
            "Bu ilanların büyük çoğunluğunda KPSS puanı aranmaz ve yerleştirme noter kurasıyla yapılır."
        ),
        "guidance_title": "İŞKUR Kamu İşçi Alımı Başvuru ve Kura Kuralları",
        "guidance_paragraphs": [
            "İŞKUR kamu işçi ilanları genellikle 5 günlük kısa başvuru süresine sahiptir. Adaylar esube.iskur.gov.tr, ALO 170 veya e-Devlet üzerinden ikamet ettikleri ildeki tek bir meslek koluna başvuru yapabilirler.",
            "Sürekli işçi kadroları 4857 sayılı İş Kanunu'na tabi olduğundan toplu iş sözleşmesi hakları, yılda 52 günlük ilave tediye (ikramiye) ve kıdem tazminatı gibi önemli mali haklar içerir.",
        ],
        "related_guides": [
            ("/rehber/kpss-sartsiz-kamu-personeli-ve-isci-alimi-nasil-yapilir/", "KPSS Şartsız Kamu ve İşçi Alımı Rehberi"),
            ("/rehber/guvenlik-sorusturmasi-ve-arsiv-arastirmasi-rehberi/", "Güvenlik Soruşturması ve Arşiv Araştırması"),
        ],
        "faqs": [
            ("İŞKUR kamu sürekli işçi alımlarında KPSS şartı var mı?", "İlkokul, ortaokul ve lise düzeyindeki sürekli işçi alımlarının çok büyük çoğunluğunda KPSS şartı aranmaz; ön lisans ve lisans düzeyi bazı teknik işçi alımlarında KPSS 60 barajı istenebilir."),
            ("Aynı kurumun birden fazla işçi kadrosuna başvurulabilir mi?", "Hayır. İŞKUR kamu işçi alımlarında aday aynı kurumun ilanında yalnızca bir il ve bir meslek koluna başvuru yapabilir."),
            ("4/D sürekli işçiler yılda kaç kez ikramiye (tediye) alır?", "6772 sayılı Kanun uyarınca kamu sürekli işçilerine yılda toplam 52 günlük ücret tutarında ilave tediye (genellikle 4 taksitte) ve varsa kurum toplu iş sözleşmesi ikramiyesi ödenir."),
            ("Kura çekimi sonrası evrak teslim süresi ne kadardır?", "Noter kurasıyla asıl olarak belirlenen adaylara genellikle 5 ile 10 iş günü arasında belge teslim süresi tanınır; süresi içinde belge sunmayanların yerine yedek adaylar çağrılır."),
        ],
    },
]

# Mezuniyet Düzeyi Hub Tanımları (/mezuniyet/<slug>/)
EDUCATION_HUB_SPECS: List[Dict[str, Any]] = [
    {
        "slug": "lise-mezunu-memur-alimlari",
        "edu_key": "lise",
        "name": "Lise Mezunu Memur ve Personel Alımları",
        "short_name": "Lise (Ortaöğretim)",
        "h1": "2026–2027 Lise Mezunu Memur, Sözleşmeli ve Kamu İlanları",
        "kicker": "ORTAÖĞRETİM (KPSS P94 & İŞKUR)",
        "meta_desc": "Lise (ortaöğretim) mezunlarının başvurabileceği güncel KPSS P94 memur, 4/B destek personeli, zabıta, itfaiye ve KPSS'siz sürekli işçi alım ilanları.",
        "intro": (
            "Ortaöğretim (lise ve dengi meslek lisesi) mezunları; merkezi atamalarda 2001 nitelik kodu, 4/B sözleşmeli "
            "destek personeli, koruma ve güvenlik görevlisi, zabıta, itfaiye eri, teknisyen ile İŞKUR 4/D sürekli işçi kadrolarına "
            "başvuru yapabilir. Bu sayfada yalnızca lise mezunlarına açık güncel ve doğrulanmış kamu ilanları listelenir."
        ),
        "guidance_title": "Lise Mezunları İçin KPSS P94, 2001 Kodu ve Başvuru Stratejisi",
        "guidance_paragraphs": [
            "KPSS Ortaöğretim oturumundan elde edilen P94 puanı iki yıl geçerlidir. 2001 nitelik kodu herhangi bir ortaöğretim kurumundan mezun olmayı ifade ederken, meslek liselerinin elektrik, motor, makine, bilgisayar veya sağlık dallarından mezun adaylar özel branş kodlarıyla daha düşük taban puanlarla yerleşme avantajı yakalar.",
            "Sürücü belgesi (B veya C sınıfı), özel güvenlik kimlik kartı (silahlı/silahsız) ve MEB onaylı hijyen veya bilgisayar sertifikaları; lise düzeyi 4/B ve belediye alımlarında rakiplerin önüne geçmeyi sağlayan en kritik belgelerdir. Başvuru öncesi tüm belgelerin e-Devlet barkodlu hâliyle hazır tutulması önerilir.",
        ],
        "related_guides": [
            ("/rehber/kpss-puan-turleri-p3-p93-p94-hangi-kadrolar/", "KPSS P94 ve Puan Türleri Rehberi"),
            ("/rehber/kpss-sartsiz-kamu-personeli-ve-isci-alimi-nasil-yapilir/", "KPSS Şartsız Kamu ve İşçi Alımları"),
        ],
        "faqs": [
            ("Lise mezunu olarak KPSS olmadan kamu işine girilebilir mi?", "Evet. İŞKUR üzerinden yayımlanan 4/D sürekli işçi alımlarının (temizlik, güvenlik, bakım-onarım, şoför, klinik destek) büyük çoğunluğunda KPSS şartı aranmaz ve yerleştirme noter kurasıyla yapılır."),
            ("Lise düzeyi KPSS P94 puanıyla hangi kadrolar tercih edilir?", "KPSS P94 puanıyla destek personeli (şoför, aşçı, kaloriferci, temizlik), hizmetli, teknisyen, zabıta memuru, itfaiye eri ve koruma-güvenlik görevlisi kadrolarına başvurulabilir."),
            ("2001 nitelik kodu ne anlama gelir?", "ÖSYM tercih kılavuzlarında 2001 kodu, bölüm ayrımı olmaksızın herhangi bir lise veya dengi ortaöğretim kurumundan mezun olmuş adayların o kadroyu tercih edebileceğini gösterir."),
            ("Ön lisans veya lisans okuyan öğrenciler lise düzeyi ilanlara başvurabilir mi?", "Ön lisans veya lisans programında hâlen öğrenci olan adaylar lise mezuniyeti üzerinden KPSS Ortaöğretim'e girip başvurabilir; ancak bir üst öğrenimden mezun olunduktan sonra alt düzey KPSS puanı kullanılamaz."),
        ],
    },
    {
        "slug": "onlisans-memur-alimlari",
        "edu_key": "onlisans",
        "name": "Önlisans Memur ve Tekniker Alımları",
        "short_name": "Önlisans (MYO)",
        "h1": "2026–2027 Önlisans Mezunu Memur, Tekniker ve 4/B İlanları",
        "kicker": "ÖN LİSANS (KPSS P93 & 3001)",
        "meta_desc": "2 yıllık ön lisans (MYO) mezunları için güncel KPSS P93 memur, büro personeli, tekniker, sağlık teknikeri ve 4/B sözleşmeli kamu alım ilanları.",
        "intro": (
            "İki yıllık meslek yüksekokulu (MYO) mezunları için KPSS P93 puanıyla yapılan büro personeli, tekniker, sağlık teknikeri, "
            "koruma ve güvenlik görevlisi, zabıta, itfaiye ve merkezi yerleştirme kadroları her yıl yüksek kontenjanlarla açılmaktadır. "
            "Bu sayfadaki tüm ilanlar Resmî Gazete, SBB ve Kariyer Kapısı kaynaklarından günlük güncellenir."
        ),
        "guidance_title": "Ön Lisans Mezunlarında KPSS P93 ve 3001 Nitelik Kodu Avantajı",
        "guidance_paragraphs": [
            "3001 nitelik kodu herhangi bir ön lisans programından mezun olan tüm adaylara açık genel kadroları kapsar. Bunun yanında Bilgisayar Programcılığı, Büro Yönetimi, Adalet, Muhasebe, Tıbbi Dokümantasyon, İlk ve Acil Yardım (Paramedik), Elektrik ve Makine gibi bölümler doğrudan kendi özel nitelik kodlarıyla çok daha rekabetçi puan bantlarında atanabilmektedir.",
            "Özellikle üniversite hastaneleri ile bakanlıkların 4/B sözleşmeli alımları çoğunlukla mülakatsız olarak KPSS P93 puan üstünlüğüne göre sonuçlandırılır. Aynı dönemde birden fazla kurumun ilanına başvurmak mümkün olduğundan başvuru takvimini yakından takip etmek büyük avantaj sağlar.",
        ],
        "related_guides": [
            ("/rehber/osym-merkezi-atama-tercih-stratejisi-ve-nitelik-kodlari/", "ÖSYM Nitelik Kodları ve Tercih Stratejisi"),
            ("/rehber/2026-kpss-4b-sozlesmeli-personel-alim-sartlari/", "2026 KPSS 4/B Sözleşmeli Alım Şartları"),
        ],
        "faqs": [
            ("Ön lisans mezunları hangi KPSS puan türünü kullanır?", "İki yıllık MYO mezunları çift yıllarda yapılan KPSS Ön Lisans oturumundan alınan ve iki yıl geçerli olan KPSS P93 puanıyla merkezi ve açıktan alımlara başvurur."),
            ("3001 kodu ile hangi kadrolara atanılabilir?", "3001 nitelik kodu herhangi bir ön lisans bölümünden mezun olmayı şart koşar; genellikle memur, VHKİ, büro personeli ve destek/güvenlik kadrolarında kullanılır."),
            ("Ön lisans mezunu 4/B sözleşmeli alımlarında mülakat var mı?", "Bakanlıkların ve devlet üniversitelerinin 4/B ön lisans büro, tekniker ve sağlık teknikeri alımlarının büyük çoğunluğunda mülakat yapılmaz; yerleştirme doğrudan KPSS P93 puan sıralamasıyla yapılır."),
            ("Ön lisans mezunları memuriyet sonrası lisansa tamamlarsa maaşı artar mı?", "Evet. Açıköğretim veya örgün lisans tamamlayıp mezuniyet belgesini kuruma ibraz eden personel, intibak işlemi sonrasında derece/kademe ve ek gösterge artışı hakkı kazanır."),
        ],
    },
    {
        "slug": "lisans-memur-alimlari",
        "edu_key": "lisans",
        "name": "Lisans Memur, Uzman ve 4/B Alımları",
        "short_name": "Lisans (4 Yıllık)",
        "h1": "2026–2027 Lisans Mezunu Memur, Mühendis ve Uzman Alım İlanları",
        "kicker": "LİSANS (KPSS P3, A GRUBU & AKADEMİK)",
        "meta_desc": "4 yıllık lisans mezunları için güncel KPSS P3 memur, mühendis, uzman yardımcısı, müfettiş, 4/B sözleşmeli, 375 bilişim ve akademik kadro ilanları.",
        "intro": (
            "Dört yıllık fakülte mezunları; KPSS B Grubu (P3) düz memur, VHKİ, mühendis, mimar, avukat ve 4/B sözleşmeli pozisyonların yanı sıra "
            "KPSS-A grubu uzman yardımcılığı, müfettiş yardımcılığı, 375 KHK bilişim personeli ve üniversite akademik kadrolarına "
            "başvurabilmektedir. Güncel açık lisans ilanlarının tamamı aşağıda bir arada sunulmaktadır."
        ),
        "guidance_title": "Lisans Mezunları İçin B Grubu (P3), A Grubu Kariyer Meslek ve 4001 Rehberi",
        "guidance_paragraphs": [
            "Lisans adayları merkezi yerleştirmelerde herhangi bir lisans bölümünü kabul eden 4001 kodunun yanı sıra mühendislik, hukuk, İİBF ve sağlık branşlarına özel kodlarla geniş bir yelpazeye sahiptir. Merkezi 4/A ve 399 KİT atamalarında mülakat uygulanmazken, bakanlıkların A Grubu kariyer meslek sınavlarında yazılı ve sözlü aşama birlikte değerlendirilir.",
            "Yabancı dil (YDS / e-YDS) puanı; özellikle 399 KİT mühendisliği, uzman yardımcılığı, müfettişlik, akademik kadrolar ve sözleşmeli bilişim personeli ilanlarında hem başvuru ön şartı hem de aylık yabancı dil tazminatı bakımından önemli fark yaratır.",
        ],
        "related_guides": [
            ("/rehber/375-khk-sozlesmeli-bilisim-personeli-alim-ve-sinav-rehberi/", "375 KHK Bilişim Personeli Alım Rehberi"),
            ("/rehber/kit-399-khk-sozlesmeli-personel-maas-ve-atama-rehberi/", "399 KİT Sözleşmeli Personel ve Maaş Rehberi"),
        ],
        "faqs": [
            ("Lisans KPSS P3 puanı hangi alımlarda geçerlidir?", "KPSS P3 puanı 2 yıl boyunca ÖSYM merkezi yerleştirmelerinde (4/A memur ve 399 KİT), bakanlık ve üniversitelerin 4/B sözleşmeli alımlarında, belediye kadrolarında ve birçok kurumsal bilişim/uzman ilanında geçerlidir."),
            ("4001 nitelik kodu nedir?", "4001 nitelik kodu, herhangi bir 4 yıllık lisans programından mezun olmuş tüm adayların tercih edebileceği genel memuriyet ve VHKİ kadrolarını ifade eder."),
            ("KPSS-A grubu uzman yardımcılığı için yaş sınırı kaçtır?", "Çoğu bakanlık ve düzenleyici kurulun kariyer meslek sınavında, yarışma sınavının yapıldığı yılın Ocak ayının 1'i itibarıyla 35 yaşını doldurmamış olma şartı aranır."),
            ("Mühendis ve uzman alımlarında YDS şartı zorunlu mu?", "Bakanlık uzman yardımcılığı, 375 KHK bilişim personeli ve birçok KİT mühendisliği ilanında genellikle son 5 yıl içinde alınmış en az 60–70 YDS/YÖKDİL puanı veya eşdeğer uluslararası belge talep edilir."),
        ],
    },
    {
        "slug": "ilkokul-ortaokul-kamu-ilanlari",
        "edu_key": "ilkokul",
        "name": "İlkokul ve Ortaokul Mezunu Kamu İşçi Alımları",
        "short_name": "İlkokul / Ortaokul",
        "h1": "2026–2027 İlkokul ve Ortaokul Mezunu Kamu İşçi Alım İlanları",
        "kicker": "İLKÖĞRETİM & İŞKUR 4/D İŞÇİ",
        "meta_desc": "İlkokul ve ortaokul mezunlarının KPSS şartsız başvurabileceği güncel İŞKUR 4/D sürekli işçi, temizlik, bakım, güvenlik ve şoför alım ilanları.",
        "intro": (
            "İlkokul ve ortaokul (ilköğretim) mezunları için kamudaki en yaygın istihdam kanalı, İŞKUR üzerinden yayımlanan 4857 sayılı "
            "İş Kanunu kapsamındaki 4/D sürekli işçi kadrolarıdır. Temizlik görevlisi, bakım-onarım, beden işçisi, aşçı yardımcısı ve "
            "şoför pozisyonlarında ağırlıklı olarak KPSS aranmadan noter kurasıyla alım yapılır."
        ),
        "guidance_title": "İlköğretim Düzeyi İŞKUR Kamu İşçi Alımlarında Kura ve Belge Süreci",
        "guidance_paragraphs": [
            "İlkokul veya ortaokul mezunu adayların esube.iskur.gov.tr üzerindeki iş arayan kaydının aktif ve adres/eğitim bilgilerinin güncel olması gerekir. Başvurular genellikle 5 gün sürer ve il düzeyinde yayımlanan ilanlarda ilgili ilde ikamet şartı aranır.",
            "Noter kurası sonucunda açık iş sayısının 4 katı kadar asıl ve 4 katı kadar yedek aday belirlenir. Bazı kadrolarda mesleki yeterlilik belgesi, hijyen sertifikası, SRC veya belirli sınıf sürücü belgesi istenebileceğinden ilan özel şartlarının dikkatle okunması önemlidir.",
        ],
        "related_guides": [
            ("/rehber/kpss-sartsiz-kamu-personeli-ve-isci-alimi-nasil-yapilir/", "KPSS Şartsız Kamu ve İşçi Alım Rehberi"),
            ("/rehber/e-devlet-kamu-ilan-basvuru-belgeleri-kontrol-listesi/", "e-Devlet Başvuru Belgeleri Listesi"),
        ],
        "faqs": [
            ("İlkokul mezunları kamuda kadrolu işçi olabilir mi?", "Evet. Bakanlıkların, hastanelerin, üniversitelerin ve belediyelerin İŞKUR üzerinden açtığı birçok 4/D sürekli (kadrolu) işçi ilanında en az ilköğretim/ilkokul mezunu olmak yeterlidir."),
            ("İlkokul ve ortaokul işçi alımlarında KPSS istenir mi?", "Hayır. İlköğretim düzeyindeki sürekli işçi alımlarında KPSS yapılmadığı için puan şartı aranmaz; yerleştirme noter huzurunda çekilen kura ile gerçekleştirilir."),
            ("Sürekli işçi maaşları ve ilave tediye hakları nelerdir?", "4/D sürekli işçiler toplu iş sözleşmesi kapsamında ücret, yemek/yol yardımı, sosyal haklar ve 6772 sayılı Kanun uyarınca yılda 52 günlük ilave tediye (ikramiye) alır."),
            ("İŞKUR başvuru sürecinde yaş sınırı uygulanıyor mu?", "Başvuruda en az 18 yaşını doldurmuş olmak temel şarttır; üst yaş sınırı çoğunlukla 35–40 yaş bandında belirlenir ve her ilanın kendi kılavuzunda açıkça belirtilir."),
        ],
    },
]


def _build_breadcrumb_ld(items: List[Tuple[str, str]]) -> Dict[str, Any]:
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


def _hub_title(prefix: str, suffix: str = " — Kamu Personel Rehberi", short_suffix: str = " | KPR", max_len: int = 66) -> str:
    full = f"{prefix}{suffix}"
    if len(full) <= max_len:
        return full
    compact = f"{prefix}{short_suffix}"
    if len(compact) <= max_len:
        return compact
    trimmed = prefix[: max_len - len(short_suffix) - 1].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return f"{trimmed}…{short_suffix}"


def _render_hub_job_row(job: Dict[str, Any], job_slug_map: Dict[int, str], today_iso: str) -> str:
    jid = int(job.get("id") or 0)
    slug = job_slug_map.get(jid)
    if slug:
        href = slug if str(slug).startswith("/") else f"/ilan/{slug}/"
    else:
        href = job.get("source_url") or "/#tum-ilanlar"
    ext_attr = "" if slug else ' target="_blank" rel="noopener noreferrer"'
    inst = str(job.get("institution") or "Kamu Kurumu")
    title = str(job.get("title") or job.get("position") or "Kamu Personel Alımı")
    quota = str(job.get("quota_display") or "Kılavuzda")
    end_str = str(job.get("end_date_str") or job.get("application_dates") or "Resmi Kılavuzda")
    kpss_free = bool(job.get("inferred_is_kpss_free"))
    raw_kpss_lbl = str(job.get("kpss_requirement") or "").strip()
    if kpss_free:
        kpss_lbl = "KPSS Şartsız"
    elif raw_kpss_lbl and "Belirtilmiştir" not in raw_kpss_lbl:
        kpss_lbl = raw_kpss_lbl[:36]
    else:
        kpss_lbl = "Resmi Kılavuzda"
    city_str = str(job.get("city") or "Türkiye Geneli")[:42]
    is_urgent = False
    is_upcoming = bool(job.get("is_upcoming") or job.get("status") == "YAKINDA BAŞLIYOR")
    end_iso = str(job.get("application_end_date") or "")[:10]
    if end_iso and today_iso and end_iso >= today_iso:
        try:
            diff_d = (datetime.strptime(end_iso, "%Y-%m-%d").date() - datetime.strptime(today_iso, "%Y-%m-%d").date()).days
            is_urgent = (not is_upcoming) and diff_d <= 3
        except Exception:
            pass
    if is_upcoming:
        date_pill_html = f'<span class="hub-pill">Başlangıç: <strong>{_esc(job.get("start_date_str") or "Yakında")}</strong></span>'
    elif end_iso and "kılavuz" not in end_str.lower():
        date_pill_html = f'<span class="hub-pill">Son Başvuru: <strong>{_esc(end_str)}</strong></span>'
    else:
        date_pill_html = '<span class="hub-pill">Başvuru Takvimi: <strong>Resmi Kılavuzda</strong></span>'
    urg_badge = '<span class="hub-pill hub-pill-urgent">Son Günler</span>' if is_urgent else ('<span class="hub-pill">Yakında Başlıyor</span>' if is_upcoming else "")
    cta_txt = "Kadro &amp; Detay →" if slug else "Resmi İlan ↗"

    return (
        f'<article class="hub-job-card">'
        f'<div class="hub-job-body">'
        f'<div class="hub-job-inst">{_esc(inst)}</div>'
        f'<h3 class="hub-job-title">'
        f'<a href="{_esc(href)}"{ext_attr}>{_esc(title)}</a></h3>'
        f'<div class="hub-meta-row">'
        f'<span class="hub-pill">Kontenjan: <strong>{_esc(quota)}</strong></span>'
        f'{date_pill_html}'
        f'<span class="hub-pill">{_esc(kpss_lbl)}</span>'
        f'<span class="hub-pill">{_esc(city_str)}</span>'
        f'{urg_badge}'
        f'</div>'
        f'</div>'
        f'<div><a href="{_esc(href)}"{ext_attr} class="btn-editorial-primary hub-cta-compact">{cta_txt}</a></div>'
        f'</article>'
    )


# =============================================================================
# 1. 2027 MEMUR MAAŞ VE ZAM HESAPLAMA ARACI (/araclar/memur-maas-hesaplama/)
# =============================================================================
def build_salary_calculator_page(
    website_dir: Path,
    render_page_shell: Callable[..., str],
    write_html: Callable[[Path, str, str], None],
    today: Optional[str] = None,
) -> Tuple[str, str, str]:
    today = today or datetime.now().strftime("%Y-%m-%d")

    salary_faqs = [
        (
            "Ocak 2027 memur maaş zammı nasıl hesaplanır?",
            "Kamu Görevlileri Hakem Kurulu'nun 2025/1 sayılı kararına göre Ocak 2027 memur zammı, %5 toplu sözleşme zammı ile Temmuz–Aralık 2026 altı aylık TÜİK enflasyonunun %7'yi aşan kısmının (enflasyon farkı) bileşik çarpımıyla hesaplanır: ((1 + 6 Aylık Enflasyon) / 1,07) × 1,05 − 1.",
        ),
        (
            "Temmuz–Aralık 2026 dönemindeki resmi memur maaş katsayıları nelerdir?",
            "T.C. Hazine ve Maliye Bakanlığı'nın 3 Temmuz 2026 tarihli Mali ve Sosyal Haklar Genelgesi'ne göre 1.7.2026–31.12.2026 döneminde aylık katsayısı 1,575512, taban aylık katsayısı 25,794915, yan ödeme katsayısı 0,499649 ve yıllık kıdem tazminatı tavanı 73.729,87 TL olarak uygulanmaktadır.",
        ),
        (
            "Memur aile (eş) ve çocuk yardımı 2026–2027 döneminde ne kadar?",
            "Çalışmayan eş için aile yardımı 2.273 gösterge × aylık katsayısı (Temmuz–Aralık 2026'da 3.581,14 TL) olarak ödenir. Çocuk yardımı ise 0–6 yaş arası her çocuk için 500 gösterge (787,76 TL), 6 yaş üstü her çocuk için 250 gösterge (393,88 TL) üzerinden vergiden istisna şekilde maaşa eklenir.",
        ),
        (
            "4/B sözleşmeli personel ile 4/A kadrolu memur maaşı arasındaki temel fark nedir?",
            "4/B sözleşmeli personelin brüt sözleşme ücreti kurum ve unvana göre belirlenir ve SGK işçi primi (%14 + %1) ile gelir/damga vergisi (asgari ücret istisnası sonrası) kesilerek net ödenir. 4/A memurlarda ise derece-kademe, ek gösterge ve özel hizmet tazminatı maaşı belirler; her iki statüye de Ocak ve Temmuz dönemlerinde aynı oranda memur katsayı artışı yansıtılır.",
        ),
        (
            "YDS yabancı dil tazminatı memur maaşını ne kadar artırır?",
            "375 sayılı KHK uyarınca YDS/YÖKDİL sonucuna göre yabancı dil bilgisinden kurumunda yararlanılan memurlara A düzeyi (90–100) için 1.200 gösterge, B düzeyi (80–89) için 600 gösterge ve C düzeyi (70–79) için 300 gösterge × aylık katsayısı tutarında aylık yabancı dil tazminatı ödenir.",
        ),
    ]
    faq_html = "\n".join(
        f'<details class="faq-item"><summary>{_esc(q)}</summary><div class="faq-answer">{_esc(a)}</div></details>'
        for q, a in salary_faqs
    )

    body_html = f"""
    <nav class="breadcrumb-nav" aria-label="Konum">
      <a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span>
      <a href="/araclar/kpss-puan-hesaplama/">Araçlar</a><span class="breadcrumb-sep">/</span>
      <span>2027 Memur Maaş Hesaplama</span>
    </nav>

    <section class="page-hero-card apple-glass">
      <span class="page-kicker">RESMİ HMB KATSAYILARI &amp; OCAK 2027 SENARYOLARI</span>
      <h1 class="page-h1">2027 Memur Maaş ve Zam Hesaplama Robotu</h1>
      <p class="page-lead">Hazine ve Maliye Bakanlığı’nın 1.7.2026–31.12.2026 resmi katsayıları (aylık katsayısı <strong>1,575512</strong>) ve Kamu Görevlileri Hakem Kurulu 2027 toplu sözleşme formülüyle kadro/unvan bazlı net memur maaşınızı, eş-çocuk yardımınızı, YDS tazminatınızı ve Ocak 2027 zamlı maaşınızı saniyeler içinde hesaplayın.</p>
    </section>

    <section class="article-body-card apple-glass" style="margin-bottom:28px;">
      <div class="calc-grid">
        <div>
          <h2 style="font-family:var(--font-editorial);font-size:1.3rem;margin:0 0 16px;">Kadro, Dönem ve Aile Bilgileriniz</h2>

          <div style="margin-bottom:14px;">
            <label for="sal-period" style="display:block;font-size:0.85rem;font-weight:600;margin-bottom:6px;">Hesaplama Dönemi / Ocak 2027 Zam Senaryosu</label>
            <select id="sal-period" class="calc-input">
              <option value="2027_tcmb" selected>Ocak 2027 — TCMB Beklenti Senaryosu (%8,34 Tahmini Zam)</option>
              <option value="2027_5ay">Ocak 2027 — 5 Aylık Kesinleşen TÜİK Verisi (%7,44 Taban Zam)</option>
              <option value="2026_h2">Temmuz – Aralık 2026 (Resmi HMB Genelgesi — Mevcut)</option>
              <option value="custom">Özel Zam Oranı Gir (%)</option>
            </select>
          </div>

          <div id="sal-custom-wrap" style="margin-bottom:14px;display:none;">
            <label for="sal-custom-rate" style="display:block;font-size:0.85rem;font-weight:600;margin-bottom:6px;">Özel Ocak 2027 Artış Oranı (%)</label>
            <input type="number" id="sal-custom-rate" class="calc-input" min="0" max="60" step="0.01" value="8.50">
          </div>

          <div style="margin-bottom:14px;">
            <label for="sal-title" style="display:block;font-size:0.85rem;font-weight:600;margin-bottom:6px;">Unvan / Kadro Grubu (Derece/Kademe)</label>
            <select id="sal-title" class="calc-input">
              <option value="memur_9_1">Memur / VHKİ — Lisans (9/1 — Yeni Başlayan)</option>
              <option value="memur_1_4">Memur / VHKİ — Kıdemli (1/4)</option>
              <option value="sozlesmeli_4b">4/B Sözleşmeli Büro / Destek Personeli (Başlangıç)</option>
              <option value="ogretmen_9_1">Öğretmen (9/1 — Yeni Başlayan)</option>
              <option value="uzman_ogretmen_1_4">Uzman Öğretmen (1/4)</option>
              <option value="polis_8_1">Polis Memuru (8/1)</option>
              <option value="hemsire_5_1">Hemşire — Lisans (5/1)</option>
              <option value="muhendis_1_4">Mühendis / Mimar (1/4)</option>
              <option value="sube_muduru_1_1">Şube Müdürü (1/1 — HMB Resmi Referans)</option>
              <option value="avukat_1_4">Avukat (1/4)</option>
              <option value="uzman_doktor_1_4">Uzman Doktor (1/4 — Sabit Maaş)</option>
              <option value="ars_gor_7_1">Araştırma Görevlisi (7/1)</option>
              <option value="zabita_9_1">Belediye Zabıta / İtfaiye Eri (9/1)</option>
            </select>
          </div>

          <div class="calc-row-2">
            <div>
              <label for="sal-service" style="display:block;font-size:0.84rem;font-weight:600;margin-bottom:5px;">Hizmet Yılı (Kıdem)</label>
              <input type="number" id="sal-service" class="calc-input" min="0" max="35" value="2">
            </div>
            <div>
              <label for="sal-tax" style="display:block;font-size:0.84rem;font-weight:600;margin-bottom:5px;">Gelir Vergisi Dilimi</label>
              <select id="sal-tax" class="calc-input">
                <option value="15" selected>%15 (Ocak – İlk Dilim)</option>
                <option value="20">%20 (İkinci Dilim)</option>
                <option value="27">%27 (Üçüncü Dilim)</option>
              </select>
            </div>
          </div>

          <div class="calc-row-2">
            <div>
              <label for="sal-spouse" style="display:block;font-size:0.84rem;font-weight:600;margin-bottom:5px;">Medeni Durum / Eş Yardımı</label>
              <select id="sal-spouse" class="calc-input">
                <option value="none" selected>Bekar veya Eşi Çalışıyor</option>
                <option value="nonworking">Evli — Eşi Çalışmıyor (+Aile Yardımı)</option>
              </select>
            </div>
            <div>
              <label for="sal-yds" style="display:block;font-size:0.84rem;font-weight:600;margin-bottom:5px;">YDS / YÖKDİL Tazminatı</label>
              <select id="sal-yds" class="calc-input">
                <option value="none" selected>Yok</option>
                <option value="c">C Düzeyi (70–79)</option>
                <option value="b">B Düzeyi (80–89)</option>
                <option value="a">A Düzeyi (90–100)</option>
              </select>
            </div>
          </div>

          <div class="calc-row-3">
            <div>
              <label for="sal-child-u6" style="display:block;font-size:0.82rem;font-weight:600;margin-bottom:5px;">0–6 Yaş Çocuk</label>
              <input type="number" id="sal-child-u6" class="calc-input" min="0" max="8" value="0">
            </div>
            <div>
              <label for="sal-child-o6" style="display:block;font-size:0.82rem;font-weight:600;margin-bottom:5px;">6+ Yaş Çocuk</label>
              <input type="number" id="sal-child-o6" class="calc-input" min="0" max="8" value="0">
            </div>
            <div>
              <label for="sal-union" style="display:block;font-size:0.82rem;font-weight:600;margin-bottom:5px;">Sendika Üyeliği</label>
              <select id="sal-union" class="calc-input">
                <option value="yes" selected>Evet (+İkramiye)</option>
                <option value="no">Hayır</option>
              </select>
            </div>
          </div>

          <div style="border-top:1px solid var(--border-color);padding-top:14px;margin-top:12px;">
            <label for="sal-own-net" style="display:block;font-size:0.84rem;font-weight:700;margin-bottom:6px;">Hızlı Kişisel Zam Hesabı (Opsiyonel — Mevcut Net Maaşınız TL)</label>
            <input type="number" id="sal-own-net" class="calc-input" min="0" max="500000" step="100" placeholder="Örn: 72500 (Boş bırakılırsa yukarıdaki kadro baz alınır)">
          </div>
        </div>

        <div class="calc-result-box" style="display:flex;flex-direction:column;justify-content:space-between;">
          <div>
            <div style="font-size:0.78rem;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:var(--text-secondary);" id="sal-out-label">OCAK 2027 TAHMİNİ NET MAAŞ</div>
            <div class="calc-score-big" id="sal-net-out">75.940 TL</div>
            <div style="font-size:0.88rem;color:var(--text-secondary);margin-bottom:14px;line-height:1.6;">
              Temmuz–Aralık 2026 Baz: <strong id="sal-base-out">70.095 TL</strong><br>
              Dönem Artışı: <strong id="sal-diff-out" style="color:var(--brand-link);">+5.845 TL (%8,34)</strong>
            </div>

            <div style="background:var(--bg-surface);border:1px solid var(--border-color);border-radius:12px;padding:12px 14px;font-size:0.84rem;line-height:1.75;text-align:left;margin-bottom:14px;">
              <div style="display:flex;justify-content:space-between;"><span>Aylık Katsayısı:</span><strong id="sal-coeff-out">1,706910</strong></div>
              <div style="display:flex;justify-content:space-between;"><span>Eş + Çocuk Yardımı:</span><strong id="sal-family-out">0 TL</strong></div>
              <div style="display:flex;justify-content:space-between;"><span>YDS + Sendika Katkısı:</span><strong id="sal-extra-out">1.207 TL</strong></div>
              <div style="display:flex;justify-content:space-between;"><span>Kıdem Tazminatı Tavanı:</span><strong id="sal-sev-out">79.879 TL</strong></div>
            </div>
          </div>

          <div>
            <p style="font-size:0.77rem;color:var(--text-secondary);margin:0 0 12px;line-height:1.5;" id="sal-note-out">
              Not: Ocak 2027 kesin katsayıları TÜİK Aralık 2026 enflasyonu ve HMB Ocak 2027 genelgesi yayımlandığında netleşir. Hesaplama döner sermaye/ek ders hariç net referans maaşı gösterir.
            </p>
            <a href="/ilanlar/" class="btn-editorial-primary" style="width:100%;justify-content:center;">Açık Kamu İlanlarını İncele →</a>
          </div>
        </div>
      </div>
    </section>

    <article class="article-body-card apple-glass prose">
      <h2>2026 İkinci Dönem Resmi Katsayıları ve Ocak 2027 Zam Formülü</h2>
      <p>Türkiye’de 657 sayılı Devlet Memurları Kanunu, 926 sayılı TSK Personel Kanunu, 2914 sayılı Yükseköğretim Personel Kanunu ve 4/B sözleşmeli personel mevzuatına tabi kamu görevlilerinin maaşları yılda iki kez (Ocak ve Temmuz aylarında) <strong>T.C. Hazine ve Maliye Bakanlığı Mali ve Sosyal Haklar Genelgesi</strong> ile güncellenir. Kamu Görevlileri Hakem Kurulu’nun 26 Ağustos 2025 tarihli ve 2025/1 sayılı kararı (Resmî Gazete 27.08.2025, Sayı 32999) uyarınca 2026 ikinci yarısı için %7, 2027 ilk yarısı için ise %5 toplu sözleşme zammı kararlaştırılmıştır.</p>
      <p>TÜİK tarafından açıklanan Temmuz–Kasım 2026 beş aylık kümülatif enflasyonu <strong>%9,49</strong> düzeyine ulaştığı için Temmuz 2026’daki %7 toplu sözleşme eşiği aşılmış ve <strong>%2,32 enflasyon farkı</strong> şimdiden kesinleşmiştir. Bu farkın %5 Ocak 2027 toplu sözleşme zammıyla bileşik çarpımı sonucunda, Aralık enflasyonu sıfır gelse dahi memur ve memur emeklilerinin alacağı taban zam oranı <strong>%7,44</strong> olarak netleşmiştir. TCMB Piyasa Katılımcıları Anketi Aralık beklentisinin (%0,84) gerçekleşmesi hâlinde 6 aylık enflasyon %10,41, enflasyon farkı %3,18 ve toplam Ocak 2027 memur zammı <strong>%8,34</strong> düzeyinde hesaplanmaktadır.</p>

      <table>
        <thead>
          <tr>
            <th>Parametre / Kalem</th>
            <th>Temmuz – Aralık 2026 (Resmi HMB)</th>
            <th>Ocak 2027 (%7,44 Taban)</th>
            <th>Ocak 2027 (%8,34 Beklenti)</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Aylık Maaş Katsayısı</strong></td>
            <td>1,575512</td>
            <td>1,692730</td>
            <td>1,706910</td>
          </tr>
          <tr>
            <td><strong>Taban Aylık Katsayısı</strong></td>
            <td>25,794915</td>
            <td>27,714057</td>
            <td>27,946211</td>
          </tr>
          <tr>
            <td><strong>Yan Ödeme Katsayısı</strong></td>
            <td>0,499649</td>
            <td>0,536823</td>
            <td>0,541320</td>
          </tr>
          <tr>
            <td><strong>Eş (Aile) Yardımı (2.273 Göst.)</strong></td>
            <td>3.581,14 TL</td>
            <td>3.847,58 TL</td>
            <td>3.879,81 TL</td>
          </tr>
          <tr>
            <td><strong>Çocuk Yardımı (0–6 Yaş / 6+ Yaş)</strong></td>
            <td>787,76 TL / 393,88 TL</td>
            <td>846,37 TL / 423,18 TL</td>
            <td>853,46 TL / 426,73 TL</td>
          </tr>
          <tr>
            <td><strong>Kıdem Tazminatı Yıllık Tavanı</strong></td>
            <td>73.729,87 TL</td>
            <td>79.215,37 TL</td>
            <td>79.878,94 TL</td>
          </tr>
        </tbody>
      </table>

      <h2>Unvanlara Göre 2026 İkinci Dönem ve Tahmini Ocak 2027 Net Memur Maaşları</h2>
      <p>Aşağıdaki karşılaştırma tablosu; bekar/eşi çalışan, %15 gelir vergisi diliminde bulunan, döner sermaye, nöbet ve ek ders hariç standart net aylık referans tutarlarını göstermektedir. Hazine ve Maliye Bakanlığı’nın 3 Temmuz 2026 genelgesinde Mal Bildirimi Yönetmeliği uyarınca açıkladığı <strong>1/1 Şube Müdürü net aylığı (102.085,23 TL)</strong> tablonun resmi çıpa değeridir:</p>
      <table>
        <thead>
          <tr>
            <th>Kadro / Unvan</th>
            <th>Derece</th>
            <th>Temmuz–Aralık 2026 Net</th>
            <th>Ocak 2027 (%7,44 Taban)</th>
            <th>Ocak 2027 (%8,34 Beklenti)</th>
          </tr>
        </thead>
        <tbody>
          <tr><td><strong>En Düşük Memur (Evli, 2 Çocuk Dahil)</strong></td><td>15/1</td><td>70.224 TL</td><td>75.449 TL</td><td>76.082 TL</td></tr>
          <tr><td><strong>Memur / VHKİ (Lisans, Başlangıç)</strong></td><td>9/1</td><td>68.900 TL</td><td>74.026 TL</td><td>74.646 TL</td></tr>
          <tr><td><strong>Öğretmen (Yeni Başlayan)</strong></td><td>9/1</td><td>73.200 TL</td><td>78.646 TL</td><td>79.305 TL</td></tr>
          <tr><td><strong>Uzman Öğretmen</strong></td><td>1/4</td><td>89.400 TL</td><td>96.051 TL</td><td>96.856 TL</td></tr>
          <tr><td><strong>Polis Memuru</strong></td><td>8/1</td><td>88.600 TL</td><td>95.192 TL</td><td>95.989 TL</td></tr>
          <tr><td><strong>Hemşire (Lisans)</strong></td><td>5/1</td><td>80.100 TL</td><td>86.059 TL</td><td>86.780 TL</td></tr>
          <tr><td><strong>Mühendis / Mimar</strong></td><td>1/4</td><td>101.200 TL</td><td>108.729 TL</td><td>109.640 TL</td></tr>
          <tr><td><strong>Şube Müdürü (HMB Resmi Referans)</strong></td><td>1/1</td><td>102.085 TL</td><td>109.680 TL</td><td>110.599 TL</td></tr>
          <tr><td><strong>Araştırma Görevlisi</strong></td><td>7/1</td><td>94.500 TL</td><td>101.531 TL</td><td>102.381 TL</td></tr>
        </tbody>
      </table>

      <h2>Memur Maaşını Etkileyen Başlıca Unsurlar ve Kesintiler</h2>
      <ul>
        <li><strong>Derece, Kademe ve Ek Gösterge:</strong> 3600 ek gösterge düzenlemesiyle öğretmen, polis, hemşire ve din görevlilerinin yanı sıra birçok birinci derece kadronun emekli ikramiyesi ve aylığı doğrudan artmıştır.</li>
        <li><strong>Vergi Dilimi ve Asgari Ücret İstisnası:</strong> Tüm kamu çalışanlarının maaşlarında asgari ücret tutarına isabet eden gelir ve damga vergisi istisnası uygulanır. Yılın ilerleyen aylarında kümülatif vergi matrahının %20 veya %27 dilimine girmesi net ele geçen tutarda dönemsel düşüş yaratabilir.</li>
        <li><strong>Bölgesel Tazminat ve Nöbet/Ek Ders:</strong> Kalkınmada öncelikli yörelerde çalışan personel ek özel hizmet tazminatı alır; sağlık çalışanlarında teşvik/taban ödeme, öğretmenlerde ek ders ücreti ve belediyelerde sosyal denge tazminatı (SDT) bu temel maaşa ayrıca eklenir.</li>
        <li><strong>Kariyer ve Atama Planlaması:</strong> Hedeflediğiniz unvanın güncel personel alımlarını görmek için <a href="/ilanlar/">İl ve Kategoriye Göre Güncel İlanlar</a> sayfamızı, KPSS puan tahmini için <a href="/araclar/kpss-puan-hesaplama/">KPSS Puan Hesaplama Robotu</a>’nu ve statü detayları için <a href="/rehber/2026-memur-ve-sozlesmeli-personel-maas-hesaplama-rehberi/">Memur Maaş Mevzuat Rehberi</a>’ni inceleyebilirsiniz.</li>
      </ul>

      <h2>Sıkça Sorulan Sorular</h2>
      {faq_html}
    </article>
    """

    calc_script = """
    <script>
      (function () {
        var BASE_COEFF_2026_H2 = 1.575512;
        var BASE_SEV_2026_H2 = 73729.87;
        var SPOUSE_IND = 2273;
        var CHILD_U6_IND = 500;
        var CHILD_O6_IND = 250;
        var UNION_IND = 707;
        var YDS_IND = { none: 0, c: 300, b: 600, a: 1200 };

        // Temmuz-Aralik 2026 resmi donem bekar/%15 dilim referans net maaslari (TL)
        var TITLES = {
          memur_9_1: { baseNet: 68900, perYear: 165 },
          memur_1_4: { baseNet: 77400, perYear: 185 },
          sozlesmeli_4b: { baseNet: 66800, perYear: 110 },
          ogretmen_9_1: { baseNet: 73200, perYear: 175 },
          uzman_ogretmen_1_4: { baseNet: 89400, perYear: 210 },
          polis_8_1: { baseNet: 88600, perYear: 195 },
          hemsire_5_1: { baseNet: 80100, perYear: 180 },
          muhendis_1_4: { baseNet: 101200, perYear: 225 },
          sube_muduru_1_1: { baseNet: 102085.23, perYear: 220 },
          avukat_1_4: { baseNet: 97800, perYear: 215 },
          uzman_doktor_1_4: { baseNet: 118500, perYear: 240 },
          ars_gor_7_1: { baseNet: 94500, perYear: 190 },
          zabita_9_1: { baseNet: 71800, perYear: 165 }
        };

        var PERIODS = {
          "2026_h2": { rate: 0.0, label: "TEMMUZ – ARALIK 2026 RESMİ NET MAAŞ" },
          "2027_5ay": { rate: 0.0744, label: "OCAK 2027 (5 AYLIK KESİN %7,44) NET MAAŞ" },
          "2027_tcmb": { rate: 0.0834, label: "OCAK 2027 (TCMB BEKLENTİ %8,34) NET MAAŞ" }
        };

        function fmtTL(val) {
          return Math.round(val).toLocaleString("tr-TR") + " TL";
        }

        function calcSalary() {
          var periodKey = document.getElementById("sal-period").value;
          var customWrap = document.getElementById("sal-custom-wrap");
          var rate = 0;
          var outLabel = "OCAK 2027 TAHMİNİ NET MAAŞ";

          if (periodKey === "custom") {
            if (customWrap) customWrap.style.display = "block";
            var rawCustom = parseFloat(document.getElementById("sal-custom-rate").value);
            if (isNaN(rawCustom) || rawCustom < 0) rawCustom = 0;
            if (rawCustom > 60) rawCustom = 60;
            rate = rawCustom / 100;
            outLabel = "OCAK 2027 ÖZEL SENARYO (%" + rawCustom.toFixed(2).replace(".", ",") + ") NET MAAŞ";
          } else {
            if (customWrap) customWrap.style.display = "none";
            var pInfo = PERIODS[periodKey] || PERIODS["2027_tcmb"];
            rate = pInfo.rate;
            outLabel = pInfo.label;
          }

          var mult = 1 + rate;
          var coeff = BASE_COEFF_2026_H2 * mult;
          var sevCeiling = BASE_SEV_2026_H2 * mult;

          var ownNet = parseFloat(document.getElementById("sal-own-net").value);
          var base2026 = 0;
          var familyAid = 0;
          var extraAid = 0;

          if (!isNaN(ownNet) && ownNet > 0) {
            base2026 = ownNet;
            var newOwn = ownNet * mult;
            document.getElementById("sal-out-label").textContent = outLabel + " (KİŞİSEL)";
            document.getElementById("sal-net-out").textContent = fmtTL(newOwn);
            document.getElementById("sal-base-out").textContent = fmtTL(base2026);
            document.getElementById("sal-diff-out").textContent =
              "+" + fmtTL(newOwn - base2026) + " (%" + (rate * 100).toFixed(2).replace(".", ",") + ")";
            document.getElementById("sal-coeff-out").textContent = coeff.toFixed(6).replace(".", ",");
            document.getElementById("sal-family-out").textContent = "Mevcut maaşınıza dahil";
            document.getElementById("sal-extra-out").textContent = "Mevcut maaşınıza dahil";
            document.getElementById("sal-sev-out").textContent = fmtTL(sevCeiling);
            return;
          }

          var titleKey = document.getElementById("sal-title").value;
          var tData = TITLES[titleKey] || TITLES.memur_9_1;
          var serviceYrs = Math.max(0, Math.min(35, parseInt(document.getElementById("sal-service").value || "0", 10) || 0));
          var taxRate = parseInt(document.getElementById("sal-tax").value || "15", 10) || 15;
          var spouse = document.getElementById("sal-spouse").value;
          var yds = document.getElementById("sal-yds").value;
          var u6 = Math.max(0, Math.min(8, parseInt(document.getElementById("sal-child-u6").value || "0", 10) || 0));
          var o6 = Math.max(0, Math.min(8, parseInt(document.getElementById("sal-child-o6").value || "0", 10) || 0));
          var unionOn = document.getElementById("sal-union").value === "yes";

          // Vergi dilimi duzeltme katsayisi (%15 baz, %20 ve %27 kademeli net etki)
          var taxFactor = taxRate === 27 ? 0.942 : (taxRate === 20 ? 0.974 : 1.0);

          var baseSalaryPart2026 = (tData.baseNet + (serviceYrs * tData.perYear)) * taxFactor;
          var family2026 = ((spouse === "nonworking" ? SPOUSE_IND : 0) + (u6 * CHILD_U6_IND) + (o6 * CHILD_O6_IND)) * BASE_COEFF_2026_H2;
          var yds2026 = (YDS_IND[yds] || 0) * BASE_COEFF_2026_H2 * 0.9924;
          var union2026 = unionOn ? (UNION_IND * BASE_COEFF_2026_H2 * 0.9924) : 0;

          base2026 = baseSalaryPart2026 + family2026 + yds2026 + union2026;
          familyAid = family2026 * mult;
          extraAid = (yds2026 + union2026) * mult;
          var finalNet = base2026 * mult;

          document.getElementById("sal-out-label").textContent = outLabel;
          document.getElementById("sal-net-out").textContent = fmtTL(finalNet);
          document.getElementById("sal-base-out").textContent = fmtTL(base2026);
          document.getElementById("sal-diff-out").textContent =
            "+" + fmtTL(finalNet - base2026) + " (%" + (rate * 100).toFixed(2).replace(".", ",") + ")";
          document.getElementById("sal-coeff-out").textContent = coeff.toFixed(6).replace(".", ",");
          document.getElementById("sal-family-out").textContent = fmtTL(familyAid);
          document.getElementById("sal-extra-out").textContent = fmtTL(extraAid);
          document.getElementById("sal-sev-out").textContent = fmtTL(sevCeiling);
        }

        [
          "sal-period", "sal-custom-rate", "sal-title", "sal-service",
          "sal-tax", "sal-spouse", "sal-yds", "sal-child-u6",
          "sal-child-o6", "sal-union", "sal-own-net"
        ].forEach(function (id) {
          var el = document.getElementById(id);
          if (el) {
            el.addEventListener("input", calcSalary);
            el.addEventListener("change", calcSalary);
          }
        });
        calcSalary();
      })();
    </script>
    """

    breadcrumb_ld = _build_breadcrumb_ld([
        ("Ana Sayfa", "/"),
        ("Araçlar", "/araclar/kpss-puan-hesaplama/"),
        ("2027 Memur Maaş Hesaplama", "/araclar/memur-maas-hesaplama/"),
    ])
    web_app_ld = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": "2027 Memur Maaş ve Zam Hesaplama Robotu",
        "url": f"{BASE_URL}/araclar/memur-maas-hesaplama/",
        "applicationCategory": "FinanceApplication",
        "operatingSystem": "Web",
        "inLanguage": "tr",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "TRY"},
        "publisher": {"@type": "Organization", "name": "Kamu Personel Rehberi"},
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in salary_faqs
        ],
    }

    write_html(
        website_dir,
        "araclar/memur-maas-hesaplama/index.html",
        render_page_shell(
            title="2027 Memur Maaş ve Zam Hesaplama Robotu | Kamu Personel Rehberi",
            description="Resmi 2026 HMB katsayıları ve Ocak 2027 enflasyon farkı senaryolarıyla unvan, derece, eş-çocuk yardımı ve YDS dahil net memur maaşınızı hesaplayın.",
            canonical_path="/araclar/memur-maas-hesaplama/",
            body_html=body_html,
            json_ld=[web_app_ld, breadcrumb_ld, faq_ld],
            active_nav="maas",
            extra_script=calc_script,
            include_adsense=True,
        ),
    )
    return ("/araclar/memur-maas-hesaplama/", today, "0.95")


# =============================================================================
# 2. PROGRAMMATİK İL, KATEGORİ & MEZUNİYET HUB SAYFALARI
#    (/ilanlar/, /ilanlar/<il>/, /kategori/<slug>/, /mezuniyet/<slug>/)
# =============================================================================
def build_seo_hub_pages(
    website_dir: Path,
    open_jobs: List[Dict[str, Any]],
    job_slug_map: Dict[int, str],
    match_portal_cat: Callable[[Dict[str, Any], str], bool],
    render_page_shell: Callable[..., str],
    write_html: Callable[[Path, str, str], None],
    min_jobs_per_hub: int = 3,
    today: Optional[str] = None,
    match_portal_edu: Optional[Callable[[Dict[str, Any], str], bool]] = None,
) -> Tuple[List[Tuple[str, str, str]], Dict[str, Any]]:
    """
    Thin-content önleme kuralıyla (min >= 3 açık ilan) il, kategori ve mezuniyet SEO hub
    sayfaları ile /ilanlar/ ana dizinini üretir. Dönen meta verisi ana sayfa iç link bloğunda kullanılır.
    """
    today = today or datetime.now().strftime("%Y-%m-%d")
    urls: List[Tuple[str, str, str]] = []

    # 1. Aktif kategori hub'larını hesapla
    active_categories: List[Tuple[Dict[str, Any], List[Dict[str, Any]]]] = []
    for spec in CATEGORY_HUB_SPECS:
        matched = [j for j in open_jobs if match_portal_cat(j, spec["portal_cat"])]
        if len(matched) >= min_jobs_per_hub:
            matched.sort(key=lambda j: (int(j.get("total_positions") or 0), int(j.get("id") or 0)), reverse=True)
            active_categories.append((spec, matched))

    # 2. Aktif il hub'larını hesapla (>= min_jobs_per_hub açık ilan)
    city_buckets: Dict[str, List[Dict[str, Any]]] = {}
    for j in open_jobs:
        for c_slug in extract_job_city_slugs(j):
            city_buckets.setdefault(c_slug, []).append(j)

    active_cities: List[Tuple[str, str, List[Dict[str, Any]]]] = []
    for c_slug, c_jobs in sorted(city_buckets.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        if len(c_jobs) >= min_jobs_per_hub and c_slug in TURKEY_PROVINCES:
            c_jobs_sorted = sorted(
                c_jobs,
                key=lambda j: (int(j.get("total_positions") or 0), int(j.get("id") or 0)),
                reverse=True,
            )
            active_cities.append((c_slug, TURKEY_PROVINCES[c_slug], c_jobs_sorted))

    # 3. Aktif mezuniyet hub'larını hesapla (opsiyonel matcher verildiyse)
    active_educations: List[Tuple[Dict[str, Any], List[Dict[str, Any]]]] = []
    if match_portal_edu is not None:
        for espec in EDUCATION_HUB_SPECS:
            ematched = [j for j in open_jobs if match_portal_edu(j, espec["edu_key"])]
            if len(ematched) >= min_jobs_per_hub:
                ematched.sort(key=lambda j: (int(j.get("total_positions") or 0), int(j.get("id") or 0)), reverse=True)
                active_educations.append((espec, ematched))

    # Eski/artık eşik altında kalan yetim hub dizinlerini temizle
    valid_city_dirs = {c_slug for c_slug, _, _ in active_cities}
    ilanlar_root = website_dir / "ilanlar"
    if ilanlar_root.exists():
        for child in list(ilanlar_root.iterdir()):
            if child.is_dir() and child.name not in valid_city_dirs:
                shutil.rmtree(child, ignore_errors=True)

    valid_cat_dirs = {spec["slug"] for spec, _ in active_categories}
    kat_root = website_dir / "kategori"
    if kat_root.exists():
        for child in list(kat_root.iterdir()):
            if child.is_dir() and child.name not in valid_cat_dirs:
                shutil.rmtree(child, ignore_errors=True)

    if match_portal_edu is not None:
        valid_edu_dirs = {espec["slug"] for espec, _ in active_educations}
        mez_root = website_dir / "mezuniyet"
        if mez_root.exists():
            for child in list(mez_root.iterdir()):
                if child.is_dir() and child.name not in valid_edu_dirs:
                    shutil.rmtree(child, ignore_errors=True)

    # Ortak mezuniyet link çipleri
    edu_links_html = "".join(
        f'<a href="/mezuniyet/{_esc(es["slug"])}/" class="hub-pill hub-pill-link">'
        f'{_esc(es["short_name"])} ({len(em)})</a>'
        for es, em in active_educations
    )
    edu_cross_block = (
        f'<h3>Mezuniyet Düzeyine Göre İlanlar</h3><div class="hub-pill-wrap">{edu_links_html}</div>'
        if edu_links_html
        else ""
    )

    # 4. Kategori Hub Sayfalarını Üret (/kategori/<slug>/)
    for spec, matched in active_categories:
        c_slug = spec["slug"]
        total_quota = sum(int(j.get("total_positions") or 0) for j in matched)
        kpss_free_cnt = sum(1 for j in matched if j.get("inferred_is_kpss_free"))
        top_insts: List[str] = []
        for j in matched:
            iname = str(j.get("institution") or "").strip()
            if iname and iname not in top_insts:
                top_insts.append(iname)
            if len(top_insts) >= 6:
                break

        rows_html = "".join(_render_hub_job_row(j, job_slug_map, today) for j in matched[:35])
        other_cats_html = "".join(
            f'<a href="/kategori/{_esc(s["slug"])}/" class="hub-pill hub-pill-link">'
            f'{_esc(s["short_name"])} ({len(m)})</a>'
            for s, m in active_categories
            if s["slug"] != c_slug
        )
        top_cities_html = "".join(
            f'<a href="/ilanlar/{_esc(cs)}/" class="hub-pill hub-pill-link">'
            f'{_esc(cn)} ({len(cj)})</a>'
            for cs, cn, cj in active_cities[:10]
        )
        rel_guides_html = "".join(
            f'<li><a href="{_esc(g_url)}">{_esc(g_lbl)}</a></li>'
            for g_url, g_lbl in spec["related_guides"]
        )
        faq_items_html = "\n".join(
            f'<details class="faq-item"><summary>{_esc(q)}</summary><div class="faq-answer">{_esc(a)}</div></details>'
            for q, a in spec["faqs"]
        )
        inst_summary = ", ".join(top_insts[:5]) if top_insts else "çeşitli kamu kurumları"
        quota_label = f"{total_quota:,}".replace(",", ".") + "+ Kadro" if total_quota > 0 else "Kılavuzda"

        cat_body = f"""
        <nav class="breadcrumb-nav" aria-label="Konum">
          <a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span>
          <a href="/ilanlar/">İl &amp; Kategori İlanları</a><span class="breadcrumb-sep">/</span>
          <span>{_esc(spec["short_name"])}</span>
        </nav>

        <section class="page-hero-card apple-glass">
          <span class="page-kicker">{_esc(spec["kicker"])}</span>
          <h1 class="page-h1">{_esc(spec["h1"])}</h1>
          <p class="page-lead">{_esc(spec["intro"])}</p>
          <div class="article-meta-bar">
            <span class="article-meta-pill">Açık İlan: <strong>{len(matched)} Duyuru</strong></span>
            <span class="article-meta-pill">Toplam Kontenjan: <strong>{_esc(quota_label)}</strong></span>
            <span class="article-meta-pill">KPSS Şartsız: <strong>{kpss_free_cnt} İlan</strong></span>
            <span class="article-meta-pill">Güncelleme: <strong>{today}</strong></span>
          </div>
        </section>

        <section style="margin-bottom:28px;">
          <h2 class="hub-section-heading">Başvuruya Açık {_esc(spec["name"])} ({len(matched)} İlan)</h2>
          {rows_html}
        </section>

        <article class="article-body-card apple-glass prose">
          <h2>{_esc(spec["guidance_title"])}</h2>
          <p>Güncel tarama itibarıyla <strong>{_esc(spec["name"])}</strong> kategorisinde toplam <strong>{len(matched)} açık ilan</strong> yayımlanmış durumdadır. Bu dönemde öne çıkan kamu kurumları arasında <strong>{_esc(inst_summary)}</strong> yer almaktadır. Adayların son başvuru tarihini kaçırmamak için e-Devlet, Kariyer Kapısı veya kurum portalı üzerindeki belge yükleme adımlarını son güne bırakmamaları önerilir.</p>
          {"".join(f"<p>{_esc(p)}</p>" for p in spec["guidance_paragraphs"])}

          <h3>İlgili Rehberler ve Hesaplama Araçları</h3>
          <ul>
            {rel_guides_html}
            <li><a href="/araclar/kpss-puan-hesaplama/">2026 KPSS Puan ve Net Hesaplama Robotu</a></li>
            <li><a href="/araclar/memur-maas-hesaplama/">2027 Memur Maaş ve Zam Hesaplama Robotu</a></li>
          </ul>

          {edu_cross_block}
          <h3>Diğer İlan Kategorileri ve Popüler İller</h3>
          <div class="hub-pill-wrap">{other_cats_html}</div>
          <div class="hub-pill-wrap">{top_cities_html}</div>

          <h2>Sıkça Sorulan Sorular</h2>
          {faq_items_html}
        </article>
        """

        cat_ld = [
            {
                "@context": "https://schema.org",
                "@type": "CollectionPage",
                "name": spec["h1"],
                "description": spec["meta_desc"],
                "url": f"{BASE_URL}/kategori/{c_slug}/",
                "inLanguage": "tr-TR",
                "dateModified": today,
                "numberOfItems": len(matched),
            },
            _build_breadcrumb_ld([
                ("Ana Sayfa", "/"),
                ("İl & Kategori İlanları", "/ilanlar/"),
                (spec["short_name"], f"/kategori/{c_slug}/"),
            ]),
            {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in spec["faqs"]
                ],
            },
        ]
        write_html(
            website_dir,
            f"kategori/{c_slug}/index.html",
            render_page_shell(
                title=_hub_title(f"{spec['short_name']} ({len(matched)} İlan)"),
                description=spec["meta_desc"],
                canonical_path=f"/kategori/{c_slug}/",
                body_html=cat_body,
                json_ld=cat_ld,
                active_nav="ilanlar",
                include_adsense=True,
            ),
        )
        urls.append((f"/kategori/{c_slug}/", today, "0.88"))

    # 5. Mezuniyet Düzeyi Hub Sayfalarını Üret (/mezuniyet/<slug>/)
    for espec, ematched in active_educations:
        eslug = espec["slug"]
        total_quota = sum(int(j.get("total_positions") or 0) for j in ematched)
        kpss_free_cnt = sum(1 for j in ematched if j.get("inferred_is_kpss_free"))
        top_insts = []
        for j in ematched:
            iname = str(j.get("institution") or "").strip()
            if iname and iname not in top_insts:
                top_insts.append(iname)
            if len(top_insts) >= 6:
                break

        rows_html = "".join(_render_hub_job_row(j, job_slug_map, today) for j in ematched[:35])
        other_edus_html = "".join(
            f'<a href="/mezuniyet/{_esc(es["slug"])}/" class="hub-pill hub-pill-link">'
            f'{_esc(es["short_name"])} ({len(em)})</a>'
            for es, em in active_educations
            if es["slug"] != eslug
        )
        cat_pills_html = "".join(
            f'<a href="/kategori/{_esc(s["slug"])}/" class="hub-pill hub-pill-link">'
            f'{_esc(s["short_name"])} ({len(m)})</a>'
            for s, m in active_categories[:8]
        )
        city_pills_html = "".join(
            f'<a href="/ilanlar/{_esc(cs)}/" class="hub-pill hub-pill-link">'
            f'{_esc(cn)} ({len(cj)})</a>'
            for cs, cn, cj in active_cities[:10]
        )
        rel_guides_html = "".join(
            f'<li><a href="{_esc(g_url)}">{_esc(g_lbl)}</a></li>'
            for g_url, g_lbl in espec["related_guides"]
        )
        faq_items_html = "\n".join(
            f'<details class="faq-item"><summary>{_esc(q)}</summary><div class="faq-answer">{_esc(a)}</div></details>'
            for q, a in espec["faqs"]
        )
        inst_summary = ", ".join(top_insts[:5]) if top_insts else "çeşitli kamu kurumları"
        quota_label = f"{total_quota:,}".replace(",", ".") + "+ Kadro" if total_quota > 0 else "Kılavuzda"

        edu_body = f"""
        <nav class="breadcrumb-nav" aria-label="Konum">
          <a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span>
          <a href="/ilanlar/">İl &amp; Kategori İlanları</a><span class="breadcrumb-sep">/</span>
          <span>{_esc(espec["short_name"])}</span>
        </nav>

        <section class="page-hero-card apple-glass">
          <span class="page-kicker">{_esc(espec["kicker"])}</span>
          <h1 class="page-h1">{_esc(espec["h1"])}</h1>
          <p class="page-lead">{_esc(espec["intro"])}</p>
          <div class="article-meta-bar">
            <span class="article-meta-pill">Açık İlan: <strong>{len(ematched)} Duyuru</strong></span>
            <span class="article-meta-pill">Toplam Kontenjan: <strong>{_esc(quota_label)}</strong></span>
            <span class="article-meta-pill">KPSS Şartsız: <strong>{kpss_free_cnt} İlan</strong></span>
            <span class="article-meta-pill">Güncelleme: <strong>{today}</strong></span>
          </div>
        </section>

        <section style="margin-bottom:28px;">
          <h2 class="hub-section-heading">Başvuruya Açık {_esc(espec["name"])} ({len(ematched)} İlan)</h2>
          {rows_html}
        </section>

        <article class="article-body-card apple-glass prose">
          <h2>{_esc(espec["guidance_title"])}</h2>
          <p>Güncel resmi tarama itibarıyla <strong>{_esc(espec["short_name"])}</strong> mezunlarının başvurabileceği toplam <strong>{len(ematched)} açık kamu ilanı</strong> bulunmaktadır. Bu dönemde aktif alım yapan başlıca kurumlar arasında <strong>{_esc(inst_summary)}</strong> yer almaktadır.</p>
          {"".join(f"<p>{_esc(p)}</p>" for p in espec["guidance_paragraphs"])}

          <h3>İlgili Rehberler ve Hesaplama Araçları</h3>
          <ul>
            {rel_guides_html}
            <li><a href="/araclar/kpss-puan-hesaplama/">2026 KPSS Puan ve Net Hesaplama Robotu</a></li>
            <li><a href="/araclar/memur-maas-hesaplama/">2027 Memur Maaş ve Zam Hesaplama Robotu</a></li>
          </ul>

          <h3>Diğer Mezuniyet Düzeyleri</h3>
          <div class="hub-pill-wrap">{other_edus_html}</div>

          <h3>Kategorilere ve İllere Göre İlanlar</h3>
          <div class="hub-pill-wrap">{cat_pills_html}</div>
          <div class="hub-pill-wrap">{city_pills_html}</div>

          <h2>Sıkça Sorulan Sorular</h2>
          {faq_items_html}
        </article>
        """

        edu_ld = [
            {
                "@context": "https://schema.org",
                "@type": "CollectionPage",
                "name": espec["h1"],
                "description": espec["meta_desc"],
                "url": f"{BASE_URL}/mezuniyet/{eslug}/",
                "inLanguage": "tr-TR",
                "dateModified": today,
                "numberOfItems": len(ematched),
            },
            _build_breadcrumb_ld([
                ("Ana Sayfa", "/"),
                ("İl & Kategori İlanları", "/ilanlar/"),
                (espec["short_name"], f"/mezuniyet/{eslug}/"),
            ]),
            {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in espec["faqs"]
                ],
            },
        ]
        write_html(
            website_dir,
            f"mezuniyet/{eslug}/index.html",
            render_page_shell(
                title=_hub_title(f"{espec['short_name']} Kamu İlanları ({len(ematched)})"),
                description=espec["meta_desc"],
                canonical_path=f"/mezuniyet/{eslug}/",
                body_html=edu_body,
                json_ld=edu_ld,
                active_nav="ilanlar",
                include_adsense=True,
            ),
        )
        urls.append((f"/mezuniyet/{eslug}/", today, "0.89"))

    # 6. İl Hub Sayfalarını Üret (/ilanlar/<sehir>/)
    for c_slug, c_name, c_jobs in active_cities:
        loc_city = _tr_locative(c_name)
        total_quota = sum(int(j.get("total_positions") or 0) for j in c_jobs)
        kpss_free_cnt = sum(1 for j in c_jobs if j.get("inferred_is_kpss_free"))
        cat_counts: Dict[str, int] = {}
        city_insts: List[str] = []
        for j in c_jobs:
            cname = str(j.get("category") or "Kamu Personeli")
            cat_counts[cname] = cat_counts.get(cname, 0) + 1
            iname = str(j.get("institution") or "").strip()
            if iname and iname not in city_insts:
                city_insts.append(iname)

        top_cat_summary = ", ".join(
            f"{k} ({v})" for k, v in sorted(cat_counts.items(), key=lambda x: -x[1])[:4]
        )
        inst_list_txt = ", ".join(city_insts[:6]) if city_insts else f"{c_name} kamu kurumları"
        quota_label = f"{total_quota:,}".replace(",", ".") + "+ Kadro" if total_quota > 0 else "Kılavuzda"
        rows_html = "".join(_render_hub_job_row(j, job_slug_map, today) for j in c_jobs[:35])

        city_faqs = [
            (
                f"{c_name} kamu personel alımlarında şu an kaç açık ilan var?",
                f"Güncel resmi taramaya göre {loc_city} başvuruya açık {len(c_jobs)} kamu personeli, belediye, üniversite veya işçi alım ilanı bulunmaktadır ({kpss_free_cnt} adedi KPSS şartsız).",
            ),
            (
                f"{loc_city} hangi kurumlar personel alımı yapıyor?",
                f"Bu dönem {loc_city} aktif alım yürüten başlıca kurumlar arasında {inst_list_txt} yer almaktadır. Tüm duyurular Resmî Gazete, SBB, Kariyer Kapısı ve İŞKUR üzerinden günlük güncellenir.",
            ),
            (
                f"{c_name} ilanlarına başka ilden başvuru yapılabilir mi?",
                f"Merkezi bakanlık, üniversite ve belediye memur/4/B sözleşmeli ilanlarının neredeyse tamamına Türkiye'nin her ilinden başvuru yapılabilir. Yalnızca İŞKUR il düzeyi 4/D sürekli işçi alımlarında {c_name} ikamet şartı aranabilir.",
            ),
            (
                f"{c_name} memur ve sözleşmeli personel başvuruları nereden yapılır?",
                "İlanın statüsüne göre başvurular e-Devlet Kariyer Kapısı (cbiko.gov.tr), İŞKUR e-Şube veya ilgili belediye/üniversite personel portalı üzerinden gerçekleştirilir; her ilanın resmi bağlantısı detay sayfasında doğrulanmış olarak yer alır.",
            ),
        ]
        city_faq_html = "\n".join(
            f'<details class="faq-item"><summary>{_esc(q)}</summary><div class="faq-answer">{_esc(a)}</div></details>'
            for q, a in city_faqs
        )
        other_cities_html = "".join(
            f'<a href="/ilanlar/{_esc(oslug)}/" class="hub-pill hub-pill-link">'
            f'{_esc(oname)} ({len(ojobs)})</a>'
            for oslug, oname, ojobs in active_cities
            if oslug != c_slug
        )
        cat_links_html = "".join(
            f'<a href="/kategori/{_esc(s["slug"])}/" class="hub-pill hub-pill-link">'
            f'{_esc(s["short_name"])} ({len(m)})</a>'
            for s, m in active_categories
        )

        city_body = f"""
        <nav class="breadcrumb-nav" aria-label="Konum">
          <a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span>
          <a href="/ilanlar/">İllere Göre İlanlar</a><span class="breadcrumb-sep">/</span>
          <span>{_esc(c_name)}</span>
        </nav>

        <section class="page-hero-card apple-glass">
          <span class="page-kicker">{_esc(c_name.upper())} KAMU İSTİHDAM MERKEZİ</span>
          <h1 class="page-h1">{_esc(c_name)} Memur ve Kamu Personeli Alım İlanları (2026–2027)</h1>
          <p class="page-lead">{_esc(loc_city)} görev yapmak isteyen adaylar için Resmî Gazete, SBB Kamu İlan Portalı, Kariyer Kapısı ve İŞKUR üzerinden teyit edilmiş <strong>{len(c_jobs)} güncel kamu alımı</strong> aşağıda listelenmektedir.</p>
          <div class="article-meta-bar">
            <span class="article-meta-pill">Açık İlan: <strong>{len(c_jobs)} Duyuru</strong></span>
            <span class="article-meta-pill">Toplam Kontenjan: <strong>{_esc(quota_label)}</strong></span>
            <span class="article-meta-pill">KPSS Şartsız: <strong>{kpss_free_cnt} İlan</strong></span>
            <span class="article-meta-pill">Güncelleme: <strong>{today}</strong></span>
          </div>
        </section>

        <section style="margin-bottom:28px;">
          <h2 class="hub-section-heading">{_esc(loc_city)} Başvuruya Açık Kamu İlanları</h2>
          {rows_html}
        </section>

        <article class="article-body-card apple-glass prose">
          <h2>{_esc(c_name)} Kamu Personeli Alım Özeti ve Başvuru Rehberi</h2>
          <p>Son tarama verilerine göre <strong>{_esc(loc_city)}</strong> aktif alım dağılımı şu kadro gruplarında yoğunlaşmaktadır: <strong>{_esc(top_cat_summary)}</strong>. Bu dönemde ilan yayımlayan başlıca kamu kurumları arasında <strong>{_esc(inst_list_txt)}</strong> bulunmaktadır.</p>
          <p>{_esc(c_name)} ilindeki 4/B sözleşmeli personel, kadrolu memur, belediye zabıta/itfaiye ve üniversite ilanlarına başvurmadan önce her ilanın nitelik kodlarını, öğrenim düzeyini ve son başvuru saatini resmi kılavuzdan kontrol etmeniz önemlidir. 4/B sözleşmeli alımlarda 1 yıl bekleme kuralı, belediye alımlarında yaş ve boy-kilo şartları, sürekli işçi alımlarında ise İŞKUR ikamet koşulları belirleyici olmaktadır.</p>
          <p>Başvurunuzu planlarken <a href="/araclar/kpss-puan-hesaplama/">KPSS Puan Hesaplama Robotu</a> ile netlerinizi test edebilir, <a href="/araclar/memur-maas-hesaplama/">2027 Memur Maaş Hesaplama Aracı</a> ile kadro gelirlerini kıyaslayabilir ve <a href="/rehber/kariyer-kapisi-basvuru-rehberi-adim-adim/">Kariyer Kapısı Başvuru Rehberi</a>’nden adım adım destek alabilirsiniz.</p>

          <h3>Diğer İllerdeki Güncel Kamu İlanları</h3>
          <div class="hub-pill-wrap">{other_cities_html}</div>

          {edu_cross_block}
          <h3>Kategorilere Göre İlanlar</h3>
          <div class="hub-pill-wrap">{cat_links_html}</div>

          <h2>{_esc(c_name)} İlanları Hakkında Sıkça Sorulan Sorular</h2>
          {city_faq_html}
        </article>
        """

        city_ld = [
            {
                "@context": "https://schema.org",
                "@type": "CollectionPage",
                "name": f"{c_name} Memur ve Kamu Personeli Alım İlanları",
                "description": f"{loc_city} başvuruya açık {len(c_jobs)} güncel memur, sözleşmeli personel, belediye ve işçi alım ilanı.",
                "url": f"{BASE_URL}/ilanlar/{c_slug}/",
                "inLanguage": "tr-TR",
                "dateModified": today,
                "numberOfItems": len(c_jobs),
            },
            _build_breadcrumb_ld([
                ("Ana Sayfa", "/"),
                ("İllere Göre İlanlar", "/ilanlar/"),
                (f"{c_name} İlanları", f"/ilanlar/{c_slug}/"),
            ]),
            {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in city_faqs
                ],
            },
        ]
        write_html(
            website_dir,
            f"ilanlar/{c_slug}/index.html",
            render_page_shell(
                title=_hub_title(f"{c_name} Memur ve Kamu Alımları ({len(c_jobs)} İlan)"),
                description=f"{loc_city} başvuruya açık {len(c_jobs)} güncel memur, 4/B sözleşmeli personel, belediye, üniversite ve İŞKUR kamu alım ilanı.",
                canonical_path=f"/ilanlar/{c_slug}/",
                body_html=city_body,
                json_ld=city_ld,
                active_nav="ilanlar",
                include_adsense=True,
            ),
        )
        urls.append((f"/ilanlar/{c_slug}/", today, "0.85"))

    # 7. Ana Dizin Sayfası (/ilanlar/index.html)
    cat_cards_html = "".join(
        f'<a href="/kategori/{_esc(s["slug"])}/" class="hub-dir-card">'
        f'<div class="hub-job-inst" style="margin-bottom:6px;">{_esc(s["kicker"])}</div>'
        f'<h3 style="font-size:1.06rem;font-weight:700;margin:0 0 6px;">{_esc(s["name"])}</h3>'
        f'<p style="font-size:0.86rem;color:var(--text-secondary);margin:0 0 10px;line-height:1.5;">{_esc(s["meta_desc"][:125])}</p>'
        f'<span class="hub-pill"><strong>{len(m)} Açık İlan</strong> →</span>'
        f'</a>'
        for s, m in active_categories
    )
    edu_dir_section = ""
    if active_educations:
        edu_cards_html = "".join(
            f'<a href="/mezuniyet/{_esc(es["slug"])}/" class="hub-dir-card">'
            f'<div class="hub-job-inst" style="margin-bottom:6px;">{_esc(es["kicker"])}</div>'
            f'<h3 style="font-size:1.04rem;font-weight:700;margin:0 0 6px;">{_esc(es["name"])}</h3>'
            f'<p style="font-size:0.85rem;color:var(--text-secondary);margin:0 0 10px;line-height:1.5;">{_esc(es["meta_desc"][:120])}</p>'
            f'<span class="hub-pill"><strong>{len(em)} Açık İlan</strong> →</span>'
            f'</a>'
            for es, em in active_educations
        )
        edu_dir_section = f"""
        <section style="margin-bottom:32px;">
          <h2 class="hub-section-heading">Mezuniyet Düzeyine Göre Kamu İlanları</h2>
          <div class="hub-cards-grid">{edu_cards_html}</div>
        </section>
        """
    city_cards_html = "".join(
        f'<a href="/ilanlar/{_esc(cs)}/" class="hub-city-card">'
        f'<span>{_esc(cn)} Kamu İlanları</span>'
        f'<span class="hub-pill"><strong>{len(cj)} İlan</strong></span>'
        f'</a>'
        for cs, cn, cj in active_cities
    )

    dir_faqs = [
        ("İl sayfalarında hangi şehirler listeleniyor?", "Adaylara yalnızca güncel ve dolu sayfalar sunmak amacıyla her gün yapılan taramada en az 3 aktif ilanı bulunan iller için bağımsız şehir sayfaları otomatik olarak güncellenir; Türkiye geneli ilanlar ana sayfada ve kategori sayfalarında yer alır."),
        ("İlanlar ne sıklıkla güncelleniyor?", "Resmî Gazete, SBB Kamu İlan Portalı, Kariyer Kapısı, İŞKUR, Basın İlan Kurumu, ÖSYM ve bakanlık portalları günde üç kez otomatik taranır ve süresi dolan ilanlar açık listelerden düşürülür."),
        ("KPSS şartsız ve 4/B ilanları nasıl ayırt edebilirim?", "Yukarıdaki kategori hub sayfalarından KPSS Şartsız Alımlar, 4/B Sözleşmeli Personel, Belediye & Zabıta, Bilişim (375 KHK) ve İŞKUR Sürekli İşçi ilanlarını doğrudan ayrı listeler hâlinde inceleyebilirsiniz."),
    ]
    dir_faq_html = "\n".join(
        f'<details class="faq-item"><summary>{_esc(q)}</summary><div class="faq-answer">{_esc(a)}</div></details>'
        for q, a in dir_faqs
    )

    dir_body = f"""
    <nav class="breadcrumb-nav" aria-label="Konum">
      <a href="/">Ana Sayfa</a><span class="breadcrumb-sep">/</span>
      <span>İl ve Kategori İlan Dizini</span>
    </nav>

    <section class="page-hero-card apple-glass">
      <span class="page-kicker">TÜRKİYE GENELİ KAMU İSTİHDAM DİZİNİ</span>
      <h1 class="page-h1">İllere ve Kategorilere Göre Güncel Kamu Personeli Alımları</h1>
      <p class="page-lead">Türkiye genelindeki <strong>{len(open_jobs)} açık kamu ilanını</strong> statüye (KPSS şartsız, 4/B sözleşmeli, kadrolu memur, belediye, bilişim, işçi), mezuniyet düzeyine veya göreve başlayacağınız ile göre tek tıkla filtreleyin.</p>
      <div class="editorial-actions" style="margin-top:14px;">
        <a href="/araclar/memur-maas-hesaplama/" class="btn-editorial-primary">2027 Memur Maaş Hesapla</a>
        <a href="/araclar/kpss-puan-hesaplama/" class="btn-editorial-secondary">KPSS Puan Hesapla</a>
      </div>
    </section>

    {edu_dir_section}

    <section style="margin-bottom:32px;">
      <h2 class="hub-section-heading">Kadro ve Statüye Göre İlan Kategorileri</h2>
      <div class="hub-cards-grid">
        {cat_cards_html}
      </div>
    </section>

    <section style="margin-bottom:32px;">
      <h2 class="hub-section-heading">En Çok İlan Yayımlanan İller ({len(active_cities)} Şehir)</h2>
      <div class="hub-cities-grid">
        {city_cards_html}
      </div>
    </section>

    <article class="article-body-card apple-glass prose">
      <h2>İl ve Kategori Bazlı Kamu İlanı Takip Rehberi</h2>
      <p>Kamu istihdamında her kurumun ve kadro grubunun kendine özgü bir başvuru kanalı ve takvimi bulunur. Bakanlık ve genel müdürlüklerin merkezi 4/B ve KPSS-A alımları ağırlıklı olarak Kariyer Kapısı üzerinden yürütülürken, belediye zabıta/itfaiye kadroları ilgili yerel yönetime, 4/D sürekli işçi alımları ise İŞKUR e-Şube üzerinden yapılmaktadır.</p>
      <p>Şehir bazlı sayfalarımız yalnızca o ilde başvuruya açık ve doğrulanmış duyuruları gösterir. Başvuru öncesi tüm belgelerinizi <a href="/rehber/e-devlet-kamu-ilan-basvuru-belgeleri-kontrol-listesi/">e-Devlet Başvuru Belgeleri Kontrol Listesi</a> ile gözden geçirebilir, güncel kamu haberleri için <a href="/haberler/">Kamu Haberleri</a> bölümünü takip edebilirsiniz.</p>
      <h2>Sıkça Sorulan Sorular</h2>
      {dir_faq_html}
    </article>
    """

    dir_ld = [
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": "İllere ve Kategorilere Göre Güncel Kamu Personeli Alımları",
            "description": "Türkiye genelindeki açık memur, 4/B sözleşmeli, belediye, üniversite, bilişim ve İŞKUR işçi ilanlarının il ve kategori dizini.",
            "url": f"{BASE_URL}/ilanlar/",
            "inLanguage": "tr-TR",
            "dateModified": today,
            "numberOfItems": len(open_jobs),
        },
        _build_breadcrumb_ld([
            ("Ana Sayfa", "/"),
            ("İl & Kategori İlanları", "/ilanlar/"),
        ]),
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in dir_faqs
            ],
        },
    ]

    write_html(
        website_dir,
        "ilanlar/index.html",
        render_page_shell(
            title="İllere ve Kategorilere Göre Kamu İlanları — Kamu Personel Rehberi",
            description=f"Ankara, İstanbul, İzmir, Konya, Antalya ve tüm aktif illerdeki {len(open_jobs)} güncel memur, 4/B sözleşmeli, belediye ve KPSS'siz kamu alım ilanı.",
            canonical_path="/ilanlar/",
            body_html=dir_body,
            json_ld=dir_ld,
            active_nav="ilanlar",
            include_adsense=True,
        ),
    )
    urls.insert(0, ("/ilanlar/", today, "0.92"))

    hub_meta = {
        "categories": [{"slug": s["slug"], "name": s["short_name"], "count": len(m)} for s, m in active_categories],
        "cities": [{"slug": cs, "name": cn, "count": len(cj)} for cs, cn, cj in active_cities],
        "educations": [{"slug": es["slug"], "name": es["short_name"], "count": len(em)} for es, em in active_educations],
    }
    return urls, hub_meta
