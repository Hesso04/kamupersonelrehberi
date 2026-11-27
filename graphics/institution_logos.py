"""
Kamu Personel Rehberi — T.C. Kamu Kurumları Logo & Arma Kütüphanesi (44 Kurumsal Profil)
========================================================================================
Her kamu kurumu için:
  - Önce graphics/assets/institution_logos/<slug>.(png|webp|svg|jpg) özel dosyası varsa onu kullanır.
  - Yoksa o kurumun resmi renk paleti, kısaltması ve kurumsal sembolüyle ultra keskin
    vektörel SVG arma (data URI) üretir — 404 riski SIFIR, 2x retina netlik %100!
  - Tüm photo_theme değerleri stock_library_manifest.json içindeki gerçek 10 tema adıyla eşleşir.
"""

import base64
import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
CUSTOM_LOGO_DIR = ROOT_DIR / "graphics" / "assets" / "institution_logos"


def _tr_norm(text: Optional[str]) -> str:
    if not text:
        return ""
    s = unicodedata.normalize("NFC", str(text))
    s = s.replace("İ", "i").replace("I", "ı").lower().replace("\u0307", "")
    return re.sub(r"\s+", " ", s).strip()


# 17 Bakanlık + 23 Ana Kurum/Komutanlık + 4 Akıllı Yedek Kategori = 44 Kurumsal Profil
INSTITUTION_REGISTRY: List[Dict[str, Any]] = [
    # --- 17 T.C. BAKANLIĞI ---
    {"slug": "icisleri", "abbr": "İÇİŞLERİ", "short": "T.C. İçişleri Bakanlığı", "primary": "#B91C1C", "accent": "#F5B82E", "icon": "shield", "photo_theme": "kamu_resmi",
     "keywords": ["içişleri bakanlığı", "icisleri bakanligi", "içişleri"]},
    {"slug": "adalet", "abbr": "ADALET", "short": "T.C. Adalet Bakanlığı", "primary": "#991B1B", "accent": "#F5B82E", "icon": "scale", "photo_theme": "adalet_mevzuat",
     "keywords": ["adalet bakanlığı", "adalet bakanligi", "ceza ve tevkifevleri", "cte", "infaz koruma", "zabıt katibi"]},
    {"slug": "saglik", "abbr": "SAĞLIK", "short": "T.C. Sağlık Bakanlığı", "primary": "#DC2626", "accent": "#FFFFFF", "icon": "medical", "photo_theme": "saglik",
     "keywords": ["sağlık bakanlığı", "saglik bakanligi", "şehir hastanesi", "devlet hastanesi", "il sağlık müdürlüğü"]},
    {"slug": "meb", "abbr": "MEB", "short": "T.C. Millî Eğitim Bakanlığı", "primary": "#BE123C", "accent": "#FDE047", "icon": "book", "photo_theme": "egitim",
     "keywords": ["millî eğitim", "milli eğitim", "milli egitim", "meb", "öğretmen alım", "ogretmen alim"]},
    {"slug": "msb", "abbr": "MSB", "short": "T.C. Millî Savunma Bakanlığı", "primary": "#1E3A5F", "accent": "#F5B82E", "icon": "star", "photo_theme": "savunma_enerji",
     "keywords": ["millî savunma", "milli savunma", "msb", "kara kuvvetleri", "hava kuvvetleri", "deniz kuvvetleri", "tsk"]},
    {"slug": "hmb", "abbr": "HMB", "short": "T.C. Hazine ve Maliye Bakanlığı", "primary": "#1D4ED8", "accent": "#F5B82E", "icon": "chart", "photo_theme": "kamu_resmi",
     "keywords": ["hazine ve maliye", "maliye bakanlığı", "vergi denetim", "darphane"]},
    {"slug": "csb", "abbr": "ÇŞİDB", "short": "Çevre, Şehircilik ve İklim Değ. Bak.", "primary": "#047857", "accent": "#34D399", "icon": "building", "photo_theme": "iklim_cevre",
     "keywords": ["çevre, şehircilik", "çevre şehircilik", "cevre sehircilik", "iklim değişikliği bakanlığı"]},
    {"slug": "tarim", "abbr": "TOB", "short": "T.C. Tarım ve Orman Bakanlığı", "primary": "#15803D", "accent": "#FACC15", "icon": "leaf", "photo_theme": "iklim_cevre",
     "keywords": ["tarım ve orman", "tarim ve orman", "tarım bakanlığı", "toprak mahsulleri", "tmo", "tigem"]},
    {"slug": "uab", "abbr": "UAB", "short": "T.C. Ulaştırma ve Altyapı Bakanlığı", "primary": "#0369A1", "accent": "#38BDF8", "icon": "compass", "photo_theme": "kamu_resmi",
     "keywords": ["ulaştırma ve altyapı", "ulastirma ve altyapi", "ulaştırma bakanlığı"]},
    {"slug": "csgb", "abbr": "ÇSGB", "short": "T.C. Çalışma ve Sosyal Güvenlik Bak.", "primary": "#1E40AF", "accent": "#F5B82E", "icon": "users", "photo_theme": "kamu_resmi",
     "keywords": ["çalışma ve sosyal güvenlik", "calisma ve sosyal guvenlik", "çsgb"]},
    {"slug": "aile", "abbr": "ASHB", "short": "T.C. Aile ve Sosyal Hizmetler Bak.", "primary": "#9D174D", "accent": "#F9A8D4", "icon": "users", "photo_theme": "kamu_resmi",
     "keywords": ["aile ve sosyal hizmetler", "aile bakanlığı"]},
    {"slug": "gsb", "abbr": "GSB", "short": "T.C. Gençlik ve Spor Bakanlığı", "primary": "#DC2626", "accent": "#38BDF8", "icon": "star", "photo_theme": "egitim",
     "keywords": ["gençlik ve spor", "genclik ve spor", "gsb", "kyk", "yurt yönetim"]},
    {"slug": "sanayi", "abbr": "STB", "short": "T.C. Sanayi ve Teknoloji Bakanlığı", "primary": "#0F172A", "accent": "#38BDF8", "icon": "cpu", "photo_theme": "bilisim",
     "keywords": ["sanayi ve teknoloji", "kosgeb", "tubitak", "tübitak", "tse", "kalkınma ajansı"]},
    {"slug": "ticaret", "abbr": "TİCARET", "short": "T.C. Ticaret Bakanlığı", "primary": "#B91C1C", "accent": "#F5B82E", "icon": "globe", "photo_theme": "kamu_resmi",
     "keywords": ["ticaret bakanlığı", "ticaret bakanligi", "gümrük muhafaza", "gumruk muhafaza"]},
    {"slug": "enerji", "abbr": "ETKB", "short": "T.C. Enerji ve Tabii Kaynaklar Bak.", "primary": "#B45309", "accent": "#FDE047", "icon": "bolt", "photo_theme": "savunma_enerji",
     "keywords": ["enerji ve tabii kaynaklar", "eüaş", "teiaş", "botaş", "tpao", "mta", "eti maden"]},
    {"slug": "kultur", "abbr": "KTB", "short": "T.C. Kültür ve Turizm Bakanlığı", "primary": "#7C2D12", "accent": "#F5B82E", "icon": "book", "photo_theme": "kamu_resmi",
     "keywords": ["kültür ve turizm", "kultur ve turizm", "devlet tiyatroları", "vakıflar genel"]},
    {"slug": "disisleri", "abbr": "DİŞİŞLERİ", "short": "T.C. Dışişleri Bakanlığı", "primary": "#1E3A8A", "accent": "#F5B82E", "icon": "globe", "photo_theme": "kamu_resmi",
     "keywords": ["dışişleri bakanlığı", "disisleri bakanligi", "avrupa birliği başkanlığı"]},

    # --- 23 ANA KURUM & KOMUTANLIK ---
    {"slug": "jandarma", "abbr": "JANDARMA", "short": "Jandarma Genel Komutanlığı", "primary": "#1E3A8A", "accent": "#EF4444", "icon": "shield", "photo_theme": "savunma_enerji",
     "keywords": ["jandarma", "jsga", "uzman erbaş", "jandarma genel"]},
    {"slug": "egm", "abbr": "EGM", "short": "Emniyet Genel Müdürlüğü", "primary": "#1E3A5F", "accent": "#38BDF8", "icon": "shield", "photo_theme": "savunma_enerji",
     "keywords": ["emniyet genel", "polis akademisi", "pomem", "pmyo", "paem", "bekçi", "egm"]},
    {"slug": "sahil_guvenlik", "abbr": "SGK-K", "short": "Sahil Güvenlik Komutanlığı", "primary": "#0C4A6E", "accent": "#F97316", "icon": "anchor", "photo_theme": "savunma_enerji",
     "keywords": ["sahil güvenlik", "sahil guvenlik"]},
    {"slug": "gib", "abbr": "GİB", "short": "Gelir İdaresi Başkanlığı", "primary": "#B91C1C", "accent": "#F5B82E", "icon": "chart", "photo_theme": "kamu_resmi",
     "keywords": ["gelir idaresi", "gib", "vergi dairesi", "gelir uzman"]},
    {"slug": "osym", "abbr": "ÖSYM", "short": "ÖSYM Başkanlığı", "primary": "#991B1B", "accent": "#38BDF8", "icon": "award", "photo_theme": "sinav_kpss",
     "keywords": ["ösym", "osym", "kpss", "ekpss", "dhbt", "tus", "dus", "ydts", "yds", "hmgs"]},
    {"slug": "toki", "abbr": "TOKİ", "short": "Toplu Konut İdaresi (TOKİ)", "primary": "#0369A1", "accent": "#F5B82E", "icon": "building", "photo_theme": "konut_toki",
     "keywords": ["toki", "toplu konut"]},
    {"slug": "sgk", "abbr": "SGK", "short": "Sosyal Güvenlik Kurumu", "primary": "#0F766E", "accent": "#F5B82E", "icon": "shield", "photo_theme": "kamu_resmi",
     "keywords": ["sosyal güvenlik kurumu", "sgk"]},
    {"slug": "iskur", "abbr": "İŞKUR", "short": "Türkiye İş Kurumu (İŞKUR)", "primary": "#1D4ED8", "accent": "#FACC15", "icon": "users", "photo_theme": "kamu_resmi",
     "keywords": ["işkur", "iskur", "türkiye iş kurumu"]},
    {"slug": "tcdd", "abbr": "TCDD", "short": "TCDD Genel Müdürlüğü", "primary": "#1E3A8A", "accent": "#EF4444", "icon": "compass", "photo_theme": "kamu_resmi",
     "keywords": ["tcdd", "devlet demiryolları", "türasaş", "turasas"]},
    {"slug": "ogm", "abbr": "OGM", "short": "Orman Genel Müdürlüğü", "primary": "#166534", "accent": "#86EFAC", "icon": "leaf", "photo_theme": "iklim_cevre",
     "keywords": ["orman genel müdürlüğü", "orman genel mudurlugu", "ogm"]},
    {"slug": "dsi", "abbr": "DSİ", "short": "Devlet Su İşleri (DSİ)", "primary": "#0284C7", "accent": "#BAE6FD", "icon": "drop", "photo_theme": "iklim_cevre",
     "keywords": ["devlet su işleri", "devlet su isleri", "dsi"]},
    {"slug": "ptt", "abbr": "PTT", "short": "PTT A.Ş. Genel Müdürlüğü", "primary": "#1D4ED8", "accent": "#FACC15", "icon": "mail", "photo_theme": "kamu_resmi",
     "keywords": ["ptt", "posta ve telgraf"]},
    {"slug": "afad", "abbr": "AFAD", "short": "AFAD Başkanlığı", "primary": "#C2410C", "accent": "#FDE047", "icon": "shield", "photo_theme": "savunma_enerji",
     "keywords": ["afad", "afet ve acil durum"]},
    {"slug": "diyanet", "abbr": "DİB", "short": "Diyanet İşleri Başkanlığı", "primary": "#065F46", "accent": "#F5B82E", "icon": "star", "photo_theme": "kamu_resmi",
     "keywords": ["diyanet işleri", "diyanet isleri", "müftülük", "kuran kursu"]},
    {"slug": "yok", "abbr": "YÖK", "short": "Yükseköğretim Kurulu (YÖK)", "primary": "#1E3A8A", "accent": "#F5B82E", "icon": "grad", "photo_theme": "egitim",
     "keywords": ["yükseköğretim kurulu", "yök"]},
    {"slug": "sayistay", "abbr": "SAYIŞTAY", "short": "T.C. Sayıştay Başkanlığı", "primary": "#7F1D1D", "accent": "#F5B82E", "icon": "scale", "photo_theme": "adalet_mevzuat",
     "keywords": ["sayıştay", "sayistay"]},
    {"slug": "yargitay", "abbr": "YARGITAY", "short": "T.C. Yargıtay Başkanlığı", "primary": "#7F1D1D", "accent": "#F5B82E", "icon": "scale", "photo_theme": "adalet_mevzuat",
     "keywords": ["yargıtay", "yargitay", "danıştay", "danistay", "anayasa mahkemesi", "hsk"]},
    {"slug": "tuik", "abbr": "TÜİK", "short": "Türkiye İstatistik Kurumu", "primary": "#1E40AF", "accent": "#38BDF8", "icon": "chart", "photo_theme": "bilisim",
     "keywords": ["tüik", "tuik", "istatistik kurumu"]},
    {"slug": "dhmi", "abbr": "DHMİ", "short": "Devlet Hava Meydanları İşletmesi", "primary": "#0369A1", "accent": "#F5B82E", "icon": "compass", "photo_theme": "kamu_resmi",
     "keywords": ["dhmi", "devlet hava meydanları", "sivil havacılık", "shgm"]},
    {"slug": "kgm", "abbr": "KGM", "short": "Karayolları Genel Müdürlüğü", "primary": "#B45309", "accent": "#FFFFFF", "icon": "compass", "photo_theme": "kamu_resmi",
     "keywords": ["karayolları genel", "karayollari genel", "kgm"]},
    {"slug": "tkgm", "abbr": "TKGM", "short": "Tapu ve Kadastro Genel Müdürlüğü", "primary": "#991B1B", "accent": "#F5B82E", "icon": "building", "photo_theme": "kamu_resmi",
     "keywords": ["tapu ve kadastro", "tkgm"]},
    {"slug": "ssb", "abbr": "SSB", "short": "Savunma Sanayii Başkanlığı", "primary": "#0F172A", "accent": "#EF4444", "icon": "shield", "photo_theme": "bilisim",
     "keywords": ["savunma sanayii", "aselsan", "tusaş", "roketsan", "havelsan"]},
    {"slug": "finans_kurul", "abbr": "BDDK/SPK", "short": "Finans & Denetim Kurulu", "primary": "#1E3A8A", "accent": "#F5B82E", "icon": "chart", "photo_theme": "kamu_resmi",
     "keywords": ["bddk", "spk", "merkez bankası", "tcmb", "tmsf", "rekabet kurumu", "epdk", "btk", "rtük"]},

    # --- 4 AKILLI YEDEK KURUM KATEGORİSİ ---
    {"slug": "universite", "abbr": "ÜNİVERSİTE", "short": "Devlet Üniversitesi", "primary": "#1E3A8A", "accent": "#60A5FA", "icon": "grad", "photo_theme": "egitim",
     "keywords": ["üniversitesi", "universitesi", "rektörlüğü", "rektorlugu", "enstitüsü"]},
    {"slug": "belediye", "abbr": "BELEDİYE", "short": "Belediye Başkanlığı", "primary": "#0F766E", "accent": "#F5B82E", "icon": "building", "photo_theme": "belediye_sehir",
     "keywords": ["belediye başkanlığı", "belediyesi", "büyükşehir", "buyuksehir", "il özel idaresi", "aski", "iski", "izsu"]},
    {"slug": "valilik", "abbr": "T.C. İDARE", "short": "Valilik / Kaymakamlık", "primary": "#991B1B", "accent": "#F5B82E", "icon": "star", "photo_theme": "kamu_resmi",
     "keywords": ["valiliği", "valiligi", "kaymakamlığı", "kaymakamligi", "sosyal yardımlaşma"]},
    {"slug": "tc_genel", "abbr": "T.C. KAMU", "short": "T.C. Resmi Kamu Kurumu", "primary": "#B91C1C", "accent": "#F5B82E", "icon": "star", "photo_theme": "kamu_resmi",
     "keywords": []},
]

