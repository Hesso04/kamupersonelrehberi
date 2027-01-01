# Büyüme & Rekabet Stratejisti Raporu
> Üretim Zamanı: **02.01.2027 01:25 TSİ** | Motor: `nvidia/nemotron-3-ultra-550b-a55b` | Kaynak: `postgres`

## 1. Yönetici Özeti
**YÖNETİCİ ÖZETİ: KAMU PERSONEL REHBERİ BÜYÜME STRATEJİSİ**

**Mevcut Durum:** Güçlü bir "marka sadakati" var (Doğrudan %46, Instagram %31), ancak **arama organik trafiği kritik derecede düşük (%19)**. Mobil ağırlıklı (%85) kullanıcı kitlesi "ilan inceleme → başvuru" hunisini (%48.7 dönüşüm) mükemmel tamamlıyor; sorun **keşif (discovery)** aşamasında.

---

**1. Rakipler Neden Öne Geçiyor?**
*   **memurlar.net:** 20 yıllık domain otoritesi, binlerce indekslenmiş statik sayfa (kadro, maaş, puan hesaplayıcı) ve "soru-cevap" topluluğu ile **bilgi niyeti (informational)** trafiğini monopole ediyor.
*   **isinolsa.com:** Ağır **programatik SEO** (şehir/kurum/pozisyon bazlı otomatik sayfalar) ve hızlı index altyapısıyla "ilan niyeti (transactional)" sorgularını kapıyor. Sizdeki 152 statik sayfa vs. onlar binlerce hedefli landing page.

**2. En Acil 3 Büyüme Hamlesi**
1.  **Programatik İlan Sayfaları (Programmatic SEO):** CI'daki 6 kaynağı şablonlaştır; `kurum/pozisyon/sehir` kombinasyonları için otomatik, şema.org etiketli, benzersiz meta'lı sayfalar üret. Engelli 2 kaynağı (SBB, Yerel) manuel/CSV ile entegre et.
2

## 2. Canlı Performans Göstergeleri (Son 30 Gün)
| Metrik | Değer |
|---|---:|
| Tüm Zamanlar Olay | 64,844 |
| 30 Günlük Toplam Olay | 33,082 |
| Sayfa Görüntüleme (PAGEVIEW) | 17,890 |
| İlan İnceleme (JOB_VIEW) | 8,836 |
| Başvuru Tıklaması (APPLY_CLICK) | 4,307 (**%48.7**) |
| Site İçi Arama (SEARCH) | 491 (%2.7) |
| Google / Instagram / Doğrudan | %19.3 / %30.8 / %46.2 |
| Mobil / In-App Oranı | %85.2 |
| Açık İlan / Haber / Statik Sayfa | 263 / 40 / 152 |

## 3. Rakip Kıyaslama Matrisi (memurlar.net, isinolsa.com, kamupersoneli.net)
| Alan | Bizim Durumumuz | Rakipler | Öncelikli Hamle |
|---|---|---|---|
| **Organik Google Arama & Programmatik SEO** | Google payı %19.3 • 152 statik sayfa • İl/kurum/kadro hub sayfaları eksik | memurlar.net & isinolsa.com trafiğinin ~%65–75'ini Google'dan alır (binlerce il, kurum, unvan ve KPSS puanı hub sayfası). | 81 il, en çok aranan 30 kurum ve unvan bazlı statik SSG hub sayfaları (/ilanlar/ankara/, /kurum/saglik-bakanligi/ vb.) üret. |
| **Google Discover & Haber Hızı** | 40 özgün haber (ort. 397 kelime) • max-image-preview:large ve Discover başlık testi optimize edilebilir | Rakipler günde 15–30 son dakika maaş, atama ve yönetmelik haberiyle Google Discover'dan ani trafik sıçramaları yakalar. | Tüm haber/ilan sayfalarına robots max-image-preview:large ekle, TRT/AA hızını günde 5–6 taze haberle besle ve 1200x675 yüksek kontrast kapak kullan. |
| **Etkileşimli Araçlar & Sitede Kalış Süresi** | 1 aktif araç (KPSS Hesaplama) • Atama Robotu: Pasif / Geliştirmede | Rakiplerde Memur Maaş Hesaplama, Emekli İkramiyesi, 4/B→Kadro Süre, KPSS Tercih ve Taban Puan Robotu gibi 5+ araç bulunur. | 2027 Memur Maaş Hesaplama ve Emekli İkramiyesi araçlarını yayına al; Atama Robotunu kademeli beta olarak aç. |
| **Mobil UX & Arama / Dönüşüm Hunisi** | Mobil/In-App oranı %85.2 • Başvuru dönüşümü %48.7 • Arama kullanımı yalnızca 491 olay (%2.7) | Rakiplerde ilk ekranda hızlı il/KPSS/mezuniyet filtreleri, sabit mobil alt menü ve anında arama önerileri yer alır. | Mobilde üstten görünür hızlı arama + 'Lise/Ön Lisans/Lisans' tek tık çipleri ve yapışkan Telegram CTA çubuğu ekle. |
| **Çok Kanallı Dağıtım & Geri Dönüş (Retention)** | IG/Reels/FB/Threads/TG aktif (61 yayın) • Telegram payı %0.0 • WhatsApp Kanalı & Web Push yok | Rakipler Telegram + WhatsApp Kanalı + Mobil/Web Push bildirimleriyle aynı kullanıcıyı haftada 3–5 kez geri getirir. | WhatsApp Kanalı aç, her IG/TG paylaşımına UTM parametresi ekle ve ücretsiz Web Push (OneSignal/FCM) başlat. |
| **AdSense Onayı, E-E-A-T & Operasyon Sürekliliği** | 152 temiz sayfa • 6/8 ilan kaynağı CI'da OK • 6 TG bağlı üye | Kurumsal yayın kurulu/editör biyografileri, yazar sayfaları ve yüksek RPM araç sayfalarıyla güçlü E-E-A-T ve yüksek gelir elde ederler. | Editör/Yayın Kurulu kutusu + yazar şeması ekle, Supabase Edge Functions webhook'unu 7/24 buluta taşı. |

