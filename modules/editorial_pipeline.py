"""
Kamu Personel Rehberi — 5 Ajanlı Otonom AI Haber Merkezi & Görsel Pipeline'ı
=============================================================================
Mimari:
  1. ArticleFetcherAgent   -> Resmi kaynak URL'lerinden tam metni çeker, mükerrerleri eler.
  2. EditorialWriterAgent  -> LLM (NVIDIA Nemotron-3-Ultra-550B / Groq) veya yapılandırılmış
                              editoryal motorla 400-650 kelimelik özgün Türkçe haber üretir.
  3. VisualCuratorAgent    -> Pexels API veya Küratörlü Tematik Stok Görsel Kütüphanesi'nden
                              fotoğraf çekip çok katmanlı karartma + hafif blur + taşmayan
                              tipografi ile profesyonel 1200x675 WebP kapak üretir.
  4. QualityGateAgent      -> Kelime sayısı, halüsinasyon (yanlış isim), kesik başlık, kesik metin
                              ([...]), encoding, kopya URL ve görsel denetimi yapar.
  5. Çıktı                 -> website/data/editorial_news.json & docs/data/editorial_news.json
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import unicodedata
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
from bs4 import BeautifulSoup

try:
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 "
        "(KamuPersonelRehberi-EditorialBot/2.0)"
    ),
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.7",
}

TR_SLUG_MAP = str.maketrans({
    "ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g", "ı": "i", "İ": "i",
    "ö": "o", "Ö": "o", "ş": "s", "Ş": "s", "ü": "u", "Ü": "u",
    "â": "a", "Â": "a", "î": "i", "Î": "i", "û": "u", "Û": "u",
})

CATEGORY_THEMES = {
    "ATAMA_KADRO": {
        "label": "Atama & Kadro",
        "pexels_query": "education classroom university architecture",
        "stock_theme": "egitim",
    },
    "SINAV_KPSS": {
        "label": "KPSS & Sınavlar",
        "pexels_query": "exam study library desk notebook",
        "stock_theme": "sinav_kpss",
    },
    "MEVZUAT_MAAS": {
        "label": "Mevzuat & Özlük",
        "pexels_query": "courthouse law architecture government",
        "stock_theme": "adalet_mevzuat",
    },
    "RESMI_HABER": {
        "label": "Resmi Duyuru",
        "pexels_query": "government building architecture ankara",
        "stock_theme": "kamu_resmi",
    },
    "REHBER": {
        "label": "Kariyer Rehberi",
        "pexels_query": "modern office notebook desk workspace",
        "stock_theme": "kamu_resmi",
    },
}

DEFAULT_PATRON_CONFIG: Dict[str, Any] = {
    "version": "1.0",
    "agents_enabled": {
        "fetcher": True,
        "editor": True,
        "visual": True,
        "qa": True,
        "publisher": True,
        "briefing": True,
    },
    "editor_settings": {
        "nvidia_model": "nvidia/nemotron-3-ultra-550b-a55b",
        "min_word_count": 300,
        "max_articles_per_run": 35,
        "extra_instructions": "",
    },
    "cover_settings": {
        "use_stock_library": True,
        "blur_radius": 2.2,
        "scrim_strength": 0.86,
        "show_domain_watermark": True,
    },
    "hidden_news_slugs": [],
    "featured_news_slugs": [],
}


def load_patron_config() -> Dict[str, Any]:
    cfg_path = ROOT_DIR / "website" / "data" / "patron_config.json"
    cfg = json.loads(json.dumps(DEFAULT_PATRON_CONFIG))
    if cfg_path.exists():
        try:
            loaded = json.loads(cfg_path.read_text(encoding="utf-8"))
            for section in ("agents_enabled", "editor_settings", "cover_settings"):
                if isinstance(loaded.get(section), dict):
                    cfg[section].update(loaded[section])
            for key in ("hidden_news_slugs", "featured_news_slugs"):
                if isinstance(loaded.get(key), list):
                    cfg[key] = loaded[key]
        except Exception as e:
            print(f"⚠️ patron_config.json okuma uyarısı: {e}")
    return cfg


def classify_visual_topic(title: str, institution: str = "", category: str = "") -> Tuple[str, str]:
    """Haber/rehber metnine göre diskteki 16 gerçek stok kütüphanesi klasörüne (stock_theme, rozet_etiketi) döner."""
    hay = f"{title} {institution} {category}".lower()

    if any(k in hay for k in ["kpss", "ösym", "tus", "yds", "ydts", "yks", "bursluluk", "sınav", "ekpss", "ales", "puan", "hmgs", "dus", "eus", "tercih"]):
        return "sinav_kpss", "KPSS & SINAV"
    if any(k in hay for k in ["asgari ücret", "emekli", "emeklilik", "maaş", "zam", "enflasyon", "tüik", "bütçe", "vergi", "sgk", "bağ-kur", "prim", "hazine", "maliye", "ikramiye", "ekonomi", "tazminat", "banka", "promosyon"]):
        return "ekonomi_maliye", "EKONOMİ & MALİYE"
    if any(k in hay for k in ["meb", "millî eğitim", "milli eğitim", "okul", "öğrenci", "öğretmen", "pisa", "üniversite", "yök", "akademik", "eğitim"]):
        return "egitim", "EĞİTİM & MEB"
    if any(k in hay for k in ["toki", "konut", "kentsel", "anahtar teslim", "deprem konut", "sosyal konut", "lojman"]):
        return "konut_toki", "TOKİ & KONUT"
    if any(k in hay for k in ["sağlık", "hastane", "doktor", "hemşire", "tıp", "ilaç", "aşı"]):
        return "saglik", "SAĞLIK & KAMU"
    if any(k in hay for k in ["trafik", "otoyol", "kolluk", "polis", "emniyet", "jandarma", "bekçi", "içişleri", "icisleri", "güvenlik", "siber suç"]):
        return "emniyet_guvenlik", "EMNİYET & KOLLUK"
    if any(k in hay for k in ["tsk", "askeri", "savunma", "msb", "kızılelma", "sahil güvenlik", "subay", "astsubay"]):
        return "savunma_tsk", "SAVUNMA & TSK"
    if any(k in hay for k in ["enerji", "sanayi", "petrol", "doğalgaz", "elektrik", "nükleer", "maden", "üretim"]):
        return "enerji_sanayi", "ENERJİ & SANAYİ"
    if any(k in hay for k in ["ulaştırma", "demiryolu", "tcdd", "havalimanı", "metro", "köprü", "karayolu", "denizcilik"]):
        return "ulastirma_altyapi", "ULAŞTIRMA & ALTYAPI"
    if any(k in hay for k in ["afad", "deprem", "afet", "acil durum", "kurtarma"]):
        return "afad_acil", "AFAD & ACİL"
    if any(k in hay for k in ["tarım", "orman", "çiftçi", "hayvancılık", "su işleri", "dsi"]):
        return "tarim_orman", "TARIM & ORMAN"
    if any(k in hay for k in ["cop31", "iklim", "çevre", "ekosistem", "sıfır atık", "şehircilik"]):
        return "iklim_cevre", "İKLİM & ÇEVRE"
    if any(k in hay for k in ["belediye", "zabıta", "itfaiye", "yerel yönetim", "mahalli", "valilik", "valiliği", "büyükşehir"]):
        return "belediye_sehir", "YEREL YÖNETİM"
    if any(k in hay for k in ["bilişim", "yazılım", "dijital", "siber", "teknoloji", "yapay zeka"]):
        return "bilisim", "BİLİŞİM & TEKNOLOJİ"
    if any(k in hay for k in ["kanun", "mevzuat", "657", "4/b", "arabulucu", "çsgb", "tanıklık", "mahkeme", "danıştay", "yargıtay", "aym", "anayasa", "sayıştay", "adalet", "tbmm", "meclis", "yönetmelik", "kararname", "genelge", "özlük", "disiplin"]):
        return "adalet_mevzuat", "MEVZUAT & YARGI"
    return "kamu_resmi", "RESMİ GÜNDEM"


def slugify(text: str, max_len: int = 72) -> str:
    text = re.sub(r"[^\w\s-]", " ", (text or "").translate(TR_SLUG_MAP).lower())
    text = re.sub(r"[\s_-]+", "-", text).strip("-")
    if len(text) > max_len:
        text = text[:max_len].rsplit("-", 1)[0]
    return text or "haber"


def strip_emojis(text: str) -> str:
    return re.sub(
        r"[\U00010000-\U0010ffff\u2600-\u27bf\ufe0f]+", "", text or ""
    ).strip()


def clean_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def sanitize_headline(text: str, max_len: int = 110) -> str:
    """Kesik tırnakları, yazım bozukluklarını veya aşırı uzun cümleleri temiz Türkçe başlığa dönüştürür."""
    t = clean_whitespace(strip_emojis(text)).replace("[...]", "").replace("Açladı", "Açıkladı").replace("açladı", "açıkladı").strip(" ,;-:….")
    if len(t) > max_len:
        cut = t[:max_len]
        for sep in (". ", ": ", " — ", " - "):
            idx = cut.rfind(sep)
            if idx >= 40:
                t = cut[:idx].strip(" ,;-:")
                break
        else:
            t = cut.rsplit(" ", 1)[0].strip(" ,;-:")
    # Tek kalan çift tırnağı kapat
    if t.count('"') % 2 == 1:
        t = t.replace('"', "")
    return t.rstrip("….")


# =============================================================================
# 1. MUHABİR AJANI — Tam Metin Çekme & Tekilleştirme
# =============================================================================
class ArticleFetcherAgent:
    """Resmi kaynak URL'lerinden tam haber metnini çeker ve mükerrerleri ayıklar."""

    def __init__(self, timeout: int = 10):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.timeout = timeout

    @staticmethod
    def _title_tokens(title: str) -> set:
        from modules.content_hygiene import tr_lower

        low = tr_lower(strip_emojis(title or ""))
        low = low.replace("türkiye şeker fabrikaları", "türkşeker").replace("turkiye seker fabrikalari", "türkşeker")
        low = low.replace("sağlık bakanlığının", "sağlık bakanlığı").replace("millî eğitim", "milli eğitim")
        stop = {"ile", "için", "icin", "olan", "olarak", "dair", "hakkında", "hakkinda", "yılı", "yili", "göre", "gore", "tüm", "tum", "yeni", "işte", "iste", "resmi", "kamu", "veya"}
        toks = set()
        for w in re.findall(r"[a-z0-9çğıöşü]+", low):
            if len(w) >= 3 and w not in stop:
                toks.add(w)
            elif w.isdigit():
                toks.add(w)
        return toks

    @staticmethod
    def _item_richness(item: Dict[str, Any]) -> int:
        return len(str(item.get("content") or "")) + len(str(item.get("summary") or "")) + (40 if ".gov.tr" in str(item.get("source_url") or "") else 0)

    def deduplicate(self, raw_news: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        seen_urls = set()
        seen_titles = set()
        unique_items: List[Dict[str, Any]] = []
        unique_tokens: List[set] = []

        # Önce daha zengin/resmî kaynaklı öğeleri öne almadan sırayı koru; çakışma halinde daha detaylıyı tut
        for item in raw_news:
            url = (item.get("source_url") or "").strip().rstrip("/")
            title_clean = strip_emojis(item.get("title") or "").replace("[...]", "").strip()
            title_norm = re.sub(r"\W+", "", title_clean.lower())[:60]
            if url and url in seen_urls:
                continue
            if title_norm and title_norm in seen_titles:
                continue

            cur_toks = self._title_tokens(title_clean)
            dup_idx: Optional[int] = None
            if cur_toks:
                cur_nums = {t for t in cur_toks if t.isdigit() and len(t) >= 2 and t not in ("2026", "2027", "2025")}
                for idx, prev_toks in enumerate(unique_tokens):
                    union = len(cur_toks | prev_toks)
                    if not union:
                        continue
                    jac = len(cur_toks & prev_toks) / union
                    prev_nums = {t for t in prev_toks if t.isdigit() and len(t) >= 2 and t not in ("2026", "2027", "2025")}
                    same_entity_num = bool(
                        cur_nums and cur_nums == prev_nums
                        and len(cur_toks & prev_toks) >= 2
                        and ("türkşeker" in (cur_toks & prev_toks) or jac >= 0.45)
                    )
                    if jac >= 0.68 or same_entity_num:
                        dup_idx = idx
                        break

            item_copy = dict(item)
            item_copy["clean_title"] = title_clean

            if dup_idx is not None:
                # Mevcut kayıttan daha detaylıysa güncelle
                if self._item_richness(item_copy) > self._item_richness(unique_items[dup_idx]):
                    unique_items[dup_idx] = item_copy
                    unique_tokens[dup_idx] = cur_toks
                    if url:
                        seen_urls.add(url)
                    if title_norm:
                        seen_titles.add(title_norm)
                continue

            if url:
                seen_urls.add(url)
            if title_norm:
                seen_titles.add(title_norm)
            unique_items.append(item_copy)
            unique_tokens.append(cur_toks)
        return unique_items

    def fetch_full_text(self, url: str) -> str:
        """Resmi kurum haber sayfasından ana metin paragraflarını çıkarır (Türkçe encoding ve SSL yedekli)."""
        if not url or not url.startswith("http"):
            return ""
        if url.lower().split("?")[0].endswith(".pdf"):
            return ""
        try:
            try:
                resp = self.session.get(url, timeout=self.timeout, allow_redirects=True)
            except requests.exceptions.SSLError:
                resp = self.session.get(url, timeout=self.timeout, allow_redirects=True, verify=False)
            if resp.status_code != 200:
                return ""
            raw_bytes = resp.content
            try:
                html = raw_bytes.decode("utf-8-sig")
            except UnicodeDecodeError:
                hdr_ct = (resp.headers.get("Content-Type") or "").lower()
                if "iso-8859-9" in hdr_ct or "windows-1254" in hdr_ct or ".gov.tr" in url.lower():
                    html = raw_bytes.decode("windows-1254", errors="replace")
                else:
                    html = raw_bytes.decode("windows-1254", errors="replace")

            soup = BeautifulSoup(html, "html.parser")
            for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form", "noscript"]):
                tag.decompose()

            container = (
                soup.find("article")
                or soup.find("div", class_=re.compile(r"(content|detail|haber|news|body|text|icerik|duyuru)", re.I))
                or soup.find("main")
                or soup.body
            )
            if not container:
                return ""

            paragraphs = []
            for p in container.find_all(["p", "li"]):
                txt = clean_whitespace(p.get_text(" "))
                if len(txt) >= 45 and not any(
                    noise in txt.lower()
                    for noise in ["çerez", "cookie", "tüm hakları saklıdır", "paylaş", "yazdır", "geri dön", "abone ol", "whatsapp kanal"]
                ):
                    paragraphs.append(txt)

            seen_p = set()
            final_p = []
            for p in paragraphs:
                key = p[:80].lower()
                if key not in seen_p:
                    seen_p.add(key)
                    final_p.append(p)

            return "\n\n".join(final_p[:14])
        except Exception:
            return ""


# =============================================================================
# 2. EDİTÖR / YAZAR AJANI — NVIDIA NIM 550B + Halüsinasyon Koruması
# =============================================================================
class EditorialWriterAgent:
    """
    Ham resmi bülteni veya özel konuyu özgün, alt başlıklı, 400-650 kelimelik
    Türkçe habere dönüştürür.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        env_path = ROOT_DIR / ".env"
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                if "=" in line and not line.strip().startswith("#"):
                    k, v = line.split("=", 1)
                    k, v = k.strip(), v.strip().strip('"').strip("'")
                    if k and v and k not in os.environ:
                        os.environ[k] = v

        self.config = config or load_patron_config()
        ed_cfg = self.config.get("editor_settings", {})
        self.nvidia_key = os.getenv("NVIDIA_API_KEY", "").strip()
        self.nvidia_model = (ed_cfg.get("nvidia_model") or os.getenv("NVIDIA_MODEL") or "nvidia/nemotron-3-ultra-550b-a55b").strip()
        self.groq_key = os.getenv("GROQ_API_KEY", "").strip()
        self.groq_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()
        self.extra_instructions = (ed_cfg.get("extra_instructions") or "").strip()

    @property
    def has_llm(self) -> bool:
        return bool(self.nvidia_key or self.groq_key)

    def _call_llm(self, prompt: str) -> Optional[str]:
        sys_msg = (
            "Sen deneyimli bir Türk kamu personeli ve mevzuat editörüsün. "
            "Resmi kurum duyurularını adayların kolayca anlayacağı, %100 özgün, "
            "tarafsız, doğrulanmış ve akıcı Türkçe haber makalesi olarak yazarsın. "
            "KRİTİK KURAL 1: Başlıkta veya kaynak metinde geçen kişi isimlerini ve makam sahiplerini ASLA değiştirme; "
            "eğitim hafızandan eski bakan veya başkan adı yazma (örneğin başlıkta 'Duran' geçiyorsa kesinlikle 'Fahrettin Altun' yazma). "
            "KRİTİK KURAL 2: Uydurma tarih, sayı veya şart ekleme; yalnızca verilen kaynak metne ve genel kamu mevzuatına dayan. "
            "Çıktıyı sadece saf HTML gövdesi olarak ver (markdown ```html kullanma)."
        )
        if self.extra_instructions:
            sys_msg += f" YÖNETİCİ TALİMATI: {self.extra_instructions}"

        endpoints = []
        if self.nvidia_key:
            endpoints.append((
                "NVIDIA NIM",
                "https://integrate.api.nvidia.com/v1/chat/completions",
                self.nvidia_key,
                self.nvidia_model,
            ))
        if self.groq_key:
            endpoints.append((
                "Groq Cloud",
                "https://api.groq.com/openai/v1/chat/completions",
                self.groq_key,
                self.groq_model,
            ))

        for name, url, api_key, model in endpoints:
            try:
                body: Dict[str, Any] = {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": sys_msg},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.4,
                    "max_tokens": 1600,
                }
                if name == "NVIDIA NIM":
                    body["chat_template_kwargs"] = {"enable_thinking": False}
                r = requests.post(
                    url,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json=body,
                    timeout=45,
                )
                if r.status_code == 200:
                    text = (r.json()["choices"][0]["message"].get("content") or "").strip()
                    text = re.sub(r"^```(?:html)?\s*", "", text, flags=re.I)
                    text = re.sub(r"\s*```$", "", text)
                    if text:
                        return text.strip()
            except Exception as e:
                print(f"  ⚠️ {name} LLM çağrısı başarısız: {e}")
        return None

    def _extract_headline_and_clean(self, raw_title: str, llm_html: str) -> Tuple[str, str]:
        headline = raw_title
        # İlk satırda <!-- HEADLINE: ... --> varsa al
        m = re.match(r"^\s*<!--\s*HEADLINE:\s*(.+?)\s*-->\s*", llm_html, flags=re.I | re.S)
        if m:
            candidate = sanitize_headline(m.group(1), max_len=105)
            if len(candidate) >= 15:
                headline = candidate
            llm_html = llm_html[m.end():].strip()
        elif len(raw_title) > 105 or raw_title.count('"') % 2 == 1:
            # Kesik RSS başlığı yerine ilk temiz <h2> başlığını kullan
            soup = BeautifulSoup(llm_html, "html.parser")
            h2 = soup.find("h2")
            if h2:
                h2_txt = sanitize_headline(h2.get_text(" "), max_len=105)
                if len(h2_txt) >= 18:
                    headline = h2_txt
        headline = sanitize_headline(headline, max_len=105)
        return headline, llm_html

    @staticmethod
    def _build_contextual_internal_links(headline: str, category: str, institution: str = "") -> List[Tuple[str, str, str]]:
        """Yalnızca sitede doğrulanan rehber, araç ve kategori hublarına bağlamsal iç link listesi döndürür."""
        from modules.content_hygiene import tr_lower

        hay = tr_lower(f"{headline} {institution} {category}")
        links: List[Tuple[str, str, str]] = []

        def _add(url: str, label: str, desc: str) -> None:
            if all(existing[0] != url for existing in links):
                links.append((url, label, desc))

        if any(k in hay for k in ("kpss", "ösym", "osym", "yerleştirme", "tercih", "tus", "dus", "eus", "ales", "yds", "hmgs", "dhbt", "ekpss")):
            _add("/araclar/kpss-puan-hesaplama/", "KPSS Puan Hesaplama Robotu", "GY/GK netleriyle P3, P93 ve P94 puanınızı hesaplayın.")
            _add("/rehber/osym-merkezi-atama-tercih-stratejisi-ve-nitelik-kodlari/", "ÖSYM Merkezi Atama ve Nitelik Kodları Rehberi", "Tercih sırası, 3001/4001/7000 kodları ve dikkat edilecek noktalar.")
            _add("/rehber/kpss-puan-turleri-p3-p93-p94-hangi-kadrolar/", "KPSS Puan Türleri (P3, P93, P94)", "Hangi puan türünün hangi kamu kadrolarında kullanıldığını görün.")

        if any(k in hay for k in ("sağlık bakanlığı", "saglik bakanligi", "yhgm", "38 bin", "8.939", "dhy", "devlet hizmeti", "hemşire", "hekim")):
            _add("/rehber/saglik-bakanligi-personel-ve-isci-alimi-rehberi/", "Sağlık Bakanlığı Personel ve İşçi Alımı Rehberi", "4/B sözleşmeli sağlık personeli ve 4/D sürekli işçi alım esasları.")
            _add("/kategori/sozlesmeli-personel/", "Güncel Sözleşmeli Personel (4/B) İlanları", "Başvurusu süren tüm sözleşmeli kamu pozisyonları.")
            _add("/araclar/4b-kadro-ve-bekleme-suresi/", "4/B 3+1 Kadro ve 1 Yıl Bekleme Hesaplayıcı", "Sözleşmeli statüde kadroya geçiş ve fesih sonrası bekleme tarihini hesaplayın.")

        if any(k in hay for k in ("4/b", "sözleşmeli", "sozlesmeli", "45/a")):
            _add("/araclar/4b-kadro-ve-bekleme-suresi/", "4/B 3+1 Kadro ve Bekleme Süresi Aracı", "Sözleşmeden kadroya geçiş tarihini ve 1 yıl kısıtını kontrol edin.")
            _add("/rehber/2026-kpss-4b-sozlesmeli-personel-alim-sartlari/", "2026 KPSS 4/B Sözleşmeli Alım Şartları", "Puan, belge ve özel nitelik kriterleri.")
            _add("/rehber/sozlesmeli-personelden-kadroya-gecis-haklari-ve-tayin/", "4/B Kadroya Geçiş ve Tayin Hakları", "3+1 yıl sonrası özlük, izin ve yer değiştirme kuralları.")

        if any(k in hay for k in ("işçi", "isci", "işkur", "iskur", "4/d", "typ", "iup", "türkşeker", "kıyı emniyeti")):
            _add("/rehber/iskur-kamu-isci-alimi-basvuru-rehberi/", "İŞKUR 4/D Kamu İşçi Alımı Başvuru Rehberi", "e-Şube başvurusu, ikamet şartı ve noter kurası süreci.")
            _add("/araclar/emekli-ikramiyesi-ve-kidem-tazminati/", "Kıdem ve İhbar Tazminatı Hesaplama", "4/D sürekli işçiler için 1475/4857 sayılı kanun hesabı.")
            _add("/kategori/surekli-isci-alimlari/", "Güncel Sürekli İşçi Alım İlanları", "Açık kamu işçisi kadrolarını inceleyin.")

        if any(k in hay for k in ("maaş", "maas", "zam", "enflasyon", "emekli", "ikramiye", "sgk", "ücret", "ucret", "lojman", "kira", "asgari ücret", "promosyon", "tazminat")):
            _add("/araclar/memur-maas-hesaplama/", "2027 Memur Maaş ve Zam Hesaplama Robotu", "Unvan, derece ve enflasyon senaryosuna göre tahmini net maaş.")
            _add("/araclar/emekli-ikramiyesi-ve-kidem-tazminati/", "Memur Emekli İkramiyesi Hesaplayıcı", "Hizmet yılına göre 5434/5510 ikramiye tutarı.")
            _add("/araclar/derece-kademe-hesaplama/", "657 DMK Derece ve Kademe Hesaplama", "Öğrenim durumu ve hizmet süresine göre derece-kademe.")
            _add("/rehber/2026-memur-ve-sozlesmeli-personel-maas-hesaplama-rehberi/", "Memur ve Sözleşmeli Maaş Rehberi", "Katsayılar, ek ödeme ve vergi dilimi etkisi.")

        if any(k in hay for k in ("öğretmen", "ogretmen", "meb", "yök", "yok", "üniversite", "universite", "akademik", "araştırma görevlisi", "öğretim üyesi")):
            _add("/kategori/akademik-kadrolar/", "Güncel Akademik Kadro İlanları", "Üniversitelerin öğretim elemanı ve araştırma görevlisi duyuruları.")
            _add("/rehber/universite-4b-personel-ve-akademik-kadro-basvuru-rehberi/", "Üniversite ve Akademik Kadro Başvuru Rehberi", "ALES/YDS ve ön değerlendirme aşamaları.")
            _add("/araclar/derece-kademe-hesaplama/", "Derece ve Kademe Hesaplama Aracı", "657 DMK kapsamındaki ilerleme ve ek gösterge kontrolü.")

        if any(k in hay for k in ("uzman yardımcısı", "uzman yardımcılığı", "müfettiş", "denetçi", "kariyer kapısı", "memur alım")):
            _add("/rehber/kariyer-kapisi-basvuru-rehberi-adim-adim/", "Kariyer Kapısı Başvuru Rehberi", "e-Devlet üzerinden eksiksiz başvuru adımları.")
            _add("/kategori/memur-alimlari/", "Güncel Memur Alım İlanları", "Açık A ve B grubu memuriyet kadroları.")
            _add("/rehber/657-devlet-memurlari-kanunu-genel-basvuru-sartlari/", "657 DMK Genel Başvuru Şartları", "Yaş, askerlik, öğrenim ve güvenlik soruşturması esasları.")

        # Her zaman en az 3 alakalı bağlantı garantile
        defaults = [
            ("/ilanlar/", "Güncel Kamu İlanları Dizini", "İllere, kurumlara ve mezuniyet düzeyine göre tüm açık kadrolar."),
            ("/araclar/", "Kamu Hesaplama Araçları Merkezi", "KPSS, memur maaşı, emekli ikramiyesi, 4/B ve derece hesaplayıcıları."),
            ("/rehber/657-devlet-memurlari-kanunu-genel-basvuru-sartlari/", "657 Devlet Memurları Kanunu Şartları", "Kamu alımlarında aranan temel yasal şartlar."),
        ]
        for url, label, desc in defaults:
            if len(links) >= 4:
                break
            _add(url, label, desc)
        return links[:4]

    def write_article(self, item: Dict[str, Any], full_source_text: str) -> Dict[str, Any]:
        from modules.content_hygiene import sanitize_public_source, scrub_competitor_mentions
        from scrapers.content_filter import ContentFilterEngine

        raw_title = scrub_competitor_mentions(item.get("clean_title") or strip_emojis(item.get("title", "")))
        source_name, institution, _ = sanitize_public_source(
            source_name=item.get("source_name") or "",
            institution=item.get("institution") or "",
            source_url=item.get("source_url") or "",
            title=raw_title,
        )
        pub_date = item.get("publish_date_formatted") or "Güncel"
        f_check = ContentFilterEngine.filter_item(
            title=raw_title,
            summary=str(item.get("summary") or ""),
            content=str(item.get("content") or ""),
            institution=institution,
            strict_mode=True,
        )
        category = (
            f_check.category
            if f_check.is_allowed and f_check.category not in ("RESMI_HABER", "PROTOKOL_ELENDI", "ALAKASIZ_ELENDI")
            else str(item.get("category") or "RESMI_HABER")
        )
        internal_links = self._build_contextual_internal_links(raw_title, category, institution)

        source_context = scrub_competitor_mentions(
            full_source_text.strip() or clean_whitespace(item.get("summary") or item.get("content") or raw_title)
        )
        if self.has_llm and len(raw_title) >= 12:
            links_hint = "\n".join(f"- {lbl}: {url}" for url, lbl, _ in internal_links[:3])
            prompt = f"""
Aşağıdaki resmi kamu duyurusundan Türkiye'deki kamu personeli ve memur adayları için EN AZ 380, ideal olarak 450-650 kelimelik %100 özgün, akıcı ve bilgilendirici bir Türkçe haber makalesi yaz.

Format Kuralları:
1. İlk satıra mutlaka şu yorumu ekle: <!-- HEADLINE: 6-13 kelimelik, kesiksiz, tam ve profesyonel Türkçe haber başlığı -->
2. Ardından saf HTML gövdesini yaz (yalnızca <h2>, <h3>, <p>, <ul>, <li>, <strong>, <a> kullan; <html>, <body>, <h1> veya markdown kullanma).
3. Ters piramit gazetecilik kullan: ilk paragrafta kim, ne, ne zaman ve nasıl sorularını doğrudan yanıtla. "önemli detaylar netleşti" veya benzeri robotik kalıp cümleleri ASLA kullanma.
4. Konuya özgü en az 3 anlamlı <h2> alt başlığı kullan ve adaylar için somut kontrol adımlarını içeren bir madde listesi (<ul><li>...</li></ul>) ekle.
5. Uygunsa şu doğrulanmış iç sayfalara doğal bağlamsal link ver:
{links_hint}
6. Başlıkta 'Duran' geçiyorsa adını ASLA 'Fahrettin Altun' yazma; kaynak metinde açıkça geçmeyen hiçbir kişi adını, kurum yetkilisini veya atanan ismi ASLA uydurma.
7. Kesinlikle uydurma tarih, saat, kontenjan veya puan ekleme; kesik metin ([...]) asla yazma.
8. Özel/rakip haber veya kariyer sitelerinin (örn. memurlar.net vb.) adını, markasını veya URL bağlantısını ASLA yazma; yalnızca ilgili resmi kamu kurumunu veya 'Kamu Personel Rehberi' ifadesini kullan.

Ham Başlık: {raw_title}
Kategori: {category}
Kurum: {institution}
Tarih: {pub_date}
Resmi Kaynak: {source_name}
Kaynak Metin:
{source_context[:3500]}
"""
            llm_html = self._call_llm(prompt)
            wc = len(BeautifulSoup(llm_html, "html.parser").get_text().split()) if llm_html else 0
            if llm_html and 120 <= wc < 280:
                expand_prompt = f"""
Aşağıdaki Türkçe haber taslağı {wc} kelime ile kısa kaldı. Kaynak metindeki hiçbir gerçeği değiştirmeden ve yeni tarih, saat, puan, kontenjan veya kişi adı uydurmadan metni EN AZ 380-480 kelimeye genişlet.
Mevcut <!-- HEADLINE: ... --> yorumunu koru ve yalnızca saf HTML gövdesini (<h2>, <h3>, <p>, <ul>, <li>, <strong>, <a>) döndür.
Adayların dikkat etmesi gereken resmi süreç detaylarını, pratik kontrol listesini ve mevzuat bağlamını derinleştir. "önemli detaylar netleşti" gibi kalıp cümleler kullanma.

Mevcut Taslak:
{llm_html}

Resmi Kaynak Metin:
{source_context[:2500]}
"""
                expanded_html = self._call_llm(expand_prompt)
                if expanded_html and len(BeautifulSoup(expanded_html, "html.parser").get_text().split()) > wc:
                    llm_html = expanded_html
                    wc = len(BeautifulSoup(llm_html, "html.parser").get_text().split())
            if llm_html and wc >= 280 and "önemli detaylar netleşti" not in llm_html.lower():
                clean_title, clean_body = self._extract_headline_and_clean(raw_title, llm_html)
                clean_title = scrub_competitor_mentions(clean_title)
                clean_body = scrub_competitor_mentions(clean_body)
                lead = BeautifulSoup(clean_body, "html.parser").find("p")
                lead_text = scrub_competitor_mentions(clean_whitespace(lead.get_text(" "))) if lead else clean_title
                return {
                    "headline": clean_title,
                    "meta_description": lead_text[:158],
                    "excerpt": lead_text[:220],
                    "body_html": clean_body,
                    "generated_by": "nvidia_nemotron_550b_agent" if self.nvidia_key else "groq_agent",
                }

        # Kategoriye Özgü Yapılandırılmış Editoryal Fallback (Sıfır Klişe + Doğrulanmış İç Linkler)
        import html as _html_lib

        def _he(val: str) -> str:
            return _html_lib.escape(str(val or ""), quote=True)

        raw_summary = scrub_competitor_mentions(clean_whitespace(item.get("summary") or item.get("content") or ""))
        combined_source = "\n\n".join(x for x in (full_source_text.strip(), raw_summary) if x and len(x) >= 30)
        paragraphs = [p.strip() for p in combined_source.split("\n\n") if len(p.strip()) >= 35]
        dedup_p: List[str] = []
        seen_p_key = set()
        for p in paragraphs:
            k = p[:75].lower()
            if k not in seen_p_key:
                seen_p_key.add(k)
                dedup_p.append(p)
        paragraphs = dedup_p

        if paragraphs and len(" ".join(paragraphs).split()) >= 10:
            clean_title = sanitize_headline(raw_title, max_len=105)
            lead_text = paragraphs[0]
            topic_profiles: Dict[str, Dict[str, Any]] = {
                "ATAMA_KADRO": {
                    "kicker": "Atama, Sınav ve Kadro Özeti",
                    "h2_detail": "Duyuru Metninde Öne Çıkan Başlıklar",
                    "h2_impact": "Adayların Başvuru ve Tercih Sürecinde İzleyeceği Adımlar",
                    "impact_p": (
                        f"{clean_title} başlığıyla duyurulan bu gelişme, merkezi yerleştirme veya kurumsal personel alımlarını "
                        f"takip eden adayların takvim, nitelik kodu ve belge hazırlığını doğrudan ilgilendiriyor. Başvuru veya tercih "
                        f"ekranına girmeden önce ilan metnindeki öğrenim düzeyi, puan türü, mezuniyet tarihi ve özel şartların eksiksiz kontrol edilmesi gerekiyor."
                    ),
                    "checklist": [
                        f"Resmî metni ve varsa nitelik tablolarını {institution} duyuru ekranı ya da ÖSYM AİS üzerinden satır satır inceleyin.",
                        "Mezuniyet belgesi, KPSS/sınav sonuç belgesi ve varsa sertifika geçerlilik tarihlerini son başvuru gününden önce doğrulayın.",
                        "Tercih veya başvuru işlemini tamamladıktan sonra onay belgesini/aday işlem çıktısını mutlaka arşivleyin.",
                    ],
                    "h2_guide": "İlgili Hesaplama Araçları ve Alım Rehberleri",
                },
                "ISCI_SOZLESMELI": {
                    "kicker": "İşçi ve Sözleşmeli İstihdam Özeti",
                    "h2_detail": "Alım ve İstihdam Duyurusunun Kapsamı",
                    "h2_impact": "4/B Sözleşmeli ve 4/D Sürekli İşçi Adayları İçin Kontrol Listesi",
                    "impact_p": (
                        f"{institution} kaynaklı {clean_title} duyurusu; kamu kurumlarında sözleşmeli (4/B) ya da sürekli işçi (4/D) "
                        f"statüsünde çalışmak isteyen adaylar için güncel istihdam çerçevesini ortaya koyuyor. Özellikle ikamet şartı, "
                        f"yaş sınırı, mesleki belge zorunluluğu ve varsa sözleşmeli pozisyondan ayrılış sonrası bekleme süresi başvurunun geçerliliğini belirler."
                    ),
                    "checklist": [
                        "4/D sürekli işçi başvurularında İŞKUR e-Şube kaydınızın aktif ve adres/öğrenim bilgilerinizin güncel olduğundan emin olun.",
                        "4/B sözleşmeli alımlarda aynı anda birden fazla pozisyona başvurma yasağı ve 1 yıl yeniden başvuru kısıtını kontrol edin.",
                        "Kura, belge teslim veya mülakat takvimine dair ek duyurular için ilgili kurumun resmî duyurular bölümünü düzenli takip edin.",
                    ],
                    "h2_guide": "Sözleşmeli ve Kamu İşçisi Rehberleri",
                },
                "OZLUK_MAAS": {
                    "kicker": "Özlük, Ücret ve Mali Haklar Özeti",
                    "h2_detail": "Ücret ve Mali Düzenlemenin Ayrıntıları",
                    "h2_impact": "Kamu Çalışanları ve Emekliler İçin Pratik Değerlendirme",
                    "impact_p": (
                        f"{clean_title} kapsamında paylaşılan bilgiler; görevdeki memurlar, sözleşmeli personel, kamu işçileri ve "
                        f"emeklilerin bütçe planlaması açısından önem taşıyor. Nihai net tutarlar; derece-kademe, hizmet yılı, medeni hâl, "
                        f"görev tazminatı ve bulunulan gelir vergisi dilimine göre kişiden kişiye farklılık gösterebilir."
                    ),
                    "checklist": [
                        "Bordro ve ek ödeme hesaplarınızı yürürlükteki Resmî Gazete tarifesi ve Hazine ve Maliye Bakanlığı katsayılarıyla karşılaştırın.",
                        "Zam, enflasyon farkı veya yeni ücret tarifesinin yürürlük tarihini ve ödeme takvimini resmî tebliğden teyit edin.",
                        "Emekli ikramiyesi, kıdem tazminatı ve vergi dilimi etkilerini aşağıdaki ücretsiz hesaplama araçlarımızla senaryo bazlı test edin.",
                    ],
                    "h2_guide": "Maaş, İkramiye ve Derece Hesaplama Araçları",
                },
                "SOSYAL_HAK_TOKI": {
                    "kicker": "Sosyal Konut ve Kura Özeti",
                    "h2_detail": "Konut ve Hak Sahipliği Sürecinin Ayrıntıları",
                    "h2_impact": "Hak Sahipleri ve Başvuru Takip Eden Vatandaşlar İçin Önemli Notlar",
                    "impact_p": (
                        f"{institution} tarafından duyurulan {clean_title} gelişmesi, sosyal konut projeleri ve hak sahipliği kuralarını "
                        f"takip eden memur ve vatandaşların takvimini netleştiriyor. Kura sonuçları, sözleşme imzalama günleri ve banka işlem "
                        f"tarihleri yalnızca resmî duyuru kanalları ile e-Devlet üzerinden sorgulanmalıdır."
                    ),
                    "checklist": [
                        "Hak sahipliği ve yedek listelerini e-Devlet Kapısı veya resmî TOKİ portalı üzerinden T.C. kimlik numaranızla doğrulayın.",
                        "Sözleşme, peşinat ve teslim takvimi duyurularındaki süreleri kaçırmamak için il bazlı duyuru sayfasını düzenli izleyin.",
                        "Sosyal medya veya mesaj uygulamaları üzerinden gönderilen resmî olmayan ödeme bağlantılarından kesinlikle uzak durun.",
                    ],
                    "h2_guide": "Faydalı Kamu Rehberleri ve Güncel İlanlar",
                },
                "MEVZUAT": {
                    "kicker": "Mevzuat ve Resmî Gazete Özeti",
                    "h2_detail": "Yayımlanan Düzenlemenin Temel İçeriği",
                    "h2_impact": "Kamu Görevlileri ve Uygulayıcılar İçin Yürürlük ve Uyum Notları",
                    "impact_p": (
                        f"{clean_title} başlıklı mevzuat gelişmesi, ilgili alandaki usul, esas ve ücret tarifelerinde güncel yasal çerçeveyi "
                        f"oluşturuyor. Değişikliklerin yürürlük tarihi, geçiş hükümleri ve kapsadığı personel grupları değerlendirilirken "
                        f"doğrudan Resmî Gazete’de yayımlanan asıl metnin esas alınması gerekiyor."
                    ),
                    "checklist": [
                        "Düzenlemenin yürürlük maddesini ve varsa önceki yönetmelik/tebliğden kaldırılan hükümleri resmî metinden kontrol edin.",
                        "Kurumsal uygulama genelgeleri veya ek açıklamalar yayımlandığında özlük/başvuru işlemlerinizi güncel metne göre planlayın.",
                        "Mevzuatın personel alımı ve haklarına etkisini aşağıdaki ilgili rehberlerimizde karşılaştırmalı olarak inceleyin.",
                    ],
                    "h2_guide": "Mevzuat Rehberleri ve Kamu Araçları",
                },
                "DEZENFORMASYON": {
                    "kicker": "Resmî Doğrulama ve Tekzip Özeti",
                    "h2_detail": "İddia ve Resmî Açıklamanın Karşılaştırması",
                    "h2_impact": "Doğru Bilgiye Ulaşmak İçin Dikkat Edilmesi Gerekenler",
                    "impact_p": (
                        f"Sosyal medyada dolaşıma sokulan içeriklere karşı {institution} tarafından paylaşılan {clean_title} açıklaması, "
                        f"kamuoyunda bilgi kirliliğini önlemeyi amaçlıyor. Özellikle atama, maaş, sınav takvimi veya sosyal haklara dair "
                        f"paylaşımlarda resmî kurum imzası bulunmayan görsellere itibar edilmemelidir."
                    ),
                    "checklist": [
                        "Haber veya duyuruyu paylaşmadan önce ilgili bakanlığın resmî .gov.tr sayfasından ve Resmî Gazete’den teyit edin.",
                        "Tarihsiz ekran görüntüleri, kesilmiş videolar veya kaynağı belirsiz kontenjan listelerine karşı dikkatli olun.",
                        "Güncel ve doğrulanmış açık ilanları doğrudan sitemizin ilan dizininden kontrol edebilirsiniz.",
                    ],
                    "h2_guide": "Doğrulanmış İlanlar ve Rehber Sayfaları",
                },
            }
            prof = topic_profiles.get(category, topic_profiles["ATAMA_KADRO"])

            # Başlık ile neredeyse aynı ilk paragrafı iki kez tekrarlama
            lead_norm = re.sub(r"\W+", "", lead_text.lower())
            title_norm = re.sub(r"\W+", "", clean_title.lower())
            if lead_norm == title_norm and len(paragraphs) > 1:
                lead_text = paragraphs[1]
                detail_paras = paragraphs[2:9]
            else:
                detail_paras = paragraphs[1:9]

            body_parts = [
                f"<p><strong>{_he(institution)}</strong> ({_he(pub_date)}) — {_he(lead_text)}</p>",
                f'<div class="callout-box"><div class="callout-box-title">{_he(prof["kicker"])}</div><ul>'
                f"<li><strong>Konu Başlığı:</strong> {_he(clean_title)}</li>"
                f"<li><strong>Kurum:</strong> {_he(institution)}</li>"
                f"<li><strong>Duyuru Tarihi:</strong> {_he(pub_date)}</li>"
                f"<li><strong>Kaynak Türü:</strong> {_he(source_name)}</li>"
                "</ul></div>",
                f"<h2>{_he(prof['h2_detail'])}</h2>",
            ]
            if detail_paras:
                for p in detail_paras:
                    body_parts.append(f"<p>{_he(p)}</p>")
            else:
                body_parts.append(
                    f"<p>{_he(clean_title)} başlığı altında paylaşılan bu resmî bülten, { _he(pub_date) } tarihinde "
                    f"{_he(institution)} kanallarıyla kamuoyuna duyuruldu. Sürece ilişkin takvim, kapsam ve uygulama ayrıntıları "
                    f"yalnızca ilgili kurumun yayımladığı resmî metin esas alınarak takip edilmelidir.</p>"
                )

            checklist_html = "".join(f"<li>{_he(step)}</li>" for step in prof["checklist"])
            links_html = "".join(
                f'<li><a href="{_he(url)}"><strong>{_he(lbl)}</strong></a> — {_he(desc)}</li>'
                for url, lbl, desc in internal_links
            )
            body_parts.extend([
                f"<h2>{_he(prof['h2_impact'])}</h2>",
                f"<p>{_he(prof['impact_p'])}</p>",
                f"<ul>{checklist_html}</ul>",
                f"<h2>{_he(prof['h2_guide'])}</h2>",
                "<p>Konuyla doğrudan ilişkili güncel rehber, hesaplama aracı ve açık kadro sayfalarımıza aşağıdaki bağlantılardan ulaşabilirsiniz:</p>",
                f"<ul>{links_html}</ul>",
            ])
            html_out = "\n".join(body_parts)
            return {
                "headline": clean_title,
                "meta_description": lead_text[:158],
                "excerpt": lead_text[:220],
                "body_html": html_out,
                "generated_by": "structured_source_agent",
            }

        return {
            "headline": sanitize_headline(raw_title),
            "meta_description": raw_title[:155],
            "excerpt": raw_title[:200],
            "body_html": "",
            "generated_by": "insufficient_source",
        }


# =============================================================================
# 3. GÖRSEL YÖNETMENİ AJANI — Stok Kütüphanesi + Pexels + Dergi Kapak Kompozitörü
# =============================================================================
class VisualCuratorAgent:
    """
    1. Pexels API (varsa) veya Küratörlü Tematik Stok Görsel Kütüphanesinden
       (website/assets/img/stock_library/<tema>/) konuya en uygun 1200x675 fotoğrafı alır.
    2. Üzerine hafif Gaussian Blur + Çok Katmanlı Kurumsal Lacivert Scrim (karartma) +
       sol vurgu çizgisi + taşmayan otomatik ölçümlü rozet + crisp beyaz tipografi uygular.
    Düz tek renk kutu ASLA üretmez!
    """

    THEME_FALLBACKS: Dict[str, List[str]] = {
        "kamu_resmi": ["kamu_resmi", "adalet_mevzuat", "ekonomi_maliye", "belediye_sehir", "ulastirma_altyapi", "egitim"],
        "ekonomi_maliye": ["ekonomi_maliye", "kamu_resmi", "adalet_mevzuat", "enerji_sanayi"],
        "adalet_mevzuat": ["adalet_mevzuat", "kamu_resmi", "ekonomi_maliye", "emniyet_guvenlik"],
        "sinav_kpss": ["sinav_kpss", "egitim", "bilisim", "kamu_resmi"],
        "egitim": ["egitim", "sinav_kpss", "kamu_resmi", "bilisim"],
        "konut_toki": ["konut_toki", "belediye_sehir", "ulastirma_altyapi", "ekonomi_maliye"],
        "saglik": ["saglik", "afad_acil", "kamu_resmi", "ekonomi_maliye"],
        "emniyet_guvenlik": ["emniyet_guvenlik", "savunma_tsk", "adalet_mevzuat", "ulastirma_altyapi"],
        "savunma_tsk": ["savunma_tsk", "emniyet_guvenlik", "enerji_sanayi", "ulastirma_altyapi"],
        "enerji_sanayi": ["enerji_sanayi", "ulastirma_altyapi", "ekonomi_maliye", "iklim_cevre"],
        "ulastirma_altyapi": ["ulastirma_altyapi", "belediye_sehir", "enerji_sanayi", "kamu_resmi"],
        "afad_acil": ["afad_acil", "emniyet_guvenlik", "saglik", "iklim_cevre"],
        "tarim_orman": ["tarim_orman", "iklim_cevre", "enerji_sanayi", "belediye_sehir"],
        "iklim_cevre": ["iklim_cevre", "tarim_orman", "belediye_sehir", "ulastirma_altyapi"],
        "belediye_sehir": ["belediye_sehir", "konut_toki", "ulastirma_altyapi", "kamu_resmi"],
        "bilisim": ["bilisim", "sinav_kpss", "enerji_sanayi", "ekonomi_maliye"],
    }

    def __init__(self, covers_dir: Path, config: Optional[Dict[str, Any]] = None):
        self.covers_dir = covers_dir
        self.covers_dir.mkdir(parents=True, exist_ok=True)
        self.stock_dir = ROOT_DIR / "website" / "assets" / "img" / "stock_library"
        self.config = config or load_patron_config()
        self.cover_cfg = self.config.get("cover_settings", {})
        self.pexels_key = os.getenv("PEXELS_API_KEY", "").strip()
        self._used_pexels_ids = set()
        self._used_photo_counts: Dict[str, int] = {}
        self._last_theme_used: str = ""

    def _find_font(self, size: int, bold: bool = False):
        candidates = [
            "C:/Windows/Fonts/seguisb.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/georgiab.ttf" if bold else "C:/Windows/Fonts/georgia.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        for path in candidates:
            if os.path.exists(path):
                try:
                    return ImageFont.truetype(path, size)
                except Exception:
                    continue
        return ImageFont.load_default()

    def _fetch_pexels_pil(self, query: str) -> Tuple[Optional[Image.Image], Optional[str]]:
        # Sıfır Sahte/Yabancı Görsel İlkesi: Kontrolsüz harici Pexels indirmesi devre dışı.
        return None, None

    def _pick_stock_photo(self, slug: str, theme_key: str) -> Tuple[Optional[Image.Image], str]:
        """16 temalı yerel stok havuzundan ardışık tekrarları önleyen görsel seçimi yapar."""
        if not self.cover_cfg.get("use_stock_library", True):
            return None, "Kamu Personel Rehberi"

        ring = list(self.THEME_FALLBACKS.get(theme_key, [theme_key, "kamu_resmi"]))
        available = [t for t in ring if (self.stock_dir / t).exists() and list((self.stock_dir / t).glob("*.webp"))]
        if not available:
            return None, "Kamu Personel Rehberi Kurumsal Arşivi"

        # Birincil tema zaten son kartta veya 2+ kez kullanıldıysa en az kullanılan uyumlu temaya geç
        primary = available[0]
        if (
            len(available) > 1
            and (primary == self._last_theme_used or self._used_photo_counts.get(primary, 0) > min(self._used_photo_counts.get(t, 0) for t in available))
        ):
            chosen_theme = min(
                [t for t in available if t != self._last_theme_used] or available,
                key=lambda t: (self._used_photo_counts.get(t, 0), ring.index(t)),
            )
        else:
            chosen_theme = primary

        files = sorted((self.stock_dir / chosen_theme).glob("*.webp"))
        seed = int(hashlib.md5(slug.encode("utf-8")).hexdigest()[:8], 16)
        chosen = files[seed % len(files)]
        self._used_photo_counts[chosen_theme] = self._used_photo_counts.get(chosen_theme, 0) + 1
        self._last_theme_used = chosen_theme
        try:
            im = Image.open(chosen).convert("RGB")
            return im, "Kamu Personel Rehberi Görsel Arşivi"
        except Exception:
            return None, "Kamu Personel Rehberi Kurumsal Arşivi"

    def _wrap_text_px(self, draw: ImageDraw.ImageDraw, text: str, font, max_width: int, max_lines: int = 4) -> List[str]:
        words = text.split()
        lines: List[str] = []
        current = ""
        for w in words:
            test = (current + " " + w).strip()
            bbox = draw.textbbox((0, 0), test, font=font)
            if (bbox[2] - bbox[0]) <= max_width:
                current = test
            else:
                if current:
                    lines.append(current)
                current = w
                if len(lines) >= max_lines - 1:
                    break
        # Kalan kelimeleri son satıra sığdır
        used_words = sum(len(l.split()) for l in lines)
        remaining = " ".join(words[used_words:]).strip()
        if remaining and len(lines) < max_lines:
            # Sığmıyorsa ... ile kısalt
            while remaining:
                bbox = draw.textbbox((0, 0), remaining, font=font)
                if (bbox[2] - bbox[0]) <= max_width:
                    break
                parts = remaining.rsplit(" ", 1)
                if len(parts) == 1:
                    remaining = remaining[:-2] + "…"
                    break
                remaining = parts[0].strip(" ,;-:") + "…"
            lines.append(remaining)
        return lines[:max_lines]

    def _compose_magazine_cover(
        self,
        bg_img: Optional[Image.Image],
        slug: str,
        title: str,
        institution: str,
        theme_label: str,
        out_path: Path,
    ) -> None:
        w, h = 1200, 675
        show_watermark = bool(self.cover_cfg.get("show_domain_watermark", True))
        seed = int(hashlib.md5(slug.encode("utf-8")).hexdigest()[:8], 16)

        # 1. Keskin, temiz fotoğrafik kapak + hafif deterministik kadraj/ton farklılaştırması
        if bg_img is not None:
            zoom = 1.0 + (seed % 3) * 0.04  # 1.00 / 1.04 / 1.08
            ratio = max(w / bg_img.width, h / bg_img.height) * zoom
            nw, nh = max(w, int(bg_img.width * ratio)), max(h, int(bg_img.height * ratio))
            base = bg_img.resize((nw, nh), Image.Resampling.LANCZOS)
            max_left = max(0, nw - w)
            max_top = max(0, nh - h)
            left = int(max_left * ((seed % 5) / 4.0)) if max_left else 0
            top = int(max_top * (((seed // 5) % 3) / 2.0)) if max_top else 0
            base = base.crop((left, top, left + w, top + h)).convert("RGBA")
            base = base.filter(ImageFilter.GaussianBlur(radius=0.6))
            base = ImageEnhance.Contrast(base).enhance(1.06 + ((seed % 3) - 1) * 0.03)
            base = ImageEnhance.Color(base).enhance(0.96 + ((seed % 3) - 1) * 0.05)
        else:
            base = Image.new("RGBA", (w, h), (15, 38, 62, 255))

        # 2. Modern editoryal alt degrade scrim (fotoğraf canlı ve net kalır, alt bant okunur)
        gw, gh = 32, 64
        grad = Image.new("RGBA", (gw, gh))
        px = grad.load()
        for yy in range(gh):
            ty = yy / (gh - 1)
            if ty < 0.22:
                a = int(75 * (1.0 - ty / 0.22))
            elif ty < 0.62:
                a = 12
            else:
                norm = (ty - 0.62) / 0.38
                a = int(12 + 198 * (norm ** 1.25))
            for xx in range(gw):
                px[xx, yy] = (7, 18, 32, a)
        scrim = grad.resize((w, h), Image.Resampling.BILINEAR)
        canvas = Image.alpha_composite(base, scrim)

        draw = ImageDraw.Draw(canvas)

        # 3. Sol üst temiz kategori rozeti (görsel üzerinde tekrarlanan başlık metni YOK)
        font_badge = self._find_font(20, bold=True)
        badge_text = theme_label
        bb = draw.textbbox((0, 0), badge_text, font=font_badge)
        bw = bb[2] - bb[0]
        bh = bb[3] - bb[1]
        pill_x1, pill_y1 = 42, 36
        pill_x2 = min(1150, pill_x1 + bw + 36)
        pill_y2 = pill_y1 + bh + 18
        draw.rounded_rectangle(
            [pill_x1, pill_y1, pill_x2, pill_y2],
            radius=999,
            fill=(15, 42, 71, 215),
            outline=(56, 189, 248, 225),
            width=2,
        )
        draw.text((pill_x1 + 18, pill_y1 + 7), badge_text, fill=(240, 249, 255, 255), font=font_badge)

        # 4. Alt bant: sol kurum etiketi + sağ domain filigranı
        font_sub = self._find_font(21, bold=True)
        font_dom = self._find_font(20, bold=False)

        inst_raw = clean_whitespace(institution)
        if len(inst_raw) > 54:
            inst_clean = inst_raw[:54].rsplit(" ", 1)[0].rstrip(" (-:,")
        else:
            inst_clean = inst_raw
        draw.text((44, 613), inst_clean, fill=(248, 250, 252, 235), font=font_sub)

        if show_watermark:
            dom = "kamupersonelrehberiniz.me"
            db = draw.textbbox((0, 0), dom, font=font_dom)
            dw = db[2] - db[0]
            draw.text((1156 - dw, 614), dom, fill=(203, 213, 225, 225), font=font_dom)

        canvas.convert("RGB").save(out_path, "WEBP", quality=86)

    def ensure_cover(
        self,
        slug: str,
        title: str,
        institution: str,
        category: str,
        force_regen: bool = False,
    ) -> Tuple[str, str, str]:
        filename = f"{slug}.webp"
        out_path = self.covers_dir / filename
        rel_url = f"/assets/img/covers/{filename}"
        alt_text = f"{sanitize_headline(title, max_len=95)} — {institution}"

        theme_key, theme_label = classify_visual_topic(title, institution, category)

        if out_path.exists() and out_path.stat().st_size > 2000 and not force_regen:
            return rel_url, alt_text, f"Kamu Personel Rehberi Stok Arşivi — {theme_label}"

        if not HAS_PIL:
            return "/assets/img/og-banner.png", alt_text, "Kamu Personel Rehberi"

        bg_img, credit = self._pick_stock_photo(slug, theme_key)

        self._compose_magazine_cover(
            bg_img=bg_img,
            slug=slug,
            title=title,
            institution=institution,
            theme_label=theme_label,
            out_path=out_path,
        )
        return rel_url, alt_text, f"{credit} — {theme_label}"


# =============================================================================
# 4. KALİTE & DOĞRULUK DENETÇİ AJANI (QA Gatekeeper)
# =============================================================================
class QualityGateAgent:
    """Yayına çıkmadan önce her içeriği AdSense/SEO, karakter kodlaması, rakip gizleme ve halüsinasyon kurallarına göre denetler."""

    BAD_MARKERS = ["[...]", "Ã¼", "Ä±", "ÅŸ", "Ã¶", "Ã§", "undefined", "null", "ż", "ē", "š"]

    def sanitize_hallucinations(self, article: Dict[str, Any]) -> Dict[str, Any]:
        """Bilinen model halüsinasyonlarını, kesik metin artıklarını ve rakip site referanslarını temizler."""
        from modules.content_hygiene import sanitize_public_source, scrub_competitor_mentions

        a = dict(article)
        hl = (a.get("headline") or "").lower()
        if "duran" in hl:
            for field in ("body_html", "excerpt", "meta_description"):
                val = a.get(field) or ""
                val = val.replace("Prof. Dr. Fahrettin Altun", "İletişim Başkanı Burhanettin Duran")
                val = val.replace("Fahrettin Altun", "Burhanettin Duran")
                val = val.replace("Başkan Altun", "Başkan Duran")
                a[field] = val

        pub_sn, pub_inst, pub_url = sanitize_public_source(
            source_name=a.get("source_name") or "",
            institution=a.get("institution") or "",
            source_url=a.get("source_url") or "",
            title=a.get("headline") or "",
        )
        a["source_name"] = pub_sn
        a["institution"] = pub_inst
        a["source_url"] = pub_url
        for field in ("headline", "excerpt", "meta_description", "body_html"):
            if a.get(field):
                val = scrub_competitor_mentions(a[field])
                if field == "headline":
                    val = sanitize_headline(val, max_len=110)
                a[field] = val
        return a

    def audit(self, article: Dict[str, Any], min_words: int = 240) -> Tuple[bool, str, int]:
        from modules.content_hygiene import PRIVATE_COMPETITOR_NAME_RX
        from scrapers.content_filter import ContentFilterEngine

        body_html = article.get("body_html") or ""
        if not body_html.strip():
            return False, "Kaynak tam metni yetersiz", 0

        text = clean_whitespace(BeautifulSoup(body_html, "html.parser").get_text(" "))
        word_count = len(text.split())
        if word_count < min_words:
            return False, f"Kelime sayısı yetersiz ({word_count} < {min_words})", word_count

        hl_raw = clean_whitespace(article.get("headline") or "")
        if not hl_raw or len(hl_raw) > 115:
            return False, f"Başlık boş veya aşırı uzun ({len(hl_raw)})", word_count
        if (
            hl_raw.endswith("…")
            or hl_raw.endswith("...")
            or "Açladı" in hl_raw
            or "açladı" in hl_raw
            or "Sonuçlarını Açıklandı" in hl_raw
        ):
            return False, f"Kusurlu/kesik başlık tespit edildi: {hl_raw}", word_count

        for bad in self.BAD_MARKERS:
            if bad in text or bad in hl_raw:
                return False, f"Bozuk/kesik metin tespit edildi: {bad}", word_count

        if "önemli detaylar netleşti" in text.lower():
            return False, "Eski klişe şablon metni tespit edildi", word_count

        if PRIVATE_COMPETITOR_NAME_RX.search(
            f"{article.get('source_name', '')} {article.get('institution', '')} {article.get('source_url', '')}"
        ):
            return False, "Rakip site referansı tespit edildi", word_count

        hl_low = (article.get("headline") or "").lower()
        if "duran" in hl_low and "altun" in text.lower():
            return False, "İsim tutarsızlığı (Duran vs Altun)", word_count

        if not article.get("cover_image"):
            return False, "Kapak görseli eksik", word_count

        f_res = ContentFilterEngine.filter_item(
            title=hl_raw,
            content=text[:1500],
            summary=str(article.get("excerpt") or ""),
            institution=str(article.get("institution") or ""),
            strict_mode=True,
        )
        if not f_res.is_allowed:
            return False, f"Kamu alaka filtresi reddi: {f_res.reject_reason or 'alakasiz'}", word_count

        if f_res.category and f_res.category not in ("RESMI_HABER", "PROTOKOL_ELENDI", "ALAKASIZ_ELENDI"):
            article["category"] = f_res.category

        return True, "OK", word_count


# =============================================================================
# MEVCUT HABERLERİ ONARMA & KAPAKLARI YENİLEME
# =============================================================================
def _sync_editorial_files(out_path: Path, payload: Dict[str, Any]) -> None:
    docs_out = ROOT_DIR / "docs" / "data" / "editorial_news.json"
    for p in (out_path, docs_out):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def repair_existing_articles(rebuild_covers: bool = False) -> List[Dict[str, Any]]:
    from scrapers.content_filter import ContentFilterEngine

    cfg = load_patron_config()
    out_path = ROOT_DIR / "website" / "data" / "editorial_news.json"
    covers_dir = ROOT_DIR / "website" / "assets" / "img" / "covers"
    if not out_path.exists():
        return []

    data = json.loads(out_path.read_text(encoding="utf-8"))
    articles = data.get("articles", [])
    curator = VisualCuratorAgent(covers_dir, cfg)
    qa = QualityGateAgent()

    fixed_articles = []
    for art in articles:
        art = qa.sanitize_hallucinations(art)
        hl = art.get("headline") or ""
        # Eğer başlık aşırı uzun veya kesik tırnaklı ise gövdedeki ilk temiz <h2>'yi veya temiz kısaltmayı kullan
        if len(hl) > 105 or hl.count('"') % 2 == 1:
            soup = BeautifulSoup(art.get("body_html") or "", "html.parser")
            h2 = soup.find("h2")
            if h2:
                cand = sanitize_headline(h2.get_text(" "), max_len=105)
                if 20 <= len(cand) <= 105:
                    hl = cand
            hl = sanitize_headline(hl, max_len=105)
        art["headline"] = hl

        # Alakasız mevcut makaleleri önceden ele
        f_res = ContentFilterEngine.filter_item(
            title=hl,
            summary=str(art.get("excerpt") or ""),
            content=BeautifulSoup(art.get("body_html") or "", "html.parser").get_text(" ")[:1200],
            institution=str(art.get("institution") or ""),
            strict_mode=True,
        )
        if not f_res.is_allowed:
            continue
        if f_res.category and f_res.category not in ("RESMI_HABER", "PROTOKOL_ELENDI", "ALAKASIZ_ELENDI"):
            art["category"] = f_res.category

        # Eksik/kesik özet düzeltme
        for f_name, limit in (("meta_description", 158), ("excerpt", 220)):
            val = clean_whitespace(art.get(f_name) or "").replace("[...]", "")
            if len(val) < 40:
                p = BeautifulSoup(art.get("body_html") or "", "html.parser").find("p")
                if p:
                    val = clean_whitespace(p.get_text(" "))[:limit]
            art[f_name] = val

        # Kapak görselini yeni stok fotoğraf + blur + scrim motoruyla yeniden üret
        if rebuild_covers or not art.get("cover_image"):
            cover_url, alt_text, credit = curator.ensure_cover(
                slug=art["slug"],
                title=art["headline"],
                institution=art.get("institution") or "T.C. Resmi Kurum",
                category=art.get("category") or "RESMI_HABER",
                force_regen=True,
            )
            art["cover_image"] = cover_url
            art["cover_alt"] = alt_text
            art["cover_credit"] = credit

        _, theme_label = classify_visual_topic(art["headline"], art.get("institution", ""), art.get("category", ""))
        art["category_label"] = theme_label

        passed, _, wc = qa.audit(art, min_words=150)
        if passed:
            art["word_count"] = wc
            art["reading_time_min"] = max(2, round(wc / 180))
            fixed_articles.append(art)

    data["articles"] = fixed_articles
    data.setdefault("meta", {})["total_approved"] = len(fixed_articles)
    data["meta"]["generated_at"] = datetime.now(timezone.utc).isoformat()
    _sync_editorial_files(out_path, data)
    print(f"🛠️  Mevcut haberler onarıldı ve kapaklar yenilendi: {len(fixed_articles)} makale.")
    return fixed_articles


def generate_custom_article(topic: str, category: str = "RESMI_HABER") -> Optional[Dict[str, Any]]:
    """Patron Panelinden verilen özel konu/başlık için AI Editör ile makale + kapak üretir."""
    cfg = load_patron_config()
    out_path = ROOT_DIR / "website" / "data" / "editorial_news.json"
    covers_dir = ROOT_DIR / "website" / "assets" / "img" / "covers"

    writer = EditorialWriterAgent(cfg)
    curator = VisualCuratorAgent(covers_dir, cfg)
    qa = QualityGateAgent()

    now_dt = datetime.now()
    tr_months = {1:"Ocak",2:"Şubat",3:"Mart",4:"Nisan",5:"Mayıs",6:"Haziran",7:"Temmuz",8:"Ağustos",9:"Eylül",10:"Ekim",11:"Kasım",12:"Aralık"}
    pub_tr = f"{now_dt.day:02d} {tr_months[now_dt.month]} {now_dt.year}"

    fake_item = {
        "id": int(now_dt.timestamp()),
        "clean_title": topic.strip(),
        "institution": "Kamu Personel Rehberi Özel Analiz",
        "source_name": "Kamu Personel Rehberi Editoryal Kurulu",
        "publish_date_formatted": pub_tr,
        "category": category,
    }
    written = writer.write_article(fake_item, f"Özel Editoryal Konu: {topic.strip()}. Türkiye'deki kamu personeli, KPSS adayları ve memurlar için güncel mevzuat çerçevesinde kapsamlı rehber haber hazırla.")
    slug = slugify(written["headline"])
    _, theme_label = classify_visual_topic(written["headline"], fake_item["institution"], category)
    cover_url, alt_text, credit = curator.ensure_cover(
        slug=slug,
        title=written["headline"],
        institution=fake_item["institution"],
        category=category,
        force_regen=True,
    )

    art = {
        "id": fake_item["id"],
        "slug": slug,
        "headline": written["headline"],
        "institution": fake_item["institution"],
        "category": category,
        "category_label": theme_label,
        "publish_date": datetime.now(timezone.utc).isoformat(),
        "publish_date_formatted": pub_tr,
        "source_name": "Kamu Personel Rehberi",
        "source_url": "",
        "meta_description": written["meta_description"],
        "excerpt": written["excerpt"],
        "body_html": written["body_html"],
        "cover_image": cover_url,
        "cover_alt": alt_text,
        "cover_credit": credit,
        "generated_by": written["generated_by"],
    }
    art = qa.sanitize_hallucinations(art)
    passed, reason, wc = qa.audit(art, min_words=160)
    if not passed:
        print(f"⛔ Özel makale kalite kapısından geçemedi: {reason}")
        return None
    art["word_count"] = wc
    art["reading_time_min"] = max(2, round(wc / 180))

    existing = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {"meta": {}, "articles": []}
    arts = [a for a in existing.get("articles", []) if a.get("slug") != slug]
    arts.insert(0, art)
    existing["articles"] = arts
    existing.setdefault("meta", {})["total_approved"] = len(arts)
    existing["meta"]["generated_at"] = datetime.now(timezone.utc).isoformat()
    _sync_editorial_files(out_path, existing)
    print(f"✍️ Özel AI Makale eklendi: {slug} ({wc} kelime)")
    return art


# =============================================================================
# ORKESTRATÖR — Pipeline Çalıştırıcı
# =============================================================================
def run_editorial_pipeline(
    max_articles: Optional[int] = None,
    force_refresh: bool = False,
    rebuild_covers: bool = False,
) -> List[Dict[str, Any]]:
    cfg = load_patron_config()
    agents_on = cfg.get("agents_enabled", {})
    ed_cfg = cfg.get("editor_settings", {})

    if not agents_on.get("editor", True) and not rebuild_covers:
        print("⏸️ Editör Ajanı patron_config.json üzerinden duraklatılmış; atlanıyor.")
        return []

    max_count = max_articles or int(ed_cfg.get("max_articles_per_run", 40))
    min_words = int(ed_cfg.get("min_word_count", 240))

    raw_news_path = ROOT_DIR / "website" / "data" / "news.json"
    out_path = ROOT_DIR / "website" / "data" / "editorial_news.json"
    covers_dir = ROOT_DIR / "website" / "assets" / "img" / "covers"

    if not raw_news_path.exists():
        print("⚠️ website/data/news.json bulunamadı.")
        return []

    raw_data = json.loads(raw_news_path.read_text(encoding="utf-8"))
    raw_news = raw_data.get("news", [])

    existing_by_key: Dict[str, Dict[str, Any]] = {}
    if out_path.exists() and not force_refresh:
        try:
            prev = json.loads(out_path.read_text(encoding="utf-8"))
            for item in prev.get("articles", []):
                if item.get("source_url"):
                    existing_by_key[f"url:{item['source_url']}"] = item
                if item.get("source_hash"):
                    existing_by_key[f"hash:{item['source_hash']}"] = item
                if item.get("id") is not None:
                    existing_by_key[f"id:{item['id']}"] = item
        except Exception:
            pass

    # Gizlenen (rakip/özel) haber URL'lerinin tam metnini yalnızca iç okuma için DB'den çöz
    internal_urls_by_id: Dict[int, str] = {}
    try:
        from core.database import get_db
        from core.models import OfficialNews

        with get_db() as db:
            for nid, surl in db.query(OfficialNews.id, OfficialNews.source_url).all():
                if nid and surl:
                    internal_urls_by_id[int(nid)] = str(surl).strip()
    except Exception:
        pass

    fetcher = ArticleFetcherAgent()
    writer = EditorialWriterAgent(cfg)
    curator = VisualCuratorAgent(covers_dir, cfg)
    qa = QualityGateAgent()

    unique_news = fetcher.deduplicate(raw_news) if agents_on.get("fetcher", True) else raw_news
    print(f"📡 Muhabir Ajanı: {len(raw_news)} ham haber -> {len(unique_news)} benzersiz haber.")

    approved_articles: List[Dict[str, Any]] = []
    seen_slugs = set()
    rejected_count = 0

    from modules.content_hygiene import make_source_hash, sanitize_public_source
    from scrapers.content_filter import ContentFilterEngine

    for item in unique_news:
        if len(approved_articles) >= max_count:
            break

        item_title = clean_whitespace(strip_emojis(item.get("clean_title") or item.get("title") or ""))
        pre_filter = ContentFilterEngine.filter_item(
            title=item_title,
            summary=str(item.get("summary") or ""),
            content=str(item.get("content") or ""),
            institution=str(item.get("institution") or ""),
            strict_mode=True,
        )
        if not pre_filter.is_allowed:
            rejected_count += 1
            print(f"  ⛔ [FİLTRE] {item_title[:52]} -> {pre_filter.reject_reason}")
            continue

        resolved_cat = (
            pre_filter.category
            if pre_filter.category and pre_filter.category not in ("RESMI_HABER", "PROTOKOL_ELENDI", "ALAKASIZ_ELENDI")
            else str(item.get("category") or "RESMI_HABER")
        )
        item = dict(item)
        item["category"] = resolved_cat

        src_url = (item.get("source_url") or "").strip()
        src_hash = (item.get("source_hash") or make_source_hash(src_url)).strip()
        nid_key = f"id:{item.get('id')}" if item.get("id") is not None else ""
        cached_hit = (
            existing_by_key.get(f"url:{src_url}") if src_url else None
        ) or (
            existing_by_key.get(f"hash:{src_hash}") if src_hash else None
        ) or (
            existing_by_key.get(nid_key) if nid_key else None
        )
        cached_body = str((cached_hit or {}).get("body_html") or "")
        has_boilerplate = "önemli detaylar netleşti" in cached_body.lower()
        if cached_hit and cached_hit.get("word_count", 0) >= min_words and not has_boilerplate:
            cached = qa.sanitize_hallucinations(cached_hit)
            cached["category"] = resolved_cat
            cached_ok, _, cached_wc = qa.audit(cached, min_words=min_words)
            if cached_ok and cached.get("slug") not in seen_slugs:
                if src_hash and not cached.get("source_hash"):
                    cached["source_hash"] = src_hash
                if rebuild_covers:
                    c_url, c_alt, c_cred = curator.ensure_cover(
                        slug=cached["slug"],
                        title=cached["headline"],
                        institution=cached.get("institution") or "T.C. Resmi Kurum",
                        category=resolved_cat,
                        force_regen=True,
                    )
                    cached["cover_image"] = c_url
                    cached["cover_alt"] = c_alt
                    cached["cover_credit"] = c_cred
                cached["word_count"] = cached_wc
                cached["reading_time_min"] = max(2, round(cached_wc / 180))
                _, theme_label = classify_visual_topic(cached["headline"], cached.get("institution", ""), resolved_cat)
                cached["category_label"] = theme_label
                approved_articles.append(cached)
                seen_slugs.add(cached["slug"])
                continue

        fetch_url = src_url or internal_urls_by_id.get(int(item["id"]), "") if item.get("id") is not None else src_url
        full_text = fetcher.fetch_full_text(fetch_url) if (fetch_url and agents_on.get("fetcher", True)) else ""
        written = writer.write_article(item, full_text)
        slug = slugify(written["headline"] or item.get("clean_title") or f"haber-{item.get('id')}")
        if slug in seen_slugs:
            slug = f"{slug}-{item.get('id') or len(approved_articles)}"

        pub_src_name, pub_inst, pub_src_url = sanitize_public_source(
            source_name=item.get("source_name") or "",
            institution=item.get("institution") or "",
            source_url=src_url,
            title=written["headline"] or item.get("clean_title") or "",
        )

        if agents_on.get("visual", True):
            cover_url, alt_text, credit = curator.ensure_cover(
                slug=slug,
                title=written["headline"],
                institution=pub_inst,
                category=resolved_cat,
                force_regen=rebuild_covers,
            )
        else:
            cover_url, alt_text, credit = "/assets/img/og-banner.png", written["headline"], "Kamu Personel Rehberi"

        _, theme_label = classify_visual_topic(written["headline"], pub_inst, resolved_cat)
        article_record = {
            "id": item.get("id"),
            "slug": slug,
            "headline": written["headline"],
            "institution": pub_inst,
            "category": resolved_cat,
            "category_label": theme_label,
            "publish_date": item.get("publish_date") or datetime.now(timezone.utc).isoformat(),
            "publish_date_formatted": item.get("publish_date_formatted") or datetime.now().strftime("%d.%m.%Y"),
            "source_name": pub_src_name,
            "source_url": pub_src_url,
            "source_hash": src_hash or make_source_hash(fetch_url),
            "meta_description": written["meta_description"],
            "excerpt": written["excerpt"],
            "body_html": written["body_html"],
            "cover_image": cover_url,
            "cover_alt": alt_text,
            "cover_credit": credit,
            "generated_by": written["generated_by"],
        }
        article_record = qa.sanitize_hallucinations(article_record)

        if agents_on.get("qa", True):
            passed, reason, wc = qa.audit(article_record, min_words=min_words)
        else:
            wc = len(BeautifulSoup(article_record["body_html"], "html.parser").get_text(" ").split())
            passed, reason = True, "QA bypassed"

        if passed:
            article_record["word_count"] = wc
            article_record["reading_time_min"] = max(2, round(wc / 180))
            approved_articles.append(article_record)
            seen_slugs.add(slug)
            print(f"  ✅ [ONAY] {slug[:48]} ({wc} kelime | {article_record['category']})")
        else:
            rejected_count += 1
            print(f"  ⛔ [RED]  {slug[:48]} -> {reason}")

    payload = {
        "meta": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_approved": len(approved_articles),
            "total_rejected": rejected_count,
        },
        "articles": approved_articles,
    }
    _sync_editorial_files(out_path, payload)
    print(f"📰 Editoryal Pipeline Tamamlandı: {len(approved_articles)} onaylı, {rejected_count} elendi -> {out_path}")
    return approved_articles


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Kamu Personel Rehberi 5 Ajanlı Editoryal Pipeline")
    parser.add_argument("--force-refresh", action="store_true", help="Tüm haberleri sıfırdan yeniden yaz")
    parser.add_argument("--rebuild-covers", action="store_true", help="Kapak görsellerini yeni motorla yeniden üret")
    parser.add_argument("--repair-existing", action="store_true", help="Mevcut makalelerdeki halüsinasyon ve kesik başlıkları onar")
    parser.add_argument("--custom-topic", type=str, default="", help="Özel konu için tek makale üret")
    parser.add_argument("--custom-category", type=str, default="RESMI_HABER", help="Özel makale kategorisi")
    args = parser.parse_args()

    if args.custom_topic.strip():
        generate_custom_article(args.custom_topic.strip(), args.custom_category.strip() or "RESMI_HABER")
    elif args.repair_existing:
        repair_existing_articles(rebuild_covers=args.rebuild_covers or True)
    else:
        run_editorial_pipeline(force_refresh=args.force_refresh, rebuild_covers=args.rebuild_covers)
