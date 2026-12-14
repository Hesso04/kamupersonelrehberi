# Google AdSense Onay & Teknik SEO Dönüşüm Planı (`kamupersonelrehberiniz.me`)

**Hazırlanma Tarihi:** 14 Aralık 2026  
**Hedef:** Google AdSense **"Düşük Değere Sahip İçerik" (Low Value Content)** reddinin kök nedenlerini kalıcı olarak gidererek sitenin hem otomatik bot (`Mediapartners-Google` / `Googlebot`) hem de manuel insan kalite değerlendirmesinden **100/100** geçmesini sağlamak.  
**Kapsam Notu:** Bu doküman **Aşama 1 (Araştırma & Kod Tabanı Denetimi)** ve **Aşama 2 (Yapılacaklar Planı)** çıktısıdır. Kullanıcı onayı alınmadan kod tabanında değişiklik yapılmayacaktır.

---

## Yönetici Özeti: "Düşük Değere Sahip İçerik" Kök Neden Teşhisi

### Dış Kaynak Kriterleri (Google Search Central, `Mediapartners-Google`, R10, r/Adsense)
1. **CSR (Client-Side Rendering) Körlüğü:** `Mediapartners-Google`, standart Googlebot'un ikinci dalga Chromium render hattına kıyasla çok daha kısıtlı JS bütçesiyle çalışır. İlk HTTP HTML yanıtında `skeleton-card`, `... ilan`, `Yükleniyor...` gibi boş yer tutucular gören bot, sayfayı **"boş / düşük değerli içerik"** olarak işaretler.
2. **İlan Sitelerinde "Şablon / Kopya İçerik" Tuzağı (Boilerplate Trap):** Resmi Gazete, İŞKUR veya SBB'den çekilen ilanların aynı şablon cümlelerle (`%80+` benzerlik) ve ham/eksik başlıklarla yayınlanması, Google Kalite Yönergeleri'ndeki **Scraped Content / Thin Programmatic Pages** filtresine takılır.
3. **Yetim ve Zayıf Sayfalar:** Sitemap'te yer alan sayfalara ana sayfadan doğrudan HTML `<a href="...">` bağlantısı verilmemesi, zayıf/boş kategoriler ve ince yasal/araç sayfalarında AdSense reklam kodunun (`adsbygoogle.js`) çalıştırılması site geneli envanter kalite puanını düşürür.
4. **E-E-A-T & Güven Sinyalleri:** Bağımsız bilgilendirme ve kamu rehberi sitelerinde açık künye, editoryal doğrulama metodolojisi, düzeltme/tekzip süreci, çerez/gizlilik şeffaflığı ve derinlikli (900+ kelime) özgün rehber havuzu beklenir.

### Canlı Kod Tabanı Denetim Bulguları (`website/` — 99 HTML, 95 Sitemap URL)