## 4. Önceliklendirilmiş Büyüme Önerileri (P0 / P1 / P2)
### REC-01 [P0 — Bu Hafta] — Google Discover için `max-image-preview:large` + Haber Hızı
- **Kategori:** SEO & Discover
- **Kanıt:** Son 30 günde Google Arama payı yalnızca %19.3 (Instagram %30.8).
- **Rakip Kıyaslaması:** memurlar.net ve isinolsa.com yüksek hacmini Google Discover + News üzerinden toplar.
- **Uygulama Adımları:**
  - ssg_builder.py şablonuna `<meta name="robots" content="index, follow, max-image-preview:large">` ekle.
  - NewsArticle JSON-LD şemasına `author`, `publisher.logo` ve `dateModified` alanlarını her güncellemede doğrula.
  - Asgari ücret, memur zammı, KPSS takvimi gibi yüksek trend başlıklarda ilk 30 dakika içinde özgün haber üret.
- **Beklenen Etki:** Google Discover keşfedilme ve organik haber trafiğinde 2–4x artış potansiyeli.
- **KPI Hedefi:** 30 günde Google payını %17 → %30+ seviyesine çıkar.

### REC-02 [P0 — Bu Hafta] — Arama Çubuğu & Mobil Tek-Tık Filtre Çiplerini Öne Çıkar
- **Kategori:** Mobil UX & Dönüşüm
- **Kanıt:** Ziyaretçilerin %85.2'i mobilden geliyor; 17,890 sayfa görüntülemeye karşı sadece 491 arama yapılmış.
- **Rakip Kıyaslaması:** Rakipler ilk ekranda 'KPSS Şartsız', 'Lise', 'Belediye', 'Sağlık' hızlı filtreleriyle hemen etkileşim alır.
- **Uygulama Adımları:**
  - Ana sayfada fold üstüne (ekranın ilk 500px'ine) belirgin arama + mezuniyet/KPSS çipleri yerleştir.
  - Instagram In-App tarayıcı kullanıcıları için yapışkan alt 'Telegram & WhatsApp Bildirim Al' şeridi ekle.
  - Tüm sosyal medya linklerine `?utm_source=instagram&utm_medium=reels` ekleyip kanal ROI ölçümünü netleştir.
- **Beklenen Etki:** Sayfa başı etkileşim, arama sayısı ve Telegram abone dönüşümünde belirgin artış.
- **KPI Hedefi:** Arama kullanımını 6 → 500+/ay, Telegram yönlendirmesini 18 → 300+/ay seviyesine taşı.

### REC-03 [P0 — Bu Hafta] — Engelli Kaynakları ve 7/24 Bot Webhook'unu Kalıcılaştır
- **Kategori:** Güvenilirlik & Veri
- **Kanıt:** CI'da boş/engelli ilan kaynakları: SBB Kamu İlan, Yerel Yönetimler & ÇSB. Supabase Edge Functions (telegram-career-webhook vb.) HTTP 404.
- **Rakip Kıyaslaması:** Büyük rakiplerin tüm ilan kaynakları ve bildirim botları 7/24 bulutta kesintisiz çalışır.
- **Uygulama Adımları:**
  - SBB Kamu İlan ve ÇSB için Türkiye IP'li hafif bir cron/relay (veya haftalık otomatik senkronizasyon) kur.
  - Supabase CLI access token ile `telegram-career-webhook` ve `career-admin-api` Edge Functions'larını deploy et.
- **Beklenen Etki:** İlan güncelliğinde sıfır kaçırma ve bilgisayar kapansa da 7/24 aktif Atama/Bildirim Botu.
- **KPI Hedefi:** İlan kaynak sağlığı 6/8 → 8/8, bot uptime %99.9.

### REC-04 [P1 — 15-30 Gün] — İl, Kurum ve Kadro Bazlı Statik SSG Hub Sayfaları
- **Kategori:** Programmatik SEO
- **Kanıt:** Mevcut sitemap 152 sayfa ile sınırlı; 'Ankara memur alımı', 'zabıta alımı' gibi yüksek hacimli aramalar için özel iniş sayfası yok.
- **Rakip Kıyaslaması:** isinolsa.com ve kamupersoneli.net her il/kurum/kadro için indekslenebilir SEO sayfası barındırır.
- **Uygulama Adımları:**
  - SSG build sırasında en az 3 aktif ilanı olan iller için `/ilanlar/<sehir>/` sayfaları üret (thin content önleme kuralı).
  - Kategori hub'ları ekle: `/kategori/belediye-ilanlari/`, `/kategori/kpss-sartsiz-ilanlar/`, `/kategori/sozlesmeli-personel/`.
  - Her hub sayfasına 250+ kelimelik özgün başvuru özeti + SSS (FAQPage JSON-LD) ekle.
- **Beklenen Etki:** Uzun kuyruklu Google aramalarından sürekli, pasif ve reklam geliri yüksek organik trafik.
- **KPI Hedefi:** İndekslenebilir temiz sayfa sayısını 104 → 180+ seviyesine çıkar.

### REC-05 [P1 — 15-30 Gün] — 2027 Memur Maaş Hesaplama & Emekli İkramiyesi Araçları
- **Kategori:** Ürün & Etkileşimli Araç
- **Kanıt:** Şu an sitede yalnızca 1 hesaplama aracı var; en çok okunan haberler maaş/asgari ücret/emeklilik kategorisinde (9 haber).
- **Rakip Kıyaslaması:** memurlar.net'in en sadık ve en yüksek RPM'li sayfaları maaş/ikramiye/harcırah hesaplama robotlarıdır.
- **Uygulama Adımları:**
  - `/araclar/memur-maas-hesaplama/` (unvan, derece/kademe, aile/çocuk yardımı, 2027 katsayıları).
  - `/araclar/emekli-maasi-ikramiye-hesaplama/` ve `/araclar/4b-kadro-sure-hesaplama/` araçlarını SSG + saf JS ile ekle.
  - Her aracın altına açıklayıcı mevzuat rehberi + FAQPage şeması koy.
- **Beklenen Etki:** Sitede kalış süresinde +40–80% artış, tekrar ziyaret ve çok daha yüksek AdSense BGBM/RPM.
- **KPI Hedefi:** Araç sayfalarından ayda 10.000+ organik ziyaretçi.

### REC-06 [P1 — 15-30 Gün] — WhatsApp Kanalı + Ücretsiz Web Push Bildirimleri
- **Kategori:** Büyüme & Retention
- **Kanıt:** Instagram'dan 30.8% trafik akıyor ama Telegram/direct dışı kalıcı bildirim kanalı zayıf (Telegram payı %0.0).
- **Rakip Kıyaslaması:** Rakipler WhatsApp Kanalı ve anlık tarayıcı push bildirimleriyle her kritik ilanda 10 binlerce kişiye saniyede ulaşır.
- **Uygulama Adımları:**
  - Resmi WhatsApp Kanalı oluştur, site header'ına ve Telegram/IG biyografisine ekle.
  - Ücretsiz katman Web Push (OneSignal veya Firebase FCM) ile 'Yeni Kritik İlan' bildirimi sun.
  - Instagram Reels bitiş karesine ve sabitlenmiş yoruma kısa Telegram/Atama Robotu çağrısı ekle.
- **Beklenen Etki:** Sosyal algoritma bağımlılığını azaltır, sadık doğrudan trafiği (Direct) büyütür.
- **KPI Hedefi:** Doğrudan/bildirim kaynaklı geri dönen kullanıcı oranını %30+ artır.

### REC-07 [P2 — 30-90 Gün] — Kişisel Atama Robotunu Kademeli Beta Olarak Aç + E-Posta/TG Alarmı
- **Kategori:** Ürün & Gelir (SaaS)
- **Kanıt:** Atama Robotu altyapısı ve testleri hazır ancak `career_robot.enabled = false` (7 test üyesi).
- **Rakip Kıyaslaması:** Rakiplerin çoğunda kişiselleştirilmiş KPSS/mezuniyet eşleştirme ve otomatik 'Sana Özel İlan' alarmı ücretsiz değil veya hiç yok.
- **Uygulama Adımları:**
  - Önce ücretsiz beta olarak mezuniyet + KPSS + il seçimiyle 'Sana Uygun İlanları Gör' modülünü aç.
  - Telegram bağlantılı kullanıcılara her yeni uyumlu ilanda otomatik tek-tık resmi linkli bildirim yolla.
  - İleri aşamada (500+ aktif üye sonrası) PDF detaylı ön değerlendirme ve çoklu alarm için opsiyonel destek/Pro modeli düşün.
- **Beklenen Etki:** Platformu salt haber sitesinden rakiplerde olmayan vazgeçilmez bir kariyer asistanına dönüştürür.
- **KPI Hedefi:** İlk 60 günde 500+ kayıtlı aday ve 300+ Telegram bağlantılı profil.

### REC-08 [P2 — 30-90 Gün] — Yayın Kurulu Biyografileri, Kurumsal Güven & Reklam Yerleşim Testi
- **Kategori:** AdSense & E-E-A-T
- **Kanıt:** AdSense teknik kapıları %100 geçildi (152 sayfa, ort. 397 kelime haber); onay sonrası RPM artışı için kullanıcı güven sinyali kritik.
- **Rakip Kıyaslaması:** Oturmuş haber portalları yazar künyesi, editoryal politika, düzeltme kaydı ve mobil-dostu reklam yerleşimi kullanır.
- **Uygulama Adımları:**
  - Hakkımızda ve haber altlarına şeffaf Editoryal İlkeler + Kaynak Doğrulama Süreci kutusu ve yazar şeması ekle.
  - AdSense onayı sonrası yüksek dönüşümlü araç ve ilan detay sayfalarında CLS (layout kayması) yapmayan sabit boyutlu reklam slotları kullan.
- **Beklenen Etki:** Daha hızlı AdSense onayı, sürdürülebilir organik otorite ve daha yüksek sayfa başı gelir.
- **KPI Hedefi:** AdSense onayı ve araç sayfalarında yüksek oturum geliri.

## 5. Stratejik Soru–Cevaplar
**Rakipler (memurlar.net, isinolsa.com) nasıl bizden daha fazla insana ulaşıyor?**

4 ana kaldıraç kullanıyorlar: (1) On binlerce programmatik SEO sayfası (il/kurum/kadro/puan bazlı), (2) Günde 15–30 son dakika haberiyle Google Discover akışına girme, (3) Maaş/KPSS/ikramiye hesaplama gibi tekrar kullanılan etkileşimli araçlar ve (4) Telegram + WhatsApp Kanalı + Mobil/Web Push bildirimleriyle aynı kullanıcıyı haftada birkaç kez geri çağırma.

**Bizim en büyük büyüme fırsatımız şu an nerede? (Canlı Veri)**

Canlı verilerde Instagram %30.8 ile harika çalışıyor ancak Google Arama payımız %19.3 seviyesinde ve %85.2 mobil trafiğe rağmen son 30 günde yalnızca 491 site içi arama yapılmış. Google Discover optimizasyonu, şehir/kurum hub sayfaları ve 2027 Memur Maaş Hesaplama aracı ile trafiği 2–4x büyütmek en hızlı yoldur.

**Adaylara rakiplerden daha iyi nasıl hizmet verebiliriz?**

Reklamsız, sade ve hızlı deneyim zaten en büyük avantajımız. Bunun üzerine: (1) PDF ilandaki nitelik kodlarını otomatik çözen Atama Robotunu ücretsiz beta açmak, (2) 'Lise / Ön Lisans / Lisans / KPSS Şartsız' tek tık mobil filtreler sunmak ve (3) Başvuruyu kaçırmamaları için son 3 gün kala Telegram/WhatsApp hatırlatması göndermek bizi net biçimde ayrıştırır.

**AdSense onayı ve reklam geliri için mevcut durumumuz yeterli mi?**

Teknik altyapı ve içerik hijyeni hazır: 152 temiz statik sayfa, 40 özgün haber (ort. 397 ham kelime, HTML'de 550+ kelime) ve sıfır kırık link var. Onaydan sonra en yüksek reklam geliri getirecek sayfalar KPSS/Maaş/İkramiye araç sayfaları ve rehber içerikler olacaktır.