_ICON_PATHS: Dict[str, str] = {
    "shield": '<path d="M12 2L4 5v6.09c0 5.05 3.41 9.76 8 10.91 4.59-1.15 8-5.86 8-10.91V5l-8-3z"/>',
    "scale": '<path d="M12 3v18M5 7h14M7 7l-3 7h6L7 7zm10 0l-3 7h6l-3-7zM8 21h8"/>',
    "medical": '<path d="M19 3H5a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2V5a2 2 0 00-2-2zm-2 11h-3v3h-4v-3H7v-4h3V7h4v3h3v4z"/>',
    "book": '<path d="M4 19.5A2.5 2.5 0 016.5 17H20M6.5 2H20v20H6.5A2.5 2.5 0 014 19.5v-15A2.5 2.5 0 016.5 2z"/>',
    "star": '<path d="M12 2l2.9 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l7.1-1.01L12 2z"/>',
    "chart": '<path d="M3 3v18h18M7 16v-4M12 16V8M17 16v-7"/>',
    "building": '<path d="M3 21h18M5 21V7l7-4 7 4v14M9 9h2m2 0h2M9 13h2m2 0h2M9 17h6"/>',
    "leaf": '<path d="M11 20A7 7 0 019.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10zM2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/>',
    "compass": '<circle cx="12" cy="12" r="9"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/>',
    "users": '<path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 00-3-3.87M16 3.13a4 4 0 010 7.75"/>',
    "cpu": '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 014 10 15.3 15.3 0 01-4 10 15.3 15.3 0 01-4-10 15.3 15.3 0 014-10z"/>',
    "bolt": '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
    "anchor": '<circle cx="12" cy="5" r="3"/><path d="M12 22V8M5 12H2a10 10 0 0020 0h-3"/>',
    "award": '<circle cx="12" cy="8" r="6"/><path d="M15.477 12.89L17 22l-5-3-5 3 1.523-9.11"/>',
    "drop": '<path d="M12 2.69l5.66 5.66a8 8 0 11-11.31 0z"/>',
    "mail": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M22 6l-10 7L2 6"/>',
    "grad": '<path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/>',
}