| Tespit Edilen Sorun | Mevcut Durum (Kanıt) | Etki / Risk |
|---|---|---|
| **Ana Sayfa (`website/index.html`) CSR Boş İskelet** | `<main>` yalnızca **345 kelime**; ham HTML'de `9x skeleton-card`, `6x ... ilan`, `4x Yükleniyor...`, `6x -` sayaç, boş `#grid-news` ve `#main-jobs-list`, donmuş tarih (`21 Kasım 2026`), donmuş haber sayısı (`15 haber`), **0 adet `/ilan/` linki**, **0 adet `/haber/` linki**. | **Kritik (P0):** Bot ana sayfayı boş kabuk ve iskelet yükleyici olarak görüyor. |
| **`/ilan/<slug>/` Şablon Tuzağı (57 sayfa = sitemap'in %60'ı)** | Çiftler arası ortalama **%86,4 Jaccard kelime benzerliği**, ortalama **317 kelime** (302–350w), **0/57** sayfada kadro/nitelik `<table>` tablosu, **15/57** sayfada belirsiz ham Resmi Gazete H1 başlığı (`"...Rektörlüğünden"`, `"...Bakanlığından"`). `jobs.json` içindeki `pdf_summary` ve `req_v2.positions[]` (**672 doğrulanmış kadro satırı**) `ssg_builder.py` tarafından hiç kullanılmıyor; yerine `"Resmi Kılavuzda Belirtilmiştir"` basılıyor. | **Kritik (P0):** Sitemap'in çoğunluğu düşük özgünlüklü tekrar şablon olarak algılanıyor. |
| **Yetim İlan Sayfaları & `?ilan=ID` Modal Bağımlılığı** | `portal.js` ana sayfa kartlarını `<article onclick="openJobModal(id)">` olarak üretiyor ve kopyalama/paylaşım linki olarak `?ilan=ID` veriyor; statik `/ilan/<slug>/` sayfalarına ana sayfadan hiç link çıkmıyor. | **Yüksek (P0):** İlan sayfaları site içi otorite (internal link equity) alamıyor. |
| **Aldatıcı Dış Yönlendirme (`website/admin/index.html`)** | `/admin/` sayfası `robots.txt` engeli veya `noindex` olmadan `meta refresh` + JS ile `https://www.cia.gov/` adresine yönleniyor. | **Yüksek (P0):** Politika/güven ihlali riski. |
| **Bakımdaki `/kariyer-robotu/` İndekse Açık** | `patron_config.json` ve canlı DB'de `career_robot.enabled = false` iken sayfa `<meta name="robots" content="index, follow">` taşıyor; robot kapalıyken ziyaretçi/bot yalnızca bakım mesajı görüyor. | **Yüksek (P0):** "Under construction / yapım aşamasında" sayfası indeksleniyor. |
| **Zayıf Yasal/Araç Sayfalarında AdSense Kodu** | `ssg_builder.py` (`render_page_shell`) koşulsuz 95 sayfaya `adsbygoogle.js` (`ca-pub-6698554585648483`) basıyor; `/iletisim/` (**109w**), `/kullanim-kosullari/` (**145w**), `/hakkimizda/` (**214w**), `/araclar/kpss-puan-hesaplama/` (**276w**) dahil. Ayrı `/cerez-politikasi/` yok. | **Yüksek (P0/P1):** İnce sayfalarda reklam talebi "Inventory value: thin content" tetikliyor. *(Not: Magfi, Taboola, MGID, Adsterra vb. 3. parti reklam ağı yoktur — kod tabanı bu açıdan temizdir.)* |
| **İnce Evergreen Rehberler (`modules/guides_data.py`)** | 12 rehber ortalama **425 kelime** (min **312w**, max **665w**). | **Orta-Yüksek (P1):** Derinleştirilirse sitenin editoryal otorite omurgasını oluşturur. |
| **Haber Kalite Sızıntıları & Zayıf Kategoriler** | `editorial_news.json` içinde 2 kusurlu başlık (`"Açladı"` yazım hatası, `"Danıştay: EYT ... feshedilen…"` tekrarlı kesik başlık). Açık ilanlarda `Sağlık` (**0**), `Bilişim` (**2**), `İşçi` (**2**) zayıf; `portal.js` 3'ten az ilanlı vitrinlere alakasız ilan (`matched.length < 3`) dolduruyor. | **Orta (P1):** Kalite kapısı ve kategori dürüstlüğü gerektiriyor. |

---

## 1. Teknik Mimari ve SSG / Pre-rendering Çözümleri (P0)

### 1.1. Ana Sayfa (`website/index.html`) Build-Time Pre-rendering
- **Dosya:** `scripts/ssg_builder.py` (yeni `build_homepage_ssg()` fonksiyonu)
- **Yapılacaklar:**
  1. GitHub Actions (`auto_sync_jobs.yml`) her çalıştığında `website/index.html` (ve `docs/index.html`) içindeki dinamik alanlar doğrudan `jobs.json`, `editorial_news.json` ve `daily_radar_stats.json` verileriyle statik HTML olarak render edilecek.
  2. Tüm CSR yer tutucuları kaldırılacak:
     - `#header-today-date` → derleme anındaki güncel TSİ tarih (örn. `14 Aralık 2026`).
     - `#cnt-all-jobs`, `#cnt-kpss-siz`, `#cnt-sozlesmeli`, `#cnt-belediye`, `#cnt-akademik`, `#cnt-guvenlik`, `#cnt-bilisim`, `#cnt-universite`, `#cnt-saglik`, `#cnt-haberler`, `#pop-*`, `#edu-cnt-*`, `#filtered-count-label` → gerçek açık ilan / haber sayıları ile doldurulacak (**0 adet** `... ilan`, `-`, `Yükleniyor...`).
     - `#ticker-track` → en güncel 8 açık ilanın gerçek `<a href="/ilan/<slug>/">` veya kaynak bağlantıları ile doldurulacak.
     - Vitrin ızgaraları (`#grid-bilisim` veya yerine aktif kategoriler) + `#main-jobs-list` → tüm `.skeleton-card` / `.skeleton-shimmer` öğeleri kaldırılıp yerlerine ilk **12–18 güncel, PDF-doğrulanmış aktif ilanın** tam semantic `<article>` + `<a href="/ilan/<slug>/">` kartları statik HTML olarak yazılacak.
     - `#grid-news` ve `#sidebar-news-list` → son **6 editoryal haberin** `<a href="/haber/<slug>/">` kartları ve başlık linkleri statik HTML olarak gömülecek.
  3. Ana sayfaya **"2026 Kamu Personeli Alım Süreçleri, Atama Türleri ve Başvuru Rehberi"** başlıklı **300–400 kelimelik** özgün editoryal giriş/bilgilendirme bloğu eklenecek (ana sayfa `<main>` kelime sayısı **345w → 1.000+w**).
  4. `portal.js` açılışta sayfayı yeniden `skeleton` ile sıfırlamayacak; yalnızca kullanıcı filtre/arama yaptığında veya daha fazla ilan yüklediğinde DOM'u güncelleyecek (progressive enhancement).

