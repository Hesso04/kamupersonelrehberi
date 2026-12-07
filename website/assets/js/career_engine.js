/* ==========================================================================
   KAMU ATAMA VE KARİYER REHBER ROBOTU — İSTEMCİ EŞLEŞTİRME MOTORU (v2.0)
   modules/career_engine.py ile %100 sıfır-sapmalı (zero-drift) 1:1 parite.
   Tarayıcı (window.KPRCareerEngine) ve Node.js (module.exports) uyumludur.
   ========================================================================== */
(function (root) {
  "use strict";

  var VERSION = "3.0";

  var GENERIC_EDU_CODE = { ortaogretim: "2001", onlisans: "3001", lisans: "4001" };
  var EDU_TO_SCORE_TYPE = { ilkogretim: "KPSS_SIZ", ortaogretim: "P94", onlisans: "P93", lisans: "P3" };
  var YDS_LEVEL_ORDER = { "": 0, E: 1, D: 2, C: 3, B: 4, A: 5 };
  var YDS_LEVEL_TO_CODE = { E: "7100", D: "7101", C: "7103", B: "7107", A: "7109" };
  var YDS_CODE_TO_SCORE = { "7100": 50, "7101": 60, "7103": 70, "7107": 80, "7109": 90 };

  var CERT_IMPLICATION_DAG = {
    "6218": ["6217"],
    "6551": ["6519"],
    "6552": ["6519"]
  };

  var CERT_6225_EXEMPT_DEPT_CODES = ["2005", "3249", "4502", "4529", "4531"];
  var CERT_6225_EXEMPT_SET = new Set(CERT_6225_EXEMPT_DEPT_CODES);
  var BILISIM_375_DEPT_CODES = ["4531", "4502", "4529", "4409", "4611", "4689"];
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
    kpss_score: 3,
    kpss_expired: 4,
    age: 5,
    gender: 6,
    city: 7,
    ban_4b: 8,
    department: 9,
    education: 10,
    track: 11,
    status: 12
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

  function evaluateKpssValidity(examDateStr, refDate) {
    if (!examDateStr) {
      return { status: "none", is_valid: false, days_left: null, expires_on: null, label: "KPSS Sınav Tarihi Girilmedi" };
    }
    var parsed = parseIsoDateUtc(examDateStr);
    if (!parsed) {
      return { status: "none", is_valid: false, days_left: null, expires_on: null, label: "Geçersiz Tarih Formatı" };
    }
    var today = todayTsiUtc(refDate);
    var expMs = parsed.ms + 730 * 86400000;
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
      label: val.label,
      warning: null
    };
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
    var nwMarkers = ["turkiye geneli", "81 il", "tasra teskilati", "ilanda belirtilen iller", "tum iller", "anadolu illeri"];
    var isNationwide = nwMarkers.some(function (k) { return combined.indexOf(k) !== -1; });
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
    var profile = opts.profile;
    var effEdu = opts.effEdu;
    var kpssStatus = opts.kpssStatus;
    var userDepts = opts.userDepts;
    var userCerts = opts.userCerts;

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
      } else {
        if (hasAcadProfile) {
          addPass("G2", "Sınav Kulvarı", "YÖK akademik kadro profilinizle uyumlu");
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
        addWarn("G2", "Sınav Kulvarı", "Sözleşmeli Pilot temini — SHGM uçuş/pilot lisansı ve özel sağlık şartı aranır");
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

    // --- G3: Öğrenim Düzeyi ---
    var isKpssFree = track === "ISKUR_4D_KURA" || eduAllowed.every(function (e) {
      var st = (scoreByEdu[e] || {}).score_type;
      return st === "KPSS_SIZ" || st === "ALES_YOK" || st === "TUS_DUS";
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
    var recMinScore = eduScoreCfg.min_baraj;
    var scoreDelta = null;

    if (track === "OZEL_SINAV" || recScoreType === "OZEL_SINAV") {
      addWarn("G5", "Özel Yarışma Sınavı", "KPSS B puanı yerine ÖSYM / kurum özel yarışma sınavı puanı ile alım yapılır");
      reasons.push("Özel yarışma sınavı (KPSS B puanı yerine kendi sınavı geçerlidir)");
    } else if (isKpssFree || recScoreType === "KPSS_SIZ" || recScoreType === "ALES_YOK" || recScoreType === "TUS_DUS") {
      addPass("G5", "KPSS Şartı", "KPSS B puanı gerektirmez (Kura / Doğrudan / Özel Sınav)");
      reasons.push("KPSS puanı gerektirmez (KPSS'siz / Kura / Doğrudan)");
    } else {
      var uScore = kpssStatus.user_score;
      var kCode = kpssStatus.code;
      var isKpssATrack = track === "KPSS_A_KARIYER" || recScoreType === "KPSS_A";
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

    // 1. G1-G7 FAIL -> ELIMINATED
    if (hardG1G7Failed) {
      return {
        bucket: "ELIMINATED",
        eligible: false,
        near_miss: false,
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
      };
    }

    // 2. Opak / düşük güvenli aktif ilan -> VERIFY_GUIDE
    if (opts.isActiveJob && confidence === "low") {
      var vgScore = SCORING_WEIGHTS_V2.verify_guide_base;
      var cBonus = cityMatched ? 8 : (isNationwide ? 4 : 0);
      vgScore = Math.min(SCORING_WEIGHTS_V2.verify_guide_cap, vgScore + cBonus);
      addWarn("G4", "Kılavuz Doğrulaması", "İlan başlığında kadro/bölüm ayrıntısı yer almıyor; resmi PDF kılavuz incelenmelidir");
      return {
        bucket: "VERIFY_GUIDE",
        eligible: false,
        near_miss: false,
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
        reasons: ["Resmi kurum duyurusu — kadro ve nitelik kodları için resmi kılavuz PDF incelenmelidir"],
        blockers: [],
        primary_blocker: null,
        blocker_category: null,
        missing_certs: missingCerts,
        missing_dil: missingDil,
        city_matched: cityMatched
      };
    }

    // 3. Monotonik toplamsal skor + kulvar tavanları
    var w = SCORING_WEIGHTS_V2;
    var basePts = isKuraMode ? w.base_kura : w.base_kpss;
    var deptPts = specificDeptMatched ? w.dept_specific_bonus : w.dept_generic_bonus;

    var kpssPts = 0;
    if (track === "OZEL_SINAV") {
      kpssPts = 8;
    } else if (isKuraMode) {
      kpssPts = w.kura_bonus;
    } else if (scoreDelta !== null) {
      if (opts.isActiveJob) {
        kpssPts = Math.min(28, jsRound(10.0 + scoreDelta * 1.2));
      } else {
        if (scoreDelta >= 0) kpssPts = Math.min(28, jsRound(10.0 + scoreDelta * 1.5));
        else if (scoreDelta >= -1.5) kpssPts = 2;
        else kpssPts = -6;
      }
    } else if (kpssStatus.user_score !== null) {
      kpssPts = Math.max(-8, Math.min(26, jsRound((kpssStatus.user_score - 60.0) * 0.9)));
    }

    var cityPts = cityMatched ? w.city_exact_bonus : (isNationwide ? w.city_nationwide_bonus : 0);
    var certPts = (certsRequired.length && gapCount === 0) ? w.cert_ready_bonus : (!certsRequired.length ? w.cert_none_bonus : 0);
    var quotaVal = Number(opts.quotaVal || 0);
    var quotaPts = quotaVal >= 50 ? w.quota_high_bonus : (quotaVal >= 10 ? w.quota_mid_bonus : 0);
    var interviewAdj = (opts.isActiveJob && reqV2.has_interview && (track === "KPSS_B_4B" || track === "KPSS_B_MERKEZI")) ? w.interview_friction : 0;
    var confAdj = (opts.isActiveJob && confidence === "medium") ? w.medium_confidence_penalty : 0;

    var rawScore = basePts + deptPts + kpssPts + cityPts + certPts + quotaPts + interviewAdj + confAdj;
    var trackCap = w.max_eligible_score;
    if (track === "OZEL_SINAV") trackCap = w.special_exam_score_cap;
    else if (track === "KPSS_A_KARIYER") trackCap = w.kpss_a_score_cap;
    else if (track === "BILISIM_375") trackCap = w.bilisim_375_score_cap;
    else if (reqV2.is_pilot) trackCap = 60;

    var potentialScore = Math.max(
      w.min_eligible_score,
      Math.min(trackCap, rawScore)
    );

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

    // 4. ELIGIBLE
    if (gapCount === 0) {
      var band, prob;
      if (isKuraMode) {
        band = "Kura / Şans Bazlı";
        prob = "Kura / Şans";
      } else if (track === "OZEL_SINAV") {
        band = "Özel Yarışma Sınavı";
        prob = "Özel Sınav";
      } else if (track === "KPSS_A_KARIYER") {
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
        bucket: "ELIGIBLE",
        eligible: true,
        near_miss: false,
        score: potentialScore,
        potential_score: potentialScore,
        score_delta: scoreDelta,
        score_breakdown: scoreBreakdown,
        band: band,
        probability: prob,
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
      };
    }

    // 5. NEAR_MISS (G1-G7 PASS + 1..2 gaps)
    if (gapCount >= 1 && gapCount <= 2 && (scoreDelta === null || scoreDelta >= -1.0)) {
      var nmScore = Math.max(10, potentialScore - w.near_miss_gap_penalty * gapCount);
      return {
        bucket: "NEAR_MISS",
        eligible: false,
        near_miss: true,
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
      };
    }

    // 6. ELIMINATED (3+ gaps)
    return {
      bucket: "ELIMINATED",
      eligible: false,
      near_miss: false,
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
    };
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

  function evaluateAll(profile, activeJobs, historicalPlacements, osymCodes, options) {
    var opts = options || {};
    var refDate = (typeof opts === "string") ? opts : (opts.refDate || opts.ref_date || null);
    var todayUtc = todayTsiUtc(refDate);

    var codesList = osymCodes || [];
    var codeById = {};
    codesList.forEach(function (c) { codeById[c.code] = c; });

    var effObj = effectiveEducation(profile || {});
    var effEdu = effObj.edu;
    var kpssStatus = computeKpssStatus(profile || {}, effEdu, todayUtc.iso);
    var expectedScoreType = kpssStatus.score_type;
    var userScore = kpssStatus.user_score;

    var userDepts = resolveUserDeptCodes(profile || {}, effEdu, codesList);
    var userCerts = resolveUserCertCodes(profile || {}, codesList);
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
        quotaVal: quotaExactVal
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
        is_upcoming: urg.is_upcoming,
        days_to_end: urg.days_to_end,
        days_to_start: urg.days_to_start,
        urgency_bucket: urg.urgency_bucket,
        is_4b: Boolean(reqV2.is_4b),
        is_kpss_free: reqV2.track === "ISKUR_4D_KURA" || (reqV2.track !== "OZEL_SINAV" && Boolean(job.inferred_is_kpss_free)),
        has_interview: Boolean(reqV2.has_interview),
        category: job.category || "",
        category_slug: job.category_slug || "",
        source_name: job.source_name || "",
        has_pdf: Boolean(job.has_pdf),
        pdf_url: job.pdf_url || null,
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
        wantsAllCities: wantsAllCities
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
            weeks: info.acquire_time_weeks || 4,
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
            weeks: dinfo.acquire_time_weeks || 12,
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
      verify_guide_jobs: verifyGuideJobs,
      near_miss_jobs: nearMissJobs,
      near_misses: nearMissJobs,
      eliminated_jobs: eliminatedTop,
      new_high_matches: activeMatches.filter(function (m) { return m.is_new; }),
      historical_matches: histMatches,
      cert_impact_summary: certImpact,
      urgency_summary: urgencySummary,
      track_summary: trackSummary,
      roadmap: roadmap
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
    simulateWhatIf: simulateWhatIf
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  } else {
    root.KPRCareerEngine = api;
  }
})(typeof window !== "undefined" ? window : globalThis);