def build_crest_svg(profile: Dict[str, Any]) -> str:
    """Kurum için 2x retina netliğinde yuvarlak T.C. kurumsal arma SVG üretir."""
    primary = profile.get("primary", "#B91C1C")
    accent = profile.get("accent", "#F5B82E")
    abbr = str(profile.get("abbr", "T.C."))[:10]
    icon_svg = _ICON_PATHS.get(profile.get("icon", "star"), _ICON_PATHS["star"])
    font_size = 15 if len(abbr) <= 4 else (12 if len(abbr) <= 7 else 10)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" width="120" height="120">
  <defs>
    <radialGradient id="g_{profile['slug']}" cx="35%" cy="25%" r="75%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="100%" stop-color="#e2e8f0"/>
    </radialGradient>
  </defs>
  <circle cx="60" cy="60" r="57" fill="url(#g_{profile['slug']})" stroke="{accent}" stroke-width="4.5"/>
  <circle cx="60" cy="60" r="50" fill="{primary}" stroke="#ffffff" stroke-width="2"/>
  <circle cx="60" cy="60" r="44" fill="none" stroke="{accent}" stroke-width="1" stroke-dasharray="3 3" opacity="0.75"/>
  <g transform="translate(41, 24) scale(1.58)" fill="none" stroke="#ffffff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
    {icon_svg}
  </g>
  <rect x="14" y="72" width="92" height="24" rx="12" fill="#071124" fill-opacity="0.90" stroke="{accent}" stroke-width="1.2"/>
  <text x="60" y="88" text-anchor="middle" fill="#ffffff" font-family="Inter,Segoe UI,Arial,sans-serif" font-weight="800" font-size="{font_size}" letter-spacing="0.4">{abbr}</text>