### 1.2. Ana Sayfa ↔ İlan Detay Sayfası İç Linkleme & `portal.js` Hizalaması
- **Dosyalar:** `scripts/export_website_data.py`, `scripts/ssg_builder.py`, `website/assets/js/portal.js`
- **Yapılacaklar:**
  1. `export_website_data.py` ve `ssg_builder.py` işbirliğiyle statik sayfası üretilen her ilanın `jobs.json` kaydına `detail_url: "/ilan/<slug>/"` alanı eklenecek.
  2. `portal.js` içinde kart başlıkları ve aksiyon bağlantıları öncelikle `job.detail_url` (`/ilan/<slug>/`) hedefine normal `<a href="...">` linki verecek; hızlı önizleme modalı yalnızca ikincil buton olarak kalacak ve `copyJobSummary()` / paylaşım linkleri `?ilan=ID` yerine kanonik `/ilan/<slug>/` URL'sini kullanacak.
  3. `portal.js` içindeki `matchCategory()` ve `matchEdu()` fonksiyonları v4 `inferred_education` ve `inferred_is_kpss_free` alanlarını kullanacak şekilde güncellenecek (`app.js` ile tam tutarlılık).

### 1.3. GitHub Actions Otomatik SEO/AdSense Kalite Kapısı
- **Dosyalar:** `.github/workflows/auto_sync_jobs.yml`, `scripts/check_adsense_readiness.py` (yeni)
- **Yapılacaklar:**
  - `full_sync`, `jobs_only`, `news_only` ve `editorial_only` adımlarında `ssg_builder.py` sonrası `python scripts/check_adsense_readiness.py` çalıştırılacak.
  - Ana sayfada CSR yer tutucusu kaldığında, `/ilan/` sayfalarında boilerplate oranı eşiği aştığında veya kırık iç link oluştuğunda build uyarı/hata verecek.

---

## 2. İçerik Zenginleştirme ve Özgünleştirme (P0 / P1)

