/* ==========================================================================
   KAMU ATAMA VE KARİYER REHBER ROBOTU — İSTEMCİ EŞLEŞTİRME MOTORU (v2.0)
   modules/career_engine.py ile %100 sıfır-sapmalı (zero-drift) 1:1 parite.
   Tarayıcı (window.KPRCareerEngine) ve Node.js (module.exports) uyumludur.
   ========================================================================== */
(function (root) {
  "use strict";

  var VERSION = "4.2";

  var GENERIC_EDU_CODE = { ortaogretim: "2001", onlisans: "3001", lisans: "4001" };
  var EDU_TO_SCORE_TYPE = { ilkogretim: "KPSS_SIZ", ortaogretim: "P94", onlisans: "P93", lisans: "P3" };
  var SCORE_TYPE_TO_EDU = { P94: "ortaogretim", P93: "onlisans", P3: "lisans" };
  var EDU_LABELS = {
    ilkogretim: "İlköğretim",
    ortaogretim: "Ortaöğretim (Lise)",
    onlisans: "Ön Lisans",
    lisans: "Lisans",
    yukseklisans: "Yüksek Lisans",
    doktora: "Doktora",
    karma: "Çoklu Düzey",
    any: "Tüm Düzeyler"
  };
  var CERT_SHORT_LABELS = {
    "6225": "Bilgisayar Sertifikası (6225)",
    "6519": "B Sınıfı Ehliyet (6519)",
    "6551": "C Sınıfı Ehliyet (6551)",
    "6552": "D Sınıfı Ehliyet (6552)",
    "6555": "SRC Belgesi (6555)",
    "6556": "Psikoteknik Belgesi (6556)",
    "6217": "Silahsız ÖGG Kimliği (6217)",
    "6218": "Silahlı ÖGG Kimliği (6218)",
    "6506": "Klavye Yeterliliği (6506)",
    "6229": "Hijyen Belgesi (6229)",
    "6341": "MYK Mesleki Yeterlilik (6341)",
    "6514": "G Sınıfı Operatör Belgesi (6514)",
    "6325": "İlk Yardım Belgesi (6325)",
    "7100": "YDS 50+ (E Düzeyi)",
    "7101": "YDS 60+ (D Düzeyi)",
    "7103": "YDS 70+ (C Düzeyi)",
    "7107": "YDS 80+ (B Düzeyi)",
    "7109": "YDS 90+ (A Düzeyi)"
  };
  var GENERIC_DEPT_STOPWORDS = new Set([
    "yonetimi", "yonetim", "teknolojisi", "teknolojileri", "teknoloji",
    "bilimleri", "bilimi", "hizmetleri", "hizmeti", "muhendisligi", "muhendisi",
    "isletmeciligi", "isletmesi", "programi", "bolumu", "fakultesi", "egitimi",
    "ogretmenligi", "sanatlari", "tasarimi", "uzmanligi", "alani", "mezunu",
    "onlisans", "lisans", "ortaogretim", "meslek", "yuksekokulu", "myo", "ve", "ile"
  ]);
  var LANG_DEPT_CODES = new Set(["3163", "4155", "4135", "4137"]);
  var ROW_ELIM_PRIORITY = {
    certs: 1,
    yds: 2,
    experience: 3,
    kpss_score: 4,
    kpss_year: 5,
    kpss_expired: 6,
    height_weight: 7,
    age: 8,
    gender: 9,
    military: 10,
    residence: 11,
    department: 12,
    education: 13
  };
  var YDS_LEVEL_ORDER = { "": 0, E: 1, D: 2, C: 3, B: 4, A: 5 };
  var YDS_LEVEL_TO_CODE = { E: "7100", D: "7101", C: "7103", B: "7107", A: "7109" };
  var YDS_CODE_TO_SCORE = { "7100": 50, "7101": 60, "7103": 70, "7107": 80, "7109": 90 };

  var COACHING_ACTION_GUIDES = {
    "6225": {
      weeks: 4,
      cost_band: "Ücretsiz (Halk Eğitim) / 1.500–3.500 TL (Üniversite SEM)",
      authority: "MEB Halk Eğitim Merkezleri (e-Yaygın) veya Devlet Üniversiteleri SEM",
      steps: [
        "Önce üniversite transkriptinizi kontrol edin: En az 2 dönem (veya 160 saat) örgün bilgisayar dersi aldıysanız 6225'ten muaf sayılırsınız.",
        "Muaf değilseniz e-Devlet > e-Yaygın üzerinden ilçenizdeki Halk Eğitim Merkezi 'Bilgisayar İşletmenliği (Operatörlüğü) 163 Saat' kursuna ücretsiz başvurun.",
        "Acil ilan yakalıyorsanız devlet üniversitelerinin e-Devlet'te sorgulanabilir online SEM sertifika programlarını tamamlayın.",
        "Sertifikanın e-Devlet 'MEB Yaygın Eğitim Sertifika Sorgulama' veya 'Üniversite Sertifika Sorgulama' ekranında barkodlu göründüğünü doğrulayın."
      ],
      tip: "VHKİ ve Bilgisayar İşletmeni kadrolarının %80'i 6225 şartı arar; 4 haftada alınabilen en yüksek getirili belgedir."
    },
    "6519": {
      weeks: 8,
      cost_band: "22.000–32.000 TL (Kurs + Harç + Sınav)",
      authority: "MEB Özel Motorlu Taşıt Sürücü Kursları (MTSK) & Nüfus Müdürlüğü",
      steps: [
        "İlçenizdeki yetkili MTSK'ya nüfus cüzdanı, sağlık raporu ve biyometrik fotoğraf ile B sınıfı kayıt yaptırın.",
        "Teorik eğitimi tamamlayıp MEB e-Sınav randevusunu alın (70+ puan barajı).",
        "Direksiyon eğitimini tamamlayarak uygulamalı sınavı geçin ve sertifikanızı alın.",
        "Vergi/harçları ödeyip Nüfus Müdürlüğü'nden çipli B sınıfı sürücü belgenizi bastırın (başvuru son gününde belge fiziken tescilli olmalıdır)."
      ],
      tip: "Belediye Zabıta, Teknisyen, Tekniker ve saha kadrolarının neredeyse tamamında en az B sınıfı ehliyet zorunludur."
    },
    "6551": {
      weeks: 8,
      cost_band: "20.000–30.000 TL (B üzerine fark kursu + Harç)",
      authority: "MEB Özel MTSK (İleri Sınıf) & Nüfus Müdürlüğü",
      steps: [
        "Ön şartları kontrol edin: En az 21 yaşını doldurmuş ve halihazırda B sınıfı sürücü belgesine sahip olmalısınız.",
        "Yetkili MTSK'ya C (veya CE) sınıfı fark eğitimi için kayıt olun (teorik sınavdan muafsınız, yalnızca direksiyon sınavına girersiniz).",
        "Ağır vasıta direksiyon uygulama sınavını geçtikten sonra harç yatırıp Nüfus Müdürlüğü'nden ehliyetinizi yenileyin."
      ],
      tip: "Belediye İtfaiye Eri ve OGM Arazöz Şoförü kadrolarında C sınıfı ehliyet KPSS taban puanını 6–10 puan aşağı çeker."
    },
    "6552": {
      weeks: 8,
      cost_band: "22.000–32.000 TL (B üzerine fark kursu + Harç)",
      authority: "MEB Özel MTSK (Otobüs Sınıfı) & Nüfus Müdürlüğü",
      steps: [
        "Ön şartları kontrol edin: En az 24 yaşını doldurmuş ve B sınıfı ehliyete sahip olmalısınız.",
        "Yetkili MTSK'ya D (veya DE) sınıfı direksiyon fark eğitimine başvurun.",
        "Direksiyon sınavını geçip harç ödemesi sonrası Nüfus Müdürlüğü'nden yeni sürücü belgenizi teslim alın."
      ],
      tip: "Belediye ulaşım (İETT/EGO/ESHOT) ve kamu otobüs şoförlüğü alımlarında D sınıfı + SRC-2 + Psikoteknik üçlüsü doğrudan fark yaratır."
    },
    "6555": {
      weeks: 3,
      cost_band: "5.500–8.500 TL (Kurs + Sınav + Kart)",
      authority: "MEB Onaylı SRC Eğitim Merkezleri & e-Devlet",
      steps: [
        "Hedef kadroya göre türü seçin: Yolcu taşımacılığı için SRC-2 (SRC-1 kapsar), yük/kargo ve kamu hizmet aracı için SRC-4 (SRC-3 kapsar).",
        "MEB yetkili SRC merkezinde ~32-36 saatlik eğitimi tamamlayın.",
        "MEB teorik + görsel (uygulama) sınavını geçip harç yatırarak belgeyi e-Devlet 'Mesleki Yeterlilik Belgesi Sorgulama' ekranına işlettirin."
      ],
      tip: "25.02.2003 öncesi B/C/D/E ehliyeti olanlar sınava girmeden e-Devlet üzerinden muafiyetle SRC alabilir."
    },
    "6556": {
      weeks: 1,
      cost_band: "2.000–3.500 TL",
      authority: "İl Sağlık Müdürlüğü Ruhsatlı Psikoteknik Değerlendirme Merkezleri",
      steps: [
        "Ruhsatlı bir psikoteknik merkezinden randevu alın (test yaklaşık 1 saat sürer).",
        "Psikolog eşliğinde bilgisayarlı dikkat, refleks ve algı testini tamamlayın.",
        "Raporun 45 gün içinde psikiyatri uzmanı tarafından e-Rapor sisteminde onaylanmasını sağlayın ve e-Devlet'te göründüğünü kontrol edin."
      ],
      tip: "Aynı hafta içinde tamamlanabilen en hızlı şoförlük belgesidir; 5 yıl geçerlidir."
    },
    "6217": {
      weeks: 5,
      cost_band: "10.000–16.000 TL (Kurs + Sağlık Kurulu + Harç)",
      authority: "EGM Özel Güvenlik Daire Başkanlığı / Yetkili ÖGG Eğitim Kurumları",
      steps: [
        "En az ortaokul mezunu ve 18 yaş üstü iseniz yetkili Özel Güvenlik Eğitim Kurumuna kayıt olun (100 saatlik silahsız eğitim).",
        "Tam teşekküllü devlet hastanesinden 'Özel Güvenlik Görevlisi Olur (Silahsız)' ibareli heyet raporu alın.",
        "EGM tarafından iki ayda bir yapılan yazılı Özel Güvenlik Sınavında en az 60 puan alın.",
        "Sertifika + harç + güvenlik soruşturması sonrası İl Emniyet Müdürlüğü'nden 5188 sayılı ÖGG Kimlik Kartınızı teslim alın."
      ],
      tip: "Üniversite, KYK ve bakanlık 4/B Koruma ve Güvenlik kadrolarında 6217 kimliği KPSS tabanını 65–68 bandına kadar düşürür."
    },
    "6218": {
      weeks: 6,
      cost_band: "13.000–20.000 TL (Kurs + Sağlık Kurulu + Harç)",
      authority: "EGM Özel Güvenlik Daire Başkanlığı / Yetkili ÖGG Eğitim Kurumları",
      steps: [
        "Ön şartları doğrulayın: En az lise mezunu ve 21 yaşını doldurmuş olmalısınız.",
        "Yetkili ÖGG kurumunda 120 saatlik silahlı eğitimi (20 saat silah bilgisi ve atış dahil) tamamlayın.",
        "Devlet hastanesinden 'Silahlı Özel Güvenlik Görevlisi Olur' ibareli sağlık kurulu raporu alın.",
        "EGM yazılı + silah atış sınavını geçip İl Emniyet Müdürlüğü'nden silahlı kimlik kartınızı alın (silahsız 6217 şartını otomatik karşılar)."
      ],
      tip: "Silahlı 6218 kartı hem silahlı hem silahsız tüm kamu güvenlik ilanlarına kapı açar; 5 yılda bir yenileme eğitimi gerekir."
    },
    "6506": {
      weeks: 6,
      cost_band: "Ücretsiz (Halk Eğitim / Online Pratik)",
      authority: "Adalet Bakanlığı Sınav Komisyonları & Halk Eğitim Merkezleri",
      steps: [
        "Resmi Zabıt Katipliği metin havuzunu kullanarak günde en az 45 dakika F veya Q klavye hız çalışması yapın.",
        "3 dakikada yanlışsız en az 90 net kelime barajını (ideal hedef: 110+ kelime) düzenli testlerle geçin.",
        "Örgün/yaygın eğitimden bilgisayar/daktilo dersi almadıysanız Halk Eğitim'den MEB onaylı Bilgisayar/Klavye sertifikası edinin."
      ],
      tip: "Adalet Bakanlığı Zabıt Katipliği alımlarında KPSS barajı 70'tir; adayların çoğu uygulama hızında elendiği için 110+ kelime büyük avantaj sağlar."
    },
    "6229": {
      weeks: 1,
      cost_band: "Ücretsiz (Halk Eğitim e-Yaygın) / 800–1.500 TL",
      authority: "MEB Halk Eğitim Merkezleri (e-Yaygın) & Mesleki Eğitim Merkezleri",
      steps: [
        "e-Devlet > e-Yaygın portalından 8 saatlik 'Hijyen Eğitimi' kursuna başvurun ve e-Devlet barkodlu sertifikanızı 1 haftada alın.",
        "Aşçılık kadroları için ek olarak Mesleki Eğitim Merkezi (MESEM) üzerinden Kalfalık/Ustalık veya Aşçılık sertifikası durumunuzu doğrulayın."
      ],
      tip: "KYK yurtları, devlet hastaneleri ve üniversite 4/B aşçı/destek personeli kadrolarında 6229 belgesi taban puanı 61–65'e kadar indirir."
    },
    "6341": {
      weeks: 3,
      cost_band: "3.000–6.000 TL (MYK Sınav & Belge Ücreti)",
      authority: "Mesleki Yeterlilik Kurumu (MYK) Yetkilendirilmiş Belgelendirme Kuruluşları",
      steps: [
        "MYK Portal (portal.myk.gov.tr) üzerinden hedef alanınızdaki (kaloriferci, elektrik bakım, kaynakçı, makine bakımcı vb.) ulusal yeterliliği bulun.",
        "Yetkilendirilmiş Belgelendirme Kuruluşuna (YBK) teorik + performans sınavı için başvurun.",
        "Başarılı olduktan sonra barkodlu MYK Mesleki Yeterlilik Belgenizin e-Devlet'te görüntülendiğini kontrol edin."
      ],
      tip: "İŞKUR 4/D sürekli işçi ve üniversite 4/B teknik destek kadrolarında MYK belgesi ciddi rekabet avantajı yaratır."
    },
    "6514": {
      weeks: 5,
      cost_band: "12.000–20.000 TL (Kurs + Harç)",
      authority: "MEB Onaylı İş Makinesi Operatörlük Kursları & Nüfus Müdürlüğü",
      steps: [
        "Hedeflenen makine türüne (Forklift, Beko Loder, Ekskavatör, Greyder vb.) göre MEB yetkili operatörlük kursuna kayıt olun.",
        "Teorik ve saha uygulama sınavını geçerek operatörlük sertifikasını alın.",
        "Karayolunda kullanılacak araçlar için sertifikayı Nüfus Müdürlüğü'nde sürücü belgenize G sınıfı olarak işletin."
      ],
      tip: "DSİ, Karayolları (KGM) ve belediye sürekli işçi/operatör alımlarında KPSS şartsız veya düşük rekabetli alım fırsatı sunar."
    },
    "6325": {
      weeks: 1,
      cost_band: "2.000–3.500 TL",
      authority: "İl Sağlık Müdürlüğü Onaylı İlk Yardım Eğitim Merkezleri / TSSF",
      steps: [
        "İl Sağlık Müdürlüğü ruhsatlı bir merkezde 16 saatlik (2 gün) Temel İlk Yardım eğitimine katılın.",
        "İl Sağlık Müdürlüğü sınavında yazılı + uygulama aşamasını geçerek 3 yıl geçerli kimlik kartınızı alın.",
        "Cankurtaranlık için ek olarak TSSF yetkili merkezlerinden Bronz/Gümüş Cankurtaran belgesi edinin."
      ],
      tip: "Gençlik ve Spor Bakanlığı tesisleri ile AFAD/belediye saha kadrolarında doğrudan tercih veya ön koşul sebebidir."
    },
    "7100": {
      weeks: 10,
      cost_band: "ÖSYM Sınav Ücreti (~600–900 TL)",
      authority: "ÖSYM (YDS / e-YDS / YÖKDİL)",
      steps: [
        "ÖSYM takviminden en yakın e-YDS (her ay Ankara/İstanbul/İzmir/Adana) veya YÖKDİL oturumuna başvurun.",
        "50+ puan (E düzeyi) için 40/80 doğru yeterlidir: temel gramer, bağlaçlar, kelime kökü ve paragraf stratejisine odaklanın.",
        "Son 5 yılın çıkmış YDS/YÖKDİL sorularını süreli çözerek en az 55+ net güvence bandına çıkın."
      ],
      tip: "e-YDS her ay yapıldığı için sonucu aynı gün açıklanır; acil 50+ dil şartı gereken ilanlarda en hızlı yoldur."
    },
    "7101": {
      weeks: 12,
      cost_band: "ÖSYM Sınav Ücreti (~600–900 TL)",
      authority: "ÖSYM (YDS / e-YDS / YÖKDİL)",
      steps: [
        "60+ puan (D düzeyi) için 48/80 doğru gerekir; haftada en az 3 tam deneme + akademik kelime tekrarı planlayın.",
        "Kurum kılavuzunda YÖKDİL geçerli ise (birçok 4/B ve uzmanlık ilanında geçerlidir) Sosyal/Fen alan YÖKDİL ile daha hızlı 60+ alabilirsiniz.",
        "Sınav sonucu açıklandığında 5 yıllık geçerlilik süresi boyunca tüm merkezi ve açıktan alımlarda kullanabilirsiniz."
      ],
      tip: "D düzeyi (60+) TÜİK, TCDD, Ulaştırma Bakanlığı ve KİT mühendis/uzman kadrolarının ana kapısını açar."
    },
    "7103": {
      weeks: 16,
      cost_band: "ÖSYM Sınav Ücreti (~600–900 TL)",
      authority: "ÖSYM (YDS / e-YDS / YÖKDİL)",
      steps: [
        "70+ puan (C düzeyi) için 56/80 doğru gerekir; okuma parçaları, cümle tamamlama ve çeviri sorularında hız kazanın.",
        "Aylık e-YDS oturumlarını hedefleyerek ilk denemede 65 bandını, ikinci denemede 70+ bandını garantileyin.",
        "KPSS B + YDS C kombinasyonu ile DHMİ, Ticaret Bakanlığı, 375 KHK Sözleşmeli Bilişim ve Uzman Yrd. kadrolarını takip edin."
      ],
      tip: "7103 (YDS 70+) kamuda en büyük maaş sıçraması (DHMİ/KİT, 375 Bilişim, Uzman Yardımcılığı) yaratan eşiktir."
    },
    "7107": {
      weeks: 20,
      cost_band: "ÖSYM Sınav Ücreti (~600–900 TL)",
      authority: "ÖSYM (YDS / e-YDS) veya Eşdeğer TOEFL iBT / PTE",
      steps: [
        "80+ puan (B düzeyi) için 64/80 doğru hedeflenir; ileri akademik okuma, paragraf bütünlüğü ve yakın anlamlı cümle pratiği yapın.",
        "Alternatif olarak ÖSYM eşdeğerlik tablosundaki uluslararası sınavları (TOEFL iBT / PTE Academic) değerlendirin.",
        "80+ puan ile hem yüksek dil tazminatı (A/B kademesi) hem de kıdemli bilişim/AB uzmanlığı kadrolarına başvurun."
      ],
      tip: "B düzeyi (80+) TÜBİTAK, Merkez Bankası, BDDK/SPK ve uluslararası proje uzmanlıklarında güçlü elemeyi geçmenizi sağlar."
    },
    "7109": {
      weeks: 24,
      cost_band: "ÖSYM Sınav Ücreti (~600–900 TL)",
      authority: "ÖSYM (YDS / e-YDS) veya Eşdeğer Uluslararası Sınavlar",
      steps: [
        "90+ puan (A düzeyi) için 72/80 doğru gerekir; ileri düzey akademik metin analizi ve eşanlamlı kelime hakimiyeti geliştirin.",
        "Haftalık zamanlı denemelerle yanlış yapılan soru tiplerini (diyalog, anlam bütünlüğünü bozan cümle vb.) sıfırlayın."
      ],
      tip: "A düzeyi (90+) Dışişleri Bakanlığı, Mütercim-Tercümanlık ve üst düzey uluslararası kurum kadroları için altın standarttır."
    },
    "6557": {
      weeks: 12,
      cost_band: "12.000–18.000 TL (Eğitim + ÖSYM İSG Sınavı + Belge Harcı)",
      authority: "ÇSGB (İSGGM) Yetkili Eğitim Kurumları & ÖSYM",
      steps: [
        "Mühendis, mimar, teknik öğretmen, fizik/kimya/biyoloji veya İSG önlisans/lisans mezuniyet şartınızı doğrulayın.",
        "ÇSGB yetkili eğitim kurumundan 220 saatlik (uzaktan + örgün + 40 saat staj) C Sınıfı İSG eğitimini tamamlayın.",
        "ÖSYM İSG sınavında en az 70 puan alıp İSG-KATİP sistemine sertifikanızı tescil ettirin."
      ],
      tip: "Belediye, hastane, üniversite ve KİT teknik kadrolarında İSG uzmanlık sertifikası yüksek ek ödeme ve düşük rekabet sağlar."
    },
    "6553": {
      weeks: 3,
      cost_band: "7.500–12.000 TL (Eğitim + Sınav + Kart)",
      authority: "Ulaştırma ve Altyapı Bak. Yetkili SRC-5 Eğitim Merkezleri",
      steps: [
        "Ön koşul olarak geçerli SRC-3 veya SRC-4 belgesine sahip olmanız gerekir.",
        "Yetkili eğitim merkezinde Temel ADR eğitimi (19 saat) ve gerekiyorsa Tanker uzmanlık modülünü tamamlayın.",
        "Bakanlık sınavında başarılı olduktan sonra 5 yıl geçerli ADR/SRC-5 belgenizin e-Devlet'te göründüğünü kontrol edin."
      ],
      tip: "BOTAŞ, TPAO, Eti Maden ve belediye akaryakıt/atık taşıma araçlarında şoför alım taban puanını ciddi ölçüde düşürür."
    },
    "6567": {
      weeks: 2,
      cost_band: "Ücretsiz (Halk Eğitim e-Yaygın) / 1.000–2.000 TL",
      authority: "MEB Halk Eğitim Merkezleri (e-Yaygın)",
      steps: [
        "e-Devlet > e-Yaygın portalından 'Doğalgaz Kalorifer Ateşçisi' veya 'Katı-Sıvı Yakıtlı Kalorifer Ateşçisi' kursuna başvurun.",
        "Uygulamalı ve teorik eğitimi tamamlayıp barkodlu sertifikanızın e-Devlet'e işlendiğini doğrulayın."
      ],
      tip: "KYK yurtları, devlet hastaneleri, MEB okulları ve üniversitelerin 4/B ile İŞKUR işçi kadrolarında 2 haftada alınan yüksek getirili belgedir."
    }
  };

  var CERT_IMPLICATION_DAG = {
    "6218": ["6217"],
    "6221": ["6225"],
    "6511": ["6519"],
    "6513": ["6519"],
    "6515": ["6519"],
    "6521": ["6551", "6552", "6519"],
    "6551": ["6519"],
    "6552": ["6519"]
  };

  var CERT_6225_EXEMPT_DEPT_CODES = [
    "2005", "3171", "3243", "3245", "3247", "3249", "3263", "3265",
    "4502", "4527", "4529", "4531", "4537", "4539", "4541"
  ];
  var CERT_6225_EXEMPT_SET = new Set(CERT_6225_EXEMPT_DEPT_CODES);
  var BILISIM_375_DEPT_CODES = ["4531", "4527", "4537", "4539", "4541", "4502", "4529", "4409", "4611", "4689"];
  var KAYMAKAM_DEPT_CODES = ["4419", "4421", "4429", "4431", "4453", "4459", "4463"];
  var IDARI_YARGI_DEPT_CODES = ["4419", "4421", "4431", "4453", "4459", "4463"];
  var ADLI_YARGI_DEPT_CODES = ["4419"];

  var SCORING_WEIGHTS_V2 = {
    base_kpss: 42,
    base_kura: 44,
    dept_specific_bonus: 16,
    dept_generic_bonus: 4,
    kura_bonus: 8,
    city_exact_bonus: 10,
    city_nationwide_bonus: 3,
    cert_ready_bonus: 6,
    cert_none_bonus: 2,
    quota_high_bonus: 3,
    quota_mid_bonus: 1,
    interview_friction: -4,
    kpss_a_score_cap: 64,
    special_exam_score_cap: 62,
    bilisim_375_score_cap: 82,
    medium_confidence_penalty: -4,
    verify_guide_cap: 55,
    verify_guide_base: 44,
    near_miss_gap_penalty: 15,
    min_eligible_score: 15,
    max_eligible_score: 98,
    high_band_threshold: 72,
    medium_band_threshold: 54,
    historical_warn_floor: -3.5
  };

  var EXAM_TRACK_REGISTRY = {
    KPSS_B: { label: "KPSS B Grubu (P3 / P93 / P94)", active: true, validity_days: 730, score_types: ["P3", "P93", "P94"] },
    KPSS_A: { label: "KPSS A Grubu Kariyer Meslekler", active: true, validity_days: 730, score_types: ["P3", "KPSS_A"] },
    EKPSS: { label: "Engelli Kamu Personeli Seçme Sınavı (EKPSS)", active: true, validity_days: 1460, score_types: ["EKPSS"] },
    YDS_SPECIAL: { label: "YDS / YÖKDİL Özel Uzmanlık & Bilişim (375 KHK)", active: true, validity_days: 1825, score_types: ["YDS", "YOKDIL"] },
    AKADEMIK_YOK: { label: "YÖK Akademik (ALES / YDS) & TUS / DUS", active: true, validity_days: 1825, score_types: ["ALES_YOK", "TUS_DUS"] }
  };

  var TURKISH_CITIES_81 = [
    { plate: 1, norm: "adana", name: "Adana" },
    { plate: 2, norm: "adiyaman", name: "Adıyaman" },
    { plate: 3, norm: "afyonkarahisar", name: "Afyonkarahisar" },
    { plate: 4, norm: "agri", name: "Ağrı" },
    { plate: 5, norm: "amasya", name: "Amasya" },
    { plate: 6, norm: "ankara", name: "Ankara" },
    { plate: 7, norm: "antalya", name: "Antalya" },
    { plate: 8, norm: "artvin", name: "Artvin" },
    { plate: 9, norm: "aydin", name: "Aydın" },
    { plate: 10, norm: "balikesir", name: "Balıkesir" },
    { plate: 11, norm: "bilecik", name: "Bilecik" },
    { plate: 12, norm: "bingol", name: "Bingöl" },
    { plate: 13, norm: "bitlis", name: "Bitlis" },
    { plate: 14, norm: "bolu", name: "Bolu" },
    { plate: 15, norm: "burdur", name: "Burdur" },
    { plate: 16, norm: "bursa", name: "Bursa" },
    { plate: 17, norm: "canakkale", name: "Çanakkale" },
    { plate: 18, norm: "cankiri", name: "Çankırı" },
    { plate: 19, norm: "corum", name: "Çorum" },
    { plate: 20, norm: "denizli", name: "Denizli" },
    { plate: 21, norm: "diyarbakir", name: "Diyarbakır" },
    { plate: 22, norm: "edirne", name: "Edirne" },
    { plate: 23, norm: "elazig", name: "Elazığ" },
    { plate: 24, norm: "erzincan", name: "Erzincan" },
    { plate: 25, norm: "erzurum", name: "Erzurum" },
    { plate: 26, norm: "eskisehir", name: "Eskişehir" },
    { plate: 27, norm: "gaziantep", name: "Gaziantep" },
    { plate: 28, norm: "giresun", name: "Giresun" },
    { plate: 29, norm: "gumushane", name: "Gümüşhane" },
    { plate: 30, norm: "hakkari", name: "Hakkari" },
    { plate: 31, norm: "hatay", name: "Hatay" },
    { plate: 32, norm: "isparta", name: "Isparta" },
    { plate: 33, norm: "mersin", name: "Mersin" },
    { plate: 34, norm: "istanbul", name: "İstanbul" },
    { plate: 35, norm: "izmir", name: "İzmir" },
    { plate: 36, norm: "kars", name: "Kars" },
    { plate: 37, norm: "kastamonu", name: "Kastamonu" },
    { plate: 38, norm: "kayseri", name: "Kayseri" },
    { plate: 39, norm: "kirklareli", name: "Kırklareli" },
    { plate: 40, norm: "kirsehir", name: "Kırşehir" },
    { plate: 41, norm: "kocaeli", name: "Kocaeli" },
    { plate: 42, norm: "konya", name: "Konya" },
    { plate: 43, norm: "kutahya", name: "Kütahya" },
    { plate: 44, norm: "malatya", name: "Malatya" },
    { plate: 45, norm: "manisa", name: "Manisa" },
    { plate: 46, norm: "kahramanmaras", name: "Kahramanmaraş" },
    { plate: 47, norm: "mardin", name: "Mardin" },
    { plate: 48, norm: "mugla", name: "Muğla" },
    { plate: 49, norm: "mus", name: "Muş" },
    { plate: 50, norm: "nevsehir", name: "Nevşehir" },
    { plate: 51, norm: "nigde", name: "Niğde" },
    { plate: 52, norm: "ordu", name: "Ordu" },
    { plate: 53, norm: "rize", name: "Rize" },
    { plate: 54, norm: "sakarya", name: "Sakarya" },
    { plate: 55, norm: "samsun", name: "Samsun" },
    { plate: 56, norm: "siirt", name: "Siirt" },
    { plate: 57, norm: "sinop", name: "Sinop" },
    { plate: 58, norm: "sivas", name: "Sivas" },
    { plate: 59, norm: "tekirdag", name: "Tekirdağ" },
    { plate: 60, norm: "tokat", name: "Tokat" },
    { plate: 61, norm: "trabzon", name: "Trabzon" },
    { plate: 62, norm: "tunceli", name: "Tunceli" },
    { plate: 63, norm: "sanliurfa", name: "Şanlıurfa" },
    { plate: 64, norm: "usak", name: "Uşak" },
    { plate: 65, norm: "van", name: "Van" },
    { plate: 66, norm: "yozgat", name: "Yozgat" },
    { plate: 67, norm: "zonguldak", name: "Zonguldak" },
    { plate: 68, norm: "aksaray", name: "Aksaray" },
    { plate: 69, norm: "bayburt", name: "Bayburt" },
    { plate: 70, norm: "karaman", name: "Karaman" },
    { plate: 71, norm: "kirikkale", name: "Kırıkkale" },
    { plate: 72, norm: "batman", name: "Batman" },
    { plate: 73, norm: "sirnak", name: "Şırnak" },
    { plate: 74, norm: "bartin", name: "Bartın" },
    { plate: 75, norm: "ardahan", name: "Ardahan" },
    { plate: 76, norm: "igdir", name: "Iğdır" },
    { plate: 77, norm: "yalova", name: "Yalova" },
    { plate: 78, norm: "karabuk", name: "Karabük" },
    { plate: 79, norm: "kilis", name: "Kilis" },
    { plate: 80, norm: "osmaniye", name: "Osmaniye" },
    { plate: 81, norm: "duzce", name: "Düzce" }
  ];

  var CITY_ALIASES = {
    afyon: "afyonkarahisar",
    maras: "kahramanmaras",
    urfa: "sanliurfa",
    antep: "gaziantep",
    icel: "mersin",
    izmit: "kocaeli",
    adapazari: "sakarya",
    antakya: "hatay",
    "selcuk universitesi": "konya",
    "necmettin erbakan": "konya",
    "ataturk universitesi": "erzurum",
    "akdeniz universitesi": "antalya",
    "ege universitesi": "izmir",
    "dokuz eylul": "izmir",
    "katip celebi": "izmir",
    "cukurova universitesi": "adana",
    "uludag universitesi": "bursa",
    "erciyes universitesi": "kayseri",
    "firat universitesi": "elazig",
    "inonu universitesi": "malatya",
    "harran universitesi": "sanliurfa",
    "dicle universitesi": "diyarbakir",
    "ondokuz mayis": "samsun",
    "karadeniz teknik": "trabzon",
    "pamukkale universitesi": "denizli",
    "trakya universitesi": "edirne",
    "anadolu universitesi": "eskisehir",
    "osmangazi universitesi": "eskisehir",
    hacettepe: "ankara",
    "orta dogu teknik": "ankara",
    odtu: "ankara",
    "gazi universitesi": "ankara",
    "yildirim beyazit": "ankara",
    "tobb ekonomi": "ankara",
    "baskent universitesi": "ankara",
    bilkent: "ankara",
    bogazici: "istanbul",
    "marmara universitesi": "istanbul",
    "yildiz teknik": "istanbul",
    "mimar sinan": "istanbul",
    cerrahpasa: "istanbul",
    "halic universitesi": "istanbul",
    "bandirma onyedi eylul": "balikesir",
    "suleyman demirel": "isparta",
    dumlupinar: "kutahya",
    "namik kemal": "tekirdag",
    "yuzuncu yil": "van",
    "mustafa kemal": "hatay",
    "celal bayar": "manisa",
    "adnan menderes": "aydin",
    "gaziosmanpasa universitesi": "tokat",
    "bozok universitesi": "yozgat",
    "yuksek ihtisas": "ankara",
    "yuksekogretim kalite": "ankara",
    yokak: "ankara",
    "istinye universitesi": "istanbul",
    "biruni universitesi": "istanbul",
    "ibn haldun": "istanbul",
    "topkapi universitesi": "istanbul",
    zeytinburnu: "istanbul",
    karabaglar: "izmir",
    bergama: "izmir",
    karatay: "konya",
    alanya: "antalya",
    akseki: "antalya",
    gundogmus: "antalya",
    "kapadokya universitesi": "nevsehir",
    safranbolu: "karabuk",
    gerede: "bolu",
    mudurnu: "bolu",
    bozkoy: "nigde",
    mucur: "kirsehir",
    ula: "mugla",
    tanoba: "tokat",
    "ipekyolu kalkinma": "gaziantep",
    "dicle kalkinma": "mardin",
    "zafer kalkinma": "kutahya",
    "kuzey anadolu kalkinma": "kastamonu",
    "hitit universitesi": "corum",
    "ahi evran": "kirsehir",
    "mehmet akif ersoy": "burdur",
    "abant izzet baysal": "bolu",
    "bulent ecevit": "zonguldak",
    "recep tayyip erdogan universitesi": "rize",
    "kafkas universitesi": "kars",
    menderes: "aydin",
    akhisar: "manisa",
    karabaglar: "izmir",
    gaziosmanpasa: "istanbul",
    bergama: "izmir",
    karatay: "konya",
    eyyubiye: "sanliurfa",
    akseki: "antalya",
    ula: "mugla",
    mudurnu: "bolu",
    munzur: "tunceli",
    tarsus: "mersin",
    "gebze teknik": "kocaeli",
    "abdullah gul": "kayseri",
    "turk alman": "istanbul",
    "turk-alman": "istanbul",
    biruni: "istanbul",
    beykoz: "istanbul",
    "atlas universitesi": "istanbul",
    "galata universitesi": "istanbul",
    "hasan kalyoncu": "gaziantep",
    "seyh edebali": "bilecik",
    gerede: "bolu",
    mucur: "kirsehir",
    asarcik: "samsun",
    ozburun: "afyonkarahisar",
    bozkoy: "nigde"
  };

  var VAKIF_UNIVERSITY_KEYWORDS = [
    "tobb ekonomi", "halic universitesi", "bilkent", "koc universitesi", "sabanci universitesi",
    "yeditepe", "bahcesehir", "ozyegin", "medipol", "acibadem", "baskent universitesi",
    "atilim universitesi", "cankaya universitesi", "ted universitesi", "isik universitesi",
    "kadir has", "istanbul kultur", "istanbul aydin", "istanbul arel", "beykent", "biruni",
    "dogus universitesi", "fatih sultan mehmet", "fenerbahce universitesi", "gedik universitesi",
    "gelisim universitesi", "ibn haldun", "istinye universitesi", "kent universitesi",
    "maltepe universitesi", "nisantasi universitesi", "okan universitesi", "piri reis",
    "topkapi universitesi", "uskudar universitesi", "yeni yuzyil", "yasar universitesi",
    "izmir ekonomi", "hasan kalyoncu", "toros universitesi", "cag universitesi", "ufuk universitesi",
    "lokman hekim", "ostim teknik", "yuksek ihtisas", "antalya bilim", "alanya universitesi",
    "kapadokya universitesi", "kto karatay", "mudanya universitesi", "demiroglu bilim",
    "bezmialem", "beykoz universitesi", "galata universitesi", "altinbas universitesi",
    "atlas universitesi", "rumeli universitesi", "sanko universitesi", "avrupa meslek",
    "ticaret universitesi", "esenyurt universitesi", "saglik ve teknoloji universitesi",
    "kibris", "yakin dogu", "girne amerikan", "uluslararasi final",
    "ankara bilim", "istanbul bilgi", "nuh naci yazgan", "antalya belek"
  ];

  var KIT_INSTITUTION_KEYWORDS = [
    "dhmi",
    "devlet hava meydanlari",
    "teias",
    "turkiye elektrik iletim",
    "tcdd",
    "botas",
    "euas",
    "elektrik uretim",
    "eti maden",
    "tmo",
    "toprak mahsulleri ofisi",
    "tki",
    "turkiye komur isletmeleri",
    "esk",
    "et ve sut kurumu",
    "mke",
    "makine ve kimya",
    "turasas",
    "caykur",
    "tpao",
    "turkiye petrolleri",
    "devlet malzeme ofisi",
    "dmo",
    "turksat",
    "ptt",
    "kiyi emniyeti"
  ];

  var ROLE_MARKET_CUTOFF_OFFSETS = {
    KPSS_B_MERKEZI_GENEL: { typical_min: 83.0, offset_above_baraj: 13.0, label: "Merkezi Genel (4001/3001/2001)" },
    KPSS_B_MERKEZI_BRANS: { typical_min: 78.0, offset_above_baraj: 8.0, label: "Merkezi Branş Kadroları" },
    KPSS_B_4B_BURO: { typical_min: 75.0, offset_above_baraj: 10.0, label: "4/B Büro Personeli" },
    KPSS_B_4B_DESTEK: { typical_min: 66.0, offset_above_baraj: 6.0, label: "4/B Destek & Temizlik" },
    KPSS_B_4B_GUVENLIK: { typical_min: 67.0, offset_above_baraj: 7.0, label: "4/B Koruma ve Güvenlik (6217)" },
    KPSS_B_4B_SAGLIK: { typical_min: 70.0, offset_above_baraj: 5.0, label: "4/B Sağlık Personeli" },
    KPSS_B_4B_ADALET: { typical_min: 71.5, offset_above_baraj: 1.5, label: "Adalet 4/B (İKM / Zabıt Katibi)" },
    BELEDIYE_ZABITA: { typical_min: 72.0, offset_above_baraj: 12.0, label: "Belediye Zabıta Memuru" },
    BELEDIYE_ITFAIYE: { typical_min: 66.0, offset_above_baraj: 6.0, label: "Belediye İtfaiye Eri" },
    BILISIM_375: { typical_min: 74.0, offset_above_baraj: 4.0, label: "375 KHK Sözleşmeli Bilişim" },
    KPSS_A_KARIYER: { typical_min: 80.0, offset_above_baraj: 10.0, label: "KPSS A Grubu Uzman / Müfettiş Yrd." }
  };

  var OPAQUE_FILLER_TOKENS = new Set([
    "nden", "ndan", "den", "dan", "ten", "tan",
    "rektorlugunden", "rektorlugu", "baskanligindan", "baskanligi",
    "genel", "mudurlugunden", "mudurlugu", "bakanligindan", "bakanligi",
    "komutanligindan", "komutanligi", "belediye", "belediyesi", "belediyesinden",
    "ilani", "ilan", "duyurusu", "duyuru", "ajansindan", "ajansi",
    "kurumundan", "kurumu", "valiliginden", "valiligi", "kaymakamligindan",
    "daire", "sube", "bolge", "il", "ili", "ilce", "t", "c", "tc",
    "ve", "ile", "icin", "de", "da"
  ]);

  var ORG_NAME_NOISE_PATTERNS = [
    /\badalet bakanlig[ia](?:ndan)?\b/g,
    /\bsaglik bakanlig[ia](?:ndan)?\b/g,
    /\bhazine ve maliye bakanlig[ia](?:ndan)?\b/g,
    /\btarim ve orman bakanlig[ia](?:ndan)?\b/g,
    /\bicisleri bakanlig[ia](?:ndan)?\b/g,
    /\benerji ve tabii kaynaklar bakanlig[ia](?:ndan)?\b/g,
    /\bcevre[,\s]+sehircilik ve iklim degisikligi bakanlig[ia](?:ndan)?\b/g,
    /\bulastirma ve altyapi bakanlig[ia](?:ndan)?\b/g,
    /\bkultur ve turizm bakanlig[ia](?:ndan)?\b/g,
    /\bmilli egitim bakanlig[ia](?:ndan)?\b/g,
    /\bmilli savunma bakanlig[ia](?:ndan)?\b/g,
    /\baile ve sosyal hizmetler bakanlig[ia](?:ndan)?\b/g,
    /\bgenclik ve spor bakanlig[ia](?:ndan)?\b/g,
    /\bticaret bakanlig[ia](?:ndan)?\b/g,
    /\bsanayi ve teknoloji bakanlig[ia](?:ndan)?\b/g,
    /\bcalisma ve sosyal guvenlik bakanlig[ia](?:ndan)?\b/g,
    /\bdisisleri bakanlig[ia](?:ndan)?\b/g,
    /\bsaglik bilimleri universites[ia](?:nden)?\b/g,
    /\btobb ekonomi ve teknoloji universites[ia](?:nden)?\b/g,
    /\bturkiye komur isletmeleri(?: kurumu)?(?: genel mudurlug[u]?nden?)?\b/g,
    /\badli tip kurumu(?: baskanlig[ia](?:ndan)?)?\b/g,
    /\bsahil guvenlik komutanlig[ia](?:ndan)?\b/g,
    /\bjandarma(?: ve sahil guvenlik akademisi| genel komutanlig[ia](?:ndan)?)?\b/g,
    /\bdevlet hava meydanlari isletmes[ia](?:nden)?\b/g,
    /\beti maden isletmeleri(?: genel mudurlug[u]?nden?)?\b/g,
    /\btarim isletmeleri(?: genel mudurlug[u]?nden?)?\b/g,
    /\bmakine ve kimya endustris[ia]\b/g,
    /\bor?man genel mudurlug[u]?(?:nden)?\b/g,
    /\bkarayollari genel mudurlug[u]?(?:nden)?\b/g,
    /\bvakiflar genel mudurlug[u]?(?:nden)?\b/g,
    /\bceza infaz kurumlari(?:\s+ile\s+tutukevleri)?(?:\s+isyurtlari)?(?:\s+kurumu)?(?:\s+baskanlig[ia](?:ndan)?)?\b/g,
    /\bkamu hastaneleri genel mudurlug[u]?(?:nden)?\b/g,
    /\bstrateji gelistirme baskanlig[ia](?:ndan)?\b/g,
    /\btabiat varliklarini koruma genel mudurlug[u]?(?:nden)?\b/g,
    /\bortaogretim genel mudurlug[u]?(?:nden)?\b/g,
    /\byuksekogretim genel mudurlug[u]?(?:nden)?\b/g,
    /\bmesleki ve teknik egitim genel mudurlug[u]?(?:nden)?\b/g
  ];

  var ELIM_PRIORITY = {
    certs: 1,
    yds: 2,
    experience: 3,
    kpss_score: 4,
    kpss_year: 5,
    kpss_expired: 6,
    height_weight: 7,
    age: 8,
    gender: 9,
    military: 10,
    residence: 11,
    city: 12,
    ban_4b: 13,
    department: 14,
    education: 15,
    track: 16,
    status: 17
  };

  function round2(val) {
    return Math.floor(val * 100 + 0.5) / 100;
  }

  function jsRound(val) {
    return Math.floor(val + 0.5);
  }

  function escapeRegex(s) {
    return String(s).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  function cmpStr(a, b) {
    var sa = String(a === undefined || a === null ? "" : a);
    var sb = String(b === undefined || b === null ? "" : b);
    return sa < sb ? -1 : (sa > sb ? 1 : 0);
  }

  function normalizeTr(text) {
    return String(text || "")
      .replace(/\u0307/g, "")
      .replace(/İ/g, "i").replace(/I/g, "i").replace(/ı/g, "i")
      .replace(/Â/g, "a").replace(/â/g, "a")
      .replace(/Î/g, "i").replace(/î/g, "i")
      .replace(/Û/g, "u").replace(/û/g, "u")
      .replace(/Ğ/g, "g").replace(/ğ/g, "g")
      .replace(/Ü/g, "u").replace(/ü/g, "u")
      .replace(/Ş/g, "s").replace(/ş/g, "s")
      .replace(/Ö/g, "o").replace(/ö/g, "o")
      .replace(/Ç/g, "c").replace(/ç/g, "c")
      .toLowerCase()
      .replace(/\s+/g, " ")
      .trim();
  }

  function parseIsoDateUtc(val) {
    if (!val) return null;
    var m = String(val).trim().match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (!m) return null;
    var y = Number(m[1]), mo = Number(m[2]), d = Number(m[3]);
    var ms = Date.UTC(y, mo - 1, d);
    var dt = new Date(ms);
    if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== mo - 1 || dt.getUTCDate() !== d) return null;
    return {
      y: y,
      m: mo,
      d: d,
      ms: ms,
      iso: y + "-" + String(mo).padStart(2, "0") + "-" + String(d).padStart(2, "0")
    };
  }

  function todayTsiUtc(refDate) {
    if (refDate) {
      var parsed = parseIsoDateUtc(refDate);
      if (parsed) return parsed;
    }
    var tsi = new Date(Date.now() + 3 * 3600000);
    var y = tsi.getUTCFullYear();
    var mo = tsi.getUTCMonth() + 1;
    var d = tsi.getUTCDate();
    return {
      y: y,
      m: mo,
      d: d,
      ms: Date.UTC(y, mo - 1, d),
      iso: y + "-" + String(mo).padStart(2, "0") + "-" + String(d).padStart(2, "0")
    };
  }

  function diffDaysUtc(target, base) {
    return Math.round((target.ms - base.ms) / 86400000);
  }

  function ydsScoreToLevel(score) {
    var v = parseFloat(score || 0);
    if (!v || isNaN(v)) return "";
    if (v >= 90) return "A";
    if (v >= 80) return "B";
    if (v >= 70) return "C";
    if (v >= 60) return "D";
    if (v >= 50) return "E";
    return "";
  }

  function expandCertImplications(certSetOrArr) {
    var out = new Set(certSetOrArr || []);
    var changed = true;
    while (changed) {
      changed = false;
      Array.from(out).forEach(function (c) {
        var implied = CERT_IMPLICATION_DAG[c] || [];
        for (var i = 0; i < implied.length; i++) {
          if (!out.has(implied[i])) {
            out.add(implied[i]);
            changed = true;
          }
        }
      });
    }
    return out;
  }

  function effectiveEducation(profile) {
    var edu = (profile.education_level || "lisans").toLowerCase();
    var grad = (profile.graduation_status || "mezun").toLowerCase();
    var hasPriorOnlisans = Boolean(profile.has_prior_onlisans);

    if (grad === "ogrenci") {
      if (edu === "lisans") {
        if (hasPriorOnlisans) {
          return {
            edu: "onlisans",
            note: "Lisans öğrencisi olduğunuz ve önceden tamamlanmış ön lisans diplomanız bulunduğu için eşleştirme Ön Lisans (P93) düzeyi üzerinden yapıldı."
          };
        }
        return {
          edu: "ortaogretim",
          note: "Lisans öğrencisi olduğunuz için henüz lisans kadrolarına başvuramazsınız; tamamlanan lise diplomanız gereği eşleştirme Ortaöğretim (P94) düzeyi üzerinden yapıldı."
        };
      }
      if (edu === "onlisans") {
        return {
          edu: "ortaogretim",
          note: "Ön lisans öğrencisi olduğunuz için henüz ön lisans kadrolarına başvuramazsınız; eşleştirme tamamlanan lise düzeyi (Ortaöğretim / P94) üzerinden yapıldı."
        };
      }
      if (edu === "ortaogretim") {
        return {
          edu: "ilkogretim",
          note: "Ortaöğretim (lise) öğrencisi olduğunuz için henüz KPSS B kadrolarına başvuramazsınız; eşleştirme İlköğretim / KPSS'siz kura düzeyi üzerinden yapıldı."
        };
      }
    }
    return { edu: edu, note: null };
  }

  var _KW_REGEX_CACHE = new Map();
  var _CITY_REGEX_MAP = {};
  TURKISH_CITIES_81.forEach(function (c) {
    if (c.norm !== "ordu") {
      _CITY_REGEX_MAP[c.norm] = new RegExp("(?:^|[^a-z0-9])" + escapeRegex(c.norm) + "(?:$|[^a-z0-9]|ili\\b|il\\b|buyuksehir\\b|belediye|universite|valilig)");
    }
  });
  var _HIST_REQ_CACHE = typeof WeakMap !== "undefined" ? new WeakMap() : null;

  function keywordHit(q, nkw) {
    if (nkw.length < 2) return false;
    var lastSp = nkw.lastIndexOf(" ");
    var endsSingleChar = lastSp !== -1 && (nkw.length - lastSp - 1) === 1;
    if (nkw.length <= 4 || lastSp === -1 || endsSingleChar) {
      var re = _KW_REGEX_CACHE.get(nkw);
      if (!re) {
        re = new RegExp("(?:^|[^a-z0-9])" + escapeRegex(nkw) + "(?:$|[^a-z0-9])");
        _KW_REGEX_CACHE.set(nkw, re);
      }
      return re.test(q);
    }
    return q.indexOf(nkw) !== -1;
  }

  function mapTextToOsymCodes(rawText, educationLevel, category, osymCodes) {
    var cat = category || "mezuniyet";
    var q = normalizeTr(rawText);
    var codes = osymCodes || [];
    var byId = {};
    codes.forEach(function (c) { byId[c.code] = c; });

    var matched = [];
    if (cat === "mezuniyet" && GENERIC_EDU_CODE[educationLevel]) {
      matched.push(GENERIC_EDU_CODE[educationLevel]);
    }
    if (!q) return matched;

    var rawFourDigits = q.match(/\b\d{4}\b/g) || [];
    rawFourDigits.forEach(function (rc) {
      var cobj = byId[rc];
      if (cobj && (cat === "all" || cobj.category === cat)) {
        if (cat === "mezuniyet" && educationLevel && cobj.education_level !== "tum" && cobj.education_level !== educationLevel) {
          return;
        }
        if (matched.indexOf(rc) === -1) matched.push(rc);
      }
    });

    codes.forEach(function (item) {
      if (cat !== "all" && item.category !== cat) return;
      if (cat === "mezuniyet" && educationLevel && item.education_level !== "tum" && item.education_level !== educationLevel) return;

      var qClean = q;
      var excludes = item.exclude_keywords || [];
      for (var ei = 0; ei < excludes.length; ei++) {
        var nex = normalizeTr(excludes[ei]);
        if (nex && qClean.indexOf(nex) !== -1) {
          qClean = qClean.split(nex).join(" ");
        }
      }

      var kws = item.keywords || [];
      for (var i = 0; i < kws.length; i++) {
        var nkw = normalizeTr(kws[i]);
        if (keywordHit(qClean, nkw)) {
          if (matched.indexOf(item.code) === -1) matched.push(item.code);
          break;
        }
      }
    });

    if (cat === "sertifika" || cat === "all") {
      var expanded = Array.from(expandCertImplications(matched)).sort(cmpStr);
      expanded.forEach(function (c) {
        if (matched.indexOf(c) === -1) matched.push(c);
      });
    }
    return matched;
  }

  function evaluateKpssValidity(examDateStr, refDate, maxDays) {
    if (!examDateStr) {
      return { status: "none", is_valid: false, days_left: null, expires_on: null, label: "KPSS Sınav Tarihi Girilmedi" };
    }
    var parsed = parseIsoDateUtc(examDateStr);
    if (!parsed) {
      return { status: "none", is_valid: false, days_left: null, expires_on: null, label: "Geçersiz Tarih Formatı" };
    }
    var today = todayTsiUtc(refDate);
    var ttlDays = maxDays || 730;
    var expMs = parsed.ms + ttlDays * 86400000;
    var expDt = new Date(expMs);
    var expY = expDt.getUTCFullYear();
    var expMo = expDt.getUTCMonth() + 1;
    var expD = expDt.getUTCDate();
    var expIso = expY + "-" + String(expMo).padStart(2, "0") + "-" + String(expD).padStart(2, "0");
    var expTr = String(expD).padStart(2, "0") + "." + String(expMo).padStart(2, "0") + "." + expY;
    var daysLeft = Math.round((expMs - today.ms) / 86400000);

    if (daysLeft < 0) {
      return { status: "expired", is_valid: false, days_left: daysLeft, expires_on: expIso, label: "Süresi Dolmuş (" + Math.abs(daysLeft) + " gün önce bitti)" };
    }
    if (daysLeft <= 90) {
      return { status: "expiring_soon", is_valid: true, days_left: daysLeft, expires_on: expIso, label: "Yakında Doluyor (" + daysLeft + " gün kaldı — " + expTr + ")" };
    }
    return { status: "valid", is_valid: true, days_left: daysLeft, expires_on: expIso, label: "Geçerli (" + daysLeft + " gün kaldı — " + expTr + " son)" };
  }

  function computeKpssStatus(profile, effEdu, refDate) {
    var expectedScoreType = EDU_TO_SCORE_TYPE[effEdu] || "P3";
    var kpssScores = profile.kpss_scores || {};
    var rawScore = kpssScores[expectedScoreType];
    var userScore = null;
    if (rawScore !== undefined && rawScore !== null && rawScore !== "" && rawScore !== 0 && rawScore !== "0") {
      var fv = parseFloat(rawScore);
      if (!isNaN(fv) && fv > 0) userScore = round2(fv);
    }

    var examDate = String(profile.kpss_exam_date || "").trim() || null;
    var val = evaluateKpssValidity(examDate, refDate);
    var refIso = todayTsiUtc(refDate).iso;

    if (userScore === null) {
      return {
        code: "MISSING",
        is_usable: false,
        is_valid: false,
        status: "none",
        score_type: expectedScoreType,
        user_score: null,
        exam_date: examDate,
        days_left: val.days_left,
        expires_on: val.expires_on,
        ref_date: refIso,
        label: "KPSS Puanı Girilmedi",
        warning: null
      };
    }

    if (!examDate || val.status === "none") {
      return {
        code: "ASSUMED_VALID_NO_DATE",
        is_usable: true,
        is_valid: true,
        status: "assumed_valid",
        score_type: expectedScoreType,
        user_score: userScore,
        exam_date: null,
        days_left: null,
        expires_on: null,
        ref_date: refIso,
        label: expectedScoreType + ": " + userScore.toFixed(2) + " (Sınav tarihi girilmedi — geçerli varsayıldı)",
        warning: "KPSS sınav tarihi girilmediği için puanınız geçerli varsayıldı; kesin 2 yıl kontrolü için sınav tarihini girin."
      };
    }

    if (val.status === "expired") {
      return {
        code: "EXPIRED",
        is_usable: false,
        is_valid: false,
        status: "expired",
        score_type: expectedScoreType,
        user_score: userScore,
        exam_date: examDate,
        days_left: val.days_left,
        expires_on: val.expires_on,
        ref_date: refIso,
        label: val.label,
        warning: "KPSS puanınızın 2 yıllık yasal geçerlilik süresi dolmuştur."
      };
    }

    if (val.status === "expiring_soon") {
      return {
        code: "EXPIRING_SOON",
        is_usable: true,
        is_valid: true,
        status: "expiring_soon",
        score_type: expectedScoreType,
        user_score: userScore,
        exam_date: examDate,
        days_left: val.days_left,
        expires_on: val.expires_on,
        ref_date: refIso,
        label: val.label,
        warning: "KPSS puanınızın geçerliliği " + val.days_left + " gün içinde doluyor."
      };
    }

    return {
      code: "VALID",
      is_usable: true,
      is_valid: true,
      status: "valid",
      score_type: expectedScoreType,
      user_score: userScore,
      exam_date: examDate,
      days_left: val.days_left,
      expires_on: val.expires_on,
      ref_date: refIso,
      label: val.label,
      warning: null
    };
  }

  function computeEkpssStatus(profile, refDate) {
    var rawS = profile.ekpss_score;
    if (rawS === undefined || rawS === null || rawS === "" || rawS === 0 || rawS === "0") {
      rawS = profile.kpss_scores ? profile.kpss_scores.EKPSS : null;
    }
    var uScore = null;
    if (rawS !== undefined && rawS !== null && rawS !== "" && rawS !== 0 && rawS !== "0") {
      var fv = parseFloat(String(rawS).replace(",", ".").trim());
      if (!isNaN(fv) && fv > 0) uScore = round2(fv);
    }
    if (uScore === null) return null;
    var exDate = String(profile.ekpss_exam_date || "").trim() || null;
    var val = evaluateKpssValidity(exDate, refDate, 1461);
    var code = "VALID";
    if (!exDate || val.status === "none") code = "ASSUMED_VALID_NO_DATE";
    else if (val.status === "expired") code = "EXPIRED";
    else if (val.status === "expiring_soon") code = "EXPIRING_SOON";
    return {
      code: code,
      user_score: uScore,
      score_type: "EKPSS",
      days_left: val.days_left,
      expires_on: val.expires_on,
      label: val.label
    };
  }

  function getKpssAScore(profile) {
    var rawA = profile.kpss_a_score;
    if (rawA === undefined || rawA === null || rawA === "" || rawA === 0 || rawA === "0") {
      rawA = profile.kpss_scores ? profile.kpss_scores.KPSS_A : null;
    }
    var v = parseOptionalFloat(rawA);
    return (v !== null && v > 0) ? round2(v) : null;
  }

  function hasPilotLicense(profile) {
    var certTxt = normalizeTr(profile.certificates_text || "");
    var codesTxt = (profile.cert_osym_codes || []).map(function (x) { return String(x).toLowerCase(); }).join(" ");
    var blob = certTxt + " " + codesTxt;
    return ["pilot", "cpl", "atpl", "ppl", "shgm", "ucus lisans", "ucak pilot", "helikopter pilot"].some(function (k) {
      return blob.indexOf(k) !== -1;
    });
  }

  function scrubOrgNoiseForDept(textNorm) {
    var out = textNorm;
    for (var i = 0; i < ORG_NAME_NOISE_PATTERNS.length; i++) {
      out = out.replace(ORG_NAME_NOISE_PATTERNS[i], " ");
    }
    return out.replace(/\s+/g, " ").trim();
  }

  function stripInstitutionPrefix(textNorm, instNorm) {
    if (!textNorm) return "";
    var t = textNorm;
    if (instNorm && instNorm.length >= 4) {
      var instClean = instNorm.replace(/^t\.?\s*c\.?\s+/, "").trim();
      var instBase = instClean.replace(/\s*(?:rektorlugu|baskanligi|genel mudurlugu|bakanligi|komutanligi|belediyesi|belediye baskanligi|mudurlugu|kurumu)$/, "").trim();
      var cands = [instNorm, instClean, instBase];
      for (var i = 0; i < cands.length; i++) {
        var cand = cands[i];
        if (cand && cand.length >= 4 && t.indexOf(cand) === 0) {
          var rem = t.slice(cand.length).trim();
          rem = rem.replace(/^(?:rektorlugunden|rektorlugu|baskanligindan|baskanligi|genel mudurlugunden|genel mudurlugu|bakanligindan|bakanligi|komutanligindan|komutanligi|belediyesinden|belediye baskanligindan|mudurlugunden|ajansindan|kurumundan|nden|ndan|ten|tan|den|dan)?[\s\-:,/]*/, "").trim();
          t = rem;
          break;
        }
      }
      if (instClean && t.indexOf(instClean) === 0) {
        t = t.slice(instClean.length).replace(/^[\s\-:,/]+|[\s\-:,/]+$/g, "");
      }
    }
    return t;
  }

  function extractCitiesFromTexts(cityField, instText, titleText) {
    var combined = normalizeTr((cityField || "") + " " + (instText || "") + " " + (titleText || ""));
    var nwCore = normalizeTr((instText || "") + " " + (titleText || ""));
    var nwMarkers = ["turkiye geneli", "81 il", "tasra teskilati", "tum iller", "anadolu illeri"];
    var isNationwide = nwMarkers.some(function (k) { return nwCore.indexOf(k) !== -1; });
    var found = [];

    Object.keys(CITY_ALIASES).forEach(function (alias) {
      if (alias === "gaziosmanpasa" && combined.indexOf("gaziosmanpasa universitesi") !== -1) return;
      var canonical = CITY_ALIASES[alias];
      if (keywordHit(combined, alias) && found.indexOf(canonical) === -1) {
        found.push(canonical);
      }
    });

    for (var i = 0; i < TURKISH_CITIES_81.length; i++) {
      var cn = TURKISH_CITIES_81[i].norm;
      if (found.indexOf(cn) !== -1) continue;
      if (cn === "ordu") {
        var cNorm = normalizeTr(cityField || "");
        if (keywordHit(cNorm, "ordu") || ["ordu ili", "ordu buyuksehir", "ordu belediye", "ordu universitesi", "ordu valiligi"].some(function (k) { return combined.indexOf(k) !== -1; })) {
          found.push("ordu");
        }
        continue;
      }
      var re = _CITY_REGEX_MAP[cn];
      if (re && re.test(combined)) {
        found.push(cn);
      }
    }

    if (!found.length) isNationwide = true;
    found.sort(cmpStr);
    return { cities: found, is_nationwide: isNationwide };
  }

  function detectInstitutionSector(instNorm) {
    if (!instNorm) return "devlet";
    if (instNorm.indexOf("vakiflar genel mudurlugu") !== -1 || instNorm.indexOf("vakifbank") !== -1) return "devlet";
    for (var i = 0; i < VAKIF_UNIVERSITY_KEYWORDS.length; i++) {
      if (instNorm.indexOf(VAKIF_UNIVERSITY_KEYWORDS[i]) !== -1) return "vakif_universitesi";
    }
    if (instNorm.indexOf("vakif") !== -1 && instNorm.indexOf("universite") !== -1) return "vakif_universitesi";
    return "devlet";
  }

  function isKitInstitution(instNorm) {
    if (!instNorm) return false;
    for (var i = 0; i < KIT_INSTITUTION_KEYWORDS.length; i++) {
      if (keywordHit(instNorm, KIT_INSTITUTION_KEYWORDS[i])) return true;
    }
    return false;
  }

  function resolveEmploymentRegime(track, is4b, instNorm) {
    if (track === "ISKUR_4D_KURA") return "4D_ISCI";
    if (track === "BILISIM_375") return "375_BILISIM";
    if (track === "KPSS_A_KARIYER") return "KPSS_A";
    if (track === "OZEL_SINAV") return "OZEL_SINAV";
    if (track === "ASKERI_EMNIYET") return "ASKERI";
    if (track === "AKADEMIK_YOK") return "AKADEMIK";
    if ((track === "KPSS_B_MERKEZI" || track === "KPSS_B_4B") && isKitInstitution(instNorm)) return "KIT_399";
    if (is4b || track === "KPSS_B_4B") return "4B_SOZLESMELI";
    return "4A_MEMUR";
  }

  function resolveApplicationChannel(track, isTusDus, sourceNameNorm, sourceUrlNorm, instNorm, roleText) {
    if (sourceNameNorm.indexOf("osym") !== -1 || sourceUrlNorm.indexOf("osym") !== -1 || track === "OZEL_SINAV" || isTusDus) {
      return "osym_ais";
    }
    if (sourceNameNorm.indexOf("iskur") !== -1 || sourceUrlNorm.indexOf("iskur") !== -1 || track === "ISKUR_4D_KURA") {
      return "iskur";
    }
    var srcCombo = sourceNameNorm + " " + sourceUrlNorm + " " + roleText;
    if (hasAny(srcCombo, ["kariyer kapisi", "cbiko", "isealimkariyerkapisi"])) {
      return "kariyer_kapisi";
    }
    if (
      track === "KPSS_B_4B" &&
      hasAny(instNorm, ["bakanlig", "baskanlig", "genel mudurlug", "kurumu"]) &&
      instNorm.indexOf("universite") === -1 &&
      instNorm.indexOf("belediye") === -1
    ) {
      return "kariyer_kapisi";
    }
    return "kurum_web";
  }

  function extractSpecialConditions(track, roleText, hasInterview) {
    var conds = [];
    if (hasAny(roleText, ["ikamet", "il sinirlari", "adnks"])) conds.push("ikamet");
    if (
      (roleText.indexOf("boy") !== -1 && roleText.indexOf("kilo") !== -1) ||
      roleText.indexOf("vki") !== -1 ||
      roleText.indexOf("vucut kitle") !== -1 ||
      hasAny(roleText, ["zabita", "itfaiye", "infaz ve koruma", "ikm"])
    ) {
      conds.push("boy_kilo");
    }
    if (
      track === "BILISIM_375" ||
      hasAny(roleText, ["yil tecrube", "yil mesleki", "yil deneyim", "is tecrubesi", "mesleki tecrube"])
    ) {
      conds.push("tecrube");
    }
    if (hasInterview) conds.push("mulakat");
    return conds;
  }

  function resolveMarketRoleKey(track, roleText, hasSpecificDepts) {
    if (track === "BILISIM_375") return "BILISIM_375";
    if (track === "KPSS_A_KARIYER") return "KPSS_A_KARIYER";
    if (track !== "KPSS_B_MERKEZI" && track !== "KPSS_B_4B") return null;
    if (roleText.indexOf("zabita") !== -1) return "BELEDIYE_ZABITA";
    if (roleText.indexOf("itfaiye") !== -1) return "BELEDIYE_ITFAIYE";
    if (hasAny(roleText, ["zabit katib", "infaz ve koruma", "ikm", "mubasir"])) return "KPSS_B_4B_ADALET";
    if (hasAny(roleText, ["hemsire", "ebe", "paramedik", "saglik", "diyetisyen", "fizyoterapist", "radyoloji", "anestezi", "tibbi sekreter"])) {
      return "KPSS_B_4B_SAGLIK";
    }
    if (hasAny(roleText, ["koruma ve guvenlik", "ozel guvenlik", "guvenlik gorevlisi"])) return "KPSS_B_4B_GUVENLIK";
    if (hasAny(roleText, ["destek personeli", "temizlik", "sofor", "hizmetli", "asci", "kaloriferci"])) return "KPSS_B_4B_DESTEK";
    if (hasAny(roleText, ["buro personeli", "buro", "vhki", "memur", "bilgisayar isletmeni", "yurt yonetim"])) {
      if (track === "KPSS_B_4B") return "KPSS_B_4B_BURO";
      return hasSpecificDepts ? "KPSS_B_MERKEZI_BRANS" : "KPSS_B_MERKEZI_GENEL";
    }
    if (hasSpecificDepts || hasAny(roleText, ["muhendis", "mimar", "avukat", "tekniker", "teknisyen", "veteriner", "psikolog", "sosyal calismaci", "kutuphaneci", "istatistikci"])) {
      return "KPSS_B_MERKEZI_BRANS";
    }
    return track === "KPSS_B_4B" ? "KPSS_B_4B_BURO" : "KPSS_B_MERKEZI_GENEL";
  }

  function computeMarketPosition(isActiveJob, confidence, track, isKuraMode, recMinScore, marketRoleKey, userScore) {
    if (isActiveJob && confidence === "low") return { estimated_cutoff: null, market_band: "Kılavuzda" };
    if (isKuraMode) return { estimated_cutoff: null, market_band: "Kura / Şans" };
    if (track === "KPSS_A_KARIYER" || track === "OZEL_SINAV") return { estimated_cutoff: null, market_band: "Özel Sınav" };
    if (track === "KPSS_B_MERKEZI" || track === "KPSS_B_4B" || track === "BILISIM_375") {
      var est = null;
      if (!isActiveJob) {
        if (recMinScore !== undefined && recMinScore !== null && Number(recMinScore) > 0) {
          est = round2(Number(recMinScore));
        }
      } else {
        var roleCfg = marketRoleKey ? ROLE_MARKET_CUTOFF_OFFSETS[marketRoleKey] : null;
        if (recMinScore !== undefined && recMinScore !== null && Number(recMinScore) > 0) {
          var offset = roleCfg ? Number(roleCfg.offset_above_baraj) : 8.0;
          est = round2(Math.min(92.0, Number(recMinScore) + offset));
        } else if (roleCfg) {
          est = round2(Number(roleCfg.typical_min));
        }
      }
      if (est !== null && userScore !== undefined && userScore !== null) {
        var diff = round2(Number(userScore) - est);
        if (diff >= 2.5) return { estimated_cutoff: est, market_band: "Güvenli" };
        if (diff >= -1.0) return { estimated_cutoff: est, market_band: "Hedef" };
        if (diff >= -3.5) return { estimated_cutoff: est, market_band: "Sürpriz" };
        return { estimated_cutoff: est, market_band: "Riskli" };
      }
      return { estimated_cutoff: est, market_band: "Kılavuzda" };
    }
    if (track === "AKADEMIK_YOK" || track === "ASKERI_EMNIYET" || track === "EKPSS") {
      return { estimated_cutoff: null, market_band: "Özel Sınav" };
    }
    return { estimated_cutoff: null, market_band: "Kılavuzda" };
  }

  function isOpaqueRoleText(roleCore, qualSnippet) {
    var combined = normalizeTr((roleCore || "") + " " + (qualSnippet || ""));
    var rawTokens = combined.match(/[a-z0-9]+/g) || [];
    var tokens = rawTokens.filter(function (tok) {
      return !OPAQUE_FILLER_TOKENS.has(tok) && !/^\d+$/.test(tok);
    });
    if (!tokens.length) return true;

    var meaningfulRoleMarkers = [
      "personel", "memur", "isci", "sozlesmeli", "4/b", "4b", "uzman", "mufettis", "denetci",
      "muhendis", "mimar", "avukat", "hemsire", "ebe", "tabip", "doktor", "diyetisyen", "psikolog",
      "fizyoterapist", "tekniker", "teknisyen", "zabita", "itfaiye", "sofor", "guvenlik", "destek",
      "buro", "katib", "katip", "infaz", "ikm", "hizmetli", "temizlik", "asci",
      "ogretim uye", "ogretim eleman", "ogretim gorev", "arastirma gorev",
      "docent", "profesor", "bilisim", "programci", "yazilim", "subay", "astsubay", "erbas", "polis",
      "bekci", "pilot", "kutuphaneci", "veteriner", "istatistikci", "kaymakam", "hakim", "savci",
      "kpss", "ekpss", "tus", "dus", "kura", "temin", "sinav", "tercih", "yerlestirme",
      "kadro", "pozisyon", "stajyer", "asistan", "hukuk", "maliye", "icra", "mubasir", "yurt"
    ];
    return !meaningfulRoleMarkers.some(function (m) { return combined.indexOf(m) !== -1; });
  }

  function hasAny(str, arr) {
    for (var i = 0; i < arr.length; i++) {
      if (str.indexOf(arr[i]) !== -1) return true;
    }
    return false;
  }

  function extractJobRequirementsV2(job, osymCodes) {
    var codesList = osymCodes || [];
    var instNorm = normalizeTr(job.institution || "");
    var titleNorm = normalizeTr(job.title || "");
    var posNorm = normalizeTr(job.position || "");
    var eduField = normalizeTr(job.education_level || "");
    var kpssField = normalizeTr(job.kpss_requirement || "");
    var qualSnippet = normalizeTr(job.qual_snippet || job.ai_summary || "");
    var sourceUrlNorm = normalizeTr(job.source_url || "");
    var sourceNameNorm = normalizeTr(job.source_name || "");

    if (eduField.indexOf("kilavuzda") !== -1 || eduField.indexOf("belirtilmistir") !== -1) eduField = "";
    if (kpssField.indexOf("ilanda belirtilmistir") !== -1 || kpssField.indexOf("kilavuzda") !== -1) kpssField = "";

    var titleRole = stripInstitutionPrefix(titleNorm, instNorm);
    var posRole = stripInstitutionPrefix(posNorm, instNorm);
    if (posRole === "kamu personeli" || posRole === "personel" || posRole === "none") posRole = "";

    var roleCore = normalizeTr(posRole + " " + titleRole);
    var roleText = normalizeTr(roleCore + " " + eduField + " " + kpssField + " " + qualSnippet);
    var roleDeptText = scrubOrgNoiseForDept(roleText);
    var titleAndRole = normalizeTr(titleRole + " " + posRole + " " + qualSnippet);

    var instSector = detectInstitutionSector(instNorm);
    var cityRes = extractCitiesFromTexts(job.city || "", job.institution || "", job.title || "");

    var isCancellation = Boolean(job.is_cancellation) || hasAny(titleNorm, ["iptal", "duzeltme ilani", "duzeltme)", "(duzeltme"]);

    var nonRecMarkers = [
      "sinav sonuc", "nihai sonuc", "yerlestirme sonuc", "mulakat sonuc",
      "sozlu sinav duyurusu", "yazili sinav duyurusu", "sinavina iliskin duyuru",
      "kazananlar listesi", "aday listesi", "evrak teslim", "ihale ilani",
      "satis ilani", "kiraya verme", "gorevde yukselme", "unvan degisikligi",
      "kurumlar arasi naklen", "naklen atama", "yurt disina gonderilecek",
      "yetistirilmek amaciyla"
    ];
    var isNonRecruitment = isCancellation || hasAny(titleNorm, nonRecMarkers) || hasAny(roleCore, nonRecMarkers);

    var isTusDus = /(?:^|[^a-z])(tus|dus|ydus|eus)(?:$|[^a-z])/.test(titleNorm) ||
      titleNorm.indexOf("tipta uzmanlik") !== -1 ||
      titleNorm.indexOf("dis hekimliginde uzmanlik") !== -1;

    var ekpssKws = ["ekpss", "engelli kamu personeli", "engelli personel", "engelli isci", "engelli memur"];
    var isEkpss = hasAny(roleText, ekpssKws) || hasAny(titleNorm, ekpssKws);

    var acadKws = [
      "ogretim uyesi", "ogretim elemani", "ogretim gorevlisi", "arastirma gorevlisi",
      "ogr. gor.", "ars. gor.", "dr. ogr. uyesi", "doktor ogretim uyesi",
      "docent", "profesor", "akademik personel", "ogretim uye"
    ];
    var explicitAcademic = hasAny(roleText, acadKws) || hasAny(titleNorm, acadKws) || isTusDus ||
      (hasAny(sourceUrlNorm, ["akademik-personel-alimlari", "ogretim-uyesi-alimi", "ogretim-elemani-alimi"]) &&
        !hasAny(roleText, ["4/b", "sozlesmeli personel", "sozlesmeli egitim", "isci", "bilisim"]));

    var askeriKws = [
      "uzman erbas", "sozlesmeli er", "subay", "astsubay", "pomem", "pmyo", "paem",
      "bekci", "carsi ve mahalle bekci", "askeri ogrenci", "sozlesmeli pilot", "pilot (ucak)",
      "pilot (helikopter)", "uzman jandarma", "jandarma temin"
    ];
    var explicitAskeri = hasAny(roleText, askeriKws) || hasAny(titleNorm, askeriKws) ||
      (hasAny(instNorm, ["jandarma", "sahil guvenlik", "emniyet genel", "milli savunma"]) &&
        hasAny(roleCore, ["temin", "erbas", "subay", "astsubay", "pilot", "polis"]));

    var bilisimKws = ["sozlesmeli bilisim", "bilisim personeli", "buyuk olcekli bilgi islem"];
    var explicitBilisim375 = hasAny(roleText, bilisimKws) || hasAny(titleNorm, bilisimKws) ||
      (roleText.indexOf("375 sayili") !== -1 && roleText.indexOf("bilisim") !== -1);

    var ozelSinavKws = [
      "kaymakam aday", "kaymakamlik", "hakim ve savci", "hakim aday", "savci aday",
      "idari yargi hakim", "adli yargi hakim", "idari yargi savci", "adli yargi savci"
    ];
    var explicitOzelSinav = hasAny(roleText, ozelSinavKws) || hasAny(titleNorm, ozelSinavKws) ||
      hasAny(titleNorm, ["idari yargi", "adli yargi"]) || hasAny(roleCore, ["idari yargi", "adli yargi"]);

    var kpssAKws = [
      "uzman yardimci", "mufettis yardimci", "mufettis", "denetci yardimci", "denetmen yardimci",
      "kontrolor", "gelir uzman yardimci", "vergi mufettis", "sayistay", "tuba uzmani", "alan uzmani",
      "kariyer meslek", "a grubu", "kpss p48", "kpss p4 ", "kpss p35"
    ];
    var explicitKpssA = !explicitOzelSinav && (hasAny(roleText, kpssAKws) || hasAny(titleNorm, kpssAKws));

    var iskurKws = [
      "surekli isci", "daimi isci", "gecici isci", "4/d", "noter kurasi", "kura ile",
      "kpss sartsiz", "kpss'siz", "kpss aranmaz", "beden iscisi", "eski hukumlu",
      "tmy", "temizlik iscisi", "orman iscisi", "isgucu uyum", "isci alim", "isci alacak"
    ];
    var explicitIskur4d = hasAny(roleText, iskurKws) || hasAny(titleNorm, iskurKws);

    var b4Kws = [
      "4/b", "4-b", "sozlesmeli personel", "sozlesmeli saglik", "sozlesmeli buro",
      "sozlesmeli destek", "sozlesmeli koruma", "sozlesmeli muhendis", "sozlesmeli avukat",
      "sozlesmeli tekniker", "sozlesmeli teknisyen", "sozlesmeli programci",
      "zabit katib", "infaz ve koruma", "yurt yonetim", "destek personeli", "buro personeli"
    ];
    var explicit4b = hasAny(roleText, b4Kws) || hasAny(titleNorm, b4Kws);

    var opaque = !isNonRecruitment && !explicitAcademic && !explicitAskeri && !explicitBilisim375 &&
      !explicitOzelSinav && !explicitKpssA && !explicitIskur4d && !explicit4b && !isEkpss &&
      isOpaqueRoleText(scrubOrgNoiseForDept(roleCore), qualSnippet);

    var track = "KPSS_B_MERKEZI";
    if (isNonRecruitment) track = "NON_RECRUITMENT";
    else if (isEkpss) track = "EKPSS";
    else if (explicitAcademic) track = "AKADEMIK_YOK";
    else if (explicitAskeri) track = "ASKERI_EMNIYET";
    else if (explicitBilisim375) track = "BILISIM_375";
    else if (explicitOzelSinav) track = "OZEL_SINAV";
    else if (explicitKpssA) track = "KPSS_A_KARIYER";
    else if (explicitIskur4d) track = "ISKUR_4D_KURA";
    else if (explicit4b) track = "KPSS_B_4B";

    var isKpssFree = (track === "ISKUR_4D_KURA" || track === "AKADEMIK_YOK") ||
      (track !== "OZEL_SINAV" && hasAny(roleText, ["kpss sartsiz", "kpss'siz", "kpss aranmaz", "kura ile", "noter kurasi"]));
    if (track === "ASKERI_EMNIYET" && (hasAny(roleText, ["uzman erbas", "sozlesmeli er"]) || hasAny(titleNorm, ["uzman erbas", "sozlesmeli er"]))) {
      isKpssFree = true;
    }

    var minBaraj = null;
    var kpssBarajText = roleText
      .replace(/p\d{1,3}\b/g, " ")
      .replace(/\b\d{1,2}\.\d{1,2}\.\d{2,4}\b/g, " ")
      .replace(/\b(?:19|20)\d{2}\b/g, " ");
    var parsedBaraj = null;
    if (track !== "OZEL_SINAV" && !isKpssFree) {
      var kpssRx = /(?:en az\s*(\d{2,3})\s*(?:puan|kpss)?|kpss[^\d]{0,16}(\d{2})\s*(?:puan|ve uzeri|taban))/g;
      var mKpss;
      while ((mKpss = kpssRx.exec(kpssBarajText)) !== null) {
        var valI = parseInt(mKpss[1] || mKpss[2], 10);
        if (valI >= 50 && valI <= 95) {
          parsedBaraj = valI;
          break;
        }
      }
    }
    if (track === "OZEL_SINAV") {
      minBaraj = null;
    } else if (parsedBaraj !== null) {
      minBaraj = parsedBaraj;
    } else if (!isKpssFree && !opaque) {
      if (hasAny(roleText, ["zabita", "itfaiye"])) minBaraj = 60.0;
      else if (hasAny(roleText, ["zabit katib", "infaz ve koruma", "ikm", "mubasir"])) minBaraj = 70.0;
      else if (track === "BILISIM_375") minBaraj = 70.0;
      else if (track === "KPSS_A_KARIYER") minBaraj = 70.0;
    }

    var roleDeptNoOnlisans = roleDeptText.split("onlisans").join(" ").split("on lisans").join(" ");
    var edus = [];
    if (track === "AKADEMIK_YOK" || track === "KPSS_A_KARIYER" || track === "OZEL_SINAV" || track === "BILISIM_375") {
      edus = ["lisans"];
    } else if (track === "ASKERI_EMNIYET") {
      if (hasAny(titleAndRole, ["uzman erbas", "sozlesmeli er"])) edus = ["ortaogretim", "onlisans", "lisans"];
      else if (titleAndRole.indexOf("astsubay") !== -1) edus = ["onlisans", "lisans"];
      else edus = ["lisans"];
    } else if (track === "ISKUR_4D_KURA") {
      if (roleDeptNoOnlisans.indexOf("lisans") !== -1 && roleDeptText.indexOf("ortaogretim") === -1 && roleDeptText.indexOf("ilkogretim") === -1) {
        edus = ["lisans"];
      } else if ((roleDeptText.indexOf("onlisans") !== -1 || roleDeptText.indexOf("on lisans") !== -1) && roleDeptText.indexOf("ortaogretim") === -1) {
        edus = ["onlisans"];
      } else {
        edus = ["ilkogretim", "ortaogretim", "onlisans", "lisans"];
      }
    } else {
      var hasFlexRole = hasAny(roleDeptText, ["zabita", "itfaiye", "koruma ve guvenlik", "guvenlik gorevlisi", "sofor"]);
      var hasOnlyLise = hasAny(roleDeptText, ["sadece lise", "sadece ortaogretim", "yalnizca lise", "yalnizca ortaogretim"]);
      var hasExplicitEduWord = hasAny(roleDeptText, ["lisans", "onlisans", "on lisans", "ortaogretim", "lise", "2001", "3001", "4001"]);
      if (hasFlexRole && !hasOnlyLise && !hasExplicitEduWord) {
        edus = ["ortaogretim", "onlisans", "lisans"];
      } else {
        if (roleDeptNoOnlisans.indexOf("lisans") !== -1 || hasAny(roleDeptText, [
          "muhendis", "mimar", "avukat", "tabip", "hekim", "eczaci", "diyetisyen",
          "psikolog", "fizyoterapist", "veteriner", "istatistikci", "kutuphaneci",
          "sosyal calismaci", "uzman", "mufettis", "denetci", "denetmen"
        ])) {
          edus.push("lisans");
        }
        if (hasAny(roleDeptText, [
          "onlisans", "on lisans", "tekniker", "paramedik", "tibbi sekreter",
          "radyoloji", "anestezi", "diyaliz", "odyometri", "optisyen"
        ])) {
          edus.push("onlisans");
        }
        if (hasAny(roleDeptText, [
          "ortaogretim", "lise", "teknisyen", "hizmetli", "temizlik", "ascilik",
          "asci", "destek personeli", "infaz ve koruma", "zabit katib",
          "mubasir", "kaloriferci"
        ])) {
          edus.push("ortaogretim");
        }
        if (!edus.length) {
          edus = (track === "KPSS_B_4B" || opaque) ? ["lisans", "onlisans", "ortaogretim"] : ["lisans", "onlisans"];
        }
      }
    }

    var scoreByEdu = {};
    edus.forEach(function (lvl) {
      if (track === "OZEL_SINAV") {
        scoreByEdu[lvl] = { score_type: "OZEL_SINAV", min_baraj: null };
      } else if (track === "KPSS_A_KARIYER") {
        scoreByEdu[lvl] = { score_type: "KPSS_A", min_baraj: minBaraj || 70.0 };
      } else if (isKpssFree) {
        var st = isTusDus ? "TUS_DUS" : (track === "AKADEMIK_YOK" ? "ALES_YOK" : "KPSS_SIZ");
        scoreByEdu[lvl] = { score_type: st, min_baraj: null };
      } else if (track === "EKPSS") {
        scoreByEdu[lvl] = { score_type: "EKPSS", min_baraj: minBaraj };
      } else {
        scoreByEdu[lvl] = { score_type: EDU_TO_SCORE_TYPE[lvl] || "P3", min_baraj: minBaraj };
      }
    });

    var deptByEdu = {};
    var allSpecificDepts = [];
    edus.forEach(function (lvl) {
      if (lvl === "ilkogretim") {
        deptByEdu[lvl] = [];
        return;
      }
      if (isTusDus && lvl === "lisans") {
        var tusCodes = [];
        if (titleNorm.indexOf("dus") !== -1 || titleNorm.indexOf("dis hekim") !== -1) tusCodes.push("4717");
        if (titleNorm.indexOf("tus") !== -1 || titleNorm.indexOf("tip") !== -1 || !tusCodes.length) {
          if (tusCodes.indexOf("4729") === -1) tusCodes.push("4729");
        }
        deptByEdu[lvl] = tusCodes;
        tusCodes.forEach(function (c) { if (allSpecificDepts.indexOf(c) === -1) allSpecificDepts.push(c); });
        return;
      }
      if (opaque) {
        deptByEdu[lvl] = [];
        return;
      }
      var rawDepts = mapTextToOsymCodes(roleDeptText, lvl, "mezuniyet", codesList);
      var specific = rawDepts.filter(function (c) { return c !== "2001" && c !== "3001" && c !== "4001"; });
      if (lvl === "lisans" && !specific.length) {
        if (track === "BILISIM_375") {
          specific = BILISIM_375_DEPT_CODES.slice();
        } else if (track === "OZEL_SINAV") {
          if (roleText.indexOf("kaymakam") !== -1 || titleNorm.indexOf("kaymakam") !== -1) {
            specific = KAYMAKAM_DEPT_CODES.slice();
          } else if (roleText.indexOf("idari yargi") !== -1 || titleNorm.indexOf("idari yargi") !== -1) {
            specific = IDARI_YARGI_DEPT_CODES.slice();
          } else {
            specific = ADLI_YARGI_DEPT_CODES.slice();
          }
        }
      }
      deptByEdu[lvl] = specific;
      specific.forEach(function (c) { if (allSpecificDepts.indexOf(c) === -1) allSpecificDepts.push(c); });
    });

    var rawCertCodes = [];
    if (!opaque && track !== "AKADEMIK_YOK") {
      rawCertCodes = mapTextToOsymCodes(roleDeptText, null, "sertifika", codesList);
      if (hasAny(roleText, ["vhki", "veri hazirlama", "bilgisayar isletmeni"]) && rawCertCodes.indexOf("6225") === -1) {
        rawCertCodes.push("6225");
      }
      if (roleText.indexOf("otobus sofor") !== -1 && rawCertCodes.indexOf("6552") === -1) {
        rawCertCodes.push("6552");
      } else if (roleText.indexOf("sofor") !== -1 && rawCertCodes.indexOf("6519") === -1 && rawCertCodes.indexOf("6551") === -1 && rawCertCodes.indexOf("6552") === -1) {
        rawCertCodes.push("6519");
      }
      if (hasAny(roleText, ["koruma ve guvenlik", "ozel guvenlik", "guvenlik gorevlisi"])) {
        if (roleText.indexOf("silahli") !== -1 && roleText.indexOf("silahsiz") === -1) {
          if (rawCertCodes.indexOf("6218") === -1) rawCertCodes.push("6218");
        } else if (rawCertCodes.indexOf("6217") === -1 && rawCertCodes.indexOf("6218") === -1) {
          rawCertCodes.push("6217");
        }
      }
      if (roleText.indexOf("zabit katib") !== -1 && rawCertCodes.indexOf("6506") === -1) rawCertCodes.push("6506");
      if (roleText.indexOf("itfaiye") !== -1 && rawCertCodes.indexOf("6551") === -1) rawCertCodes.push("6551");

      if (rawCertCodes.indexOf("6218") !== -1 && rawCertCodes.indexOf("6217") !== -1) {
        rawCertCodes = rawCertCodes.filter(function (c) { return c !== "6217"; });
      }
      if ((rawCertCodes.indexOf("6551") !== -1 || rawCertCodes.indexOf("6552") !== -1) && rawCertCodes.indexOf("6519") !== -1) {
        rawCertCodes = rawCertCodes.filter(function (c) { return c !== "6519"; });
      }
    }

    var certsRequired = rawCertCodes.map(function (cc) {
      if (cc === "6225") {
        return { code: "6225", optional_by_transcript: true, exempt_dept_codes: CERT_6225_EXEMPT_DEPT_CODES.slice() };
      }
      return { code: cc, optional_by_transcript: false, exempt_dept_codes: [] };
    });

    var ydsMinLevel = null;
    var ydsMinScore = null;
    if (!opaque) {
      var mYdsNum = roleText.match(/(?:(?:yds|yokdil|e-yds)[^\d]{0,12}(\d{2})|(?:yds|yokdil|e-yds)[^.]{0,160}(?:en az|asgari)\s*(\d{2})\s*(?:puan|ve uzeri)?)/);
      if (mYdsNum) {
        var yv = parseInt(mYdsNum[1] || mYdsNum[2], 10);
        var lvlY = ydsScoreToLevel(yv);
        if (lvlY) {
          ydsMinLevel = lvlY;
          ydsMinScore = yv;
        }
      }
      if (ydsMinLevel === null && hasAny(roleText, ["yds", "yokdil", "e-yds", "yabanci dil"])) {
        var mYdsLvl = roleText.match(/(?:en az|asgari)\s*\(?([abcde])\)?\s*duzey/);
        if (mYdsLvl) {
          var lvlL = mYdsLvl[1].toUpperCase();
          ydsMinLevel = lvlL;
          ydsMinScore = YDS_CODE_TO_SCORE[YDS_LEVEL_TO_CODE[lvlL]] || null;
        }
      }
      if (ydsMinLevel === null) {
        var dilCodes = mapTextToOsymCodes(roleText, null, "dil", codesList);
        var dilPairs = [["7109", "A", 90], ["7107", "B", 80], ["7103", "C", 70], ["7101", "D", 60], ["7100", "E", 50]];
        for (var di = 0; di < dilPairs.length; di++) {
          if (dilCodes.indexOf(dilPairs[di][0]) !== -1) {
            ydsMinLevel = dilPairs[di][1];
            ydsMinScore = dilPairs[di][2];
            break;
          }
        }
      }
    }
    var ydsObj = { required: ydsMinLevel !== null, min_level: ydsMinLevel, min_score: ydsMinScore };

    var maxAge = null;
    var minAge = null;
    if (!opaque) {
      var mAge = roleText.match(/\b(25|27|28|30|32|35|40|45)\s*yas/);
      if (mAge) maxAge = parseInt(mAge[1], 10);
      else if (hasAny(roleText, ["zabita", "itfaiye", "infaz ve koruma", "ikm"])) maxAge = 30;
      else if (hasAny(titleAndRole, ["uzman erbas", "sozlesmeli er"])) maxAge = 27;
      else if (track === "KPSS_A_KARIYER" || track === "OZEL_SINAV") maxAge = 35;
    }
    var ageRule = { max_age: maxAge, min_age: minAge, basis: "jan1" };

    var gender = null;
    if (hasAny(titleAndRole, ["uzman erbas", "sozlesmeli er"])) {
      gender = "erkek";
    } else if (!opaque) {
      var hasM = hasAny(roleText, ["sadece erkek", "erkek aday", "1101"]);
      var hasF = hasAny(roleText, ["sadece kadin", "kadin aday", "1103"]);
      if (hasM && !hasF) gender = "erkek";
      else if (hasF && !hasM) gender = "kadin";
    }

    var is4b = track === "KPSS_B_4B" || roleText.indexOf("4/b") !== -1 || roleText.indexOf("4-b") !== -1;
    var hasInterview = (track === "KPSS_A_KARIYER" || track === "OZEL_SINAV" || track === "ASKERI_EMNIYET" || track === "BILISIM_375") ||
      hasAny(roleText, ["sozlu sinav", "mulakat", "uygulamali sinav", "zabita", "itfaiye", "infaz ve koruma", "ikm", "zabit katib"]);

    var confidence = "medium";
    if (opaque) {
      confidence = "low";
    } else if (
      allSpecificDepts.length > 0 ||
      certsRequired.length > 0 ||
      minBaraj !== null ||
      ydsObj.required ||
      ["AKADEMIK_YOK", "ASKERI_EMNIYET", "EKPSS", "KPSS_A_KARIYER", "OZEL_SINAV", "BILISIM_375", "NON_RECRUITMENT"].indexOf(track) !== -1 ||
      hasAny(roleCore, ["zabita", "itfaiye", "zabit katib", "infaz ve koruma", "muhendis", "avukat", "hemsire", "tekniker", "teknisyen", "sofor", "temizlik", "guvenlik", "buro", "destek", "vhki"])
    ) {
      confidence = "high";
    }

    var isPilot = hasAny(titleAndRole, ["sozlesmeli pilot", "pilot (ucak)", "pilot (helikopter)"]);
    var requiresMilitaryCompleted = hasAny(roleText, [
      "askerligini yapmis veya muaf",
      "askerlik hizmetini yapmis veya muaf",
      "fiilen askerlik hizmetini tamamlamis",
      "askerligini fiilen yapmis",
      "askerligini tamamlamis olmak"
    ]);
    var employmentRegime = resolveEmploymentRegime(track, is4b, instNorm);
    var applicationChannel = resolveApplicationChannel(track, isTusDus, sourceNameNorm, sourceUrlNorm, instNorm, roleText);
    var specialConditions = extractSpecialConditions(track, roleText, hasInterview);
    var marketRoleKey = resolveMarketRoleKey(track, roleText, allSpecificDepts.length > 0);

    var reqV2 = {
      track: track,
      institution_sector: instSector,
      confidence: confidence,
      is_non_recruitment: isNonRecruitment,
      is_tus_dus: isTusDus,
      is_pilot: isPilot,
      requires_military_completed: requiresMilitaryCompleted,
      employment_regime: employmentRegime,
      application_channel: applicationChannel,
      special_conditions: specialConditions,
      market_role_key: marketRoleKey,
      education_allowed: edus,
      score_by_edu: scoreByEdu,
      dept_by_edu: deptByEdu,
      certs_required: certsRequired,
      yds: ydsObj,
      age_rule: ageRule,
      gender: gender,
      is_4b: is4b,
      has_interview: hasInterview,
      cities: cityRes.cities,
      is_nationwide: cityRes.is_nationwide
    };

    var primaryScoreType = edus.length ? scoreByEdu[edus[0]].score_type : "P3";
    return {
      req_v2: reqV2,
      inferred_education: edus,
      inferred_score_type: primaryScoreType,
      inferred_min_kpss: minBaraj,
      inferred_dept_codes: allSpecificDepts,
      inferred_cert_codes: certsRequired.map(function (c) { return c.code; }),
      inferred_max_age: maxAge,
      inferred_is_kpss_free: isKpssFree,
      inferred_is_4b: is4b
    };
  }

  function computeAge(profile, todayUtc) {
    if (profile.age !== undefined && profile.age !== null && profile.age !== "" && profile.age !== 0 && profile.age !== "0") {
      var a = parseInt(profile.age, 10);
      if (!isNaN(a) && a >= 17 && a <= 65) return a;
    }
    if (profile.birth_year) {
      var by = parseInt(profile.birth_year, 10);
      if (!isNaN(by) && by >= 1950 && by <= todayUtc.y - 16) return todayUtc.y - by;
    }
    return null;
  }

  function computeDateUrgency(job, todayUtc) {
    var startD = parseIsoDateUtc(job.application_start_date);
    var endD = parseIsoDateUtc(job.application_end_date);
    var isUpcoming = Boolean(startD && startD.ms > todayUtc.ms);
    var daysToEnd = endD ? diffDaysUtc(endD, todayUtc) : null;
    var daysToStart = (startD && isUpcoming) ? diffDaysUtc(startD, todayUtc) : (startD ? 0 : null);
    var isExpired = Boolean((endD && endD.ms < todayUtc.ms) || job.status === "SÜRESİ DOLDU");

    var urgencyBucket = "normal";
    if (isUpcoming) urgencyBucket = "upcoming";
    else if (daysToEnd !== null && daysToEnd >= 0 && daysToEnd <= 3) urgencyBucket = "critical_3d";
    else if (daysToEnd !== null && daysToEnd >= 4 && daysToEnd <= 7) urgencyBucket = "week_7d";

    return {
      application_start_date: startD ? startD.iso : "",
      application_end_date: endD ? endD.iso : "",
      is_upcoming: isUpcoming,
      is_expired: isExpired,
      days_to_end: daysToEnd,
      days_to_start: daysToStart,
      urgency_bucket: urgencyBucket
    };
  }

  function parseOptionalFloat(val) {
    if (val === undefined || val === null || val === "" || val === 0 || val === "0") return null;
    var fv = Number(val);
    return (!isNaN(fv) && fv > 0) ? fv : null;
  }

  function parseOptionalNonNegFloat(val) {
    if (val === undefined || val === null || typeof val === "boolean") return null;
    var s = String(val).trim().replace(",", ".");
    if (!s) return null;
    var fv = Number(s);
    return (isFinite(fv) && fv >= 0 && fv < 1e9) ? fv : null;
  }

  function parseOptionalIntRange(val, minV, maxV) {
    if (val === undefined || val === null || typeof val === "boolean") return null;
    var s = String(val).trim().replace(",", ".");
    if (!s) return null;
    var fv = Number(s);
    if (!isFinite(fv)) return null;
    var iv = Math.round(fv);
    return (iv >= minV && iv <= maxV) ? iv : null;
  }

  function parseBirthDateIso(val) {
    if (val === undefined || val === null || val === "") return null;
    var s = String(val).trim();
    var m = /^((?:19|20)\d{2})-(\d{2})-(\d{2})/.exec(s);
    if (!m) return null;
    var y = parseInt(m[1], 10);
    var mo = parseInt(m[2], 10);
    var d = parseInt(m[3], 10);
    if (y < 1950 || y > 2012 || mo < 1 || mo > 12 || d < 1 || d > 31) return null;
    var dt = new Date(Date.UTC(y, mo - 1, d));
    if (dt.getUTCFullYear() !== y || dt.getUTCMonth() + 1 !== mo || dt.getUTCDate() !== d) return null;
    return m[1] + "-" + m[2] + "-" + m[3];
  }

  function computeExactAgeOnDate(birthDateIso, refIso) {
    var bd = parseIsoDateUtc(birthDateIso);
    var rd = parseIsoDateUtc(refIso);
    if (!bd || !rd) return null;
    var age = rd.y - bd.y - ((rd.m < bd.m || (rd.m === bd.m && rd.d < bd.d)) ? 1 : 0);
    return (age >= 15 && age <= 80) ? age : null;
  }

  function extractUserKpssYear(profile) {
    var rawD = String((profile && profile.kpss_exam_date) || "").trim();
    var m = /^(20\d{2})/.exec(rawD);
    if (m) {
      var yr = parseInt(m[1], 10);
      if (yr >= 2018 && yr <= 2030) return yr;
    }
    return parseOptionalIntRange(profile && profile.kpss_exam_year, 2018, 2030);
  }

  function normalizeCityName(raw) {
    var s = normalizeTr(raw);
    if (!s || s.indexOf("turkiye") !== -1 || s.indexOf("belirtil") !== -1) return null;
    var mapped = CITY_ALIASES[s] || s;
    return mapped || null;
  }

  function cityNameFromNorm(normStr) {
    for (var i = 0; i < TURKISH_CITIES_81.length; i++) {
      if (TURKISH_CITIES_81[i].norm === normStr) return TURKISH_CITIES_81[i].name;
    }
    return normStr ? (normStr.charAt(0).toUpperCase() + normStr.slice(1)) : "";
  }

  function evalPersonalConditions(opts) {
    var fails = [];
    var warns = [];
    var warnChecks = [];
    function addWarnLocal(gate, label, msg) {
      if (warns.indexOf(msg) === -1) {
        warns.push(msg);
        warnChecks.push([gate, label, msg]);
      }
    }

    var profile = opts.profile || {};
    var labelPrefix = opts.labelPrefix;
    var minBirth = opts.minBirthDate || null;
    var maxBirth = opts.maxBirthDate || null;
    var maxAge = opts.maxAge || null;
    var ageBasis = opts.ageBasis || null;
    var hMale = opts.heightMinMaleCm || null;
    var hFemale = opts.heightMinFemaleCm || null;
    var wTol = opts.weightToleranceKg || null;
    var minExp = (opts.minExperienceYears !== undefined && opts.minExperienceYears !== null) ? Number(opts.minExperienceYears) : null;
    var kpssYears = Array.isArray(opts.kpssYears) ? opts.kpssYears : [];
    var reqMilStrict = Boolean(opts.requiresMilitaryCompleted);
    var resCity = opts.residenceCity || null;
    var checkKpssYear = Boolean(opts.checkKpssYear);
    var userAge = (opts.userAge !== undefined) ? opts.userAge : null;
    var userGender = opts.userGender || "belirtilmedi";
    var refDateIso = opts.refDateIso || "";
    var examDateIso = opts.examDateIso || null;
    var rowGender = opts.rowGender || null;

    var userBirthIso = parseBirthDateIso(profile.birth_date);
    var userBirthYear = parseOptionalIntRange(profile.birth_year, 1950, 2012);
    if (userBirthIso && !userBirthYear) userBirthYear = parseInt(userBirthIso.slice(0, 4), 10);
    var userHeight = parseOptionalIntRange(profile.height_cm, 130, 230);
    var userWeight = parseOptionalNonNegFloat(profile.weight_kg);
    if (userWeight !== null && (userWeight < 30.0 || userWeight > 250.0)) userWeight = null;
    var userExp = parseOptionalNonNegFloat(profile.experience_years);
    if (userExp !== null && userExp > 50.0) userExp = null;
    var userKpssYear = extractUserKpssYear(profile);
    var userResCity = normalizeCityName(profile.residence_city);
    var userMil = normalizeTr(profile.military_status || "");

    // A. Doğum tarihi kesme noktası & yaş
    if (minBirth) {
      var minYr = parseInt(minBirth.slice(0, 4), 10);
      if (userBirthIso) {
        if (userBirthIso < minBirth) {
          fails.push(["age", labelPrefix + " " + minBirth + " ve sonrası doğum şartı arıyor (profiliniz: " + userBirthIso + ")"]);
        }
      } else if (userBirthYear !== null) {
        if (userBirthYear < minYr) {
          fails.push(["age", labelPrefix + " " + minBirth + " ve sonrası doğum şartı arıyor (doğum yılınız: " + userBirthYear + ")"]);
        } else if (userBirthYear === minYr && minBirth.slice(5) !== "01-01") {
          addWarnLocal("G6", "Doğum Tarihi Şartı", minBirth + " ve sonrası doğum şartı var; tam doğum tarihinizi profilinize ekleyin");
        }
      } else {
        addWarnLocal("G6", "Doğum Tarihi Şartı", minBirth + " ve sonrası doğum şartı var; profilinizde doğum tarihi girilmedi");
      }
    }

    if (maxBirth) {
      var maxYr = parseInt(maxBirth.slice(0, 4), 10);
      if (userBirthIso) {
        if (userBirthIso > maxBirth) {
          fails.push(["age", labelPrefix + " en geç " + maxBirth + " doğumlulara açıktır (profiliniz: " + userBirthIso + ")"]);
        }
      } else if (userBirthYear !== null) {
        if (userBirthYear > maxYr) {
          fails.push(["age", labelPrefix + " en geç " + maxBirth + " doğumlulara açıktır (doğum yılınız: " + userBirthYear + ")"]);
        } else if (userBirthYear === maxYr && maxBirth.slice(5) !== "12-31") {
          addWarnLocal("G6", "Doğum Tarihi Şartı", "En geç " + maxBirth + " doğum şartı var; tam doğum tarihinizi profilinize ekleyin");
        }
      }
    }

    if (maxAge) {
      var effAge = userAge;
      var basisRefIso = refDateIso;
      if (ageBasis === "jan1") basisRefIso = refDateIso.slice(0, 4) + "-01-01";
      else if (ageBasis === "exam_date" && examDateIso) basisRefIso = examDateIso;
      if (userBirthIso) {
        var exactA = computeExactAgeOnDate(userBirthIso, basisRefIso);
        if (exactA !== null) effAge = exactA;
      }
      if (effAge !== null) {
        if (effAge > maxAge) {
          fails.push(["age", labelPrefix + " için " + maxAge + " yaş sınırı aşılmış (yaşınız: " + effAge + ")"]);
        }
      } else {
        addWarnLocal("G6", "Yaş Şartı", maxAge + " yaş sınırı bulunuyor; profilinizde doğum tarihi/yılı girilmedi");
      }
    }

    // B. Boy / Kilo toleransı
    var reqH = null;
    var hDesc = "";
    if (userGender === "erkek" && hMale) {
      reqH = hMale;
      hDesc = "erkeklerde en az " + reqH + " cm";
    } else if (userGender === "kadin" && hFemale) {
      reqH = hFemale;
      hDesc = "kadınlarda en az " + reqH + " cm";
    } else if (rowGender === "erkek" && hMale) {
      reqH = hMale;
      hDesc = "en az " + reqH + " cm";
    } else if (rowGender === "kadin" && hFemale) {
      reqH = hFemale;
      hDesc = "en az " + reqH + " cm";
    } else if (hMale || hFemale) {
      var pH = [];
      if (hMale) pH.push("E≥" + hMale + " cm");
      if (hFemale) pH.push("K≥" + hFemale + " cm");
      hDesc = pH.join(" / ");
    }

    if (reqH || hMale || hFemale) {
      if (reqH && userHeight !== null) {
        if (userHeight < reqH) {
          fails.push(["height_weight", labelPrefix + " için boy şartı sağlanmıyor (" + hDesc + ", profiliniz: " + userHeight + " cm)"]);
        }
      } else if (userHeight === null) {
        addWarnLocal("G6", "Boy & Kilo Şartı", "Boy şartı (" + hDesc + ") bulunuyor; profilinizde boy bilgisi girilmedi");
      } else if (!reqH) {
        addWarnLocal("G6", "Boy & Kilo Şartı", "Boy şartı (" + hDesc + ") cinsiyete bağlıdır; profilinizde cinsiyet belirtilmedi");
      }
    }

    if (wTol) {
      if (userHeight !== null && userWeight !== null) {
        var ideal = userHeight - 100;
        var diff = Math.abs(userWeight - ideal);
        if (diff > wTol) {
          var wDisp = (userWeight === Math.floor(userWeight)) ? Math.floor(userWeight) : Math.round(userWeight * 10) / 10;
          fails.push(["height_weight", labelPrefix + " boy-kilo şartı (±" + wTol + " kg) aşılmış (" + userHeight + " cm için ideal " + ideal + " kg, sizin: " + wDisp + " kg)"]);
        }
      } else if (userHeight !== null || userWeight !== null || hMale || hFemale) {
        addWarnLocal("G6", "Boy & Kilo Şartı", "Kilo toleransı (±" + wTol + " kg) bulunuyor; profilinize boy/kilo ekleyin");
      }
    }

    // C. Mesleki tecrübe yılı
    if (minExp !== null && minExp > 0) {
      var expLbl = (minExp === Math.floor(minExp)) ? Math.floor(minExp) : minExp;
      if (userExp !== null) {
        if (userExp < minExp) {
          var uExpLbl = (userExp === Math.floor(userExp)) ? Math.floor(userExp) : userExp;
          fails.push(["experience", labelPrefix + " en az " + expLbl + " yıl mesleki tecrübe istiyor (profiliniz: " + uExpLbl + " yıl)"]);
        }
      } else {
        addWarnLocal("G8", "Mesleki Tecrübe", "En az " + expLbl + " yıl mesleki tecrübe şartı var; profilinizde deneyim yılı girilmedi");
      }
    }

    // D. KPSS sınav yılı
    if (checkKpssYear && kpssYears.length) {
      var yrsTxt = kpssYears.join("/");
      if (userKpssYear !== null) {
        if (kpssYears.indexOf(userKpssYear) === -1) {
          fails.push(["kpss_year", labelPrefix + " " + yrsTxt + " KPSS puanı istiyor (profilinizdeki KPSS yılı: " + userKpssYear + ")"]);
        }
      } else {
        addWarnLocal("G5", "KPSS Sınav Yılı", "İlan " + yrsTxt + " KPSS sınav yılı istiyor; KPSS sınav tarihinizi profilinize ekleyin");
      }
    }

    // E. Sıkı askerlik şartı
    if (reqMilStrict && userGender === "erkek") {
      if (userMil === "tecilli") {
        fails.push(["military", labelPrefix + " fiilen askerlik tamamlamış veya muaf olma şartı arıyor (profiliniz: tecilli)"]);
      } else if (!userMil) {
        addWarnLocal("G6", "Askerlik Şartı", "İlanda terhis veya muaf şartı var; askerlik durumunuzu profilinizde teyit edin");
      }
    }

    // F. İl sınırlı ADNKS ikamet şartı
    if (resCity) {
      var normTarget = normalizeCityName(resCity) || normalizeTr(resCity);
      var cityDisp = cityNameFromNorm(normTarget);
      if (userResCity) {
        if (userResCity !== normTarget) {
          var uCityDisp = cityNameFromNorm(userResCity);
          fails.push(["residence", labelPrefix + " " + cityDisp + " ilinde ikamet şartı arıyor (profiliniz: " + uCityDisp + ")"]);
        }
      } else {
        addWarnLocal("G2", "İkamet Şartı", cityDisp + " il sınırları içinde ikamet şartı var; ikamet ilinizi profilinize ekleyin");
      }
    }

    return { fails: fails, warns: warns, warnChecks: warnChecks };
  }

  function cleanDeptPhrase(raw) {
    var s = normalizeTr(raw);
    if (!s) return "";
    for (var i = 0; i < 2; i++) {
      var nxt = s.replace(/\s+(?:bolumu|bolumleri|programi|programlari|fakultesi|fakulteleri|mezunu|mezunlari|myo|onlisans|on lisans|lisans|alani)$/, "").trim();
      if (nxt === s) break;
      s = nxt;
    }
    return s.replace(/\s+/g, " ").trim();
  }

  function parseUserDeptPhrases(departmentText) {
    var raw = String(departmentText || "").trim();
    if (!raw) return [];
    var out = [];
    raw.split(/[,;/|]+/).forEach(function (part) {
      var cleaned = cleanDeptPhrase(part);
      if (cleaned.length >= 3 && out.indexOf(cleaned) === -1) out.push(cleaned);
      var noParen = cleanDeptPhrase(part.replace(/\([^)]*\)/g, " "));
      if (noParen.length >= 3 && out.indexOf(noParen) === -1) out.push(noParen);
    });
    return out;
  }

  function guideWeeks(code, codeById, actionGuides) {
    var g = actionGuides && actionGuides[code];
    if (g && typeof g === "object" && g.weeks) return parseInt(g.weeks, 10);
    var info = (codeById && codeById[code]) || {};
    if (info.acquire_time_weeks) return parseInt(info.acquire_time_weeks, 10);
    return String(code).indexOf("71") === 0 ? 12 : 4;
  }

  function matchRowDepartment(row, effEdu, userDeptCodes, userDeptPhrases, codesList, reqV2DeptForEdu) {
    var rowAny = Boolean(row.accepts_any_department);
    var rowCodes = (row.osym_codes || []).map(function (c) { return String(c || "").trim(); }).filter(Boolean);
    var rowDepts = (row.departments || []).map(function (d) { return String(d || "").trim(); }).filter(Boolean);
    var genericCode = GENERIC_EDU_CODE[effEdu] || null;
    var specificRowCodes = rowCodes.filter(function (c) { return c !== "2001" && c !== "3001" && c !== "4001"; });
    var hasWildcardCode = Boolean(genericCode && rowCodes.indexOf(genericCode) !== -1);
    var hasWildcardPhrase = rowDepts.some(function (d) {
      var dn = normalizeTr(d);
      return hasAny(dn, ["herhangi bir", "tum onlisans", "tum lisans", "tum ortaogretim"]);
    });

    if (rowAny || hasWildcardPhrase || (hasWildcardCode && !rowDepts.length)) {
      return {
        matched: true,
        specific: false,
        matched_codes: [],
        detail: "Genel mezuniyet (" + (genericCode || effEdu) + ") kapsamında açık"
      };
    }

    if (!specificRowCodes.length && !rowDepts.length) {
      var fallbackSpec = (reqV2DeptForEdu || []).filter(function (c) { return c !== "2001" && c !== "3001" && c !== "4001"; });
      if (fallbackSpec.length) {
        specificRowCodes = fallbackSpec;
      } else {
        var unvanNorm = normalizeTr(row.unvan || "");
        var genericTitles = [
          "memur", "buro personeli", "destek personeli", "temizlik",
          "hizmetli", "sofor", "koruma ve guvenlik", "zabita", "itfaiye"
        ];
        if (hasAny(unvanNorm, genericTitles)) {
          return {
            matched: true,
            specific: false,
            matched_codes: [],
            detail: "Genel unvan kapsamında açık (kılavuzdan bölüm şartı teyit edilmelidir)"
          };
        }
        return {
          matched: false,
          specific: false,
          matched_codes: [],
          detail: "Bu kadronun bölüm şartı PDF tablosunda açık listelenmemiş (ilan kılavuzunu kontrol edin)"
        };
      }
    }

    var userSpecificCodes = new Set();
    userDeptCodes.forEach(function (c) {
      if (c !== "2001" && c !== "3001" && c !== "4001") userSpecificCodes.add(c);
    });

    // 1. ÖSYM kodu kesişimi
    if (specificRowCodes.length) {
      var common = specificRowCodes.filter(function (c) { return userSpecificCodes.has(c); });
      if (common.length) {
        return {
          matched: true,
          specific: true,
          matched_codes: common,
          detail: "Bölümünüz " + common.join(",") + " nitelik koduyla birebir uyuşuyor"
        };
      }
    }

    // 2. Dikkatli normalize bölüm adı eşleşmesi
    if (rowDepts.length && (userDeptPhrases.length || userSpecificCodes.size > 0)) {
      for (var ri = 0; ri < rowDepts.length; ri++) {
        var rdRaw = rowDepts[ri];
        var rdFullNorm = normalizeTr(rdRaw);
        if (!rdFullNorm || rdFullNorm.indexOf("belirtilen") !== -1) continue;

        var rdCodes = new Set(
          mapTextToOsymCodes(rdRaw, effEdu, "mezuniyet", codesList).filter(function (c) {
            return c !== "2001" && c !== "3001" && c !== "4001";
          })
        );

        if (rdCodes.size > 0 && userSpecificCodes.size > 0) {
          var inter = Array.from(rdCodes).filter(function (c) { return userSpecificCodes.has(c); }).sort(cmpStr);
          if (inter.length) {
            return {
              matched: true,
              specific: true,
              matched_codes: inter,
              detail: "Bölümünüz " + rdRaw + " (" + inter.join(",") + ") şartıyla uyuşuyor"
            };
          }
          // Ayrık ÖSYM kodları varsa metin alt-dizisi eşleşmesine ASLA izin verme
          continue;
        }

        var rdVariants = [];
        var v1 = cleanDeptPhrase(rdRaw);
        if (v1.length >= 3) rdVariants.push(v1);
        var v2 = cleanDeptPhrase(rdRaw.replace(/\([^)]*\)/g, " "));
        if (v2.length >= 3 && rdVariants.indexOf(v2) === -1) rdVariants.push(v2);

        for (var ui = 0; ui < userDeptPhrases.length; ui++) {
          var up = userDeptPhrases[ui];
          for (var vi = 0; vi < rdVariants.length; vi++) {
            var rdv = rdVariants[vi];
            if (up === rdv) {
              return {
                matched: true,
                specific: true,
                matched_codes: [],
                detail: "Bölümünüz '" + rdRaw + "' şartıyla birebir uyuşuyor"
              };
            }
            var shorter = up.length <= rdv.length ? up : rdv;
            var longer = up.length <= rdv.length ? rdv : up;
            if (
              shorter.length >= 6 &&
              shorter.indexOf(" ") !== -1 &&
              !GENERIC_DEPT_STOPWORDS.has(shorter) &&
              new RegExp("(?:^|[^a-z0-9])" + escapeRegex(shorter) + "(?:$|[^a-z0-9])").test(longer)
            ) {
              return {
                matched: true,
                specific: true,
                matched_codes: [],
                detail: "Bölümünüz '" + rdRaw + "' şartıyla uyuşuyor"
              };
            }
          }
        }
      }
    }

    var reqLbl = rowDepts.length
      ? (rowDepts.slice(0, 7).join(", ") + (rowDepts.length > 7 ? " vb." : ""))
      : specificRowCodes.slice(0, 6).join(", ");
    return {
      matched: false,
      specific: false,
      matched_codes: [],
      detail: "Bölüm şartı uyuşmuyor (aranan: " + reqLbl + ")"
    };
  }

  function computeScoreAndBand(p) {
    var w = SCORING_WEIGHTS_V2;
    var basePts = p.isKuraMode ? w.base_kura : w.base_kpss;
    var deptPts = p.specificDeptMatched ? w.dept_specific_bonus : w.dept_generic_bonus;

    var kpssPts = 0;
    if (p.track === "OZEL_SINAV") {
      kpssPts = 8;
    } else if (p.isKuraMode) {
      kpssPts = w.kura_bonus;
    } else if (p.scoreDelta !== null) {
      if (p.isActiveJob) {
        kpssPts = Math.min(28, jsRound(10.0 + p.scoreDelta * 1.2));
      } else {
        if (p.scoreDelta >= 0) kpssPts = Math.min(28, jsRound(10.0 + p.scoreDelta * 1.5));
        else if (p.scoreDelta >= -1.5) kpssPts = 2;
        else kpssPts = -6;
      }
    } else if (p.userScore !== null) {
      kpssPts = Math.max(-8, Math.min(26, jsRound((p.userScore - 60.0) * 0.9)));
    }

    var cityPts = p.cityMatched ? w.city_exact_bonus : (p.isNationwide ? w.city_nationwide_bonus : 0);
    var certPts = (p.hasCerts && p.gapCount === 0) ? w.cert_ready_bonus : (!p.hasCerts ? w.cert_none_bonus : 0);
    var quotaVal = Number(p.quotaVal || 0);
    var quotaPts = quotaVal >= 50 ? w.quota_high_bonus : (quotaVal >= 10 ? w.quota_mid_bonus : 0);
    var interviewAdj = (p.isActiveJob && p.hasInterview && (p.track === "KPSS_B_4B" || p.track === "KPSS_B_MERKEZI")) ? w.interview_friction : 0;
    var confAdj = (p.isActiveJob && p.confidence === "medium") ? w.medium_confidence_penalty : 0;

    var rawScore = basePts + deptPts + kpssPts + cityPts + certPts + quotaPts + interviewAdj + confAdj;
    var trackCap = w.max_eligible_score;
    if (p.track === "OZEL_SINAV") trackCap = w.special_exam_score_cap;
    else if (p.track === "KPSS_A_KARIYER") trackCap = w.kpss_a_score_cap;
    else if (p.track === "BILISIM_375") trackCap = w.bilisim_375_score_cap;
    else if (p.isPilot) trackCap = 60;

    var potentialScore = Math.max(w.min_eligible_score, Math.min(trackCap, rawScore));

    var scoreBreakdown = {
      base: basePts,
      dept_bonus: deptPts,
      kpss_bonus: kpssPts,
      city_bonus: cityPts,
      cert_bonus: certPts,
      quota_bonus: quotaPts,
      interview_adj: interviewAdj,
      confidence_adj: confAdj,
      track_cap: trackCap < w.max_eligible_score ? trackCap : null
    };

    var band, prob;
    if (p.isKuraMode) {
      band = "Kura / Şans Bazlı";
      prob = "Kura / Şans";
    } else if (p.track === "OZEL_SINAV") {
      band = "Özel Yarışma Sınavı";
      prob = "Özel Sınav";
    } else if (p.track === "KPSS_A_KARIYER") {
      band = "KPSS A / Özel Sınav";
      prob = "KPSS A";
    } else if (potentialScore >= w.high_band_threshold) {
      band = "Yüksek Uyum";
      prob = "Yüksek";
    } else if (potentialScore >= w.medium_band_threshold) {
      band = "Orta Uyum";
      prob = "Orta";
    } else {
      band = "Düşük Uyum";
      prob = "Düşük";
    }

    return {
      potential_score: potentialScore,
      score_breakdown: scoreBreakdown,
      band: band,
      probability: prob
    };
  }

  function evaluatePositionRows(ctx) {
    var reqV2 = ctx.reqV2;
    var positions = ctx.positions;
    var track = reqV2.track || "KPSS_B_MERKEZI";
    var confidence = reqV2.confidence || "high";
    var eduAllowed = reqV2.education_allowed || ["ortaogretim", "onlisans", "lisans"];
    var deptByEdu = reqV2.dept_by_edu || {};
    var ydsReq = reqV2.yds || { required: false, min_level: null, min_score: null };
    var ageRule = reqV2.age_rule || { max_age: null, min_age: null };
    var reqGender = reqV2.gender || null;
    var is4b = Boolean(reqV2.is_4b);
    var isNationwide = Boolean(reqV2.is_nationwide);
    var pdfVerified = (reqV2.pdf_verified === undefined || reqV2.pdf_verified === null) ? true : Boolean(reqV2.pdf_verified);
    var pdfSummary = String(reqV2.pdf_summary || "");

    var employmentRegime = reqV2.employment_regime || resolveEmploymentRegime(track, is4b, "");
    var applicationChannel = reqV2.application_channel || (track === "ISKUR_4D_KURA" ? "iskur" : (track === "OZEL_SINAV" ? "osym_ais" : "kurum_web"));
    var specialConditions = Array.isArray(reqV2.special_conditions) ? reqV2.special_conditions.slice() : [];
    var marketRoleKey = (reqV2.market_role_key !== undefined) ? reqV2.market_role_key : null;

    var has6225Exemption = Boolean(ctx.profile.has_6225_transcript_exemption) ||
      Array.from(ctx.userDepts).some(function (c) { return CERT_6225_EXEMPT_SET.has(c); });

    var karmaBSts = new Set();
    var anyRowHasMaxAge = false;
    var anyRowHasYds = false;
    positions.forEach(function (r) {
      var rel = normalizeTr(r.education_level || "");
      var rst = String(r.score_type || "").toUpperCase().trim();
      if ((rel === "karma" || rel === "any" || rel === "") && (rst === "P3" || rst === "P93" || rst === "P94")) {
        karmaBSts.add(rst);
      }
      if (parseOptionalFloat(r.max_age) !== null) anyRowHasMaxAge = true;
      if (parseOptionalFloat(r.yds_min_score) !== null) anyRowHasYds = true;
    });
    var hasMultiKarmaSts = karmaBSts.size >= 2;

    var allPositions = [];
    var matchedPositions = [];
    var nearMissPositions = [];
    var rejectedPositions = [];
    var evalPairs = [];

    positions.forEach(function (row, idx) {
      var sira = (row.sira !== undefined && row.sira !== null) ? row.sira : (idx + 1);
      var unvan = String(row.unvan || "");
      var adet = parseInt(row.adet || 0, 10) || 0;
      var rowEduRaw = String(row.education_level || "");
      var rowEdu = normalizeTr(rowEduRaw);
      var rowSt = String(row.score_type || "").toUpperCase().trim();
      var rowMinKpss = parseOptionalFloat(row.min_kpss);
      var rowCertsRaw = (row.cert_codes || []).map(function (c) { return String(c || "").trim(); }).filter(Boolean);
      var rowCertsEff = rowCertsRaw.slice();
      if (rowCertsEff.indexOf("6218") !== -1 && rowCertsEff.indexOf("6217") !== -1) {
        rowCertsEff = rowCertsEff.filter(function (c) { return c !== "6217"; });
      }
      if ((rowCertsEff.indexOf("6551") !== -1 || rowCertsEff.indexOf("6552") !== -1) && rowCertsEff.indexOf("6519") !== -1) {
        rowCertsEff = rowCertsEff.filter(function (c) { return c !== "6519"; });
      }

      var rowYdsMin = parseOptionalFloat(row.yds_min_score);
      if (rowYdsMin === null && positions.length === 1 && ydsReq.required && !anyRowHasYds) {
        rowYdsMin = parseOptionalFloat(ydsReq.min_score);
      }

      var rowMaxAgeF = parseOptionalFloat(row.max_age);
      var rowMaxAge = rowMaxAgeF !== null
        ? Math.trunc(rowMaxAgeF)
        : ((positions.length === 1 && ageRule.max_age && !anyRowHasMaxAge) ? parseInt(ageRule.max_age, 10) : null);

      var rowGenderRaw = normalizeTr(row.gender || "");
      var rowGender = (rowGenderRaw === "erkek" || rowGenderRaw === "kadin")
        ? rowGenderRaw
        : ((reqGender === "erkek" || reqGender === "kadin") ? reqGender : null);

      var rowMissingCerts = [];
      var used6225Exemption = false;
      rowCertsEff.forEach(function (cc) {
        if (ctx.userCerts.has(cc)) return;
        if (cc === "6225" && has6225Exemption) {
          used6225Exemption = true;
          return;
        }
        if (rowMissingCerts.indexOf(cc) === -1) rowMissingCerts.push(cc);
      });

      var rowMinBd = parseBirthDateIso(row.min_birth_date);
      var rowMaxBd = parseBirthDateIso(row.max_birth_date);
      var rowAgeBasis = String(row.age_basis || "").trim() || null;
      var rowHMale = parseOptionalIntRange(row.height_min_male_cm, 150, 210);
      var rowHFemale = parseOptionalIntRange(row.height_min_female_cm, 140, 200);
      var rowWTol = parseOptionalIntRange(row.weight_tolerance_kg, 5, 25);
      var rowMinExp = parseOptionalNonNegFloat(row.min_experience_years);
      if (rowMinExp !== null && (rowMinExp < 1.0 || rowMinExp > 20.0)) rowMinExp = null;
      var rowKpssYearsSet = new Set();
      (Array.isArray(row.kpss_years) ? row.kpss_years : []).forEach(function (y) {
        if (typeof y === "number" && isFinite(y)) {
          var yi = Math.trunc(y);
          if (yi >= 2022 && yi <= 2027) rowKpssYearsSet.add(yi);
        }
      });
      var rowKpssYears = Array.from(rowKpssYearsSet).sort(function (a, b) { return a - b; });
      var rowMilStrict = Boolean(row.requires_military_completed);
      var rowResCity = row.residence_city ? normalizeCityName(row.residence_city) : null;
      var rowShiftW = Boolean(row.shift_work);
      var rowMinExpOut = (rowMinExp !== null && rowMinExp === Math.floor(rowMinExp)) ? Math.floor(rowMinExp) : rowMinExp;
      var rowKpssTypes = (Array.isArray(row.kpss_score_types) ? row.kpss_score_types : [])
        .map(function (x) { return String(x || "").toUpperCase().trim(); })
        .filter(Boolean);

      if (ctx.jobHardFailed) {
        var pubJobFail = {
          sira: sira,
          unvan: unvan,
          adet: adet,
          education_level: rowEduRaw,
          accepts_any_department: Boolean(row.accepts_any_department),
          departments: (row.departments || []).slice(),
          osym_codes: (row.osym_codes || []).slice(),
          matched_codes: [],
          score_type: row.score_type !== undefined ? row.score_type : null,
          kpss_score_types: rowKpssTypes,
          min_kpss: row.min_kpss !== undefined ? row.min_kpss : null,
          cert_codes: (row.cert_codes || []).slice(),
          cert_notes: (row.cert_notes || []).slice(),
          yds_min_score: row.yds_min_score !== undefined ? row.yds_min_score : null,
          max_age: row.max_age !== undefined ? row.max_age : null,
          min_birth_date: rowMinBd,
          max_birth_date: rowMaxBd,
          age_basis: rowAgeBasis,
          height_min_male_cm: rowHMale,
          height_min_female_cm: rowHFemale,
          weight_tolerance_kg: rowWTol,
          min_experience_years: rowMinExpOut,
          kpss_years: rowKpssYears,
          requires_military_completed: rowMilStrict,
          residence_city: rowResCity,
          shift_work: rowShiftW,
          gender: row.gender !== undefined ? row.gender : null,
          special_notes: (row.special_notes || []).slice(),
          row_status: "eliminated",
          blocker_category: ctx.baseBlockerCat,
          missing_certs: rowMissingCerts,
          row_warnings: [],
          reason: ctx.baseBlockers.length ? ctx.baseBlockers[0] : "İlan genel şartları sağlanmıyor"
        };
        allPositions.push(pubJobFail);
        rejectedPositions.push(pubJobFail);
        return;
      }

      var hardFails = [];

      // 1. Öğrenim düzeyi
      var eduOk = false;
      if (rowEdu === "ilkogretim" || rowEdu === "ortaogretim" || rowEdu === "onlisans" || rowEdu === "lisans") {
        eduOk = ctx.effEdu === rowEdu;
        if (!eduOk && track === "ISKUR_4D_KURA") {
          if (rowEdu === "ilkogretim" || (rowEdu === "ortaogretim" && (ctx.effEdu === "onlisans" || ctx.effEdu === "lisans"))) {
            eduOk = true;
          }
        }
      } else if (rowEdu === "yukseklisans") {
        eduOk = (ctx.effEdu === "lisans") && (["yl", "yuksek lisans", "yuksek_lisans", "doktora", "docent", "profesor"].indexOf(ctx.acadLevel) !== -1);
      } else if (rowEdu === "doktora") {
        eduOk = (ctx.effEdu === "lisans") && (["doktora", "docent", "profesor"].indexOf(ctx.acadLevel) !== -1);
      } else {
        if (SCORE_TYPE_TO_EDU[rowSt]) {
          eduOk = ctx.effEdu === SCORE_TYPE_TO_EDU[rowSt];
        } else {
          var genC = GENERIC_EDU_CODE[ctx.effEdu] || null;
          var rowCodeSet = new Set((row.osym_codes || []).map(function (c) { return String(c || "").trim(); }));
          if (eduAllowed.indexOf(ctx.effEdu) !== -1) eduOk = true;
          else if (genC && rowCodeSet.has(genC)) eduOk = true;
          else if (ctx.effEdu === "ilkogretim" && track === "ISKUR_4D_KURA") eduOk = true;
        }
      }

      if (!eduOk) {
        var reqEduLbl = ((rowEdu === "karma" || rowEdu === "any" || rowEdu === "") && SCORE_TYPE_TO_EDU[rowSt])
          ? ((EDU_LABELS[SCORE_TYPE_TO_EDU[rowSt]] || rowSt) + " (" + rowSt + ")")
          : (EDU_LABELS[rowEdu] || rowEduRaw || "Belirtilmemiş");
        var usrEduLbl = EDU_LABELS[ctx.effEdu] || ctx.effEdu;
        hardFails.push(["education", "Sıra " + sira + " (" + unvan + ") öğrenim düzeyi uyumsuz (gerekli: " + reqEduLbl + ", sizin: " + usrEduLbl + ")"]);
      }

      // 2. Bölüm eşleşmesi
      var deptRes = matchRowDepartment(row, ctx.effEdu, ctx.userDepts, ctx.userDeptPhrases, ctx.codesList, deptByEdu[ctx.effEdu] || []);
      if (eduOk && !deptRes.matched) {
        var reqEduLbl2 = EDU_LABELS[rowEdu] || rowEduRaw || ctx.effEdu;
        hardFails.push(["department", "Sıra " + sira + " (" + unvan + " — " + reqEduLbl2 + "): " + deptRes.detail]);
      }

      // 3. KPSS / EKPSS / KPSS-A puanı & puan türü
      var rowIsKpssFree = (track === "ISKUR_4D_KURA") || (rowSt === "KPSS_SIZ" || rowSt === "ALES" || rowSt === "ALES_YOK" || rowSt === "TUS_DUS");
      var rowIsOzelNoKpss = (track === "OZEL_SINAV") || (rowSt === "OZEL" && rowMinKpss === null);
      var rowScoreDelta = null;
      var isKpssARow = false;
      var kpssANum = null;
      if (!rowIsKpssFree && !rowIsOzelNoKpss) {
        var isEkpssRow = (track === "EKPSS") || (rowSt === "EKPSS");
        isKpssARow = (track === "KPSS_A_KARIYER") || (rowSt === "KPSS_A");
        var ekpssSt = isEkpssRow ? computeEkpssStatus(ctx.profile, ctx.kpssStatus.ref_date) : null;
        kpssANum = isKpssARow ? getKpssAScore(ctx.profile) : null;

        if (ekpssSt !== null) {
          var uScoreE = ekpssSt.user_score;
          if (ekpssSt.code === "EXPIRED") {
            hardFails.push(["kpss_expired", "EKPSS puanınızın 4 yıllık geçerlilik süresi dolmuştur"]);
          } else if (rowMinKpss !== null) {
            rowScoreDelta = round2(uScoreE - rowMinKpss);
            if (uScoreE < rowMinKpss) {
              hardFails.push(["kpss_score", "Sıra " + sira + " (" + unvan + ") için EKPSS puanınız (" + uScoreE.toFixed(2) + ") taban (" + rowMinKpss.toFixed(0) + ") altında"]);
            }
          }
        } else if (isKpssARow && kpssANum !== null) {
          var uScoreA = kpssANum;
          if (ctx.kpssStatus.code === "EXPIRED") {
            hardFails.push(["kpss_expired", "KPSS puanınızın 2 yıllık geçerlilik süresi dolmuştur"]);
          } else if (rowMinKpss !== null) {
            rowScoreDelta = round2(uScoreA - rowMinKpss);
            if (uScoreA < rowMinKpss) {
              hardFails.push(["kpss_score", "Sıra " + sira + " (" + unvan + ") için KPSS A alan puanınız (" + uScoreA.toFixed(2) + ") barajın (" + rowMinKpss.toFixed(0) + ") altında"]);
            }
          }
        } else {
          var uScore = ctx.kpssStatus.user_score;
          var kCode = ctx.kpssStatus.code;
          if (kCode === "EXPIRED") {
            hardFails.push(["kpss_expired", "KPSS puanınızın 2 yıllık geçerlilik süresi dolmuştur"]);
          } else if (kCode === "MISSING" || uScore === null) {
            var stLbl = (["P3", "P93", "P94", "KPSS_A", "EKPSS"].indexOf(rowSt) !== -1) ? rowSt : (EDU_TO_SCORE_TYPE[ctx.effEdu] || "P3");
            hardFails.push(["kpss_score", "Sıra " + sira + " (" + unvan + ") için geçerli " + stLbl + " KPSS puanı girilmemiş"]);
          } else if ((rowSt === "P3" || rowSt === "P93" || rowSt === "P94") && rowSt !== ctx.kpssStatus.score_type) {
            hardFails.push(["kpss_score", "Sıra " + sira + " (" + unvan + ") " + rowSt + " puanı istiyor; profiliniz " + ctx.kpssStatus.score_type]);
          } else if (rowMinKpss !== null) {
            rowScoreDelta = round2(uScore - rowMinKpss);
            if (uScore < rowMinKpss) {
              hardFails.push(["kpss_score", "Sıra " + sira + " (" + unvan + ") için KPSS puanınız (" + uScore.toFixed(2) + ") yasal barajın (" + rowMinKpss.toFixed(0) + ") altında"]);
            }
          }
        }
      }

      // 4. v4.2 Kişisel Şartlar
      var refDateIso = todayTsiUtc(ctx.kpssStatus.ref_date).iso;
      var checkKy = !rowIsKpssFree && !rowIsOzelNoKpss && track !== "EKPSS" && rowSt !== "EKPSS";
      var pcRes = evalPersonalConditions({
        labelPrefix: "Sıra " + sira + " (" + unvan + ")",
        minBirthDate: rowMinBd,
        maxBirthDate: rowMaxBd,
        maxAge: rowMaxAge,
        ageBasis: rowAgeBasis,
        heightMinMaleCm: rowHMale,
        heightMinFemaleCm: rowHFemale,
        weightToleranceKg: rowWTol,
        minExperienceYears: rowMinExp,
        kpssYears: rowKpssYears,
        requiresMilitaryCompleted: rowMilStrict,
        residenceCity: rowResCity,
        checkKpssYear: checkKy,
        profile: ctx.profile,
        userAge: ctx.userAge,
        userGender: ctx.userGender,
        refDateIso: refDateIso,
        examDateIso: ctx.jobExamDateIso || null,
        rowGender: rowGender
      });
      pcRes.fails.forEach(function (f) { hardFails.push(f); });
      var rowWarnings = pcRes.warns.slice();

      var kLbl = rowKpssTypes.length ? rowKpssTypes.slice(0, 6).join("/") : "KPSS A";
      if (isKpssARow) {
        if (kpssANum === null) {
          var wKpssA = "İlan KPSS A (" + kLbl + ") puan türü + kurum sınavı ister; profilinizde P3 ön referans alındı — kendi " + kLbl + " puanınızı teyit edin.";
          if (rowWarnings.indexOf(wKpssA) === -1) rowWarnings.push(wKpssA);
        } else if (rowKpssTypes.length) {
          var wKpssA2 = "KPSS A alan puanınız barajı geçiyor; geçerli puan türünün " + kLbl + " olduğunu ÖSYM belgenizden teyit edin.";
          if (rowWarnings.indexOf(wKpssA2) === -1) rowWarnings.push(wKpssA2);
        }
      } else if (rowIsOzelNoKpss && track !== "ISKUR_4D_KURA") {
        var wOzel = "İlan özel kurum/yarışma sınavı şartı içerir; puan ve sınav koşullarını resmî kılavuzdan doğrulayın.";
        if (rowWarnings.indexOf(wOzel) === -1) rowWarnings.push(wOzel);
      }

      var rowGenderWarn = null;
      if (rowGender === "erkek" || rowGender === "kadin") {
        var gLbl = rowGender === "erkek" ? "Erkek" : "Kadın";
        if ((ctx.userGender === "erkek" || ctx.userGender === "kadin") && ctx.userGender !== rowGender) {
          hardFails.push(["gender", "Sıra " + sira + " (" + unvan + ") yalnızca " + gLbl + " adaylara açıktır"]);
        } else if (ctx.userGender !== "erkek" && ctx.userGender !== "kadin") {
          rowGenderWarn = "Sıra " + sira + " kadrosunda " + gLbl + " şartı bulunuyor; profilinizde cinsiyet belirtilmedi";
          if (rowWarnings.indexOf(rowGenderWarn) === -1) rowWarnings.push(rowGenderWarn);
        }
      }

      // 5. YDS kontrolü
      var rowMissingDil = null;
      if (rowYdsMin !== null && rowYdsMin > 0) {
        var reqYdsLvl = ydsScoreToLevel(rowYdsMin) || "E";
        if (ctx.userYdsNum !== null && ctx.userYdsNum >= rowYdsMin) {
          // ok
        } else if (ctx.userYdsNum !== null && (rowYdsMin - ctx.userYdsNum) > 10.0) {
          hardFails.push(["yds", "Sıra " + sira + " (" + unvan + ") için YDS puanınız (" + ctx.userYdsNum.toFixed(0) + ") barajın (" + rowYdsMin.toFixed(0) + ") 10+ puan altında"]);
        } else {
          rowMissingDil = reqYdsLvl;
        }
      }

      var rowGapCount = rowMissingCerts.length + (rowMissingDil ? 1 : 0);
      var rowStatus, rowBlockerCat, rowReason;
      if (hardFails.length) {
        rowStatus = "eliminated";
        rowBlockerCat = hardFails[0][0];
        rowReason = hardFails[0][1];
      } else if (rowGapCount === 0) {
        rowStatus = "eligible";
        rowBlockerCat = null;
        rowReason = "Sıra " + sira + " (" + unvan + ") — tüm kadro şartları karşılanıyor";
      } else if (rowGapCount >= 1 && rowGapCount <= 2) {
        rowStatus = "near_miss";
        rowBlockerCat = rowMissingCerts.length ? "certs" : "yds";
        var gp = [];
        if (rowMissingCerts.length) gp.push("Eksik belge: " + rowMissingCerts.join(", "));
        if (rowMissingDil) gp.push("Eksik dil: YDS " + rowMissingDil + " düzeyi");
        rowReason = "Sıra " + sira + " (" + unvan + ") — " + gp.join(" / ");
      } else {
        rowStatus = "eliminated";
        rowBlockerCat = rowMissingCerts.length ? "certs" : "yds";
        rowReason = "Sıra " + sira + " (" + unvan + ") — 3+ eksik belge/dil şartı (" + rowMissingCerts.join(", ") + ")";
      }

      var pubRow = {
        sira: sira,
        unvan: unvan,
        adet: adet,
        education_level: rowEduRaw,
        accepts_any_department: Boolean(row.accepts_any_department),
        departments: (row.departments || []).slice(),
        osym_codes: (row.osym_codes || []).slice(),
        matched_codes: (deptRes.matched_codes || []).slice(),
        score_type: row.score_type !== undefined ? row.score_type : null,
        kpss_score_types: rowKpssTypes,
        min_kpss: row.min_kpss !== undefined ? row.min_kpss : null,
        cert_codes: (row.cert_codes || []).slice(),
        cert_notes: (row.cert_notes || []).slice(),
        yds_min_score: row.yds_min_score !== undefined ? row.yds_min_score : null,
        max_age: row.max_age !== undefined ? row.max_age : null,
        min_birth_date: rowMinBd,
        max_birth_date: rowMaxBd,
        age_basis: rowAgeBasis,
        height_min_male_cm: rowHMale,
        height_min_female_cm: rowHFemale,
        weight_tolerance_kg: rowWTol,
        min_experience_years: rowMinExpOut,
        kpss_years: rowKpssYears,
        requires_military_completed: rowMilStrict,
        residence_city: rowResCity,
        shift_work: rowShiftW,
        gender: row.gender !== undefined ? row.gender : null,
        special_notes: (row.special_notes || []).slice(),
        row_status: rowStatus,
        blocker_category: rowBlockerCat,
        missing_certs: rowMissingCerts,
        row_warnings: rowWarnings,
        reason: rowReason
      };
      var metaRow = {
        edu_ok: eduOk,
        dept_matched: deptRes.matched,
        specific_dept_matched: deptRes.specific,
        dept_detail: deptRes.detail,
        score_delta: rowScoreDelta,
        row_min_kpss: rowMinKpss,
        row_st: rowSt,
        kpss_score_types: rowKpssTypes,
        is_kpss_a_row: isKpssARow,
        kpss_a_used_p3_ref: Boolean(isKpssARow && kpssANum === null),
        row_is_kpss_free: rowIsKpssFree,
        row_is_ozel_no_kpss: rowIsOzelNoKpss,
        row_certs_eff: rowCertsEff,
        missing_dil: rowMissingDil,
        used_6225_exemption: used6225Exemption,
        gender_warn: rowGenderWarn,
        pc_warn_checks: pcRes.warnChecks,
        row_warnings: rowWarnings,
        gap_count: rowGapCount
      };

      allPositions.push(pubRow);
      evalPairs.push({ pub: pubRow, meta: metaRow });
      if (rowStatus === "eligible") matchedPositions.push(pubRow);
      else if (rowStatus === "near_miss") nearMissPositions.push(pubRow);
      else rejectedPositions.push(pubRow);
    });

    function buildVerifyMeta(rowWarns) {
      var mvItems = Array.isArray(rowWarns) ? rowWarns.slice() : [];
      if (ctx.jobDateVerified === false) {
        var dNote = "Başvuru tarihleri resmî PDF'den doğrulanamadı; kılavuzdan son günü teyit edin.";
        if (mvItems.indexOf(dNote) === -1) mvItems.push(dNote);
      }
      if (pdfVerified && allPositions.length > 0) {
        if (mvItems.length === 0 && ctx.jobDateVerified !== false) {
          return { items: mvItems, level: "PDF_FULL" };
        }
        return { items: mvItems, level: "PDF_PARTIAL" };
      }
      return { items: mvItems, level: "GUIDE_REQUIRED" };
    }

    if (ctx.jobHardFailed) {
      var isKuraJob = (track === "ISKUR_4D_KURA") || (track !== "OZEL_SINAV" && ctx.jobIsKpssFree);
      if (marketRoleKey === null && (track === "KPSS_B_MERKEZI" || track === "KPSS_B_4B" || track === "BILISIM_375" || track === "KPSS_A_KARIYER")) {
        marketRoleKey = resolveMarketRoleKey(track, "", false);
      }
      var mktFail = computeMarketPosition(true, confidence, track, isKuraJob, null, marketRoleKey, ctx.kpssStatus.user_score);
      var vmFail = buildVerifyMeta([]);
      return {
        bucket: "ELIMINATED",
        eligible: false,
        near_miss: false,
        needs_guide_verification: false,
        score: 0,
        potential_score: 0,
        score_delta: null,
        score_breakdown: {},
        band: "Uygun Değil",
        probability: "Uygun Değil",
        estimated_cutoff: mktFail.estimated_cutoff,
        market_band: mktFail.market_band,
        employment_regime: employmentRegime,
        application_channel: applicationChannel,
        special_conditions: specialConditions,
        checks: ctx.baseChecks.slice(),
        reasons: [],
        blockers: ctx.baseBlockers.slice(),
        primary_blocker: ctx.baseBlockers.length ? ctx.baseBlockers[0] : null,
        blocker_category: ctx.baseBlockerCat,
        missing_certs: [],
        missing_dil: null,
        city_matched: ctx.cityMatched,
        pdf_verified: pdfVerified,
        pdf_summary: pdfSummary,
        verification_level: vmFail.level,
        manual_verify_items: [],
        matched_positions: [],
        near_miss_positions: [],
        rejected_positions: rejectedPositions,
        all_positions: allPositions
      };
    }

    var kCode2 = ctx.kpssStatus.code;
    var uScore2 = ctx.kpssStatus.user_score;

    function buildPassChecksForRow(pub, meta, isNearMissRow) {
      var cList = ctx.baseChecks.slice();
      cList.push({
        gate: "G3",
        label: "Öğrenim Düzeyi",
        state: "PASS",
        detail: "Öğrenim düzeyiniz (" + (EDU_LABELS[ctx.effEdu] || ctx.effEdu) + ") Sıra " + pub.sira + " (" + pub.unvan + ") kadrosuyla uyumlu"
      });
      cList.push({ gate: "G4", label: "Bölüm Kodu", state: "PASS", detail: meta.dept_detail });
      if (track === "OZEL_SINAV" || meta.row_is_ozel_no_kpss) {
        cList.push({ gate: "G5", label: "Özel Yarışma Sınavı", state: "WARN", detail: "KPSS B puanı yerine ÖSYM / kurum özel yarışma sınavı puanı ile alım yapılır" });
      } else if (meta.row_is_kpss_free) {
        cList.push({ gate: "G5", label: "KPSS Şartı", state: "PASS", detail: "KPSS B puanı gerektirmez (Kura / Doğrudan / Özel Sınav)" });
      } else if (track === "KPSS_A_KARIYER" || meta.row_st === "KPSS_A") {
        var metaKst = meta.kpss_score_types || [];
        var kLblChk = metaKst.length ? metaKst.slice(0, 6).join("/") : "KPSS A";
        cList.push({
          gate: "G5",
          label: "KPSS A Puan Türü",
          state: "WARN",
          detail: uScore2 !== null
            ? ("İlan " + kLblChk + " puan türü + kurum sınavı ister; P3 puanınız (" + uScore2.toFixed(2) + ") ön referans alınmıştır")
            : ("İlan " + kLblChk + " puan türü + kurum sınavı ister")
        });
      } else if (meta.score_delta !== null) {
        if (kCode2 === "EXPIRING_SOON" || kCode2 === "ASSUMED_VALID_NO_DATE") {
          cList.push({ gate: "G5", label: "KPSS Barajı", state: "WARN", detail: "Barajı geçiyorsunuz (+" + meta.score_delta.toFixed(2) + "); " + ctx.kpssStatus.label });
        } else {
          cList.push({ gate: "G5", label: "KPSS Barajı", state: "PASS", detail: "KPSS puanınız Sıra " + pub.sira + " barajının +" + meta.score_delta.toFixed(2) + " puan üzerinde" });
        }
      } else {
        var stL = ctx.kpssStatus.score_type || EDU_TO_SCORE_TYPE[ctx.effEdu] || "P3";
        if (kCode2 === "ASSUMED_VALID_NO_DATE" && uScore2 !== null) {
          cList.push({ gate: "G5", label: "KPSS Puanı", state: "WARN", detail: "Geçerli varsayılan " + stL + ": " + uScore2.toFixed(2) + " (sınav tarihi eksik)" });
        } else if (kCode2 === "EXPIRING_SOON" && uScore2 !== null) {
          cList.push({ gate: "G5", label: "KPSS Puanı", state: "WARN", detail: "Süresi yakında dolacak " + stL + ": " + uScore2.toFixed(2) });
        } else if (uScore2 !== null) {
          cList.push({ gate: "G5", label: "KPSS Puanı", state: "PASS", detail: "Geçerli " + stL + ": " + uScore2.toFixed(2) + " puan mevcut" });
        } else {
          cList.push({ gate: "G5", label: "KPSS Şartı", state: "PASS", detail: "KPSS baraj şartı uyumlu" });
        }
      }

      if (meta.gender_warn) {
        cList.push({ gate: "G6", label: "Cinsiyet Şartı", state: "WARN", detail: meta.gender_warn });
      } else {
        cList.push({ gate: "G6", label: "Yaş & Cinsiyet", state: "PASS", detail: "Yaş ve cinsiyet şartlarıyla uyumlu" });
      }
      cList.push({ gate: "G7", label: "4/B Durumu", state: "PASS", detail: "4/B sözleşmeli fesih engeli bulunmuyor" });

      if (isNearMissRow) {
        cList.push({ gate: "G8", label: "Belge & Yabancı Dil", state: "FAIL", detail: pub.reason });
      } else {
        cList.push({ gate: "G8", label: "Belge & Yabancı Dil", state: "PASS", detail: "İstenen sertifika ve yabancı dil şartları eksiksiz" });
      }
      (meta.pc_warn_checks || []).forEach(function (wc) {
        cList.push({ gate: wc[0], label: wc[1], state: "WARN", detail: wc[2] });
      });
      return cList;
    }

    // DURUM 1: ELIGIBLE
    var eligiblePairs = evalPairs.filter(function (pm) { return pm.pub.row_status === "eligible"; });
    if (eligiblePairs.length) {
      eligiblePairs.sort(function (a, b) {
        var sa = a.meta.specific_dept_matched ? 0 : 1;
        var sb = b.meta.specific_dept_matched ? 0 : 1;
        if (sa !== sb) return sa - sb;
        var da = a.meta.score_delta !== null ? a.meta.score_delta : -999.0;
        var db = b.meta.score_delta !== null ? b.meta.score_delta : -999.0;
        if (da !== db) return db - da;
        if (a.pub.adet !== b.pub.adet) return b.pub.adet - a.pub.adet;
        return Number(a.pub.sira || 9999) - Number(b.pub.sira || 9999);
      });
      var bestElig = eligiblePairs[0];
      var bestPub = bestElig.pub;
      var bestMeta = bestElig.meta;
      var matchedHeadcount = eligiblePairs.reduce(function (acc, pm) { return acc + pm.pub.adet; }, 0);
      var effQuota = matchedHeadcount > 0 ? matchedHeadcount : ctx.quotaVal;
      var isKuraMode = (track === "ISKUR_4D_KURA") || (track !== "OZEL_SINAV" && (bestMeta.row_is_kpss_free || ctx.jobIsKpssFree));

      if (marketRoleKey === null && (track === "KPSS_B_MERKEZI" || track === "KPSS_B_4B" || track === "BILISIM_375" || track === "KPSS_A_KARIYER")) {
        marketRoleKey = resolveMarketRoleKey(track, "", bestMeta.specific_dept_matched);
      }
      var mktElig = computeMarketPosition(true, confidence, track, isKuraMode, bestMeta.row_min_kpss, marketRoleKey, uScore2);
      var sbElig = computeScoreAndBand({
        isActiveJob: true,
        track: track,
        confidence: confidence,
        isKuraMode: isKuraMode,
        isPilot: Boolean(reqV2.is_pilot),
        hasInterview: Boolean(reqV2.has_interview),
        specificDeptMatched: bestMeta.specific_dept_matched,
        scoreDelta: bestMeta.score_delta,
        userScore: uScore2,
        cityMatched: ctx.cityMatched,
        isNationwide: isNationwide,
        hasCerts: bestMeta.row_certs_eff.length > 0,
        gapCount: 0,
        quotaVal: effQuota
      });

      var eligReasons = [
        "Doğrulanmış PDF tablosunda " + eligiblePairs.length + " kadro satırına uygunsunuz (toplam " + matchedHeadcount + " kontenjan — Sıra " + bestPub.sira + ": " + bestPub.unvan + ").",
        bestMeta.dept_detail
      ];
      if (bestMeta.score_delta !== null) {
        eligReasons.push("KPSS puanınız Sıra " + bestPub.sira + " yasal barajının +" + bestMeta.score_delta.toFixed(2) + " puan üzerinde");
      }
      if (bestMeta.used_6225_exemption) {
        eligReasons.push("6225 Bilgisayar şartı bilişim bölümü / transkript muafiyeti ile karşılandı");
      }
      if (ctx.cityMatched) {
        eligReasons.push("Tercih ettiğiniz şehir (" + ctx.recCityDisplay + ") ile uyumlu");
      }

      var vmElig = buildVerifyMeta(bestMeta.row_warnings || []);
      return {
        bucket: "ELIGIBLE",
        eligible: true,
        near_miss: false,
        needs_guide_verification: false,
        score: sbElig.potential_score,
        potential_score: sbElig.potential_score,
        score_delta: bestMeta.score_delta,
        score_breakdown: sbElig.score_breakdown,
        band: sbElig.band,
        probability: sbElig.probability,
        estimated_cutoff: mktElig.estimated_cutoff,
        market_band: mktElig.market_band,
        employment_regime: employmentRegime,
        application_channel: applicationChannel,
        special_conditions: specialConditions,
        checks: buildPassChecksForRow(bestPub, bestMeta, false),
        reasons: eligReasons,
        blockers: [],
        primary_blocker: null,
        blocker_category: null,
        missing_certs: [],
        missing_dil: null,
        city_matched: ctx.cityMatched,
        pdf_verified: pdfVerified,
        pdf_summary: pdfSummary,
        verification_level: vmElig.level,
        manual_verify_items: vmElig.items,
        matched_positions: matchedPositions,
        near_miss_positions: nearMissPositions,
        rejected_positions: rejectedPositions,
        all_positions: allPositions
      };
    }

    // DURUM 2: NEAR_MISS
    var nmPairs = evalPairs.filter(function (pm) { return pm.pub.row_status === "near_miss"; });
    if (nmPairs.length) {
      function nmMaxWeeks(pm) {
        var reqCs = pm.pub.missing_certs.slice();
        if (pm.meta.missing_dil) reqCs.push(YDS_LEVEL_TO_CODE[pm.meta.missing_dil] || "7101");
        if (!reqCs.length) return 4;
        return reqCs.reduce(function (mx, c) { return Math.max(mx, guideWeeks(c, ctx.codeById, ctx.actionGuides)); }, 0);
      }
      nmPairs.sort(function (a, b) {
        if (a.meta.gap_count !== b.meta.gap_count) return a.meta.gap_count - b.meta.gap_count;
        var wa = nmMaxWeeks(a);
        var wb = nmMaxWeeks(b);
        if (wa !== wb) return wa - wb;
        var sa = a.meta.specific_dept_matched ? 0 : 1;
        var sb = b.meta.specific_dept_matched ? 0 : 1;
        if (sa !== sb) return sa - sb;
        var da = a.meta.score_delta !== null ? a.meta.score_delta : -999.0;
        var db = b.meta.score_delta !== null ? b.meta.score_delta : -999.0;
        if (da !== db) return db - da;
        if (a.pub.adet !== b.pub.adet) return b.pub.adet - a.pub.adet;
        return Number(a.pub.sira || 9999) - Number(b.pub.sira || 9999);
      });
      var bestNm = nmPairs[0];
      var nmPub = bestNm.pub;
      var nmMeta = bestNm.meta;
      var nmQuota = nmPairs.reduce(function (acc, pm) { return acc + pm.pub.adet; }, 0) || ctx.quotaVal;
      var nmKuraMode = (track === "ISKUR_4D_KURA") || (track !== "OZEL_SINAV" && (nmMeta.row_is_kpss_free || ctx.jobIsKpssFree));

      if (marketRoleKey === null && (track === "KPSS_B_MERKEZI" || track === "KPSS_B_4B" || track === "BILISIM_375" || track === "KPSS_A_KARIYER")) {
        marketRoleKey = resolveMarketRoleKey(track, "", nmMeta.specific_dept_matched);
      }
      var mktNm = computeMarketPosition(true, confidence, track, nmKuraMode, nmMeta.row_min_kpss, marketRoleKey, uScore2);
      var sbNm = computeScoreAndBand({
        isActiveJob: true,
        track: track,
        confidence: confidence,
        isKuraMode: nmKuraMode,
        isPilot: Boolean(reqV2.is_pilot),
        hasInterview: Boolean(reqV2.has_interview),
        specificDeptMatched: nmMeta.specific_dept_matched,
        scoreDelta: nmMeta.score_delta,
        userScore: uScore2,
        cityMatched: ctx.cityMatched,
        isNationwide: isNationwide,
        hasCerts: nmMeta.row_certs_eff.length > 0,
        gapCount: nmMeta.gap_count,
        quotaVal: nmQuota
      });
      var rawNmScore = Math.max(10, sbNm.potential_score - SCORING_WEIGHTS_V2.near_miss_gap_penalty * nmMeta.gap_count);
      var nmScore = Math.max(5, Math.min(sbNm.potential_score - 1, rawNmScore));

      var nmReasons = [
        "Doğrulanmış PDF tablosunda Sıra " + nmPub.sira + " (" + nmPub.unvan + ", " + nmPub.adet + " kadro) için ana şartları sağlıyorsunuz; yalnızca eksik belge/dil tamamlanmalı.",
        nmMeta.dept_detail
      ];
      if (ctx.cityMatched) {
        nmReasons.push("Tercih ettiğiniz şehir (" + ctx.recCityDisplay + ") ile uyumlu");
      }
      var nmMissingCerts = nmPub.missing_certs.slice();
      var nmMissingDil = nmMeta.missing_dil;
      var nmBcat = nmMissingCerts.length ? "certs" : "yds";
      var vmNm = buildVerifyMeta(nmMeta.row_warnings || []);

      return {
        bucket: "NEAR_MISS",
        eligible: false,
        near_miss: true,
        needs_guide_verification: false,
        score: nmScore,
        potential_score: sbNm.potential_score,
        score_delta: nmMeta.score_delta,
        score_breakdown: sbNm.score_breakdown,
        band: "Kıl Payı",
        probability: "Kıl Payı",
        estimated_cutoff: mktNm.estimated_cutoff,
        market_band: mktNm.market_band,
        employment_regime: employmentRegime,
        application_channel: applicationChannel,
        special_conditions: specialConditions,
        checks: buildPassChecksForRow(nmPub, nmMeta, true),
        reasons: nmReasons,
        blockers: [nmPub.reason],
        primary_blocker: nmPub.reason,
        blocker_category: nmBcat,
        missing_certs: nmMissingCerts,
        missing_dil: nmMissingDil,
        city_matched: ctx.cityMatched,
        pdf_verified: pdfVerified,
        pdf_summary: pdfSummary,
        verification_level: vmNm.level,
        manual_verify_items: vmNm.items,
        matched_positions: matchedPositions,
        near_miss_positions: nearMissPositions,
        rejected_positions: rejectedPositions,
        all_positions: allPositions
      };
    }

    // DURUM 3: ELIMINATED (önce adayın effEdu düzeyine uyan satırlar!)
    var sameEduPairs = evalPairs.filter(function (pm) { return pm.meta.edu_ok; });
    var elimChecks = ctx.baseChecks.slice();
    var blockerCat, primaryReason, primDelta, primMinKpss, primMissingCerts, primMissingDil;
    if (sameEduPairs.length) {
      sameEduPairs.sort(function (a, b) {
        var pa = ROW_ELIM_PRIORITY[a.pub.blocker_category || "department"] || 99;
        var pb = ROW_ELIM_PRIORITY[b.pub.blocker_category || "department"] || 99;
        if (pa !== pb) return pa - pb;
        if (a.pub.adet !== b.pub.adet) return b.pub.adet - a.pub.adet;
        return Number(a.pub.sira || 9999) - Number(b.pub.sira || 9999);
      });
      var primPair = sameEduPairs[0];
      var primPub = primPair.pub;
      var primMeta = primPair.meta;
      blockerCat = primPub.blocker_category || "department";
      primaryReason = primPub.reason;
      primDelta = primMeta.score_delta;
      primMinKpss = primMeta.row_min_kpss;
      primMissingCerts = primPub.missing_certs.slice();
      primMissingDil = primMeta.missing_dil;

      elimChecks.push({
        gate: "G3",
        label: "Öğrenim Düzeyi",
        state: "PASS",
        detail: "Öğrenim düzeyiniz (" + (EDU_LABELS[ctx.effEdu] || ctx.effEdu) + ") Sıra " + primPub.sira + " (" + primPub.unvan + ") kadrosuyla uyumlu"
      });
      var gateMap = {
        department: ["G4", "Bölüm Kodu"],
        kpss_score: ["G5", "KPSS Barajı"],
        kpss_year: ["G5", "KPSS Sınav Yılı"],
        kpss_expired: ["G5", "KPSS Geçerliliği"],
        age: ["G6", "Yaş Şartı"],
        height_weight: ["G6", "Boy & Kilo Şartı"],
        military: ["G6", "Askerlik Şartı"],
        gender: ["G6", "Cinsiyet Şartı"],
        residence: ["G2", "İkamet Şartı"],
        certs: ["G8", "Belge & Yabancı Dil"],
        experience: ["G8", "Mesleki Tecrübe"],
        yds: ["G8", "Yabancı Dil (YDS)"]
      };
      var gPair = gateMap[blockerCat] || ["G4", "Kadro Şartı"];
      elimChecks.push({ gate: gPair[0], label: gPair[1], state: "FAIL", detail: primaryReason });
    } else {
      var availEdus = [];
      evalPairs.forEach(function (pm) {
        var pEdu = normalizeTr(pm.pub.education_level || "");
        var pSt = String(pm.pub.score_type || "").toUpperCase().trim();
        var lbl = ((pEdu === "karma" || pEdu === "any" || pEdu === "") && SCORE_TYPE_TO_EDU[pSt])
          ? ((EDU_LABELS[SCORE_TYPE_TO_EDU[pSt]] || pSt) + " (" + pSt + ")")
          : (EDU_LABELS[pEdu] || String(pm.pub.education_level || ""));
        if (lbl && availEdus.indexOf(lbl) === -1) availEdus.push(lbl);
      });
      blockerCat = "education";
      primaryReason = "Öğrenim düzeyi uyumsuz (PDF kadroları: " + availEdus.join(", ") + ", sizin: " + (EDU_LABELS[ctx.effEdu] || ctx.effEdu) + ")";
      primDelta = null;
      primMinKpss = null;
      primMissingCerts = [];
      primMissingDil = null;
      elimChecks.push({ gate: "G3", label: "Öğrenim Düzeyi", state: "FAIL", detail: primaryReason });
    }

    var isKuraJob3 = (track === "ISKUR_4D_KURA") || (track !== "OZEL_SINAV" && ctx.jobIsKpssFree);
    if (marketRoleKey === null && (track === "KPSS_B_MERKEZI" || track === "KPSS_B_4B" || track === "BILISIM_375" || track === "KPSS_A_KARIYER")) {
      marketRoleKey = resolveMarketRoleKey(track, "", false);
    }
    var mktElim = computeMarketPosition(true, confidence, track, isKuraJob3, primMinKpss, marketRoleKey, uScore2);
    var vmElim = buildVerifyMeta([]);

    return {
      bucket: "ELIMINATED",
      eligible: false,
      near_miss: false,
      needs_guide_verification: false,
      score: 0,
      potential_score: 0,
      score_delta: primDelta,
      score_breakdown: {},
      band: "Uygun Değil",
      probability: "Uygun Değil",
      estimated_cutoff: mktElim.estimated_cutoff,
      market_band: mktElim.market_band,
      employment_regime: employmentRegime,
      application_channel: applicationChannel,
      special_conditions: specialConditions,
      checks: elimChecks,
      reasons: [],
      blockers: [primaryReason],
      primary_blocker: primaryReason,
      blocker_category: blockerCat,
      missing_certs: primMissingCerts,
      missing_dil: primMissingDil,
      city_matched: ctx.cityMatched,
      pdf_verified: pdfVerified,
      pdf_summary: pdfSummary,
      verification_level: vmElim.level,
      manual_verify_items: [],
      matched_positions: matchedPositions,
      near_miss_positions: nearMissPositions,
      rejected_positions: rejectedPositions,
      all_positions: allPositions
    };
  }

  function evaluateRecordV2(opts) {
    var checks = [];
    var reasons = [];
    var blockers = [];
    var firstBlockerCategory = null;

    function addFail(gate, label, detail, category) {
      checks.push({ gate: gate, label: label, state: "FAIL", detail: detail });
      blockers.push(detail);
      if (firstBlockerCategory === null) firstBlockerCategory = category;
    }
    function addPass(gate, label, detail) {
      checks.push({ gate: gate, label: label, state: "PASS", detail: detail });
    }
    function addWarn(gate, label, detail) {
      checks.push({ gate: gate, label: label, state: "WARN", detail: detail });
    }

    var reqV2 = opts.reqV2;
    var track = reqV2.track || "KPSS_B_MERKEZI";
    var confidence = reqV2.confidence || "high";
    var isNonRec = Boolean(reqV2.is_non_recruitment) || track === "NON_RECRUITMENT";
    var isTusDus = Boolean(reqV2.is_tus_dus);
    var eduAllowed = reqV2.education_allowed || ["lisans"];
    var scoreByEdu = reqV2.score_by_edu || {};
    var deptByEdu = reqV2.dept_by_edu || {};
    var certsRequired = reqV2.certs_required || [];
    var ydsReq = reqV2.yds || { required: false, min_level: null, min_score: null };
    var ageRule = reqV2.age_rule || { max_age: null, min_age: null };
    var reqGender = reqV2.gender || null;
    var is4b = Boolean(reqV2.is_4b);
    var recCities = reqV2.cities || [];
    var isNationwide = Boolean(reqV2.is_nationwide);
    var pdfVerified = Boolean(reqV2.pdf_verified);
    var pdfSummary = String(reqV2.pdf_summary || "");
    var positions = Array.isArray(reqV2.positions) ? reqV2.positions : [];
    var profile = opts.profile;
    var effEdu = opts.effEdu;
    var kpssStatus = opts.kpssStatus;
    var userDepts = opts.userDepts;
    var userCerts = opts.userCerts;
    var codesList = opts.osymCodes || [];
    var codeById = opts.codeById || {};
    var actionGuides = opts.actionGuides || COACHING_ACTION_GUIDES;
    var userDeptPhrases = opts.userDeptPhrases || parseUserDeptPhrases(profile.department_text);
    var userYdsNum = (opts.userYdsNum !== undefined) ? opts.userYdsNum : parseOptionalFloat(profile.yds_score);

    // --- G1: İlan Durumu / Süre / İptal ---
    if (opts.isActiveJob) {
      if (opts.isCancellation) {
        addFail("G1", "İlan Durumu", "İlan iptal veya düzeltme duyurusudur", "status");
      } else if (isNonRec) {
        addFail("G1", "İlan Durumu", "Yeni personel alım ilanı değil (sınav/sonuç/duyuru)", "status");
      } else if (opts.isExpired) {
        addFail("G1", "Başvuru Süresi", "Başvuru süresi dolmuştur", "status");
      } else if (opts.isUpcoming) {
        addWarn("G1", "Başvuru Süresi", "Başvurular yakında başlayacaktır");
      } else {
        addPass("G1", "Başvuru Süresi", "İlan güncel ve başvuruya açıktır");
      }
    } else {
      addPass("G1", "Referans Kayıt", "Geçmiş dönem ÖSYM/kurum atama referansı");
    }

    // --- G2: Kulvar / Sınav Rejimi ---
    var acadLevel = normalizeTr(profile.academic_level || "");
    var hasAcadProfile = ["yl", "yuksek lisans", "yuksek_lisans", "doktora", "docent", "profesor"].indexOf(acadLevel) !== -1;
    var disRaw = profile.disability_status;
    var disNorm = normalizeTr(disRaw);
    var hasDisability = Boolean(disRaw) && ["", "yok", "none", "false", "0", "hayir"].indexOf(disNorm) === -1;

    if (track === "AKADEMIK_YOK") {
      if (isTusDus) {
        if (userDepts.has("4729") || userDepts.has("4717")) {
          addPass("G2", "Sınav Kulvarı", "TUS/DUS uzmanlık kulvarı tıp/diş mezuniyetinizle uyumlu");
        } else {
          addFail("G2", "Sınav Kulvarı", "TUS/DUS ilanı yalnızca Tıp veya Diş Hekimliği mezunlarına açıktır", "track");
        }
      } else if (profile.open_to_academic === false) {
        addFail("G2", "Sınav Kulvarı", "Profil ayarlarınızda akademik kadro ilanları kapalı", "track");
      } else {
        if (hasAcadProfile) {
          var alesNum = parseOptionalFloat(profile.ales_score);
          if (alesNum !== null && alesNum < 70) {
            addWarn("G2", "ALES Puanı", "ALES puanınız (" + alesNum.toFixed(1) + ") çoğu akademik ilan barajının (70) altında");
          } else {
            addPass("G2", "Sınav Kulvarı", "YÖK akademik kadro profilinizle uyumlu");
          }
        } else {
          addFail("G2", "Sınav Kulvarı", "Akademik kadro (YÖK/ALES) — lisansüstü/akademik profil gerektirir", "track");
        }
      }
    } else if (track === "EKPSS") {
      if (hasDisability) {
        addPass("G2", "Sınav Kulvarı", "EKPSS engelli personel kulvarı profilinizle uyumlu");
      } else {
        addFail("G2", "Sınav Kulvarı", "EKPSS kadrosu — yalnızca engelli personel adaylarına açıktır", "track");
      }
    } else if (track === "ASKERI_EMNIYET") {
      if (profile.open_to_askeri === false) {
        addFail("G2", "Sınav Kulvarı", "Profil ayarlarınızda askeri/emniyet temin ilanları kapalı", "track");
      } else if (reqV2.is_pilot) {
        if (hasPilotLicense(profile)) {
          addPass("G2", "Sınav Kulvarı", "Sözleşmeli Pilot uçuş lisansı profilinizde belirtilmiştir");
        } else {
          addFail("G2", "Sınav Kulvarı", "Sözleşmeli Pilot ilanı — geçerli SHGM uçuş/pilot lisansı (CPL/ATPL) gerektirir", "special_license");
        }
      } else {
        addPass("G2", "Sınav Kulvarı", "Askeri / Emniyet personel temin kulvarı");
      }
    } else if (track === "ISKUR_4D_KURA") {
      if (profile.open_to_iskur === false) {
        addFail("G2", "Sınav Kulvarı", "Profil ayarlarınızda İŞKUR / KPSS'siz kura alımları kapalı", "track");
      } else {
        addPass("G2", "Sınav Kulvarı", "İŞKUR 4/D Sürekli İşçi / Kura kulvarı");
      }
    } else if (track === "KPSS_B_4B") {
      if (profile.open_to_4b === false) {
        addFail("G2", "Sınav Kulvarı", "Profil ayarlarınızda 4/B sözleşmeli personel ilanları kapalı", "track");
      } else {
        addPass("G2", "Sınav Kulvarı", "657/4-B Sözleşmeli Personel kulvarı");
      }
    } else if (track === "KPSS_A_KARIYER") {
      if (profile.open_to_kpss_a === false) {
        addFail("G2", "Sınav Kulvarı", "Ayarlarınızda KPSS A & Özel Yarışma Sınavı ilanları kapalı", "track");
      } else {
        addWarn("G2", "Sınav Kulvarı", "KPSS A Grubu kariyer meslek (P4/P14/P48 vb. + Kurum Yazılı/Sözlü Sınavı)");
      }
    } else if (track === "OZEL_SINAV") {
      if (profile.open_to_kpss_a === false) {
        addFail("G2", "Sınav Kulvarı", "Ayarlarınızda KPSS A & Özel Yarışma Sınavı ilanları kapalı", "track");
      } else {
        addWarn("G2", "Sınav Kulvarı", "ÖSYM Özel Yarışma Sınavı (Kaymakamlık / Yargı — KPSS B ile atama yapılmaz)");
      }
    } else if (track === "BILISIM_375") {
      addWarn("G2", "Sınav Kulvarı", "375 KHK Sözleşmeli Bilişim (%70 KPSS P3 + %30 YDS ve 3–5 yıl mesleki tecrübe aranır)");
    } else if (track === "NON_RECRUITMENT") {
      addFail("G2", "Sınav Kulvarı", "Alım kulvarı dışında duyuru", "track");
    } else {
      addPass("G2", "Sınav Kulvarı", track + " kulvarı profilinizle uyumlu");
    }

    // Şehir eşleşmesi (G2 esnek şehir katılığı + skor bonusu için erken hesap)
    var cityMatched = false;
    if (opts.prefCitiesNorm.length && !opts.wantsAllCities) {
      cityMatched = opts.prefCitiesNorm.some(function (pc) { return recCities.indexOf(pc) !== -1; });
      if (!cityMatched) {
        var recCityNorm = normalizeTr(opts.recCityDisplay);
        cityMatched = opts.prefCitiesNorm.some(function (pc) { return recCityNorm.indexOf(pc) !== -1; });
      }
    }
    if (opts.isActiveJob && profile.strict_city_only === true && opts.prefCitiesNorm.length && !opts.wantsAllCities) {
      if (!isNationwide && !cityMatched) {
        addFail("G2", "Şehir Tercihi", "Yalnızca seçili iller filtresi aktif (ilan ili: " + opts.recCityDisplay + ")", "city");
      }
    }
    if (
      opts.isActiveJob &&
      reqV2.requires_military_completed &&
      !positions.length &&
      opts.userGender === "erkek" &&
      normalizeTr(profile.military_status || "") === "tecilli"
    ) {
      addFail("G6", "Askerlik Şartı", "İlan fiilen askerlik hizmetini tamamlamış veya muaf olma şartı arıyor (profiliniz: tecilli)", "military");
    }

    // v4.0 PDF Kadro Satırı (req_v2.positions[]) Değerlendiricisi
    if (opts.isActiveJob && positions.length) {
      var emp4bPos = normalizeTr(profile.employment_4b_status || "");
      if (is4b && emp4bPos === "resigned_lt_1y") {
        addFail("G7", "4/B Bekleme Süresi", "657/4-B sözleşmesini 1 yıldan kısa süre önce fesheden adaylar yeni 4/B kadrolarına başvuramaz", "ban_4b");
      }
      var jobHardFailed = checks.some(function (c) { return c.state === "FAIL"; });
      return evaluatePositionRows({
        reqV2: reqV2,
        positions: positions,
        baseChecks: checks,
        baseBlockers: blockers,
        baseBlockerCat: firstBlockerCategory,
        jobHardFailed: jobHardFailed,
        recCityDisplay: opts.recCityDisplay,
        profile: profile,
        effEdu: effEdu,
        acadLevel: acadLevel,
        kpssStatus: kpssStatus,
        userDepts: userDepts,
        userDeptPhrases: userDeptPhrases,
        userCerts: userCerts,
        userYdsNum: userYdsNum,
        userAge: opts.userAge,
        userGender: opts.userGender,
        cityMatched: cityMatched,
        quotaVal: Number(opts.quotaVal || 0),
        jobIsKpssFree: Boolean(opts.jobIsKpssFree),
        jobDateVerified: opts.jobDateVerified,
        jobExamDateIso: opts.jobExamDateIso || null,
        codesList: codesList,
        codeById: codeById,
        actionGuides: actionGuides
      });
    }

    // --- G3: Öğrenim Düzeyi ---
    var isKpssFree = track === "ISKUR_4D_KURA" || eduAllowed.every(function (e) {
      var cfg = scoreByEdu[e] || {};
      var st = cfg.score_type;
      return st === "KPSS_SIZ" || st === "ALES_YOK" || st === "TUS_DUS" || Boolean(cfg.is_kpss_free);
    });
    var eduOk = eduAllowed.indexOf(effEdu) !== -1;
    if (!eduOk && isKpssFree && track === "ISKUR_4D_KURA") {
      if (eduAllowed.indexOf("ilkogretim") !== -1 || (eduAllowed.indexOf("ortaogretim") !== -1 && (effEdu === "onlisans" || effEdu === "lisans"))) {
        eduOk = true;
      }
    }

    if (eduOk) {
      addPass("G3", "Öğrenim Düzeyi", "Tamamlanan öğrenim düzeyiniz (" + effEdu + ") ilan şartıyla uyumlu");
    } else {
      addFail("G3", "Öğrenim Düzeyi", "Öğrenim düzeyi uyumsuz (gerekli: " + eduAllowed.join(", ") + ", sizin: " + effEdu + ")", "education");
    }

    // --- G4: Bölüm / Nitelik Kodu ---
    var genericCode = GENERIC_EDU_CODE[effEdu] || null;
    var recDepts = deptByEdu[effEdu];
    if (recDepts === undefined || recDepts === null) {
      recDepts = isKpssFree ? [] : (eduAllowed.length ? (deptByEdu[eduAllowed[0]] || []) : []);
    }

    var specificDepts = recDepts.filter(function (c) { return c !== "2001" && c !== "3001" && c !== "4001"; });
    var hasGeneric = !recDepts.length || recDepts.some(function (c) { return c === "2001" || c === "3001" || c === "4001"; });

    var specificDeptMatched = false;
    if (specificDepts.length) {
      var common = specificDepts.filter(function (c) { return userDepts.has(c); });
      if (common.length) {
        specificDeptMatched = true;
        addPass("G4", "Bölüm Kodu", "Bölümünüz " + common.join(",") + " nitelik koduyla birebir uyuşuyor");
        reasons.push("Bölümünüz " + common.join(",") + " nitelik koduyla birebir uyuşuyor");
      } else if (hasGeneric && (!genericCode || userDepts.has(genericCode))) {
        addPass("G4", "Bölüm Kodu", "Genel mezuniyet (" + (genericCode || effEdu) + ") kapsamında başvuru hakkı mevcut");
        reasons.push("Genel mezuniyet (" + (genericCode || effEdu) + ") ile başvuru hakkı mevcut");
      } else {
        addFail("G4", "Bölüm Kodu", "Bölüm nitelik kodu uyuşmuyor (aranan: " + specificDepts.slice(0, 4).join(",") + ")", "department");
      }
    } else {
      addPass("G4", "Bölüm Kodu", "Genel mezuniyet (" + (genericCode || effEdu) + ") kapsamında açık");
      if (genericCode) reasons.push("Tüm " + effEdu + " mezunları (" + genericCode + ") kapsamında uygun");
    }

    // --- G5: KPSS Durumu, Puan Türü & Yasal Baraj / Geçmiş Taban ---
    var eduScoreCfg = scoreByEdu[effEdu] || (eduAllowed.length ? scoreByEdu[eduAllowed[0]] : null) || {};
    var recScoreType = eduScoreCfg.score_type || (isKpssFree ? "KPSS_SIZ" : (EDU_TO_SCORE_TYPE[effEdu] || "P3"));
    var recMinScore = (eduScoreCfg.min_baraj !== undefined && eduScoreCfg.min_baraj !== null)
      ? eduScoreCfg.min_baraj
      : (eduScoreCfg.min_score !== undefined ? eduScoreCfg.min_score : null);
    var scoreDelta = null;

    if (track === "OZEL_SINAV" || recScoreType === "OZEL_SINAV") {
      addWarn("G5", "Özel Yarışma Sınavı", "KPSS B puanı yerine ÖSYM / kurum özel yarışma sınavı puanı ile alım yapılır");
      reasons.push("Özel yarışma sınavı (KPSS B puanı yerine kendi sınavı geçerlidir)");
    } else if (isKpssFree || recScoreType === "KPSS_SIZ" || recScoreType === "ALES_YOK" || recScoreType === "TUS_DUS") {
      addPass("G5", "KPSS Şartı", "KPSS B puanı gerektirmez (Kura / Doğrudan / Özel Sınav)");
      reasons.push("KPSS puanı gerektirmez (KPSS'siz / Kura / Doğrudan)");
    } else {
      var isEkpssTrack = (track === "EKPSS") || (recScoreType === "EKPSS");
      var isKpssATrack = track === "KPSS_A_KARIYER" || recScoreType === "KPSS_A";
      var ekpssSt = isEkpssTrack ? computeEkpssStatus(profile, kpssStatus.ref_date) : null;
      var kpssANum = isKpssATrack ? getKpssAScore(profile) : null;

      if (ekpssSt !== null) {
        var uScoreE = ekpssSt.user_score;
        if (ekpssSt.code === "EXPIRED") {
          addFail("G5", "EKPSS Geçerliliği", "EKPSS puanınızın 4 yıllık geçerlilik süresi dolmuştur", "kpss_expired");
        } else if (recMinScore !== undefined && recMinScore !== null && Number(recMinScore) > 0) {
          var minFE = Number(recMinScore);
          scoreDelta = round2(uScoreE - minFE);
          if (uScoreE < minFE) {
            addFail("G5", "EKPSS Barajı", "EKPSS puanınız (" + uScoreE.toFixed(2) + ") tabanın (" + minFE.toFixed(0) + ") altında", "kpss_score");
          } else {
            addPass("G5", "EKPSS Puanı", "EKPSS puanınız tabanın +" + scoreDelta.toFixed(2) + " puan üzerinde");
            reasons.push("EKPSS puanı tabanın +" + scoreDelta.toFixed(2) + " puan üzerinde");
          }
        } else {
          addPass("G5", "EKPSS Puanı", "Geçerli EKPSS (4 yıl): " + uScoreE.toFixed(2) + " puan mevcut");
          reasons.push("Geçerli EKPSS (4 yıl): " + uScoreE.toFixed(2) + " puan mevcut");
        }
      } else if (isKpssATrack && kpssANum !== null) {
        var uScoreA = kpssANum;
        if (kpssStatus.code === "EXPIRED") {
          addFail("G5", "KPSS Geçerliliği", "KPSS puanınızın 2 yıllık geçerlilik süresi dolmuştur", "kpss_expired");
        } else if (recMinScore !== undefined && recMinScore !== null && Number(recMinScore) > 0) {
          var minFA = Number(recMinScore);
          scoreDelta = round2(uScoreA - minFA);
          if (uScoreA < minFA) {
            addFail("G5", "KPSS A Barajı", "KPSS A alan puanınız (" + uScoreA.toFixed(2) + ") yasal barajın (" + minFA.toFixed(0) + ") altında", "kpss_score");
          } else {
            addPass("G5", "KPSS A Alan Puanı", "KPSS A alan puanınız barajın +" + scoreDelta.toFixed(2) + " puan üzerinde");
            reasons.push("KPSS A alan puanı barajın +" + scoreDelta.toFixed(2) + " puan üzerinde");
          }
        } else {
          addPass("G5", "KPSS A Alan Puanı", "Geçerli KPSS A alan puanı: " + uScoreA.toFixed(2));
          reasons.push("Geçerli KPSS A alan puanı: " + uScoreA.toFixed(2));
        }
      } else {
        var uScore = kpssStatus.user_score;
        var kCode = kpssStatus.code;
        if (kCode === "EXPIRED") {
          addFail("G5", "KPSS Geçerliliği", "KPSS puanınızın 2 yıllık geçerlilik süresi dolmuştur", "kpss_expired");
        } else if (kCode === "MISSING" || uScore === null) {
          addFail("G5", "KPSS Puanı", "Geçerli " + recScoreType + " KPSS puanı girilmemiş", "kpss_score");
        } else if ((recScoreType === "P3" || recScoreType === "P93" || recScoreType === "P94") && recScoreType !== kpssStatus.score_type) {
          addFail("G5", "KPSS Puan Türü", "İlan " + recScoreType + " puanı istiyor; profiliniz " + kpssStatus.score_type, "kpss_score");
        } else {
          if (recMinScore !== undefined && recMinScore !== null && Number(recMinScore) > 0) {
            var minF = Number(recMinScore);
            scoreDelta = round2(uScore - minF);
            if (opts.isActiveJob) {
              if (uScore < minF) {
                addFail("G5", "KPSS Barajı", "KPSS puanınız (" + uScore.toFixed(2) + ") yasal barajın (" + minF.toFixed(0) + ") altında", "kpss_score");
              } else if (isKpssATrack) {
                addWarn("G5", "KPSS A Puan Türü", "İlan KPSS A (P4/P14/P48 vb.) + kurum sınavı ister; P3 puanınız (" + uScore.toFixed(2) + ") ön referans alınmıştır");
                reasons.push("KPSS A kariyer sınavı (P3 ön referans: +" + scoreDelta.toFixed(2) + ")");
              } else if (kCode === "EXPIRING_SOON" || kCode === "ASSUMED_VALID_NO_DATE") {
                addWarn("G5", "KPSS Barajı", "Barajı geçiyorsunuz (+" + scoreDelta.toFixed(2) + "); " + kpssStatus.label);
                reasons.push("KPSS puanınız yasal barajın +" + scoreDelta.toFixed(2) + " puan üzerinde");
              } else {
                addPass("G5", "KPSS Barajı", "KPSS puanınız yasal barajın +" + scoreDelta.toFixed(2) + " puan üzerinde");
                reasons.push("KPSS puanınız yasal barajın +" + scoreDelta.toFixed(2) + " puan üzerinde");
              }
            } else {
              if (scoreDelta < SCORING_WEIGHTS_V2.historical_warn_floor) {
                addFail("G5", "Geçmiş Taban Puan", "Puanınız geçmiş tabanın (" + minF.toFixed(2) + ") " + Math.abs(scoreDelta).toFixed(2) + " puan altında", "kpss_score");
              } else if (scoreDelta < 0) {
                addWarn("G5", "Geçmiş Taban Puan", "Puanınız geçmiş tabana çok yakın (" + scoreDelta.toFixed(2) + " puan fark)");
                reasons.push("KPSS puanınız geçmiş tabana çok yakın (" + scoreDelta.toFixed(2) + " puan fark)");
              } else {
                addPass("G5", "Geçmiş Taban Puan", "KPSS puanınız geçmiş tabanın +" + scoreDelta.toFixed(2) + " puan üzerinde");
                reasons.push("KPSS puanınız geçmiş tabanın +" + scoreDelta.toFixed(2) + " puan üzerinde");
              }
            }
          } else {
            if (isKpssATrack) {
              addWarn("G5", "KPSS A Puan Türü", "İlan KPSS A puan türü + kurum sınavı ister; P3 puanınız (" + uScore.toFixed(2) + ") ön referans alınmıştır");
            } else if (kCode === "ASSUMED_VALID_NO_DATE") {
              addWarn("G5", "KPSS Puanı", "Geçerli varsayılan " + recScoreType + ": " + uScore.toFixed(2) + " (sınav tarihi eksik)");
            } else if (kCode === "EXPIRING_SOON") {
              addWarn("G5", "KPSS Puanı", "Süresi yakında dolacak " + recScoreType + ": " + uScore.toFixed(2));
            } else {
              addPass("G5", "KPSS Puanı", "Geçerli " + recScoreType + ": " + uScore.toFixed(2) + " puan mevcut");
            }
            reasons.push("Geçerli " + recScoreType + ": " + uScore.toFixed(2) + " puan mevcut");
          }
        }
      }
    }

    // --- G6: Yaş & Cinsiyet ---
    var maxAge = ageRule.max_age;
    var minAge = ageRule.min_age;
    var g6Failed = false;
    if (maxAge && opts.userAge !== null && opts.userAge > maxAge) {
      addFail("G6", "Yaş Şartı", maxAge + " yaş sınırı aşılmış (yaşınız: " + opts.userAge + ")", "age");
      g6Failed = true;
    } else if (minAge && opts.userAge !== null && opts.userAge < minAge) {
      addFail("G6", "Yaş Şartı", "En az " + minAge + " yaş şartı sağlanmıyor (yaşınız: " + opts.userAge + ")", "age");
      g6Failed = true;
    }

    if (reqGender === "erkek" || reqGender === "kadin") {
      var reqGLbl = reqGender === "erkek" ? "Erkek" : "Kadın";
      if ((opts.userGender === "erkek" || opts.userGender === "kadin") && opts.userGender !== reqGender) {
        addFail("G6", "Cinsiyet Şartı", "İlan yalnızca " + reqGLbl + " adaylara açıktır", "gender");
        g6Failed = true;
      } else if (opts.userGender !== "erkek" && opts.userGender !== "kadin") {
        addWarn("G6", "Cinsiyet Şartı", "İlanda " + reqGLbl + " şartı bulunuyor; profilinizde cinsiyet belirtilmedi");
      }
    }
    if (!g6Failed && !checks.some(function (c) { return c.gate === "G6"; })) {
      addPass("G6", "Yaş & Cinsiyet", "Yaş ve cinsiyet şartlarıyla uyumlu");
    }

    // --- G7: 4/B 1 Yıllık İstifa Yasağı ---
    var emp4b = normalizeTr(profile.employment_4b_status || "");
    if (is4b && emp4b === "resigned_lt_1y") {
      addFail("G7", "4/B Bekleme Süresi", "657/4-B sözleşmesini 1 yıldan kısa süre önce fesheden adaylar yeni 4/B kadrolarına başvuramaz", "ban_4b");
    } else {
      addPass("G7", "4/B Durumu", "4/B sözleşmeli fesih engeli bulunmuyor");
    }

    // v4.2 Fallback kişisel şartlar (positions[] yoksa req_v2.personal_conditions / kpss_years)
    var fbWarnings = [];
    if (opts.isActiveJob) {
      var pcFb = (reqV2.personal_conditions && typeof reqV2.personal_conditions === "object" && !Array.isArray(reqV2.personal_conditions))
        ? reqV2.personal_conditions
        : {};
      var fbKySet = {};
      var rawFbKy = Array.isArray(pcFb.kpss_years) ? pcFb.kpss_years : (Array.isArray(reqV2.kpss_years) ? reqV2.kpss_years : []);
      rawFbKy.forEach(function (y) {
        if (typeof y === "number" && isFinite(y)) {
          var yi = Math.trunc(y);
          if (yi >= 2022 && yi <= 2027) fbKySet[yi] = true;
        }
      });
      var fbKy = Object.keys(fbKySet).map(function (k) { return parseInt(k, 10); }).sort(function (a, b) { return a - b; });
      if (Object.keys(pcFb).length || fbKy.length) {
        var fbRefIso = todayTsiUtc(kpssStatus.ref_date).iso;
        var fbCheckKy = !isKpssFree && track !== "OZEL_SINAV" && track !== "EKPSS" &&
          recScoreType !== "KPSS_SIZ" && recScoreType !== "ALES_YOK" && recScoreType !== "TUS_DUS" && recScoreType !== "EKPSS";
        var fbExpRaw = parseOptionalNonNegFloat(pcFb.min_experience_years);
        if (fbExpRaw !== null && !(fbExpRaw >= 1.0 && fbExpRaw <= 20.0)) fbExpRaw = null;
        var fbPc = evalPersonalConditions({
          labelPrefix: "İlan",
          minBirthDate: parseBirthDateIso(pcFb.min_birth_date),
          maxBirthDate: parseBirthDateIso(pcFb.max_birth_date),
          maxAge: maxAge ? null : parseOptionalIntRange(pcFb.max_age, 18, 65),
          ageBasis: String(pcFb.age_basis || "").trim() || null,
          heightMinMaleCm: parseOptionalIntRange(pcFb.height_min_male_cm, 150, 210),
          heightMinFemaleCm: parseOptionalIntRange(pcFb.height_min_female_cm, 140, 200),
          weightToleranceKg: parseOptionalIntRange(pcFb.weight_tolerance_kg, 5, 25),
          minExperienceYears: fbExpRaw,
          kpssYears: fbKy,
          requiresMilitaryCompleted: false,
          residenceCity: pcFb.residence_city ? normalizeCityName(pcFb.residence_city) : null,
          checkKpssYear: fbCheckKy,
          profile: profile,
          userAge: opts.userAge,
          userGender: opts.userGender,
          refDateIso: fbRefIso,
          examDateIso: opts.jobExamDateIso || null,
          rowGender: (reqGender === "erkek" || reqGender === "kadin") ? reqGender : null
        });
        var fbGateMap = {
          age: ["G6", "Yaş Şartı"],
          height_weight: ["G6", "Boy & Kilo Şartı"],
          military: ["G6", "Askerlik Şartı"],
          residence: ["G2", "İkamet Şartı"],
          kpss_year: ["G5", "KPSS Sınav Yılı"],
          experience: ["G8", "Mesleki Tecrübe"]
        };
        fbPc.fails.forEach(function (pair) {
          var fg = fbGateMap[pair[0]] || ["G6", "Kişisel Şart"];
          addFail(fg[0], fg[1], pair[1], pair[0]);
        });
        fbPc.warns.forEach(function (wMsg) { fbWarnings.push(wMsg); });
        fbPc.warnChecks.forEach(function (wc) { addWarn(wc[0], wc[1], wc[2]); });
      }
      if (opts.jobDateVerified === false) {
        var dNoteFb = "Başvuru tarihleri resmî PDF'den doğrulanamadı; kılavuzdan son günü teyit edin.";
        if (fbWarnings.indexOf(dNoteFb) === -1) fbWarnings.push(dNoteFb);
      }
    }

    var hardG1G7Failed = checks.some(function (c) { return c.state === "FAIL"; });

    // --- G8: Sertifikalar (6xxx) & YDS (71xx) ---
    var missingCerts = [];
    var missingDil = null;
    var has6225Exemption = Boolean(profile.has_6225_transcript_exemption) ||
      Array.from(userDepts).some(function (c) { return CERT_6225_EXEMPT_SET.has(c); });

    certsRequired.forEach(function (certItem) {
      var cc = (typeof certItem === "object" && certItem !== null) ? certItem.code : String(certItem);
      if (userCerts.has(cc)) return;
      if (cc === "6225" && has6225Exemption) {
        reasons.push("6225 Bilgisayar şartı bilişim bölümü / transkript muafiyeti ile karşılandı");
        return;
      }
      if (missingCerts.indexOf(cc) === -1) missingCerts.push(cc);
    });

    var reqYdsLevel = ydsReq.required ? ydsReq.min_level : null;
    if (reqYdsLevel) {
      if ((YDS_LEVEL_ORDER[opts.userYdsLevel] || 0) < (YDS_LEVEL_ORDER[reqYdsLevel] || 0)) {
        missingDil = reqYdsLevel;
      }
    }

    var gapCount = missingCerts.length + (missingDil ? 1 : 0);
    if (gapCount === 0) {
      addPass("G8", "Belge & Yabancı Dil", "İstenen sertifika ve yabancı dil şartları eksiksiz");
    } else {
      var gapParts = [];
      if (missingCerts.length) gapParts.push("Eksik belge: " + missingCerts.join(", "));
      if (missingDil) gapParts.push("Eksik dil: YDS " + missingDil + " düzeyi");
      addFail("G8", "Belge & Yabancı Dil", gapParts.join(" / "), missingCerts.length ? "certs" : "yds");
    }

    if (cityMatched) reasons.push("Tercih ettiğiniz şehir (" + opts.recCityDisplay + ") ile uyumlu");

    // v3.0 Rejim, Kanal, Özel Şartlar & Piyasa Taban Puan Konumu
    var isKuraMode = (track === "ISKUR_4D_KURA") || (track !== "OZEL_SINAV" && (isKpssFree || recScoreType === "KPSS_SIZ"));
    var employmentRegime = reqV2.employment_regime || resolveEmploymentRegime(track, is4b, "");
    var applicationChannel = reqV2.application_channel || (track === "ISKUR_4D_KURA" ? "iskur" : (track === "OZEL_SINAV" ? "osym_ais" : "kurum_web"));
    var specialConditions = Array.isArray(reqV2.special_conditions) ? reqV2.special_conditions.slice() : [];
    var marketRoleKey = (reqV2.market_role_key !== undefined) ? reqV2.market_role_key : null;
    if (marketRoleKey === null && (track === "KPSS_B_MERKEZI" || track === "KPSS_B_4B" || track === "BILISIM_375" || track === "KPSS_A_KARIYER")) {
      marketRoleKey = resolveMarketRoleKey(track, "", specificDepts.length > 0);
    }
    var mkt = computeMarketPosition(opts.isActiveJob, confidence, track, isKuraMode, recMinScore, marketRoleKey, kpssStatus.user_score);

    var emptyPosMeta = {
      pdf_verified: pdfVerified,
      pdf_summary: pdfSummary,
      verification_level: "GUIDE_REQUIRED",
      manual_verify_items: fbWarnings,
      matched_positions: [],
      near_miss_positions: [],
      rejected_positions: [],
      all_positions: []
    };

    // 1. G1-G7 FAIL -> ELIMINATED
    if (hardG1G7Failed) {
      return Object.assign({
        bucket: "ELIMINATED",
        eligible: false,
        near_miss: false,
        needs_guide_verification: false,
        score: 0,
        potential_score: 0,
        score_delta: scoreDelta,
        score_breakdown: {},
        band: "Uygun Değil",
        probability: "Uygun Değil",
        estimated_cutoff: mkt.estimated_cutoff,
        market_band: mkt.market_band,
        employment_regime: employmentRegime,
        application_channel: applicationChannel,
        special_conditions: specialConditions,
        checks: checks,
        reasons: [],
        blockers: blockers,
        primary_blocker: blockers.length ? blockers[0] : null,
        blocker_category: firstBlockerCategory,
        missing_certs: missingCerts,
        missing_dil: missingDil,
        city_matched: cityMatched
      }, emptyPosMeta, { manual_verify_items: [] });
    }

    // 2. Altın Sıfır-Halüsinasyon Dürüstlük Kapısı + Opak Resmi Gazete -> VERIFY_GUIDE
    var hasExplicitWildcard = (recDepts || []).some(function (c) { return c === "2001" || c === "3001" || c === "4001"; });
    var needsUnverifiedGuide = opts.isActiveJob &&
      !pdfVerified &&
      positions.length === 0 &&
      (track === "KPSS_B_MERKEZI" || track === "KPSS_B_4B") &&
      specificDepts.length === 0 &&
      !hasExplicitWildcard;

    if (opts.isActiveJob && (confidence === "low" || needsUnverifiedGuide)) {
      var vgScore = SCORING_WEIGHTS_V2.verify_guide_base;
      var cBonus = cityMatched ? 8 : (isNationwide ? 4 : 0);
      vgScore = Math.min(SCORING_WEIGHTS_V2.verify_guide_cap, vgScore + cBonus);
      var vgNote = needsUnverifiedGuide
        ? "Resmî PDF nitelik tablosu henüz ayrıştırılamadı; bölüm ve özel şartlar için ilan kılavuzunu incelemeniz gerekir."
        : "İlan başlığında kadro/bölüm ayrıntısı yer almıyor; resmi PDF kılavuz incelenmelidir";
      addWarn("G4", "Kılavuz Doğrulaması", vgNote);
      return Object.assign({
        bucket: "VERIFY_GUIDE",
        eligible: false,
        near_miss: false,
        needs_guide_verification: true,
        score: vgScore,
        potential_score: vgScore,
        score_delta: scoreDelta,
        score_breakdown: { base: SCORING_WEIGHTS_V2.verify_guide_base, city_bonus: cBonus, cap: SCORING_WEIGHTS_V2.verify_guide_cap },
        band: "Kılavuz İncelenmeli",
        probability: "Kılavuz İncelenmeli",
        estimated_cutoff: null,
        market_band: "Kılavuzda",
        employment_regime: employmentRegime,
        application_channel: applicationChannel,
        special_conditions: specialConditions,
        checks: checks,
        reasons: [
          needsUnverifiedGuide
            ? vgNote
            : "Resmi kurum duyurusu — kadro ve nitelik kodları için resmi kılavuz PDF incelenmelidir"
        ],
        blockers: [],
        primary_blocker: null,
        blocker_category: null,
        missing_certs: missingCerts,
        missing_dil: missingDil,
        city_matched: cityMatched
      }, emptyPosMeta);
    }

    // 3. Monotonik toplamsal skor + kulvar tavanları
    var w = SCORING_WEIGHTS_V2;
    var sb = computeScoreAndBand({
      isActiveJob: opts.isActiveJob,
      track: track,
      confidence: confidence,
      isKuraMode: isKuraMode,
      isPilot: Boolean(reqV2.is_pilot),
      hasInterview: Boolean(reqV2.has_interview),
      specificDeptMatched: specificDeptMatched,
      scoreDelta: scoreDelta,
      userScore: kpssStatus.user_score,
      cityMatched: cityMatched,
      isNationwide: isNationwide,
      hasCerts: certsRequired.length > 0,
      gapCount: gapCount,
      quotaVal: Number(opts.quotaVal || 0)
    });
    var potentialScore = sb.potential_score;
    var scoreBreakdown = sb.score_breakdown;

    // 4. ELIGIBLE
    if (gapCount === 0) {
      return Object.assign({
        bucket: "ELIGIBLE",
        eligible: true,
        near_miss: false,
        needs_guide_verification: false,
        score: potentialScore,
        potential_score: potentialScore,
        score_delta: scoreDelta,
        score_breakdown: scoreBreakdown,
        band: sb.band,
        probability: sb.probability,
        estimated_cutoff: mkt.estimated_cutoff,
        market_band: mkt.market_band,
        employment_regime: employmentRegime,
        application_channel: applicationChannel,
        special_conditions: specialConditions,
        checks: checks,
        reasons: reasons,
        blockers: [],
        primary_blocker: null,
        blocker_category: null,
        missing_certs: [],
        missing_dil: null,
        city_matched: cityMatched
      }, emptyPosMeta);
    }

    // 5. NEAR_MISS (G1-G7 PASS + 1..2 gaps)
    if (gapCount >= 1 && gapCount <= 2 && (scoreDelta === null || scoreDelta >= -1.0)) {
      var rawNm = Math.max(10, potentialScore - w.near_miss_gap_penalty * gapCount);
      var nmScore = Math.max(5, Math.min(potentialScore - 1, rawNm));
      return Object.assign({
        bucket: "NEAR_MISS",
        eligible: false,
        near_miss: true,
        needs_guide_verification: false,
        score: nmScore,
        potential_score: potentialScore,
        score_delta: scoreDelta,
        score_breakdown: scoreBreakdown,
        band: "Kıl Payı",
        probability: "Kıl Payı",
        estimated_cutoff: mkt.estimated_cutoff,
        market_band: mkt.market_band,
        employment_regime: employmentRegime,
        application_channel: applicationChannel,
        special_conditions: specialConditions,
        checks: checks,
        reasons: reasons,
        blockers: blockers,
        primary_blocker: blockers.length ? blockers[0] : null,
        blocker_category: firstBlockerCategory,
        missing_certs: missingCerts,
        missing_dil: missingDil,
        city_matched: cityMatched
      }, emptyPosMeta);
    }

    // 6. ELIMINATED (3+ gaps)
    return Object.assign({
      bucket: "ELIMINATED",
      eligible: false,
      near_miss: false,
      needs_guide_verification: false,
      score: 0,
      potential_score: potentialScore,
      score_delta: scoreDelta,
      score_breakdown: scoreBreakdown,
      band: "Uygun Değil",
      probability: "Uygun Değil",
      estimated_cutoff: mkt.estimated_cutoff,
      market_band: mkt.market_band,
      employment_regime: employmentRegime,
      application_channel: applicationChannel,
      special_conditions: specialConditions,
      checks: checks,
      reasons: [],
      blockers: blockers,
      primary_blocker: blockers.length ? blockers[0] : null,
      blocker_category: firstBlockerCategory,
      missing_certs: missingCerts,
      missing_dil: missingDil,
      city_matched: cityMatched
    }, emptyPosMeta, { manual_verify_items: [] });
  }

  function buildHistoricalReqV2(hp) {
    if (_HIST_REQ_CACHE && hp && typeof hp === "object" && _HIST_REQ_CACHE.has(hp)) {
      return _HIST_REQ_CACHE.get(hp);
    }
    var edus = (hp.education_levels && hp.education_levels.length) ? hp.education_levels : [hp.education_level || "lisans"];
    var st = hp.score_type || "P3";
    var isKura = st === "KPSS_SIZ" || hp.placement_type === "iskur_kura";
    var track = isKura ? "ISKUR_4D_KURA" : (hp.placement_type === "aciktan_4b" ? "KPSS_B_4B" : "KPSS_B_MERKEZI");
    var scoreByEdu = {};
    var deptByEdu = {};
    var allDepts = hp.required_dept_codes || [];

    edus.forEach(function (e) {
      scoreByEdu[e] = {
        score_type: isKura ? "KPSS_SIZ" : (EDU_TO_SCORE_TYPE[e] || st),
        min_baraj: isKura ? null : hp.min_score
      };
      var prefix = e === "ortaogretim" ? "2" : (e === "onlisans" ? "3" : (e === "lisans" ? "4" : ""));
      var lvlDepts = allDepts.filter(function (c) { return prefix && String(c).indexOf(prefix) === 0; });
      deptByEdu[e] = lvlDepts.length ? lvlDepts : (isKura ? [] : allDepts.slice());
    });

    var certsRequired = (hp.required_cert_codes || []).map(function (cc) {
      if (cc === "6225") {
        return { code: "6225", optional_by_transcript: true, exempt_dept_codes: CERT_6225_EXEMPT_DEPT_CODES.slice() };
      }
      return { code: cc, optional_by_transcript: false, exempt_dept_codes: [] };
    });

    var minYds = hp.min_yds_level || null;
    var cityRes = extractCitiesFromTexts(hp.city || "", hp.institution || "", hp.title || "");
    var instNorm = normalizeTr(hp.institution || "");
    var roleText = normalizeTr((hp.title || "") + " " + (hp.notes || ""));
    var hasInterview = track === "KPSS_B_4B";
    var employmentRegime = resolveEmploymentRegime(track, track === "KPSS_B_4B", instNorm);
    var ptype = hp.placement_type || "";
    var applicationChannel;
    if (ptype === "merkezi") {
      applicationChannel = "osym_ais";
    } else if (isKura || ptype === "iskur_kura") {
      applicationChannel = "iskur";
    } else {
      applicationChannel = resolveApplicationChannel(track, false, "", "", instNorm, roleText);
    }
    var specialConditions = extractSpecialConditions(track, roleText, hasInterview);
    var hasSpec = allDepts.some(function (c) { return c !== "2001" && c !== "3001" && c !== "4001"; });
    var marketRoleKey = resolveMarketRoleKey(track, roleText, hasSpec);

    var reqObj = {
      track: track,
      institution_sector: "devlet",
      confidence: "high",
      is_non_recruitment: false,
      is_tus_dus: false,
      is_pilot: false,
      employment_regime: employmentRegime,
      application_channel: applicationChannel,
      special_conditions: specialConditions,
      market_role_key: marketRoleKey,
      education_allowed: edus,
      score_by_edu: scoreByEdu,
      dept_by_edu: deptByEdu,
      certs_required: certsRequired,
      yds: { required: Boolean(minYds), min_level: minYds, min_score: minYds ? (YDS_CODE_TO_SCORE[YDS_LEVEL_TO_CODE[minYds]] || null) : null },
      age_rule: { max_age: hp.max_age || null, min_age: null, basis: "jan1" },
      gender: null,
      is_4b: track === "KPSS_B_4B",
      has_interview: hasInterview,
      cities: cityRes.cities,
      is_nationwide: cityRes.is_nationwide
    };
    if (_HIST_REQ_CACHE && hp && typeof hp === "object") {
      _HIST_REQ_CACHE.set(hp, reqObj);
    }
    return reqObj;
  }

  function resolveUserDeptCodes(profile, effEdu, osymCodes) {
    var codeById = {};
    (osymCodes || []).forEach(function (c) { codeById[c.code] = c; });
    var depts = new Set();

    (profile.dept_osym_codes || []).forEach(function (rawC) {
      var c = String(rawC || "").trim();
      if (!c) return;
      var info = codeById[c];
      if (info && info.category === "mezuniyet") {
        if (info.education_level === "tum" || info.education_level === effEdu) depts.add(c);
      } else if (effEdu === "ortaogretim" && c.indexOf("2") === 0) {
        depts.add(c);
      } else if (effEdu === "onlisans" && c.indexOf("3") === 0) {
        depts.add(c);
      } else if (effEdu === "lisans" && c.indexOf("4") === 0) {
        depts.add(c);
      }
    });

    if (profile.department_text) {
      mapTextToOsymCodes(profile.department_text, effEdu, "mezuniyet", osymCodes).forEach(function (c) {
        depts.add(c);
      });
    }

    if (GENERIC_EDU_CODE[effEdu]) depts.add(GENERIC_EDU_CODE[effEdu]);
    return depts;
  }

  function resolveUserCertCodes(profile, osymCodes) {
    var certs = new Set();
    (profile.cert_osym_codes || []).forEach(function (c) {
      var s = String(c || "").trim();
      if (s) certs.add(s);
    });
    if (profile.certificates_text) {
      mapTextToOsymCodes(profile.certificates_text, null, "sertifika", osymCodes).forEach(function (c) {
        certs.add(c);
      });
    }
    return expandCertImplications(certs);
  }

  function buildRoadmap(ctx) {
    var immediate = [];
    var medium = [];
    var longTerm = [];
    if (ctx.eduNote) immediate.push(ctx.eduNote);

    var kCode = ctx.kpssStatus.code;
    var isUsable = Boolean(ctx.kpssStatus.is_usable);
    var tierCode = "";
    var tier = "";

    if (!isUsable || ctx.userScore === null) {
      tierCode = "NO_KPSS_OR_EXPIRED";
      tier = "KPSS Puanı Yok / Süresi Dolmuş (KPSS'siz & Hazırlık Modu)";
      immediate.push("Öncelikle İŞKUR Sürekli İşçi / Noter Kurası (Sağlık Bakanlığı, OGM, MEB) ve belediye şirketlerinin KPSS'siz ilanlarına başvurun.");
      medium.push("Bir sonraki KPSS dönemi için (özellikle çift yıllarda Genel Bütçe alımları yoğunlaşır) haftalık deneme takvimine başlayın.");
    } else if (ctx.userScore >= 83) {
      tierCode = "HIGH_SCORE";
      tier = "Yüksek Puan Segmenti (" + ctx.scoreType + ": " + ctx.userScore.toFixed(2) + " — Doğrudan Merkezi & Uzmanlık)";
      immediate.push("ÖSYM merkezi atamalarında branş ve genel kadroları (" + (GENERIC_EDU_CODE[ctx.effEdu] || "") + ") ilk sıraya yazın; aktif 4/B ilanı başvurularını paralel yürütün.");
      if (ctx.certImpact.some(function (x) { return x.code === "6225"; })) {
        immediate.push("Merkezi VHKİ ve Bilgisayar İşletmeni kadrolarını açmak için 6225 Bilgisayar Sertifikası edinin (mevcut puanınızla doğrudan yerleşebilirsiniz).");
      }
      medium.push("YDS puanınızı 70+ (C düzeyi) bandına taşıyarak KİT, uzman yardımcılığı ve sözleşmeli bilişim kadrolarındaki maaş/kadro havuzunu genişletin.");
    } else if (ctx.userScore >= 70) {
      tierCode = "COMPETITIVE_SCORE";
      tier = "Sınırda / Rekabetçi Segment (" + ctx.scoreType + ": " + ctx.userScore.toFixed(2) + " — Açıktan 4/B & Belgeli Avantaj)";
      immediate.push("Merkezi atama tabanları 82+ seyrettiği için puanınızı asıl değerlendireceğiniz Adalet Bakanlığı (İKM/Zabıt Katibi), KYK, Sağlık/Üniversite 4/B alımlarına odaklanın.");
      medium.push("Mülakatsız üniversite 4/B ilanlarında ek belge şartlı (6225, 6217, 6519) kadrolarda taban puanlar 68–76 bandına düştüğü için belge portföyünüzü güçlendirin.");
    } else {
      tierCode = "SUPPORT_AND_KURA";
      tier = "Destek & Açıktan / Kura Segmenti (" + ctx.scoreType + ": " + ctx.userScore.toFixed(2) + ")";
      immediate.push("Merkezi atama yerine taban puanı düşük seyreden 4/B Destek Personeli, Güvenlik (6217 ÖGG), Şoför/İtfaiye (6519/6551+SRC) ve KPSS'siz İŞKUR kura ilanlarına yoğunlaşın.");
      medium.push("Bir yandan mevcut ek belgelerle alımlara katılırken diğer yandan sıradaki KPSS sınavıyla puanı 78+ bandına taşımayı hedefleyin.");
    }

    if (kCode === "ASSUMED_VALID_NO_DATE") {
      immediate.push("Hatırlatma: KPSS sınav tarihinizi profilinize girerek 2 yıllık yasal geçerlilik geri sayımını kesinleştirin.");
    } else if (kCode === "EXPIRING_SOON") {
      immediate.push("Acil Zamanlama Uyarısı: KPSS puanınızın geçerliliği " + ctx.kpssStatus.days_left + " gün içinde doluyor (" + ctx.kpssStatus.expires_on + "). Açılan tüm 4/B ve merkezi tercihlere gecikmeden başvurun.");
    }

    ctx.certImpact.slice(0, 2).forEach(function (ci) {
      immediate.push("Kıl Payı Fırsat Önceliği: " + ci.code + " (" + ci.title + ") belgesini (~" + ci.weeks + " hafta, " + ci.source + ") alarak doğrudan +" + ci.unlocked_count + " yeni kadro/fırsatı erişilebilir kılın.");
    });

    var highActive = ctx.activeMatches.filter(function (m) { return m.band === "Yüksek Uyum"; }).length;
    longTerm.push("Şu an " + ctx.activeMatches.length + " net uygun ilana (" + highActive + " Yüksek Uyum), " + ctx.verifyGuideJobs.length + " kılavuz inceleme duyurusuna ve " + ctx.histMatches.length + " geçmiş kadro referansına eşleştiniz.");

    var fallbacks = [];
    if (ctx.activeMatches.length < 5 || !isUsable || (ctx.userScore !== null && ctx.userScore < 70)) {
      fallbacks.push({
        channel: "İŞKUR Sürekli İşçi & Noter Kurası",
        title: "KPSS Şartsız Sağlık Bakanlığı / OGM / MEB Kuraları",
        desc: "KPSS puanından bağımsız olarak ikamet ve belge/kura şartıyla yılda 35.000+ kadro açılır."
      });
      fallbacks.push({
        channel: "4/B Sözleşmeli Destek & Güvenlik",
        title: "Üniversite ve KYK 4/B İlanları",
        desc: "6225 (Bilgisayar), 6217 (ÖGG) ve 6519/6555 (Ehliyet+SRC) belgeleriyle taban puanlar 60–72 bandına iner."
      });
      fallbacks.push({
        channel: "Hızlı Belge Kazanım Planı",
        title: "6225 Bilgisayar Sertifikası veya 6217 ÖGG Kimliği",
        desc: "4–5 haftada alabileceğiniz resmi belgelerle puanınız sınırda olsa bile özel nitelikli alımlarda avantaj elde edin."
      });
    }

    return {
      tier_code: tierCode,
      tier_title: tier,
      steps_30d: immediate,
      steps_90d: medium.length ? medium : ["Sektörel ÖSYM nitelik kodlarınıza uygun 4/B kurum ilanlarını düzenli takip edin."],
      steps_180d: longTerm,
      target_channels: ["ÖSYM Merkezi Tercih", "Kariyer Kapısı (4/B)", "Üniversite 4/B İlanları", "İŞKUR Kamu / Noter Kurası"],
      fallback_recommendations: fallbacks,
      exam_tracks: EXAM_TRACK_REGISTRY
    };
  }

  function attachNearMissCoaching(nearMissJobs, codeById, actionGuides) {
    var activeNmReqSets = [];
    nearMissJobs.forEach(function (nm) {
      if (nm.source_kind === "active_job") {
        var rs = new Set(nm.missing_certs || []);
        if (nm.missing_dil) rs.add(YDS_LEVEL_TO_CODE[nm.missing_dil] || "7101");
        activeNmReqSets.push(rs);
      }
    });

    nearMissJobs.forEach(function (nm) {
      var reqCodes = (nm.missing_certs || []).slice();
      var md = nm.missing_dil || null;
      if (md) {
        var dcode = YDS_LEVEL_TO_CODE[md] || "7101";
        if (reqCodes.indexOf(dcode) === -1) reqCodes.push(dcode);
      }

      var guides = [];
      var shortNames = [];
      reqCodes.forEach(function (code) {
        var info = codeById[code] || {};
        var g = (actionGuides && typeof actionGuides === "object") ? actionGuides[code] : null;
        var name = info.title || ((String(code).indexOf("71") === 0 && md) ? ("YDS / YÖKDİL " + md + " Düzeyi") : ("ÖSYM " + code + " Belgesi"));
        shortNames.push(CERT_SHORT_LABELS[code] || name);
        if (g && typeof g === "object") {
          guides.push({
            code: code,
            name: name,
            weeks: parseInt(g.weeks || info.acquire_time_weeks || 4, 10),
            cost_band: g.cost_band || "Kuruma göre değişir",
            authority: g.authority || info.acquire_source || "Yetkili Kurum",
            steps: Array.isArray(g.steps) ? g.steps.slice() : [],
            tip: g.tip || ""
          });
        } else {
          guides.push({
            code: code,
            name: name,
            weeks: parseInt(info.acquire_time_weeks || (String(code).indexOf("71") === 0 ? 12 : 4), 10),
            cost_band: "Kuruma göre değişir",
            authority: info.acquire_source || "Yetkili Kurum / MEB / ÖSYM",
            steps: [
              "Resmî ilan kılavuzundaki " + code + " nitelik kodu koşullarını kontrol edin.",
              (info.acquire_source || "Yetkili kurum") + " üzerinden başvuru/eğitim takvimini inceleyip barkodlu belgenizi e-Devlet'e işletin."
            ],
            tip: info.description || "Belge son başvuru tarihinden önce resmen tescillenmiş olmalıdır."
          });
        }
      });

      var acquireWeeks = guides.length ? guides.reduce(function (mx, g) { return Math.max(mx, g.weeks); }, 0) : 4;
      var daysLeft = (nm.source_kind === "active_job" && nm.days_to_end !== undefined) ? nm.days_to_end : null;
      var unlock90dCount = 0;
      activeNmReqSets.forEach(function (rs) {
        for (var i = 0; i < reqCodes.length; i++) {
          if (rs.has(reqCodes[i])) {
            unlock90dCount += 1;
            break;
          }
        }
      });
      var reqLabel = shortNames.length ? shortNames.join(" + ") : "eksik belge";

      var canMakeDeadline, urgencyBadge, headline, advice;
      if (daysLeft === null) {
        canMakeDeadline = null;
        urgencyBadge = "📋 Süre belirsiz — hızlı başla";
        headline = reqLabel + " (~" + acquireWeeks + " hafta) ile bu kadro grubuna hazır olun";
        advice = "Başvuru kapanış tarihi kesinleşmemiş/dönemsel olan bu kadro için ortalama " + acquireWeeks + " haftalık " +
          reqLabel + " sürecine şimdiden başlamanız, yeni ilan açıldığında doğrudan başvurmanızı sağlar.";
      } else if (daysLeft >= acquireWeeks * 7) {
        canMakeDeadline = true;
        urgencyBadge = "⏳ Bu ilana yetişebilir";
        headline = reqLabel + " (~" + acquireWeeks + " hafta) — son başvuruya " + daysLeft + " gün var, yetişebilir!";
        advice = "Tüm ana şartları sağlıyorsunuz; yalnızca " + reqLabel + " eksik. Süreç ortalama " + acquireWeeks + " hafta " +
          "sürdüğü için hemen başlarsanız bu ilana yetişme şansınız var ve toplam " + unlock90dCount + " aktif kıl payı ilan sizin için açılır.";
      } else {
        canMakeDeadline = false;
        urgencyBadge = "🎯 Sonraki alıma hazırlık";
        headline = "Bu ilana (" + daysLeft + " gün) yetişmez — ama " + reqLabel + " sonraki alımların kilidini açar";
        advice = reqLabel + " edinme süresi ortalama " + acquireWeeks + " hafta (" + (acquireWeeks * 7) + " gün) olduğundan " + daysLeft + " gün kalan bu ilana " +
          "yetişmesi gerçekçi değildir. Ancak şimdi sürece başlarsanız önümüzdeki 90 günde açılacak benzer ilanlarda ve mevcut " + unlock90dCount + " aktif kıl payı ilanda doğrudan aday olursunuz.";
      }

      nm.coaching = {
        can_make_deadline: canMakeDeadline,
        days_left: daysLeft,
        acquire_weeks: acquireWeeks,
        urgency_badge: urgencyBadge,
        unlock_90d_count: unlock90dCount,
        headline: headline,
        advice: advice,
        guides: guides
      };
    });
  }

  function buildProfileCoaching(ctx) {
    var eduLbl = EDU_LABELS[ctx.effEdu] || ctx.effEdu;
    var genericCode = GENERIC_EDU_CODE[ctx.effEdu] || "";
    var verifiedCount = ctx.activeMatches.length;
    var nearMissCount = ctx.nearMissJobs.length;
    var verifyGuideCount = ctx.verifyGuideJobs.length;
    var urgentDeadlineCount = ctx.activeMatches.filter(function (m) {
      return m.days_to_end !== undefined && m.days_to_end !== null && m.days_to_end >= 0 && m.days_to_end <= 3;
    }).length;
    var isUsable = Boolean(ctx.kpssStatus.is_usable);
    var userScore = ctx.userScore;
    var scoreType = ctx.scoreType;

    var headline, scoreDiagnosis;
    if (!isUsable || userScore === null) {
      headline = eduLbl + " profilinizde geçerli KPSS puanı görünmüyor; şu an " + verifiedCount + " net uygun " +
        "(KPSS'siz/kura) ilan ve " + verifyGuideCount + " kılavuz incelenmesi gereken ilan var.";
      scoreDiagnosis = "Geçerli bir KPSS puanı olmadan merkezi (4/A) ve çoğu 4/B alımlara başvurulamaz. " +
        "Kısa vadede İŞKUR 4/D sürekli işçi / noter kuraları ile belediye şirket alımlarına odaklanırken, " +
        "bir sonraki çift yıl KPSS sınavına hazırlanmanız en rasyonel yoldur.";
    } else if (userScore < 60.0) {
      headline = eduLbl + " (" + scoreType + ": " + userScore.toFixed(2) + ") puanınız birçok kurumun 60–70 yasal barajının altında; " +
        verifiedCount + " net uygun ve " + nearMissCount + " kıl payı fırsat tespit edildi.";
      scoreDiagnosis = userScore.toFixed(2) + " puanla merkezi atama (" + (genericCode || eduLbl) + ") veya 60+ barajlı belediye/4-B ilanlarının " +
        "çoğunda baraj engeline takılırsınız. Gerçekçi odak: KPSS şartsız İŞKUR 4/D noter kuraları, " +
        "özel belge (ÖGG 6217 / Ehliyet+SRC) destekli alımlar ve bir sonraki KPSS'de puanı en az 72+ bandına çıkarmaktır.";
    } else if (userScore < 72.0) {
      headline = eduLbl + " (" + scoreType + ": " + userScore.toFixed(2) + ") sınırda puan bandındasınız: " + verifiedCount + " doğrulanmış uygun ilan, " +
        nearMissCount + " kıl payı fırsat ve " + verifyGuideCount + " kılavuz inceleme ilanı bulundu.";
      scoreDiagnosis = "Açık konuşalım: " + scoreType + " " + userScore.toFixed(2) + " ile ÖSYM merkezi atamalardaki genel " + (genericCode || "3001/4001") +
        " kadrolarında (tabanlar genelde 82–86+ bandında) yerleşme şansı düşüktür. Asıl gerçekçi kulvarınız " +
        "60–65 barajlı belediye/kurum 4/B sözleşmeli alımları, zabıta/itfaiye/destek kadroları, " +
        "özel sertifika (6225 Bilgisayar, 6217 ÖGG, 6519/6551 Ehliyet) ile rekabetin düştüğü ilanlar ve KPSS şartsız İŞKUR 4/D kuralarıdır.";
    } else if (userScore < 82.0) {
      headline = eduLbl + " (" + scoreType + ": " + userScore.toFixed(2) + ") rekabetçi 4/B bandındasınız: " + verifiedCount + " doğrulanmış uygun ilan " +
        "ve " + nearMissCount + " kıl payı fırsat listelendi.";
      scoreDiagnosis = scoreType + " " + userScore.toFixed(2) + " puanı merkezi genel " + (genericCode || "3001/4001") + " kadroları için hâlâ sınırda kalsa da " +
        "(merkezi genel ~82–85), bakanlık/üniversite 4/B sözleşmeli, Adalet Bakanlığı (70+ baraj), belediye ve sertifikalı " +
        "(6225/6217/6519) alımlarda doğrudan şans üretir. Branş kodunuzun açtığı alımlarda ise taban puan avantajı yakalayabilirsiniz.";
    } else {
      headline = eduLbl + " (" + scoreType + ": " + userScore.toFixed(2) + ") güçlü yerleştirme bandındasınız: " + verifiedCount + " doğrulanmış uygun ilan " +
        "ve " + nearMissCount + " kıl payı fırsat var.";
      scoreDiagnosis = scoreType + " " + userScore.toFixed(2) + " puanıyla hem ÖSYM merkezi atamalarında (mülakatsız 4/A ve 399 KİT) " +
        "hem de 4/B sözleşmeli alımlarda güçlü bir konumdasınız. 6225/YDS gibi kaldıraç belgeleri tamamlayarak " +
        "daha yüksek maaşlı ve düşük rekabetli kadroları hedefleyebilirsiniz.";
    }

    var deptNorm = normalizeTr((ctx.profile && ctx.profile.department_text) || "");
    var deptTokens = new Set(deptNorm.match(/[a-z0-9]+/g) || []);
    var langKws = ["ingilizce", "cevirmen", "tercuman", "almanca", "fransizca", "rusca", "ispanyolca", "arapca", "dilbilim", "mutercim", "yabanci dil"];
    var hasLangCode = Array.from(ctx.userDepts).some(function (c) { return LANG_DEPT_CODES.has(c); });
    var isLangDept = hasLangCode || hasAny(deptNorm, langKws) || ((deptTokens.has("dil") || deptTokens.has("dili")) && !deptTokens.has("turk"));
    var userYdsNum = ctx.userYdsNum;
    var hasStrongYds = userYdsNum !== null && userYdsNum >= 60.0;

    var languageAdvantage = null;
    if (isLangDept && ctx.effEdu === "onlisans") {
      if (userYdsNum === null || userYdsNum < 70.0) {
        languageAdvantage = "Yabancı dil / çevirmenlik altyapınız çok değerli bir kaldıraçtır. Ön Lisans 3163 kodu doğrudan az ilan açsa da " +
          "YDS/e-YDS'den 70+ (C düzeyi) alarak dil şartlı 4/B ve KİT kadrolarında öne geçebilir; DGS ile Mütercim-Tercümanlık (4155) " +
          "veya İngiliz Dili (4135) lisansına tamamlayarak bakanlık, Dışişleri ve uluslararası kuruluş kadrolarının kapısını açabilirsiniz.";
      } else {
        languageAdvantage = "Yabancı dil / çevirmenlik eğitiminiz ve " + Math.trunc(userYdsNum) + "+ YDS puanınız nadir bir avantaj sağlıyor. " +
          "Dil şartlı sözleşmeli 4/B, turizm/dış ilişkiler ve KİT kadrolarında rakiplerinizin büyük bölümü elenirken; " +
          "DGS ile lisans tamamlama (4155/4135) planıyla kariyer tavanınızı çok daha yukarı taşıyabilirsiniz.";
      }
    } else if (isLangDept) {
      if (userYdsNum === null || userYdsNum < 70.0) {
        languageAdvantage = "Yabancı dil ve çeviri eğitiminiz kamu atamalarında güçlü bir farklılaşma aracıdır. " +
          "YDS/e-YDS 70–80+ (C/B düzeyi) belgesiyle Ticaret Bakanlığı, Dışişleri, Kültür ve Turizm, DHMİ/KİT ve " +
          "Mütercim-Tercümanlık kadrolarında genel 4001 rekabetinden sıyrılabilirsiniz.";
      } else {
        languageAdvantage = "Dil bölümünüz ve " + Math.trunc(userYdsNum) + " YDS puanınız (" + ctx.userYdsLevel + " düzeyi) kamuda doğrudan yüksek maaşlı ve " +
          "düşük rekabetli kadrolara (Mütercim-Tercüman, KİT, AB/Dış İlişkiler Uzman Yrd. ve yabancı dil tazminatı) erişim sağlar.";
      }
    } else if (hasStrongYds && userYdsNum !== null) {
      if (userYdsNum >= 70.0) {
        languageAdvantage = "YDS " + Math.trunc(userYdsNum) + " (" + ctx.userYdsLevel + " düzeyi) puanınız büyük bir rekabet avantajı yaratır. " +
          "DHMİ/TCDD gibi yüksek maaşlı KİT kadroları, 375 KHK Sözleşmeli Bilişim ve bakanlık uzman yardımcılıklarında " +
          "adayların çoğunu eleyen dil barajını şimdiden aşmış durumdasınız.";
      } else {
        languageAdvantage = "YDS " + Math.trunc(userYdsNum) + " (D düzeyi) puanınız TÜİK, TCDD ve birçok 4/B teknik/uzman kadrosunun dil barajını karşılıyor. " +
          "10 puanlık bir artışla 70+ (C düzeyi) bandına çıkmanız halinde KİT ve uzman yardımcılığı havuzunuz ciddi biçimde genişler.";
      }
    }

    var pillars = [];
    if (urgentDeadlineCount > 0) {
      pillars.push({
        title: "Acil Başvuru Takvimi (Son 3 Gün)",
        tag: "ACİL",
        summary: "Şu an şartlarını eksiksiz sağladığınız " + urgentDeadlineCount + " aktif ilanın son başvuru tarihine 3 gün veya daha az kaldı. " +
          "Evraklarınızı (e-Devlet mezuniyet, KPSS sonuç belgesi) hazırlayıp son saat yoğunluğuna bırakmadan başvurun.",
        impact: urgentDeadlineCount + " acil ilan"
      });
    }

    if (ctx.certImpact && ctx.certImpact.length) {
      var rankedCi = ctx.certImpact.slice().sort(function (a, b) {
        var aa = (a.active_unlocked || 0) > 0 ? 0 : 1;
        var ba = (b.active_unlocked || 0) > 0 ? 0 : 1;
        if (aa !== ba) return aa - ba;
        if ((a.active_unlocked || 0) !== (b.active_unlocked || 0)) return (b.active_unlocked || 0) - (a.active_unlocked || 0);
        if ((a.unlocked_count || 0) !== (b.unlocked_count || 0)) return (b.unlocked_count || 0) - (a.unlocked_count || 0);
        if ((a.weeks || 99) !== (b.weeks || 99)) return (a.weeks || 99) - (b.weeks || 99);
        return cmpStr(a.code, b.code);
      });
      var topCi = rankedCi[0];
      var roiScope = (topCi.active_unlocked || 0) > 0
        ? topCi.active_unlocked + " aktif ve toplam " + topCi.unlocked_count + " kıl payı ilanın kilidini açar."
        : "toplam " + topCi.unlocked_count + " kıl payı ilanın ve yeni dönem alımlarının kilidini açar.";
      pillars.push({
        title: "En Yüksek Getirili Belge: " + topCi.code,
        tag: "BELGE ROI",
        summary: topCi.title + " (~" + topCi.weeks + " hafta, " + topCi.source + ") eksikliğini kapatmanız " + roiScope,
        impact: "+" + topCi.unlocked_count + " kadro kilidi"
      });
    }

    if (languageAdvantage !== null) {
      pillars.push({
        title: ctx.effEdu === "onlisans" ? "Yabancı Dil & YDS / DGS Kaldıracı" : "Yabancı Dil & YDS Kaldıracı",
        tag: "DİL AVANTAJI",
        summary: ctx.effEdu === "onlisans"
          ? "Yabancı dil birikiminizi resmî e-YDS (70+ C düzeyi) puanıyla belgelemek ve ön lisans için DGS ile lisans tamamlama (4155/4135) opsiyonunu değerlendirmek, genel puan rekabetinden çıkmanızı sağlar."
          : "YDS/e-YDS puanınızı 70–80+ (C/B düzeyi) bandında tutarak KİT (DHMİ/TCDD), uzman yardımcılığı ve dil tazminatlı kadrolarda rakiplerinizin büyük çoğunluğunu geride bırakabilirsiniz.",
        impact: "Düşük rekabetli dil kadroları"
      });
    }

    if (verifyGuideCount > 0) {
      pillars.push({
        title: "Kılavuz İncelenecek İlanları Kontrol Et",
        tag: "DOĞRULAMA",
        summary: "PDF nitelik tablosu henüz ayrıştırılamamış " + verifyGuideCount + " açık kamu ilanı var; bu ilanları " +
          "'Kılavuz İncelenmeli' sekmesinden açıp bölüm ve puan şartlarını resmî PDF üzerinden hızlıca doğrulayın.",
        impact: verifyGuideCount + " ek ilan havuzu"
      });
    }

    if (userScore !== null && userScore < 75.0) {
      pillars.push({
        title: "KPSS Puan Sıçraması + Paralel 4/B & İŞKUR",
        tag: "PUAN & KANAL",
        summary: "Mevcut " + scoreType + " (" + userScore.toFixed(2) + ") puanıyla 60–65 barajlı 4/B ve İŞKUR 4/D kura başvurularını kaçırmadan yürütürken, " +
          "sıradaki KPSS'de 78+ bandını hedeflemek erişilebilir kadro sayınızı katlar.",
        impact: "+10 puan = 3x–5x kadro"
      });
    } else {
      pillars.push({
        title: "4/A Merkezi + 4/B Sözleşmeli Paralel Takip",
        tag: "ÇİFT KANAL",
        summary: "ÖSYM merkezi tercih dönemlerini (mülakatsız 4/A ve 399 KİT) ana hedef yaparken, " +
          "Kariyer Kapısı ve üniversite 4/B ilanlarını paralel izleyerek boş dönem bırakmayın.",
        impact: "Yıl boyu kesintisiz fırsat"
      });
    }

    pillars.push({
      title: "6225 Bilgisayar & Belge Portföyü",
      tag: "HAZIRLIK",
      summary: "Halk Eğitim (e-Yaygın) üzerinden ücretsiz 6225 Bilgisayar İşletmenliği veya hedef kadronuza uygun " +
        "6217 ÖGG / 6519 Ehliyet belgelerini tamamlamak, puan barajı sınırındaki alımlarda en hızlı farkı yaratır.",
      impact: "4–8 haftada kalıcı avantaj"
    });

    return {
      headline: headline,
      score_diagnosis: scoreDiagnosis,
      language_advantage: languageAdvantage,
      tactical_pillars: pillars.slice(0, 3),
      verified_count: verifiedCount,
      near_miss_count: nearMissCount,
      verify_guide_count: verifyGuideCount,
      urgent_deadline_count: urgentDeadlineCount
    };
  }

  function evaluateAll(profile, activeJobs, historicalPlacements, osymCodes, options) {
    var opts = options || {};
    var refDate = (typeof opts === "string") ? opts : (opts.refDate || opts.ref_date || null);
    var todayUtc = todayTsiUtc(refDate);
    var actionGuides = (typeof opts === "object" && opts !== null)
      ? (opts.coachingActionGuides || (opts.rules && opts.rules.coaching_action_guides) || COACHING_ACTION_GUIDES)
      : COACHING_ACTION_GUIDES;

    var codesList = osymCodes || [];
    var codeById = {};
    codesList.forEach(function (c) { codeById[c.code] = c; });

    var effObj = effectiveEducation(profile || {});
    var effEdu = effObj.edu;
    var kpssStatus = computeKpssStatus(profile || {}, effEdu, todayUtc.iso);
    var expectedScoreType = kpssStatus.score_type;
    var userScore = kpssStatus.user_score;

    var userDepts = resolveUserDeptCodes(profile || {}, effEdu, codesList);
    var userDeptPhrases = parseUserDeptPhrases((profile || {}).department_text);
    var userCerts = resolveUserCertCodes(profile || {}, codesList);
    var userYdsNum = parseOptionalFloat((profile || {}).yds_score);
    var userYdsLevel = ydsScoreToLevel((profile || {}).yds_score);
    var userAge = computeAge(profile || {}, todayUtc);
    var userGender = normalizeTr((profile || {}).gender || "belirtilmedi");

    var rawPrefCities = ((profile || {}).preferred_cities || []).map(normalizeTr).filter(Boolean);
    var wantsAllCities = !rawPrefCities.length || rawPrefCities.some(function (c) { return c.indexOf("turkiye geneli") !== -1; });
    var prefCitiesNorm = [];
    rawPrefCities.forEach(function (pc) {
      if (pc.indexOf("turkiye geneli") !== -1) return;
      var mapped = CITY_ALIASES[pc] || pc;
      if (prefCitiesNorm.indexOf(mapped) === -1) prefCitiesNorm.push(mapped);
    });

    var seenSet = new Set((profile || {}).last_seen_job_ids || []);

    var activeMatches = [];
    var verifyGuideJobs = [];
    var nearMissJobs = [];
    var eliminatedJobs = [];
    var histMatches = [];

    (activeJobs || []).forEach(function (job) {
      var reqV2 = (job && job.req_v2 && typeof job.req_v2 === "object" && job.req_v2.track)
        ? job.req_v2
        : extractJobRequirementsV2(job || {}, codesList).req_v2;

      var urg = computeDateUrgency(job || {}, todayUtc);
      var quotaExactVal = job.is_exact_quota ? parseInt(job.total_positions || 0, 10) : 0;
      var jobKpssFree = reqV2.track === "ISKUR_4D_KURA" || (reqV2.track !== "OZEL_SINAV" && Boolean(job.inferred_is_kpss_free));
      var res = evaluateRecordV2({
        isActiveJob: true,
        reqV2: reqV2,
        isCancellation: Boolean(job.is_cancellation),
        isExpired: urg.is_expired,
        isUpcoming: urg.is_upcoming,
        recCityDisplay: job.city || "Türkiye Geneli",
        profile: profile || {},
        effEdu: effEdu,
        kpssStatus: kpssStatus,
        userDepts: userDepts,
        userCerts: userCerts,
        userYdsLevel: userYdsLevel,
        userAge: userAge,
        userGender: userGender,
        prefCitiesNorm: prefCitiesNorm,
        wantsAllCities: wantsAllCities,
        quotaVal: quotaExactVal,
        osymCodes: codesList,
        codeById: codeById,
        actionGuides: actionGuides,
        userDeptPhrases: userDeptPhrases,
        userYdsNum: userYdsNum,
        jobIsKpssFree: jobKpssFree,
        jobDateVerified: job.date_verified,
        jobExamDateIso: job.exam_date || null
      });

      var recBase = Object.assign({
        source_kind: "active_job",
        id: job.id,
        job_id: job.id,
        institution: job.institution,
        title: job.title,
        position: job.position,
        city: job.city || "Türkiye Geneli",
        quota_display: job.quota_display,
        total_positions: job.total_positions,
        application_start_date: urg.application_start_date,
        application_end_date: urg.application_end_date,
        start_date_str: job.start_date_str || "",
        end_date_str: job.end_date_str || "",
        date_verified: Boolean(job.date_verified),
        application_method: job.application_method || "",
        exam_date_str: job.exam_date_str || "",
        is_upcoming: urg.is_upcoming,
        days_to_end: urg.days_to_end,
        days_to_start: urg.days_to_start,
        urgency_bucket: urg.urgency_bucket,
        is_4b: Boolean(reqV2.is_4b),
        is_kpss_free: jobKpssFree,
        has_interview: Boolean(reqV2.has_interview),
        category: job.category || "",
        category_slug: job.category_slug || "",
        source_name: job.source_name || "",
        has_pdf: Boolean(job.has_pdf),
        pdf_url: job.pdf_url || null,
        detail_url: job.detail_url || null,
        source_url: job.source_url,
        track: reqV2.track,
        institution_sector: reqV2.institution_sector,
        confidence: reqV2.confidence,
        is_new: seenSet.size > 0 && !seenSet.has(job.id) && res.band === "Yüksek Uyum"
      }, res);

      if (res.bucket === "ELIGIBLE") {
        activeMatches.push(recBase);
      } else if (res.bucket === "VERIFY_GUIDE") {
        verifyGuideJobs.push(recBase);
      } else if (res.bucket === "NEAR_MISS") {
        var nmRec = Object.assign({}, recBase, {
          id: "job-" + job.id,
          period: "Güncel Aktif İlan"
        });
        nearMissJobs.push(nmRec);
      } else {
        eliminatedJobs.push(recBase);
      }
    });

    (historicalPlacements || []).forEach(function (hp) {
      var hpReqV2 = buildHistoricalReqV2(hp);
      var res = evaluateRecordV2({
        isActiveJob: false,
        reqV2: hpReqV2,
        isCancellation: false,
        isExpired: false,
        isUpcoming: false,
        recCityDisplay: hp.city || "Türkiye Geneli",
        profile: profile || {},
        effEdu: effEdu,
        kpssStatus: kpssStatus,
        userDepts: userDepts,
        userCerts: userCerts,
        userYdsLevel: userYdsLevel,
        userAge: userAge,
        userGender: userGender,
        prefCitiesNorm: prefCitiesNorm,
        wantsAllCities: wantsAllCities,
        osymCodes: codesList,
        codeById: codeById,
        actionGuides: actionGuides,
        userDeptPhrases: userDeptPhrases,
        userYdsNum: userYdsNum
      });
      var hpRec = Object.assign({ source_kind: "historical" }, hp, {
        track: hpReqV2.track,
        institution_sector: "devlet",
        confidence: "high",
        is_4b: hpReqV2.is_4b
      }, res);

      if (res.bucket === "ELIGIBLE") histMatches.push(hpRec);
      else if (res.bucket === "NEAR_MISS") nearMissJobs.push(hpRec);
    });

    // Deterministik sıralamalar (Python ile %100 birebir aynı)
    activeMatches.sort(function (a, b) { return (b.score - a.score) || cmpStr(a.id, b.id); });
    verifyGuideJobs.sort(function (a, b) { return (b.score - a.score) || cmpStr(a.id, b.id); });
    histMatches.sort(function (a, b) {
      return (b.score - a.score) || ((b.score_delta || 0) - (a.score_delta || 0)) || cmpStr(a.id, b.id);
    });
    nearMissJobs.sort(function (a, b) {
      var ga = (a.missing_certs || []).length + (a.missing_dil ? 1 : 0);
      var gb = (b.missing_certs || []).length + (b.missing_dil ? 1 : 0);
      return (ga - gb) || (b.score - a.score) || cmpStr(a.id, b.id);
    });
    eliminatedJobs.sort(function (a, b) {
      var pa = ELIM_PRIORITY[a.blocker_category || "status"] || 99;
      var pb = ELIM_PRIORITY[b.blocker_category || "status"] || 99;
      return (pa - pb) || cmpStr(a.id, b.id);
    });
    var eliminatedTop = eliminatedJobs.slice(0, 80);

    // v4.0 Kıl Payı "Yetişir mi?" Koçluğu
    attachNearMissCoaching(nearMissJobs, codeById, actionGuides);

    // Birleşik Sertifika + YDS ROI özeti
    var impactMap = {};
    nearMissJobs.forEach(function (nm) {
      var isAct = nm.source_kind === "active_job";
      (nm.missing_certs || []).forEach(function (cc) {
        if (!impactMap[cc]) {
          var info = codeById[cc] || {};
          impactMap[cc] = {
            code: cc,
            kind: "sertifika",
            title: info.title || cc,
            unlocked_count: 0,
            active_unlocked: 0,
            historical_unlocked: 0,
            weeks: guideWeeks(cc, codeById, actionGuides),
            source: info.acquire_source || "Yetkili Kurum"
          };
        }
        impactMap[cc].unlocked_count += 1;
        if (isAct) impactMap[cc].active_unlocked += 1;
        else impactMap[cc].historical_unlocked += 1;
      });
      if (nm.missing_dil) {
        var dcode = YDS_LEVEL_TO_CODE[nm.missing_dil] || "7101";
        if (!impactMap[dcode]) {
          var dinfo = codeById[dcode] || {};
          impactMap[dcode] = {
            code: dcode,
            kind: "dil",
            title: dinfo.title || ("YDS / YÖKDİL " + nm.missing_dil + " Düzeyi"),
            unlocked_count: 0,
            active_unlocked: 0,
            historical_unlocked: 0,
            weeks: guideWeeks(dcode, codeById, actionGuides),
            source: dinfo.acquire_source || "ÖSYM YDS / e-YDS / YÖKDİL"
          };
        }
        impactMap[dcode].unlocked_count += 1;
        if (isAct) impactMap[dcode].active_unlocked += 1;
        else impactMap[dcode].historical_unlocked += 1;
      }
    });

    var certImpact = Object.keys(impactMap).map(function (k) { return impactMap[k]; }).sort(function (a, b) {
      return (b.unlocked_count - a.unlocked_count) || (a.weeks - b.weeks) || cmpStr(a.code, b.code);
    }).slice(0, 8);

    var urgencySummary = { critical_3d: 0, week_7d: 0, upcoming: 0, normal: 0 };
    var trackSummary = { kpss_b: 0, special_exam: 0, kura: 0, other: 0 };
    activeMatches.forEach(function (m) {
      var ub = m.urgency_bucket || "normal";
      if (urgencySummary[ub] !== undefined) urgencySummary[ub] += 1;
      var tr = m.track || "";
      if (tr === "KPSS_A_KARIYER" || tr === "OZEL_SINAV") trackSummary.special_exam += 1;
      else if (tr === "ISKUR_4D_KURA" || m.is_kpss_free) trackSummary.kura += 1;
      else if (tr === "KPSS_B_MERKEZI" || tr === "KPSS_B_4B" || tr === "BILISIM_375") trackSummary.kpss_b += 1;
      else trackSummary.other += 1;
    });

    var roadmap = buildRoadmap({
      effEdu: effEdu,
      eduNote: effObj.note,
      scoreType: expectedScoreType,
      userScore: userScore,
      kpssStatus: kpssStatus,
      activeMatches: activeMatches,
      verifyGuideJobs: verifyGuideJobs,
      histMatches: histMatches,
      nearMissJobs: nearMissJobs,
      certImpact: certImpact
    });

    var profileCoaching = buildProfileCoaching({
      profile: profile || {},
      effEdu: effEdu,
      scoreType: expectedScoreType,
      userScore: userScore,
      kpssStatus: kpssStatus,
      userDepts: userDepts,
      userYdsNum: userYdsNum,
      userYdsLevel: userYdsLevel,
      activeMatches: activeMatches,
      nearMissJobs: nearMissJobs,
      verifyGuideJobs: verifyGuideJobs,
      certImpact: certImpact
    });

    return {
      effective_education: effEdu,
      education_note: effObj.note,
      score_type: expectedScoreType,
      user_score: userScore,
      kpss_status: kpssStatus,
      validity: kpssStatus,
      dept_osym_codes: Array.from(userDepts).sort(cmpStr),
      cert_osym_codes: Array.from(userCerts).sort(cmpStr),
      active_matches: activeMatches,
      eligible_jobs: activeMatches,
      verify_guide_jobs: verifyGuideJobs,
      near_miss_jobs: nearMissJobs,
      near_misses: nearMissJobs,
      eliminated_jobs: eliminatedTop,
      new_high_matches: activeMatches.filter(function (m) { return m.is_new; }),
      historical_matches: histMatches,
      cert_impact_summary: certImpact,
      urgency_summary: urgencySummary,
      track_summary: trackSummary,
      roadmap: roadmap,
      profile_coaching: profileCoaching
    };
  }

  function simulateWhatIf(profile, deltaScore, extraCertCodes, jobs, placements, osymCodes, options) {
    var baseRes = (options && typeof options === "object" && options.baseResult)
      ? options.baseResult
      : evaluateAll(profile, jobs, placements, osymCodes, options);

    var simProfile = Object.assign({}, profile || {});
    var simScores = Object.assign({}, (profile || {}).kpss_scores || {});
    var st = baseRes.score_type;
    var dScore = Number(deltaScore || 0);
    if ((st === "P3" || st === "P93" || st === "P94") && dScore) {
      var cur = Number(simScores[st] || 0);
      simScores[st] = round2(Math.max(0, Math.min(100, cur + dScore)));
    }
    simProfile.kpss_scores = simScores;

    var simCerts = ((profile || {}).cert_osym_codes || []).slice();
    var simYds = Number((profile || {}).yds_score || 0);
    (extraCertCodes || []).forEach(function (ec) {
      var c = String(ec || "").trim();
      if (YDS_CODE_TO_SCORE[c]) {
        if (YDS_CODE_TO_SCORE[c] > simYds) simYds = YDS_CODE_TO_SCORE[c];
      } else if (c && simCerts.indexOf(c) === -1) {
        simCerts.push(c);
      }
    });
    simProfile.cert_osym_codes = simCerts;
    if (simYds > 0) simProfile.yds_score = simYds;

    var simRes = evaluateAll(simProfile, jobs, placements, osymCodes, options);

    var baseActIds = new Set(baseRes.active_matches.map(function (m) { return m.id; }));
    var baseHistIds = new Set(baseRes.historical_matches.map(function (m) { return m.id; }));
    var unlockedAct = simRes.active_matches.filter(function (m) { return !baseActIds.has(m.id); });
    var unlockedHist = simRes.historical_matches.filter(function (m) { return !baseHistIds.has(m.id); });

    var baseHigh = baseRes.active_matches.filter(function (m) { return m.band === "Yüksek Uyum"; }).length;
    var simHigh = simRes.active_matches.filter(function (m) { return m.band === "Yüksek Uyum"; }).length;

    return {
      applied_delta_score: dScore,
      applied_extra_certs: (extraCertCodes || []).slice(),
      baseline: {
        active_count: baseRes.active_matches.length,
        high_count: baseHigh,
        historical_count: baseRes.historical_matches.length,
        near_miss_count: baseRes.near_miss_jobs.length,
        verify_guide_count: baseRes.verify_guide_jobs.length
      },
      simulated: {
        active_count: simRes.active_matches.length,
        high_count: simHigh,
        historical_count: simRes.historical_matches.length,
        near_miss_count: simRes.near_miss_jobs.length,
        verify_guide_count: simRes.verify_guide_jobs.length
      },
      delta: {
        active_diff: simRes.active_matches.length - baseRes.active_matches.length,
        high_diff: simHigh - baseHigh,
        historical_diff: simRes.historical_matches.length - baseRes.historical_matches.length,
        near_miss_diff: simRes.near_miss_jobs.length - baseRes.near_miss_jobs.length
      },
      newly_unlocked_active: unlockedAct,
      newly_unlocked_historical: unlockedHist
    };
  }

  var api = {
    VERSION: VERSION,
    EXAM_TRACK_REGISTRY: EXAM_TRACK_REGISTRY,
    CERT_IMPLICATION_DAG: CERT_IMPLICATION_DAG,
    CERT_6225_EXEMPT_DEPT_CODES: CERT_6225_EXEMPT_DEPT_CODES,
    COACHING_ACTION_GUIDES: COACHING_ACTION_GUIDES,
    KIT_INSTITUTION_KEYWORDS: KIT_INSTITUTION_KEYWORDS,
    ROLE_MARKET_CUTOFF_OFFSETS: ROLE_MARKET_CUTOFF_OFFSETS,
    SCORING_WEIGHTS_V2: SCORING_WEIGHTS_V2,
    TURKISH_CITIES_81: TURKISH_CITIES_81,
    normalizeTr: normalizeTr,
    ydsScoreToLevel: ydsScoreToLevel,
    expandCertImplications: expandCertImplications,
    mapTextToOsymCodes: mapTextToOsymCodes,
    evaluateKpssValidity: evaluateKpssValidity,
    computeKpssStatus: computeKpssStatus,
    extractCitiesFromTexts: extractCitiesFromTexts,
    extractJobRequirementsV2: extractJobRequirementsV2,
    evaluateAll: evaluateAll,
    evaluateProfile: evaluateAll,
    simulateWhatIf: simulateWhatIf
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  } else {
    root.KPRCareerEngine = api;
  }
})(typeof window !== "undefined" ? window : globalThis);
