/* ==========================================================================
   KAMU ATAMA & KARİYER REHBER ROBOTU v2.0 — PROFESYONEL KARAR DESTEK UYGULAMASI
   4 Adımlı Sihirbaz + 4 Hızlı Persona • 3-Durumlu Kırılım (✅/⚠️/❌)
   What-If Simülatörü • Neden Elendi? • 30'lu Tercih Sepeti & Karşılaştırma
   6 Maddelik Evrak Kontrol Listesi • 4/B Rehberi • Özel PDF Kariyer Dosyası
   ========================================================================== */
(function (root) {
  "use strict";

  const PROFILE_LS_KEY = "kpr_career_profile_v1";
  const SHORTLIST_LS_KEY = "kpr_career_shortlist_v1";
  const CHECKLIST_LS_KEY = "kpr_career_checklists_v1";
  const HIDDEN_LS_KEY = "kpr_career_hidden_v1";
  const GUEST_AI_LS_KEY = "kpr_career_guest_ai_v1";
  const SCENARIOS_LS_KEY = "kpr_career_scenarios_v1";
  const NOTIF_READ_LS_KEY = "kpr_career_notif_read_v1";
  const MAX_SHORTLIST = 30;
  const MAX_SCENARIOS_HARD = 20;
  const PAGE_SIZE = 24;
  const BROWSER_NOTIF_SESSION_KEY = "kpr_browser_notif_fired_v1";

  const FALLBACK_OSYM_EVENT = {
    id: "kpss-2027-1",
    title: "KPSS-2027/1 Merkezi Atama Tercihleri",
    category: "merkezi_atama",
    start_date: "2027-07-08",
    end_date: "2027-07-15",
    official_url: "https://ais.osym.gov.tr/",
    notes: "2026-KPSS (P3/P93/P94) puanlarıyla yapılacak ikinci büyük mülakatsız ÖSYM merkezi yerleştirme dönemi."
  };

  const CHANNEL_META = {
    kariyer_kapisi: {
      key: "kariyer_kapisi",
      label: "Kariyer Kapısı",
      short: "Kariyer Kapısı",
      url: "https://isealimkariyerkapisi.cbiko.gov.tr/",
      howto: "e-Devlet şifresiyle Kariyer Kapısı (cbiko.gov.tr) üzerinden online başvuru yapılır; mezuniyet ve KPSS otomatik çekilir.",
      tips: [
        "YÖKSİS mezuniyetiniz görünmüyorsa önce e-Devlet Mezun Belgesi'ni kontrol edip barkodlu PDF yükleyin.",
        "Yüklenen her PDF belgesi 2 MB sınırının altında ve okunaklı olmalıdır.",
        "Son saat yoğunluğunda (504 hatası) başvurunun 'Tamamlandı' durumuna geçtiğini mutlaka teyit edin."
      ]
    },
    osym_ais: {
      key: "osym_ais",
      label: "ÖSYM AİS",
      short: "ÖSYM AİS",
      url: "https://ais.osym.gov.tr/",
      howto: "ÖSYM Aday İşlemleri Sistemi (ais.osym.gov.tr) üzerinden nitelik kodları seçilerek merkezi tercih / sınav başvurusu yapılır.",
      tips: [
        "Tercih öncesinde AİS → Eğitim Bilgilerim ekranından YÖKSİS/MEB güncellemesi yapın.",
        "ÖSYM merkezi yerleştirmede atandığınızda gitmeseniz bile KPSS puanınız sonraki merkezi tercihlerde kullanılamaz.",
        "23:59 son saat yoğunluğuna bırakmadan tercihinizi en geç 1 gün önce onaylayın."
      ]
    },
    iskur: {
      key: "iskur",
      label: "İŞKUR e-Şube",
      short: "İŞKUR",
      url: "https://esube.iskur.gov.tr/",
      howto: "İŞKUR e-Şube (esube.iskur.gov.tr) veya ALO 170 üzerinden ADNKS ikametgah iline göre başvuru yapılır.",
      tips: [
        "İlanın yayımlandığı tarihteki ADNKS ikametgah il/ilçe kaydınız esas alınır.",
        "Çoğu kamu işçi alımında aynı dönemde yalnızca tek il ve tek meslek koluna başvurulabilir.",
        "Noter kurası sonrası kurum web sitesindeki evrak teslim tarihini SMS beklemeden takip edin."
      ]
    },
    kurum_web: {
      key: "kurum_web",
      label: "Kurum Web / Şahsen",
      short: "Kurum",
      url: "",
      howto: "İlgili kurumun resmi web sitesindeki kılavuzda belirtilen online başvuru ekranı veya şahsen/posta yöntemiyle başvuru yapılır.",
      tips: [
        "Belediye ve üniversite alımlarında başvuru formu + ıslak imzalı dilekçe istenebilir.",
        "Posta gecikmeleri kabul edilmediğinden kargo/şahsen teslim tarihini 2 gün önceye planlayın.",
        "Özel şartlar (boy/kilo, ikamet, sertifika tarihi) için resmi PDF kılavuzu satır satır okuyun."
      ]
    }
  };

  const REGIME_META = {
    "4A_MEMUR": {
      label: "657/4-A Kadrolu Memur",
      short: "4/A Kadrolu",
      rights: "Asli memurluk, tayin hakkı var, merkezi yerleşmede KPSS puanı yanar"
    },
    "4B_SOZLESMELI": {
      label: "657/4-B Sözleşmeli (3+1)",
      short: "4/B (3+1)",
      rights: "3 yıl sonunda 4/A kadroya geçiş; tek taraflı fesihte 1 yıl yeni 4/B yasağı"
    },
    "KIT_399": {
      label: "399 KHK KİT Sözleşmeli",
      short: "399 KİT",
      rights: "Yüksek maaş & ek prim (DHMİ/TEİAŞ/TCDD), 4/B cezası yok, merkezi yerleşmede puan yanar"
    },
    "4D_ISCI": {
      label: "4857/4-D Sürekli İşçi",
      short: "4/D İşçi",
      rights: "TİS zammı + yılda 52 gün ilave tediye, KPSS şartsız, tayin hakkı kısıtlı"
    },
    "375_BILISIM": {
      label: "375 KHK Sözleşmeli Bilişim",
      short: "375 Bilişim",
      rights: "Tavan ücretin 2x–4x katı, %70 P3 + %30 YDS + mesleki tecrübe, 4/B cezası yok"
    },
    "KPSS_A": {
      label: "KPSS A Grubu Kariyer Meslek",
      short: "KPSS A",
      rights: "Uzman/Müfettiş Yrd., kurum yazılı + sözlü yarışma sınavı, yüksek kariyer skalası"
    },
    "OZEL_SINAV": {
      label: "ÖSYM Özel Yarışma Sınavı",
      short: "Özel Sınav",
      rights: "Kaymakamlık / Hakim-Savcı; KPSS B yerine kendi ÖSYM yarışma sınavı geçerlidir"
    },
    "ASKERI": {
      label: "Askeri / Emniyet Temin",
      short: "Askeri/Emniyet",
      rights: "Özel sağlık yönetmeliği, fiziki yeterlilik (FYK) ve mülakat aşamalı"
    },
    "AKADEMIK": {
      label: "YÖK Akademik Kadro",
      short: "Akademik",
      rights: "ALES / YDS / Lisansüstü diploma şartlı üniversite akademik kadrosu"
    }
  };

  const CERT_CHIPS = [
    { code: "6225", label: "6225 Bilgisayar" },
    { code: "6217", label: "6217 ÖGG Silahsız" },
    { code: "6218", label: "6218 ÖGG Silahlı" },
    { code: "6519", label: "6519 B Ehliyet" },
    { code: "6551", label: "6551 C/CE Ehliyet" },
    { code: "6552", label: "6552 D/DE Ehliyet" },
    { code: "6555", label: "6555 SRC" },
    { code: "6556", label: "6556 Psikoteknik" },
    { code: "6506", label: "6506 F Klavye" },
    { code: "6229", label: "6229 Hijyen" }
  ];

  const CHECKLIST_ITEMS = [
    { key: "edevlet_grad", label: "e-Devlet Barkodlu Mezuniyet Belgesi / Diploma teyidi" },
    { key: "kpss_doc", label: "ÖSYM KPSS Sonuç Belgesi (geçerli yıl & doğru puan türü)" },
    { key: "military_record", label: "Askerlik Durum Belgesi & Adli Sicil Kaydı (e-Devlet)" },
    { key: "cert_date", label: "Sertifika / Ehliyet / YDS belgelerinin son başvuru tarihinden önce alınmış olması" },
    { key: "status_4b", label: "657/4-B sözleşme feshi 1 yıl kuralı & kurum özel şartları kontrolü" },
    { key: "channel_verify", label: "Resmi kılavuz PDF ve başvuru kanalının (Kariyer Kapısı / ÖSYM / İŞKUR) doğrulanması" }
  ];

  const QUICK_PERSONAS = {
    lisans_iibf: {
      full_name: "Örnek Aday (Lisans İİBF)",
      education_level: "lisans",
      graduation_status: "mezun",
      has_prior_onlisans: false,
      department_text: "İşletme",
      dept_osym_codes: ["4001", "4431"],
      kpss_scores: { P3: 82.4, P93: null, P94: null },
      kpss_exam_date: "2026-09-06",
      yds_score: 65,
      cert_osym_codes: ["6225", "6519"],
      certificates_text: "Bilgisayar işletmenliği, B sınıfı ehliyet",
      has_6225_transcript_exemption: true,
      birth_year: 1998,
      gender: "belirtilmedi",
      military_status: "muaf",
      employment_4b_status: "",
      academic_level: "",
      disability_status: "",
      preferred_cities: ["Türkiye Geneli"],
      open_to_4b: true,
      open_to_iskur: true,
      open_to_askeri: true,
      onboarding_completed: true
    },
    onlisans_buro: {
      full_name: "Örnek Aday (Ön Lisans Büro/Adalet)",
      education_level: "onlisans",
      graduation_status: "mezun",
      has_prior_onlisans: false,
      department_text: "Büro Yönetimi ve Yönetici Asistanlığı, Adalet",
      dept_osym_codes: ["3001", "3179", "3003"],
      kpss_scores: { P3: null, P93: 78.5, P94: null },
      kpss_exam_date: "2026-10-04",
      yds_score: null,
      cert_osym_codes: ["6225", "6519"],
      certificates_text: "Bilgisayar işletmenliği, B sınıfı ehliyet",
      has_6225_transcript_exemption: true,
      birth_year: 1999,
      gender: "belirtilmedi",
      military_status: "muaf",
      employment_4b_status: "",
      academic_level: "",
      disability_status: "",
      preferred_cities: ["Ankara", "İstanbul"],
      open_to_4b: true,
      open_to_iskur: true,
      open_to_askeri: true,
      onboarding_completed: true
    },
    saglik_hemsire: {
      full_name: "Örnek Aday (Hemşirelik)",
      education_level: "lisans",
      graduation_status: "mezun",
      has_prior_onlisans: false,
      department_text: "Hemşirelik",
      dept_osym_codes: ["4001", "4605"],
      kpss_scores: { P3: 76.2, P93: null, P94: null },
      kpss_exam_date: "2026-09-06",
      yds_score: null,
      cert_osym_codes: ["6225"],
      certificates_text: "",
      has_6225_transcript_exemption: false,
      birth_year: 2000,
      gender: "kadin",
      military_status: "muaf",
      employment_4b_status: "",
      academic_level: "",
      disability_status: "",
      preferred_cities: ["Türkiye Geneli"],
      open_to_4b: true,
      open_to_iskur: false,
      open_to_askeri: false,
      onboarding_completed: true
    },
    lise_kura: {
      full_name: "Örnek Aday (Lise / KPSS'siz Kura)",
      education_level: "ortaogretim",
      graduation_status: "mezun",
      has_prior_onlisans: false,
      department_text: "Genel Lise",
      dept_osym_codes: ["2001"],
      kpss_scores: { P3: null, P93: null, P94: null },
      kpss_exam_date: "",
      yds_score: null,
      cert_osym_codes: ["6519", "6217"],
      certificates_text: "B sınıfı ehliyet, 5188 özel güvenlik",
      has_6225_transcript_exemption: false,
      birth_year: 1997,
      gender: "erkek",
      military_status: "yapildi",
      employment_4b_status: "",
      academic_level: "",
      disability_status: "",
      preferred_cities: ["Türkiye Geneli"],
      open_to_4b: true,
      open_to_iskur: true,
      open_to_askeri: true,
      onboarding_completed: true
    }
  };

  function getDefaultNotificationChannels() {
    const def = (root.KPRFirebase && root.KPRFirebase.DEFAULT_NOTIFICATION_CHANNELS)
      ? root.KPRFirebase.DEFAULT_NOTIFICATION_CHANNELS
      : {
        email_enabled: false,
        email_address: "",
        telegram_enabled: false,
        telegram_chat_id: "",
        web_push_enabled: false,
        alert_new_match: true,
        alert_deadline_3d: true,
        alert_applied_expiry: true
      };
    return Object.assign({}, def);
  }

  function ensureProfileNotificationChannels(p, fallbackEmail) {
    const prof = p || STATE.profile || {};
    const raw = (prof.notification_channels && typeof prof.notification_channels === "object")
      ? prof.notification_channels
      : {};
    const fbEmail = fallbackEmail !== undefined ? fallbackEmail : ((STATE.fbUser && STATE.fbUser.email) || "");
    const fbTg = prof.telegram_chat_id || "";
    let clean;
    if (root.KPRFirebase && typeof root.KPRFirebase.sanitizeNotificationChannels === "function") {
      clean = root.KPRFirebase.sanitizeNotificationChannels(raw, fbEmail, fbTg);
    } else {
      clean = Object.assign(getDefaultNotificationChannels(), raw);
      clean.email_enabled = Boolean(clean.email_enabled);
      clean.email_address = String(clean.email_address || fbEmail || "").trim().slice(0, 160);
      clean.telegram_enabled = Boolean(clean.telegram_enabled);
      clean.telegram_chat_id = String(clean.telegram_chat_id || fbTg || "").trim().slice(0, 64);
      clean.web_push_enabled = Boolean(clean.web_push_enabled);
      clean.alert_new_match = clean.alert_new_match !== false;
      clean.alert_deadline_3d = clean.alert_deadline_3d !== false;
      clean.alert_applied_expiry = clean.alert_applied_expiry !== false;
    }
    prof.notification_channels = clean;
    prof.telegram_chat_id = clean.telegram_chat_id || "";
    prof.notif_high = clean.alert_new_match !== false;
    return clean;
  }

  function createDefaultProfile() {
    return {
      full_name: "",
      education_level: "lisans",
      graduation_status: "mezun",
      has_prior_onlisans: false,
      department_text: "",
      dept_osym_codes: ["4001"],
      kpss_scores: { P3: null, P93: null, P94: null },
      kpss_exam_date: "",
      kpss_exam_year: null,
      kpss_a_score: null,
      ekpss_score: null,
      ekpss_exam_date: "",
      ales_score: null,
      yds_score: null,
      certificates_text: "",
      cert_osym_codes: [],
      has_6225_transcript_exemption: false,
      birth_year: null,
      birth_date: "",
      height_cm: null,
      weight_kg: null,
      experience_years: null,
      residence_city: "",
      gender: "belirtilmedi",
      military_status: "muaf",
      employment_4b_status: "",
      academic_level: "",
      disability_status: "",
      preferred_cities: ["Türkiye Geneli"],
      strict_city_only: false,
      open_to_kpss_a: true,
      open_to_4b: true,
      open_to_iskur: true,
      open_to_askeri: true,
      open_to_academic: true,
      telegram_chat_id: "",
      notif_high: true,
      notif_weekly: true,
      notif_expiry: true,
      notification_channels: getDefaultNotificationChannels(),
      last_seen_job_ids: [],
      education_level_confirmed: false,
      kpss_mode: "",
      legal_consents: null,
      robot_pre_profile_prompted: false,
      robot_pre_profile_skipped: false,
      robot_pre_profile_completed: false,
      onboarding_completed: false
    };
  }

  const STATE = {
    flag: {
      enabled: false,
      allow_guest: true,
      require_email_verification: false,
      paywall_enabled: false,
      preview_paywall: false,
      checkout_url: "",
      maintenance_message: "Kamu Atama ve Kariyer Rehber Robotu şu anda geliştirme ve test aşamasındadır."
    },
    isPatronPreview: false,
    previewPaywall: false,
    pricingPeriod: "term",
    pricingFeature: "general",
    notifDrawerOpen: false,
    readNotifIds: [],
    lastNotifications: [],
    pendingSignupNotifSync: false,
    deptAcIndex: { wiz: -1, prof: -1 },
    deptAcTimers: { wiz: null, prof: null },
    deptAcResults: { wiz: [], prof: [] },
    fbUser: null,
    memberRecord: null,
    cloudFetchFailed: false,
    authMode: "login",
    profile: createDefaultProfile(),
    jobs: [],
    placements: [],
    osymCodes: [],
    osymMap: {},
    rules: null,
    evalResult: null,
    wizStep: 0,
    activeTab: "tab-matches",
    matchFilter: "all",
    matchVisibleCount: PAGE_SIZE,
    elimFilter: "all",
    whatIfDelta: 0,
    whatIfCerts: [],
    shortlist: [],
    compareIds: [],
    shortlistTab: "list",
    checklists: {},
    hiddenJobIds: [],
    savedScenarios: [],
    sharedPreviewBackup: null,
    sharedPreviewLabel: "",
    guideTab: "matrix",
    highlightJobId: null,
    workbenchOpen: false,
    dismissedBanners: {},
    advisorMessages: [],
    lastFocusedEl: null,
    toastTimer: null
  };

  /* =====================================================================
     YARDIMCILAR
     ===================================================================== */
  function escHtml(s) {
    return String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function safeUrl(u) {
    const s = String(u || "").trim();
    if (!s) return "";
    if (/^https?:\/\//i.test(s) || /^\/[^/]/.test(s)) return s;
    return "";
  }

  function safePdfUrl(u) {
    const s = String(u || "").trim();
    if (!s || /[\s"'<>`]/.test(s) || s.includes("..")) return "";
    if (/^https?:\/\//i.test(s) || /^\/[^/]/.test(s)) return s;
    if (/^documents\/[A-Za-z0-9._/-]+$/i.test(s)) return "/" + s;
    return "";
  }

  function foldTr(text) {
    if (root.KPRCareerEngine && typeof root.KPRCareerEngine.normalizeTr === "function") {
      return root.KPRCareerEngine.normalizeTr(text);
    }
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

  function getEnt() {
    return root.KPRCareerEntitlements || root.KPREntitlements || null;
  }

  function getUiPaywallContext() {
    const previewOn = Boolean(
      STATE.previewPaywall
      || (STATE.flag && STATE.flag.preview_paywall === true && STATE.flag.paywall_enabled !== true)
    );
    const effectiveFlag = previewOn
      ? Object.assign({}, STATE.flag, { preview_paywall: true })
      : STATE.flag;
    const effectiveMember = previewOn
      ? (STATE.memberRecord ? Object.assign({}, STATE.memberRecord, { plan_tier: "free", plan_expires_at: null }) : null)
      : STATE.memberRecord;
    const ent = getEnt();
    const paywallActive = ent && typeof ent.isPaywallActive === "function"
      ? ent.isPaywallActive(effectiveFlag, effectiveMember)
      : false;
    const limits = ent && typeof ent.getFeatureLimits === "function"
      ? ent.getFeatureLimits(effectiveMember, effectiveFlag)
      : {
        tier: "pro",
        paywallActive: false,
        previewMode: previewOn,
        visibleMatches: 9999,
        visibleNearMisses: 999,
        strategySlots: MAX_SHORTLIST,
        savedScenarios: 5,
        aiChatQuota: 500
      };
    return {
      flag: effectiveFlag,
      member: effectiveMember,
      paywallActive,
      previewOn,
      limits,
      ent
    };
  }

  function getEffectiveShortlistLimit() {
    const ctx = getUiPaywallContext();
    return Math.min(MAX_SHORTLIST, Number(ctx.limits && ctx.limits.strategySlots) || MAX_SHORTLIST);
  }

  function evaluateProfileWithEngine(profileOverride) {
    if (!root.KPRCareerEngine) return null;
    return root.KPRCareerEngine.evaluateAll(
      profileOverride || STATE.profile,
      STATE.jobs,
      STATE.placements,
      STATE.osymCodes,
      { rules: STATE.rules }
    );
  }

  function loadLocalReadNotifs() {
    try {
      const raw = localStorage.getItem(NOTIF_READ_LS_KEY);
      const arr = raw ? JSON.parse(raw) : [];
      STATE.readNotifIds = Array.isArray(arr) ? arr.map(String).slice(-200) : [];
    } catch (_) {
      STATE.readNotifIds = [];
    }
  }

  function saveLocalReadNotifs() {
    try { localStorage.setItem(NOTIF_READ_LS_KEY, JSON.stringify(STATE.readNotifIds.slice(-200))); } catch (_) {}
  }

  function showToast(msg, undoLabel, undoFn) {
    const el = document.getElementById("robot-toast");
    if (!el) return;
    el.innerHTML = "";
    const span = document.createElement("span");
    span.textContent = String(msg || "");
    el.appendChild(span);
    if (undoLabel && typeof undoFn === "function") {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "toast-undo-btn";
      btn.textContent = undoLabel;
      btn.onclick = () => {
        el.classList.remove("show");
        undoFn();
      };
      el.appendChild(btn);
    }
    el.classList.add("show");
    clearTimeout(STATE.toastTimer);
    STATE.toastTimer = setTimeout(() => el.classList.remove("show"), undoFn ? 5200 : 3200);
  }

  function getGuestAiUsed() {
    try {
      return Math.max(0, parseInt(localStorage.getItem(GUEST_AI_LS_KEY) || "0", 10) || 0);
    } catch (_) {
      return 0;
    }
  }

  function incGuestAiUsed() {
    const next = getGuestAiUsed() + 1;
    try { localStorage.setItem(GUEST_AI_LS_KEY, String(next)); } catch (_) {}
    return next;
  }

  function saveLocalProfile() {
    try { localStorage.setItem(PROFILE_LS_KEY, JSON.stringify(STATE.profile)); } catch (_) {}
  }

  function loadLocalProfile() {
    try {
      const raw = localStorage.getItem(PROFILE_LS_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && typeof parsed === "object") {
          STATE.profile = Object.assign(createDefaultProfile(), parsed);
          if (!STATE.profile.kpss_scores || typeof STATE.profile.kpss_scores !== "object") {
            STATE.profile.kpss_scores = { P3: null, P93: null, P94: null };
          }
          ensureProfileNotificationChannels(STATE.profile, "");
        }
      }
    } catch (_) {}
  }

  function saveLocalShortlist() {
    try { localStorage.setItem(SHORTLIST_LS_KEY, JSON.stringify(STATE.shortlist)); } catch (_) {}
  }

  function loadLocalShortlist() {
    try {
      const raw = localStorage.getItem(SHORTLIST_LS_KEY);
      const arr = raw ? JSON.parse(raw) : [];
      STATE.shortlist = Array.isArray(arr) ? arr.slice(0, MAX_SHORTLIST) : [];
    } catch (_) {
      STATE.shortlist = [];
    }
  }

  function saveLocalChecklists() {
    try { localStorage.setItem(CHECKLIST_LS_KEY, JSON.stringify(STATE.checklists)); } catch (_) {}
  }

  function loadLocalChecklists() {
    try {
      const raw = localStorage.getItem(CHECKLIST_LS_KEY);
      const obj = raw ? JSON.parse(raw) : {};
      STATE.checklists = obj && typeof obj === "object" ? obj : {};
    } catch (_) {
      STATE.checklists = {};
    }
  }

  function saveLocalHiddenJobs() {
    try { localStorage.setItem(HIDDEN_LS_KEY, JSON.stringify(STATE.hiddenJobIds)); } catch (_) {}
  }

  function loadLocalHiddenJobs() {
    try {
      const raw = localStorage.getItem(HIDDEN_LS_KEY);
      const arr = raw ? JSON.parse(raw) : [];
      STATE.hiddenJobIds = Array.isArray(arr) ? arr.map(String) : [];
    } catch (_) {
      STATE.hiddenJobIds = [];
    }
  }

  function getScenarioLimit() {
    const pwCtx = getUiPaywallContext();
    if (pwCtx.ent && typeof pwCtx.ent.getFeatureLimits === "function") {
      const lim = pwCtx.ent.getFeatureLimits(pwCtx.member, pwCtx.flag);
      if (lim && typeof lim.savedScenarios === "number" && lim.savedScenarios > 0) {
        return Math.min(MAX_SCENARIOS_HARD, lim.savedScenarios);
      }
    }
    return MAX_SCENARIOS_HARD;
  }

  function saveLocalScenarios() {
    try { localStorage.setItem(SCENARIOS_LS_KEY, JSON.stringify(STATE.savedScenarios.slice(0, MAX_SCENARIOS_HARD))); } catch (_) {}
  }

  function loadLocalScenarios() {
    try {
      const raw = localStorage.getItem(SCENARIOS_LS_KEY);
      const arr = raw ? JSON.parse(raw) : [];
      STATE.savedScenarios = Array.isArray(arr) ? arr.filter((x) => x && x.id && x.profile).slice(0, MAX_SCENARIOS_HARD) : [];
    } catch (_) {
      STATE.savedScenarios = [];
    }
  }

  function getChannelMeta(chKey) {
    return CHANNEL_META[String(chKey || "kurum_web")] || CHANNEL_META.kurum_web;
  }

  function getRegimeMeta(regKey, fallbackTrack, is4b) {
    if (regKey && REGIME_META[regKey]) return REGIME_META[regKey];
    if (fallbackTrack === "ISKUR_4D_KURA") return REGIME_META["4D_ISCI"];
    if (fallbackTrack === "BILISIM_375") return REGIME_META["375_BILISIM"];
    if (fallbackTrack === "KPSS_A_KARIYER") return REGIME_META["KPSS_A"];
    if (fallbackTrack === "OZEL_SINAV") return REGIME_META["OZEL_SINAV"];
    if (fallbackTrack === "ASKERI_EMNIYET") return REGIME_META["ASKERI"];
    if (fallbackTrack === "AKADEMIK_YOK") return REGIME_META["AKADEMIK"];
    if (is4b || fallbackTrack === "KPSS_B_4B") return REGIME_META["4B_SOZLESMELI"];
    return REGIME_META["4A_MEMUR"];
  }

  function findHistoricalById(hpId) {
    const s = String(hpId);
    const ev = STATE.evalResult;
    if (ev) {
      const hit = (ev.historical_matches || []).find((x) => String(x.id) === s)
        || (ev.near_miss_jobs || []).find((x) => x.source_kind === "historical" && String(x.id) === s);
      if (hit) return hit;
    }
    return (STATE.placements || []).find((p) => String(p.id) === s) || null;
  }

  function findAnyShortlistRecord(itemOrId) {
    if (!itemOrId) return null;
    const isObj = typeof itemOrId === "object";
    const idStr = String(isObj ? itemOrId.job_id : itemOrId);
    const kind = isObj ? itemOrId.source_kind : "";
    if (kind === "historical") {
      return findHistoricalById(idStr) || findJobById(idStr);
    }
    return findJobById(idStr) || findHistoricalById(idStr);
  }

  function normalizeShortlistItems() {
    if (!Array.isArray(STATE.shortlist)) STATE.shortlist = [];
    STATE.shortlist = STATE.shortlist.slice(0, MAX_SHORTLIST).map((raw, idx) => {
      const jid = String(raw.job_id || raw.id || "");
      const isHist = raw.source_kind === "historical" || (!findJobById(jid) && Boolean(findHistoricalById(jid)));
      const rec = isHist ? findHistoricalById(jid) : findJobById(jid);
      return {
        job_id: jid,
        source_kind: isHist ? "historical" : "active_job",
        rank: idx + 1,
        job_title: raw.job_title || (rec && (rec.title || rec.position)) || `Kadro #${jid}`,
        institution: raw.institution || (rec && rec.institution) || "",
        deadline_date: raw.deadline_date || (rec && (rec.application_end_date || rec.end_date_str)) || "",
        status: raw.status || "saved",
        notes: raw.notes || "",
        min_score: raw.min_score != null ? Number(raw.min_score) : (rec && rec.min_score != null ? Number(rec.min_score) : (rec && rec.estimated_cutoff != null ? Number(rec.estimated_cutoff) : null)),
        max_score: raw.max_score != null ? Number(raw.max_score) : (rec && rec.max_score != null ? Number(rec.max_score) : null),
        track: raw.track || (rec && rec.track) || "",
        is_4b: raw.is_4b !== undefined ? Boolean(raw.is_4b) : Boolean(rec && rec.is_4b),
        city: raw.city || (rec && rec.city) || "Türkiye Geneli",
        employment_regime: raw.employment_regime || (rec && rec.employment_regime) || "",
        application_channel: raw.application_channel || (rec && rec.application_channel) || ""
      };
    });
  }

  function clearAllLocalUserData() {
    try {
      localStorage.removeItem(PROFILE_LS_KEY);
      localStorage.removeItem(SHORTLIST_LS_KEY);
      localStorage.removeItem(CHECKLIST_LS_KEY);
      localStorage.removeItem(HIDDEN_LS_KEY);
      localStorage.removeItem(GUEST_AI_LS_KEY);
    } catch (_) {}
    STATE.profile = createDefaultProfile();
    STATE.shortlist = [];
    STATE.compareIds = [];
    STATE.checklists = {};
    STATE.hiddenJobIds = [];
    STATE.evalResult = null;
    STATE.memberRecord = null;
    STATE.advisorMessages = [];
  }

  function getEduLabel(edu) {
    return {
      lisans: "Lisans",
      onlisans: "Ön Lisans",
      ortaogretim: "Ortaöğretim (Lise)",
      ilkogretim: "İlköğretim"
    }[edu] || "Lisans";
  }

  const FALLBACK_KPSS_CYCLES = {
    lisans: [
      { year: "2026", date: "2026-09-06", label: "2026 KPSS Lisans (6 Eylül 2026 — Geçerli)", status: "valid", note: "Resmî tarih: 06.09.2026 • B Grubu (P3) ve A Grubu için 2028'e kadar geçerli." },
      { year: "2025", date: "2025-09-07", label: "2025 KPSS Lisans — Yalnızca A Grubu (7 Eylül 2025)", status: "a_only", note: "Dikkat: 2025 tek yıl KPSS yalnızca A Grubu içindir; B Grubu (P3) merkezi/4-B alımlarda 2026 (çift yıl) puanı geçerlidir." },
      { year: "2024", date: "2024-07-14", label: "2024 KPSS Lisans (14 Temmuz 2024 — Süresi Doldu)", status: "expired", note: "2024 KPSS Lisans puanının 2 yıllık geçerlilik süresi dolmuştur." }
    ],
    onlisans: [
      { year: "2026", date: "2026-10-04", label: "2026 KPSS Ön Lisans (4 Ekim 2026 — Geçerli)", status: "valid", note: "Resmî tarih: 04.10.2026 • Ön Lisans KPSS 2 yılda bir (çift yıllarda) yapılır; 2028'e kadar geçerli." },
      { year: "2024", date: "2024-09-01", label: "2024 KPSS Ön Lisans (1 Eylül 2024 — Süresi Doldu)", status: "expired", note: "2024 KPSS Ön Lisans puanının 2 yıllık geçerlilik süresi dolmuştur." }
    ],
    ortaogretim: [
      { year: "2026", date: "2026-10-25", label: "2026 KPSS Ortaöğretim (25 Ekim 2026 — Geçerli)", status: "valid", note: "Resmî tarih: 25.10.2026 • Ortaöğretim (Lise) KPSS 2 yılda bir (çift yıllarda) yapılır; 2028'e kadar geçerli." },
      { year: "2024", date: "2024-09-15", label: "2024 KPSS Ortaöğretim (15 Eylül 2024 — Süresi Doldu)", status: "expired", note: "2024 KPSS Ortaöğretim puanının 2 yıllık geçerlilik süresi dolmuştur." }
    ]
  };
  const FALLBACK_EKPSS_CYCLES = [
    { year: "2026", date: "2026-04-19", label: "2026 EKPSS (19 Nisan 2026 — 2030'a Kadar Geçerli)", status: "valid" },
    { year: "2024", date: "2024-04-28", label: "2024 EKPSS (28 Nisan 2024 — 2028'e Kadar Geçerli)", status: "valid" },
    { year: "2022", date: "2022-04-24", label: "2022 EKPSS (24 Nisan 2022 — Süresi Doldu)", status: "expired" }
  ];

  function resolveEffectiveEduForKpss(edu, grad, hasPriorOnlisans) {
    if (root.KPRMember && typeof root.KPRMember.resolveEffectiveEduForKpss === "function") {
      return root.KPRMember.resolveEffectiveEduForKpss(edu, grad, hasPriorOnlisans);
    }
    const e = String(edu || "lisans").trim();
    if (e === "ilkogretim") return "ilkogretim";
    if (e === "lisans" && grad === "ogrenci") return hasPriorOnlisans ? "onlisans" : "ortaogretim";
    if (e === "onlisans" && grad === "ogrenci") return "ortaogretim";
    return (e === "onlisans" || e === "ortaogretim") ? e : "lisans";
  }

  function extractYearFromIso(val) {
    if (root.KPRMember && typeof root.KPRMember.extractYearFromIso === "function") {
      return root.KPRMember.extractYearFromIso(val);
    }
    const m = /^(20\d{2})/.exec(String(val || "").trim());
    return m ? m[1] : "";
  }

  function getKpssCycles(effEdu) {
    if (root.KPRMember && root.KPRMember.OFFICIAL_KPSS_CYCLES) {
      return root.KPRMember.OFFICIAL_KPSS_CYCLES[effEdu] || (effEdu === "ilkogretim" ? [] : root.KPRMember.OFFICIAL_KPSS_CYCLES.lisans);
    }
    return FALLBACK_KPSS_CYCLES[effEdu] || (effEdu === "ilkogretim" ? [] : FALLBACK_KPSS_CYCLES.lisans);
  }

  function resolveKpssDateForEduYear(effEdu, yearOrIso) {
    if (root.KPRMember && typeof root.KPRMember.resolveKpssDateForEduYear === "function") {
      return root.KPRMember.resolveKpssDateForEduYear(effEdu, yearOrIso);
    }
    const yr = extractYearFromIso(yearOrIso);
    if (!yr) return "";
    const hit = getKpssCycles(effEdu).find((x) => x.year === yr);
    return hit ? hit.date : "";
  }

  function getKpssCycleMeta(effEdu, dateOrYear) {
    if (root.KPRMember && typeof root.KPRMember.getKpssCycleMeta === "function") {
      return root.KPRMember.getKpssCycleMeta(effEdu, dateOrYear);
    }
    const yr = extractYearFromIso(dateOrYear);
    if (!yr) return null;
    return getKpssCycles(effEdu).find((x) => x.year === yr || x.date === dateOrYear) || null;
  }

  function buildKpssYearOptionsHtml(effEdu, currentDateOrYear) {
    if (root.KPRMember && typeof root.KPRMember.buildKpssYearOptionsHtml === "function") {
      return root.KPRMember.buildKpssYearOptionsHtml(effEdu, currentDateOrYear);
    }
    const resolved = resolveKpssDateForEduYear(effEdu, currentDateOrYear);
    const list = getKpssCycles(effEdu);
    return ['<option value="">Yıl Seçiniz</option>'].concat(
      list.map((item) => `<option value="${escHtml(item.date)}"${resolved === item.date ? " selected" : ""}>${escHtml(item.label)}</option>`)
    ).join("");
  }

  function buildEkpssYearOptionsHtml(currentDateOrYear) {
    if (root.KPRMember && typeof root.KPRMember.buildEkpssYearOptionsHtml === "function") {
      return root.KPRMember.buildEkpssYearOptionsHtml(currentDateOrYear);
    }
    const yr = extractYearFromIso(currentDateOrYear);
    const list = FALLBACK_EKPSS_CYCLES;
    const hit = list.find((x) => x.year === yr);
    const resolved = hit ? hit.date : "";
    return ['<option value="">Yıl Seçiniz</option>'].concat(
      list.map((item) => `<option value="${escHtml(item.date)}"${resolved === item.date ? " selected" : ""}>${escHtml(item.label)}</option>`)
    ).join("");
  }

  function formatKpssYearHint(effEdu, dateOrYear) {
    const meta = getKpssCycleMeta(effEdu, dateOrYear);
    if (!meta) {
      return {
        cls: "kpr-kpss-year-hint",
        text: (effEdu === "onlisans" || effEdu === "ortaogretim")
          ? "Bu düzeyde KPSS 2 yılda bir (yalnızca çift yıllarda) yapılır."
          : "Sınav yılı seçtiğinizde resmî ÖSYM tarihi otomatik tanımlanır."
      };
    }
    const cls = meta.status === "valid" ? "hint-valid" : (meta.status === "a_only" ? "hint-warn" : "hint-expired");
    return { cls: "kpr-kpss-year-hint " + cls, text: meta.note };
  }

  function activeScoreKeyForEdu(edu) {
    if (edu === "lisans") return "P3";
    if (edu === "onlisans") return "P93";
    return "P94";
  }

  function detectInAppBrowser() {
    const ua = navigator.userAgent || "";
    if (/Instagram/i.test(ua)) return "Instagram";
    if (/Telegram/i.test(ua)) return "Telegram";
    if (/FBAN|FBAV/i.test(ua)) return "Facebook";
    if (/Twitter|X\//i.test(ua)) return "X / Twitter";
    return "";
  }

  function findJobById(jobId) {
    const s = String(jobId);
    const ev = STATE.evalResult;
    if (ev) {
      const pools = [ev.active_matches, ev.verify_guide_jobs, ev.near_miss_jobs, ev.eliminated_jobs];
      for (const pool of pools) {
        const hit = (pool || []).find((x) => String(x.job_id || x.id) === s);
        if (hit) return hit;
      }
    }
    return (STATE.jobs || []).find((j) => String(j.id) === s) || null;
  }

  /* =====================================================================
     MODALLER (Erişilebilir Escape / Backdrop / Odak Yönetimi)
     ===================================================================== */
  function openModal(id) {
    const el = document.getElementById(id);
    if (!el) return;
    STATE.lastFocusedEl = document.activeElement;
    el.classList.add("open");
    document.body.style.overflow = "hidden";
    const firstInput = el.querySelector("input:not([type=hidden]), select, button");
    if (firstInput) setTimeout(() => firstInput.focus(), 40);
  }

  function closeModal(id) {
    const el = document.getElementById(id);
    if (!el) return;
    el.classList.remove("open");
    const anyOpen = document.querySelector(".portal-modal-backdrop.open");
    if (!anyOpen) document.body.style.overflow = "";
    if (STATE.lastFocusedEl && typeof STATE.lastFocusedEl.focus === "function") {
      try { STATE.lastFocusedEl.focus(); } catch (_) {}
    }
  }

  function onBackdropClose(ev, id) {
    if (ev && ev.target && ev.target.id === id) {
      closeModal(id);
    }
  }

  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") {
      if (STATE.notifDrawerOpen) {
        closeNotifDrawer();
        return;
      }
      const openModals = document.querySelectorAll(".portal-modal-backdrop.open");
      if (openModals.length) {
        closeModal(openModals[openModals.length - 1].id);
      }
    }
  });

  /* =====================================================================
     BULUT PROFİL & TERCİH SEPETİ SENKRONİZASYONU (SIFIR VERİ KAYBI)
     ===================================================================== */
  async function syncProfileToCloud(forceRefreshToken = false) {
    if (!STATE.fbUser || !root.KPRFirebase) return { ok: false, error: "Oturum yok" };
    if (STATE.flag.require_email_verification && !STATE.fbUser.emailVerified) {
      return { ok: false, error: "E-posta doğrulaması bekleniyor" };
    }
    try {
      if (forceRefreshToken && typeof root.KPRFirebase.getIdToken === "function") {
        await root.KPRFirebase.getIdToken(true);
      }
      const p = STATE.profile;
      const nc = ensureProfileNotificationChannels(p, STATE.fbUser.email || "");
      let referredBy = "";
      try { referredBy = sessionStorage.getItem("kpr_referred_by") || ""; } catch (_) {}
      const preservedLegal = p.legal_consents
        || (STATE.memberRecord && STATE.memberRecord.profile_json && STATE.memberRecord.profile_json.legal_consents)
        || null;
      const profileJsonPayload = Object.assign({}, p);
      if (preservedLegal) profileJsonPayload.legal_consents = preservedLegal;
      else delete profileJsonPayload.legal_consents;
      const resolvedConsentAt = (preservedLegal && preservedLegal.accepted_at)
        || (STATE.memberRecord && STATE.memberRecord.consent_accepted_at)
        || new Date().toISOString();
      const payload = {
        email: STATE.fbUser.email || "",
        full_name: p.full_name || STATE.fbUser.displayName || "",
        education_level: p.education_level,
        graduation_status: p.graduation_status,
        department_text: p.department_text,
        dept_osym_codes: p.dept_osym_codes || [],
        kpss_scores: p.kpss_scores || {},
        kpss_exam_date: p.kpss_exam_date || "",
        yds_score: p.yds_score,
        cert_osym_codes: p.cert_osym_codes || [],
        preferred_cities: p.preferred_cities || ["Türkiye Geneli"],
        birth_year: p.birth_year || null,
        onboarding_completed: Boolean(p.onboarding_completed),
        consent_accepted: true,
        consent_accepted_at: resolvedConsentAt,
        consent_version: (preservedLegal && preservedLegal.version) || (STATE.memberRecord && STATE.memberRecord.consent_version) || "2027-01-v2",
        referred_by: referredBy,
        telegram_chat_id: nc.telegram_chat_id || "",
        notification_channels: nc,
        profile_json: profileJsonPayload
      };
      const res = await root.KPRFirebase.upsertMemberRecord(STATE.fbUser, payload);
      if (res) STATE.memberRecord = res;
      STATE.cloudFetchFailed = false;
      updateCloudBanner();
      return { ok: true, data: res };
    } catch (e) {
      const msg = e && e.message ? e.message : "Bulut kayıt hatası";
      return { ok: false, error: msg };
    }
  }

  async function loadProfileFromCloud() {
    if (!STATE.fbUser || !root.KPRFirebase) return;
    if (STATE.flag.require_email_verification && !STATE.fbUser.emailVerified) {
      return;
    }
    try {
      const rec = await root.KPRFirebase.fetchMemberRecord(STATE.fbUser);
      STATE.cloudFetchFailed = false;
      if (rec) {
        STATE.memberRecord = rec;
        if (rec.is_blocked) {
          renderWorkspace();
          return;
        }
        const cloudProf = (rec.profile_json && typeof rec.profile_json === "object") ? rec.profile_json : null;
        if (cloudProf && (cloudProf.onboarding_completed || rec.onboarding_completed)) {
          STATE.profile = Object.assign(createDefaultProfile(), cloudProf);
          if (rec.notification_channels && typeof rec.notification_channels === "object" && !cloudProf.notification_channels) {
            STATE.profile.notification_channels = rec.notification_channels;
          }
          if (rec.telegram_chat_id && !STATE.profile.telegram_chat_id) {
            STATE.profile.telegram_chat_id = rec.telegram_chat_id;
          }
          ensureProfileNotificationChannels(STATE.profile, STATE.fbUser.email || "");
          saveLocalProfile();
        } else if (cloudProf && !STATE.profile.onboarding_completed) {
          // Kısmi ön profil veya kayıt sonrası atlanmış üye kaydını koru
          STATE.profile = Object.assign(createDefaultProfile(), STATE.profile, cloudProf);
          if (rec.full_name && !STATE.profile.full_name) STATE.profile.full_name = rec.full_name;
          if (rec.notification_channels && typeof rec.notification_channels === "object" && !cloudProf.notification_channels) {
            STATE.profile.notification_channels = rec.notification_channels;
          }
          ensureProfileNotificationChannels(STATE.profile, STATE.fbUser.email || "");
          saveLocalProfile();
        } else if (STATE.profile.onboarding_completed || STATE.pendingSignupNotifSync) {
          STATE.pendingSignupNotifSync = false;
          await syncProfileToCloud(false);
        }
      } else {
        // Gerçekten yeni kayıt (fetchMemberRecord hata atmadan null döndü)
        if (STATE.profile.onboarding_completed || STATE.pendingSignupNotifSync) {
          STATE.pendingSignupNotifSync = false;
          await syncProfileToCloud(false);
        }
      }
      await loadShortlistFromCloud();
    } catch (e) {
      // ASLA bulut profilini geçici ağ hatasında sıfırlama!
      STATE.cloudFetchFailed = true;
      const errTxt = document.getElementById("cloud-sync-error-text");
      if (errTxt) {
        errTxt.textContent = "Bulut profilinize şu an erişilemedi (" + (e.message || "ağ hatası") + "). Yerel verileriniz güvenle korundu.";
      }
    }
    updateCloudBanner();
    reEvaluateAndRender();
  }

  async function robotRetryCloudSync() {
    showToast("Bulut bağlantısı yeniden deneniyor...");
    await loadProfileFromCloud();
  }

  async function loadShortlistFromCloud() {
    if (!STATE.fbUser || !root.KPRFirebase || typeof root.KPRFirebase.listShortlist !== "function") return;
    try {
      const rows = await root.KPRFirebase.listShortlist(STATE.fbUser);
      if (Array.isArray(rows) && rows.length) {
        const merged = new Map();
        rows.forEach((r) => {
          const jid = String(r.job_id);
          merged.set(jid, {
            job_id: jid,
            job_title: r.job_title || "",
            institution: r.institution || "",
            deadline_date: r.deadline_date || "",
            status: r.status || "saved",
            notes: r.notes || ""
          });
          if (r.checklist_json && typeof r.checklist_json === "object" && Object.keys(r.checklist_json).length) {
            STATE.checklists[jid] = Object.assign({}, STATE.checklists[jid] || {}, r.checklist_json);
          }
        });
        // Yerel misafir sepetindekileri de koru
        STATE.shortlist.forEach((item) => {
          const jid = String(item.job_id);
          if (!merged.has(jid) && merged.size < MAX_SHORTLIST) {
            merged.set(jid, item);
            root.KPRFirebase.upsertShortlistItem(item, STATE.fbUser).catch(() => {});
          }
        });
        STATE.shortlist = Array.from(merged.values()).slice(0, MAX_SHORTLIST);
        saveLocalShortlist();
        saveLocalChecklists();
      } else if (STATE.shortlist.length) {
        for (const item of STATE.shortlist.slice(0, MAX_SHORTLIST)) {
          root.KPRFirebase.upsertShortlistItem(
            Object.assign({}, item, { checklist_json: STATE.checklists[String(item.job_id)] || {} }),
            STATE.fbUser
          ).catch(() => {});
        }
      }
      updateShortlistBadges();
    } catch (_) {}
  }

  function updateCloudBanner() {
    const errEl = document.getElementById("cloud-sync-error-banner");
    if (errEl) errEl.style.display = STATE.cloudFetchFailed ? "flex" : "none";
  }

  /* =====================================================================
     AUTH MODAL & HESAP İŞLEMLERİ
     ===================================================================== */
  function openAuthModal(mode = "login") {
    robotSwitchAuthMode(mode);
    const inApp = detectInAppBrowser();
    const banner = document.getElementById("inapp-browser-banner");
    const nameEl = document.getElementById("inapp-browser-name");
    if (banner) banner.style.display = inApp ? "block" : "none";
    if (nameEl && inApp) nameEl.textContent = inApp;
    const guestCont = document.getElementById("guest-modal-continue-btn");
    if (guestCont) guestCont.style.display = STATE.flag.allow_guest !== false ? "inline-flex" : "none";
    const msgBox = document.getElementById("auth-msg-box");
    if (msgBox) { msgBox.className = "auth-msg-box"; msgBox.textContent = ""; }
    openModal("auth-modal");
  }

  function robotSwitchAuthMode(mode) {
    STATE.authMode = mode === "signup" ? "signup" : "login";
    const lBtn = document.getElementById("auth-tab-login");
    const sBtn = document.getElementById("auth-tab-signup");
    const nameWrap = document.getElementById("auth-name-wrap");
    const consentGroup = document.getElementById("auth-consent-group");
    const notifOptin = document.getElementById("auth-notif-optin");
    const subBtn = document.getElementById("auth-submit-btn");
    if (lBtn) lBtn.classList.toggle("active", STATE.authMode === "login");
    if (sBtn) sBtn.classList.toggle("active", STATE.authMode === "signup");
    if (nameWrap) nameWrap.style.display = STATE.authMode === "signup" ? "block" : "none";
    if (consentGroup) consentGroup.style.display = STATE.authMode === "signup" ? "flex" : "none";
    if (notifOptin) {
      notifOptin.style.display = STATE.authMode === "signup" ? "block" : "none";
      if (STATE.authMode === "signup") {
        const nc = ensureProfileNotificationChannels(STATE.profile, "");
        const emChk = document.getElementById("auth-nc-email-en");
        const tgChk = document.getElementById("auth-nc-tg-en");
        const tgInp = document.getElementById("auth-nc-tg-id");
        const pushChk = document.getElementById("auth-nc-push-en");
        if (emChk) emChk.checked = Boolean(nc.email_enabled);
        if (tgChk) tgChk.checked = Boolean(nc.telegram_enabled);
        if (tgInp) tgInp.value = nc.telegram_chat_id || "";
        if (pushChk) pushChk.checked = Boolean(nc.web_push_enabled);
        onNotifChannelToggle("auth");
      }
    }
    if (subBtn) subBtn.textContent = STATE.authMode === "signup" ? "Ücretsiz Hesap Oluştur" : "Giriş Yap";
  }

  function setAuthMsg(text, type = "err") {
    const el = document.getElementById("auth-msg-box");
    if (!el) return;
    el.className = "auth-msg-box " + type;
    el.textContent = text;
  }

  function collectRobotConsents() {
    const termsChk = document.getElementById("terms-consent-chk");
    const kvkkChk = document.getElementById("kvkk-consent-chk");
    const termsWrap = document.getElementById("terms-consent-wrap");
    const kvkkWrap = document.getElementById("kvkk-consent-wrap");
    if (termsWrap) termsWrap.classList.remove("consent-error");
    if (kvkkWrap) kvkkWrap.classList.remove("consent-error");
    if (termsChk && !termsChk.checked) {
      if (termsWrap) termsWrap.classList.add("consent-error");
      setAuthMsg("Devam etmek için Üyelik Sözleşmesi ve Kullanım Koşulları onay kutusunu işaretleyin.");
      termsChk.focus();
      return null;
    }
    if (kvkkChk && !kvkkChk.checked) {
      if (kvkkWrap) kvkkWrap.classList.add("consent-error");
      setAuthMsg("Devam etmek için KVKK Aydınlatma Metni ve Zorunlu Çerezler onay kutusunu işaretleyin.");
      kvkkChk.focus();
      return null;
    }
    return {
      version: "2027-01-v2",
      accepted_at: new Date().toISOString(),
      terms_accepted: true,
      kvkk_acknowledged: true,
      mandatory_cookies_acknowledged: true,
      robot_profile_explicit_consent: Boolean(document.getElementById("robot-explicit-consent-chk")?.checked),
      marketing_email_consent: Boolean(document.getElementById("marketing-consent-chk")?.checked)
    };
  }

  function requireKvkkChecked() {
    return Boolean(collectRobotConsents());
  }

  async function robotGoogleSignIn() {
    let consents = null;
    if (STATE.authMode === "signup") {
      consents = collectRobotConsents();
      if (!consents) return;
    }
    if (!root.KPRFirebase) { setAuthMsg("Firebase bağlantısı hazır değil."); return; }
    try {
      if (consents) {
        STATE.profile.legal_consents = consents;
        STATE.pendingSignupNotifSync = true;
      }
      await root.KPRFirebase.signInWithGoogle();
      closeModal("auth-modal");
      showToast("Google hesabınızla bağlandınız ✓");
    } catch (e) {
      setAuthMsg(root.KPRFirebase.translateFirebaseError ? root.KPRFirebase.translateFirebaseError(e) : (e.message || "Giriş hatası"));
    }
  }

  async function robotHandleAuthSubmit(ev) {
    ev.preventDefault();
    let consents = null;
    if (STATE.authMode === "signup") {
      consents = collectRobotConsents();
      if (!consents) return;
    }
    if (!root.KPRFirebase) { setAuthMsg("Firebase bağlantısı hazır değil."); return; }
    const email = (document.getElementById("auth-email")?.value || "").trim();
    const pass = document.getElementById("auth-password")?.value || "";
    const fullName = (document.getElementById("auth-fullname")?.value || "").trim();
    const btn = document.getElementById("auth-submit-btn");
    if (btn) btn.disabled = true;
    try {
      if (STATE.authMode === "signup") {
        const emEn = Boolean(document.getElementById("auth-nc-email-en")?.checked || (consents && consents.marketing_email_consent));
        const tgEn = Boolean(document.getElementById("auth-nc-tg-en")?.checked);
        const tgId = (document.getElementById("auth-nc-tg-id")?.value || "").trim();
        const pushEn = Boolean(document.getElementById("auth-nc-push-en")?.checked);
        const nc = ensureProfileNotificationChannels(STATE.profile, email);
        nc.email_enabled = emEn;
        if (emEn && !nc.email_address) nc.email_address = email;
        nc.telegram_enabled = tgEn;
        if (tgId) nc.telegram_chat_id = tgId;
        nc.web_push_enabled = pushEn;
        ensureProfileNotificationChannels(STATE.profile, email);
        if (consents) STATE.profile.legal_consents = consents;
        STATE.pendingSignupNotifSync = true;
        await root.KPRFirebase.signUpWithEmail(email, pass, fullName);
        if (fullName) STATE.profile.full_name = fullName;
        saveLocalProfile();
        showToast("Hesabınız oluşturuldu ✓");
      } else {
        await root.KPRFirebase.signInWithEmail(email, pass);
        showToast("Giriş başarılı ✓");
      }
      closeModal("auth-modal");
    } catch (e) {
      setAuthMsg(root.KPRFirebase.translateFirebaseError ? root.KPRFirebase.translateFirebaseError(e) : (e.message || "Hata"));
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  async function robotResetPassword() {
    const email = (document.getElementById("auth-email")?.value || "").trim();
    if (!email) { setAuthMsg("Şifre sıfırlama bağlantısı için önce e-posta adresinizi yazın."); return; }
    try {
      await root.KPRFirebase.sendPasswordReset(email);
      setAuthMsg("Şifre sıfırlama bağlantısı e-postanıza gönderildi.", "ok");
    } catch (e) {
      setAuthMsg(e.message || "Sıfırlama e-postası gönderilemedi.");
    }
  }

  async function robotResendVerification() {
    if (!STATE.fbUser) return;
    try {
      await STATE.fbUser.sendEmailVerification();
      showToast("Doğrulama e-postası yeniden gönderildi ✓");
    } catch (e) {
      showToast("E-posta gönderilemedi: " + (e.message || ""));
    }
  }

  async function robotCheckVerification() {
    if (!STATE.fbUser) return;
    try {
      await STATE.fbUser.reload();
      if (root.KPRFirebase && typeof root.KPRFirebase.getIdToken === "function") {
        await root.KPRFirebase.getIdToken(true);
      }
      if (STATE.fbUser.emailVerified) {
        showToast("E-posta adresiniz doğrulandı ✓");
        await loadProfileFromCloud();
        renderWorkspace();
      } else {
        showToast("Henüz doğrulanmamış görünüyor — gelen kutunuzu / spam klasörünü kontrol edin.");
      }
    } catch (e) {
      showToast("Kontrol hatası: " + (e.message || ""));
    }
  }

  async function robotLogout() {
    try {
      if (root.KPRFirebase && STATE.fbUser) await root.KPRFirebase.signOut();
    } catch (_) {}
    STATE.fbUser = null;
    clearAllLocalUserData();
    showToast("Oturum kapatıldı ve bu cihazdaki profil verileri temizlendi ✓");
    renderWorkspace();
  }

  async function robotDeleteAccount() {
    if (!STATE.fbUser || !root.KPRFirebase) return;
    if (!confirm("KVKK kapsamında hesabınız, kariyer profiliniz ve tercih sepetiniz kalıcı olarak silinecek. Onaylıyor musunuz?")) return;
    try {
      await root.KPRFirebase.deleteMemberSelf(STATE.fbUser);
      STATE.fbUser = null;
      clearAllLocalUserData();
      closeModal("profile-modal");
      showToast("Hesabınız ve tüm verileriniz kalıcı olarak silindi ✓");
      renderWorkspace();
    } catch (e) {
      if (e && (e.code === "requires_recent_login" || e.requires_recent_login)) {
        showToast("Güvenlik gereği hesap silme için önce çıkış yapıp yeniden giriş yapmanız gerekiyor.");
      } else {
        showToast("Hesap silinemedi: " + (e.message || "Hata"));
      }
    }
  }

  function robotCopyCurrentUrl() {
    navigator.clipboard?.writeText(window.location.href).then(() => showToast("Bağlantı kopyalandı — Chrome/Safari'de açabilirsiniz ✓"));
  }

  /* =====================================================================
     213-KODLU BÖLÜM ÖSYM AUTOCOMPLETE & OPSİYONEL BİLDİRİM KANALLARI (v4.0)
     ===================================================================== */
  function getDeptCatalogEntries() {
    const byCode = new Map();
    const addEntry = (code, title, eduLevel, keywords) => {
      const c = String(code || "").trim();
      if (!c || !/^\d{4}$/.test(c)) return;
      const t = String(title || "").trim();
      if (!t) return;
      const kws = Array.isArray(keywords) ? keywords.map((k) => String(k || "")) : [];
      const hay = foldTr([c, t].concat(kws).join(" "));
      byCode.set(c, {
        code: c,
        title: t,
        education_level: String(eduLevel || (c.startsWith("2") ? "ortaogretim" : (c.startsWith("3") ? "onlisans" : "lisans"))),
        keywords: kws,
        normTitle: foldTr(t),
        normHay: hay
      });
    };

    (STATE.osymCodes || []).forEach((item) => {
      if (item && item.category === "mezuniyet") {
        addEntry(item.code, item.title, item.education_level, item.keywords);
      }
    });

    const rulesCodes = STATE.rules && STATE.rules.osym_codes;
    if (Array.isArray(rulesCodes)) {
      rulesCodes.forEach((item) => {
        if (item && (!item.category || item.category === "mezuniyet") && !byCode.has(String(item.code))) {
          addEntry(item.code, item.title || item.name, item.education_level, item.keywords);
        }
      });
    } else if (rulesCodes && typeof rulesCodes === "object") {
      Object.keys(rulesCodes).forEach((codeKey) => {
        const val = rulesCodes[codeKey];
        if (!val || byCode.has(String(codeKey))) return;
        const cat = val.category || "mezuniyet";
        if (cat !== "mezuniyet") return;
        addEntry(codeKey, val.title || val.name, val.education_level, val.keywords);
      });
    }

    return Array.from(byCode.values());
  }

  function searchDepartmentCodes(rawQuery, eduLevel) {
    const all = getDeptCatalogEntries();
    if (!all.length) return [];
    const q = foldTr(rawQuery || "");
    const targetEdu = String(eduLevel || "lisans");

    if (!q) {
      const popular = {
        lisans: ["4001", "4431", "4421", "4419", "4531", "4605", "4459", "4155"],
        onlisans: ["3001", "3179", "3003", "3163", "3249", "3047", "3173", "3290"],
        ortaogretim: ["2001", "2005", "2007", "2003", "2023", "2025", "2053", "2061"]
      }[targetEdu] || ["4001", "3001", "2001"];
      const byC = new Map(all.map((e) => [e.code, e]));
      const out = [];
      popular.forEach((c) => {
        const hit = byC.get(c);
        if (hit) out.push(Object.assign({}, hit, { isSameEdu: true }));
      });
      if (out.length < 8) {
        all.filter((e) => e.education_level === targetEdu && !out.some((x) => x.code === e.code))
          .slice(0, 8 - out.length)
          .forEach((e) => out.push(Object.assign({}, e, { isSameEdu: true })));
      }
      return out.slice(0, 8);
    }

    const tokens = q.split(" ").filter(Boolean);
    const sameEdu = [];
    const otherEdu = [];

    all.forEach((e) => {
      const allMatch = tokens.every((tok) => e.normHay.includes(tok));
      if (!allMatch) return;
      let rank = 50;
      if (e.code === q) rank = 0;
      else if (e.code.startsWith(q)) rank = 5;
      else if (e.normTitle.startsWith(q)) rank = 10;
      else if (e.normTitle.includes(q)) rank = 20;
      else if (e.keywords.some((kw) => foldTr(kw).includes(q))) rank = 25;
      const item = Object.assign({}, e, { _rank: rank, isSameEdu: e.education_level === targetEdu || e.education_level === "tum" });
      if (item.isSameEdu) sameEdu.push(item);
      else otherEdu.push(item);
    });

    const sorter = (a, b) => (a._rank - b._rank) || a.code.localeCompare(b.code);
    sameEdu.sort(sorter);
    otherEdu.sort(sorter);
    return sameEdu.concat(otherEdu).slice(0, 10);
  }

  function getDeptAcDom(scope) {
    return scope === "prof"
      ? {
        inp: document.getElementById("prof-dept"),
        list: document.getElementById("prof-dept-ac"),
        res: document.getElementById("prof-dept-resolved"),
        edu: document.getElementById("prof-edu")?.value || STATE.profile.education_level || "lisans"
      }
      : {
        inp: document.getElementById("wiz-dept-inp"),
        list: document.getElementById("wiz-dept-ac"),
        res: document.getElementById("wiz-dept-resolved"),
        edu: STATE.profile.education_level || "lisans"
      };
  }

  function renderDeptResolvedBadges(scope) {
    const dom = getDeptAcDom(scope);
    if (!dom.res) return;
    const text = (dom.inp ? dom.inp.value : STATE.profile.department_text) || "";
    const edu = dom.edu || "lisans";
    const gen = edu === "lisans" ? "4001" : (edu === "onlisans" ? "3001" : "2001");
    let codes = [gen];
    if (root.KPRCareerEngine) {
      const mapped = root.KPRCareerEngine.mapTextToOsymCodes(text, edu, "mezuniyet", STATE.osymCodes);
      codes = Array.from(new Set([gen].concat(mapped)));
    }
    const specific = codes.filter((c) => c !== gen);
    if (specific.length) {
      dom.res.innerHTML =
        `<span class="ms-pill ms-pass">✓ ÖSYM Eşleşti</span>` +
        specific.slice(0, 4).map((c) => renderOsymCodeChip(c)).join("");
    } else if (text.trim()) {
      dom.res.innerHTML =
        `<span class="dept-resolved-hint">Listeden bölüm seçebilir veya genel ${escHtml(gen)} + metin eşleşmesiyle devam edebilirsiniz.</span>`;
    } else {
      const codeCount = (STATE.osymCodes && STATE.osymCodes.length) ? STATE.osymCodes.length : 392;
      dom.res.innerHTML =
        `<span class="dept-resolved-hint">${codeCount} ÖSYM bölüm kodunda arayabilirsiniz (örn. "uygulamalı ingilizce", "3163", "işletme").</span>`;
    }
  }

  function renderDeptAcDropdown(scope, results) {
    const dom = getDeptAcDom(scope);
    if (!dom.list || !dom.inp) return;
    STATE.deptAcResults[scope] = results;
    STATE.deptAcIndex[scope] = -1;

    if (!results.length) {
      dom.list.innerHTML = `<div class="dept-ac-empty">Eşleşen ÖSYM bölüm kodu bulunamadı — bölüm adınızı serbest metin olarak bırakabilirsiniz.</div>`;
      dom.list.classList.add("open");
      dom.inp.setAttribute("aria-expanded", "true");
      return;
    }

    const hasSame = results.some((r) => r.isSameEdu);
    const hasOther = results.some((r) => !r.isSameEdu);
    let html = "";
    let printedOtherHeader = false;
    if (hasSame) {
      html += `<div class="dept-ac-group-lbl">${escHtml(getEduLabel(dom.edu))} Bölümleri</div>`;
    }
    results.forEach((item, idx) => {
      if (!item.isSameEdu && hasOther && !printedOtherHeader) {
        printedOtherHeader = true;
        html += `<div class="dept-ac-group-lbl">Diğer Öğrenim Düzeylerinden Eşleşmeler</div>`;
      }
      html +=
        `<button type="button" class="dept-ac-item" role="option" data-ac-idx="${idx}" onmousedown="event.preventDefault();selectDeptAcItem('${scope}', ${idx})">` +
          `<span class="dept-ac-main">` +
            `<span class="dept-ac-code">${escHtml(item.code)}</span>` +
            `<span class="dept-ac-title">${escHtml(item.title)}</span>` +
          `</span>` +
          `<span class="dept-ac-edu">${escHtml(getEduLabel(item.education_level))}</span>` +
        `</button>`;
    });
    dom.list.innerHTML = html;
    dom.list.classList.add("open");
    dom.inp.setAttribute("aria-expanded", "true");
  }

  function onDeptAcInput(scope) {
    clearTimeout(STATE.deptAcTimers[scope]);
    const dom = getDeptAcDom(scope);
    if (!dom.inp) return;
    if (scope === "wiz") wizSyncCurrentStepInputs();
    const results = searchDepartmentCodes(dom.inp.value, dom.edu);
    renderDeptAcDropdown(scope, results);
    renderDeptResolvedBadges(scope);
  }

  function closeDeptAc(scope) {
    const dom = getDeptAcDom(scope);
    if (dom.list) dom.list.classList.remove("open");
    if (dom.inp) dom.inp.setAttribute("aria-expanded", "false");
    STATE.deptAcIndex[scope] = -1;
  }

  function scheduleCloseDeptAc(scope) {
    clearTimeout(STATE.deptAcTimers[scope]);
    STATE.deptAcTimers[scope] = setTimeout(() => closeDeptAc(scope), 160);
  }

  function onDeptAcKeydown(ev, scope) {
    const dom = getDeptAcDom(scope);
    const results = STATE.deptAcResults[scope] || [];
    if (!dom.list || !dom.list.classList.contains("open") || !results.length) return;

    if (ev.key === "ArrowDown") {
      ev.preventDefault();
      STATE.deptAcIndex[scope] = (STATE.deptAcIndex[scope] + 1) % results.length;
      updateDeptAcHighlight(scope);
    } else if (ev.key === "ArrowUp") {
      ev.preventDefault();
      STATE.deptAcIndex[scope] = STATE.deptAcIndex[scope] <= 0 ? results.length - 1 : STATE.deptAcIndex[scope] - 1;
      updateDeptAcHighlight(scope);
    } else if (ev.key === "Enter" && STATE.deptAcIndex[scope] >= 0) {
      ev.preventDefault();
      selectDeptAcItem(scope, STATE.deptAcIndex[scope]);
    } else if (ev.key === "Escape") {
      ev.preventDefault();
      closeDeptAc(scope);
    }
  }

  function updateDeptAcHighlight(scope) {
    const dom = getDeptAcDom(scope);
    if (!dom.list) return;
    const activeIdx = STATE.deptAcIndex[scope];
    dom.list.querySelectorAll(".dept-ac-item").forEach((el, i) => {
      el.classList.toggle("active", i === activeIdx);
      if (i === activeIdx && typeof el.scrollIntoView === "function") {
        try { el.scrollIntoView({ block: "nearest" }); } catch (_) {}
      }
    });
  }

  function selectDeptAcItem(scope, idx) {
    const results = STATE.deptAcResults[scope] || [];
    const item = results[Number(idx)];
    const dom = getDeptAcDom(scope);
    if (!item || !dom.inp) return;
    const cleanVal = `${item.code} ${item.title}`;
    dom.inp.value = cleanVal;
    closeDeptAc(scope);

    if (scope === "wiz") {
      if (item.education_level && item.education_level !== "tum" && item.education_level !== STATE.profile.education_level) {
        STATE.profile.education_level = item.education_level;
        STATE.profile.department_text = cleanVal;
        const gen = item.education_level === "lisans" ? "4001" : (item.education_level === "onlisans" ? "3001" : "2001");
        STATE.profile.dept_osym_codes = Array.from(new Set([gen, item.code]));
        saveLocalProfile();
        showToast(`${item.code} (${getEduLabel(item.education_level)}) seçildi — öğrenim düzeyi güncellendi ✓`);
        renderWizard();
        return;
      }
      wizSyncCurrentStepInputs();
      if (!STATE.profile.dept_osym_codes.includes(item.code)) {
        STATE.profile.dept_osym_codes.push(item.code);
        saveLocalProfile();
        updateWizardLivePreview();
      }
      renderDeptResolvedBadges("wiz");
    } else {
      const eduSel = document.getElementById("prof-edu");
      if (eduSel && item.education_level && item.education_level !== "tum" && eduSel.value !== item.education_level) {
        eduSel.value = item.education_level;
        onProfileEduChange();
        showToast(`${item.code} (${getEduLabel(item.education_level)}) seçildi — öğrenim düzeyi güncellendi ✓`);
      }
      renderDeptResolvedBadges("prof");
    }
  }

  function onNotifChannelToggle(scope) {
    if (scope === "auth") {
      const tgEn = Boolean(document.getElementById("auth-nc-tg-en")?.checked);
      const wrap = document.getElementById("auth-nc-tg-wrap");
      if (wrap) wrap.style.display = tgEn ? "block" : "none";
      return;
    }
    const prefix = scope === "wiz" ? "wiz" : "prof";
    const emEn = Boolean(document.getElementById(`${prefix}-nc-email-en`)?.checked);
    const tgEn = Boolean(document.getElementById(`${prefix}-nc-tg-en`)?.checked);
    const emWrap = document.getElementById(`${prefix}-nc-email-wrap`);
    const tgWrap = document.getElementById(`${prefix}-nc-tg-wrap`);
    if (emWrap) emWrap.style.display = emEn ? "block" : "none";
    if (tgWrap) tgWrap.style.display = tgEn ? "block" : "none";
    if (scope === "wiz") wizSyncCurrentStepInputs();
  }

  function handleWebPushToggle(chkEl, scope) {
    if (!chkEl) return;
    if (!chkEl.checked) {
      if (scope === "wiz") wizSyncCurrentStepInputs();
      return;
    }
    try {
      if (typeof root.Notification === "undefined") {
        chkEl.checked = false;
        showToast("Bu tarayıcı Web Push bildirimlerini desteklemiyor.");
        if (scope === "wiz") wizSyncCurrentStepInputs();
        return;
      }
      if (root.Notification.permission === "granted") {
        showToast("Tarayıcı bildirimleri etkinleştirildi ✓");
        if (scope === "wiz") wizSyncCurrentStepInputs();
        return;
      }
      if (root.Notification.permission === "denied") {
        chkEl.checked = false;
        showToast("Tarayıcı bildirim izni engellenmiş — tarayıcı ayarlarından izin verebilirsiniz.");
        if (scope === "wiz") wizSyncCurrentStepInputs();
        return;
      }
      if (typeof root.Notification.requestPermission === "function") {
        Promise.resolve(root.Notification.requestPermission()).then((perm) => {
          if (perm === "granted") {
            chkEl.checked = true;
            showToast("Tarayıcı bildirimleri açıldı ✓");
          } else {
            chkEl.checked = false;
            showToast("Tarayıcı bildirim izni verilmedi.");
          }
          if (scope === "wiz") wizSyncCurrentStepInputs();
        }).catch(() => {
          chkEl.checked = false;
          if (scope === "wiz") wizSyncCurrentStepInputs();
        });
      }
    } catch (_) {
      chkEl.checked = false;
      if (scope === "wiz") wizSyncCurrentStepInputs();
    }
  }

  /* =====================================================================
     4 ADIMLI REHBERLİ PROFİL SİHİRBAZI + 4 HIZLI PERSONA
     ===================================================================== */
  function applyQuickPersona(key) {
    const preset = QUICK_PERSONAS[key];
    if (!preset) return;
    STATE.profile = Object.assign(createDefaultProfile(), JSON.parse(JSON.stringify(preset)));
    saveLocalProfile();
    reEvaluateAndRender();
    showToast(`${preset.full_name} yüklendi — tüm sonuçları inceleyip profili düzenleyebilirsiniz ✓`);
    if (STATE.fbUser) syncProfileToCloud(false);
  }

  function wizSyncCurrentStepInputs() {
    const p = STATE.profile;
    const g = (id) => document.getElementById(id);

    if (STATE.wizStep === 0) {
      if (g("wiz-dept-inp")) {
        p.department_text = g("wiz-dept-inp").value.trim();
        if (root.KPRCareerEngine) {
          const mapped = root.KPRCareerEngine.mapTextToOsymCodes(p.department_text, p.education_level, "mezuniyet", STATE.osymCodes);
          const gen = p.education_level === "lisans" ? "4001" : (p.education_level === "onlisans" ? "3001" : (p.education_level === "ortaogretim" ? "2001" : null));
          p.dept_osym_codes = Array.from(new Set((gen ? [gen] : []).concat(mapped)));
        }
      }
      if (g("wiz-prior-onlisans")) p.has_prior_onlisans = Boolean(g("wiz-prior-onlisans").checked);
      if (g("wiz-academic-sel")) p.academic_level = g("wiz-academic-sel").value;
      if (g("wiz-disability-sel")) p.disability_status = g("wiz-disability-sel").value;
    } else if (STATE.wizStep === 1) {
      const parseScore = (id) => {
        const el = g(id);
        if (!el) return null;
        const v = String(el.value || "").replace(",", ".").trim();
        if (!v) return null;
        const n = parseFloat(v);
        return Number.isFinite(n) && n >= 0 && n <= 100 ? n : null;
      };
      if (g("wiz-kpss-p3")) p.kpss_scores.P3 = parseScore("wiz-kpss-p3");
      if (g("wiz-kpss-p93")) p.kpss_scores.P93 = parseScore("wiz-kpss-p93");
      if (g("wiz-kpss-p94")) p.kpss_scores.P94 = parseScore("wiz-kpss-p94");
      const effEduW = resolveEffectiveEduForKpss(p.education_level, p.graduation_status, p.has_prior_onlisans);
      const actKeyW = activeScoreKeyForEdu(effEduW);
      if (g("wiz-kpss-date")) {
        let kdVal = g("wiz-kpss-date").value || "";
        if (!kdVal && p.kpss_scores[actKeyW] !== null && p.kpss_scores[actKeyW] >= 40) {
          const defD = resolveKpssDateForEduYear(effEduW, "2026");
          if (defD) {
            kdVal = defD;
            g("wiz-kpss-date").value = defD;
          }
        }
        p.kpss_exam_date = resolveKpssDateForEduYear(effEduW, kdVal);
        const kYr = extractYearFromIso(p.kpss_exam_date);
        p.kpss_exam_year = kYr ? parseInt(kYr, 10) : null;
        const hEl = g("wiz-kpss-date-hint");
        if (hEl) {
          const hintObj = formatKpssYearHint(effEduW, p.kpss_exam_date);
          hEl.className = hintObj.cls;
          hEl.textContent = hintObj.text;
        }
      }
      if (g("wiz-yds-inp")) p.yds_score = parseScore("wiz-yds-inp");
      if (g("wiz-kpss-a-inp")) p.kpss_a_score = parseScore("wiz-kpss-a-inp");
      if (g("wiz-ales-inp")) p.ales_score = parseScore("wiz-ales-inp");
      if (g("wiz-ekpss-inp")) p.ekpss_score = parseScore("wiz-ekpss-inp");
      if (g("wiz-ekpss-date")) p.ekpss_exam_date = g("wiz-ekpss-date").value || "";
    } else if (STATE.wizStep === 2) {
      if (g("wiz-cert-text")) p.certificates_text = g("wiz-cert-text").value.trim();
      if (g("wiz-6225-transcript")) p.has_6225_transcript_exemption = Boolean(g("wiz-6225-transcript").checked);
      if (g("wiz-birth-inp")) {
        const by = parseInt(g("wiz-birth-inp").value, 10);
        p.birth_year = Number.isFinite(by) ? by : null;
      }
      if (g("wiz-gender-sel")) p.gender = g("wiz-gender-sel").value;
      if (g("wiz-4b-sel")) p.employment_4b_status = g("wiz-4b-sel").value;
    } else if (STATE.wizStep === 3) {
      if (g("wiz-cities-inp")) {
        const raw = g("wiz-cities-inp").value.split(",").map((s) => s.trim()).filter(Boolean);
        p.preferred_cities = raw.length ? raw : ["Türkiye Geneli"];
      }
      if (g("wiz-open-4b")) p.open_to_4b = Boolean(g("wiz-open-4b").checked);
      if (g("wiz-open-iskur")) p.open_to_iskur = Boolean(g("wiz-open-iskur").checked);
      if (g("wiz-open-askeri")) p.open_to_askeri = Boolean(g("wiz-open-askeri").checked);
      if (g("wiz-open-academic")) p.open_to_academic = Boolean(g("wiz-open-academic").checked);

      const nc = ensureProfileNotificationChannels(p, (STATE.fbUser && STATE.fbUser.email) || "");
      if (g("wiz-nc-email-en")) nc.email_enabled = Boolean(g("wiz-nc-email-en").checked);
      if (g("wiz-nc-email-addr")) nc.email_address = g("wiz-nc-email-addr").value.trim();
      if (g("wiz-nc-tg-en")) nc.telegram_enabled = Boolean(g("wiz-nc-tg-en").checked);
      if (g("wiz-nc-tg-id")) nc.telegram_chat_id = g("wiz-nc-tg-id").value.trim();
      if (g("wiz-nc-push-en")) nc.web_push_enabled = Boolean(g("wiz-nc-push-en").checked);
      if (g("wiz-nc-trig-new")) nc.alert_new_match = Boolean(g("wiz-nc-trig-new").checked);
      if (g("wiz-nc-trig-3d")) nc.alert_deadline_3d = Boolean(g("wiz-nc-trig-3d").checked);
      if (g("wiz-nc-trig-exp")) nc.alert_applied_expiry = Boolean(g("wiz-nc-trig-exp").checked);
      ensureProfileNotificationChannels(p, (STATE.fbUser && STATE.fbUser.email) || "");
    }
    saveLocalProfile();
    updateWizardLivePreview();
  }

  function wizSelectEdu(edu) {
    wizSyncCurrentStepInputs();
    STATE.profile.education_level = edu;
    const effEdu = resolveEffectiveEduForKpss(edu, STATE.profile.graduation_status, STATE.profile.has_prior_onlisans);
    STATE.profile.kpss_exam_date = resolveKpssDateForEduYear(effEdu, STATE.profile.kpss_exam_date || STATE.profile.kpss_exam_year || "");
    const ky = extractYearFromIso(STATE.profile.kpss_exam_date);
    STATE.profile.kpss_exam_year = ky ? parseInt(ky, 10) : null;
    const gen = edu === "lisans" ? "4001" : (edu === "onlisans" ? "3001" : (edu === "ortaogretim" ? "2001" : null));
    const mapped = root.KPRCareerEngine
      ? root.KPRCareerEngine.mapTextToOsymCodes(STATE.profile.department_text, edu, "mezuniyet", STATE.osymCodes)
      : [];
    STATE.profile.dept_osym_codes = Array.from(new Set((gen ? [gen] : []).concat(mapped)));
    saveLocalProfile();
    renderWizard();
  }

  function wizSelectGrad(grad) {
    wizSyncCurrentStepInputs();
    STATE.profile.graduation_status = grad;
    const effEdu = resolveEffectiveEduForKpss(STATE.profile.education_level, grad, STATE.profile.has_prior_onlisans);
    STATE.profile.kpss_exam_date = resolveKpssDateForEduYear(effEdu, STATE.profile.kpss_exam_date || STATE.profile.kpss_exam_year || "");
    const ky = extractYearFromIso(STATE.profile.kpss_exam_date);
    STATE.profile.kpss_exam_year = ky ? parseInt(ky, 10) : null;
    saveLocalProfile();
    renderWizard();
  }

  function wizToggleCert(code) {
    // Önce formda yazılanları kaydet -> ASLA state-loss olmaz!
    wizSyncCurrentStepInputs();
    const cur = new Set(STATE.profile.cert_osym_codes || []);
    if (cur.has(code)) cur.delete(code);
    else cur.add(code);
    STATE.profile.cert_osym_codes = Array.from(cur);
    saveLocalProfile();
    // Sadece chip sınıfını ve canlı özeti güncelle, inputu sıfırlama
    const btn = document.querySelector(`[data-wiz-cert="${code}"]`);
    if (btn) btn.classList.toggle("selected", cur.has(code));
    updateWizardLivePreview();
  }

  function wizGoToStep(stepIdx) {
    wizSyncCurrentStepInputs();
    STATE.wizStep = Math.max(0, Math.min(3, Number(stepIdx) || 0));
    renderWizard();
  }

  function wizNextStep() {
    wizSyncCurrentStepInputs();
    if (STATE.wizStep < 3) {
      STATE.wizStep++;
      renderWizard();
    } else {
      wizFinish();
    }
  }

  function wizPrevStep() {
    wizSyncCurrentStepInputs();
    if (STATE.wizStep > 0) {
      STATE.wizStep--;
      renderWizard();
    }
  }

  async function wizFinish() {
    wizSyncCurrentStepInputs();
    STATE.profile.onboarding_completed = true;
    saveLocalProfile();
    reEvaluateAndRender();
    showToast("Kişisel atama analiziniz hazır ✓");
    if (STATE.fbUser) {
      const res = await syncProfileToCloud(false);
      if (!res.ok) showToast("Yerel analiz hazır; bulut kaydı uyarı verdi: " + res.error);
    }
  }

  function updateWizardLivePreview() {
    if (!root.KPRCareerEngine) return;
    const ev = evaluateProfileWithEngine(STATE.profile);
    if (!ev) return;
    const pillTxt = document.getElementById("wiz-live-match-text");
    if (pillTxt) {
      pillTxt.textContent = `Anlık Eşleşme: ${ev.active_matches.length} uygun ilan • ${ev.near_miss_jobs.length} kıl payı • ${ev.historical_matches.length} geçmiş taban`;
    }
    const sumEl = document.getElementById("wiz-live-summary");
    if (sumEl) {
      const p = STATE.profile;
      const scKey = ev.score_type;
      const scTxt = ev.user_score !== null ? `${scKey}: ${ev.user_score.toFixed(2)}` : "KPSS Puanı Girilmedi (KPSS'siz / Kura)";
      const deptChips = (ev.dept_osym_codes || []).map((c) => renderOsymCodeChip(c)).join(" ") || "-";
      const certChips = (ev.cert_osym_codes || []).map((c) => renderOsymCodeChip(c)).join(" ") || "Belge seçilmedi";
      sumEl.innerHTML =
        `<div class="sum-row"><span class="sum-k">Geçerli Öğrenim</span><span class="sum-v">${escHtml(getEduLabel(ev.effective_education))} (${p.graduation_status === "ogrenci" ? "Öğrenci" : "Mezun"})</span></div>` +
        `<div class="sum-row"><span class="sum-k">KPSS &amp; Geçerlilik</span><span class="sum-v">${escHtml(scTxt)}</span><span style="font-size:11.5px;color:var(--text-muted);">${escHtml(ev.kpss_status.label)}</span></div>` +
        `<div class="sum-row"><span class="sum-k">Bölüm Kodları</span><div class="osym-chip-list">${deptChips}</div></div>` +
        `<div class="sum-row"><span class="sum-k">Belgeler</span><div class="osym-chip-list">${certChips}</div></div>` +
        `<div class="sum-row"><span class="sum-k">Şehir Tercihi</span><span class="sum-v">${escHtml((p.preferred_cities || ["Türkiye Geneli"]).join(", "))}</span></div>`;
    }
  }

  function renderWizard() {
    const p = STATE.profile;
    document.querySelectorAll(".wiz-step-tab").forEach((btn) => {
      const s = Number(btn.getAttribute("data-step"));
      btn.classList.toggle("active", s === STATE.wizStep);
      btn.classList.toggle("done", s < STATE.wizStep);
    });

    const body = document.getElementById("wiz-step-body");
    const foot = document.getElementById("wiz-step-footer");
    if (!body || !foot) return;

    if (STATE.wizStep === 0) {
      const showPrior = p.education_level === "lisans" && p.graduation_status === "ogrenci";
      body.innerHTML =
        `<h2 class="wiz-step-title">1. Öğrenim Düzeyin ve Bölümün</h2>` +
        `<p class="wiz-step-desc">ÖSYM nitelik kodlarını (2001/3001/4001 ve özel branş kodlarını) doğru eşleştirmemiz için öğrenim durumunu seç.</p>` +
        `<div class="robot-field"><label>Öğrenim Düzeyi</label><div class="quick-chip-row">` +
          `<button type="button" class="quick-chip ${p.education_level === "ilkogretim" ? "selected" : ""}" onclick="wizSelectEdu('ilkogretim')">İlköğretim / Ortaokul</button>` +
          `<button type="button" class="quick-chip ${p.education_level === "ortaogretim" ? "selected" : ""}" onclick="wizSelectEdu('ortaogretim')">Ortaöğretim (Lise)</button>` +
          `<button type="button" class="quick-chip ${p.education_level === "onlisans" ? "selected" : ""}" onclick="wizSelectEdu('onlisans')">Ön Lisans (MYO)</button>` +
          `<button type="button" class="quick-chip ${p.education_level === "lisans" ? "selected" : ""}" onclick="wizSelectEdu('lisans')">Lisans (4+ Yıl)</button>` +
        `</div></div>` +
        `<div class="robot-field"><label>Mezuniyet Durumu</label><div class="quick-chip-row">` +
          `<button type="button" class="quick-chip ${p.graduation_status === "mezun" ? "selected" : ""}" onclick="wizSelectGrad('mezun')">Mezunum</button>` +
          `<button type="button" class="quick-chip ${p.graduation_status === "ogrenci" ? "selected" : ""}" onclick="wizSelectGrad('ogrenci')">Öğrenciyim (Devam Ediyor)</button>` +
        `</div></div>` +
        (showPrior
          ? `<label class="checkbox-row" style="margin-bottom:12px;"><input type="checkbox" id="wiz-prior-onlisans" ${p.has_prior_onlisans ? "checked" : ""} onchange="wizSyncCurrentStepInputs()"><span>Daha önce bitirdiğim <strong>Ön Lisans (MYO)</strong> diplomam var (P93 ile başvurabilirim; işaretli değilse Lise P94 esas alınır).</span></label>`
          : "") +
        `<div class="robot-field dept-ac-field"><label for="wiz-dept-inp">Mezun Olunan / Okunan Bölüm (${(STATE.osymCodes && STATE.osymCodes.length) ? STATE.osymCodes.length : 392} ÖSYM Kodu)</label>` +
          `<div class="dept-ac-wrap">` +
            `<input type="text" id="wiz-dept-inp" class="robot-input" autocomplete="off" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="wiz-dept-ac" value="${escHtml(p.department_text)}" placeholder="Örn: Uygulamalı İngilizce, 3163, İşletme, Hemşirelik, Adalet..." oninput="onDeptAcInput('wiz')" onfocus="onDeptAcInput('wiz')" onkeydown="onDeptAcKeydown(event, 'wiz')" onblur="scheduleCloseDeptAc('wiz')">` +
            `<div class="dept-ac-list" id="wiz-dept-ac" role="listbox" aria-label="Bölüm ÖSYM Kodu Önerileri"></div>` +
          `</div>` +
          `<div class="dept-resolved-bar" id="wiz-dept-resolved"></div>` +
        `</div>` +
        `<div class="profile-edit-grid">` +
          `<div class="robot-field"><label for="wiz-academic-sel">Akademik Derece (Opsiyonel)</label><select id="wiz-academic-sel" class="robot-select" onchange="wizSyncCurrentStepInputs()">` +
            `<option value="" ${!p.academic_level ? "selected" : ""}>Yok (Standart KPSS)</option>` +
            `<option value="yl" ${p.academic_level === "yl" ? "selected" : ""}>Yüksek Lisans</option>` +
            `<option value="doktora" ${p.academic_level === "doktora" ? "selected" : ""}>Doktora</option>` +
            `<option value="docent" ${p.academic_level === "docent" ? "selected" : ""}>Doçent</option>` +
          `</select></div>` +
          `<div class="robot-field"><label for="wiz-disability-sel">Engel / EKPSS Hakkı (Opsiyonel)</label><select id="wiz-disability-sel" class="robot-select" onchange="wizSyncCurrentStepInputs()">` +
            `<option value="" ${!p.disability_status ? "selected" : ""}>Yok</option>` +
            `<option value="var" ${p.disability_status === "var" ? "selected" : ""}>EKPSS / Engelli Kadrolarını Göster</option>` +
          `</select></div>` +
        `</div>`;
    } else if (STATE.wizStep === 1) {
      const effEduW = resolveEffectiveEduForKpss(p.education_level, p.graduation_status, p.has_prior_onlisans);
      const recKey = activeScoreKeyForEdu(effEduW);
      const wHint = formatKpssYearHint(effEduW, p.kpss_exam_date || p.kpss_exam_year || "");
      body.innerHTML =
        `<h2 class="wiz-step-title">2. KPSS Puanların ve YDS</h2>` +
        `<p class="wiz-step-desc">KPSS puanın yoksa boş bırakabilirsin — sistem seni otomatik olarak <strong>KPSS'siz / İŞKUR Kura</strong> ilanlarına ve hazırlık yol haritasına yönlendirir.</p>` +
        `<div class="profile-edit-grid-3">` +
          `<div class="robot-field"><label for="wiz-kpss-p3">KPSS P3 (Lisans) ${recKey === "P3" ? "★" : ""}</label><input type="number" step="0.01" min="40" max="100" id="wiz-kpss-p3" class="robot-input" value="${p.kpss_scores.P3 ?? ""}" placeholder="Örn: 82.40" oninput="wizSyncCurrentStepInputs()"></div>` +
          `<div class="robot-field"><label for="wiz-kpss-p93">KPSS P93 (Ön Lisans) ${recKey === "P93" ? "★" : ""}</label><input type="number" step="0.01" min="40" max="100" id="wiz-kpss-p93" class="robot-input" value="${p.kpss_scores.P93 ?? ""}" placeholder="Örn: 78.50" oninput="wizSyncCurrentStepInputs()"></div>` +
          `<div class="robot-field"><label for="wiz-kpss-p94">KPSS P94 (Lise) ${recKey === "P94" ? "★" : ""}</label><input type="number" step="0.01" min="40" max="100" id="wiz-kpss-p94" class="robot-input" value="${p.kpss_scores.P94 ?? ""}" placeholder="Örn: 75.00" oninput="wizSyncCurrentStepInputs()"></div>` +
        `</div>` +
        `<div class="profile-edit-grid">` +
          `<div class="robot-field"><label for="wiz-kpss-date">KPSS Sınav Yılı (2 Yıllık Geçerlilik İçin)</label><select id="wiz-kpss-date" class="robot-select" onchange="wizSyncCurrentStepInputs()">${buildKpssYearOptionsHtml(effEduW, p.kpss_exam_date || p.kpss_exam_year || "")}</select><div class="${wHint.cls}" id="wiz-kpss-date-hint">${escHtml(wHint.text)}</div></div>` +
          `<div class="robot-field"><label for="wiz-yds-inp">YDS / YÖKDİL Puanı (0–100, Opsiyonel)</label><input type="number" step="0.5" min="0" max="100" id="wiz-yds-inp" class="robot-input" value="${p.yds_score ?? ""}" placeholder="Örn: 70" oninput="wizSyncCurrentStepInputs()"></div>` +
        `</div>` +
        `<div class="profile-edit-grid-3" style="margin-top:8px;">` +
          `<div class="robot-field"><label for="wiz-kpss-a-inp">KPSS A Alan Puanı (Opsiyonel)</label><input type="number" step="0.01" min="40" max="100" id="wiz-kpss-a-inp" class="robot-input" value="${p.kpss_a_score ?? ""}" placeholder="Örn: 80.50" oninput="wizSyncCurrentStepInputs()"></div>` +
          `<div class="robot-field"><label for="wiz-ales-inp">ALES Puanı (Akademik)</label><input type="number" step="0.01" min="50" max="100" id="wiz-ales-inp" class="robot-input" value="${p.ales_score ?? ""}" placeholder="Örn: 75.00" oninput="wizSyncCurrentStepInputs()"></div>` +
          `<div class="robot-field"><label for="wiz-ekpss-inp">EKPSS Puanı (4 Yıl Geçerli)</label><input type="number" step="0.01" min="40" max="100" id="wiz-ekpss-inp" class="robot-input" value="${p.ekpss_score ?? ""}" placeholder="Örn: 78.00" oninput="wizSyncCurrentStepInputs()"></div>` +
        `</div>` +
        (p.disability_status === "var"
          ? `<div class="robot-field" style="margin-top:8px;"><label for="wiz-ekpss-date">EKPSS Sınav Yılı (4 Yıllık Geçerlilik İçin)</label><select id="wiz-ekpss-date" class="robot-select" onchange="wizSyncCurrentStepInputs()">${buildEkpssYearOptionsHtml(p.ekpss_exam_date)}</select></div>`
          : "");
    } else if (STATE.wizStep === 2) {
      const certSet = new Set(p.cert_osym_codes || []);
      body.innerHTML =
        `<h2 class="wiz-step-title">3. Sertifikalar, Yaş ve 4/B Sözleşme Durumu</h2>` +
        `<p class="wiz-step-desc">Sahip olduğun belgeleri işaretle; eksik belgeleri <strong>Kıl Payı &amp; Simülatör</strong> sekmesinde getiri sırasına göre göstereceğiz.</p>` +
        `<div class="quick-chip-row">` +
          CERT_CHIPS.map((c) =>
            `<button type="button" class="quick-chip ${certSet.has(c.code) ? "selected" : ""}" data-wiz-cert="${c.code}" onclick="wizToggleCert('${c.code}')">${escHtml(c.label)}</button>`
          ).join("") +
        `</div>` +
        `<label class="checkbox-row" style="margin-bottom:12px;"><input type="checkbox" id="wiz-6225-transcript" ${p.has_6225_transcript_exemption ? "checked" : ""} onchange="wizSyncCurrentStepInputs()"><span><strong>Üniversite transkriptimde bilgisayar dersi var</strong> (MEB 6225 Bilgisayar Sertifikasından resmi muafiyet sağlar)</span></label>` +
        `<div class="robot-field"><label for="wiz-cert-text">Diğer Sertifikalar (Opsiyonel)</label><input type="text" id="wiz-cert-text" class="robot-input" value="${escHtml(p.certificates_text)}" placeholder="Örn: D sınıfı ehliyet, zabıt katipliği klavye, ilkyardım..." oninput="wizSyncCurrentStepInputs()"></div>` +
        `<div class="profile-edit-grid-3">` +
          `<div class="robot-field"><label for="wiz-birth-inp">Doğum Yılı</label><input type="number" min="1960" max="2009" id="wiz-birth-inp" class="robot-input" value="${p.birth_year ?? ""}" placeholder="Örn: 1998" oninput="wizSyncCurrentStepInputs()"></div>` +
          `<div class="robot-field"><label for="wiz-gender-sel">Cinsiyet (Özel şartlı ilanlar için)</label><select id="wiz-gender-sel" class="robot-select" onchange="wizSyncCurrentStepInputs()">` +
            `<option value="belirtilmedi" ${p.gender === "belirtilmedi" ? "selected" : ""}>Belirtmek İstemiyorum</option>` +
            `<option value="erkek" ${p.gender === "erkek" ? "selected" : ""}>Erkek</option>` +
            `<option value="kadin" ${p.gender === "kadin" ? "selected" : ""}>Kadın</option>` +
          `</select></div>` +
          `<div class="robot-field"><label for="wiz-4b-sel">657/4-B Sözleşme Durumu</label><select id="wiz-4b-sel" class="robot-select" onchange="wizSyncCurrentStepInputs()">` +
            `<option value="" ${!p.employment_4b_status ? "selected" : ""}>Engel Yok / Hiç 4/B Çalışmadım</option>` +
            `<option value="active" ${p.employment_4b_status === "active" ? "selected" : ""}>Halen 4/B Çalışıyorum</option>` +
            `<option value="resigned_lt_1y" ${p.employment_4b_status === "resigned_lt_1y" ? "selected" : ""}>Son 1 Yılda 4/B İstifa Ettim</option>` +
            `<option value="resigned_gt_1y" ${p.employment_4b_status === "resigned_gt_1y" ? "selected" : ""}>1 Yıldan Önce 4/B Feshettim</option>` +
          `</select></div>` +
        `</div>`;
    } else {
      const nc = ensureProfileNotificationChannels(p, (STATE.fbUser && STATE.fbUser.email) || "");
      body.innerHTML =
        `<h2 class="wiz-step-title">4. Şehir, Alım Kanalları &amp; Bildirim Tercihlerin</h2>` +
        `<p class="wiz-step-desc">Hangi şehirleri ve kamu alım kanallarını incelemek istediğini belirle; istersen acil son gün bildirimlerini de seçebilirsin.</p>` +
        `<div class="robot-field"><label for="wiz-cities-inp">Öncelikli Şehirler (virgülle ayırın)</label>` +
          `<input type="text" id="wiz-cities-inp" class="robot-input" value="${escHtml((p.preferred_cities || ["Türkiye Geneli"]).join(", "))}" placeholder="Türkiye Geneli veya Ankara, İstanbul, İzmir" oninput="wizSyncCurrentStepInputs()"></div>` +
        `<div class="checkbox-stack">` +
          `<label class="checkbox-row"><input type="checkbox" id="wiz-open-4b" ${p.open_to_4b !== false ? "checked" : ""} onchange="wizSyncCurrentStepInputs()"><span><strong>4/B Sözleşmeli Personel</strong> alımlarını dahil et</span></label>` +
          `<label class="checkbox-row"><input type="checkbox" id="wiz-open-iskur" ${p.open_to_iskur !== false ? "checked" : ""} onchange="wizSyncCurrentStepInputs()"><span><strong>İŞKUR Sürekli İşçi / KPSS'siz Kura</strong> ilanlarını dahil et</span></label>` +
          `<label class="checkbox-row"><input type="checkbox" id="wiz-open-askeri" ${p.open_to_askeri !== false ? "checked" : ""} onchange="wizSyncCurrentStepInputs()"><span><strong>Askeri / Emniyet / Jandarma</strong> ilanlarını dahil et</span></label>` +
          `<label class="checkbox-row"><input type="checkbox" id="wiz-open-academic" ${p.open_to_academic !== false ? "checked" : ""} onchange="wizSyncCurrentStepInputs()"><span><strong>Akademik Kadro (YÖK / Üniversite)</strong> ilanlarını dahil et</span></label>` +
        `</div>` +
        `<div class="notif-optin-card">` +
          `<div class="notif-optin-head-row">` +
            `<div>` +
              `<h3 class="notif-optin-title">🔔 Opsiyonel İlan &amp; Son Gün Bildirimleri</h3>` +
              `<p class="notif-optin-sub">Opsiyonel — İstediğin zaman profilinden değiştirebilirsin</p>` +
            `</div>` +
            `<span class="status-pill">İsteğe Bağlı</span>` +
          `</div>` +
          `<div class="notif-channels-stack">` +
            `<div class="notif-channel-card">` +
              `<label class="checkbox-row checkbox-row-plain"><input type="checkbox" id="wiz-nc-email-en" ${nc.email_enabled ? "checked" : ""} onchange="onNotifChannelToggle('wiz')"><span><strong>E-posta özeti</strong> — Tercihin kaydedilir (otomatik e-posta servisi aktif olduğunda iletilir)</span></label>` +
              `<div class="notif-channel-extra" id="wiz-nc-email-wrap" style="display:${nc.email_enabled ? "block" : "none"};">` +
                `<label for="wiz-nc-email-addr" class="sr-only">Bildirim E-posta Adresi</label>` +
                `<input type="email" id="wiz-nc-email-addr" class="robot-input" value="${escHtml(nc.email_address || (STATE.fbUser && STATE.fbUser.email) || "")}" placeholder="ornek@eposta.com" oninput="wizSyncCurrentStepInputs()">` +
              `</div>` +
            `</div>` +
            `<div class="notif-channel-card">` +
              `<label class="checkbox-row checkbox-row-plain"><input type="checkbox" id="wiz-nc-tg-en" ${nc.telegram_enabled ? "checked" : ""} onchange="onNotifChannelToggle('wiz')"><span><strong>Telegram Bot anlık uyarı (Aktif Kanal)</strong> — Yeni PDF ilanlar &amp; son 3 gün otomatik iletilir</span></label>` +
              `<div class="notif-channel-extra" id="wiz-nc-tg-wrap" style="display:${nc.telegram_enabled ? "block" : "none"};">` +
                `<label for="wiz-nc-tg-id" class="sr-only">Telegram Chat ID</label>` +
                `<input type="text" id="wiz-nc-tg-id" class="robot-input" value="${escHtml(nc.telegram_chat_id || "")}" placeholder="Chat ID (örn: 123456789)" oninput="wizSyncCurrentStepInputs()">` +
                `<div class="notif-helper-line"><a href="https://t.me/Atamabildirim_bot?start=id" target="_blank" rel="noopener noreferrer"><strong>@Atamabildirim_bot</strong></a> başlatıp <code>/id</code> ile aldığınız Chat ID'yi girin (üye girişi sonrası tek tıkla otomatik bağlanabilirsiniz).</div>` +
              `</div>` +
            `</div>` +
            `<div class="notif-channel-card">` +
              `<label class="checkbox-row checkbox-row-plain"><input type="checkbox" id="wiz-nc-push-en" ${nc.web_push_enabled ? "checked" : ""} onchange="handleWebPushToggle(this, 'wiz')"><span><strong>Tarayıcı bildirimi</strong> — Site açıkken acil son gün &amp; yeni ilan masaüstü uyarısı</span></label>` +
            `</div>` +
          `</div>` +
          `<div class="field-mini-kicker" style="margin-top:10px;margin-bottom:6px;">HANGİ DURUMLARDA BİLDİRİM ALAYIM?</div>` +
          `<div class="notif-triggers-grid">` +
            `<label class="checkbox-row checkbox-row-compact"><input type="checkbox" id="wiz-nc-trig-new" ${nc.alert_new_match !== false ? "checked" : ""} onchange="wizSyncCurrentStepInputs()"><span>Yeni PDF-doğrulanmış ilan</span></label>` +
            `<label class="checkbox-row checkbox-row-compact"><input type="checkbox" id="wiz-nc-trig-3d" ${nc.alert_deadline_3d !== false ? "checked" : ""} onchange="wizSyncCurrentStepInputs()"><span>Son 3 gün &amp; son gün</span></label>` +
            `<label class="checkbox-row checkbox-row-compact"><input type="checkbox" id="wiz-nc-trig-exp" ${nc.alert_applied_expiry !== false ? "checked" : ""} onchange="wizSyncCurrentStepInputs()"><span>Başvurduğum ilanın son günü dolunca</span></label>` +
          `</div>` +
        `</div>`;
    }

    foot.innerHTML =
      `<button type="button" class="btn-robot-secondary" ${STATE.wizStep === 0 ? "disabled" : ""} onclick="wizPrevStep()">← Geri</button>` +
      `<div style="display:flex;gap:8px;flex-wrap:wrap;">` +
        (STATE.wizStep < 3
          ? `<button type="button" class="btn-robot-secondary" onclick="wizFinish()">Hemen Analizi Gör</button><button type="button" class="btn-robot-primary" onclick="wizNextStep()">Sonraki Adım →</button>`
          : `<button type="button" class="btn-robot-primary" onclick="wizFinish()">Kişisel Atama Analizini Başlat →</button>`) +
      `</div>`;

    if (STATE.wizStep === 0) renderDeptResolvedBadges("wiz");
    updateWizardLivePreview();
  }

  /* =====================================================================
     ANA EKRAN YÖNETİMİ & KOMUT ÇUBUĞU
     ===================================================================== */
  function hideAllViews() {
    [
      "robot-passive-view",
      "robot-blocked-view",
      "robot-verify-view",
      "robot-login-required-view",
      "robot-onboarding-view",
      "robot-dashboard-view"
    ].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.style.display = "none";
    });
  }

  function updateCommandBar() {
    const cloudPill = document.getElementById("robot-cloud-pill");
    const summaryEl = document.getElementById("cmd-profile-summary");
    const personaSel = document.getElementById("cmd-persona-sel");
    const editBtn = document.getElementById("cmd-edit-profile-btn");
    const slBtn = document.getElementById("cmd-shortlist-btn");
    const printBtn = document.getElementById("cmd-print-btn");
    const notifAnchor = document.getElementById("cmd-notif-anchor");
    const proBtn = document.getElementById("cmd-pro-btn");
    const loginBtn = document.getElementById("robot-login-cta");
    const logoutBtn = document.getElementById("robot-logout-btn");

    const isDash = STATE.profile.onboarding_completed && Boolean(STATE.evalResult);
    const pwCtx = getUiPaywallContext();
    if (personaSel) {
      personaSel.style.display = isDash ? "inline-flex" : "none";
      if (isDash) renderScenarioSelect();
    }
    if (editBtn) editBtn.style.display = isDash ? "inline-flex" : "none";
    if (slBtn) slBtn.style.display = isDash ? "inline-flex" : "none";
    if (printBtn) printBtn.style.display = isDash ? "inline-flex" : "none";
    if (notifAnchor) notifAnchor.style.display = isDash ? "inline-flex" : "none";
    if (proBtn) {
      const showPro = isDash && (pwCtx.paywallActive || pwCtx.previewOn || !STATE.memberRecord || String(STATE.memberRecord.plan_tier || "free").toLowerCase() === "free");
      proBtn.style.display = showPro ? "inline-flex" : "none";
    }

    if (STATE.fbUser) {
      if (cloudPill) {
        cloudPill.className = "status-pill pill-ok";
        cloudPill.textContent = "Bulut Bağlı: " + (STATE.fbUser.email || "Üye");
      }
      if (loginBtn) loginBtn.style.display = "none";
      if (logoutBtn) logoutBtn.style.display = "inline-flex";
    } else {
      if (cloudPill) {
        cloudPill.className = "status-pill";
        cloudPill.textContent = "Yerel Mod";
      }
      if (loginBtn) loginBtn.style.display = "inline-flex";
      if (logoutBtn) logoutBtn.style.display = "none";
    }

    if (summaryEl && STATE.evalResult) {
      const ev = STATE.evalResult;
      const scStr = ev.user_score !== null ? `${ev.score_type} ${ev.user_score.toFixed(2)}` : "KPSS'siz / Kura";
      const deptStr = STATE.profile.department_text ? ` • ${STATE.profile.department_text.slice(0, 26)}` : "";
      const cityArr = STATE.profile.preferred_cities || [];
      const cityStr = cityArr.length && cityArr[0] !== "Türkiye Geneli" ? ` • ${cityArr.slice(0, 2).join(", ")}` : "";
      summaryEl.textContent = `${getEduLabel(ev.effective_education)} • ${scStr}${deptStr}${cityStr}`;
    }
    updateShortlistBadges();
  }

  function dismissBanner(id) {
    STATE.dismissedBanners[id] = true;
    const el = document.getElementById(id);
    if (el) el.style.display = "none";
  }

  /* =====================================================================
     MODÜL 4: PII'SİZ #p= PAYLAŞIM LİNKİ, 3 KAYITLI SENARYO & JSON İÇE AKTAR
     ===================================================================== */
  function base64UrlEncodeUtf8(str) {
    const bytes = new TextEncoder().encode(str);
    let bin = "";
    for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
  }

  function base64UrlDecodeUtf8(b64) {
    const pad = b64.length % 4 === 0 ? "" : "=".repeat(4 - (b64.length % 4));
    const norm = b64.replace(/-/g, "+").replace(/_/g, "/") + pad;
    const bin = atob(norm);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new TextDecoder().decode(bytes);
  }

  function sanitizeProfileObject(raw) {
    const base = createDefaultProfile();
    if (!raw || typeof raw !== "object") return base;
    const allowedEdu = ["ortaogretim", "onlisans", "lisans"];
    const allowedGrad = ["mezun", "ogrenci"];
    const p = Object.assign({}, base);
    if (typeof raw.full_name === "string") p.full_name = raw.full_name.slice(0, 80);
    if (allowedEdu.includes(raw.education_level)) p.education_level = raw.education_level;
    if (allowedGrad.includes(raw.graduation_status)) p.graduation_status = raw.graduation_status;
    p.has_prior_onlisans = Boolean(raw.has_prior_onlisans);
    if (typeof raw.department_text === "string") p.department_text = raw.department_text.slice(0, 140);
    if (Array.isArray(raw.dept_osym_codes)) {
      p.dept_osym_codes = raw.dept_osym_codes.map((x) => String(x || "").trim()).filter((x) => /^\d{4}$/.test(x)).slice(0, 12);
    }
    const ks = raw.kpss_scores && typeof raw.kpss_scores === "object" ? raw.kpss_scores : {};
    const parseS = (v) => {
      if (v === null || v === undefined || v === "") return null;
      const n = parseFloat(v);
      return Number.isFinite(n) && n >= 0 && n <= 100 ? Math.round(n * 100) / 100 : null;
    };
    p.kpss_scores = { P3: parseS(ks.P3), P93: parseS(ks.P93), P94: parseS(ks.P94) };
    if (typeof raw.kpss_exam_date === "string" && /^\d{4}-\d{2}-\d{2}$/.test(raw.kpss_exam_date)) {
      p.kpss_exam_date = raw.kpss_exam_date;
    }
    p.yds_score = parseS(raw.yds_score);
    if (typeof raw.certificates_text === "string") p.certificates_text = raw.certificates_text.slice(0, 160);
    if (Array.isArray(raw.cert_osym_codes)) {
      p.cert_osym_codes = raw.cert_osym_codes.map((x) => String(x || "").trim()).filter((x) => /^\d{4}$/.test(x)).slice(0, 20);
    }
    p.has_6225_transcript_exemption = Boolean(raw.has_6225_transcript_exemption);
    const by = parseInt(raw.birth_year, 10);
    p.birth_year = (Number.isFinite(by) && by >= 1955 && by <= 2012) ? by : base.birth_year;
    if (typeof raw.birth_date === "string" && /^\d{4}-\d{2}-\d{2}$/.test(raw.birth_date.trim())) {
      p.birth_date = raw.birth_date.trim();
    }
    const parseOptRange = (v, minV, maxV, isInt) => {
      if (v === null || v === undefined || v === "") return null;
      const n = parseFloat(String(v).replace(",", "."));
      if (!Number.isFinite(n) || n < minV || n > maxV) return null;
      return isInt ? Math.round(n) : Math.round(n * 100) / 100;
    };
    p.height_cm = parseOptRange(raw.height_cm, 130, 230, true);
    p.weight_kg = parseOptRange(raw.weight_kg, 35, 200, false);
    p.experience_years = parseOptRange(raw.experience_years, 0, 45, false);
    if (typeof raw.residence_city === "string") {
      p.residence_city = raw.residence_city.trim().slice(0, 40);
    }
    if (["belirtilmedi", "erkek", "kadin"].includes(raw.gender)) p.gender = raw.gender;
    if (["muaf", "yapildi", "tecilli"].includes(raw.military_status)) p.military_status = raw.military_status;
    if (["", "active", "resigned_lt_1y", "resigned_gt_1y"].includes(raw.employment_4b_status)) {
      p.employment_4b_status = raw.employment_4b_status;
    }
    if (["", "yl", "doktora", "docent"].includes(raw.academic_level)) p.academic_level = raw.academic_level;
    if (["", "var"].includes(raw.disability_status)) p.disability_status = raw.disability_status;
    if (Array.isArray(raw.preferred_cities)) {
      const cl = raw.preferred_cities.map((c) => String(c || "").trim().slice(0, 40)).filter(Boolean).slice(0, 10);
      p.preferred_cities = cl.length ? cl : ["Türkiye Geneli"];
    }
    p.strict_city_only = Boolean(raw.strict_city_only);
    p.open_to_kpss_a = raw.open_to_kpss_a !== false;
    p.open_to_4b = raw.open_to_4b !== false;
    p.open_to_iskur = raw.open_to_iskur !== false;
    p.open_to_askeri = raw.open_to_askeri !== false;
    if (typeof raw.telegram_chat_id === "string") p.telegram_chat_id = raw.telegram_chat_id.slice(0, 64);
    p.notif_high = raw.notif_high !== false;
    p.notif_weekly = raw.notif_weekly !== false;
    p.notif_expiry = raw.notif_expiry !== false;
    if (raw.notification_channels && typeof raw.notification_channels === "object") {
      p.notification_channels = raw.notification_channels;
    }
    ensureProfileNotificationChannels(p, "");
    p.onboarding_completed = raw.onboarding_completed !== false;
    return p;
  }

  function encodeProfileToHash(p) {
    // SIFIR PII: full_name, email, telegram_chat_id ve shortlist notları ASLA eklenmez!
    const prof = p || STATE.profile;
    const compact = {
      v: 3,
      e: prof.education_level || "lisans",
      g: prof.graduation_status || "mezun",
      po: prof.has_prior_onlisans ? 1 : 0,
      d: String(prof.department_text || "").slice(0, 100),
      dc: Array.isArray(prof.dept_osym_codes) ? prof.dept_osym_codes.slice(0, 8) : [],
      ks: prof.kpss_scores || {},
      kd: prof.kpss_exam_date || "",
      y: prof.yds_score ?? null,
      cc: Array.isArray(prof.cert_osym_codes) ? prof.cert_osym_codes.slice(0, 14) : [],
      ct: String(prof.certificates_text || "").slice(0, 100),
      tx: prof.has_6225_transcript_exemption ? 1 : 0,
      by: prof.birth_year || null,
      bd: prof.birth_date || "",
      hc: prof.height_cm ?? null,
      wk: prof.weight_kg ?? null,
      ex: prof.experience_years ?? null,
      rc: String(prof.residence_city || "").slice(0, 40),
      gn: prof.gender || "belirtilmedi",
      ms: prof.military_status || "muaf",
      b4: prof.employment_4b_status || "",
      ac: prof.academic_level || "",
      ds: prof.disability_status || "",
      pc: Array.isArray(prof.preferred_cities) ? prof.preferred_cities.slice(0, 6) : ["Türkiye Geneli"],
      sc: prof.strict_city_only ? 1 : 0,
      ka: prof.open_to_kpss_a !== false ? 1 : 0,
      o4: prof.open_to_4b !== false ? 1 : 0,
      oi: prof.open_to_iskur !== false ? 1 : 0,
      oa: prof.open_to_askeri !== false ? 1 : 0
    };
    return base64UrlEncodeUtf8(JSON.stringify(compact));
  }

  function decodeProfileFromHash(hashStr) {
    const h = String(hashStr !== undefined ? hashStr : (window.location.hash || "")).trim();
    const m = h.match(/#?p=([A-Za-z0-9_-]+)/);
    if (!m || !m[1]) return null;
    try {
      const jsonStr = base64UrlDecodeUtf8(m[1]);
      const c = JSON.parse(jsonStr);
      if (!c || typeof c !== "object") return null;
      return sanitizeProfileObject({
        full_name: "",
        education_level: c.e,
        graduation_status: c.g,
        has_prior_onlisans: Boolean(c.po),
        department_text: c.d,
        dept_osym_codes: c.dc,
        kpss_scores: c.ks,
        kpss_exam_date: c.kd,
        yds_score: c.y,
        cert_osym_codes: c.cc,
        certificates_text: c.ct,
        has_6225_transcript_exemption: Boolean(c.tx),
        birth_year: c.by,
        birth_date: c.bd,
        height_cm: c.hc,
        weight_kg: c.wk,
        experience_years: c.ex,
        residence_city: c.rc,
        gender: c.gn,
        military_status: c.ms,
        employment_4b_status: c.b4,
        academic_level: c.ac,
        disability_status: c.ds,
        preferred_cities: c.pc,
        strict_city_only: Boolean(c.sc),
        open_to_kpss_a: c.ka !== 0,
        open_to_4b: c.o4 !== 0,
        open_to_iskur: c.oi !== 0,
        open_to_askeri: c.oa !== 0,
        telegram_chat_id: "",
        onboarding_completed: true
      });
    } catch (_) {
      return null;
    }
  }

  function buildScenarioShortLabel(p) {
    const sk = activeScoreKeyForEdu(p.education_level);
    const sc = p.kpss_scores && p.kpss_scores[sk] != null ? `${sk} ${Number(p.kpss_scores[sk]).toFixed(1)}` : "KPSS'siz";
    const dept = p.department_text ? ` • ${p.department_text.slice(0, 18)}` : "";
    return `${getEduLabel(p.education_level)} • ${sc}${dept}`;
  }

  function copyShareableScenarioLink() {
    try {
      const encoded = encodeProfileToHash(STATE.profile);
      const base = (window.location.origin && window.location.origin !== "null")
        ? `${window.location.origin}${window.location.pathname}`
        : "https://kamupersonelrehberiniz.me/kariyer-robotu/";
      const url = `${base}#p=${encoded}`;
      if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
        navigator.clipboard.writeText(url).then(() => {
          showToast("Paylaşılabilir senaryo linki kopyalandı (kişisel bilgi içermez) 🔗");
        }).catch(() => {
          window.prompt("Paylaşılabilir Senaryo Linki:", url);
        });
      } else {
        window.prompt("Paylaşılabilir Senaryo Linki:", url);
      }
    } catch (_) {
      showToast("Senaryo linki oluşturulamadı.");
    }
  }

  function updateSharedScenarioBanner() {
    const el = document.getElementById("shared-scenario-banner");
    const txt = document.getElementById("shared-scenario-text");
    if (!el) return;
    const isPrev = Boolean(STATE.sharedPreviewBackup);
    el.style.display = isPrev ? "flex" : "none";
    if (isPrev && txt) {
      txt.innerHTML = `<strong>Paylaşılan Senaryo Önizlemesi</strong> (${escHtml(STATE.sharedPreviewLabel || buildScenarioShortLabel(STATE.profile))}) — Mevcut yerel profiliniz korundu.`;
    }
  }

  function applySharedScenarioToProfile() {
    if (!STATE.sharedPreviewBackup) return;
    STATE.sharedPreviewBackup = null;
    STATE.sharedPreviewLabel = "";
    STATE.profile.onboarding_completed = true;
    saveLocalProfile();
    try { history.replaceState(null, "", window.location.pathname + window.location.search); } catch (_) {}
    updateSharedScenarioBanner();
    reEvaluateAndRender();
    if (STATE.fbUser) syncProfileToCloud(false);
    showToast("Paylaşılan senaryo kendi profiliniz olarak kaydedildi ✓");
  }

  function exitSharedScenarioPreview() {
    if (STATE.sharedPreviewBackup) {
      STATE.profile = STATE.sharedPreviewBackup;
      STATE.sharedPreviewBackup = null;
      STATE.sharedPreviewLabel = "";
    }
    try { history.replaceState(null, "", window.location.pathname + window.location.search); } catch (_) {}
    updateSharedScenarioBanner();
    reEvaluateAndRender();
    showToast("Önizlemeden çıkıldı — kendi profilinize dönüldü ✓");
  }

  function renderScenarioSelect() {
    const sel = document.getElementById("cmd-persona-sel");
    if (!sel) return;
    const savedOpts = STATE.savedScenarios.length
      ? `<optgroup label="Kayıtlı Senaryolarım">` +
          STATE.savedScenarios.map((sc) =>
            `<option value="saved:${escHtml(sc.id)}">★ ${escHtml(sc.name)}</option>`
          ).join("") +
        `</optgroup>`
      : "";
    const scLimit = getScenarioLimit();
    const manageOpt = STATE.savedScenarios.length
      ? `<option value="__manage_scenarios__">🗑 Kayıtlı Senaryoları Yönet (${STATE.savedScenarios.length}/${scLimit})</option>`
      : "";
    sel.innerHTML =
      `<option value="">Senaryolarım</option>` +
      savedOpts +
      `<optgroup label="İşlemler">` +
        `<option value="__save_scenario__">💾 Mevcut Profili Senaryo Kaydet</option>` +
        `<option value="__share_link__">🔗 Paylaşılabilir Link Kopyala</option>` +
        manageOpt +
        `<option value="__wizard__">↻ Sihirbazı Aç</option>` +
      `</optgroup>` +
      `<optgroup label="Hazır Örnekler">` +
        `<option value="lisans_iibf">Lisans İİBF • P3 82.4</option>` +
        `<option value="onlisans_buro">Ön Lisans Büro • P93 78.5</option>` +
        `<option value="saglik_hemsire">Hemşirelik • P3 76.2</option>` +
        `<option value="lise_kura">Lise / KPSS'siz Kura</option>` +
      `</optgroup>`;
    sel.value = "";
  }

  function saveCurrentScenario() {
    const pwCtx = getUiPaywallContext();
    const scLimit = getScenarioLimit();
    if (STATE.savedScenarios.length >= scLimit) {
      if (pwCtx.paywallActive && scLimit < 5) {
        showToast(`Ücretsiz planda en fazla ${scLimit} senaryo saklanabilir. Pro ile 5, VIP ile 20 senaryo açılır.`);
        openProUpgradeModal("saved_scenarios");
        return;
      }
      openManageScenariosPopover(`Mevcut planınızda en fazla ${scLimit} senaryo saklayabilirsiniz. Yeni eklemek için mevcutlardan birini silin:`);
      return;
    }
    const defName = buildScenarioShortLabel(STATE.profile);
    const name = window.prompt("Bu senaryoya kısa bir ad verin (maks. 36 karakter):", defName);
    if (!name || !name.trim()) return;
    const cleanProf = JSON.parse(JSON.stringify(STATE.profile));
    STATE.savedScenarios.push({
      id: "sc_" + Date.now().toString(36),
      name: name.trim().slice(0, 36),
      saved_at: new Date().toISOString(),
      profile: cleanProf
    });
    saveLocalScenarios();
    renderScenarioSelect();
    showToast(`"${name.trim().slice(0, 36)}" senaryosu kaydedildi (${STATE.savedScenarios.length}/${scLimit}) ✓`);
  }

  function loadSavedScenario(id) {
    const found = STATE.savedScenarios.find((s) => s.id === id);
    if (!found) return;
    if (STATE.sharedPreviewBackup) {
      STATE.sharedPreviewBackup = null;
      STATE.sharedPreviewLabel = "";
      try { history.replaceState(null, "", window.location.pathname + window.location.search); } catch (_) {}
    }
    STATE.profile = sanitizeProfileObject(JSON.parse(JSON.stringify(found.profile)));
    STATE.profile.onboarding_completed = true;
    saveLocalProfile();
    reEvaluateAndRender();
    showToast(`"${found.name}" senaryosu yüklendi ✓`);
  }

  function deleteSavedScenario(id) {
    STATE.savedScenarios = STATE.savedScenarios.filter((s) => s.id !== id);
    saveLocalScenarios();
    renderScenarioSelect();
    openManageScenariosPopover();
    showToast("Senaryo silindi.");
  }

  function openManageScenariosPopover(introMsg) {
    const kicker = document.getElementById("osym-pop-kicker");
    const title = document.getElementById("osym-pop-title");
    const body = document.getElementById("osym-pop-body");
    const foot = document.getElementById("osym-pop-foot");
    if (!body) return;
    const scLimit = getScenarioLimit();
    if (kicker) kicker.textContent = "KAYITLI SENARYOLARIM";
    if (title) title.textContent = `Senaryo Yöneticisi (${STATE.savedScenarios.length}/${scLimit})`;
    body.innerHTML =
      (introMsg ? `<p style="margin:0 0 10px;font-size:13px;color:var(--ms-warn-fg);">${escHtml(introMsg)}</p>` : "") +
      (STATE.savedScenarios.length
        ? STATE.savedScenarios.map((sc) =>
            `<div class="shortlist-item-row" style="margin-bottom:8px;padding:10px;">` +
              `<div style="flex:1 1 180px;min-width:0;">` +
                `<div style="font-weight:800;font-size:13.5px;">${escHtml(sc.name)}</div>` +
                `<div style="font-size:12px;color:var(--text-secondary);">${escHtml(buildScenarioShortLabel(sc.profile))}</div>` +
              `</div>` +
              `<div style="display:flex;gap:6px;">` +
                `<button type="button" class="btn-robot-secondary btn-sm" onclick="loadSavedScenario('${escHtml(sc.id)}');closeModal('osym-popover')">Yükle</button>` +
                `<button type="button" class="btn-robot-danger btn-sm" onclick="deleteSavedScenario('${escHtml(sc.id)}')">Sil</button>` +
              `</div>` +
            `</div>`
          ).join("")
        : `<p style="margin:0;font-size:13px;color:var(--text-secondary);">Henüz kayıtlı senaryonuz yok.</p>`);
    if (foot) {
      foot.innerHTML =
        (STATE.savedScenarios.length < scLimit
          ? `<button type="button" class="btn-robot-secondary" onclick="closeModal('osym-popover');saveCurrentScenario()">+ Mevcut Profili Kaydet</button>`
          : "") +
        `<button type="button" class="btn-robot-primary" onclick="closeModal('osym-popover')">Kapat</button>`;
    }
    openModal("osym-popover");
  }

  function importProfileJson(ev) {
    const input = ev && ev.target;
    const file = input && input.files && input.files[0];
    if (!file) return;
    if (file.size > 1024 * 1024) {
      showToast("Dosya çok büyük (maks. 1 MB).");
      input.value = "";
      return;
    }
    const reader = new FileReader();
    reader.onload = function () {
      try {
        const parsed = JSON.parse(String(reader.result || ""));
        const rawProf = (parsed && parsed.profile && typeof parsed.profile === "object") ? parsed.profile : parsed;
        if (!rawProf || typeof rawProf !== "object" || (!rawProf.education_level && !rawProf.kpss_scores && !rawProf.department_text)) {
          showToast("Geçersiz profil JSON formatı.");
          return;
        }
        STATE.profile = sanitizeProfileObject(rawProf);
        STATE.profile.onboarding_completed = true;
        if (Array.isArray(parsed.shortlist)) {
          STATE.shortlist = parsed.shortlist.slice(0, MAX_SHORTLIST).map((item, idx) => ({
            job_id: String(item.job_id || item.id || ""),
            source_kind: item.source_kind === "historical" ? "historical" : "active_job",
            rank: idx + 1,
            job_title: String(item.job_title || "").slice(0, 140),
            institution: String(item.institution || "").slice(0, 120),
            deadline_date: String(item.deadline_date || "").slice(0, 20),
            status: ["saved", "applied", "interview", "archived"].includes(item.status) ? item.status : "saved",
            notes: String(item.notes || "").slice(0, 240),
            min_score: item.min_score != null ? Number(item.min_score) : null,
            max_score: item.max_score != null ? Number(item.max_score) : null,
            track: String(item.track || ""),
            is_4b: Boolean(item.is_4b),
            city: String(item.city || "Türkiye Geneli").slice(0, 60),
            employment_regime: String(item.employment_regime || ""),
            application_channel: String(item.application_channel || "")
          })).filter((x) => x.job_id);
          normalizeShortlistItems();
          saveLocalShortlist();
        }
        saveLocalProfile();
        reEvaluateAndRender();
        closeModal("profile-modal");
        if (STATE.fbUser) syncProfileToCloud(false);
        showToast("Profil JSON başarıyla içe aktarıldı ✓");
      } catch (_) {
        showToast("JSON dosyası okunamadı — geçerli bir yedek seçin.");
      } finally {
        input.value = "";
      }
    };
    reader.readAsText(file);
  }

  function onCmdPersonaChange(val) {
    const sel = document.getElementById("cmd-persona-sel");
    if (sel) sel.value = "";
    if (!val) return;
    if (val === "__wizard__") {
      restartOnboarding();
      return;
    }
    if (val === "__save_scenario__") {
      saveCurrentScenario();
      return;
    }
    if (val === "__share_link__") {
      copyShareableScenarioLink();
      return;
    }
    if (val === "__manage_scenarios__") {
      openManageScenariosPopover();
      return;
    }
    if (val.startsWith("saved:")) {
      loadSavedScenario(val.slice(6));
      return;
    }
    applyQuickPersona(val);
  }

  function togglePatronBlurPreview() {
    STATE.previewPaywall = !STATE.previewPaywall;
    if (STATE.previewPaywall) {
      delete STATE.dismissedBanners["patron-preview-banner"];
    }
    updatePatronBlurButtonUi();
    if (STATE.evalResult) {
      renderDashboard();
      updateCommandBar();
      if (document.getElementById("shortlist-modal")?.classList.contains("open")) {
        renderShortlistModalContent();
      }
      if (document.getElementById("pro-upgrade-modal")?.classList.contains("open")) {
        renderProUpgradeModal();
      }
    }
    showToast(STATE.previewPaywall
      ? "Patron Pro Blur Önizleme AÇIK — Free aday deneyimi aktif 👁️"
      : "Patron Pro Blur Önizleme kapatıldı.");
  }

  function updatePatronBlurButtonUi() {
    const btn = document.getElementById("patron-blur-preview-btn");
    const txt = document.getElementById("patron-preview-text");
    const on = Boolean(STATE.previewPaywall);
    if (btn) {
      btn.classList.toggle("btn-patron-blur-on", on);
      btn.textContent = on ? "👁️ Pro Blur: AÇIK (Kapat)" : "👁️ Pro Blur Önizle";
    }
    if (txt) {
      if (!STATE.flag.enabled && STATE.isPatronPreview) {
        txt.innerHTML = on
          ? "<strong>Önizleme Modu + Pro Blur AÇIK:</strong> Robot ziyaretçilere PASİF; Free katman Pro Blur önizlemesi aktif."
          : "<strong>Önizleme Modu:</strong> Robot ziyaretçilere PASİF; yalnızca yönetici oturumuyla görünür.";
      } else if (on) {
        txt.innerHTML = "<strong>Patron Pro Blur Önizleme AÇIK:</strong> Free adayların göreceği buzlu cam (blur) kilitlerini canlı test ediyorsunuz.";
      } else if (STATE.isPatronPreview) {
        txt.innerHTML = "<strong>Patron Yönetici Modu:</strong> Robot yayında; Free katman Pro Blur deneyimini tek tıkla önizleyebilirsiniz.";
      }
    }
  }

  function getMissingRobotProfileFields(profile) {
    if (root.KPRMember && typeof root.KPRMember.getMissingRobotProfileFields === "function") {
      return root.KPRMember.getMissingRobotProfileFields(profile);
    }
    const p = profile && typeof profile === "object" ? profile : {};
    const missing = [];
    const edu = String(p.education_level || "").trim();
    const hasConfirmedEdu = Boolean(p.education_level_confirmed || p.robot_pre_profile_completed || p.onboarding_completed);
    if (!edu || !hasConfirmedEdu) {
      missing.push({ key: "education_level", label: "Öğrenim Düzeyi", fieldId: "prof-edu" });
    }
    const effectiveEdu = resolveEffectiveEduForKpss(edu || "lisans", p.graduation_status, p.has_prior_onlisans);
    const deptText = String(p.department_text || "").trim();
    const genericSet = { "2001": 1, "3001": 1, "4001": 1 };
    const hasSpecificDeptCode = Array.isArray(p.dept_osym_codes) && p.dept_osym_codes.some((c) => c && !genericSet[String(c)]);
    if (effectiveEdu !== "ilkogretim" && !deptText && !hasSpecificDeptCode) {
      missing.push({ key: "department_text", label: "Mezun Olunan Bölüm / ÖSYM Kodu", fieldId: "prof-dept" });
    }
    const kpssScores = p.kpss_scores && typeof p.kpss_scores === "object" ? p.kpss_scores : {};
    const scoreKey = effectiveEdu === "lisans" ? "P3" : (effectiveEdu === "onlisans" ? "P93" : (effectiveEdu === "ortaogretim" ? "P94" : ""));
    const rawScore = scoreKey ? kpssScores[scoreKey] : null;
    const hasScore = rawScore !== null && rawScore !== undefined && rawScore !== "" && Number.isFinite(Number(rawScore));
    if (effectiveEdu !== "ilkogretim" && !hasScore && p.kpss_mode !== "kpss_siz") {
      missing.push({
        key: "kpss_scores",
        label: `KPSS ${scoreKey} Puanı (veya KPSS'siz Seçimi)`,
        fieldId: scoreKey === "P3" ? "prof-kpss-p3" : (scoreKey === "P93" ? "prof-kpss-p93" : "prof-kpss-p94")
      });
    }
    if (hasScore && !String(p.kpss_exam_date || "").trim()) {
      missing.push({ key: "kpss_exam_date", label: "KPSS Sınav Yılı (2 Yıl Geçerlilik)", fieldId: "prof-kpss-date" });
    }
    if (!p.birth_year || !Number.isFinite(Number(p.birth_year))) {
      missing.push({ key: "birth_year", label: "Doğum Yılı (Yaş Şartı Kontrolü)", fieldId: "prof-birth" });
    }
    if (!Array.isArray(p.preferred_cities) || !p.preferred_cities.length) {
      missing.push({ key: "preferred_cities", label: "Tercih Edilen Şehirler", fieldId: "prof-cities" });
    }
    return missing;
  }

  function renderWorkspace() {
    hideAllViews();
    const cmdBar = document.getElementById("robot-command-bar");
    if (cmdBar) cmdBar.style.display = "";
    const previewBanner = document.getElementById("patron-preview-banner");
    const verifyBanner = document.getElementById("email-verify-banner");
    if (previewBanner) {
      const showPrev = ((STATE.isPatronPreview && !STATE.flag.enabled) || STATE.previewPaywall || STATE.isPatronPreview)
        && !STATE.dismissedBanners["patron-preview-banner"];
      previewBanner.style.display = showPrev ? "flex" : "none";
      updatePatronBlurButtonUi();
    }
    if (verifyBanner) verifyBanner.style.display = "none";

    // 1. Pasif / Bakım modu (Yönetici önizlemesi hariç)
    if (!STATE.flag.enabled && !STATE.isPatronPreview) {
      if (cmdBar) cmdBar.style.display = "none";
      const pv = document.getElementById("robot-passive-view");
      const pm = document.getElementById("robot-passive-msg");
      if (pm && STATE.flag.maintenance_message) pm.textContent = STATE.flag.maintenance_message;
      if (pv) pv.style.display = "block";
      updateCommandBar();
      return;
    }

    // 2. Engelli hesap kontrolü
    if (STATE.memberRecord && STATE.memberRecord.is_blocked) {
      const bv = document.getElementById("robot-blocked-view");
      const br = document.getElementById("robot-blocked-reason");
      if (br) br.textContent = STATE.memberRecord.block_reason || "Erişiminiz yönetici tarafından kısıtlanmıştır.";
      if (bv) bv.style.display = "block";
      updateCommandBar();
      return;
    }

    // 3. Zorunlu e-posta doğrulama
    if (STATE.fbUser && STATE.flag.require_email_verification && !STATE.fbUser.emailVerified) {
      const vv = document.getElementById("robot-verify-view");
      const ve = document.getElementById("verify-view-email");
      if (ve) ve.textContent = STATE.fbUser.email || "e-posta adresinize";
      if (vv) vv.style.display = "block";
      if (verifyBanner) verifyBanner.style.display = "flex";
      updateCommandBar();
      return;
    }

    // 4. Misafir kapalı ve oturum yoksa giriş kapısı
    if (!STATE.fbUser && STATE.flag.allow_guest === false) {
      const lv = document.getElementById("robot-login-required-view");
      if (lv) lv.style.display = "block";
      updateCommandBar();
      return;
    }

    // 5. Profil tamamlanmamışsa 4 Adımlı Rehberli Sihirbaz (Giriş duvarı YOK!)
    if (!STATE.profile.onboarding_completed) {
      const ov = document.getElementById("robot-onboarding-view");
      if (ov) ov.style.display = "block";
      const omw = document.getElementById("onboard-missing-welcome");
      if (omw) {
        if (STATE.fbUser) {
          const missingOnb = getMissingRobotProfileFields(STATE.profile);
          const firstName = String(STATE.profile.full_name || STATE.fbUser.displayName || STATE.fbUser.email || "Üye").trim().split(/\s+/)[0].split("@")[0];
          const omwTitle = document.getElementById("onboard-missing-title");
          const omwDesc = document.getElementById("onboard-missing-desc");
          const omwChips = document.getElementById("onboard-missing-chips");
          if (omwTitle) omwTitle.textContent = `Hoş geldin ${firstName}! Atama Robotu İçin Eksik Bilgilerin Var`;
          if (omwDesc) {
            omwDesc.textContent = STATE.profile.robot_pre_profile_skipped
              ? "Üyelik kaydında Atama Robotu bilgilerini atlamıştın. Eksik bilgilerini şimdi girerek sana özel PDF-doğrulanmış kadroları anında görebilirsin."
              : "Hesabın hazır! Aşağıdaki eksik bilgilerini profilini düzenleyerek veya 4 adımlı sihirbazla tamamlayabilirsin.";
          }
          if (omwChips) {
            omwChips.innerHTML = missingOnb.map((m) => `<span class="kpr-missing-chip">${escHtml(m.label)}</span>`).join("");
          }
          omw.style.display = "flex";
        } else {
          omw.style.display = "none";
        }
      }
      renderWizard();
      updateCommandBar();
      return;
    }

    // 6. 5 Sekmeli Profesyonel Danışman Paneli
    const dv = document.getElementById("robot-dashboard-view");
    if (dv) dv.style.display = "block";
    const guestBanner = document.getElementById("guest-convert-banner");
    if (guestBanner) {
      // Komut çubuğunda zaten 'Yerel Mod' rozeti ve 'Buluta Kaydet' butonu olduğu için yedek şeridi gizli tutuyoruz
      guestBanner.style.display = "none";
    }
    const missBanner = document.getElementById("missing-profile-banner");
    if (missBanner) {
      const missingDash = STATE.fbUser ? getMissingRobotProfileFields(STATE.profile) : [];
      if (missingDash.length > 0 && !STATE.dismissedBanners["missing-profile-banner"]) {
        const mTitle = document.getElementById("missing-profile-title");
        const mChips = document.getElementById("missing-profile-chips");
        if (mTitle) mTitle.textContent = `Atama Robotu İçin ${missingDash.length} Eksik Bilginiz Var`;
        if (mChips) mChips.innerHTML = missingDash.map((m) => `<span class="kpr-missing-chip">${escHtml(m.label)}</span>`).join("");
        missBanner.style.display = "flex";
      } else {
        missBanner.style.display = "none";
      }
    }
    renderDashboard();
    updateCommandBar();
  }

  function reEvaluateAndRender() {
    if (!root.KPRCareerEngine) return;
    STATE.evalResult = evaluateProfileWithEngine(STATE.profile);
    renderWorkspace();
  }

  /* =====================================================================
     CANLI ESNEK KARİYER TEZGAHI (SATIR-İÇİ ANLIK HIZLI AYARLAR)
     ===================================================================== */
  function commitLiveTweak() {
    saveLocalProfile();
    reEvaluateAndRender();
    if (STATE.fbUser) syncProfileToCloud(false);
  }

  function toggleWorkbench() {
    STATE.workbenchOpen = !STATE.workbenchOpen;
    renderWorkbench();
  }

  function wbSetMode(mode) {
    STATE.profile.open_to_kpss_a = (mode === "flex");
    if (mode === "net" && STATE.matchFilter === "special_exam") {
      STATE.matchFilter = "all";
    }
    commitLiveTweak();
    showToast(mode === "net" ? "Net Uygunlar modu: yalnızca KPSS B / 4-B / Kura" : "Esnek Keşif modu: KPSS A & Özel Sınav dahil");
  }

  function wbSetEdu(edu) {
    if (!["ortaogretim", "onlisans", "lisans"].includes(edu)) return;
    const prevKey = activeScoreKeyForEdu(STATE.profile.education_level);
    const nextKey = activeScoreKeyForEdu(edu);
    const prevVal = STATE.profile.kpss_scores?.[prevKey];
    STATE.profile.education_level = edu;
    if (STATE.profile.kpss_scores && STATE.profile.kpss_scores[nextKey] == null && prevVal != null) {
      STATE.profile.kpss_scores[nextKey] = prevVal;
    }
    const gen = edu === "lisans" ? "4001" : (edu === "onlisans" ? "3001" : "2001");
    if (root.KPRCareerEngine) {
      const mapped = root.KPRCareerEngine.mapTextToOsymCodes(STATE.profile.department_text, edu, "mezuniyet", STATE.osymCodes);
      STATE.profile.dept_osym_codes = Array.from(new Set([gen].concat(mapped)));
    } else {
      STATE.profile.dept_osym_codes = [gen];
    }
    commitLiveTweak();
  }

  function wbStepScore(delta) {
    const sk = activeScoreKeyForEdu(STATE.profile.education_level);
    if (!STATE.profile.kpss_scores) STATE.profile.kpss_scores = { P3: null, P93: null, P94: null };
    const cur = parseFloat(STATE.profile.kpss_scores[sk] ?? 75);
    const next = Math.max(0, Math.min(100, Math.round(((Number.isFinite(cur) ? cur : 75) + delta) * 10) / 10));
    STATE.profile.kpss_scores[sk] = next;
    commitLiveTweak();
  }

  function wbSetScore(rawVal) {
    const sk = activeScoreKeyForEdu(STATE.profile.education_level);
    if (!STATE.profile.kpss_scores) STATE.profile.kpss_scores = { P3: null, P93: null, P94: null };
    const s = String(rawVal || "").replace(",", ".").trim();
    if (!s) {
      STATE.profile.kpss_scores[sk] = null;
    } else {
      const n = parseFloat(s);
      if (Number.isFinite(n)) STATE.profile.kpss_scores[sk] = Math.max(0, Math.min(100, n));
    }
    commitLiveTweak();
  }

  function wbSetDept(rawText) {
    const txt = String(rawText || "").trim();
    STATE.profile.department_text = txt;
    const edu = STATE.profile.education_level || "lisans";
    const gen = edu === "lisans" ? "4001" : (edu === "onlisans" ? "3001" : "2001");
    if (root.KPRCareerEngine) {
      const mapped = root.KPRCareerEngine.mapTextToOsymCodes(txt, edu, "mezuniyet", STATE.osymCodes);
      STATE.profile.dept_osym_codes = Array.from(new Set([gen].concat(mapped)));
    }
    commitLiveTweak();
  }

  function wbAddCity() {
    const inp = document.getElementById("wb-city-inp");
    const val = (inp ? inp.value : "").trim();
    if (!val) return;
    const cur = (STATE.profile.preferred_cities || []).filter((c) => c && c !== "Türkiye Geneli");
    if (!cur.some((c) => c.toLocaleLowerCase("tr-TR") === val.toLocaleLowerCase("tr-TR"))) {
      cur.push(val);
    }
    STATE.profile.preferred_cities = cur.length ? cur : ["Türkiye Geneli"];
    if (inp) inp.value = "";
    commitLiveTweak();
  }

  function wbRemoveCity(cityName) {
    const cur = (STATE.profile.preferred_cities || []).filter((c) => c !== cityName);
    STATE.profile.preferred_cities = cur.length ? cur : ["Türkiye Geneli"];
    if (STATE.profile.preferred_cities[0] === "Türkiye Geneli") {
      STATE.profile.strict_city_only = false;
    }
    commitLiveTweak();
  }

  function wbToggleStrictCity() {
    const hasCity = (STATE.profile.preferred_cities || []).some((c) => c && c !== "Türkiye Geneli");
    if (!hasCity) {
      showToast("Önce en az bir şehir seçin (örn. Ankara, İstanbul).");
      return;
    }
    STATE.profile.strict_city_only = !STATE.profile.strict_city_only;
    commitLiveTweak();
  }

  function wbToggleChannel(key) {
    STATE.profile[key] = !(STATE.profile[key] !== false);
    commitLiveTweak();
  }

  function renderWorkbench() {
    const p = STATE.profile;
    const ev = STATE.evalResult;
    const body = document.getElementById("wb-body");
    const expBtn = document.getElementById("wb-expand-btn");
    const sumTxt = document.getElementById("wb-summary-text");
    const netBtn = document.getElementById("wb-mode-net");
    const flexBtn = document.getElementById("wb-mode-flex");

    const isFlex = p.open_to_kpss_a !== false;
    if (netBtn) netBtn.classList.toggle("active", !isFlex);
    if (flexBtn) flexBtn.classList.toggle("active", isFlex);

    if (sumTxt && ev) {
      const sk = activeScoreKeyForEdu(p.education_level);
      const scVal = p.kpss_scores?.[sk];
      const scPart = scVal != null ? `${sk} ${Number(scVal).toFixed(1)}` : "KPSS'siz";
      const cities = (p.preferred_cities || []).filter((c) => c && c !== "Türkiye Geneli");
      const cityPart = cities.length ? (p.strict_city_only ? `Sadece ${cities.slice(0, 2).join(", ")}` : cities.slice(0, 2).join(", ")) : "Türkiye Geneli";
      const deptPart = p.department_text ? p.department_text.slice(0, 22) : "Genel Bölüm";
      sumTxt.textContent = `${getEduLabel(p.education_level)} • ${scPart} • ${deptPart} • ${cityPart}`;
    }

    if (expBtn) {
      expBtn.setAttribute("aria-expanded", STATE.workbenchOpen ? "true" : "false");
      expBtn.textContent = STATE.workbenchOpen ? "Gizle ▴" : "Ayarla ▾";
    }
    if (!body) return;
    body.style.display = STATE.workbenchOpen ? "block" : "none";
    if (!STATE.workbenchOpen) return;

    const sk = activeScoreKeyForEdu(p.education_level);
    const scVal = p.kpss_scores?.[sk] ?? "";
    const eduCodes = (STATE.osymCodes || []).filter((c) => c.category === "mezuniyet" && (c.education_level === p.education_level || c.education_level === "tum"));
    const deptOpts = eduCodes.slice(0, 80).map((c) => `<option value="${escHtml(c.title)}">${escHtml(c.code + " — " + c.title)}</option>`).join("");
    const cities81 = (root.KPRCareerEngine && root.KPRCareerEngine.TURKISH_CITIES_81) ? root.KPRCareerEngine.TURKISH_CITIES_81 : [];
    const cityOpts = cities81.map((c) => `<option value="${escHtml(c.name)}"></option>`).join("");
    const pickedCities = (p.preferred_cities || []).filter((c) => c && c !== "Türkiye Geneli");

    body.innerHTML =
      `<div class="wb-grid">` +
        `<div class="wb-cell">` +
          `<span class="wb-lbl">Öğrenim Düzeyi</span>` +
          `<div class="wb-seg-group">` +
            `<button type="button" class="wb-seg-btn ${p.education_level === "ortaogretim" ? "active" : ""}" onclick="wbSetEdu('ortaogretim')">Lise</button>` +
            `<button type="button" class="wb-seg-btn ${p.education_level === "onlisans" ? "active" : ""}" onclick="wbSetEdu('onlisans')">Ön Lisans</button>` +
            `<button type="button" class="wb-seg-btn ${p.education_level === "lisans" ? "active" : ""}" onclick="wbSetEdu('lisans')">Lisans</button>` +
          `</div>` +
        `</div>` +
        `<div class="wb-cell">` +
          `<label class="wb-lbl" for="wb-score-inp">KPSS Puanı (${escHtml(sk)})</label>` +
          `<div class="wb-stepper">` +
            `<button type="button" class="wb-step-btn" onclick="wbStepScore(-1)" aria-label="Puanı 1 azalt">−1</button>` +
            `<input type="number" step="0.1" min="0" max="100" id="wb-score-inp" class="robot-input wb-score-inp" value="${escHtml(scVal)}" placeholder="Yok" onchange="wbSetScore(this.value)">` +
            `<button type="button" class="wb-step-btn" onclick="wbStepScore(1)" aria-label="Puanı 1 artır">+1</button>` +
            `<button type="button" class="wb-step-btn" onclick="wbStepScore(5)" title="Puanım +5 olsa">+5</button>` +
          `</div>` +
        `</div>` +
        `<div class="wb-cell">` +
          `<label class="wb-lbl" for="wb-dept-inp">Bölüm / ÖSYM Kodu</label>` +
          `<input type="text" id="wb-dept-inp" list="wb-dept-datalist" class="robot-input wb-inline-inp" value="${escHtml(p.department_text || "")}" placeholder="Örn: İşletme, Hemşirelik, 4531..." onchange="wbSetDept(this.value)">` +
          `<datalist id="wb-dept-datalist">${deptOpts}</datalist>` +
        `</div>` +
        `<div class="wb-cell">` +
          `<label class="wb-lbl" for="wb-city-inp">Şehir Tercihi (81 İl)</label>` +
          `<div class="wb-city-row">` +
            `<input type="text" id="wb-city-inp" list="wb-city-datalist" class="robot-input wb-inline-inp" placeholder="İl seç / yaz..." onkeydown="if(event.key==='Enter'){event.preventDefault();wbAddCity();}">` +
            `<button type="button" class="btn-robot-secondary btn-xs" onclick="wbAddCity()">Ekle</button>` +
          `</div>` +
          `<datalist id="wb-city-datalist">${cityOpts}</datalist>` +
          `<div class="wb-city-chips">` +
            (pickedCities.length
              ? pickedCities.map((c) => `<span class="wb-city-chip">${escHtml(c)}<button type="button" aria-label="${escHtml(c)} kaldır" onclick="wbRemoveCity('${escHtml(c)}')">&times;</button></span>`).join("")
              : `<span class="wb-city-chip">Tüm Türkiye</span>`) +
          `</div>` +
        `</div>` +
      `</div>` +
      `<div class="wb-channels-bar">` +
        `<div class="wb-channel-chips">` +
          `<button type="button" class="wb-channel-pill ${p.strict_city_only ? "active" : ""}" onclick="wbToggleStrictCity()">${p.strict_city_only ? "✓ " : ""}Sadece Seçili İller</button>` +
          `<button type="button" class="wb-channel-pill ${p.open_to_4b !== false ? "active" : ""}" onclick="wbToggleChannel('open_to_4b')">${p.open_to_4b !== false ? "✓ " : ""}657/4-B</button>` +
          `<button type="button" class="wb-channel-pill ${p.open_to_iskur !== false ? "active" : ""}" onclick="wbToggleChannel('open_to_iskur')">${p.open_to_iskur !== false ? "✓ " : ""}KPSS'siz / Kura</button>` +
          `<button type="button" class="wb-channel-pill ${p.open_to_kpss_a !== false ? "active" : ""}" onclick="wbToggleChannel('open_to_kpss_a')">${p.open_to_kpss_a !== false ? "✓ " : ""}KPSS A / Özel Sınav</button>` +
          `<button type="button" class="wb-channel-pill ${p.open_to_askeri !== false ? "active" : ""}" onclick="wbToggleChannel('open_to_askeri')">${p.open_to_askeri !== false ? "✓ " : ""}Askeri / Emniyet</button>` +
        `</div>` +
        `<button type="button" class="text-link-btn" style="min-height:auto;padding:2px 4px;font-size:12px;" onclick="openProfileModal()">Tüm Belge &amp; YDS Ayarları →</button>` +
      `</div>`;
  }

  /* =====================================================================
     5 SEKMELİ DASHBOARD RENDER
     ===================================================================== */
  function renderDashboard() {
    const ev = STATE.evalResult;
    if (!ev) return;

    // Yeni yüksek eşleşme uyarısı
    const alertBox = document.getElementById("new-match-alert");
    const alertCnt = document.getElementById("new-match-count");
    if (alertBox && alertCnt) {
      const nNew = (ev.new_high_matches || []).length;
      alertBox.style.display = nNew > 0 ? "flex" : "none";
      alertCnt.textContent = String(nNew);
    }

    // 4 KPI Kartı (Matematiksel olarak %100 tutarlı)
    const setTxt = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = String(v); };
    const hiddenSet = new Set(STATE.hiddenJobIds);
    const visibleActive = (ev.active_matches || []).filter((m) => !hiddenSet.has(String(m.job_id || m.id)));
    const ts = ev.track_summary || { kpss_b: 0, special_exam: 0, kura: 0 };
    const directCnt = visibleActive.filter((m) => m.track !== "KPSS_A_KARIYER" && m.track !== "OZEL_SINAV").length;
    const specCnt = visibleActive.filter((m) => m.track === "KPSS_A_KARIYER" || m.track === "OZEL_SINAV").length;

    setTxt("kpi-active-cnt", visibleActive.length);
    setTxt("kpi-active-sub", specCnt > 0
      ? `${directCnt} KPSS B/4-B/Kura • ${specCnt} Özel Sınav`
      : `${directCnt} doğrudan • ${ev.verify_guide_jobs.length} kılavuz`);

    const urg = ev.urgency_summary || { critical_3d: 0, week_7d: 0, upcoming: 0, normal: 0 };
    setTxt("kpi-urgent-cnt", (urg.critical_3d || 0) + (urg.upcoming || 0));
    setTxt("kpi-urgent-sub", `${urg.critical_3d || 0} son 3 gün • ${urg.upcoming || 0} yakında`);

    setTxt("kpi-near-cnt", ev.near_miss_jobs.length);
    setTxt("kpi-near-sub", `${ev.cert_impact_summary.length} getirili belge/dil`);

    setTxt("kpi-shortlist-cnt", STATE.shortlist.length);
    const slMax = getEffectiveShortlistLimit();
    setTxt("kpi-shortlist-sub", `${STATE.shortlist.length}/${slMax} slot • Karşılaştır`);

    // Sekme sayaç rozetleri
    setTxt("badge-matches", visibleActive.length);
    setTxt("badge-nearmiss", ev.near_miss_jobs.length);
    setTxt("badge-eliminated", ev.eliminated_jobs.length);
    setTxt("badge-history", ev.historical_matches.length);

    normalizeShortlistItems();
    renderCoachingBriefing();
    renderWorkbench();
    updateSharedScenarioBanner();
    renderActiveMatchesTab();
    renderNearMissTab();
    renderEliminatedTab();
    renderHistoricalTab();
    renderRoadmapTab();
    updateShortlistBadges();
    renderNotificationCenter();
  }

  /* =====================================================================
     KİŞİSEL KARİYER KOÇLUĞU BRİFİNGİ & CANLI BİLDİRİM MERKEZİ (v4.0)
     ===================================================================== */
  function getTodayTsiIso() {
    return new Date(Date.now() + 3 * 3600000).toISOString().slice(0, 10);
  }

  function parseFlexibleIsoDate(raw) {
    const s = String(raw || "").trim();
    if (!s) return "";
    const isoM = s.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (isoM) return `${isoM[1]}-${isoM[2]}-${isoM[3]}`;
    const trM = s.match(/^(\d{2})\.(\d{2})\.(\d{4})/);
    if (trM) return `${trM[3]}-${trM[2]}-${trM[1]}`;
    return "";
  }

  function getExpiredAppliedShortlistItems() {
    const todayIso = getTodayTsiIso();
    return (STATE.shortlist || []).filter((item) => {
      if (!item || item.source_kind === "historical" || item.status !== "applied") return false;
      const rec = findJobById(item.job_id);
      const endIso = parseFlexibleIsoDate((rec && (rec.application_end_date || rec.end_date_str)) || item.deadline_date);
      return Boolean(endIso && endIso < todayIso);
    });
  }

  function pillarTagClass(tag) {
    const t = foldTr(tag);
    if (t.includes("acil")) return "ms-fail";
    if (t.includes("roi") || t.includes("dil")) return "ms-pass";
    if (t.includes("dogrulama")) return "ms-warn";
    return "ms-info";
  }

  function renderCoachingBriefing() {
    const box = document.getElementById("coaching-briefing-card");
    const ev = STATE.evalResult;
    if (!box) return;
    const pc = ev && ev.profile_coaching;
    if (!pc) {
      box.style.display = "none";
      return;
    }

    const pdfVerifiedMatches = (ev.active_matches || []).filter((m) => m.pdf_verified === true).length;
    const verifiedBadgeHtml = pdfVerifiedMatches > 0
      ? `<span class="ms-pill ms-pdf-verified">✓ ${pdfVerifiedMatches} PDF Doğrulandı</span>`
      : `<span class="ms-pill ms-pass">✓ ${Number(pc.verified_count || 0)} Doğrulanmış İlan</span>`;
    const vgCount = Number(pc.verify_guide_count || (ev.verify_guide_jobs || []).length || 0);
    const expiredApplied = getExpiredAppliedShortlistItems();

    const pillarsHtml = (pc.tactical_pillars || []).slice(0, 3).map((pl) => {
      const cls = pillarTagClass(pl.tag);
      return (
        `<div class="briefing-pillar">` +
          `<div class="briefing-pillar-top">` +
            `<span class="pillar-tag ${cls}">${escHtml(pl.tag || "STRATEJİ")}</span>` +
            (pl.impact ? `<span class="pillar-impact">${escHtml(pl.impact)}</span>` : "") +
          `</div>` +
          `<h3 class="briefing-pillar-title">${escHtml(pl.title || "")}</h3>` +
          `<p class="briefing-pillar-desc">${escHtml(pl.summary || "")}</p>` +
        `</div>`
      );
    }).join("");

    const ctas = [];
    if ((pc.urgent_deadline_count || 0) > 0) {
      ctas.push(`<button type="button" class="btn-robot-primary btn-xs" onclick="kpiJumpToMatches('urgent')">🔴 ${pc.urgent_deadline_count} Acil İlanı İncele (Son 3 Gün) →</button>`);
    }
    if (expiredApplied.length > 0) {
      ctas.push(`<button type="button" class="btn-robot-secondary btn-xs" onclick="openShortlistModal('list')">⏰ ${expiredApplied.length} Başvurunun Süresi Doldu — Sonuç Takibi</button>`);
    }
    if ((pc.near_miss_count || 0) > 0) {
      ctas.push(`<button type="button" class="btn-robot-secondary btn-xs" onclick="robotSwitchTab('tab-nearmiss')">⚡ Kıl Payı Koçluğu (${pc.near_miss_count})</button>`);
    }

    box.style.display = "block";
    box.innerHTML =
      `<div class="briefing-head">` +
        `<span class="robot-kicker">KİŞİSEL KARİYER KOÇLUĞU &amp; GERÇEKÇİ KONUM</span>` +
        `<div class="briefing-seals">` +
          verifiedBadgeHtml +
          (vgCount > 0
            ? `<button type="button" class="ms-pill ms-warn briefing-seal-btn" onclick="robotSwitchTab('tab-matches');setMatchFilter('verify_guide')">⚠ ${vgCount} Kılavuz İncelenmeli</button>`
            : "") +
        `</div>` +
      `</div>` +
      `<h2 class="briefing-headline">${escHtml(pc.headline || "")}</h2>` +
      `<p class="briefing-diagnosis">${escHtml(pc.score_diagnosis || "")}</p>` +
      (pc.language_advantage
        ? `<div class="briefing-lang-strip"><span class="briefing-lang-badge">🌐 Yabancı Dil / Bölüm Avantajı</span><span>${escHtml(pc.language_advantage)}</span></div>`
        : "") +
      (pillarsHtml ? `<div class="briefing-pillars-grid">${pillarsHtml}</div>` : "") +
      (ctas.length ? `<div class="briefing-cta-strip">${ctas.join("")}</div>` : "");
  }

  function buildNotifications() {
    const ev = STATE.evalResult;
    if (!ev) return [];
    const readSet = new Set(STATE.readNotifIds || []);
    const formatNotifJobTitle = (inst, rawTitle) => {
      const iStr = String(inst || "").trim();
      const tStr = String(rawTitle || "").trim();
      let combined = tStr || iStr || "Kamu İlanı";
      if (iStr && tStr) {
        const iLow = iStr.toLocaleLowerCase("tr-TR");
        const tLow = tStr.toLocaleLowerCase("tr-TR");
        combined = tLow.startsWith(iLow) ? tStr : `${iStr} — ${tStr}`;
      }
      if (combined.length > 86) {
        const cut = combined.slice(0, 84);
        const lastSpace = cut.lastIndexOf(" ");
        combined = (lastSpace > 50 ? cut.slice(0, lastSpace) : cut).trim() + "…";
      }
      return combined;
    };

    const list = [];
    const seenKeys = new Set();
    const pushItem = (item) => {
      if (!item || !item.id || seenKeys.has(item.id)) return;
      seenKeys.add(item.id);
      list.push(Object.assign({}, item, { read: readSet.has(item.id) }));
    };

    // 1. Süresi Dolmuş Başvurular (Shortlist status === "applied")
    getExpiredAppliedShortlistItems().forEach((item) => {
      pushItem({
        id: `applied_exp_${item.job_id}`,
        kind: "applied_expired",
        badge: "Başvuru Kapandı",
        badgeCls: "ms-info",
        title: formatNotifJobTitle(item.institution, item.job_title),
        desc: "Başvuru tarihi kapandı — Kurum mülakat/sonuç duyurusunu takip edin.",
        action: { type: "shortlist" }
      });
    });

    // 2. Acil Son Gün / Son 3 Gün (Uygun aktif ilanlar + Sepetteki aktif ilanlar)
    const urgentMap = new Map();
    (ev.active_matches || []).forEach((m) => {
      if (m.days_to_end !== null && m.days_to_end !== undefined && m.days_to_end >= 0 && m.days_to_end <= 3) {
        urgentMap.set(String(m.job_id || m.id), { rec: m, inShortlist: false });
      }
    });
    (STATE.shortlist || []).forEach((sl) => {
      if (sl.source_kind === "historical") return;
      const m = findJobById(sl.job_id);
      if (m && m.days_to_end !== null && m.days_to_end !== undefined && m.days_to_end >= 0 && m.days_to_end <= 3) {
        urgentMap.set(String(sl.job_id), { rec: m, inShortlist: true });
      }
    });
    Array.from(urgentMap.values())
      .sort((a, b) => (a.rec.days_to_end ?? 9) - (b.rec.days_to_end ?? 9))
      .slice(0, 5)
      .forEach(({ rec, inShortlist }) => {
        const jid = String(rec.job_id || rec.id);
        const d = rec.days_to_end;
        pushItem({
          id: `urg_${jid}_${d}`,
          kind: "urgent_3d",
          badge: d === 0 ? "🔴 SON GÜN!" : `🟠 Son ${d} Gün`,
          badgeCls: d === 0 ? "ms-fail" : "ms-warn",
          title: formatNotifJobTitle(rec.institution, rec.title || rec.position),
          desc: inShortlist
            ? `Tercih sepetinizdeki ilanın son başvurusu ${d === 0 ? "BUGÜN" : d + " gün sonra"} (${rec.end_date_str || rec.application_end_date || ""}).`
            : `Şartlarınızı karşılayan ilanın kapanmasına ${d === 0 ? "saatler kaldı" : d + " gün kaldı"} (${rec.end_date_str || rec.application_end_date || ""}).`,
          action: inShortlist ? { type: "shortlist" } : { type: "job", jobId: jid, tab: "tab-matches" }
        });
      });

    // 3. Yeni PDF-Doğrulanmış Uyumlu İlanlar
    const seenJobIds = new Set(STATE.profile.last_seen_job_ids || []);
    const verifiedEligible = (ev.active_matches || []).filter((m) => m.pdf_verified === true);
    const unseenVerified = seenJobIds.size
      ? verifiedEligible.filter((m) => !seenJobIds.has(String(m.job_id || m.id)))
      : verifiedEligible.slice(0, 2);
    unseenVerified.slice(0, 3).forEach((m) => {
      const jid = String(m.job_id || m.id);
      const matchedRows = (m.matched_positions || []).length;
      pushItem({
        id: `new_pdf_${jid}`,
        kind: "new_verified",
        badge: "✓ PDF Doğrulandı",
        badgeCls: "ms-pass",
        title: formatNotifJobTitle(m.institution, m.title || m.position),
        desc: matchedRows > 0
          ? `Resmî PDF kadro tablosunda ${matchedRows} satırla %${m.score} uyum tespit edildi.`
          : `PDF kılavuz doğrulamalı ilan profilinizle %${m.score} uyumlu.`,
        action: { type: "job", jobId: jid, tab: "tab-matches" }
      });
    });

    // 4. En Yüksek Getirili Kıl Payı Fırsat
    const topCi = (ev.cert_impact_summary || [])[0];
    if (topCi) {
      pushItem({
        id: `roi_${topCi.code}_${topCi.unlocked_count}`,
        kind: "near_miss_roi",
        badge: "⚡ Kıl Payı ROI",
        badgeCls: "ms-warn",
        title: `${topCi.code} — ${topCi.title}`,
        desc: `~${topCi.weeks} haftada edinerek +${topCi.unlocked_count} ek ilan/kadronun kilidini açabilirsiniz.`,
        action: { type: "tab", tab: "tab-nearmiss" }
      });
    } else if ((ev.near_miss_jobs || []).length && ev.near_miss_jobs[0].coaching) {
      const nm0 = ev.near_miss_jobs[0];
      pushItem({
        id: `nm_top_${nm0.id}`,
        kind: "near_miss_roi",
        badge: nm0.coaching.urgency_badge || "⚡ Kıl Payı",
        badgeCls: "ms-warn",
        title: formatNotifJobTitle(nm0.institution, nm0.title),
        desc: nm0.coaching.headline || "1–2 belge eksiğiyle kıl payı kaçan fırsat.",
        action: { type: "tab", tab: "tab-nearmiss" }
      });
    }

    return list;
  }

  function maybeFireBrowserNotification(items, nc) {
    try {
      if (!nc || !nc.web_push_enabled) return;
      if (typeof root.Notification === "undefined" || root.Notification.permission !== "granted") return;
      const topUnread = (items || []).find((n) => !n.read && (n.kind === "urgent_3d" || n.kind === "new_verified" || n.kind === "applied_expired"));
      if (!topUnread) return;
      const sig = String(topUnread.id || "");
      if (!sig) return;
      if (sessionStorage.getItem(BROWSER_NOTIF_SESSION_KEY) === sig) return;
      sessionStorage.setItem(BROWSER_NOTIF_SESSION_KEY, sig);
      const n = new root.Notification(`Kamu Atama Robotu • ${topUnread.badge || "Uyarı"}`, {
        body: `${topUnread.title} — ${topUnread.desc}`,
        icon: "/assets/img/apple-touch-icon.png",
        tag: sig
      });
      n.onclick = function () {
        try { root.focus(); } catch (_) {}
        n.close();
      };
    } catch (_) {}
  }

  function renderNotificationCenter() {
    const items = buildNotifications();
    STATE.lastNotifications = items;
    const unreadCnt = items.filter((n) => !n.read).length;

    const badge = document.getElementById("cmd-notif-badge");
    if (badge) {
      badge.textContent = unreadCnt > 9 ? "9+" : String(unreadCnt);
      badge.style.display = unreadCnt > 0 ? "inline-flex" : "none";
    }

    const drawer = document.getElementById("notif-drawer");
    if (!drawer) return;
    const nc = ensureProfileNotificationChannels(STATE.profile, (STATE.fbUser && STATE.fbUser.email) || "");
    maybeFireBrowserNotification(items, nc);

    const itemsHtml = items.length
      ? items.map((n, idx) =>
        `<button type="button" class="notif-item ${n.read ? "read" : "unread"}" onclick="onNotifItemClick(${idx})">` +
          `<span class="notif-dot" aria-hidden="true"></span>` +
          `<div class="notif-item-content">` +
            `<div class="notif-item-top">` +
              `<span class="ms-pill ${escHtml(n.badgeCls || "ms-info")}">${escHtml(n.badge || "Bildirim")}</span>` +
            `</div>` +
            `<div class="notif-item-title">${escHtml(n.title)}</div>` +
            `<div class="notif-item-desc">${escHtml(n.desc)}</div>` +
          `</div>` +
        `</button>`
      ).join("")
      : `<div class="notif-empty">Şu an bekleyen acil uyarı bulunmuyor. Yeni PDF-doğrulanmış ilanlar ve son 3 gün uyarıları burada otomatik görünür.</div>`;

    drawer.innerHTML =
      `<div class="notif-drawer-head">` +
        `<div class="notif-drawer-title"><span>🔔 Bildirim Merkezi</span><span class="status-pill">${unreadCnt} okunmamış</span></div>` +
        `<button type="button" class="banner-dismiss-btn" aria-label="Bildirim merkezini kapat" onclick="closeNotifDrawer()">&times;</button>` +
      `</div>` +
      `<div class="notif-drawer-body">${itemsHtml}</div>` +
      `<div class="notif-drawer-foot">` +
        `<div class="notif-ch-pills">` +
          `<span class="notif-ch-pill ${nc.email_enabled ? "on" : ""}">E-posta: ${nc.email_enabled ? "Açık" : "Kapalı"}</span>` +
          `<span class="notif-ch-pill ${nc.telegram_enabled ? "on" : ""}">Telegram: ${nc.telegram_enabled ? "Açık" : "Kapalı"}</span>` +
          `<span class="notif-ch-pill ${nc.web_push_enabled ? "on" : ""}">Web Push: ${nc.web_push_enabled ? "Açık" : "Kapalı"}</span>` +
        `</div>` +
        `<div class="notif-foot-actions">` +
          `<button type="button" class="btn-robot-secondary btn-xs" onclick="closeNotifDrawer();openProfileModal({focusSection:'notifications'})">⚙ Kanalları Yönet</button>` +
          `<button type="button" class="text-link-btn" style="min-height:32px;padding:4px;font-size:12px;" onclick="markAllNotificationsRead()">Tümünü Okundu İşaretle</button>` +
        `</div>` +
      `</div>`;
  }

  function toggleNotifDrawer(ev) {
    if (ev && typeof ev.stopPropagation === "function") ev.stopPropagation();
    if (STATE.notifDrawerOpen) {
      closeNotifDrawer();
      return;
    }
    renderNotificationCenter();
    STATE.notifDrawerOpen = true;
    const drawer = document.getElementById("notif-drawer");
    const btn = document.getElementById("cmd-notif-btn");
    const backdrop = document.getElementById("notif-backdrop");
    if (drawer) drawer.classList.add("open");
    if (btn) btn.setAttribute("aria-expanded", "true");
    if (backdrop && window.innerWidth <= 768) backdrop.classList.add("open");
  }

  function closeNotifDrawer() {
    STATE.notifDrawerOpen = false;
    const drawer = document.getElementById("notif-drawer");
    const btn = document.getElementById("cmd-notif-btn");
    const backdrop = document.getElementById("notif-backdrop");
    if (drawer) drawer.classList.remove("open");
    if (btn) btn.setAttribute("aria-expanded", "false");
    if (backdrop) backdrop.classList.remove("open");
  }

  function jumpToJobCard(jobId, tabId) {
    const jid = String(jobId || "");
    if (!jid) return;
    STATE.highlightJobId = jid;
    const targetTab = tabId || "tab-matches";
    robotSwitchTab(targetTab);
    if (targetTab === "tab-matches") {
      STATE.matchFilter = "all";
      const searchInp = document.getElementById("match-search-inp");
      if (searchInp) searchInp.value = "";
      const activeList = (STATE.evalResult && STATE.evalResult.active_matches) || [];
      const idx = activeList.findIndex((m) => String(m.job_id || m.id) === jid);
      if (idx >= STATE.matchVisibleCount) STATE.matchVisibleCount = idx + 6;
      renderActiveMatchesTab();
    }
    setTimeout(() => {
      const esc = (typeof CSS !== "undefined" && typeof CSS.escape === "function") ? CSS.escape(jid) : jid.replace(/"/g, "");
      const card = document.querySelector(`[data-job-id="${esc}"]`);
      if (card) card.scrollIntoView({ behavior: "smooth", block: "center" });
    }, 90);
  }

  function onNotifItemClick(idx) {
    const item = (STATE.lastNotifications || [])[Number(idx)];
    if (!item) return;
    if (!STATE.readNotifIds.includes(item.id)) {
      STATE.readNotifIds.push(item.id);
      saveLocalReadNotifs();
    }
    closeNotifDrawer();
    renderNotificationCenter();
    const act = item.action || {};
    if (act.type === "shortlist") {
      openShortlistModal("list");
    } else if (act.type === "job" && act.jobId) {
      jumpToJobCard(act.jobId, act.tab || "tab-matches");
    } else if (act.type === "tab" && act.tab) {
      robotSwitchTab(act.tab);
    }
  }

  function markAllNotificationsRead() {
    const set = new Set(STATE.readNotifIds || []);
    (STATE.lastNotifications || []).forEach((n) => set.add(n.id));
    STATE.readNotifIds = Array.from(set).slice(-200);
    saveLocalReadNotifs();
    if (STATE.evalResult && (STATE.evalResult.active_matches || []).length) {
      const seen = new Set(STATE.profile.last_seen_job_ids || []);
      (STATE.evalResult.active_matches || []).forEach((m) => {
        if (m.pdf_verified) seen.add(String(m.job_id || m.id));
      });
      STATE.profile.last_seen_job_ids = Array.from(seen).slice(-400);
      saveLocalProfile();
    }
    renderNotificationCenter();
    showToast("Tüm bildirimler okundu olarak işaretlendi ✓");
  }

  function robotSwitchTab(tabId) {
    STATE.activeTab = tabId;
    document.querySelectorAll(".robot-tab-btn").forEach((btn) => {
      const isAct = btn.getAttribute("data-tab") === tabId;
      btn.classList.toggle("active", isAct);
      btn.setAttribute("aria-selected", isAct ? "true" : "false");
      btn.setAttribute("tabindex", isAct ? "0" : "-1");
      if (isAct && typeof btn.scrollIntoView === "function") {
        try { btn.scrollIntoView({ behavior: "smooth", block: "nearest", inline: "center" }); } catch (_) {}
      }
    });
    document.querySelectorAll(".tab-panel").forEach((panel) => {
      panel.classList.toggle("active", panel.id === tabId);
    });
  }

  function kpiJumpToMatches(mode) {
    robotSwitchTab("tab-matches");
    setMatchFilter(mode === "urgent" ? "critical_3d" : "all");
  }

  function acknowledgeNewMatches() {
    const ev = STATE.evalResult;
    if (!ev) return;
    const seen = new Set(STATE.profile.last_seen_job_ids || []);
    (ev.new_high_matches || []).forEach((m) => seen.add(String(m.job_id || m.id)));
    STATE.profile.last_seen_job_ids = Array.from(seen).slice(-400);
    saveLocalProfile();
    if (STATE.fbUser) syncProfileToCloud(false);
    const alertBox = document.getElementById("new-match-alert");
    if (alertBox) alertBox.style.display = "none";
  }

  /* =====================================================================
     ÖSYM NİTELİK KODU ÇİPİ & DETAY POPOVER
     ===================================================================== */
  function renderOsymCodeChip(code) {
    const info = STATE.osymMap[String(code)];
    const titleTxt = info ? (info.title.length > 26 ? `${info.title.slice(0, 25).trimEnd()}…` : info.title) : "";
    const shortLbl = info ? `${code} ${titleTxt}` : String(code);
    return `<button type="button" class="osym-code-btn" onclick="openOsymPopover('${escHtml(code)}')" title="Nitelik kodu detayını gör">${escHtml(shortLbl)}</button>`;
  }

  function openOsymPopover(code) {
    const c = String(code);
    const info = STATE.osymMap[c];
    const kicker = document.getElementById("osym-pop-kicker");
    const title = document.getElementById("osym-pop-title");
    const body = document.getElementById("osym-pop-body");
    const foot = document.getElementById("osym-pop-foot");
    if (!body) return;

    if (kicker) kicker.textContent = info ? `ÖSYM KODU • ${String(info.category || "NİTELİK").toUpperCase()}` : "ÖSYM NİTELİK KODU";
    if (title) title.textContent = info ? `${c} — ${info.title}` : `Kod ${c}`;

    const isCert = info && info.category === "sertifika";
    const hasCert = (STATE.profile.cert_osym_codes || []).includes(c);

    body.innerHTML = info
      ? `<p style="margin:0 0 12px;font-size:13.5px;line-height:1.55;color:var(--text-primary);">${escHtml(info.description || info.title)}</p>` +
        `<div class="profile-summary-dl">` +
          `<div class="sum-row"><span class="sum-k">Öğrenim / Kategori</span><span class="sum-v">${escHtml(info.education_level ? getEduLabel(info.education_level) : "Genel / Tüm Düzeyler")}</span></div>` +
          (info.source_authority ? `<div class="sum-row"><span class="sum-k">Yetkili Kurum</span><span class="sum-v">${escHtml(info.source_authority)}</span></div>` : "") +
          (info.acquire_weeks ? `<div class="sum-row"><span class="sum-k">Tahmini Edinme Süresi</span><span class="sum-v">~${info.acquire_weeks} hafta</span></div>` : "") +
        `</div>` +
        (c === "6225" ? `<div class="card-4b-note" style="margin-top:10px;"><strong>Muafiyet Notu:</strong> Lise, ön lisans veya lisans transkriptinde zorunlu/seçmeli bilgisayar dersi bulunan adaylar ayrıca 6225 sertifikası almadan bu şartı karşılar.</div>` : "")
      : `<p style="margin:0;font-size:13.5px;color:var(--text-secondary);">Kod ${escHtml(c)} hakkında özet kayıt bulunamadı. Kesin kapsam için ÖSYM Nitelik Kod Kılavuzu'nu kontrol edin.</p>`;

    if (foot) {
      foot.innerHTML =
        (isCert && !hasCert
          ? `<button type="button" class="btn-robot-secondary" onclick="quickAddCertAndReeval('${escHtml(c)}');closeModal('osym-popover')">+ Profilime Ekle</button>`
          : "") +
        `<button type="button" class="btn-robot-primary" onclick="closeModal('osym-popover')">Kapat</button>`;
    }
    openModal("osym-popover");
  }

  /* =====================================================================
     SEKME 1: UYGUN İLANLAR (ACİLİYET + FİLTRELER + 3-DURUMLU KART + SAYFALAMA)
     ===================================================================== */
  function setMatchFilter(flt) {
    STATE.matchFilter = flt || "all";
    STATE.matchVisibleCount = PAGE_SIZE;
    renderActiveMatchesTab();
  }

  function onMatchSearchOrSort() {
    STATE.matchVisibleCount = PAGE_SIZE;
    renderActiveMatchesTab();
  }

  function loadMoreMatches() {
    STATE.matchVisibleCount += PAGE_SIZE;
    renderActiveMatchesTab();
  }

  function formatUrgencyBadge(m) {
    if (m.is_upcoming) {
      const d = m.days_to_start != null ? `${m.days_to_start} gün sonra başlıyor` : "Yakında Başlıyor";
      return `<span class="ms-pill ms-info">🟢 ${escHtml(d)}</span>`;
    }
    if (m.days_to_end != null) {
      if (m.days_to_end === 0) return `<span class="ms-pill ms-fail">🔴 SON GÜN!</span>`;
      if (m.days_to_end <= 3) return `<span class="ms-pill ms-fail">🔴 Son ${m.days_to_end} Gün</span>`;
      if (m.days_to_end <= 7) return `<span class="ms-pill ms-warn">🟠 ${m.days_to_end} gün kaldı</span>`;
    }
    return "";
  }

  function scoreBandClass(band) {
    if (band === "Yüksek Uyum") return "ms-pass";
    if (band === "Orta Uyum" || band === "Kura / Şans Bazlı") return "ms-info";
    if (band === "KPSS A / Özel Sınav" || band === "Özel Yarışma Sınavı" || band === "Kılavuz İncelenmeli" || band === "Kıl Payı") return "ms-warn";
    return "ms-fail";
  }

  function formatTrackBadge(m) {
    if (m.track === "OZEL_SINAV") return `<span class="ms-pill ms-warn">Özel Yarışma Sınavı</span>`;
    if (m.track === "KPSS_A_KARIYER") return `<span class="ms-pill ms-warn">KPSS A Grubu</span>`;
    if (m.track === "BILISIM_375") return `<span class="ms-pill ms-info">375 KHK Bilişim</span>`;
    if (m.is_kpss_free || m.track === "ISKUR_4D_KURA") return `<span class="ms-pill ms-info">KPSS'siz / Kura</span>`;
    if (m.employment_regime === "KIT_399") return `<span class="ms-pill ms-pass">399 KİT</span>`;
    if (m.is_4b) return `<span class="ms-pill ms-info">657/4-B</span>`;
    return `<span class="status-pill">KPSS B</span>`;
  }

  function formatMarketBandPill(m) {
    const mb = String(m.market_band || "");
    if (!mb || ["Kılavuzda", "Kura / Şans", "Özel Sınav"].includes(mb)) return "";
    const cls = mb === "Güvenli" ? "ms-pass" : (mb === "Hedef" ? "ms-info" : (mb === "Sürpriz" ? "ms-warn" : "ms-fail"));
    const tip = m.estimated_cutoff != null
      ? `Tahmini piyasa tabanı: ~${Number(m.estimated_cutoff).toFixed(1)} puan`
      : "Geçmiş piyasa dağılımına göre tahmin";
    return `<span class="ms-pill ${cls}" title="${escHtml(tip)}">${escHtml(mb)}</span>`;
  }

  function buildDynamicChecklist(m) {
    const ch = getChannelMeta(m && m.application_channel);
    const items = [
      { key: "edevlet_grad", label: "e-Devlet Barkodlu Mezuniyet Belgesi / Diploma teyidi" },
      {
        key: "kpss_doc",
        label: (m && (m.is_kpss_free || m.track === "ISKUR_4D_KURA"))
          ? "T.C. Kimlik Kartı & e-Devlet Öğrenim Belgesi kontrolü"
          : "ÖSYM KPSS Sonuç Belgesi (geçerli yıl & doğru puan türü)"
      },
      { key: "military_record", label: "Askerlik Durum Belgesi & Adli Sicil Kaydı (e-Devlet)" },
      { key: "channel_verify", label: `Resmi kılavuz PDF & ${ch.label} başvuru adımları teyidi` }
    ];
    if (!m) return CHECKLIST_ITEMS.slice();
    const conds = Array.isArray(m.special_conditions) ? m.special_conditions : [];
    const checks = Array.isArray(m.checks) ? m.checks : [];
    const posPool = (Array.isArray(m.matched_positions) && m.matched_positions.length)
      ? m.matched_positions
      : (Array.isArray(m.all_positions) ? m.all_positions : []);

    if (m.is_4b || m.employment_regime === "4B_SOZLESMELI") {
      items.push({ key: "status_4b", label: "657/4-B 1 yıl fesih kuralı & 3+1 kadro şartları teyidi" });
    }
    const needsCert = (Array.isArray(m.missing_certs) && m.missing_certs.length > 0)
      || checks.some((c) => c.gate === "G6");
    if (needsCert) {
      items.push({ key: "cert_date", label: "Gerekli sertifika / ehliyet belgelerinin son başvuru tarihinden önce alınmış olması" });
    }
    const needsYds = Boolean(m.missing_dil)
      || checks.some((c) => c.gate === "G7" && String(c.label || "").toLocaleLowerCase("tr-TR").includes("dil"));
    if (needsYds) {
      items.push({ key: "yds_doc", label: "Geçerli YDS / YÖKDİL sonuç belgesi (son 5 yıl)" });
    }
    if (m.application_channel === "iskur" || conds.includes("ikamet") || posPool.some((r) => Boolean(r && r.residence_city))) {
      items.push({ key: "adnks_ikamet", label: "e-Devlet ADNKS İkametgah (Adres Kayıt) il/ilçe uyumu" });
    }
    if (conds.includes("boy_kilo") || posPool.some((r) => r && (r.height_min_male_cm != null || r.height_min_female_cm != null))) {
      items.push({ key: "boy_kilo", label: "Boy / kilo (VKİ) ve sağlık kurulu ön şart kontrolü" });
    }
    if (conds.includes("tecrube") || posPool.some((r) => r && r.min_experience_years != null)) {
      items.push({ key: "tecrube_sgk", label: "SGK Hizmet Dökümü & mesleki tecrübe belgesi (ıslak/e-imzalı)" });
    }
    const kyRow = posPool.find((r) => r && Array.isArray(r.kpss_years) && r.kpss_years.length);
    if (kyRow) {
      items.push({ key: "kpss_year_doc", label: `KPSS sınav yılı uyumu (${kyRow.kpss_years.join("/")} yılı KPSS sonuç belgesi)` });
    }
    if (posPool.some((r) => r && (r.min_birth_date || r.max_birth_date))) {
      items.push({ key: "birth_date_check", label: "T.C. Kimlik doğum tarihi (gün/ay/yıl) yaş sınırı teyidi" });
    }
    if (conds.includes("mulakat") || m.has_interview) {
      items.push({ key: "mulakat_prep", label: "Sözlü / uygulamalı sınav (mülakat) hazırlık ve kurum duyuru takibi" });
    }
    return items;
  }

  function openChannelGuidePopover(channelKey) {
    const meta = getChannelMeta(channelKey);
    const kicker = document.getElementById("osym-pop-kicker");
    const title = document.getElementById("osym-pop-title");
    const body = document.getElementById("osym-pop-body");
    const foot = document.getElementById("osym-pop-foot");
    if (!body) return;
    if (kicker) kicker.textContent = "BAŞVURU KANALI REHBERİ";
    if (title) title.textContent = meta.label;
    body.innerHTML =
      `<p style="margin:0 0 10px;font-size:13.5px;line-height:1.55;color:var(--text-primary);">${escHtml(meta.howto)}</p>` +
      `<ul style="margin:0;padding-left:18px;display:grid;gap:6px;font-size:12.5px;line-height:1.5;color:var(--text-secondary);">` +
        meta.tips.map((t) => `<li>${escHtml(t)}</li>`).join("") +
      `</ul>`;
    const link = safeUrl(meta.url);
    if (foot) {
      foot.innerHTML =
        (link ? `<a href="${escHtml(link)}" target="_blank" rel="noopener noreferrer" class="btn-robot-secondary">Resmi Portalı Aç ↗</a>` : "") +
        `<button type="button" class="btn-robot-primary" onclick="closeModal('osym-popover')">Kapat</button>`;
    }
    openModal("osym-popover");
  }

  /* =====================================================================
     MODÜL 3: TAKVİM DIŞA AKTARIMI (.ics & GOOGLE TAKVİM)
     ===================================================================== */
  function openCalendarPopover(jobId) {
    const jid = String(jobId);
    const m = findJobById(jid);
    const cal = root.KPRCalendarExport;
    const kicker = document.getElementById("osym-pop-kicker");
    const title = document.getElementById("osym-pop-title");
    const body = document.getElementById("osym-pop-body");
    const foot = document.getElementById("osym-pop-foot");
    if (!body) return;

    if (kicker) kicker.textContent = "TAKVİM HATIRLATICISI (.ICS & GOOGLE)";
    if (title) title.textContent = m ? `${m.institution} — ${(m.title || m.position || "").slice(0, 48)}` : `İlan #${jid}`;

    const hasDate = Boolean(m && (m.application_end_date || m.application_start_date));
    const gUrl = (cal && m && hasDate) ? safeUrl(cal.buildGoogleCalendarUrl(m)) : "";
    const dateLabel = m
      ? (m.is_upcoming
          ? `Başvuru Başlangıç: ${m.start_date_str || m.application_start_date}`
          : (m.application_end_date ? `Son Başvuru: ${m.end_date_str || m.application_end_date}` : "Başvuru Takvimi: Resmi Kılavuzda"))
      : "Başvuru Takvimi: Resmi Kılavuzda";

    body.innerHTML = hasDate
      ? `<div class="profile-summary-dl" style="margin-bottom:12px;">` +
          `<div class="sum-row"><span class="sum-k">Tarih</span><span class="sum-v">${escHtml(dateLabel)}</span></div>` +
          `<div class="sum-row"><span class="sum-k">Otomatik Alarmlar</span><span class="sum-v">2 gün önce ve son 6 saat kala bildirim (RFC 5545 .ics)</span></div>` +
        `</div>` +
        `<div style="display:grid;gap:8px;">` +
          (gUrl ? `<a href="${escHtml(gUrl)}" target="_blank" rel="noopener noreferrer" class="btn-robot-primary" style="width:100%;">📅 Google Takvim'de Aç ↗</a>` : "") +
          `<button type="button" class="btn-robot-secondary" style="width:100%;" onclick="downloadSingleJobIcs('${escHtml(jid)}')">⬇️ .ics İndir (Apple / Outlook / Android)</button>` +
        `</div>`
      : `<p style="margin:0;font-size:13.5px;color:var(--text-secondary);">Bu ilan için kesin başvuru tarihi yalnızca resmi kılavuz PDF içinde yer aldığından otomatik takvim kaydı oluşturulamıyor.</p>`;

    if (foot) {
      foot.innerHTML = `<button type="button" class="btn-robot-secondary" onclick="closeModal('osym-popover')">Kapat</button>`;
    }
    openModal("osym-popover");
  }

  function downloadSingleJobIcs(jobId) {
    const m = findJobById(jobId);
    const cal = root.KPRCalendarExport;
    if (!cal || !m) {
      showToast("Takvim dışa aktarım modülü hazır değil.");
      return;
    }
    const ok = cal.downloadIcsFile([m], `kpr-ilan-${String(jobId)}.ics`, "Kamu Personel Rehberi — Başvuru Hatırlatıcısı");
    showToast(ok ? ".ics takvim dosyası indirildi ✓" : "Bu ilan için geçerli başvuru tarihi bulunamadı.");
  }

  function downloadShortlistIcs() {
    const pwCtx = getUiPaywallContext();
    if (pwCtx.paywallActive) {
      showToast("Toplu Tercih Sepeti .ics dışa aktarımı Pro Aday özelliğidir — tekil ilan .ics her zaman ücretsizdir.");
      openProUpgradeModal("strategy_optimizer");
      return;
    }
    const cal = root.KPRCalendarExport;
    if (!cal) {
      showToast("Takvim dışa aktarım modülü hazır değil.");
      return;
    }
    const items = [];
    STATE.shortlist.forEach((sl) => {
      if (sl.source_kind === "historical") return;
      const m = findJobById(sl.job_id);
      if (m && (m.application_end_date || m.application_start_date)) {
        items.push(m);
      } else if (sl.deadline_date) {
        items.push({
          id: sl.job_id,
          institution: sl.institution,
          title: sl.job_title,
          application_end_date: sl.deadline_date,
          city: sl.city || "Türkiye Geneli"
        });
      }
    });
    if (!items.length) {
      showToast("Sepetinizde başvuru tarihi tanımlı aktif ilan bulunmuyor.");
      return;
    }
    const ok = cal.downloadIcsFile(items, `kpr-tercih-takvimi-${new Date().toISOString().slice(0, 10)}.ics`, "KPR Tercih Sepeti Başvuru Takvimi");
    showToast(ok ? `${items.length} ilan için toplu .ics takvimi indirildi 📅` : "Takvim dosyası oluşturulamadı.");
  }

  function downloadKpssExpiryIcs() {
    const cal = root.KPRCalendarExport;
    const ks = STATE.evalResult && STATE.evalResult.kpss_status;
    if (!cal || !ks || !ks.expires_on) {
      showToast("Önce profilinizden KPSS sınav tarihini girin.");
      return;
    }
    const evObj = cal.buildKpssExpiryEvent({
      expires_on: ks.expires_on,
      exam_date: ks.exam_date,
      score_type: ks.score_type,
      score: ks.user_score
    });
    const ok = evObj && cal.downloadIcsFile([evObj], `kpr-kpss-gecerlilik-${ks.expires_on}.ics`, "KPSS 2 Yıllık Geçerlilik Hatırlatıcısı");
    showToast(ok ? "KPSS geçerlilik sonu .ics dosyası indirildi 📅" : "Takvim dosyası oluşturulamadı.");
  }

  function getActiveOsymCountdownEvent() {
    const list = (STATE.rules && Array.isArray(STATE.rules.osym_calendar_2026_2027))
      ? STATE.rules.osym_calendar_2026_2027
      : [FALLBACK_OSYM_EVENT];
    const merkezi = list.filter((x) => x && x.category === "merkezi_atama" && x.start_date);
    const todayIso = new Date(Date.now() + 3 * 3600000).toISOString().slice(0, 10);
    // Öncelikle kpss-2026-2 henüz bitmemişse onu göster; geçtiyse sıradaki en yakın merkezi atama
    const k2026_2 = merkezi.find((x) => x.id === "kpss-2026-2");
    if (k2026_2 && (k2026_2.end_date || k2026_2.start_date) >= todayIso) return k2026_2;
    const upcoming = merkezi.find((x) => (x.end_date || x.start_date) >= todayIso);
    return upcoming || k2026_2 || FALLBACK_OSYM_EVENT;
  }

  function downloadOsymEventIcs() {
    const cal = root.KPRCalendarExport;
    const ev = getActiveOsymCountdownEvent();
    if (!cal || !ev) return;
    const ok = cal.downloadIcsFile([{
      id: ev.id || "kpss-2026-2",
      summary: ev.title,
      title: ev.title,
      event_date: ev.start_date,
      end_date: ev.end_date || ev.start_date,
      description: ev.notes || "ÖSYM Merkezi Atama Tercih Dönemi",
      location: "ÖSYM AİS (ais.osym.gov.tr)",
      url: ev.official_url || "https://ais.osym.gov.tr/"
    }], `${ev.id || "kpss-2026-2"}.ics`, "ÖSYM Merkezi Atama Takvimi");
    showToast(ok ? `${ev.title} takvim (.ics) dosyası indirildi 📅` : "Takvim dosyası oluşturulamadı.");
  }

  function toggleCardMoreMenu(ev, jobId) {
    if (ev && typeof ev.stopPropagation === "function") ev.stopPropagation();
    const targetId = `card-more-menu-${jobId}`;
    const target = document.getElementById(targetId);
    const willOpen = target ? !target.classList.contains("open") : false;
    document.querySelectorAll(".card-more-menu.open").forEach((m) => m.classList.remove("open"));
    if (target && willOpen) target.classList.add("open");
  }

  document.addEventListener("click", function (ev) {
    document.querySelectorAll(".card-more-menu.open").forEach((m) => m.classList.remove("open"));
    if (STATE.notifDrawerOpen) {
      const anchor = document.getElementById("cmd-notif-anchor");
      if (anchor && ev && ev.target && !anchor.contains(ev.target)) {
        closeNotifDrawer();
      }
    }
  });

  function hideMatchJob(jobId) {
    const jid = String(jobId);
    if (!STATE.hiddenJobIds.includes(jid)) {
      STATE.hiddenJobIds.push(jid);
      saveLocalHiddenJobs();
    }
    renderDashboard();
    showToast("İlan listeden gizlendi.", "Geri Al", () => unhideMatchJob(jid));
  }

  function unhideMatchJob(jobId) {
    const jid = String(jobId);
    STATE.hiddenJobIds = STATE.hiddenJobIds.filter((x) => x !== jid);
    saveLocalHiddenJobs();
    renderDashboard();
    showToast("İlan tekrar gösteriliyor ✓");
  }

  function restoreAllHiddenJobs() {
    STATE.hiddenJobIds = [];
    saveLocalHiddenJobs();
    renderDashboard();
    showToast("Gizlenen tüm ilanlar geri yüklendi ✓");
  }

  /* =====================================================================
     PDF KADRO TABLOSU, KIL PAYI KOÇLUK PANELİ & FROSTED-GLASS PRO BLUR (v4.0)
     ===================================================================== */
  function renderPdfPositionsAccordion(m, opts) {
    const positions = Array.isArray(m && m.all_positions) ? m.all_positions : [];
    if (!positions.length) return "";
    const mode = (opts && opts.mode) || "active";
    const defaultOpen = Boolean(opts && opts.defaultOpen);

    const matchedCnt = positions.filter((r) => r.row_status === "eligible").length;
    const nmCnt = positions.filter((r) => r.row_status === "near_miss").length;
    const totalCnt = positions.length;
    const totalHeadcount = positions.reduce((acc, r) => acc + (Number(r.adet) || 0), 0);

    let sumLabel = `📋 Resmî PDF Kadro Tablosu — ${totalCnt} satır incelendi`;
    if (mode === "eliminated") {
      sumLabel = `📋 Resmî PDF Kadro Tablosu — ${totalCnt} satır incelendi`;
    } else if (matchedCnt > 0) {
      sumLabel = `📋 Resmî PDF Kadro Tablosu — ${matchedCnt}/${totalCnt} satır uygun${nmCnt > 0 ? ` (+${nmCnt} kıl payı)` : ""}`;
    } else if (nmCnt > 0) {
      sumLabel = `📋 Resmî PDF Kadro Tablosu — ${nmCnt}/${totalCnt} satır kıl payı`;
    }

    const orderRank = { eligible: 0, near_miss: 1, eliminated: 2 };
    const sortedRows = positions.slice().sort((a, b) => {
      const ra = orderRank[a.row_status] ?? 2;
      const rb = orderRank[b.row_status] ?? 2;
      if (ra !== rb) return ra - rb;
      return (Number(a.sira) || 9999) - (Number(b.sira) || 9999);
    });

    const rowsHtml = sortedRows.map((row) => {
      const st = row.row_status || "eliminated";
      const rowCls = st === "eligible" ? "pdf-row-eligible" : (st === "near_miss" ? "pdf-row-nearmiss" : "pdf-row-eliminated");
      const statusBadge = st === "eligible"
        ? `<span class="ms-pill ms-pass">✓ Uygun</span>`
        : (st === "near_miss" ? `<span class="ms-pill ms-warn">⚡ Kıl Payı</span>` : `<span class="ms-pill ms-fail">✕ Elenen</span>`);

      const eduLbl = row.education_level ? getEduLabel(String(row.education_level).toLowerCase()) : "Kılavuzda";
      let deptStr = row.accepts_any_department
        ? "Herhangi bir bölüm"
        : ((Array.isArray(row.departments) && row.departments.length)
          ? row.departments.slice(0, 3).join(", ") + (row.departments.length > 3 ? ` +${row.departments.length - 3}` : "")
          : "Kılavuzda");
      const codeChips = (Array.isArray(row.osym_codes) ? row.osym_codes : []).slice(0, 4).map((c) => renderOsymCodeChip(c)).join(" ");

      const reqParts = [];
      const rowKst = Array.isArray(row.kpss_score_types) ? row.kpss_score_types.filter(Boolean) : [];
      if (rowKst.length && (row.score_type === "KPSS_A" || rowKst.length > 1 || (row.score_type && rowKst[0] !== row.score_type))) {
        const kLbl = row.score_type === "KPSS_A" ? `KPSS A (${rowKst.slice(0, 6).join("/")})` : rowKst.slice(0, 6).join("/");
        reqParts.push(`${kLbl}${row.min_kpss != null ? " ≥ " + row.min_kpss : ""}`);
      } else if (row.score_type) {
        reqParts.push(`${row.score_type}${row.min_kpss != null ? " ≥ " + row.min_kpss : ""}`);
      } else if (row.min_kpss != null) {
        reqParts.push(`KPSS ≥ ${row.min_kpss}`);
      }
      if (row.yds_min_score != null) reqParts.push(`YDS ≥ ${row.yds_min_score}`);
      if (row.max_age != null) reqParts.push(`Yaş ≤ ${row.max_age}`);
      if (row.min_birth_date) reqParts.push(`Doğum ≥ ${row.min_birth_date}`);
      if (row.max_birth_date) reqParts.push(`Doğum ≤ ${row.max_birth_date}`);
      if (row.height_min_male_cm != null || row.height_min_female_cm != null) {
        const hw = [];
        if (row.height_min_male_cm != null) hw.push(`E≥${row.height_min_male_cm}`);
        if (row.height_min_female_cm != null) hw.push(`K≥${row.height_min_female_cm}`);
        const tol = row.weight_tolerance_kg != null ? ` ±${row.weight_tolerance_kg}kg` : "";
        reqParts.push(`Boy: ${hw.join("/")}${tol}`);
      }
      if (row.min_experience_years != null) reqParts.push(`Tecrübe ≥ ${row.min_experience_years} yıl`);
      if (Array.isArray(row.kpss_years) && row.kpss_years.length) reqParts.push(`KPSS Yıl: ${row.kpss_years.join("/")}`);
      if (row.requires_military_completed) reqParts.push("Askerlik: Terhis/Muaf");
      if (row.residence_city) reqParts.push(`İkamet: ${row.residence_city}`);
      if (row.gender === "erkek" || row.gender === "kadin") reqParts.push(row.gender === "erkek" ? "Erkek" : "Kadın");
      if (Array.isArray(row.cert_codes) && row.cert_codes.length) reqParts.push(`Belge: ${row.cert_codes.join(", ")}`);
      else if (Array.isArray(row.cert_notes) && row.cert_notes.length) reqParts.push(row.cert_notes[0]);
      if (!reqParts.length) reqParts.push("Genel şartlar");
      const matchedCodeHtml = (st === "eligible" && Array.isArray(row.matched_codes) && row.matched_codes.length)
        ? `<div style="margin-top:4px;"><span class="ms-pill ms-pass">✓ Eşleşen Kod: ${escHtml(row.matched_codes.join(", "))}</span></div>`
        : "";
      const warnHtml = (st !== "eliminated" && Array.isArray(row.row_warnings) && row.row_warnings.length)
        ? `<div class="pdf-pos-warn">ⓘ ${escHtml(row.row_warnings.slice(0, 2).join(" • "))}</div>`
        : "";

      return (
        `<tr class="${rowCls}">` +
          `<td><strong>${escHtml(row.sira ?? "-")}</strong></td>` +
          `<td><div class="pdf-pos-unvan">${escHtml(row.unvan || "Kadro")}</div>${row.adet ? `<span class="pdf-pos-adet">${escHtml(row.adet)} kişi</span>` : ""}</td>` +
          `<td><div><strong>${escHtml(eduLbl)}</strong></div><div style="font-size:11.5px;color:var(--text-secondary);">${escHtml(deptStr)}</div>${codeChips ? `<div class="osym-chip-list" style="margin-top:4px;">${codeChips}</div>` : ""}${matchedCodeHtml}</td>` +
          `<td>${escHtml(reqParts.join(" • "))}</td>` +
          `<td>${statusBadge}${row.reason ? `<div class="pdf-pos-reason">${escHtml(row.reason)}</div>` : ""}${warnHtml}</td>` +
        `</tr>`
      );
    }).join("");

    const pdfHref = safePdfUrl(m.pdf_url) || safeUrl(m.source_url);
    return (
      `<details class="pdf-positions-acc" ${defaultOpen ? "open" : ""}>` +
        `<summary>` +
          `<span>${escHtml(sumLabel)}</span>` +
          `<span class="pdf-acc-chev"><span class="pdf-acc-chev-closed">Tabloyu Aç ▾</span><span class="pdf-acc-chev-open">Gizle ▴</span></span>` +
        `</summary>` +
        `<div class="pdf-acc-body">` +
          (m.pdf_summary ? `<div class="pdf-summary-bar">${escHtml(m.pdf_summary)}</div>` : "") +
          `<div class="pdf-positions-table-wrap">` +
            `<table class="pdf-positions-table">` +
              `<thead><tr><th>Sıra</th><th>Kadro / Adet</th><th>Öğrenim &amp; Bölüm</th><th>KPSS / Şart</th><th>Sonuç</th></tr></thead>` +
              `<tbody>${rowsHtml}</tbody>` +
            `</table>` +
          `</div>` +
          `<div class="pdf-table-foot">` +
            `<span>Toplam ${totalCnt} kadro satırı${totalHeadcount > 0 ? ` • ${totalHeadcount} kontenjan` : ""}</span>` +
            (pdfHref ? `<a href="${escHtml(pdfHref)}" target="_blank" rel="noopener noreferrer" class="btn-robot-secondary btn-xs">📄 Resmî PDF Kılavuz ↗</a>` : "") +
          `</div>` +
        `</div>` +
      `</details>`
    );
  }

  function renderNearMissCoachingPanel(m, isGuideLocked) {
    const c = m && m.coaching;
    if (!c) return "";
    const stateCls = c.can_make_deadline === true ? "can-make" : (c.can_make_deadline === false ? "next-cycle" : "");
    const urgPillCls = c.can_make_deadline === true ? "ms-pass" : (c.can_make_deadline === false ? "ms-warn" : "ms-info");
    const guides = Array.isArray(c.guides) ? c.guides : [];

    let guidesHtml = "";
    if (guides.length) {
      if (isGuideLocked) {
        guidesHtml =
          `<button type="button" class="coaching-lock-btn" onclick="openProUpgradeModal('near_miss_coaching')">` +
            `🔒 Adım Adım Belge Rehberi (${guides.length} belge • Kurum, Maliyet &amp; Adımlar) — Pro'da Aç →` +
          `</button>`;
      } else {
        guidesHtml =
          `<details class="coaching-guides-acc">` +
            `<summary>🧭 Adım Adım Kazanım Rehberi (${guides.length} belge • Yetkili Kurum, Maliyet &amp; Yol Haritası)</summary>` +
            `<div class="coaching-guide-list">` +
              guides.map((g) =>
                `<div class="coaching-guide-item">` +
                  `<div class="coaching-guide-title">${escHtml(g.code)} — ${escHtml(g.name)}</div>` +
                  `<div class="coaching-guide-meta">` +
                    `<span>🏛 ${escHtml(g.authority || "Yetkili Kurum")}</span>` +
                    `<span>⏱ ~${escHtml(g.weeks)} hafta</span>` +
                    `<span>💳 ${escHtml(g.cost_band || "Kuruma göre değişir")}</span>` +
                  `</div>` +
                  (Array.isArray(g.steps) && g.steps.length
                    ? `<ol class="coaching-steps-ol">${g.steps.map((st) => `<li>${escHtml(st)}</li>`).join("")}</ol>`
                    : "") +
                  (g.tip ? `<div class="coaching-tip"><strong>💡 İpucu:</strong> ${escHtml(g.tip)}</div>` : "") +
                `</div>`
              ).join("") +
            `</div>` +
          `</details>`;
      }
    }

    return (
      `<div class="coaching-panel ${stateCls}">` +
        `<div class="coaching-panel-head">` +
          `<span class="ms-pill ${urgPillCls}">${escHtml(c.urgency_badge || "Koçluk")}</span>` +
          (c.unlock_90d_count > 0 ? `<span class="ms-pill ms-info">90 günde +${c.unlock_90d_count} ilan açar</span>` : "") +
          `<span class="status-pill">Tahmini süre: ~${escHtml(c.acquire_weeks || 4)} hafta</span>` +
        `</div>` +
        `<h4 class="coaching-headline">${escHtml(c.headline || "")}</h4>` +
        `<p class="coaching-advice">${escHtml(c.advice || "")}</p>` +
        guidesHtml +
      `</div>`
    );
  }

  function renderProBlurGateHtml(lockedCardsHtml, title, desc, featureKey, previewOn) {
    return (
      `<div class="pro-blur-gate">` +
        `<div class="pro-blur-cards" aria-hidden="true" inert>${lockedCardsHtml}</div>` +
        `<div class="pro-blur-overlay">` +
          `<div class="pro-blur-cta-card">` +
            `<div class="pro-blur-badge-row">` +
              `<span class="pro-blur-badge">✦ PRO ADAY</span>` +
              (previewOn ? `<span class="pro-blur-preview-tag">PATRON ÖNİZLEME</span>` : "") +
            `</div>` +
            `<h4 class="pro-blur-title">${escHtml(title)}</h4>` +
            `<p class="pro-blur-desc">${escHtml(desc)}</p>` +
            `<button type="button" class="btn-robot-primary pro-blur-btn" onclick="openProUpgradeModal('${escHtml(featureKey)}')">Planları İncele &amp; Kilidi Aç →</button>` +
          `</div>` +
        `</div>` +
      `</div>`
    );
  }

  const PRICING_CONTEXT_COPY = {
    all_verified_matches: "Tüm PDF-doğrulanmış uyumlu ilanları, satır bazlı PDF kadro tablolarını ve sınırsız listeyi anında açın.",
    near_miss_coaching: "Tüm kıl payı fırsatlar için \"Yetişir mi?\" zamanlama analizi ve 90 günlük adım adım belge rehberlerini açın.",
    strategy_optimizer: "30 slotluk ÖSYM Tercih Stüdyosu, tek tık Otomatik Sıralama ve toplu .ics takvim dışa aktarımını açın.",
    instant_alerts: "Yeni PDF-doğrulanmış ilan, son 3 gün ve süresi dolan başvuru uyarılarını Telegram ve E-posta'dan anında alın.",
    unlimited_ai_chat: "Aylık 500 mesaj (Pro) veya sınırsız (VIP) AI Kariyer Danışmanı erişimi ile tüm senaryolarınızı yönetin.",
    general: "Aktif atama ve 4/B dönemlerinde hiçbir uygun kadroyu ve son başvuru tarihini kaçırmayın."
  };

  function openProUpgradeModal(featureKey) {
    STATE.pricingFeature = featureKey || "general";
    renderProUpgradeModal();
    openModal("pro-upgrade-modal");
  }

  function setPricingPeriod(period) {
    STATE.pricingPeriod = period === "monthly" ? "monthly" : "term";
    renderProUpgradeModal();
  }

  function renderProUpgradeModal() {
    const pwCtx = getUiPaywallContext();
    const ent = pwCtx.ent;
    const grid = document.getElementById("pro-pricing-grid");
    const subEl = document.getElementById("pro-modal-context-sub");
    const prevPill = document.getElementById("pro-modal-preview-pill");
    const mBtn = document.getElementById("pricing-period-monthly");
    const tBtn = document.getElementById("pricing-period-term");

    if (subEl) subEl.textContent = PRICING_CONTEXT_COPY[STATE.pricingFeature] || PRICING_CONTEXT_COPY.general;
    if (prevPill) prevPill.style.display = pwCtx.previewOn ? "inline-flex" : "none";
    if (mBtn) {
      mBtn.classList.toggle("active", STATE.pricingPeriod === "monthly");
      mBtn.setAttribute("aria-selected", STATE.pricingPeriod === "monthly" ? "true" : "false");
    }
    if (tBtn) {
      tBtn.classList.toggle("active", STATE.pricingPeriod === "term");
      tBtn.setAttribute("aria-selected", STATE.pricingPeriod === "term" ? "true" : "false");
    }
    if (!grid) return;

    const catalog = ent && typeof ent.getPlanCatalogList === "function" ? ent.getPlanCatalogList() : [];
    const currentTier = ent && typeof ent.getEffectiveTier === "function" ? ent.getEffectiveTier(pwCtx.member) : "free";
    const baseCheckout = (STATE.flag && STATE.flag.checkout_url) || "/iletisim/";

    grid.innerHTML = catalog.map((plan) => {
      const isFree = plan.id === "free";
      const isFeatured = Boolean(plan.highlighted);
      const isCurrent = currentTier === plan.id;

      let priceMain = "0 ₺";
      let priceUnit = "";
      let priceAlt = plan.termPriceLabel || "Süresiz Ücretsiz";
      if (!isFree) {
        if (STATE.pricingPeriod === "monthly") {
          priceMain = `${plan.priceMonthlyTry} ₺`;
          priceUnit = "/ ay";
          priceAlt = `Tercih paketi: ${plan.termPriceLabel}`;
        } else {
          priceMain = `${plan.priceTermTry} ₺`;
          priceUnit = plan.id === "pro" ? "/ 3 Ay" : "/ 6 Ay";
          priceAlt = `Aylık eşdeğeri: ~${Math.round(plan.priceTermTry / (plan.id === "pro" ? 3 : 6))} ₺/ay • Normal ${plan.priceMonthlyTry} ₺/ay`;
        }
      }

      const perksHtml = (plan.perks || []).map((pk) =>
        `<li class="pricing-perk-item"><span class="pricing-perk-ico ok" aria-hidden="true">✓</span><span>${escHtml(pk)}</span></li>`
      ).join("") +
      (plan.lockedPerks || []).slice(0, 3).map((lp) =>
        `<li class="pricing-perk-item locked"><span class="pricing-perk-ico no" aria-hidden="true">✕</span><span>${escHtml(lp)}</span></li>`
      ).join("");

      const rawTarget = baseCheckout + (baseCheckout.includes("?") ? "&" : "?") + `plan=${encodeURIComponent(plan.id)}&period=${encodeURIComponent(STATE.pricingPeriod)}`;
      const safeCheckout = ent && typeof ent.safeCheckoutUrl === "function"
        ? ent.safeCheckoutUrl(rawTarget, "/iletisim/")
        : "/iletisim/";

      let ctaHtml;
      if (isFree) {
        ctaHtml = `<button type="button" class="btn-robot-secondary pricing-cta-btn" onclick="closeModal('pro-upgrade-modal')">${isCurrent ? "Mevcut Planınızla Devam Et" : escHtml(plan.ctaLabel || "Ücretsiz Devam Et")}</button>`;
      } else {
        ctaHtml = `<a href="${escHtml(safeCheckout)}" target="_blank" rel="noopener noreferrer" class="${isFeatured ? "btn-robot-primary" : "btn-robot-secondary"} pricing-cta-btn">${escHtml(plan.ctaLabel || "Planı Seç →")}</a>`;
      }

      return (
        `<article class="pricing-card ${isFeatured ? "featured" : ""}">` +
          `<div>` +
            `<div class="pricing-card-head">` +
              `<h3 class="pricing-plan-name">${escHtml(plan.name)}</h3>` +
              `<span class="ms-pill ${isFeatured ? "ms-pass" : (isCurrent ? "ms-info" : "status-pill")}">${escHtml(isCurrent && isFree ? "Mevcut Plan" : (plan.badge || ""))}</span>` +
            `</div>` +
            `<div class="pricing-price-block">` +
              `<div class="pricing-price-main">${escHtml(priceMain)} ${priceUnit ? `<span class="pricing-price-unit">${escHtml(priceUnit)}</span>` : ""}</div>` +
              `<div class="pricing-price-alt">${escHtml(priceAlt)}</div>` +
            `</div>` +
            `<p class="pricing-desc">${escHtml(plan.termDescription || "")}</p>` +
            `<ul class="pricing-perks-list">${perksHtml}</ul>` +
          `</div>` +
          `<div>${ctaHtml}</div>` +
        `</article>`
      );
    }).join("");
  }

  function renderMatchCardV2(m, mode = "active", opts = {}) {
    const jid = String(m.job_id || m.id);
    const inShortlist = STATE.shortlist.some((x) => String(x.job_id) === jid);
    const dynChecklist = buildDynamicChecklist(m);
    const chkObj = STATE.checklists[jid] || {};
    const chkDone = dynChecklist.filter((it) => chkObj[it.key]).length;
    const urgHtml = formatUrgencyBadge(m);
    const marketHtml = formatMarketBandPill(m);
    const chMeta = getChannelMeta(m.application_channel);
    const scoreCls = scoreBandClass(m.band);
    const scoreLabel = mode === "nearmiss"
      ? `Kıl Payı • Potansiyel %${m.potential_score ?? m.score}`
      : `${m.band} • %${m.score}`;
    const vLevel = m.verification_level || (m.pdf_verified === true ? "PDF_PARTIAL" : "GUIDE_REQUIRED");
    const pdfSealHtml = vLevel === "PDF_FULL"
      ? `<span class="ms-pill ms-pdf-verified" title="Resmî PDF kadro tablosu ve profilinizdeki tüm kişisel şartlar doğrulandı">✓ Tam PDF &amp; Kişisel Şart Doğrulandı</span>`
      : (vLevel === "PDF_PARTIAL"
        ? `<span class="ms-pill ms-pdf-partial" title="Resmî PDF doğrulandı; bazı kişisel şartlar için profil veya kılavuz kontrolü önerilir">ⓘ PDF Doğrulandı • Kişisel Kontrol</span>`
        : `<span class="ms-pill ms-pdf-guide" title="Kadro tablosu veya tarih bilgisi kılavuzdan manuel teyit edilmelidir">⚠ Kılavuz Kontrolü Gerekli</span>`);

    const manualItems = (mode !== "eliminated" && Array.isArray(m.manual_verify_items)) ? m.manual_verify_items : [];
    const manualVerifyHtml = manualItems.length
      ? `<div class="manual-verify-strip">` +
          `<div><strong>🔎 Manuel / Profil Kontrolü Önerilen Maddeler:</strong>` +
            `<ul class="manual-verify-list">${manualItems.slice(0, 3).map((it) => `<li>${escHtml(it)}</li>`).join("")}</ul>` +
          `</div>` +
          `<button type="button" class="btn-robot-secondary btn-xs" onclick="openProfileModal()">Profili Tamamla</button>` +
        `</div>`
      : "";

    // v2.5 Yüksek Sinyalli Rozet Seçici (En fazla 3 anlamlı rozet — tekrarlayan 5 yeşil rozet yok!)
    const checks = Array.isArray(m.checks) ? m.checks : [];
    const signalPills = [];
    // 1. Önce varsa uyarılar (KPSS A, Özel Sınav, 375 Bilişim, Süre uyarısı vb.)
    checks.filter((ch) => ch.state === "WARN").slice(0, 2).forEach((ch) => {
      signalPills.push(`<span class="ms-pill ms-warn" title="${escHtml(ch.detail)}">! ${escHtml(ch.label)}</span>`);
    });
    // 2. Ayırıcı eşleşme kanıtları (birebir bölüm, baraj farkı, şehir uyumu, mülakatsız avantaj)
    if (signalPills.length < 3 && m.city_matched) {
      signalPills.push(`<span class="ms-pill ms-pass">✓ Şehrinizde</span>`);
    }
    if (signalPills.length < 3 && m.score_delta != null && m.score_delta >= 0 && m.track !== "KPSS_A_KARIYER" && m.track !== "OZEL_SINAV") {
      signalPills.push(`<span class="ms-pill ms-pass">✓ Baraj +${Number(m.score_delta).toFixed(1)}</span>`);
    }
    if (signalPills.length < 3) {
      const g4 = checks.find((ch) => ch.gate === "G4" && ch.state === "PASS" && (ch.detail || "").includes("birebir"));
      if (g4) signalPills.push(`<span class="ms-pill ms-pass" title="${escHtml(g4.detail)}">✓ Birebir Bölüm</span>`);
    }
    if (signalPills.length < 2 && !m.has_interview && (m.track === "KPSS_B_4B" || m.track === "KPSS_B_MERKEZI") && m.confidence !== "low") {
      signalPills.push(`<span class="ms-pill ms-pass">✓ Mülakatsız / Doğrudan</span>`);
    }
    const stripChecks = signalPills.slice(0, 3).join("");

    // Tam detay akordiyonu (8 kapı + skor dökümü)
    const detailRows = checks.map((ch) => {
      const cls = ch.state === "PASS" ? "ms-pass" : (ch.state === "WARN" ? "ms-warn" : "ms-fail");
      const tag = ch.state === "PASS" ? "UYGUN" : (ch.state === "WARN" ? "DOĞRULA" : "ENGEL");
      return `<div class="check-detail-row"><span class="check-state-tag ${cls}">${tag}</span><div><strong>${escHtml(ch.label)}:</strong> ${escHtml(ch.detail)}</div></div>`;
    }).join("");

    const missingHtml = (m.missing_certs || []).concat(m.missing_dil ? [m.missing_dil] : []).map((code) => {
      const info = STATE.osymMap[String(code)];
      const lbl = info ? `${code} ${info.title}` : `Kod ${code}`;
      return `<button type="button" class="ms-pill ms-fail" style="cursor:pointer;" onclick="openOsymPopover('${escHtml(code)}')">✕ Eksik: ${escHtml(lbl)}</button>`;
    }).join(" ");

    const rawUrl = safeUrl(m.source_url);
    const pdfDirectUrl = safePdfUrl(m.pdf_url);
    const portalDetailUrl = (m.detail_url && String(m.detail_url).startsWith("/"))
      ? String(m.detail_url)
      : (m.job_id ? `/?ilan=${encodeURIComponent(m.job_id)}` : rawUrl);
    const dateTxt = m.is_upcoming
      ? `Başlangıç: ${m.start_date_str || m.application_start_date || "Yakında"}`
      : (m.application_end_date ? `Son: ${m.end_date_str || m.application_end_date}` : "Resmi Kılavuzda");

    const hasCalDate = Boolean(m.application_end_date || m.application_start_date);
    const isHighlighted = STATE.highlightJobId && String(STATE.highlightJobId) === jid;
    const coachingHtml = mode === "nearmiss" && m.coaching
      ? renderNearMissCoachingPanel(m, Boolean(opts && opts.lockCoachingGuide))
      : "";
    const pdfPositionsHtml = renderPdfPositionsAccordion(m, { mode });

    return (
      `<article class="match-card-v2" data-job-id="${escHtml(jid)}" ${isHighlighted ? 'style="border-color:var(--brand-blue);box-shadow:var(--robot-focus-ring);"' : ""}>` +
        `<div class="match-card-top">` +
          `<div class="match-card-head-left">` +
            `<div class="match-eyebrow-row">` +
              `<span class="match-inst">${escHtml(m.institution)}</span>` +
              pdfSealHtml +
              formatTrackBadge(m) +
              `<button type="button" class="channel-pill" onclick="openChannelGuidePopover('${escHtml(chMeta.key)}')" title="Başvuru kanalı rehberi">${escHtml(chMeta.short)}</button>` +
              marketHtml +
              urgHtml +
            `</div>` +
            `<h3 class="match-title">${escHtml(m.title || m.position)}</h3>` +
          `</div>` +
          `<div class="match-score-box">` +
            `<span class="score-ring-pill ${scoreCls}">${escHtml(scoreLabel)}</span>` +
          `</div>` +
        `</div>` +
        `<div class="match-meta-row">` +
          `<span>📍 ${escHtml(m.city || "Türkiye Geneli")}</span>` +
          `<span>👥 ${escHtml(m.quota_display || (m.total_positions ? m.total_positions + " Kişi" : "Resmi Kılavuzda"))}</span>` +
          `<span>🗓 ${escHtml(dateTxt)}</span>` +
          (m.application_method ? `<span>🖥️ ${escHtml(m.application_method)}</span>` : "") +
          (m.exam_date_str ? `<span>📝 Sınav: ${escHtml(m.exam_date_str)}</span>` : "") +
        `</div>` +
        (stripChecks ? `<div class="breakdown-strip">${stripChecks}</div>` : "") +
        (missingHtml ? `<div class="breakdown-strip">${missingHtml}</div>` : "") +
        manualVerifyHtml +
        coachingHtml +
        pdfPositionsHtml +
        `<details class="match-accordion">` +
          `<summary>Uygunluk Analizi &amp; Kural Kırılımı (${checks.length} kriter)</summary>` +
          `<div class="card-howto-box"><strong>Nasıl Başvurulur? (${escHtml(chMeta.label)}):</strong> ${escHtml(chMeta.howto)}</div>` +
          `<div class="checks-detail-list">${detailRows}</div>` +
          (m.is_4b ? `<div class="card-4b-note"><strong>657/4-B Bilgilendirme:</strong> Sözleşmeli pozisyona atanıp istifa edilmesi halinde 1 yıl başka 4/B pozisyona atanamama kuralı geçerlidir (unvan değişikliği hariç).</div>` : "") +
        `</details>` +
        `<div class="match-actions-bar">` +
          `<div class="match-actions-left">` +
            `<button type="button" class="btn-robot-secondary btn-sm ${inShortlist ? "btn-shortlist-active" : ""}" onclick="toggleShortlistJob('${escHtml(jid)}')">${inShortlist ? "★ Sepette" : "☆ Sepet"}</button>` +
            `<button type="button" class="btn-robot-secondary btn-sm" onclick="openChecklistModal('${escHtml(jid)}')">📋 Evrak (${chkDone}/${dynChecklist.length})</button>` +
            (hasCalDate ? `<button type="button" class="btn-robot-secondary btn-sm" onclick="openCalendarPopover('${escHtml(jid)}')" title="Google Takvim veya .ics indir">📅 Takvim</button>` : "") +
            (pdfDirectUrl
              ? `<a href="${escHtml(pdfDirectUrl)}" target="_blank" rel="noopener noreferrer" class="btn-robot-secondary btn-sm">📄 Resmî PDF</a>`
              : (rawUrl ? `<a href="${escHtml(rawUrl)}" target="_blank" rel="noopener noreferrer" class="btn-robot-secondary btn-sm">📄 Kılavuz / Kaynak ↗</a>` : "")) +
          `</div>` +
          `<div class="match-actions-right">` +
            (portalDetailUrl ? `<a href="${escHtml(portalDetailUrl)}" target="_blank" rel="noopener noreferrer" class="btn-robot-primary btn-sm">İlan ↗</a>` : "") +
            `<div class="card-more-wrap">` +
              `<button type="button" class="btn-robot-secondary btn-sm card-more-btn" aria-label="Diğer işlemler" aria-haspopup="menu" onclick="toggleCardMoreMenu(event, '${escHtml(jid)}')">⋯</button>` +
              `<div class="card-more-menu" id="card-more-menu-${escHtml(jid)}" role="menu">` +
                (mode === "active" ? `<button type="button" class="card-more-item" role="menuitem" onclick="hideMatchJob('${escHtml(jid)}')">🙈 İlanı Gizle</button>` : "") +
                `<button type="button" class="card-more-item" role="menuitem" onclick="openFeedbackModal('${escHtml(jid)}')">🚩 Hata Bildir</button>` +
              `</div>` +
            `</div>` +
          `</div>` +
        `</div>` +
      `</article>`
    );
  }

  function renderActiveMatchesTab() {
    const ev = STATE.evalResult;
    if (!ev) return;

    const hiddenSet = new Set(STATE.hiddenJobIds);
    const activeVisiblePool = (ev.active_matches || []).filter((m) => !hiddenSet.has(String(m.job_id || m.id)));
    const hiddenActiveCnt = (ev.active_matches || []).length - activeVisiblePool.length;

    // 1. Birleşik Tek Satır Hızlı Filtre Rayı (Yedekli 4 kutu takvim yerine tek şerit!)
    const critCnt = activeVisiblePool.filter((m) => m.urgency_bucket === "critical_3d").length;
    const weekCnt = activeVisiblePool.filter((m) => ["critical_3d", "week_7d"].includes(m.urgency_bucket)).length;
    const upCnt = activeVisiblePool.filter((m) => m.is_upcoming).length;
    const kpssBCnt = activeVisiblePool.filter((m) => m.track === "KPSS_B_MERKEZI" || m.track === "KPSS_B_4B" || m.track === "BILISIM_375").length;
    const specCnt = activeVisiblePool.filter((m) => m.track === "KPSS_A_KARIYER" || m.track === "OZEL_SINAV").length;
    const kuraCnt = activeVisiblePool.filter((m) => m.is_kpss_free || m.track === "ISKUR_4D_KURA").length;
    const cityCnt = activeVisiblePool.filter((m) => m.city_matched).length;

    const railEl = document.getElementById("match-filter-rail");
    if (railEl) {
      const chips = [
        { k: "all", l: `Tümü (${activeVisiblePool.length})` },
        { k: "kpss_b", l: `KPSS B / 4-B (${kpssBCnt})` },
        ...(specCnt > 0 ? [{ k: "special_exam", l: `KPSS A / Özel Sınav (${specCnt})` }] : []),
        { k: "critical_3d", l: `🔴 Son 3 Gün (${critCnt})` },
        { k: "week_7d", l: `🟠 Bu Hafta (${weekCnt})` },
        ...(upCnt > 0 ? [{ k: "upcoming", l: `🟢 Yakında (${upCnt})` }] : []),
        ...(kuraCnt > 0 ? [{ k: "kpss_free", l: `KPSS'siz / Kura (${kuraCnt})` }] : []),
        ...(cityCnt > 0 ? [{ k: "city", l: `Şehrimde (${cityCnt})` }] : []),
        { k: "verify_guide", l: `⚠️ Kılavuz (${ev.verify_guide_jobs.length})` }
      ];
      railEl.innerHTML = chips.map((c) =>
        `<button type="button" class="quick-chip ${STATE.matchFilter === c.k ? "selected" : ""}" onclick="setMatchFilter('${c.k}')">${escHtml(c.l)}</button>`
      ).join("");
    }

    // 2. Filtreleme ve Sıralama
    const q = (document.getElementById("match-search-inp")?.value || "").toLocaleLowerCase("tr-TR").trim();
    const sortBy = document.getElementById("match-sort-sel")?.value || "score_desc";

    let sourceList = STATE.matchFilter === "verify_guide" ? (ev.verify_guide_jobs || []) : activeVisiblePool;
    let filtered = sourceList.filter((m) => {
      if (STATE.matchFilter === "kpss_b" && !["KPSS_B_MERKEZI", "KPSS_B_4B", "BILISIM_375"].includes(m.track)) return false;
      if (STATE.matchFilter === "special_exam" && !["KPSS_A_KARIYER", "OZEL_SINAV"].includes(m.track)) return false;
      if (STATE.matchFilter === "critical_3d" && m.urgency_bucket !== "critical_3d") return false;
      if (STATE.matchFilter === "week_7d" && !["critical_3d", "week_7d"].includes(m.urgency_bucket)) return false;
      if (STATE.matchFilter === "upcoming" && !m.is_upcoming) return false;
      if (STATE.matchFilter === "kpss_free" && !m.is_kpss_free) return false;
      if (STATE.matchFilter === "is_4b" && !m.is_4b) return false;
      if (STATE.matchFilter === "city" && !m.city_matched) return false;
      if (q) {
        const hay = `${m.institution} ${m.title} ${m.position} ${m.city} ${m.category} ${m.source_name}`.toLocaleLowerCase("tr-TR");
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    filtered = filtered.slice().sort((a, b) => {
      if (sortBy === "deadline_asc") {
        const da = a.days_to_end != null ? a.days_to_end : 9999;
        const db = b.days_to_end != null ? b.days_to_end : 9999;
        if (da !== db) return da - db;
      } else if (sortBy === "quota_desc") {
        const qa = Number(a.total_positions) || 0;
        const qb = Number(b.total_positions) || 0;
        if (qb !== qa) return qb - qa;
      } else if (sortBy === "newest") {
        return (Number(b.job_id || b.id) || 0) - (Number(a.job_id || a.id) || 0);
      }
      return (b.score || 0) - (a.score || 0);
    });

    const pwCtx = getUiPaywallContext();
    const visibleLimit = pwCtx.limits.visibleMatches || 4;
    const isBlurGated = pwCtx.paywallActive && STATE.matchFilter !== "verify_guide" && filtered.length > visibleLimit;
    const visible = isBlurGated ? filtered.slice(0, visibleLimit) : filtered.slice(0, STATE.matchVisibleCount);

    const metaBar = document.getElementById("matches-meta-bar");
    if (metaBar) {
      const countText = isBlurGated
        ? `<span><strong>${filtered.length}</strong> ilandan ilk <strong>${visible.length}</strong> tanesi ücretsiz açık • <strong>+${filtered.length - visible.length}</strong> ilan Pro Aday'da</span>`
        : `<span><strong>${filtered.length}</strong> ilandan <strong>${visible.length}</strong> tanesi gösteriliyor</span>`;
      metaBar.innerHTML =
        countText +
        `<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">` +
          (hiddenActiveCnt > 0 ? `<button type="button" class="text-link-btn" style="min-height:auto;padding:2px 4px;font-size:12px;" onclick="restoreAllHiddenJobs()">Gizlenen (${hiddenActiveCnt}) • Geri Göster</button>` : "") +
          (STATE.matchFilter !== "all" || q ? `<button type="button" class="text-link-btn" style="min-height:auto;padding:2px 4px;font-size:12px;" onclick="document.getElementById('match-search-inp').value='';setMatchFilter('all')">Filtreyi Temizle</button>` : "") +
        `</div>`;
    }

    const listEl = document.getElementById("active-matches-list");
    if (listEl) {
      const verifyIntro = STATE.matchFilter === "verify_guide"
        ? `<div class="verify-guide-note" style="margin-top:0;"><strong>Neden Ayrı Listeleniyor?</strong> Bu ilanların resmî PDF kılavuzundaki kadro satırları henüz otomatik ayrıştırılmamıştır. Yanıltıcı eşleşmeyi önlemek için <strong>Uygun İlanlar</strong> listesi dışında tutuldu; resmî PDF'ten bölüm ve puan şartlarını kontrol edebilirsiniz.</div>`
        : "";
      if (!visible.length) {
        listEl.innerHTML = verifyIntro + `<div class="robot-state-card" style="margin:12px auto;"><h3>Bu filtreye uyan aktif ilan bulunamadı</h3><p class="state-card-desc">Filtreleri temizleyebilir, <strong>Kıl Payı &amp; Simülatör</strong> veya <strong>Neden Elendi?</strong> sekmesinden diğer ilanları inceleyebilirsin.</p></div>`;
      } else {
        let html = verifyIntro + visible.map((m) => renderMatchCardV2(m, "active")).join("");
        if (isBlurGated) {
          const lockedRem = filtered.length - visible.length;
          const blurredCards = filtered.slice(visibleLimit, visibleLimit + 3).map((m) => renderMatchCardV2(m, "active")).join("");
          html += renderProBlurGateHtml(
            blurredCards,
            `🔒 +${lockedRem} PDF-Doğrulanmış Uyumlu İlan Daha Var`,
            "Tüm PDF kadro tabloları, sınırsız uygun ilan erişimi ve anlık Telegram/E-posta bildirimleri için Pro Aday planını açın.",
            "all_verified_matches",
            pwCtx.previewOn
          );
        }
        listEl.innerHTML = html;
      }
    }

    const moreWrap = document.getElementById("matches-load-more-wrap");
    const moreBtn = document.getElementById("matches-load-more-btn");
    if (moreWrap && moreBtn) {
      const rem = isBlurGated ? 0 : (filtered.length - visible.length);
      moreWrap.style.display = rem > 0 ? "flex" : "none";
      moreBtn.textContent = `Daha Fazla Göster (+${Math.min(PAGE_SIZE, rem)} ilan daha)`;
    }

    // 4. Belirsiz Başlıklı Resmi Gazete (Kılavuzu İncelenmeli) Bölümü
    const vgSec = document.getElementById("verify-guide-section");
    const vgCnt = document.getElementById("verify-guide-count");
    const vgList = document.getElementById("verify-guide-list");
    if (vgSec && vgCnt && vgList) {
      const vg = ev.verify_guide_jobs || [];
      if (vg.length && STATE.matchFilter !== "verify_guide") {
        vgSec.style.display = "block";
        vgCnt.textContent = String(vg.length);
        vgList.innerHTML = vg.slice(0, 15).map((m) => renderMatchCardV2(m, "active")).join("");
      } else {
        vgSec.style.display = "none";
      }
    }
  }

  /* =====================================================================
     SEKME 2: KIL PAYI & ETKİLEŞİMLİ WHAT-IF SİMÜLATÖRÜ
     ===================================================================== */
  function toggleWhatIfCert(code) {
    const set = new Set(STATE.whatIfCerts);
    if (set.has(code)) set.delete(code);
    else set.add(code);
    STATE.whatIfCerts = Array.from(set);
    runWhatIfSimulation();
  }

  function resetWhatIfSimulator() {
    STATE.whatIfDelta = 0;
    STATE.whatIfCerts = [];
    const sl = document.getElementById("whatif-score-slider");
    if (sl) sl.value = "0";
    runWhatIfSimulation();
  }

  function runWhatIfSimulation() {
    if (!root.KPRCareerEngine || !STATE.evalResult) return;
    const sl = document.getElementById("whatif-score-slider");
    const delta = sl ? parseFloat(sl.value) || 0 : STATE.whatIfDelta;
    STATE.whatIfDelta = delta;

    const valEl = document.getElementById("whatif-score-val");
    const hintEl = document.getElementById("whatif-simulated-score-hint");
    const baseScore = STATE.evalResult.user_score;
    if (valEl) valEl.textContent = `+${delta.toFixed(1)} puan`;
    if (hintEl) {
      hintEl.textContent = baseScore !== null
        ? `Simüle: ${Math.min(100, baseScore + delta).toFixed(2)}`
        : "KPSS puanı yok (yalnız belge simülasyonu)";
    }

    const owned = new Set(STATE.evalResult.cert_osym_codes || []);
    const simCertWrap = document.getElementById("whatif-cert-chips");
    if (simCertWrap) {
      const candidates = CERT_CHIPS.filter((c) => !owned.has(c.code)).slice(0, 6);
      simCertWrap.innerHTML = candidates.length
        ? candidates.map((c) => {
            const on = STATE.whatIfCerts.includes(c.code);
            return `<button type="button" class="quick-chip ${on ? "selected" : ""}" onclick="toggleWhatIfCert('${c.code}')">${on ? "✓ " : "+ "}${escHtml(c.label)}</button>`;
          }).join("")
        : `<span style="font-size:12px;color:var(--text-muted);">Temel belgelerin tamamı profilinizde mevcut.</span>`;
    }

    const sim = root.KPRCareerEngine.simulateWhatIf(
      STATE.profile,
      delta,
      STATE.whatIfCerts,
      STATE.jobs,
      STATE.placements,
      STATE.osymCodes,
      { baseResult: STATE.evalResult, rules: STATE.rules }
    );

    const resEl = document.getElementById("whatif-result-summary");
    if (resEl && sim) {
      resEl.innerHTML =
        `<div class="sim-metric"><div class="sim-metric-val">+${sim.delta.active_diff}</div><div class="sim-metric-lbl">Yeni Aktif İlan (Toplam: ${sim.simulated.active_count})</div></div>` +
        `<div class="sim-metric"><div class="sim-metric-val">+${sim.delta.high_diff}</div><div class="sim-metric-lbl">Yeni Yüksek Uyum (Toplam: ${sim.simulated.high_count})</div></div>` +
        `<div class="sim-metric"><div class="sim-metric-val">+${sim.delta.historical_diff}</div><div class="sim-metric-lbl">Yeni Merkezi Taban (Toplam: ${sim.simulated.historical_count})</div></div>`;
    }

    const unlEl = document.getElementById("whatif-unlocked-list");
    if (unlEl && sim) {
      const unlocked = (sim.newly_unlocked_active || []).slice(0, 4);
      unlEl.innerHTML = unlocked.length
        ? `<div style="font-size:12px;font-weight:800;color:var(--ms-pass-fg);">Bu senaryoda yeni açılan canlı ilanlardan örnekler:</div>` +
          unlocked.map((u) => `<div class="check-detail-row"><span class="check-state-tag ms-pass">YENİ</span><div><strong>${escHtml(u.institution)}</strong> — ${escHtml((u.title || "").slice(0, 72))} (%${u.score})</div></div>`).join("")
        : "";
    }
  }

  function quickAddCertAndReeval(code) {
    const cur = new Set(STATE.profile.cert_osym_codes || []);
    cur.add(String(code));
    STATE.profile.cert_osym_codes = Array.from(cur);
    saveLocalProfile();
    if (STATE.fbUser) syncProfileToCloud(false);
    reEvaluateAndRender();
    showToast(`Kod ${code} profilinize eklendi ve analiz güncellendi ✓`);
  }

  function renderNearMissTab() {
    const ev = STATE.evalResult;
    if (!ev) return;
    runWhatIfSimulation();

    const pwCtx = getUiPaywallContext();
    const nmLimit = pwCtx.limits.visibleNearMisses || 2;
    const isNearLocked = pwCtx.paywallActive;

    const grid = document.getElementById("cert-impact-grid");
    if (grid) {
      const roi = ev.cert_impact_summary || [];
      if (!roi.length) {
        grid.innerHTML = `<div class="profile-section-card" style="grid-column:1/-1;margin:0;color:var(--text-secondary);">Eksik belge kaynaklı kaçan ek ilan görünmüyor.</div>`;
      } else {
        const shown = isNearLocked ? roi.slice(0, 2) : roi;
        const extraRoiBanner = (isNearLocked && roi.length > 2)
          ? `<div class="pro-inline-banner" style="grid-column:1/-1;margin-bottom:0;">` +
              `<div class="pro-inline-banner-copy"><strong>🔒 +${roi.length - 2} Yüksek Getirili Sertifika/YDS Fırsatı Daha Var</strong> — Tüm 90 günlük belge ROI analizini ve adım adım kazanım rehberlerini Pro Aday ile açın.</div>` +
              `<button type="button" class="btn-robot-primary btn-sm" onclick="openProUpgradeModal('near_miss_coaching')">Planları İncele →</button>` +
            `</div>`
          : "";
        grid.innerHTML = shown.map((c) =>
          `<div class="cert-impact-card">` +
            `<div>` +
              `<div class="match-eyebrow-row"><span class="ms-pill ms-pass">+${c.unlocked_count} fırsat</span><span class="status-pill">~${c.weeks} hafta</span></div>` +
              `<div style="font-size:14px;font-weight:800;color:var(--text-primary);margin:6px 0 4px;">${escHtml(c.code)} — ${escHtml(c.title)}</div>` +
              `<div style="font-size:12px;color:var(--text-secondary);">${c.active_unlocked} canlı ilan + ${c.historical_unlocked} geçmiş kadro • ${escHtml(c.source || "Resmi Kurum")}</div>` +
            `</div>` +
            `<div style="display:flex;gap:6px;flex-wrap:wrap;">` +
              `<button type="button" class="btn-robot-secondary btn-sm" onclick="openOsymPopover('${escHtml(c.code)}')">Detay</button>` +
              (c.kind === "sertifika" ? `<button type="button" class="btn-robot-primary btn-sm" onclick="quickAddCertAndReeval('${escHtml(c.code)}')">+ Bende Var</button>` : "") +
            `</div>` +
          `</div>`
        ).join("") + extraRoiBanner;
      }
    }

    const listEl = document.getElementById("near-miss-list");
    if (listEl) {
      const items = ev.near_miss_jobs || [];
      if (!items.length) {
        listEl.innerHTML = `<div class="robot-state-card" style="margin:12px auto;"><h3>Kıl payı kaçan ilan bulunmuyor</h3><p class="state-card-desc">Yukarıdaki What-If Simülatörü ile puan artışının etkisini test edebilirsin.</p></div>`;
      } else if (isNearLocked && items.length > nmLimit) {
        const sharpCards = items.slice(0, nmLimit).map((m) => renderMatchCardV2(m, "nearmiss", { lockCoachingGuide: true })).join("");
        const blurredCards = items.slice(nmLimit, nmLimit + 3).map((m) => renderMatchCardV2(m, "nearmiss", { lockCoachingGuide: true })).join("");
        const rem = items.length - nmLimit;
        listEl.innerHTML = sharpCards + renderProBlurGateHtml(
          blurredCards,
          `🔒 +${rem} Kıl Payı Fırsat & "Yetişir mi?" Koçluğu Daha Var`,
          "Eksik sertifika ve YDS eşikleri için zamanlama analizi, yetkili kurum maliyetleri ve adım adım 90 günlük belge rehberini Pro Aday ile açın.",
          "near_miss_coaching",
          pwCtx.previewOn
        );
      } else {
        listEl.innerHTML = items.slice(0, 40).map((m) => renderMatchCardV2(m, "nearmiss", { lockCoachingGuide: isNearLocked })).join("");
      }
    }
  }

  /* =====================================================================
     SEKME 3: NEDEN ELENDİ? (ŞEFFAF ELEME DENETİMİ)
     ===================================================================== */
  function setElimFilter(cat) {
    STATE.elimFilter = cat || "all";
    renderEliminatedTab();
  }

  function renderEliminatedTab() {
    const ev = STATE.evalResult;
    if (!ev) return;
    const allElim = ev.eliminated_jobs || [];
    const q = (document.getElementById("elim-search-inp")?.value || "").toLocaleLowerCase("tr-TR").trim();

    const cats = [
      { k: "all", l: `Tümü (${allElim.length})` },
      { k: "kpss_score", l: "KPSS Puanı" },
      { k: "kpss_expired", l: "KPSS Süresi" },
      { k: "department", l: "Bölüm Kodu" },
      { k: "education", l: "Öğrenim Düzeyi" },
      { k: "track", l: "Akademik / Kulvar" },
      { k: "age", l: "Yaş Sınırı" },
      { k: "ban_4b", l: "4/B 1 Yıl Kuralı" },
      { k: "certs", l: "Çoklu Belge / YDS" }
    ];

    const rail = document.getElementById("elim-filter-rail");
    if (rail) {
      rail.innerHTML = cats.map((c) =>
        `<button type="button" class="quick-chip ${STATE.elimFilter === c.k ? "selected" : ""}" onclick="setElimFilter('${c.k}')">${escHtml(c.l)}</button>`
      ).join("");
    }

    const filtered = allElim.filter((m) => {
      if (STATE.elimFilter !== "all") {
        if (STATE.elimFilter === "certs") {
          if (!["certs", "yds"].includes(m.blocker_category)) return false;
        } else if (m.blocker_category !== STATE.elimFilter) {
          return false;
        }
      }
      if (q) {
        const hay = `${m.institution} ${m.title} ${m.primary_blocker || ""}`.toLocaleLowerCase("tr-TR");
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    const meta = document.getElementById("elim-meta-bar");
    if (meta) meta.textContent = `${filtered.length} elenen ilan şeffaf gerekçeleriyle listeleniyor`;

    const listEl = document.getElementById("eliminated-list");
    if (!listEl) return;
    if (!filtered.length) {
      listEl.innerHTML = `<div class="robot-state-card" style="margin:12px auto;"><h3>Bu kategoride elenen ilan yok</h3></div>`;
      return;
    }

    listEl.innerHTML = filtered.slice(0, 50).map((m, idx) => {
      const checks = (m.checks || []).map((ch) => {
        const cls = ch.state === "PASS" ? "ms-pass" : (ch.state === "WARN" ? "ms-warn" : "ms-fail");
        const tag = ch.state === "PASS" ? "UYGUN" : (ch.state === "WARN" ? "UYARI" : "ENGEL");
        return `<div class="check-detail-row"><span class="check-state-tag ${cls}">${tag}</span><div><strong>${escHtml(ch.label)}:</strong> ${escHtml(ch.detail)}</div></div>`;
      }).join("");
      const pdfSealHtml = m.pdf_verified === true
        ? `<span class="ms-pill ms-pdf-verified">✓ PDF Kılavuz Doğrulandı</span>`
        : "";
      const pdfPositionsHtml = renderPdfPositionsAccordion(m, { mode: "eliminated", defaultOpen: Boolean(q) && idx === 0 });
      return (
        `<article class="match-card-v2" data-job-id="${escHtml(m.job_id || m.id)}">` +
          `<div class="match-card-top">` +
            `<div class="match-card-head-left">` +
              `<div class="match-eyebrow-row"><span class="match-inst">${escHtml(m.institution)}</span>${pdfSealHtml}<span class="status-pill">${escHtml(m.track || "")}</span></div>` +
              `<h3 class="match-title">${escHtml(m.title || m.position)}</h3>` +
            `</div>` +
            `<div class="match-score-box"><span class="ms-pill ms-fail">✕ Elendi</span></div>` +
          `</div>` +
          `<div style="margin:6px 0 10px;"><span class="ms-pill ms-fail">Ana Engel: ${escHtml(m.primary_blocker || (m.blockers || [])[0] || "Şart uyumsuzluğu")}</span></div>` +
          pdfPositionsHtml +
          `<details class="match-accordion"><summary>Tüm Kural Denetimi (${(m.checks || []).length} madde)</summary><div class="checks-detail-list">${checks}</div></details>` +
        `</article>`
      );
    }).join("");
  }

  /* =====================================================================
     SEKME 4: GEÇMİŞ TABAN PUANLAR (GÖRSEL TABAN–TAVAN BULLET-BAR + STRATEJİYE EKLE)
     ===================================================================== */
  function renderScoreBulletBar(userScore, minScore, maxScore) {
    if (minScore == null || !Number.isFinite(Number(minScore))) {
      return `<div class="score-bullet-wrap"><div class="score-bullet-head"><strong>KPSS Şartsız / Noter Kurası</strong><span class="ms-pill ms-info">Kura / Şans</span></div></div>`;
    }
    const minV = Number(minScore);
    const maxV = (maxScore != null && Number.isFinite(Number(maxScore)) && Number(maxScore) > minV)
      ? Number(maxScore)
      : Math.min(100, minV + 4.0);
    const toPct = (v) => Math.max(0, Math.min(100, ((v - 50) / 50) * 100));
    const leftPct = toPct(minV);
    const rightPct = Math.max(leftPct + 2, toPct(maxV));
    const widthPct = Math.min(100 - leftPct, rightPct - leftPct);

    let pinHtml = "";
    let headRight = `<span class="status-pill">Taban: ${minV.toFixed(2)}</span>`;
    if (userScore != null && Number.isFinite(Number(userScore))) {
      const uV = Number(userScore);
      const delta = Math.round((uV - minV) * 100) / 100;
      const pinPct = toPct(uV);
      let pinCls = "pin-warn";
      let badgeCls = "ms-warn";
      let tierLbl = "Hayal";
      if (delta >= 2.5) { pinCls = "pin-pass"; badgeCls = "ms-pass"; tierLbl = "Garanti"; }
      else if (delta >= -1.0) { pinCls = "pin-info"; badgeCls = "ms-info"; tierLbl = "Gerçekçi"; }
      pinHtml = `<div class="score-bullet-pin ${pinCls}" style="left:${pinPct.toFixed(1)}%;" title="Senin Puanın: ${uV.toFixed(2)}"></div>`;
      headRight = `<span class="ms-pill ${badgeCls}">▲ Sen: ${uV.toFixed(2)} (${delta >= 0 ? "+" : ""}${delta.toFixed(2)} • ${tierLbl})</span>`;
    }

    return (
      `<div class="score-bullet-wrap">` +
        `<div class="score-bullet-head">` +
          `<span>Taban–Tavan Aralığı: <strong>${minV.toFixed(2)} – ${maxV.toFixed(2)}</strong></span>` +
          headRight +
        `</div>` +
        `<div class="score-bullet-track" aria-hidden="true">` +
          `<div class="score-bullet-range" style="left:${leftPct.toFixed(1)}%;width:${widthPct.toFixed(1)}%;"></div>` +
          pinHtml +
        `</div>` +
        `<div class="score-bullet-legend"><span>50</span><span>75</span><span>100</span></div>` +
      `</div>`
    );
  }

  function renderHistoricalTab() {
    const ev = STATE.evalResult;
    const listEl = document.getElementById("historical-matches-list");
    if (!ev || !listEl) return;

    const q = (document.getElementById("hist-search-inp")?.value || "").toLocaleLowerCase("tr-TR").trim();
    const chFilter = document.getElementById("hist-type-sel")?.value || "all";
    const items = (ev.historical_matches || []).filter((h) => {
      const pType = h.placement_type || h.channel || "";
      if (chFilter !== "all" && pType !== chFilter) return false;
      if (q) {
        const hay = `${h.institution} ${h.title} ${h.city} ${h.period}`.toLocaleLowerCase("tr-TR");
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    if (!items.length) {
      listEl.innerHTML = `<div class="robot-state-card" style="margin:12px auto;"><h3>Eşleşen geçmiş yerleştirme kaydı bulunamadı</h3></div>`;
      return;
    }

    listEl.innerHTML = items.slice(0, 50).map((h) => {
      const hid = String(h.id);
      const cls = scoreBandClass(h.band);
      const inShortlist = STATE.shortlist.some((x) => String(x.job_id) === hid);
      const chMeta = getChannelMeta(h.application_channel);
      const regMeta = getRegimeMeta(h.employment_regime, h.track, h.is_4b);
      const codeChips = (h.required_dept_codes || []).concat(h.required_cert_codes || []).map((c) => renderOsymCodeChip(c)).join(" ");

      return (
        `<article class="match-card-v2">` +
          `<div class="match-card-top">` +
            `<div class="match-card-head-left">` +
              `<div class="match-eyebrow-row">` +
                `<span class="match-inst">${escHtml(h.institution)}</span>` +
                `<span class="status-pill">${escHtml(h.period || "2025")}</span>` +
                `<span class="status-pill">${escHtml(regMeta.short)}</span>` +
                `<button type="button" class="channel-pill" onclick="openChannelGuidePopover('${escHtml(chMeta.key)}')">${escHtml(chMeta.short)}</button>` +
              `</div>` +
              `<h3 class="match-title">${escHtml(h.title)}</h3>` +
            `</div>` +
            `<div class="match-score-box"><span class="score-ring-pill ${cls}">${escHtml(h.band)} (%${h.score})</span></div>` +
          `</div>` +
          `<div class="match-meta-row"><span>📍 ${escHtml(h.city || "Türkiye Geneli")}</span><span>👥 ${escHtml(h.quota ? h.quota + " Kadro" : "-")}</span><span>📌 ${escHtml(h.score_type || "")}</span></div>` +
          renderScoreBulletBar(ev.user_score, h.min_score, h.max_score) +
          (codeChips ? `<div class="osym-chip-list" style="margin-top:8px;">${codeChips}</div>` : "") +
          `<div class="match-actions-bar" style="margin-top:10px;">` +
            `<div class="match-actions-left">` +
              `<button type="button" class="btn-robot-secondary btn-sm ${inShortlist ? "btn-shortlist-active" : ""}" onclick="toggleShortlistHistorical('${escHtml(hid)}')">${inShortlist ? "★ Stratejide" : "☆ Stratejiye Ekle"}</button>` +
            `</div>` +
            `<div class="match-actions-right">` +
              `<span style="font-size:11.5px;color:var(--text-muted);">${escHtml(h.notes ? h.notes.slice(0, 64) : "Referans geçmiş atama kaydı")}</span>` +
            `</div>` +
          `</div>` +
        `</article>`
      );
    }).join("");
  }

  /* =====================================================================
     SEKME 5: YOL HARİTASI, GERİ SAYIM, 2-SEKMELİ REHBER & AKSİYONLU AI v3
     ===================================================================== */
  function renderOsymCountdown() {
    const strip = document.getElementById("osym-countdown-strip");
    if (!strip) return;
    const ev = getActiveOsymCountdownEvent();
    if (!ev || !ev.start_date) {
      strip.style.display = "none";
      return;
    }
    const todayMs = Date.UTC(
      new Date(Date.now() + 3 * 3600000).getUTCFullYear(),
      new Date(Date.now() + 3 * 3600000).getUTCMonth(),
      new Date(Date.now() + 3 * 3600000).getUTCDate()
    );
    const parseIso = (s) => {
      const m = String(s || "").match(/^(\d{4})-(\d{2})-(\d{2})/);
      return m ? Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3])) : NaN;
    };
    const startMs = parseIso(ev.start_date);
    const endMs = parseIso(ev.end_date || ev.start_date);
    const fmtTr = (iso) => {
      const m = String(iso || "").match(/^(\d{4})-(\d{2})-(\d{2})/);
      return m ? `${m[3]}.${m[2]}.${m[1]}` : iso;
    };

    let badgeTxt = "";
    if (!isNaN(startMs) && todayMs < startMs) {
      const d = Math.ceil((startMs - todayMs) / 86400000);
      badgeTxt = `⏳ ${d} gün kaldı`;
    } else if (!isNaN(endMs) && todayMs <= endMs) {
      const d = Math.max(0, Math.ceil((endMs - todayMs) / 86400000));
      badgeTxt = d === 0 ? "🔴 TERCIHLER SON GÜN!" : `🟢 Tercihler Açık (${d} gün kaldı)`;
    } else {
      badgeTxt = "📅 ÖSYM Takvimi";
    }

    const offUrl = safeUrl(ev.official_url || "https://ais.osym.gov.tr/");
    strip.style.display = "flex";
    strip.innerHTML =
      `<div class="osym-cd-left">` +
        `<span class="osym-cd-badge">${escHtml(badgeTxt)}</span>` +
        `<div class="osym-cd-meta">` +
          `<div class="osym-cd-title">${escHtml(ev.title)}</div>` +
          `<div class="osym-cd-sub">${escHtml(fmtTr(ev.start_date))} – ${escHtml(fmtTr(ev.end_date || ev.start_date))} • ${escHtml(ev.notes || "Mülakatsız merkezi yerleştirme")}</div>` +
        `</div>` +
      `</div>` +
      `<div class="osym-cd-actions">` +
        `<button type="button" class="btn-robot-secondary btn-xs" onclick="downloadOsymEventIcs()">📅 Takvime Ekle (.ics)</button>` +
        (offUrl ? `<a href="${escHtml(offUrl)}" target="_blank" rel="noopener noreferrer" class="btn-robot-primary btn-xs">ÖSYM AİS ↗</a>` : "") +
      `</div>`;
  }

  function switchGuideTab(tab) {
    STATE.guideTab = tab === "troubleshoot" ? "troubleshoot" : "matrix";
    const tMat = document.getElementById("guide-tab-matrix");
    const tTrb = document.getElementById("guide-tab-troubleshoot");
    const pMat = document.getElementById("guide-panel-matrix");
    const pTrb = document.getElementById("guide-panel-troubleshoot");
    const isMat = STATE.guideTab === "matrix";
    if (tMat) { tMat.classList.toggle("active", isMat); tMat.setAttribute("aria-selected", isMat ? "true" : "false"); }
    if (tTrb) { tTrb.classList.toggle("active", !isMat); tTrb.setAttribute("aria-selected", !isMat ? "true" : "false"); }
    if (pMat) pMat.style.display = isMat ? "block" : "none";
    if (pTrb) pTrb.style.display = isMat ? "none" : "block";
  }

  function renderRoadmapTab() {
    const ev = STATE.evalResult;
    if (!ev) return;

    renderOsymCountdown();

    // 1. KPSS Geçerlilik Çubuğu + .ics İndirme Butonu
    const ks = ev.kpss_status || {};
    const hl = document.getElementById("rm-kpss-headline");
    const bar = document.getElementById("rm-kpss-bar");
    const sub = document.getElementById("rm-kpss-sub");
    const icsWrap = document.getElementById("rm-kpss-actions");
    if (hl) hl.textContent = ks.label || "-";
    if (bar) {
      let pct = 0;
      if (ks.code === "VALID" || ks.code === "EXPIRING_SOON") {
        pct = Math.max(5, Math.min(100, Math.round(((ks.days_left || 0) / 730) * 100)));
      } else if (ks.code === "ASSUMED_VALID_NO_DATE") {
        pct = 75;
      }
      bar.style.width = pct + "%";
      bar.style.background = ks.code === "EXPIRED" ? "var(--ms-fail-fg)" : (ks.code === "EXPIRING_SOON" ? "var(--ms-warn-fg)" : "var(--brand-navy)");
    }
    if (sub) {
      sub.textContent = ks.warning || (ks.expires_on ? `Tahmini bitiş: ${ks.expires_on} (2 yıllık ÖSYM geçerlilik penceresi)` : "KPSS sınav tarihinizi profilinizden girerek kesin geri sayım başlatabilirsiniz.");
    }
    if (icsWrap) {
      icsWrap.style.display = ks.expires_on ? "block" : "none";
    }

    // 2. Segment & Öğrenci Notu
    const tierEl = document.getElementById("roadmap-tier-title");
    const eduNoteEl = document.getElementById("roadmap-edu-note");
    if (tierEl) tierEl.textContent = ev.roadmap?.tier_title || "-";
    if (eduNoteEl) {
      if (ev.education_note) {
        eduNoteEl.style.display = "block";
        eduNoteEl.textContent = ev.education_note;
      } else {
        eduNoteEl.style.display = "none";
      }
    }

    // 3. 4/B Durumu
    const st4b = document.getElementById("rm-4b-user-status");
    if (st4b) {
      const s = STATE.profile.employment_4b_status || "";
      if (s === "resigned_lt_1y") {
        st4b.className = "status-pill pill-warn";
        st4b.textContent = "Durum: 1 Yıl 4/B Kısıtı Aktif";
      } else if (s === "active") {
        st4b.className = "status-pill pill-warn";
        st4b.textContent = "Durum: Halen 4/B Sözleşmeli";
      } else {
        st4b.className = "status-pill pill-ok";
        st4b.textContent = "Durum: 4/B Engeli Yok";
      }
    }

    // 4. 30 / 90 / 180 Gün Adımları
    const fillUl = (id, arr) => {
      const el = document.getElementById(id);
      if (el) el.innerHTML = (arr || []).map((x) => `<li>${escHtml(x)}</li>`).join("");
    };
    fillUl("rm-30d", ev.roadmap?.steps_30d);
    fillUl("rm-90d", ev.roadmap?.steps_90d);
    fillUl("rm-180d", ev.roadmap?.steps_180d);

    // 5. AI Danışman Kota & İlk Karşılama
    updateAdvisorQuotaBadge();
    if (!STATE.advisorMessages.length) {
      STATE.advisorMessages.push({
        role: "bot",
        text: `Merhaba! Profilin analiz edildi: ${ev.active_matches.length} uygun aktif ilan, ${ev.near_miss_jobs.length} kıl payı fırsat ve ${ev.historical_matches.length} geçmiş taban kaydı tespit edildi. Aşağıdaki stratejik sorulardan birini seçebilir veya "Listemi denetle", "Puanım 84.5 oldu", "Ankara ekle" gibi komutlar yazabilirsin.`,
        actions: [
          { label: "Tercih Stüdyosunu Aç", run: () => openShortlistModal("audit") },
          { label: "Kıl Payı & Simülatör", run: () => robotSwitchTab("tab-nearmiss") }
        ]
      });
    }
    renderAdvisorLog();
  }

  function updateAdvisorQuotaBadge() {
    const badge = document.getElementById("advisor-quota-badge");
    if (!badge) return;
    const pwCtx = getUiPaywallContext();
    const ent = pwCtx.ent;
    if (!ent) { badge.textContent = "Açık"; return; }
    const q = ent.getQuotaStatus(pwCtx.member, pwCtx.flag, getGuestAiUsed());
    if (!q.paywallEnabled) {
      badge.textContent = "Ücretsiz Erişim";
    } else if (q.isGuest) {
      badge.textContent = `Misafir Önizleme: ${q.remaining}/${ent.GUEST_AI_QUOTA || 3}`;
    } else {
      badge.textContent = `Plan: ${String(q.tier || "free").toUpperCase()} • Kalan: ${q.remaining}`;
    }
  }

  function runAdvisorAction(msgIdx, actIdx) {
    const msg = STATE.advisorMessages[Number(msgIdx)];
    const act = msg && Array.isArray(msg.actions) ? msg.actions[Number(actIdx)] : null;
    if (act && typeof act.run === "function") act.run();
  }

  function renderAdvisorLog() {
    const log = document.getElementById("advisor-log");
    if (!log) return;
    log.innerHTML = STATE.advisorMessages.map((m, mi) => {
      const actionsHtml = (m.role !== "user" && Array.isArray(m.actions) && m.actions.length)
        ? `<div class="advisor-action-row">` +
            m.actions.map((a, ai) =>
              `<button type="button" class="btn-robot-secondary btn-xs" onclick="runAdvisorAction(${mi},${ai})">${escHtml(a.label)}</button>`
            ).join("") +
          `</div>`
        : "";
      return `<div class="adv-msg ${m.role === "user" ? "user" : "bot"}">${escHtml(m.text).replace(/\n/g, "<br>")}${actionsHtml}</div>`;
    }).join("");
    log.scrollTop = log.scrollHeight;
  }

  function buildLocalCounselorReply(question) {
    const raw = String(question || "").trim();
    const q = raw.toLocaleLowerCase("tr-TR");
    const ev = STATE.evalResult;
    if (!ev) return { text: "Önce profilinizi tamamlayın.", actions: [] };

    // 1. Komut: "Puanım 84.5 oldu" / "Puanımı 85 yap"
    const mSetScore = q.match(/puan[ıi]m[ıi]?\s*(\d{2}(?:[.,]\d+)?)\s*(?:oldu|yap|güncelle|guncelle)/);
    if (mSetScore) {
      const nextVal = Math.max(40, Math.min(100, parseFloat(mSetScore[1].replace(",", "."))));
      if (Number.isFinite(nextVal)) {
        const sk = activeScoreKeyForEdu(STATE.profile.education_level);
        const prevCnt = ev.active_matches.length;
        if (!STATE.profile.kpss_scores) STATE.profile.kpss_scores = { P3: null, P93: null, P94: null };
        STATE.profile.kpss_scores[sk] = nextVal;
        commitLiveTweak();
        const newCnt = STATE.evalResult ? STATE.evalResult.active_matches.length : prevCnt;
        const diff = newCnt - prevCnt;
        return {
          text: `${sk} puanın ${nextVal.toFixed(2)} olarak güncellendi ve analiz yenilendi ✓\nAktif uygun ilan sayısı: ${newCnt} (${diff >= 0 ? "+" : ""}${diff}).`,
          actions: [{ label: "Uygun İlanları Gör", run: () => robotSwitchTab("tab-matches") }]
        };
      }
    }

    // 2. Komut: Sertifika ekle ("6225 aldım", "bilgisayar sertifikası aldım", "6217 aldım", "6519 aldım")
    if ((q.includes("aldım") || q.includes("aldim") || q.includes("var") || q.includes("ekle")) &&
      (q.includes("6225") || q.includes("bilgisayar sertifik") || q.includes("6217") || q.includes("ögg") || q.includes("6519") || q.includes("ehliyet"))) {
      let code = "6225";
      if (q.includes("6218")) code = "6218";
      else if (q.includes("6217") || q.includes("ögg")) code = "6217";
      else if (q.includes("6519") || q.includes("ehliyet")) code = "6519";
      quickAddCertAndReeval(code);
      return {
        text: `ÖSYM ${code} sertifikası profiline eklendi ve tüm eşleşmeler yeniden hesaplandı ✓`,
        actions: [{ label: "Yeni Eşleşmeleri Gör", run: () => robotSwitchTab("tab-matches") }]
      };
    }

    // 3. Komut: "<Şehir> ekle"
    const mAddCity = q.match(/([a-zçğıöşü]+)\s*(?:ilini|şehrini|sehrini)?\s*ekle/);
    if (mAddCity && root.KPRCareerEngine && Array.isArray(root.KPRCareerEngine.TURKISH_CITIES_81)) {
      const targetNorm = root.KPRCareerEngine.normalizeTr(mAddCity[1]);
      const foundCity = root.KPRCareerEngine.TURKISH_CITIES_81.find((c) => c.norm === targetNorm);
      if (foundCity) {
        const cur = (STATE.profile.preferred_cities || []).filter((c) => c && c !== "Türkiye Geneli");
        if (!cur.includes(foundCity.name)) cur.push(foundCity.name);
        STATE.profile.preferred_cities = cur;
        commitLiveTweak();
        return {
          text: `${foundCity.name} tercih şehirlerine eklendi ve analiz güncellendi ✓\nAktif şehirler: ${cur.join(", ")}.`,
          actions: [{ label: "Şehrimdeki İlanlar", run: () => { robotSwitchTab("tab-matches"); setMatchFilter("city"); } }]
        };
      }
    }

    // 4. Tercih listesi strateji denetimi
    if (q.includes("liste") || q.includes("denetle") || q.includes("sepet") || q.includes("tercih") || q.includes("strateji")) {
      normalizeShortlistItems();
      if (!STATE.shortlist.length) {
        return {
          text: "Tercih Sepetin şu an boş (0/30). Aktif ilanlardan veya Geçmiş Tabanlar sekmesinden kadroları '☆ Sepet / Stratejiye Ekle' ile ekleyip 5 kurallı ÖSYM strateji denetimi yapabilirsin.",
          actions: [
            { label: "Geçmiş Tabanlara Git", run: () => robotSwitchTab("tab-history") },
            { label: "Uygun İlanlara Git", run: () => robotSwitchTab("tab-matches") }
          ]
        };
      }
      const counts = { hayal: 0, gercekci: 0, garanti: 0, kura: 0 };
      STATE.shortlist.forEach((it) => { counts[classifyPreferenceTier(it, ev.user_score).key]++; });
      const risks = auditPreferenceStrategy();
      const warnOrFail = risks.filter((r) => r.severity === "fail" || r.severity === "warn");
      const summaryLines = [
        `Tercih Sepeti Özeti (${STATE.shortlist.length}/30 slot):`,
        `• Hayal: ${counts.hayal} • Gerçekçi: ${counts.gercekci} • Garanti: ${counts.garanti}${counts.kura ? ` • Kura: ${counts.kura}` : ""}`
      ];
      if (warnOrFail.length) {
        summaryLines.push(`Tespit edilen ${warnOrFail.length} kritik/uyarı bulgusu:`);
        warnOrFail.slice(0, 3).forEach((r) => summaryLines.push(`• ${r.title}: ${r.detail}`));
      } else {
        summaryLines.push("✓ Kritik sıralama veya çakışma hatası tespit edilmedi.");
      }
      const acts = [{ label: "Strateji & Denetimi Aç", run: () => openShortlistModal("audit") }];
      if (risks.some((r) => r.id === "dead_preference")) {
        acts.push({ label: "Sırayı Otomatik Optimize Et", run: () => { autoOptimizeShortlistOrder(); openShortlistModal("list"); } });
      }
      return { text: summaryLines.join("\n"), actions: acts };
    }

    // 5. What-If "Puanım +X artsa"
    const mPlus = q.match(/\+\s*(\d+(?:[.,]\d+)?)/);
    if (mPlus && root.KPRCareerEngine) {
      const delta = Math.min(15, parseFloat(mPlus[1].replace(",", ".")) || 3);
      const sim = root.KPRCareerEngine.simulateWhatIf(
        STATE.profile, delta, [], STATE.jobs, STATE.placements, STATE.osymCodes, { baseResult: STATE.evalResult }
      );
      return {
        text: `Puanın +${delta} artarsa:\n• +${sim.delta.active_diff} yeni aktif ilan (toplam ${sim.simulated.active_count})\n• +${sim.delta.high_diff} yeni yüksek uyum (toplam ${sim.simulated.high_count})\n• +${sim.delta.historical_diff} yeni geçmiş merkezi kadro açılıyor.`,
        actions: [{ label: "What-If Simülatörünü Aç", run: () => robotSwitchTab("tab-nearmiss") }]
      };
    }

    // 6. 4/A vs 4/B vs 399 KİT vs 4/D / 3+1
    if (q.includes("4/a") || q.includes("kit") || q.includes("399") || q.includes("4/d") || q.includes("3+1") || q.includes("statü") || q.includes("fark")) {
      return {
        text: "Kamu Statüleri Hızlı Karşılaştırma:\n• 657/4-A Memur: Doğrudan asli kadro + tayin hakkı; ÖSYM merkezi yerleşmede KPSS puanı yanar.\n• 657/4-B (3+1): 3 yıl sonunda 4/A kadroya geçiş; tek taraflı fesihte 1 yıl yeni 4/B yasağı vardır, ancak ÖSYM KPSS puanı yanmaz.\n• 399 KHK KİT (DHMİ/TEİAŞ/TCDD): En yüksek merkezi maaş & ek primler; 4/B fesih cezasına tabi değildir.\n• 4857/4-D İşçi: KPSS'siz noter kurası, TİS + yılda 52 gün tediye, tayin hakkı kısıtlıdır.",
        actions: [{
          label: "Statü Tablosunu Göster",
          run: () => {
            switchGuideTab("matrix");
            document.getElementById("statu-rehber-card")?.scrollIntoView({ behavior: "smooth", block: "center" });
          }
        }]
      };
    }

    // 7. 4/B 1 yıl cezası & istisnalar
    if (q.includes("4/b") || q.includes("4b") || q.includes("ceza") || q.includes("istifa") || q.includes("fesih")) {
      return {
        text: "657/4-B 1 Yıl Fesih Cezası Özeti:\n• Sözleşmesini tek taraflı feshedenler 1 yıl süreyle başka 4/B pozisyonuna atanamaz.\n• İstisnalar: Unvan değişikliği (öğrenimle kazanılan üst/farklı unvana geçiş), eş/sağlık mazeretiyle yer değişikliği yapılamaması, doğum ve askerlik.\n• Bu kısıt 657/4-A (ÖSYM kadrolu), 399 KİT ve İŞKUR 4/D işçi alımlarını ETKİLEMEZ.",
        actions: [{
          label: "Mevzuat Rehberine Git",
          run: () => {
            switchGuideTab("matrix");
            document.getElementById("statu-rehber-card")?.scrollIntoView({ behavior: "smooth", block: "center" });
          }
        }]
      };
    }

    // 8. Kariyer Kapısı / ÖSYM AİS / İŞKUR başvuru sorunları
    if (q.includes("kariyer kap") || q.includes("yöksis") || q.includes("yoksis") || q.includes("504") || q.includes("pdf") || q.includes("ais") || q.includes("ösym") || q.includes("osym") || q.includes("işkur") || q.includes("iskur") || q.includes("adnks") || q.includes("ikamet") || q.includes("sorun") || q.includes("hata")) {
      return {
        text: "Başvuru Kanalı Kritik Çözümler:\n• Kariyer Kapısı: YÖKSİS görünmüyorsa e-Devlet barkodlu mezuniyet PDF'i (<2 MB, 150 DPI) yükleyin; 504 yoğunluğunda 'Başvurularım → Tamamlandı' teyidini mutlaka alın.\n• ÖSYM AİS: Tercih öncesi YÖKSİS/MEB eğitim bilgisini güncelleyin; 23:59 son saatine bırakmayın.\n• İŞKUR: İlan tarihindeki ADNKS ikametgah iliniz geçerlidir ve aynı dönem tek il/meslek sınırı uygulanır.",
        actions: [{
          label: "Sorun Giderme Sekmesini Aç",
          run: () => {
            switchGuideTab("troubleshoot");
            document.getElementById("statu-rehber-card")?.scrollIntoView({ behavior: "smooth", block: "center" });
          }
        }]
      };
    }

    // 9. Hangi şehirde şansım yüksek?
    if (q.includes("şehir") || q.includes("sehir") || q.includes("il ") || q.includes("iller") || q.includes("nerede")) {
      const cityCount = {};
      (ev.active_matches || []).forEach((m) => {
        const c = String(m.city || "Türkiye Geneli");
        if (c === "Türkiye Geneli") return;
        cityCount[c] = (cityCount[c] || 0) + 1;
      });
      const topCities = Object.entries(cityCount).sort((a, b) => b[1] - a[1]).slice(0, 5);
      const histSafe = (ev.historical_matches || [])
        .filter((h) => h.min_score != null && ev.user_score != null && (ev.user_score - h.min_score) >= 0)
        .sort((a, b) => (a.min_score || 99) - (b.min_score || 99))
        .slice(0, 4);
      const lines = ["Şehir Bazlı Fırsat Analizin:"];
      if (topCities.length) {
        lines.push("• En çok aktif ilan açan iller: " + topCities.map(([c, n]) => `${c} (${n})`).join(", "));
      }
      if (histSafe.length) {
        lines.push("• Puanının yettiği en düşük geçmiş tabanlı iller: " + histSafe.map((h) => `${h.city} (${Number(h.min_score).toFixed(1)})`).join(", "));
      }
      if (lines.length === 1) lines.push("Aktif ilanların çoğu Türkiye Geneli / çok illi dağılıyor; Geçmiş Tabanlar sekmesinden il bazlı puanları inceleyebilirsin.");
      return {
        text: lines.join("\n"),
        actions: [
          { label: "Geçmiş Tabanları İncele", run: () => robotSwitchTab("tab-history") },
          { label: "Hızlı Ayarlardan İl Seç", run: () => { STATE.workbenchOpen = true; renderWorkbench(); window.scrollTo({ top: 0, behavior: "smooth" }); } }
        ]
      };
    }

    // 10. Acil / son 3 gün ilanlar
    if (q.includes("acil") || q.includes("son 3") || q.includes("biten") || q.includes("yakında")) {
      const crit = (ev.active_matches || []).filter((m) => m.urgency_bucket === "critical_3d");
      if (!crit.length) {
        return {
          text: "Profilinle uyumlu son 3 günde kapanan acil ilan görünmüyor. Bu hafta bitenleri Uygun İlanlar sekmesinden takip edebilirsin.",
          actions: [{ label: "Bu Hafta Bitenleri Gör", run: () => { robotSwitchTab("tab-matches"); setMatchFilter("week_7d"); } }]
        };
      }
      return {
        text: `Son 3 gün içinde kapanacak ${crit.length} uygun ilan var:\n` +
          crit.slice(0, 4).map((m, i) => `${i + 1}) ${m.institution} — ${(m.title || "").slice(0, 48)} (${m.days_to_end === 0 ? "SON GÜN" : m.days_to_end + " gün"})`).join("\n"),
        actions: [{ label: "Son 3 Gün İlanlarına Git", run: () => { robotSwitchTab("tab-matches"); setMatchFilter("critical_3d"); } }]
      };
    }

    // 11. Sertifika / belge / YDS ROI
    if (q.includes("sertifika") || q.includes("belge") || q.includes("getiri") || q.includes("roi") || q.includes("yds")) {
      const top = (ev.cert_impact_summary || []).slice(0, 3);
      if (!top.length) {
        return {
          text: "Mevcut profilinde eksik belge nedeniyle kaçan yüksek öncelikli ilan görünmüyor.",
          actions: [{ label: "Kıl Payı Sekmesine Git", run: () => robotSwitchTab("tab-nearmiss") }]
        };
      }
      return {
        text: "Senin için en yüksek getirili belgeler:\n" + top.map((c, i) => `${i + 1}) ${c.code} ${c.title}: +${c.unlocked_count} fırsat (~${c.weeks} hafta, ${c.source})`).join("\n"),
        actions: [{ label: "ROI Kartlarını İncele", run: () => robotSwitchTab("tab-nearmiss") }]
      };
    }

    // 12. KPSS geçerlilik & öncelikli adım
    if (q.includes("geçerlilik") || q.includes("gecerlilik") || q.includes("öncelik") || q.includes("oncelik") || q.includes("takvim")) {
      const first30 = (ev.roadmap?.steps_30d || [])[0] || "Aktif ilanların son başvuru tarihlerini kontrol et.";
      const acts = [];
      if (ev.kpss_status && ev.kpss_status.expires_on) {
        acts.push({ label: "KPSS Geçerlilik .ics İndir", run: () => downloadKpssExpiryIcs() });
      }
      acts.push({ label: "KPSS-2026/2 .ics İndir", run: () => downloadOsymEventIcs() });
      return {
        text: `KPSS Durumun: ${ev.kpss_status.label}.\nSegmentin: ${ev.roadmap?.tier_title}.\nİlk öncelikli adım: ${first30}`,
        actions: acts
      };
    }

    return {
      text: `Profil özetin: ${ev.active_matches.length} uygun aktif ilan (${ev.urgency_summary?.critical_3d || 0} tanesi son 3 günde), ${ev.near_miss_jobs.length} kıl payı fırsat, ${STATE.shortlist.length}/30 tercih slotu.\nDeneyebileceğin komutlar: "Listemi denetle", "4/A vs 4/B vs KİT", "Puanım +3 artsa?", "Puanım 84.5 oldu", "Ankara ekle", "6225 aldım".`,
      actions: [
        { label: "Listemi Denetle", run: () => askAdvisorPrompt("Tercih listemi denetle") },
        { label: "Kıl Payı Fırsatlar", run: () => robotSwitchTab("tab-nearmiss") }
      ]
    };
  }

  async function askAdvisorPrompt(text) {
    const inp = document.getElementById("advisor-input");
    if (inp) inp.value = text;
    await handleAdvisorSubmit({ preventDefault: function () {} });
  }

  async function handleAdvisorSubmit(ev) {
    if (ev && typeof ev.preventDefault === "function") ev.preventDefault();
    const inp = document.getElementById("advisor-input");
    const q = (inp ? inp.value : "").trim();
    if (!q) return;

    const pwCtx = getUiPaywallContext();
    const ent = pwCtx.ent;
    if (ent && pwCtx.paywallActive) {
      const access = ent.canAccess("unlimited_ai_chat", pwCtx.member, pwCtx.flag, getGuestAiUsed());
      if (!access.allowed) {
        STATE.advisorMessages.push({
          role: "bot",
          text: access.reason || "AI danışman kotanız doldu.",
          actions: [{ label: "✦ Planları İncele", run: () => openProUpgradeModal("unlimited_ai_chat") }]
        });
        renderAdvisorLog();
        showToast(access.reason || "Kota sınırına ulaşıldı.");
        return;
      }
    }

    if (pwCtx.previewMode) {
      incGuestAiUsed();
    } else if (STATE.fbUser && root.KPRFirebase && STATE.flag.paywall_enabled) {
      const qRes = await root.KPRFirebase.consumeAiQuota(STATE.fbUser, { paywall_enabled: true });
      if (!qRes.allowed) {
        if (qRes.blocked) {
          STATE.memberRecord = Object.assign({}, STATE.memberRecord || {}, { is_blocked: true });
          renderWorkspace();
          return;
        }
        STATE.advisorMessages.push({ role: "bot", text: qRes.error || "AI sohbet kotanız doldu.", actions: [] });
        renderAdvisorLog();
        return;
      }
      if (STATE.memberRecord && typeof qRes.used === "number") {
        STATE.memberRecord.ai_chat_used = qRes.used;
      }
    } else if (!STATE.fbUser && STATE.flag.paywall_enabled) {
      incGuestAiUsed();
    }

    if (inp) inp.value = "";
    STATE.advisorMessages.push({ role: "user", text: q });
    const replyObj = buildLocalCounselorReply(q);
    const botMsg = typeof replyObj === "string"
      ? { role: "bot", text: replyObj, actions: [] }
      : { role: "bot", text: replyObj.text || "", actions: Array.isArray(replyObj.actions) ? replyObj.actions : [] };
    STATE.advisorMessages.push(botMsg);
    updateAdvisorQuotaBadge();
    renderAdvisorLog();
  }

  /* =====================================================================
     MODÜL 1: 30-SLOT ÖSYM TERCİH STRATEJİSİ STÜDYOSU, RİSK DENETİMİ & KARŞILAŞTIRMA
     ===================================================================== */
  function classifyPreferenceTier(item, userScore) {
    const rec = findAnyShortlistRecord(item);
    const track = (item && item.track) || (rec && rec.track) || "";
    const isKura = track === "ISKUR_4D_KURA"
      || Boolean(rec && (rec.is_kpss_free || rec.score_type === "KPSS_SIZ" || rec.market_band === "Kura / Şans"));
    if (isKura) {
      return { key: "kura", label: "Kura / Şans", cls: "ms-info", delta: null, cutoff: null };
    }
    const cutoffRaw = (rec && rec.min_score != null) ? rec.min_score
      : ((item && item.min_score != null) ? item.min_score
        : (rec && rec.estimated_cutoff != null ? rec.estimated_cutoff : null));
    const cutoff = cutoffRaw != null && Number.isFinite(Number(cutoffRaw)) ? Number(cutoffRaw) : null;
    const uScore = userScore != null && Number.isFinite(Number(userScore))
      ? Number(userScore)
      : (STATE.evalResult && STATE.evalResult.user_score != null ? Number(STATE.evalResult.user_score) : null);

    if (cutoff !== null && uScore !== null) {
      const delta = Math.round((uScore - cutoff) * 100) / 100;
      if (delta >= 2.5) return { key: "garanti", label: "Garanti", cls: "ms-pass", delta, cutoff };
      if (delta >= -1.0) return { key: "gercekci", label: "Gerçekçi", cls: "ms-info", delta, cutoff };
      return { key: "hayal", label: "Hayal", cls: "ms-warn", delta, cutoff };
    }

    const mb = rec && rec.market_band;
    if (mb === "Güvenli") return { key: "garanti", label: "Garanti", cls: "ms-pass", delta: null, cutoff };
    if (mb === "Hedef") return { key: "gercekci", label: "Gerçekçi", cls: "ms-info", delta: null, cutoff };
    if (mb === "Sürpriz" || mb === "Riskli" || mb === "Özel Sınav") return { key: "hayal", label: "Hayal", cls: "ms-warn", delta: null, cutoff };
    return { key: "gercekci", label: "Gerçekçi", cls: "ms-info", delta: null, cutoff };
  }

  function auditPreferenceStrategy() {
    normalizeShortlistItems();
    const list = STATE.shortlist;
    if (!list.length) return [];
    const uScore = STATE.evalResult ? STATE.evalResult.user_score : null;
    const findings = [];

    const tiers = list.map((it) => classifyPreferenceTier(it, uScore));

    // Kural 1: Ölü Tercih — Garanti, Hayal veya Gerçekçi'nin üstünde sıralanmışsa
    let deadPrefPairs = 0;
    let firstGarantiIdx = -1;
    for (let i = 0; i < tiers.length; i++) {
      if (tiers[i].key === "garanti" && firstGarantiIdx === -1) firstGarantiIdx = i;
      if (firstGarantiIdx !== -1 && i > firstGarantiIdx && (tiers[i].key === "hayal" || tiers[i].key === "gercekci")) {
        deadPrefPairs++;
      }
    }
    if (deadPrefPairs > 0) {
      findings.push({
        id: "dead_preference",
        severity: "fail",
        title: "Ölü Tercih Riski (Sıralama Hatası)",
        detail: `${firstGarantiIdx + 1}. sıradaki Garanti tercihinden sonra ${deadPrefPairs} adet Hayal/Gerçekçi kadro geliyor. ÖSYM üstteki Garanti kadroya yerleştirdiğinde alttaki daha yüksek hedefleriniz hiç değerlendirilmez.`,
        actionLabel: "✨ Sırayı Otomatik Optimize Et (Hayal → Gerçekçi → Garanti)",
        actionId: "auto_optimize"
      });
    }

    // Kural 2: Açıkta Kalma Riski — 5+ tercih ve 0 Garanti
    const nonKuraCount = tiers.filter((t) => t.key !== "kura").length;
    const garantiCount = tiers.filter((t) => t.key === "garanti").length;
    if (list.length >= 5 && nonKuraCount >= 5 && garantiCount === 0) {
      findings.push({
        id: "no_safety_net",
        severity: "warn",
        title: "Açıkta Kalma Riski (0 Garanti Tercih)",
        detail: `Sepetinizde ${list.length} kadro var ancak puanınızın en az +2.5 puan üzerinde olduğu 'Garanti' emniyet tercihi bulunmuyor. Listenin son sıralarına en az 2–3 Garanti kadro eklemeniz önerilir.`
      });
    }

    // Kural 3: Yanık Tercih — 4/A ÖSYM Merkezi Atama Puan Yanma Uyarısı
    const merkeziItems = list.filter((it) => {
      const rec = findAnyShortlistRecord(it);
      const reg = it.employment_regime || (rec && rec.employment_regime) || "";
      const tr = it.track || (rec && rec.track) || "";
      return reg === "4A_MEMUR" || reg === "KIT_399" || tr === "KPSS_B_MERKEZI";
    });
    if (merkeziItems.length > 0) {
      findings.push({
        id: "burned_score_warning",
        severity: "info",
        title: `ÖSYM Merkezi Puan Yanması Hatırlatması (${merkeziItems.length} Kadro)`,
        detail: "Listenizde 657/4-A veya 399 KİT merkezi kadrolar bulunuyor. ÖSYM merkezi yerleştirmede yerleştiğinizde göreve başlamasanız dahi aynı KPSS puanınız 2 yıllık dönem boyunca başka merkezi tercihlerde kullanılamaz. Gitmeyeceğiniz şehri listeye yazmayın."
      });
    }

    // Kural 4: 4/B 1 Yıl Fesih Çakışması
    const b4Items = list.filter((it) => {
      const rec = findAnyShortlistRecord(it);
      return Boolean(it.is_4b || (rec && rec.is_4b) || it.employment_regime === "4B_SOZLESMELI");
    });
    const user4b = STATE.profile.employment_4b_status || "";
    if (b4Items.length > 0 && (user4b === "resigned_lt_1y" || user4b === "active")) {
      findings.push({
        id: "ban_4b_conflict",
        severity: user4b === "resigned_lt_1y" ? "fail" : "warn",
        title: user4b === "resigned_lt_1y" ? "657/4-B 1 Yıl Fesih Engeli Çakışması" : "Aktif 4/B Sözleşmeli Geçiş Uyarısı",
        detail: user4b === "resigned_lt_1y"
          ? `Profilinizde son 1 yıl içinde 4/B feshi görünüyor; listenizdeki ${b4Items.length} adet 4/B kadrosuna (unvan değişikliği/mazeret istisnası yoksa) atanamazsınız.`
          : `Halen 4/B sözleşmeli çalışıyorsunuz. Listenizdeki ${b4Items.length} adet 4/B pozisyona geçmek için unvan değişikliği istisnası şartını kontrol edin.`
      });
    }

    // Kural 5: Son 3 Gün & Eksik Evrak
    const urgentMissingDocs = list.filter((it) => {
      if (it.source_kind === "historical") return false;
      const m = findJobById(it.job_id);
      if (!m || m.days_to_end == null || m.days_to_end < 0 || m.days_to_end > 3) return false;
      const dyn = buildDynamicChecklist(m);
      const chk = STATE.checklists[String(it.job_id)] || {};
      const done = dyn.filter((c) => chk[c.key]).length;
      return done < dyn.length;
    });
    if (urgentMissingDocs.length > 0) {
      findings.push({
        id: "urgent_incomplete_docs",
        severity: "fail",
        title: `Son 3 Gün & Eksik Evrak (${urgentMissingDocs.length} İlan)`,
        detail: `${urgentMissingDocs.map((x) => x.institution || x.job_title).slice(0, 3).join(", ")} başvuruları 3 gün içinde kapanıyor ve evrak kontrol listesi henüz tamamlanmadı.`
      });
    }

    if (!findings.length) {
      findings.push({
        id: "all_clear",
        severity: "pass",
        title: "Tercih Stratejiniz Dengeli Görünüyor",
        detail: "Ölü tercih, 4/B fesih çakışması veya acil eksik evrak riski tespit edilmedi."
      });
    }
    return findings;
  }

  function updateShortlistBadges() {
    const cnt = STATE.shortlist.length;
    const maxSlots = getEffectiveShortlistLimit();
    const setTxt = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = String(v); };
    setTxt("cmd-shortlist-count", cnt);
    setTxt("kpi-shortlist-cnt", cnt);
    setTxt("kpi-shortlist-sub", `${cnt}/${maxSlots} slot • Strateji & Denetim`);
    setTxt("sl-tab-list-cnt", cnt);
    setTxt("sl-tab-list-max", maxSlots);
    setTxt("sl-tab-cmp-cnt", STATE.compareIds.length);
    const risks = cnt ? auditPreferenceStrategy().filter((r) => r.severity === "fail" || r.severity === "warn").length : 0;
    setTxt("sl-tab-audit-cnt", risks);
  }

  function moveShortlistRank(jobId, dir) {
    const jid = String(jobId);
    const idx = STATE.shortlist.findIndex((x) => String(x.job_id) === jid);
    if (idx < 0) return;
    const target = idx + (dir < 0 ? -1 : 1);
    if (target < 0 || target >= STATE.shortlist.length) return;
    const [moved] = STATE.shortlist.splice(idx, 1);
    STATE.shortlist.splice(target, 0, moved);
    STATE.shortlist.forEach((it, i) => { it.rank = i + 1; });
    saveLocalShortlist();
    renderShortlistModalContent();
  }

  function autoOptimizeShortlistOrder() {
    const pwCtx = getUiPaywallContext();
    if (pwCtx.paywallActive) {
      showToast("Tek tık Otomatik Sıralama Pro Aday özelliğidir.");
      openProUpgradeModal("strategy_optimizer");
      return;
    }
    normalizeShortlistItems();
    const uScore = STATE.evalResult ? STATE.evalResult.user_score : null;
    const orderMap = { hayal: 0, gercekci: 1, garanti: 2, kura: 3 };
    STATE.shortlist.sort((a, b) => {
      const ta = classifyPreferenceTier(a, uScore);
      const tb = classifyPreferenceTier(b, uScore);
      const oa = orderMap[ta.key] ?? 1;
      const ob = orderMap[tb.key] ?? 1;
      if (oa !== ob) return oa - ob;
      const ca = ta.cutoff != null ? ta.cutoff : 0;
      const cb = tb.cutoff != null ? tb.cutoff : 0;
      return cb - ca;
    });
    STATE.shortlist.forEach((it, i) => { it.rank = i + 1; });
    saveLocalShortlist();
    renderShortlistModalContent();
    showToast("Tercih sırası Hayal → Gerçekçi → Garanti düzenine optimize edildi ✨");
  }

  async function toggleShortlistJob(jobId) {
    const jid = String(jobId);
    const idx = STATE.shortlist.findIndex((x) => String(x.job_id) === jid);
    if (idx >= 0) {
      STATE.shortlist.splice(idx, 1);
      STATE.shortlist.forEach((it, i) => { it.rank = i + 1; });
      STATE.compareIds = STATE.compareIds.filter((id) => id !== jid);
      saveLocalShortlist();
      if (STATE.fbUser && root.KPRFirebase?.deleteShortlistItem) {
        root.KPRFirebase.deleteShortlistItem(jid, STATE.fbUser).catch(() => {});
      }
      showToast("İlan Tercih Sepetinden çıkarıldı.");
    } else {
      const slotLimit = getEffectiveShortlistLimit();
      if (STATE.shortlist.length >= slotLimit) {
        const pwCtx = getUiPaywallContext();
        if (pwCtx.paywallActive) {
          showToast(`Ücretsiz planda en fazla ${slotLimit} tercih slotu açıktır. 30 slot için Pro Aday'a geçin.`);
          openProUpgradeModal("strategy_optimizer");
        } else {
          showToast(`Tercih Sepetinde en fazla ${MAX_SHORTLIST} kadro tutabilirsiniz.`);
        }
        return;
      }
      const m = findJobById(jid);
      const item = {
        job_id: jid,
        source_kind: "active_job",
        rank: STATE.shortlist.length + 1,
        job_title: (m && (m.title || m.position)) || `İlan #${jid}`,
        institution: (m && m.institution) || "",
        deadline_date: (m && m.application_end_date) || "",
        status: "saved",
        notes: "",
        min_score: (m && m.estimated_cutoff != null) ? Number(m.estimated_cutoff) : null,
        max_score: null,
        track: (m && m.track) || "",
        is_4b: Boolean(m && m.is_4b),
        city: (m && m.city) || "Türkiye Geneli",
        employment_regime: (m && m.employment_regime) || "",
        application_channel: (m && m.application_channel) || ""
      };
      STATE.shortlist.push(item);
      if (STATE.compareIds.length < 3) STATE.compareIds.push(jid);
      saveLocalShortlist();
      if (STATE.fbUser && root.KPRFirebase?.upsertShortlistItem) {
        root.KPRFirebase.upsertShortlistItem(
          Object.assign({}, item, { checklist_json: STATE.checklists[jid] || {} }),
          STATE.fbUser
        ).catch(() => {});
      }
      showToast("İlan Tercih Stratejisine eklendi ★");
    }
    updateShortlistBadges();
    renderActiveMatchesTab();
    renderNearMissTab();
    if (document.getElementById("shortlist-modal")?.classList.contains("open")) {
      renderShortlistModalContent();
    }
  }

  function toggleShortlistHistorical(hpId) {
    const hid = String(hpId);
    const idx = STATE.shortlist.findIndex((x) => String(x.job_id) === hid);
    if (idx >= 0) {
      STATE.shortlist.splice(idx, 1);
      STATE.shortlist.forEach((it, i) => { it.rank = i + 1; });
      STATE.compareIds = STATE.compareIds.filter((id) => id !== hid);
      saveLocalShortlist();
      showToast("Geçmiş kadro Tercih Stratejisinden çıkarıldı.");
    } else {
      const slotLimit = getEffectiveShortlistLimit();
      if (STATE.shortlist.length >= slotLimit) {
        const pwCtx = getUiPaywallContext();
        if (pwCtx.paywallActive) {
          showToast(`Ücretsiz planda en fazla ${slotLimit} tercih slotu açıktır. 30 slot için Pro Aday'a geçin.`);
          openProUpgradeModal("strategy_optimizer");
        } else {
          showToast(`Tercih Stratejisinde en fazla ${MAX_SHORTLIST} kadro tutabilirsiniz.`);
        }
        return;
      }
      const h = findHistoricalById(hid);
      if (!h) return;
      const item = {
        job_id: hid,
        source_kind: "historical",
        rank: STATE.shortlist.length + 1,
        job_title: h.title || `Kadro #${hid}`,
        institution: h.institution || "",
        deadline_date: h.period || "Referans Kadro",
        status: "saved",
        notes: "",
        min_score: h.min_score != null ? Number(h.min_score) : null,
        max_score: h.max_score != null ? Number(h.max_score) : null,
        track: h.track || "",
        is_4b: Boolean(h.is_4b),
        city: h.city || "Türkiye Geneli",
        employment_regime: h.employment_regime || "",
        application_channel: h.application_channel || "osym_ais"
      };
      STATE.shortlist.push(item);
      if (STATE.compareIds.length < 3) STATE.compareIds.push(hid);
      saveLocalShortlist();
      showToast("Referans kadro 30-Slot Tercih Stratejisine eklendi ★");
    }
    updateShortlistBadges();
    renderHistoricalTab();
    if (document.getElementById("shortlist-modal")?.classList.contains("open")) {
      renderShortlistModalContent();
    }
  }

  function updateShortlistStatus(jobId, status) {
    const jid = String(jobId);
    const item = STATE.shortlist.find((x) => String(x.job_id) === jid);
    if (!item) return;
    item.status = status;
    saveLocalShortlist();
    if (STATE.fbUser && root.KPRFirebase?.upsertShortlistItem) {
      root.KPRFirebase.upsertShortlistItem(
        Object.assign({}, item, { checklist_json: STATE.checklists[jid] || {} }),
        STATE.fbUser
      ).catch(() => {});
    }
    showToast("Başvuru durumu güncellendi ✓");
    renderCoachingBriefing();
    renderNotificationCenter();
  }

  function updateShortlistNotes(jobId, noteText) {
    const jid = String(jobId);
    const item = STATE.shortlist.find((x) => String(x.job_id) === jid);
    if (!item) return;
    item.notes = String(noteText || "").slice(0, 240);
    saveLocalShortlist();
    if (STATE.fbUser && root.KPRFirebase?.upsertShortlistItem) {
      root.KPRFirebase.upsertShortlistItem(
        Object.assign({}, item, { checklist_json: STATE.checklists[jid] || {} }),
        STATE.fbUser
      ).catch(() => {});
    }
  }

  function toggleCompareSelect(jobId) {
    const jid = String(jobId);
    const idx = STATE.compareIds.indexOf(jid);
    if (idx >= 0) {
      STATE.compareIds.splice(idx, 1);
    } else {
      if (STATE.compareIds.length >= 3) {
        showToast("Yan yana en fazla 3 kadro karşılaştırabilirsiniz.");
        return;
      }
      STATE.compareIds.push(jid);
    }
    updateShortlistBadges();
    renderShortlistModalContent();
  }

  function openShortlistModal(tab = "list") {
    switchShortlistTab(tab);
    openModal("shortlist-modal");
  }

  function switchShortlistTab(tab) {
    STATE.shortlistTab = ["list", "audit", "compare"].includes(tab) ? tab : "list";
    const tabs = [
      { id: "sl-tab-list", panel: "shortlist-panel-list", key: "list" },
      { id: "sl-tab-audit", panel: "shortlist-panel-audit", key: "audit" },
      { id: "sl-tab-compare", panel: "shortlist-panel-compare", key: "compare" }
    ];
    tabs.forEach((t) => {
      const btn = document.getElementById(t.id);
      const pnl = document.getElementById(t.panel);
      const on = STATE.shortlistTab === t.key;
      if (btn) { btn.classList.toggle("active", on); btn.setAttribute("aria-selected", on ? "true" : "false"); }
      if (pnl) pnl.style.display = on ? "block" : "none";
    });
    renderShortlistModalContent();
  }

  function renderShortlistModalContent() {
    normalizeShortlistItems();
    const sumBar = document.getElementById("strategy-band-summary");
    const listBox = document.getElementById("shortlist-panel-list");
    const auditBox = document.getElementById("shortlist-panel-audit");
    const cmpBox = document.getElementById("shortlist-panel-compare");
    const uScore = STATE.evalResult ? STATE.evalResult.user_score : null;
    const risks = auditPreferenceStrategy();
    const pwCtx = getUiPaywallContext();
    const slotLimit = getEffectiveShortlistLimit();
    updateShortlistBadges();

    // Sticky 3-Segment Strategy Band Summary Bar
    if (sumBar) {
      const total = STATE.shortlist.length;
      if (!total) {
        sumBar.innerHTML =
          `<div class="strategy-band-head"><span>ÖSYM Tercih Dağılımı (0/${slotLimit})</span><span class="status-pill">Kadro bekleniyor</span></div>` +
          `<div class="strategy-seg-track"></div>`;
      } else {
        const cnt = { hayal: 0, gercekci: 0, garanti: 0, kura: 0 };
        STATE.shortlist.forEach((it) => { cnt[classifyPreferenceTier(it, uScore).key]++; });
        const pct = (n) => ((n / total) * 100).toFixed(1);
        const failCnt = risks.filter((r) => r.severity === "fail").length;
        const warnCnt = risks.filter((r) => r.severity === "warn").length;
        const healthPill = failCnt > 0
          ? `<span class="ms-pill ms-fail">✕ ${failCnt} Kritik Risk</span>`
          : (warnCnt > 0 ? `<span class="ms-pill ms-warn">! ${warnCnt} Uyarı</span>` : `<span class="ms-pill ms-pass">✓ Dengeli Liste</span>`);
        sumBar.innerHTML =
          `<div class="strategy-band-head"><span>Strateji Dağılımı (${total}/${slotLimit} slot)</span>${healthPill}</div>` +
          `<div class="strategy-seg-track" role="img" aria-label="Hayal ${cnt.hayal}, Gerçekçi ${cnt.gercekci}, Garanti ${cnt.garanti}">` +
            (cnt.hayal ? `<div class="strategy-seg strategy-seg-hayal" style="width:${pct(cnt.hayal)}%;"></div>` : "") +
            (cnt.gercekci ? `<div class="strategy-seg strategy-seg-gercekci" style="width:${pct(cnt.gercekci)}%;"></div>` : "") +
            (cnt.garanti ? `<div class="strategy-seg strategy-seg-garanti" style="width:${pct(cnt.garanti)}%;"></div>` : "") +
            (cnt.kura ? `<div class="strategy-seg strategy-seg-kura" style="width:${pct(cnt.kura)}%;"></div>` : "") +
          `</div>` +
          `<div class="strategy-band-legend">` +
            `<span><span class="strategy-dot strategy-seg-hayal"></span>Hayal: <strong>${cnt.hayal}</strong></span>` +
            `<span><span class="strategy-dot strategy-seg-gercekci"></span>Gerçekçi: <strong>${cnt.gercekci}</strong></span>` +
            `<span><span class="strategy-dot strategy-seg-garanti"></span>Garanti: <strong>${cnt.garanti}</strong></span>` +
            (cnt.kura ? `<span><span class="strategy-dot strategy-seg-kura"></span>Kura: <strong>${cnt.kura}</strong></span>` : "") +
          `</div>`;
      }
    }

    // Tab 1: Sıralı Liste (1..30)
    if (listBox) {
      if (!STATE.shortlist.length) {
        listBox.innerHTML = `<div class="robot-state-card" style="margin:8px auto;"><h3>Tercih Stratejin Henüz Boş</h3><p class="state-card-desc"><strong>Uygun İlanlar</strong> veya <strong>Geçmiş Tabanlar</strong> sekmelerindeki <strong>☆ Sepet / Stratejiye Ekle</strong> butonuna basarak 30 kadroya kadar sıralı ÖSYM tercih listesi ve risk denetimi oluşturabilirsin.</p></div>`;
      } else {
        const hasOrderRisk = risks.some((r) => r.id === "dead_preference");
        const topAction = hasOrderRisk
          ? `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px;padding:8px 12px;border-radius:var(--radius-md);background:var(--ms-warn-bg);border:1px solid var(--ms-warn-bd);font-size:12.5px;color:var(--ms-warn-fg);"><span>⚠️ Ölü tercih tespit edildi (Garanti, Hayal/Gerçekçi üstünde).</span><button type="button" class="btn-robot-primary btn-xs" onclick="autoOptimizeShortlistOrder()">✨ Sırayı Optimize Et</button></div>`
          : "";
        listBox.innerHTML = topAction + STATE.shortlist.map((item, idx) => {
          const jid = String(item.job_id);
          const rec = findAnyShortlistRecord(item);
          const tier = classifyPreferenceTier(item, uScore);
          const inCmp = STATE.compareIds.includes(jid);
          const isHist = item.source_kind === "historical";
          const dynChecklist = isHist ? [] : buildDynamicChecklist(rec);
          const chkDone = isHist ? 0 : dynChecklist.filter((it) => (STATE.checklists[jid] || {})[it.key]).length;
          const chMeta = getChannelMeta(item.application_channel || (rec && rec.application_channel));
          const cutoffTxt = tier.cutoff != null
            ? `Taban ~${tier.cutoff.toFixed(1)}${tier.delta != null ? ` (${tier.delta >= 0 ? "+" : ""}${tier.delta.toFixed(1)})` : ""}`
            : (isHist ? "KPSS'siz / Kura" : "Kılavuzda");

          return (
            `<div class="rank-row">` +
              `<div class="rank-ctrl-col">` +
                `<span class="rank-num-badge" title="Tercih Sırası">#${idx + 1}</span>` +
                `<button type="button" class="rank-move-btn" aria-label="Yukarı taşı" ${idx === 0 ? "disabled" : ""} onclick="moveShortlistRank('${escHtml(jid)}', -1)">↑</button>` +
                `<button type="button" class="rank-move-btn" aria-label="Aşağı taşı" ${idx === STATE.shortlist.length - 1 ? "disabled" : ""} onclick="moveShortlistRank('${escHtml(jid)}', 1)">↓</button>` +
              `</div>` +
              `<div class="rank-row-main">` +
                `<div class="rank-row-head">` +
                  `<span class="match-inst">${escHtml(item.institution || (rec && rec.institution) || "")}</span>` +
                  `<span class="ms-pill ${tier.cls}">${escHtml(tier.label)}</span>` +
                  `<span class="status-pill">${escHtml(isHist ? "Referans Taban" : chMeta.short)}</span>` +
                `</div>` +
                `<div style="font-weight:800;font-size:13.5px;margin:2px 0 4px;">${escHtml(item.job_title)}</div>` +
                `<div style="font-size:12px;color:var(--text-secondary);">📍 ${escHtml(item.city || (rec && rec.city) || "Türkiye Geneli")} • ${escHtml(cutoffTxt)} • ${escHtml(isHist ? (item.deadline_date || "2025") : ("Son: " + ((rec && rec.end_date_str) || item.deadline_date || "Kılavuzda")))}</div>` +
                `<input type="text" class="robot-input shortlist-note-inp" value="${escHtml(item.notes || "")}" placeholder="Kişisel not ekle (örn: Mülakat tarihi, şehir notu)..." onchange="updateShortlistNotes('${escHtml(jid)}', this.value)">` +
                `<div class="rank-row-actions">` +
                  `<select class="robot-select" style="width:auto;min-height:36px;padding:4px 8px;font-size:12px;" onchange="updateShortlistStatus('${escHtml(jid)}', this.value)">` +
                    `<option value="saved" ${item.status === "saved" ? "selected" : ""}>İncelenecek</option>` +
                    `<option value="applied" ${item.status === "applied" ? "selected" : ""}>Başvuruldu</option>` +
                    `<option value="interview" ${item.status === "interview" ? "selected" : ""}>Mülakat / Süreçte</option>` +
                    `<option value="archived" ${item.status === "archived" ? "selected" : ""}>Arşiv</option>` +
                  `</select>` +
                  `<button type="button" class="btn-robot-secondary btn-sm ${inCmp ? "btn-shortlist-active" : ""}" onclick="toggleCompareSelect('${escHtml(jid)}')">${inCmp ? "✓ Karşılaştırmada" : "Karşılaştır"}</button>` +
                  (!isHist ? `<button type="button" class="btn-robot-secondary btn-sm" onclick="openChecklistModal('${escHtml(jid)}')">📋 ${chkDone}/${dynChecklist.length}</button>` : "") +
                  `<button type="button" class="btn-robot-danger btn-sm" onclick="${isHist ? `toggleShortlistHistorical('${escHtml(jid)}')` : `toggleShortlistJob('${escHtml(jid)}')`}">Çıkar</button>` +
                `</div>` +
              `</div>` +
            `</div>`
          );
        }).join("");
      }
    }

    // Tab 2: Strateji & Risk Denetimi (5 Deterministik Kural)
    if (auditBox) {
      const proAuditBanner = pwCtx.paywallActive
        ? `<div class="pro-inline-banner">` +
            `<div class="pro-inline-banner-copy"><strong>✦ 30 Slot + Tek Tık Otomatik Sıralama + Toplu .ics Takvim</strong> — Ücretsiz planda ${slotLimit} slot ve temel uyarılar açıktır. Tam ÖSYM tercih stüdyosunu Pro Aday ile açın (tekil ilan .ics her zaman ücretsizdir).</div>` +
            `<button type="button" class="btn-robot-primary btn-sm" onclick="openProUpgradeModal('strategy_optimizer')">Pro'yu İncele →</button>` +
          `</div>`
        : "";
      if (!STATE.shortlist.length) {
        auditBox.innerHTML = proAuditBanner + `<div class="robot-state-card" style="margin:8px auto;"><h3>Denetlenecek Tercih Bulunmuyor</h3><p class="state-card-desc">En az 1 kadro eklediğinizde 5 kurallı ÖSYM tercih denetimi (Ölü Tercih, Açıkta Kalma, Puan Yanması, 4/B Çakışması, Acil Eksik Evrak) otomatik çalışır.</p></div>`;
      } else {
        auditBox.innerHTML =
          proAuditBanner +
          `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px;">` +
            `<span style="font-size:12.5px;color:var(--text-secondary);">5 kurallı ÖSYM &amp; 657/4-B deterministik strateji denetimi</span>` +
            `<button type="button" class="btn-robot-secondary btn-sm" onclick="autoOptimizeShortlistOrder()">${pwCtx.paywallActive ? "🔒 " : "✨ "}Hayal → Gerçekçi → Garanti Sırala</button>` +
          `</div>` +
          risks.map((r) => {
            const sevLabel = r.severity === "fail" ? "KRİTİK" : (r.severity === "warn" ? "UYARI" : (r.severity === "pass" ? "UYGUN" : "BİLGİ"));
            const pillCls = r.severity === "fail" ? "ms-fail" : (r.severity === "warn" ? "ms-warn" : (r.severity === "pass" ? "ms-pass" : "ms-info"));
            return (
              `<div class="risk-audit-card audit-${escHtml(r.severity)}">` +
                `<div class="risk-audit-head"><span>${escHtml(r.title)}</span><span class="ms-pill ${pillCls}">${sevLabel}</span></div>` +
                `<div class="risk-audit-body">${escHtml(r.detail)}</div>` +
                (r.actionLabel && r.actionId === "auto_optimize"
                  ? `<div class="risk-audit-action"><button type="button" class="btn-robot-primary btn-sm" onclick="autoOptimizeShortlistOrder()">${escHtml(r.actionLabel)}</button></div>`
                  : "") +
              `</div>`
            );
          }).join("");
      }
    }

    // Tab 3: Yan Yana Karşılaştırma (Başvuru Kanalı + Statü & Haklar satırları dahil)
    if (cmpBox) {
      const picked = STATE.compareIds.map((id) => {
        const sl = STATE.shortlist.find((x) => String(x.job_id) === String(id));
        const rec = findAnyShortlistRecord(sl || id);
        if (!rec && !sl) return null;
        return Object.assign({}, sl || {}, rec || {}, { _sl: sl });
      }).filter(Boolean);

      if (picked.length < 2) {
        cmpBox.innerHTML = `<div class="robot-state-card" style="margin:8px auto;"><h3>Karşılaştırma İçin En Az 2 Kadro Seçin</h3><p class="state-card-desc">Sıralı Liste sekmesinden 2 veya 3 kadroyu <strong>Karşılaştır</strong> olarak işaretleyin.</p></div>`;
      } else {
        const rows = [
          { lbl: "Kurum", fn: (m) => m.institution || "-" },
          { lbl: "Strateji Bandı & Uyum", fn: (m) => {
            const t = classifyPreferenceTier(m._sl || m, uScore);
            return `${t.label}${m.score ? ` • %${m.score}` : ""}${t.cutoff != null ? ` (Taban ~${t.cutoff.toFixed(1)})` : ""}`;
          } },
          { lbl: "Başvuru Kanalı", fn: (m) => getChannelMeta(m.application_channel).label },
          { lbl: "Statü & Haklar", fn: (m) => {
            const r = getRegimeMeta(m.employment_regime, m.track, m.is_4b);
            return `${r.label} — ${r.rights}`;
          } },
          { lbl: "Şehir", fn: (m) => m.city || "Türkiye Geneli" },
          { lbl: "Kontenjan", fn: (m) => m.quota_display || (m.total_positions ? `${m.total_positions} Kişi` : (m.quota ? `${m.quota} Kadro` : "Kılavuzda")) },
          { lbl: "Son Başvuru / Dönem", fn: (m) => m.end_date_str || m.application_end_date || m.period || m.deadline_date || "Kılavuzda" },
          { lbl: "4/B 1 Yıl Riski", fn: (m) => m.is_4b ? "⚠️ 1 yıl fesih kuralı geçerli" : "✓ 4/B kısıtı yok" },
          { lbl: "Özet Kırılım", fn: (m) => (m.checks || []).map((c) => `${c.state === "PASS" ? "✓" : (c.state === "WARN" ? "!" : "✕")} ${c.label}`).join(" • ") || "-" }
        ];
        cmpBox.innerHTML =
          `<div class="compare-table-wrap"><table class="compare-table"><thead><tr><th>Kriter</th>` +
          picked.map((m) => `<th>${escHtml((m.title || m.job_title || m.institution || "").slice(0, 48))}</th>`).join("") +
          `</tr></thead><tbody>` +
          rows.map((r) => `<tr><td><strong>${escHtml(r.lbl)}</strong></td>` + picked.map((m) => `<td>${escHtml(r.fn(m))}</td>`).join("") + `</tr>`).join("") +
          `</tbody></table></div>`;
      }
    }
  }

  function openChecklistModal(jobId) {
    const jid = String(jobId);
    const m = findJobById(jid);
    const meta = document.getElementById("checklist-job-meta");
    if (meta) {
      meta.innerHTML = m
        ? `<strong>${escHtml(m.institution)}</strong> — ${escHtml(m.title || m.position)}`
        : `İlan #${escHtml(jid)}`;
    }
    renderChecklistItems(jid);
    openModal("checklist-modal");
  }

  function renderChecklistItems(jid) {
    const m = findJobById(jid);
    const items = buildDynamicChecklist(m);
    const cur = STATE.checklists[jid] || {};
    const done = items.filter((it) => cur[it.key]).length;
    const lbl = document.getElementById("checklist-progress-label");
    const bar = document.getElementById("checklist-progress-bar");
    const list = document.getElementById("checklist-items-list");
    if (lbl) lbl.textContent = `${done} / ${items.length} evrak hazır`;
    if (bar) bar.style.width = `${items.length ? Math.round((done / items.length) * 100) : 0}%`;
    if (list) {
      list.innerHTML = items.map((it) =>
        `<label class="checkbox-row"><input type="checkbox" ${cur[it.key] ? "checked" : ""} onchange="toggleChecklistItem('${escHtml(jid)}','${escHtml(it.key)}')"><span>${escHtml(it.label)}</span></label>`
      ).join("");
    }
  }

  function toggleChecklistItem(jobId, key) {
    const jid = String(jobId);
    if (!STATE.checklists[jid]) STATE.checklists[jid] = {};
    STATE.checklists[jid][key] = !STATE.checklists[jid][key];
    saveLocalChecklists();
    renderChecklistItems(jid);
    renderActiveMatchesTab();
    const slItem = STATE.shortlist.find((x) => String(x.job_id) === jid);
    if (slItem && STATE.fbUser && root.KPRFirebase?.upsertShortlistItem) {
      root.KPRFirebase.upsertShortlistItem(
        Object.assign({}, slItem, { checklist_json: STATE.checklists[jid] }),
        STATE.fbUser
      ).catch(() => {});
    }
  }

  /* =====================================================================
     PROFİL DÜZENLEME MODALI (DIRTY-STATE KORUMALI)
     ===================================================================== */
  function openProfileModal(opts) {
    const p = STATE.profile;
    const nc = ensureProfileNotificationChannels(p, (STATE.fbUser && STATE.fbUser.email) || "");
    const setV = (id, v) => { const el = document.getElementById(id); if (el) el.value = v ?? ""; };
    const setC = (id, v) => { const el = document.getElementById(id); if (el) el.checked = Boolean(v); };

    setV("prof-fullname", p.full_name || "");
    setV("prof-edu", p.education_level || "lisans");
    setV("prof-grad", p.graduation_status || "mezun");
    setV("prof-dept", p.department_text || "");
    setV("prof-academic", p.academic_level || "");
    setV("prof-disability", p.disability_status || "");
    setC("prof-prior-onlisans", p.has_prior_onlisans);
    setV("prof-kpss-p3", p.kpss_scores?.P3 ?? "");
    setV("prof-kpss-p93", p.kpss_scores?.P93 ?? "");
    setV("prof-kpss-p94", p.kpss_scores?.P94 ?? "");
    const initEffEdu = resolveEffectiveEduForKpss(p.education_level || "lisans", p.graduation_status || "mezun", Boolean(p.has_prior_onlisans));
    const kpSel = document.getElementById("prof-kpss-date");
    if (kpSel) kpSel.innerHTML = buildKpssYearOptionsHtml(initEffEdu, p.kpss_exam_date || p.kpss_exam_year || "");
    setV("prof-kpss-a", p.kpss_a_score ?? "");
    setV("prof-yds", p.yds_score ?? "");
    setV("prof-ales", p.ales_score ?? "");
    setV("prof-ekpss-score", p.ekpss_score ?? "");
    const ekSel = document.getElementById("prof-ekpss-date");
    if (ekSel) ekSel.innerHTML = buildEkpssYearOptionsHtml(p.ekpss_exam_date || "");
    setC("prof-6225-transcript", p.has_6225_transcript_exemption);
    setV("prof-certs-text", p.certificates_text || "");
    setV("prof-birth", p.birth_year ?? "");
    setV("prof-birth-date", p.birth_date || "");
    setV("prof-height", p.height_cm ?? "");
    setV("prof-weight", p.weight_kg ?? "");
    setV("prof-experience", p.experience_years ?? "");
    setV("prof-residence-city", p.residence_city || "");
    setV("prof-gender", p.gender || "belirtilmedi");
    setV("prof-military", p.military_status || "muaf");
    onProfileGenderChange();
    setV("prof-4b-status", p.employment_4b_status || "");
    setV("prof-cities", (p.preferred_cities || ["Türkiye Geneli"]).join(", "));
    setC("prof-strict-city", Boolean(p.strict_city_only));
    setC("prof-open-kpss-a", p.open_to_kpss_a !== false);
    setC("prof-open-4b", p.open_to_4b !== false);
    setC("prof-open-iskur", p.open_to_iskur !== false);
    setC("prof-open-askeri", p.open_to_askeri !== false);
    setC("prof-open-academic", p.open_to_academic !== false);

    setC("prof-nc-email-en", nc.email_enabled);
    setV("prof-nc-email-addr", nc.email_address || (STATE.fbUser && STATE.fbUser.email) || "");
    setC("prof-nc-tg-en", nc.telegram_enabled);
    setV("prof-telegram-id", nc.telegram_chat_id || "");
    setC("prof-nc-push-en", nc.web_push_enabled);
    setC("prof-nc-trig-new", nc.alert_new_match !== false);
    setC("prof-nc-trig-3d", nc.alert_deadline_3d !== false);
    setC("prof-nc-trig-exp", nc.alert_applied_expiry !== false);
    onNotifChannelToggle("prof");

    const rawRefCode = String((STATE.memberRecord && STATE.memberRecord.referral_code) || "").trim();
    const refEl = document.getElementById("prof-ref-code");
    if (refEl) refEl.textContent = rawRefCode || "MİSAFİR";
    const tgDeepBtn = document.getElementById("prof-tg-deeplink-btn");
    if (tgDeepBtn) {
      if (STATE.fbUser && /^[A-Za-z0-9_-]{4,32}$/.test(rawRefCode)) {
        tgDeepBtn.href = `https://t.me/Atamabildirim_bot?start=link_${encodeURIComponent(rawRefCode)}`;
        tgDeepBtn.textContent = "🤖 @Atamabildirim_bot ile Otomatik Bağla →";
      } else {
        tgDeepBtn.href = "https://t.me/Atamabildirim_bot?start=id";
        tgDeepBtn.textContent = "🤖 @Atamabildirim_bot'u Başlat (/id Al) →";
      }
    }
    const planEl = document.getElementById("prof-plan-badge");
    if (planEl) {
      const pwCtx = getUiPaywallContext();
      const tier = (pwCtx.member && pwCtx.member.plan_tier) || "free";
      planEl.textContent = pwCtx.previewOn ? "FREE (Önizleme)" : `${String(tier).toUpperCase()} Plan`;
    }
    const delBtn = document.getElementById("prof-delete-btn");
    if (delBtn) delBtn.style.display = STATE.fbUser ? "inline-flex" : "none";

    const msgBox = document.getElementById("profile-save-msg");
    if (msgBox) { msgBox.className = "auth-msg-box"; msgBox.textContent = ""; }

    onProfileEduChange();
    renderProfileCertChipsOnly();
    renderDeptResolvedBadges("prof");
    document.querySelectorAll("#profile-modal .field-missing-highlight").forEach((el) => {
      el.classList.remove("field-missing-highlight");
    });
    openModal("profile-modal");

    if (opts && opts.highlightMissing) {
      const missingFields = getMissingRobotProfileFields(STATE.profile);
      let firstEl = null;
      missingFields.forEach((m) => {
        const fel = document.getElementById(m.fieldId);
        if (fel) {
          fel.classList.add("field-missing-highlight");
          if (!firstEl) firstEl = fel;
        }
      });
      if (firstEl) {
        setTimeout(() => {
          if (typeof firstEl.scrollIntoView === "function") {
            firstEl.scrollIntoView({ behavior: "smooth", block: "center" });
          }
          if (typeof firstEl.focus === "function") firstEl.focus();
        }, 90);
      }
    } else if (opts && opts.focusSection === "notifications") {
      setTimeout(() => {
        const sec = document.getElementById("profile-notif-section");
        if (sec && typeof sec.scrollIntoView === "function") {
          sec.scrollIntoView({ behavior: "smooth", block: "center" });
        }
      }, 80);
    }
  }

  function onProfileKpssYearChange() {
    const edu = document.getElementById("prof-edu")?.value || "lisans";
    const grad = document.getElementById("prof-grad")?.value || "mezun";
    const hasPrior = Boolean(document.getElementById("prof-prior-onlisans")?.checked);
    const effEdu = resolveEffectiveEduForKpss(edu, grad, hasPrior);
    const sel = document.getElementById("prof-kpss-date");
    const hintEl = document.getElementById("prof-kpss-date-hint");
    if (hintEl) {
      const h = formatKpssYearHint(effEdu, sel ? sel.value : "");
      hintEl.className = h.cls;
      hintEl.textContent = h.text;
    }
  }

  function onProfileGenderChange() {
    const gSel = document.getElementById("prof-gender");
    const mSel = document.getElementById("prof-military");
    if (!gSel || !mSel) return;
    if (gSel.value === "kadin") {
      mSel.value = "muaf";
      mSel.disabled = true;
    } else {
      mSel.disabled = false;
    }
  }

  function onProfileBirthDateChange() {
    const bdEl = document.getElementById("prof-birth-date");
    const byEl = document.getElementById("prof-birth");
    if (!bdEl || !byEl) return;
    const raw = String(bdEl.value || "").trim();
    if (/^\d{4}-\d{2}-\d{2}$/.test(raw)) {
      const y = raw.slice(0, 4);
      if (!byEl.value || byEl.value !== y) byEl.value = y;
    }
  }

  function onProfileEduChange() {
    const edu = document.getElementById("prof-edu")?.value || "lisans";
    const grad = document.getElementById("prof-grad")?.value || "mezun";
    const hasPrior = Boolean(document.getElementById("prof-prior-onlisans")?.checked);
    const wrap = document.getElementById("prof-prior-onlisans-wrap");
    if (wrap) wrap.style.display = (edu === "lisans" && grad === "ogrenci") ? "flex" : "none";
    const effEdu = resolveEffectiveEduForKpss(edu, grad, hasPrior);
    const kpSel = document.getElementById("prof-kpss-date");
    if (kpSel) {
      const prev = kpSel.value || STATE.profile.kpss_exam_date || STATE.profile.kpss_exam_year || "";
      kpSel.innerHTML = buildKpssYearOptionsHtml(effEdu, prev);
      onProfileKpssYearChange();
    }
    renderDeptResolvedBadges("prof");
  }

  function renderProfileCertChipsOnly() {
    const wrap = document.getElementById("prof-cert-checks");
    const certSet = new Set(STATE.profile.cert_osym_codes || []);
    if (wrap) {
      wrap.innerHTML = CERT_CHIPS.map((c) =>
        `<button type="button" class="quick-chip ${certSet.has(c.code) ? "selected" : ""}" data-prof-cert="${c.code}" onclick="profToggleCert('${c.code}')">${escHtml(c.label)}</button>`
      ).join("");
    }
    const osymBox = document.getElementById("prof-osym-chips");
    if (osymBox && STATE.evalResult) {
      const allCodes = Array.from(new Set((STATE.evalResult.dept_osym_codes || []).concat(Array.from(certSet))));
      osymBox.innerHTML = allCodes.map((c) => renderOsymCodeChip(c)).join(" ");
    }
  }

  function profToggleCert(code) {
    // SADECE chip dizisini ve chip sınıfını günceller — diğer inputlara DOKUNMAZ (sıfır state-loss!)
    const cur = new Set(STATE.profile.cert_osym_codes || []);
    if (cur.has(code)) cur.delete(code);
    else cur.add(code);
    STATE.profile.cert_osym_codes = Array.from(cur);
    const btn = document.querySelector(`[data-prof-cert="${code}"]`);
    if (btn) btn.classList.toggle("selected", cur.has(code));
    const osymBox = document.getElementById("prof-osym-chips");
    if (osymBox && STATE.evalResult) {
      const allCodes = Array.from(new Set((STATE.evalResult.dept_osym_codes || []).concat(Array.from(cur))));
      osymBox.innerHTML = allCodes.map((c) => renderOsymCodeChip(c)).join(" ");
    }
  }

  async function saveProfileFromForm(ev) {
    ev.preventDefault();
    const g = (id) => document.getElementById(id);
    const parseOptNum = (id) => {
      const v = String(g(id)?.value || "").replace(",", ".").trim();
      if (!v) return null;
      const n = parseFloat(v);
      return Number.isFinite(n) ? n : null;
    };
    const parseOptNonNegNum = (id) => {
      const v = String(g(id)?.value ?? "").replace(",", ".").trim();
      if (!v) return null;
      const n = parseFloat(v);
      return (Number.isFinite(n) && n >= 0) ? n : null;
    };

    const p = STATE.profile;
    p.full_name = (g("prof-fullname")?.value || "").trim();
    p.education_level = g("prof-edu")?.value || "lisans";
    p.graduation_status = g("prof-grad")?.value || "mezun";
    p.department_text = (g("prof-dept")?.value || "").trim();
    p.academic_level = g("prof-academic")?.value || "";
    p.disability_status = g("prof-disability")?.value || "";
    p.has_prior_onlisans = Boolean(g("prof-prior-onlisans")?.checked);
    p.kpss_scores = {
      P3: parseOptNum("prof-kpss-p3"),
      P93: parseOptNum("prof-kpss-p93"),
      P94: parseOptNum("prof-kpss-p94")
    };
    const effEduSave = resolveEffectiveEduForKpss(p.education_level, p.graduation_status, p.has_prior_onlisans);
    p.kpss_exam_date = resolveKpssDateForEduYear(effEduSave, g("prof-kpss-date")?.value || "");
    const kYrSave = extractYearFromIso(p.kpss_exam_date);
    p.kpss_exam_year = kYrSave ? parseInt(kYrSave, 10) : null;
    p.kpss_a_score = parseOptNum("prof-kpss-a");
    p.yds_score = parseOptNum("prof-yds");
    p.ales_score = parseOptNum("prof-ales");
    p.ekpss_score = parseOptNum("prof-ekpss-score");
    p.ekpss_exam_date = g("prof-ekpss-date")?.value || "";
    p.has_6225_transcript_exemption = Boolean(g("prof-6225-transcript")?.checked);
    p.certificates_text = (g("prof-certs-text")?.value || "").trim();
    const rawBirthDate = String(g("prof-birth-date")?.value || "").trim();
    p.birth_date = /^\d{4}-\d{2}-\d{2}$/.test(rawBirthDate) ? rawBirthDate : "";
    const by = parseInt(g("prof-birth")?.value || "", 10);
    p.birth_year = Number.isFinite(by) ? by : (p.birth_date ? parseInt(p.birth_date.slice(0, 4), 10) : null);
    if (p.birth_date && p.birth_year && parseInt(p.birth_date.slice(0, 4), 10) !== p.birth_year) {
      p.birth_year = parseInt(p.birth_date.slice(0, 4), 10);
    }
    const hCm = parseOptNonNegNum("prof-height");
    p.height_cm = (hCm !== null && hCm >= 130 && hCm <= 230) ? Math.round(hCm) : null;
    const wKg = parseOptNonNegNum("prof-weight");
    p.weight_kg = (wKg !== null && wKg >= 35 && wKg <= 200) ? wKg : null;
    const expY = parseOptNonNegNum("prof-experience");
    p.experience_years = (expY !== null && expY <= 45) ? expY : null;
    p.residence_city = String(g("prof-residence-city")?.value || "").trim();
    p.gender = g("prof-gender")?.value || "belirtilmedi";
    p.military_status = p.gender === "kadin" ? "muaf" : (g("prof-military")?.value || "muaf");
    p.employment_4b_status = g("prof-4b-status")?.value || "";
    const cities = (g("prof-cities")?.value || "").split(",").map((s) => s.trim()).filter(Boolean);
    p.preferred_cities = cities.length ? cities : ["Türkiye Geneli"];
    p.strict_city_only = Boolean(g("prof-strict-city")?.checked) && p.preferred_cities[0] !== "Türkiye Geneli";
    p.open_to_kpss_a = Boolean(g("prof-open-kpss-a")?.checked);
    p.open_to_4b = Boolean(g("prof-open-4b")?.checked);
    p.open_to_iskur = Boolean(g("prof-open-iskur")?.checked);
    p.open_to_askeri = Boolean(g("prof-open-askeri")?.checked);
    p.open_to_academic = Boolean(g("prof-open-academic")?.checked);
    const nc = ensureProfileNotificationChannels(p, (STATE.fbUser && STATE.fbUser.email) || "");
    nc.email_enabled = Boolean(g("prof-nc-email-en")?.checked);
    nc.email_address = (g("prof-nc-email-addr")?.value || "").trim();
    nc.telegram_enabled = Boolean(g("prof-nc-tg-en")?.checked);
    nc.telegram_chat_id = (g("prof-telegram-id")?.value || "").trim();
    nc.web_push_enabled = Boolean(g("prof-nc-push-en")?.checked);
    nc.alert_new_match = Boolean(g("prof-nc-trig-new")?.checked);
    nc.alert_deadline_3d = Boolean(g("prof-nc-trig-3d")?.checked);
    nc.alert_applied_expiry = Boolean(g("prof-nc-trig-exp")?.checked);
    ensureProfileNotificationChannels(p, (STATE.fbUser && STATE.fbUser.email) || "");
    const activeScKey = p.education_level === "lisans" ? "P3" : (p.education_level === "onlisans" ? "P93" : (p.education_level === "ortaogretim" ? "P94" : ""));
    const hasActiveScore = activeScKey && p.kpss_scores && p.kpss_scores[activeScKey] !== null && p.kpss_scores[activeScKey] !== undefined && Number.isFinite(Number(p.kpss_scores[activeScKey]));
    p.kpss_mode = hasActiveScore ? "scored" : "kpss_siz";
    p.education_level_confirmed = true;
    p.robot_pre_profile_prompted = true;
    p.robot_pre_profile_skipped = false;
    p.robot_pre_profile_completed = true;
    p.onboarding_completed = true;
    STATE.dismissedBanners["missing-profile-banner"] = false;

    // Bölüm kodlarını yeni metinden tazele (kategori: "mezuniyet")
    if (root.KPRCareerEngine) {
      const gen = p.education_level === "lisans" ? "4001" : (p.education_level === "onlisans" ? "3001" : (p.education_level === "ortaogretim" ? "2001" : null));
      const mapped = root.KPRCareerEngine.mapTextToOsymCodes(p.department_text, p.education_level, "mezuniyet", STATE.osymCodes);
      p.dept_osym_codes = Array.from(new Set((gen ? [gen] : []).concat(mapped)));
    }

    saveLocalProfile();
    reEvaluateAndRender();

    const msgBox = document.getElementById("profile-save-msg");
    if (STATE.fbUser) {
      const btn = document.getElementById("profile-save-submit-btn");
      if (btn) btn.disabled = true;
      const res = await syncProfileToCloud(false);
      if (btn) btn.disabled = false;
      if (!res.ok) {
        if (msgBox) {
          msgBox.className = "auth-msg-box err";
          msgBox.textContent = "Yerel analiz güncellendi ancak buluta kaydedilemedi: " + res.error;
        }
        showToast("Bulut kayıt hatası: " + res.error);
        return;
      }
    }
    closeModal("profile-modal");
    showToast("Aday Profili & Kariyer Analizi güncellendi ✓");
  }

  function restartOnboarding() {
    closeModal("profile-modal");
    STATE.profile.onboarding_completed = false;
    STATE.wizStep = 0;
    saveLocalProfile();
    renderWorkspace();
  }

  function copyReferralLink() {
    const code = (STATE.memberRecord && STATE.memberRecord.referral_code) || "KPR2026";
    const url = `https://kamupersonelrehberiniz.me/kariyer-robotu/?ref=${encodeURIComponent(code)}`;
    navigator.clipboard?.writeText(url).then(() => showToast("Davet bağlantısı kopyalandı ✓"));
  }

  function exportProfileJson() {
    const blob = new Blob([JSON.stringify({ profile: STATE.profile, shortlist: STATE.shortlist }, null, 2)], { type: "application/json" });
    const blobUrl = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = blobUrl;
    a.download = `kpr-kariyer-profili-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    setTimeout(() => { try { URL.revokeObjectURL(blobUrl); } catch (_) {} }, 4000);
    showToast("Profil JSON dosyası indirildi ✓");
  }

  /* =====================================================================
     HATA BİLDİRİMİ & ÖZEL PDF YAZDIRMA RAPORU
     ===================================================================== */
  function openFeedbackModal(jobId) {
    const m = findJobById(jobId);
    const idInp = document.getElementById("fb-job-id");
    const ttl = document.getElementById("fb-job-title");
    const note = document.getElementById("fb-note");
    if (idInp) idInp.value = String(jobId);
    if (ttl) ttl.textContent = m ? `${m.institution} — ${(m.title || "").slice(0, 50)}` : `İlan #${jobId}`;
    if (note) note.value = "";
    openModal("feedback-modal");
  }

  async function submitMatchFeedbackForm() {
    const jobId = document.getElementById("fb-job-id")?.value || "";
    const reason = document.getElementById("fb-reason")?.value || "Diğer";
    const note = (document.getElementById("fb-note")?.value || "").trim();
    const m = findJobById(jobId);
    try {
      if (root.KPRFirebase && typeof root.KPRFirebase.submitMatchFeedback === "function") {
        await root.KPRFirebase.submitMatchFeedback(STATE.fbUser, {
          job_id: jobId,
          job_title: (m && (m.title || m.institution)) || "",
          reason,
          note
        });
      }
      closeModal("feedback-modal");
      showToast("Geri bildiriminiz için teşekkürler — kalite ekibimize iletildi ✓");
    } catch (e) {
      showToast("Bildirim gönderilemedi: " + (e.message || ""));
    }
  }

  function preparePrintReport() {
    const box = document.getElementById("robot-print-report");
    const ev = STATE.evalResult;
    if (!box || !ev) return;

    normalizeShortlistItems();
    const p = STATE.profile;
    const todayTr = new Date().toLocaleDateString("tr-TR", { day: "2-digit", month: "long", year: "numeric" });
    const topMatches = (ev.active_matches || []).slice(0, 10);
    const risks = auditPreferenceStrategy();

    const slRows = STATE.shortlist.map((s, idx) => {
      const rec = findAnyShortlistRecord(s);
      const tier = classifyPreferenceTier(s, ev.user_score);
      const ch = getChannelMeta(s.application_channel || (rec && rec.application_channel));
      const reg = getRegimeMeta(s.employment_regime || (rec && rec.employment_regime), s.track || (rec && rec.track), s.is_4b);
      const mBand = (rec && rec.market_band) ? rec.market_band : tier.label;
      const cutoffStr = tier.cutoff != null ? `~${tier.cutoff.toFixed(1)}` : "-";
      const dateStr = s.source_kind === "historical"
        ? (s.deadline_date || "Referans")
        : ((rec && rec.end_date_str) || s.deadline_date || "Kılavuzda");
      return (
        `<tr>` +
          `<td><strong>#${idx + 1}</strong></td>` +
          `<td>${escHtml(s.institution)}</td>` +
          `<td>${escHtml(s.job_title)}${s.city ? ` (${escHtml(s.city)})` : ""}</td>` +
          `<td><span class="print-tier-badge">${escHtml(tier.label)}</span> / ${escHtml(mBand)}</td>` +
          `<td>${escHtml(cutoffStr)}</td>` +
          `<td>${escHtml(reg.short)} • ${escHtml(ch.short)}</td>` +
          `<td>${escHtml(dateStr)}</td>` +
        `</tr>`
      );
    }).join("");

    const riskSummaryHtml = STATE.shortlist.length && risks.length
      ? `<div class="print-risk-box"><strong>Strateji Denetim Özeti:</strong> ` +
          risks.map((r) => `[${r.severity === "fail" ? "KRİTİK" : (r.severity === "warn" ? "UYARI" : (r.severity === "pass" ? "UYGUN" : "BİLGİ"))}] ${escHtml(r.title)}`).join(" • ") +
        `</div>`
      : "";

    const matchRows = topMatches.map((m) =>
      `<tr><td>${escHtml(m.institution)}</td><td>${escHtml((m.title || "").slice(0, 72))}</td><td>${escHtml(m.city || "Türkiye Geneli")}</td><td>${escHtml(m.band)} (%${m.score})</td><td>${escHtml(m.end_date_str || "Kılavuzda")}</td></tr>`
    ).join("");

    const roiRows = (ev.cert_impact_summary || []).slice(0, 5).map((c) =>
      `<tr><td>${escHtml(c.code)} — ${escHtml(c.title)}</td><td>+${c.unlocked_count} fırsat</td><td>~${c.weeks} hafta</td><td>${escHtml(c.source || "-")}</td></tr>`
    ).join("");

    box.innerHTML =
      `<h1>Kamu Personel Rehberi — Kişisel Atama &amp; ÖSYM Tercih Stratejisi Dosyası</h1>` +
      `<div style="font-size:9.5pt;color:#475569;margin-bottom:10pt;">Rapor Tarihi: ${escHtml(todayTr)} • kamupersonelrehberiniz.me/kariyer-robotu/</div>` +
      `<h2>1. Aday Profili &amp; ÖSYM Özeti</h2>` +
      `<table><tbody>` +
        `<tr><th>Ad Soyad / Öğrenim</th><td>${escHtml(p.full_name || "Aday")} — ${escHtml(getEduLabel(ev.effective_education))} (${p.graduation_status === "ogrenci" ? "Öğrenci" : "Mezun"})</td></tr>` +
        `<tr><th>KPSS &amp; Geçerlilik</th><td>${ev.user_score !== null ? `${escHtml(ev.score_type)}: ${ev.user_score.toFixed(2)}` : "KPSS Yok / Kura"} — ${escHtml(ev.kpss_status.label)}</td></tr>` +
        `<tr><th>ÖSYM Kodları</th><td>${escHtml((ev.dept_osym_codes || []).concat(ev.cert_osym_codes || []).join(", ") || "-")}</td></tr>` +
        `<tr><th>Eşleşme Özeti</th><td>${ev.active_matches.length} Uygun İlan • ${ev.near_miss_jobs.length} Kıl Payı • ${ev.historical_matches.length} Geçmiş Taban • ${STATE.shortlist.length}/30 Sıralı Tercih</td></tr>` +
      `</tbody></table>` +
      (slRows
        ? `<h2>2. 1–30 Sıralı ÖSYM Tercih Stratejisi Tablosu (${STATE.shortlist.length}/${MAX_SHORTLIST} Kadro)</h2>` +
          riskSummaryHtml +
          `<table><thead><tr><th>#</th><th>Kurum</th><th>Pozisyon / İl</th><th>Bant / Piyasa</th><th>Taban</th><th>Statü &amp; Kanal</th><th>Son Tarih</th></tr></thead><tbody>${slRows}</tbody></table>`
        : "") +
      `<h2>3. En Yüksek Uyumlu Aktif İlanlar (İlk ${topMatches.length})</h2>` +
      `<table><thead><tr><th>Kurum</th><th>İlan / Kadro</th><th>Şehir</th><th>Uyum</th><th>Son Tarih</th></tr></thead><tbody>${matchRows || "<tr><td colspan='5'>Aktif eşleşme bulunmuyor.</td></tr>"}</tbody></table>` +
      (roiRows ? `<h2>4. En Yüksek Getirili Belge / Dil Önerileri</h2><table><thead><tr><th>Belge / Kod</th><th>Açılan Fırsat</th><th>Süre</th><th>Kurum</th></tr></thead><tbody>${roiRows}</tbody></table>` : "") +
      `<h2>5. 30–90–180 Günlük Stratejik Yol Haritası (${escHtml(ev.roadmap?.tier_title || "")})</h2>` +
      `<ul>${(ev.roadmap?.steps_30d || []).concat(ev.roadmap?.steps_90d || []).concat(ev.roadmap?.steps_180d || []).map((s) => `<li>${escHtml(s)}</li>`).join("")}</ul>` +
      `<div class="print-disclaimer"><strong>Resmi Uyarı:</strong> Bu dosya karar destek amaçlıdır. Başvuru öncesinde ilgili kurumun Resmi Gazete, ÖSYM veya Kariyer Kapısı üzerindeki resmi kılavuz metni ve özel şartları esas alınmalıdır.</div>`;
  }

  function robotPrintReport() {
    preparePrintReport();
    window.print();
  }

  /* =====================================================================
     BAŞLATMA (INIT) + DERİN BAĞLANTILAR (?ref=, #p=, ?edu=&score=, ?compare=, ?job=)
     ===================================================================== */
  async function initCareerRobotApp() {
    loadLocalProfile();
    loadLocalShortlist();
    loadLocalChecklists();
    loadLocalHiddenJobs();
    loadLocalScenarios();
    loadLocalReadNotifs();

    let sp = null;
    try {
      sp = new URLSearchParams(window.location.search);
      // Yönetici önizleme kontrolü
      const exp = parseInt(localStorage.getItem("kpr_patron_preview_exp") || "0", 10);
      if (sp.get("preview") === "patron" && exp > Date.now()) {
        STATE.isPatronPreview = true;
      }
      if (sp.get("preview_paywall") === "1") {
        STATE.previewPaywall = true;
      }
      // Davet kodu (?ref=)
      const refCode = (sp.get("ref") || "").trim().slice(0, 40);
      if (refCode) {
        try { sessionStorage.setItem("kpr_referred_by", refCode); } catch (_) {}
      }
    } catch (_) {}

    // Paylaşılan senaryo önizlemesi (#p=<base64url>) — PII içermez
    const sharedProf = decodeProfileFromHash(window.location.hash || "");
    if (sharedProf) {
      STATE.sharedPreviewBackup = JSON.parse(JSON.stringify(STATE.profile));
      STATE.profile = sharedProf;
      STATE.sharedPreviewLabel = buildScenarioShortLabel(sharedProf);
    } else if (sp) {
      // KPSS Puan Hesaplama köprüsü (?edu=lisans&score=84.2)
      const qEdu = String(sp.get("edu") || "").toLowerCase().trim();
      const qScoreRaw = sp.get("score");
      const qScore = qScoreRaw != null ? parseFloat(String(qScoreRaw).replace(",", ".")) : NaN;
      if (["ortaogretim", "onlisans", "lisans"].includes(qEdu) || (Number.isFinite(qScore) && qScore >= 40 && qScore <= 100)) {
        if (["ortaogretim", "onlisans", "lisans"].includes(qEdu)) {
          STATE.profile.education_level = qEdu;
          const gen = qEdu === "lisans" ? "4001" : (qEdu === "onlisans" ? "3001" : "2001");
          if (!Array.isArray(STATE.profile.dept_osym_codes) || !STATE.profile.dept_osym_codes.includes(gen)) {
            STATE.profile.dept_osym_codes = [gen];
          }
        }
        if (Number.isFinite(qScore) && qScore >= 40 && qScore <= 100) {
          const sk = activeScoreKeyForEdu(STATE.profile.education_level);
          if (!STATE.profile.kpss_scores) STATE.profile.kpss_scores = { P3: null, P93: null, P94: null };
          STATE.profile.kpss_scores[sk] = Math.round(qScore * 100) / 100;
        }
        STATE.profile.onboarding_completed = true;
        saveLocalProfile();
      }
    }

    // Özellik bayrağı + canlı verileri paralel yükle (career_rules_v2.json dahil, non-blocking)
    const fetchJson = async (url) => {
      try {
        const r = await fetch(url, { cache: "no-store" });
        return r.ok ? await r.json() : null;
      } catch (_) {
        return null;
      }
    };

    const [flagRes, jobsJson, osymJson, histJson, rulesJson] = await Promise.all([
      (root.KPRFirebase && typeof root.KPRFirebase.fetchRobotFeatureFlag === "function")
        ? root.KPRFirebase.fetchRobotFeatureFlag().catch(() => null)
        : Promise.resolve(null),
      fetchJson("/data/jobs.json"),
      fetchJson("/data/osym_codes.json"),
      fetchJson("/data/historical_placements.json"),
      fetchJson("/data/career_rules_v2.json")
    ]);

    if (flagRes && typeof flagRes === "object") {
      STATE.flag = Object.assign({}, STATE.flag, flagRes);
      if (STATE.flag.preview_paywall === true && STATE.flag.paywall_enabled !== true) {
        STATE.previewPaywall = true;
      }
    }

    STATE.jobs = Array.isArray(jobsJson) ? jobsJson : (jobsJson && Array.isArray(jobsJson.jobs) ? jobsJson.jobs : []);
    STATE.osymCodes = Array.isArray(osymJson) ? osymJson : (osymJson && Array.isArray(osymJson.codes) ? osymJson.codes : []);
    STATE.placements = Array.isArray(histJson) ? histJson : (histJson && Array.isArray(histJson.placements) ? histJson.placements : []);
    STATE.rules = (rulesJson && typeof rulesJson === "object") ? rulesJson : null;

    STATE.osymMap = {};
    STATE.osymCodes.forEach((c) => { STATE.osymMap[String(c.code)] = c; });

    const tickerSum = document.getElementById("ticker-live-summary");
    if (tickerSum && STATE.jobs.length) {
      const pdfCount = STATE.jobs.filter((j) => j && j.req_v2 && j.req_v2.pdf_verified).length;
      tickerSum.textContent = `${STATE.jobs.length} Tekil Aktif İlan (${pdfCount} PDF Doğrulanmış) • ${STATE.osymCodes.length} ÖSYM Nitelik Kodu • 30-Slot Tercih Stratejisi`;
    }

    if (STATE.profile.onboarding_completed && root.KPRCareerEngine) {
      STATE.evalResult = evaluateProfileWithEngine(STATE.profile);
    }
    normalizeShortlistItems();
    renderWorkspace();

    // Deep-links: ?compare=id1,id2 ve ?job=<id>
    if (sp && STATE.evalResult && (STATE.flag.enabled || STATE.isPatronPreview)) {
      const cmpParam = (sp.get("compare") || "").trim();
      if (cmpParam) {
        const cmpIds = cmpParam.split(",").map((x) => x.trim()).filter(Boolean).slice(0, 3);
        if (cmpIds.length >= 2) {
          STATE.compareIds = cmpIds;
          openShortlistModal("compare");
        }
      }
      const jobParam = (sp.get("job") || "").trim();
      if (jobParam) {
        STATE.highlightJobId = jobParam;
        const ev = STATE.evalResult;
        const inActive = (ev.active_matches || []).some((m) => String(m.job_id || m.id) === jobParam);
        const inNear = (ev.near_miss_jobs || []).some((m) => String(m.job_id || m.id) === jobParam);
        const inElim = (ev.eliminated_jobs || []).some((m) => String(m.job_id || m.id) === jobParam);
        if (inActive) {
          robotSwitchTab("tab-matches");
          const idx = (ev.active_matches || []).findIndex((m) => String(m.job_id || m.id) === jobParam);
          if (idx >= STATE.matchVisibleCount) STATE.matchVisibleCount = idx + 6;
          renderActiveMatchesTab();
        } else if (inNear) {
          robotSwitchTab("tab-nearmiss");
        } else if (inElim) {
          robotSwitchTab("tab-eliminated");
        }
        setTimeout(() => {
          const card = document.querySelector(`[data-job-id="${CSS && CSS.escape ? CSS.escape(jobParam) : jobParam}"]`);
          if (card) card.scrollIntoView({ behavior: "smooth", block: "center" });
        }, 120);
      }
    }

    if (root.KPRFirebase && typeof root.KPRFirebase.onAuthStateChanged === "function") {
      root.KPRFirebase.consumeRedirectResult?.().catch(() => {});
      root.KPRFirebase.onAuthStateChanged(async (user) => {
        STATE.fbUser = user || null;
        if (user) {
          await loadProfileFromCloud();
        } else {
          STATE.memberRecord = null;
          renderWorkspace();
        }
      });
    }

    document.addEventListener("kpr:member-profile-updated", (ev) => {
      const detail = ev && ev.detail ? ev.detail : {};
      if (detail.memberRecord) STATE.memberRecord = detail.memberRecord;
      if (detail.profile && typeof detail.profile === "object") {
        STATE.profile = Object.assign(createDefaultProfile(), STATE.profile, detail.profile);
        saveLocalProfile();
        STATE.dismissedBanners["missing-profile-banner"] = false;
        reEvaluateAndRender();
      }
    });
  }

  // Global HTML onclick bağlantıları (Tüm v3.0 modülleri dahil)
  Object.assign(root, {
    openAuthModal,
    closeModal,
    onBackdropClose,
    openProfileModal,
    openShortlistModal,
    switchShortlistTab,
    openChecklistModal,
    toggleChecklistItem,
    openOsymPopover,
    openChannelGuidePopover,
    openCalendarPopover,
    downloadSingleJobIcs,
    downloadShortlistIcs,
    downloadKpssExpiryIcs,
    downloadOsymEventIcs,
    toggleCardMoreMenu,
    openFeedbackModal,
    submitMatchFeedbackForm,
    robotPrintReport,
    robotRetryCloudSync,
    robotResendVerification,
    robotCheckVerification,
    robotLogout,
    robotDeleteAccount,
    robotCopyCurrentUrl,
    robotGoogleSignIn,
    robotSwitchAuthMode,
    robotHandleAuthSubmit,
    robotResetPassword,
    applyQuickPersona,
    wizGoToStep,
    wizNextStep,
    wizPrevStep,
    wizFinish,
    wizSelectEdu,
    wizSelectGrad,
    wizToggleCert,
    wizSyncCurrentStepInputs,
    acknowledgeNewMatches,
    kpiJumpToMatches,
    robotSwitchTab,
    switchGuideTab,
    setMatchFilter,
    onMatchSearchOrSort,
    loadMoreMatches,
    setElimFilter,
    renderEliminatedTab,
    renderHistoricalTab,
    resetWhatIfSimulator,
    runWhatIfSimulation,
    toggleWhatIfCert,
    quickAddCertAndReeval,
    askAdvisorPrompt,
    handleAdvisorSubmit,
    runAdvisorAction,
    toggleShortlistJob,
    toggleShortlistHistorical,
    moveShortlistRank,
    autoOptimizeShortlistOrder,
    updateShortlistStatus,
    updateShortlistNotes,
    toggleCompareSelect,
    hideMatchJob,
    unhideMatchJob,
    restoreAllHiddenJobs,
    dismissBanner,
    onCmdPersonaChange,
    copyShareableScenarioLink,
    applySharedScenarioToProfile,
    exitSharedScenarioPreview,
    saveCurrentScenario,
    loadSavedScenario,
    deleteSavedScenario,
    openManageScenariosPopover,
    importProfileJson,
    toggleWorkbench,
    wbSetMode,
    wbSetEdu,
    wbStepScore,
    wbSetScore,
    wbSetDept,
    wbAddCity,
    wbRemoveCity,
    wbToggleStrictCity,
    wbToggleChannel,
    onProfileEduChange,
    onProfileKpssYearChange,
    onProfileGenderChange,
    onProfileBirthDateChange,
    profToggleCert,
    saveProfileFromForm,
    copyReferralLink,
    exportProfileJson,
    restartOnboarding,
    classifyPreferenceTier,
    auditPreferenceStrategy,
    renderScoreBulletBar,
    buildDynamicChecklist,
    encodeProfileToHash,
    decodeProfileFromHash,
    getUiPaywallContext,
    togglePatronBlurPreview,
    openProUpgradeModal,
    setPricingPeriod,
    toggleNotifDrawer,
    closeNotifDrawer,
    onNotifItemClick,
    markAllNotificationsRead,
    onDeptAcInput,
    onDeptAcKeydown,
    selectDeptAcItem,
    closeDeptAc,
    scheduleCloseDeptAc,
    onNotifChannelToggle,
    handleWebPushToggle
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initCareerRobotApp);
  } else {
    initCareerRobotApp();
  }
})(window);