### 2.1. `/ilan/<slug>/` Sayfalarını Özgün Kariyer Analizi Sayfalarına Dönüştürme
- **Dosya:** `scripts/ssg_builder.py` (`build_top_job_pages`)
- **Hedef Metrik:** Ortalama kelime **317w → 550–900+w**, çiftler arası ortalama Jaccard benzerliği **%86,4 → <%45**, kadro tablosu oranı **0/57 → %80+**.
- **Yapılacaklar:**
  1. **Akıllı H1 & Meta Title Zenginleştirme:**
     - `"Hazine ve Maliye Bakanlığından"`, `"Boğaziçi Üniversitesi Rektörlüğünden"` gibi belirsiz Resmi Gazete başlıklarını `pdf_summary`, `req_v2.positions[0].unvan` ve `quota_display` ile otomatik anlamlı başlığa dönüştürme (örn: *"Hazine ve Maliye Bakanlığı Stajyer Muhasebat Kontrolörü Alım İlanı (2026)"*).
  2. **Başvuru Özeti & Editör Analizi Bloğu (`pdf_summary` + Rejim Rehberi):**
     - `job.pdf_summary` varsa doğrudan ilanın özgün özeti olarak öne çıkarma.
     - `req_v2.employment_regime` / `track` alanına göre ilana özgü mevzuat açıklaması enjekte etme (`4/B Sözleşmeli 1 yıl kuralı + 3+1 kadro`, `4/A Merkezi/Açıktan`, `KPSS A Kariyer Meslek Yazılı+Sözlü`, `375 KHK Bilişim %70 KPSS + %30 YDS`, `4/D İŞKUR Kura/Mülakat`, `KİT 399`).
     - `application_channel` (`kariyer_kapisi`, `iskur`, `osym`, `kurum_basvuru`) değerine göre adım adım o kanala özel başvuru yönlendirmesi üretme.
  3. **Yapısal Kadro & Nitelik Kodları Tablosu (`<table>`):**
     - `req_v2.positions[]` (672 doğrulanmış kadro satırı) verisini HTML `<table>` olarak render etme: *Sıra, Unvan, Kontenjan, Öğrenim, Puan Türü & Taban KPSS, Aranan ÖSYM Kodları (sözlük açıklamasıyla), Sertifika / Dil / Yaş / Özel Şartlar*.
  4. **Kimler Başvurabilir? & Kritik Uyarılar (Dinamik Kontrol Listesi):**
     - İlanın `age_rule`, `yds`, `certs_required`, `has_interview`, `is_4b`, `gender`, `cities`, `is_nationwide` alanlarına göre yalnızca o ilanda geçerli olan uyarı ve kontrol maddelerini üretme (her ilanda tekrar eden sabit 657 DMK maddelerini kısaltıp ilana özgü içeriği öne çıkarma).
  5. **Benzer Aktif İlanlar & Çapraz İç Linkleme:**
     - Aynı kategori veya öğrenim düzeyindeki 4 aktif `/ilan/<slug>/` sayfasına ve ilgili 2 rehbere iç link verme.

### 2.2. Evergreen Rehberleri Derinleştirme ve Genişletme
- **Dosya:** `modules/guides_data.py` + `scripts/ssg_builder.py`
- **Yapılacaklar:**
  1. Mevcut **12 rehberin** her birini **312–665 kelimeden 950–1.400+ kelimeye** çıkarma:
     - Her rehbere gerçek mevzuat madde referansları (657 DMK, 4/B Esasları, 7433/7315 sayılı Kanunlar, 399 KHK vb.), karşılaştırmalı özet tablo, somut aday vaka/hesaplama örneği ve **4–5 soruluk SSS** (`FAQPage` JSON-LD şeması ile) ekleme.
  2. **4 yeni yüksek arama hacimli özgün rehber** ekleme (toplam **16 derin rehber**):
     - *KİT (399 Sayılı KHK) Sözleşmeli Personel Maaş, Haklar ve Merkezi Atama Rehberi*
     - *ÖSYM Merkezi Atama (2026/1 - 2026/2) Tercih Stratejisi ve Nitelik Kodları Nasıl Okunur?*
     - *375 KHK Sözleşmeli Bilişim Personeli Alım Şartları, KPSS+YDS Hesaplama ve Uygulamalı Sınav Rehberi*
     - *EKPSS Başvuru, Öğrenim Düzeyleri, Kura ve Atama Süreci Rehberi*

### 2.3. Haber Editoryal Kalite Kapısı (`modules/editorial_pipeline.py`)
- **Yapılacaklar:**
  - `QualityGateAgent` içine başlık kalite kontrolü ekleme: kesik (`…` / `...`), tekrarlı ifadeli ve bariz yazım hatalı (örn. `"Açladı"`) başlıkları reddetme/düzeltme; mevcut 2 hatalı kaydı (`editorial_news.json`) onarma.
  - Minimum kelime eşiğini 200 → **350 kelime** seviyesine çekme.
  - Her haber detay sayfasına şeffaf **"Kaynak Doğrulama & Editoryal Not"** ve künye/yazar (`Kamu Personel Rehberi Editoryal Kurulu`) bloğu ekleme.

### 2.4. KPSS Puan Hesaplama Aracı Sayfasını Zenginleştirme
- **Dosya:** `scripts/ssg_builder.py` (`build_kpss_calculator_page`)
- **Yapılacaklar:**
  - Mevcut **276 kelimelik** sayfaya P3 / P93 / P94 GY-GK katsayı formülü tablosu, standart sapma açıklaması, 2024–2026 örnek taban puan aralıkları ve 4 soruluk SSS bölümü ekleyerek **800+ kelimeye** çıkarma.