</svg>"""


def _read_logo_file(slug: str) -> Optional[tuple]:
    if not CUSTOM_LOGO_DIR.exists():
        return None
    for ext, mime in [(".png", "image/png"), (".webp", "image/webp"), (".svg", "image/svg+xml"), (".jpg", "image/jpeg")]:
        cand = CUSTOM_LOGO_DIR / f"{slug}{ext}"
        if cand.exists() and cand.stat().st_size > 100:
            b64 = base64.b64encode(cand.read_bytes()).decode("ascii")
            return f"data:{mime};base64,{b64}", f"custom_file:{cand.name}"
    return None


def resolve_institution_brand(
    institution: Optional[str],
    title: Optional[str] = "",
    force_slug: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Kurum adı/başlık (veya force_slug) üzerinden marka profilini ve logo data URI'sini döndürür.
    """
    matched = INSTITUTION_REGISTRY[-1]  # fallback: tc_genel
    if force_slug:
        for item in INSTITUTION_REGISTRY:
            if item["slug"] == force_slug:
                matched = item
                break
    else:
        haystack = _tr_norm(f"{institution or ''} {title or ''}")
        for item in INSTITUTION_REGISTRY[:-1]:
            if any(kw in haystack for kw in item["keywords"]):
                matched = item
                break

    custom = _read_logo_file(matched["slug"])
    if custom:
        logo_data_uri, logo_source = custom
    else:
        svg_str = build_crest_svg(matched)
        logo_data_uri = "data:image/svg+xml;base64," + base64.b64encode(svg_str.encode("utf-8")).decode("ascii")
        logo_source = "vector_svg"

    return {
        "slug": matched["slug"],
        "abbr": matched["abbr"],
        "short_name": matched["short"],
        "primary_color": matched["primary"],
        "accent_color": matched["accent"],
        "photo_theme": matched["photo_theme"],
        "logo_data_uri": logo_data_uri,
        "logo_source": logo_source,
    }


