# Kamu Atama ve Kariyer Rehber Robotu — Kapsamlı Teknik Denetim & Geliştirme Planı

**Hazırlanma Tarihi:** 16 Aralık 2026  
**Kapsam:** [website/kariyer-robotu/index.html](file:///c:/projeler/kamupersonelrehberi/website/kariyer-robotu/index.html), [career_robot_app.js](file:///c:/projeler/kamupersonelrehberi/website/assets/js/career_robot_app.js), [career_engine.js](file:///c:/projeler/kamupersonelrehberi/website/assets/js/career_engine.js), [career_engine.py](file:///c:/projeler/kamupersonelrehberi/modules/career_engine.py), [career_entitlements.js](file:///c:/projeler/kamupersonelrehberi/website/assets/js/career_entitlements.js), [career_knowledge_base.py](file:///c:/projeler/kamupersonelrehberi/modules/career_knowledge_base.py), [notify_career_matches.py](file:///c:/projeler/kamupersonelrehberi/scripts/notify_career_matches.py), [pdf_position_extractor.py](file:///c:/projeler/kamupersonelrehberi/modules/pdf_position_extractor.py), [payment-webhook](file:///c:/projeler/kamupersonelrehberi/supabase/functions/payment-webhook/index.ts), [career-admin-api](file:///c:/projeler/kamupersonelrehberi/supabase/functions/career-admin-api/index.ts).

---

## 1. Mevcut Durum Özeti

Atama Robotu şu an `site_feature_flags.career_robot.enabled = false` ve `paywall_enabled = false` bayraklarıyla güvenli bakım/geliştirme modunda (`noindex, nofollow`) beklemektedir. Mimari olarak:
- **Python ↔ Node.js Karar Motoru Paritesi:** 25 persona × 50 ilan + v4.0 5 profil × 230 canlı ilan testinde `%100 bit-exact` parite çalışmaktadır.
- **Bilgi Tabanı:** 213 ÖSYM nitelik kodu, 92 geçmiş atama kaydı (`historical_placements.json`), 657 4/A–4/B–4/D–399 KİT–375 KHK statü matrisi ve sertifika koçluk rehberleri mevcuttur.
- **Güvenlik:** Firebase RS256 JWKS doğrulamalı `career-admin-api`, HMAC imzalı `payment-webhook` ve Supabase RPC güvenlik katmanı çalışır durumdadır.

Buna karşın 11 farklı aday profiliyle yapılan canlı davranış testleri ve kod taraması sonucunda aşağıdaki **kritik çelişkiler, yanlış pozitifler, eksik sınav modülleri ve ürün/SaaS tutarsızlıkları** tespit edilmiştir.

---

## 2. Tespit Edilen Hatalar, Çelişkiler ve Eksikler (Öncelik Sırasıyla)

### Faz 0 (P0) — Kritik Hatalar & Yanlış Eşleşmeler (Hemen Düzeltilmeli)

1. **Pilot / Özel Lisans Yanlış Pozitifi (`is_pilot`)**
   - **Konum:** [career_engine.py](file:///c:/projeler/kamupersonelrehberi/modules/career_engine.py#L2565-L2567) ve [career_engine.js](file:///c:/projeler/kamupersonelrehberi/website/assets/js/career_engine.js).
   - **Sorun:** `req_v2.is_pilot == True` olan ilanlar (ör. İlan `#1865` Emniyet Genel Müdürlüğü Sözleşmeli Pilot Uçak Alımı) adayda pilot/SHGM lisansı olup olmadığına bakılmaksızın yalnızca `WARN` üretmektedir. 11 profil testinde KPSS 2024 süresi dolmuş İktisat mezunu, 36 yaşındaki Hukuk mezunu ve KPSS P3'ü bile olmayan pek çok lisans adayı bu ilanı **"Uygun Aktif"** listesinde görmektedir.
   - **Çözüm:** `is_pilot` (ve ileride özel mesleki ruhsat gerektiren uçuş/kaptan/yeminli uzman vb.) ilanları genel adayların **Uygun İlanlar** sekmesine değil; profilde ilgili lisans sertifikası yoksa **Kıl Payı / Özel Lisans Gerektirenler** veya **Elendi (`special_license`)** grubuna alınmalı; aynı şekilde `military_status` ve yaş (`max_age=35`) kuralları da kontrol edilmelidir.

2. **Çapraz Kaynak Mükerrer İlanların Aday Listesinde İki Kez Çıkması**
   - **Konum:** [export_website_data.py](file:///c:/projeler/kamupersonelrehberi/scripts/export_website_data.py).
   - **Sorun:** Aynı açık alım farklı kaynaklardan kazındığında (`BİK` + `Kariyer Kapısı` veya `Resmi Gazete` + `Kariyer Kapısı`) tekilleştirme tüm çiftleri yakalayamıyor. Canlı veri taramasında tespit edilen örnekler:
     - `Nükleer Düzenleme Kurumu` (`#1946` ve `#1981`)
     - `TİKA Alan Uzmanı` (`#1966` ve `#1983`)
     - `TCDD Müfettiş Yardımcısı` (`#1885` ve `#1908`)
     - `Yurtdışı Türkler ve Akraba Topluluklar (YTB)` (`#1799` ve `#1837`)
     - `Et ve Süt Kurumu` (`#1833` ve `#1834`)
   - **Çözüm:** `export_website_data.py` tekilleştirme anahtarına normalize kurum adı + aynı `application_end_date` + ortak kadro/kelime Jaccard eşiği (`>= 0.65`) eklenerek daha yüksek `pdf_verified`/pozisyon sayısına sahip kayıt korunmalı, diğeri birleştirilmelidir.

3. **`military_status` (Askerlik Durumu) Hayalet Alanı**
   - **Konum:** [index.html](file:///c:/projeler/kamupersonelrehberi/website/kariyer-robotu/index.html#L927-L933) ve `career_robot_app.js` içinde 12 referans; buna karşılık `career_engine.py` ve `career_engine.js` içinde **0 referans**.
   - **Sorun:** Kullanıcıdan "Tamamlandı / Tecilli / Muaf" bilgisi toplanıyor fakat değerlendirme motoru bunu hiçbir kuralda (`ASKERI_EMNIYET`, `Gümrük/Muhafaza`, `İKM`, `Zabıta`, genel `657` bilgi notu) kullanmıyor.
   - **Çözüm:** `extract_job_requirements_v2()` içine `requires_military_completed` (ör. "askerliğini yapmış veya muaf olmak", "fiilen askerlik hizmetini tamamlamış") ayrıştırıcısı eklenmeli; yalnızca tecilli erkek adaylar bu ilanlarda `FAIL`/`WARN` ayrımıyla bilgilendirilmelidir.

4. **İlköğretim / Ortaokul Mezunlarının Robot Profilinde Seçilememesi**
   - **Konum:** [index.html](file:///c:/projeler/kamupersonelrehberi/website/kariyer-robotu/index.html#L830-L834) ve sihirbaz adım 1.
   - **Sorun:** Ana sayfadaki "Ne Mezunusunuz?" barında İlkokul/Ortaokul bulunmasına ve `career_engine.py`'nin `ilkogretim` düzeyini desteklemesine rağmen Atama Robotu profil editöründe yalnızca `ortaogretim`, `onlisans`, `lisans` seçenekleri yer alıyor.
   - **Çözüm:** Profil formuna ve sihirbaza `ilkogretim` (İlkokul / Ortaokul — İŞKUR & Kura) seçeneği eklenmelidir.

5. **`strict_city_only` Şehir Filtresinin PDF-Doğrulanmamış / Boş Şehirlerde Gevşek Kalması**
   - **Konum:** [career_engine.py](file:///c:/projeler/kamupersonelrehberi/modules/career_engine.py) ve [export_website_data.py](file:///c:/projeler/kamupersonelrehberi/scripts/export_website_data.py).
   - **Sorun:** `preferred_cities=["Ankara"]` ve `strict_city_only=True` seçildiğinde, ilanda `"Türkiye Geneli / İlanda Belirtilen İller"` yazdığı ve `req_v2.cities` boş kaldığı için aslında başka bir ilin belediye/üniversite dışı merkez dışı alımı olsa bile aktif eşleşmelere girebiliyor (testte `20` şehir-dışı etiketli ilan aktif listeye girdi).
   - **Çözüm:** `pdf_position_extractor.py` prompt'unda `cities` listesinin pozisyon/kılavuz metninden il adlarıyla zorunlu çıkarılması ve kurum adındaki il/üniversite bilgisinin (`Ankara`, `Bolu`, `Niğde` vb.) `extract_cities_from_texts()` içine yedek olarak bağlanması sağlanmalıdır.

---

### Faz 1 (P1) — Sınav Kapsamı, Eksik Profil Alanları ve İç Linkleme

6. **EKPSS Puanı ve 4 Yıllık Yasal Geçerlilik Döngüsü**
   - **Durum:** `prof-disability` ("Engelli Raporum / EKPSS Hakkım Var") seçeneği mevcut, ancak kullanıcı **EKPSS puanını (`ekpss_score`)** giremiyor ve [career_rules_v2.json](file:///c:/projeler/kamupersonelrehberi/website/data/career_rules_v2.json) `kpss_validity_calendar` dizisinde yalnızca **2 yıllık KPSS** (2024/2026 B Grubu) yer alıyor. Oysa EKPSS puanı yasal olarak **4 yıl** geçerlidir.
   - **Çözüm:** Profil modalına/sihirbaza `ekpss_score` ve `ekpss_exam_date` alanı eklenmeli; `track == "EKPSS"` ilanlarında KPSS P3 yerine EKPSS puanı ve 4 yıllık geçerlilik hesabı çalıştırılmalıdır.

7. **Akademik Kadrolar (ALES) & `open_to_academic` Kontrolü**
   - **Durum:** Kullanıcı `prof-academic` (`yl` / `doktora` / `docent`) seçtiğinde 45 akademik ilan anında `Uygun Aktif` listesine geliyor (`doktora_akademik` testinde `45` ilan çıktı); ancak ALES puanı alanı (`ales_score`) ve akademik kadroları gizleme/açma anahtarı (`open_to_academic`) bulunmuyor.
   - **Çözüm:** Profil formuna `ales_score` ve `open_to_academic` (varsayılan `False` veya yüksek lisans/doktora seçilince aktif) anahtarı eklenmelidir.

8. **KPSS-A Puan Türleri (P4, P14, P35, P48 vb.) & Kariyer Sınavları**
   - **Durum:** `open_to_kpss_a` açık olduğunda yalnızca `kpss_scores.P3` toplanıyor. Oysa Hazine ve Maliye Kontrolörlüğü `KPSSP48`, Kaymakamlık/İdari Yargı özel sınav, Müfettiş Yardımcılığı P4/P14/P35 istemektedir.
   - **Çözüm:** KPSS A seçeneği açıldığında en azından P35/P48/alan puanı veya "KPSS-A Puanım Var (En Yüksek Alan Puanı)" opsiyonel alanı açılmalı; ayrıca `is_tus_dus` benzeri mesleki barajlar net ayrılmalıdır.

9. **Doğrudan `/ilan/<slug>/` İç Linklemesi (`detail_url`)**
   - **Konum:** [career_robot_app.js](file:///c:/projeler/kamupersonelrehberi/website/assets/js/career_robot_app.js) (`0` `detail_url` referansı).
   - **Çözüm:** Robot eşleşme kartlarındaki "İlan Detayını Gör" butonları `job.detail_url` varsa doğrudan SSG ile üretilmiş [kadro tablosu & analiz sayfasına](/ilan/...) açılmalı, yoksa kaynak URL / portal modalına gitmelidir.

---

### Faz 2 (P2) — AI Danışman, Bildirim Altyapısı ve Ödeme (SaaS) Tutarlılığı

10. **AI Danışman Mimari Şeffaflığı (Yerel Kural Tabanlı vs Gerçek LLM)**
    - **Konum:** [career_robot_app.js](file:///c:/projeler/kamupersonelrehberi/website/assets/js/career_robot_app.js#L4708-L4746) ve [career_entitlements.js](file:///c:/projeler/kamupersonelrehberi/website/assets/js/career_entitlements.js#L36-L168).
    - **Çelişki:** Mevcut "AI Kariyer & Atama Danışmanı" arka planda gerçek bir LLM API çağırmak yerine `buildLocalCounselorReply(q)` ile tamamen istemci taraflı kural tabanlı yanıtlar üretmektedir; ancak `paywall_enabled=true` açıldığında Pro/VIP paketlerinde `15 / 500 / Sınırsız AI mesajı` kotasına bağlanmaktadır.
    - **Çözüm (Seçenek A — Önerilen):** Mevcut `buildLocalCounselorReply` hızlı kurallarını ücretsiz/kotasız tutup Pro/VIP AI sohbeti için Supabase Edge Function üzerinden (NVIDIA NIM + adayın eşleşme bağlamı ile) gerçek bir RAG danışman uç noktası devreye almak; veya **(Seçenek B)** Pro paketinde AI kota sınırlaması yerine yalnızca gerçek veri tabanlı özellikleri (PDF kadro tabloları, 30 slot optimizasyonu, bildirim radarı) öne çıkarmak.

11. **Otomatik Bildirim Altyapısı (E-posta & Tek Tık Telegram)**
    - **Durum:** [notify_career_matches.py](file:///c:/projeler/kamupersonelrehberi/scripts/notify_career_matches.py) kuru çalıştırmasında `email=unconfigured` raporlanmaktadır; Telegram bağlantısı ise kullanıcının manuel Chat ID kopyalamasına dayanmaktadır.
    - **Çözüm:**
      - GitHub Actions sırlarına Resend / SMTP (`RESEND_API_KEY` veya `SMTP_HOST/USER/PASS`) eklenerek e-posta özetlerinin aktif edilmesi.
      - Bot tarafında `/start link_...` deep-link (`https://t.me/Atamabildirim_bot?start=...`) desteklenerek Chat ID'nin otomatik bağlanması (kullanıcının elle sayı girmemesi).

12. **Ödeme Akışı (`checkout_url` + Shopier / PayTR Entegrasyonu)**
    - **Durum:** `site_feature_flags.career_robot.checkout_url` şu an `""` (boş olduğu için `/iletisim/` sayfasına yönlenir) ve [payment-webhook](file:///c:/projeler/kamupersonelrehberi/supabase/functions/payment-webhook/index.ts#L92) `firebase_uid` eşlemesi bekler.
    - **Çözüm:** Shopier/PayTR tarafında dinamik `custom_uid=<firebase_uid>` parametresiyle yönlendirme URL'si (`checkout_url`) tanımlanmadan `paywall_enabled=true` açılmamalıdır. Ayrıca test üye (`1` kayıt) ile uçtan uca sandbox webhook testi doğrulanmalıdır.

---

### Faz 3 (P3) — Kod Mimarisi, UX ve SEO / AdSense Hazırlığı

13. **Monolitik İstemci JS Bölünmesi & Stil Sürümleme**
    - **Durum:** `career_robot_app.js` **5.946 satır** ve `career-robot.css` **4.534 satır** tek dosya boyutuna ulaşmıştır; `kariyer-robotu/index.html` `/assets/css/portal.css?v=8.5.0` yüklerken ana sayfa `8.3.0` kullanmaktadır.
    - **Çözüm:** Yeni özellikler eklenirken sihirbaz, AI danışman ve tercih stüdyosu alt modüllere (`career_wizard.js`, `career_shortlist.js`) ayrılmalıdır; tüm ortak CSS sürümleri `ssg_builder.py` üzerinden senkronize tutulmalıdır.

14. **Takvim Güncelliği ve Robotun Yayına Açılma Kontrol Listesi**
    - **Durum:** `career_robot_app.js:22` `FALLBACK_OSYM_EVENT` `2026-12-17 – 2026-12-24` (KPSS-2026/2) sabit yedeğini tutuyor; `career_rules_v2.json` yüklenemediğinde `2027` dönemine geçerken geriye düşebilir.
    - **Çözüm:** Fallback liste diziye çevrilip bugünkü tarihten (`today >= end_date`) büyük ilk event seçilmeli; `career_robot.enabled = true` yapılmadan önce AdSense inceleme sonucunun tamamlanması ve `ssg_builder.py` ile otomatik `index, follow` + `sitemap.xml` eklenmesi beklenmelidir.

---

## 3. Uygulama Takibi

1. **Adım A (P0 — ✅ Tamamlandı):** `is_pilot` / `military_status` / `ilkogretim` UI / çapraz kaynak tekilleştirme / şehir çıkarımı düzeltmeleri + Python ↔ JS parite test güncellemesi uygulandı ve doğrulandı.
2. **Adım B (P1 — ✅ Tamamlandı):** `ekpss_score` (4 yıl kuralı), `ales_score` + `open_to_academic`, KPSS-A alan puanları ve `detail_url` kart bağlantıları uygulandı ve doğrulandı.
3. **Adım C (P2 — Kısmen Tamamlandı / Onay Bekliyor):** `@Atamabildirim_bot` tanımlandı (`CAREER_TELEGRAM_BOT_TOKEN` sistem ayarlarına kaydedildi, `/start link_` + `/id` + `/durum` + `/dur` desteği `notify_career_matches.py` ve `telegram-career-webhook` Edge Function ile eklendi). Kalanlar: E-posta servisi (`RESEND_API_KEY`) + AI danışman kararının (Seçenek A vs Seçenek B) uygulanması + Shopier/PayTR `checkout_url` doğrulaması.
4. **Adım D (P3 — Yayın Açılışı Bekliyor):** Tüm P0–P2 testleri geçtikten sonra `patron_config.json` / `site_feature_flags` üzerinden `career_robot.enabled = true` yapılması ve SSG + `sitemap.xml` yenilemesi.