---

## 3. Zayıf (Thin) ve Süresi Dolan Sayfa Yönetimi (P0 / P1)

### 3.1. İndekslenecek `/ilan/` Kalite Eşiği
- **Dosya:** `scripts/ssg_builder.py` (`build_top_job_pages`)
- **Yapılacaklar:**
  - `status == "SÜRESİ DOLDU"` veya `is_cancellation == True` olan ilanları **hiçbir şekilde** yeni statik `/ilan/` sayfası veya `sitemap.xml` öğesi olarak üretmemek.
  - Yalnızca **başvuruya açık / yakında başlayacak** ve yeterli içerik derinliğine sahip (`pdf_verified=True` veya pozisyon/açıklama zenginliği eşiği geçen) en güçlü **30–40 aktif ilanı** statik sayfa olarak indekslemek.
  - PDF'siz, pozisyonsuz, tek satırlık belirsiz akademik/Resmi Gazete kırıntılarını (detaysız `"X Üniversitesi Rektörlüğünden"`) `sitemap.xml` dışında tutmak (ana sayfada resmi linkiyle listelenmeye devam eder).

### 3.2. Süresi Dolan İlanların Güvenli Yaşam Döngüsü
- Süresi dolan ilanlar `sitemap.xml`'den otomatik düşürülmeye devam edilecek (`shutil.rmtree` ile temiz 404 veya arşiv kararı verilirse `noindex, follow` + AdSense etiketi kapalı).
- Mevcut `JobPosting` JSON-LD `validThrough` tarihi ile HTML durumu %100 uyumlu tutulacak.