def export_logo_registry_json() -> List[Dict[str, Any]]:
    """Patron Paneli canlı önizleme editörü için kurum logo kütüphanesini JSON olarak dışa aktarır."""
    CUSTOM_LOGO_DIR.mkdir(parents=True, exist_ok=True)
    out_list = []
    for item in INSTITUTION_REGISTRY:
        resolved = resolve_institution_brand(item["short"], "", force_slug=item["slug"])
        out_list.append({
            "slug": item["slug"],
            "abbr": item["abbr"],
            "short_name": item["short"],
            "primary_color": item["primary"],
            "accent_color": item["accent"],
            "photo_theme": item["photo_theme"],
            "keywords": item["keywords"],
            "logo_data_uri": resolved["logo_data_uri"],
            "logo_source": resolved["logo_source"],
        })
    payload = {"total": len(out_list), "institutions": out_list}
    raw = json.dumps(payload, ensure_ascii=False, indent=2)
    for folder in [ROOT_DIR / "website" / "data", ROOT_DIR / "docs" / "data"]:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "institution_logos.json").write_text(raw, encoding="utf-8")
    return out_list


if __name__ == "__main__":
    items = export_logo_registry_json()
    print(f"✅ Kurum logo kütüphanesi dışa aktarıldı: {len(items)} kurumsal profil.")