### 3.3. Boş / Zayıf Kategorilerin Düzenlenmesi
- **Dosyalar:** `website/index.html` (SSG şablonu), `website/assets/js/portal.js`
- **Yapılacaklar:**
  1. `portal.js` içindeki `if (matched.length < 3) matched = jobs.slice(0, 3)` hatası kaldırılacak (3'ten az ilanı olan kategori vitrinine alakasız ilan basılmayacak).
  2. Ana sayfa vitrin blokları (`Blok A/B/C`) her zaman en az 3 gerçek açık ilanı bulunan kategorilerden seçilecek (örn. *Sözleşmeli (4/B)*, *Belediye & Zabıta*, *Memur & Uzman Yrd.*), `0` açık ilanlı kategoriler (`Sağlık` şu an 0) kategori şeridinde ya gizlenecek ya da `"Güncel duyuru bekleniyor"` + rehber bağlantısı olarak dürüstçe gösterilecek.

### 3.4. Bakım, Admin ve Bot İndeks Koruması
- **`website/kariyer-robotu/index.html` & `scripts/ssg_builder.py`:** `patron_config.json` / DB bayrağında `career_robot.enabled == false` olduğu sürece `<meta name="robots" content="noindex, nofollow">` uygulanacak (bayrak açıldığında otomatik `index, follow` olacak).
- **`website/admin/index.html`:** `https://www.cia.gov/` yönlendirmesi kaldırılacak (dosya temizlenecek veya `noindex, nofollow` ile güvenli çıkışa alınacak).
- **`website/robots.txt`:** `Disallow: /admin/`, `Disallow: /patron/`, `Disallow: /data/temp/` kuralları eklenecek; `Mediapartners-Google` için `Allow: /` açık tutulacak.

---

## 4. Politika, Reklam Temizliği ve E-E-A-T Güven Altyapısı (P0 / P1)

### 4.1. Üçüncü Parti Reklam & Script Kontrolü
- Kod tabanı denetiminde Magfi, Taboola, MGID, Adsterra, PopAds gibi **hiçbir istenmeyen üçüncü parti reklam ağı bulunmamıştır** (`ca-pub-6698554585648483` AdSense + `ads.txt` temizdir).
- **Kapsamlı Politika İyileştirmesi (`scripts/ssg_builder.py`):**
  - `render_page_shell(..., include_adsense: bool = True)` parametresi eklenecek.
  - **AdSense scripti yalnızca zengin içerikli editoryal/ilan/rehber/araç sayfalarında yüklenecek:** `/`, `/ilan/<slug>/`, `/haberler/`, `/haber/<slug>/`, `/rehber/`, `/rehber/<slug>/`, `/araclar/kpss-puan-hesaplama/` (800+ kelime sonrası), `/sss/`.
  - **AdSense scripti şu sayfalardan kaldırılacak:** `/iletisim/`, `/kullanim-kosullari/`, `/gizlilik-politikasi/`, `/cerez-politikasi/`, `/hakkimizda/`, `/kariyer-robotu/`, `/patron/`, `/admin/`.

### 4.2. Kurumsal / Yasal & E-E-A-T Sayfalarını Güçlendirme
- **`/hakkimizda/` (214w → 550+w):** Editoryal Yayın İlkeleri, 4 aşamalı kaynak doğrulama süreci, içerik düzeltme/tekzip prosedürü, bağımsızlık beyanı ve açık yayın künyesi.
- **`/iletisim/` (109w → 300+w):** Kurumsal iletişim kanalları, ilan düzeltme/tekzip formu rehberi, 24 saat inceleme taahhüdü ve sık sorulan destek soruları.
- **`/kullanim-kosullari/` (145w → 450+w):** Resmî kurumlarla bağımsızlık sınırı, sorumluluk reddi, fikri mülkiyet ve telif hakları, değişiklik bildirimi.
- **`/cerez-politikasi/` (Yeni sayfa — 400+w):** Google AdSense çerezleri, analitik/tema `localStorage` kalemleri, çerezleri kapatma/yönetme adımları; tüm footer'lara link eklenecek ve `sitemap.xml`'e dahil edilecek.
- **`/gizlilik-politikasi/`:** Güncel Aralık 2026 tarihi ve `/cerez-politikasi/` iç bağlantısı.

### 4.3. Site İçi Linkleme (Internal Linking)
- Her sayfadan Header/Footer ile ana kategorilere, rehberlere, haberlere ve yasal sayfalara temiz geçiş sağlanacak.
- Ana sayfa → İlan Detay (`/ilan/<slug>/`) → Benzer İlanlar & Rehberler döngüsü kurularak **0 yetim sayfa** ve **0 kırık link** garantilenecek.

---

## 5. Doğrulama Kapısı (`check_adsense_readiness.py`) & Yeniden Başvuru Protokolü

Uygulama sonunda tüm sistem şu otomatik eşiklerden geçirilecektir:
1. **Ana Sayfa (`index.html`):** `0` adet `skeleton-card`, `0` adet `Yükleniyor...`, `0` adet `... ilan`, `>= 12` adet `/ilan/` linki, `>= 6` adet `/haber/` linki, `<main>` içinde `>= 900` kelime.
2. **İlan Sayfaları (`/ilan/`):** Ortalama `>= 550` kelime, çiftler arası ortalama Jaccard benzerliği `< %45`, `0` süresi dolmuş ilan, `0` belirsiz `...Rektörlüğünden` ham H1, `>= %80` sayfada yapısal kadro/nitelik tablosu veya PDF özeti.
3. **Rehber & Araç Sayfaları:** Tüm `/rehber/` sayfaları `>= 900` kelime, `/araclar/kpss-puan-hesaplama/` `>= 800` kelime, `FAQPage` + `Article` JSON-LD geçerli.
4. **Haber Sayfaları:** Tüm `/haber/` sayfaları `>= 350` kelime, `0` kesik/yazım hatalı başlık.
5. **Teknik & Politika:** `0` kırık iç link, `website/` ↔ `docs/` **%100 parite**, `/admin/` temizlenmiş, `/kariyer-robotu/` bakım modunda `noindex`, yasal/iletişim/hakkımızda/robot sayfalarında `0` AdSense scripti, `ads.txt` ve `robots.txt` geçerli.

### Yeniden İncelemeye Göndermeden Önceki Adımlar (Deploy Sonrası)
1. Değişiklikler GitHub'a pushlanıp GitHub Pages canlıya geçtikten sonra **Google Search Console → URL Denetimi → "Test Edilen Sayfayı Görüntüle > HTML"** ekranından ana sayfa, 2 ilan sayfası, 2 rehber ve 2 haberin ham HTML çıktısının dolu geldiğini doğrulayın.
2. Search Console'da güncel `https://kamupersonelrehberiniz.me/sitemap.xml` haritasını yeniden gönderin.
3. Google botlarının yeni zenginleştirilmiş sayfaları tarayıp önbelleği güncellemesi için **7–10 gün** bekleyin (`site:kamupersonelrehberiniz.me` ile yeni başlıkların indekslendiğini görün) ve ardından AdSense panelinden **İnceleme İste** butonuna basın.
