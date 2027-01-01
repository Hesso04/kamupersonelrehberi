/* ==========================================================================
   KAMU PERSONEL REHBERİ — SİTE GENELİ ÜYELİK, KVKK/ETK & ÇEREZ MOTORU v1.0
   Lazy Firebase SDK yükleme • 6698 KVKK & 6563 ETK uyumlu rıza kaydı •
   Kayıt sonrası opsiyonel ücretsiz Atama Robotu ön profil sihirbazı •
   Eksik profil bilgisi denetleyici (window.KPRMember.getMissingRobotProfileFields)
   ========================================================================== */
(function (root) {
  "use strict";

  var LEGAL_CONSENT_VERSION = "2027-01-v2";
  var COOKIE_LS_KEY = "kpr_cookie_consent_v1";
  var AUTH_HINT_LS_KEY = "kpr_auth_hint_v1";
  var PROFILE_LS_KEY = "kpr_career_profile_v1";
  var REDIRECT_FLAG_KEY = "kpr_google_redirect_pending";
  var PENDING_CONSENT_KEY = "kpr_pending_signup_consents_v1";

  var FIREBASE_SCRIPTS = [
    "https://www.gstatic.com/firebasejs/10.14.1/firebase-app-compat.js",
    "https://www.gstatic.com/firebasejs/10.14.1/firebase-auth-compat.js",
    "/assets/js/firebase_client.js?v=6.4.1"
  ];

  // Resmî ÖSYM sınav tarihleri (osym.gov.tr — Ön Lisans ve Ortaöğretim 2 yılda bir yalnızca çift yıllarda yapılır)
  var OFFICIAL_KPSS_CYCLES = {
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

  var OFFICIAL_EKPSS_CYCLES = [
    { year: "2026", date: "2026-04-19", label: "2026 EKPSS (19 Nisan 2026 — 2030'a Kadar Geçerli)", status: "valid", note: "Resmî tarih: 19.04.2026 • EKPSS puanı sınav tarihinden itibaren 4 yıl geçerlidir." },
    { year: "2024", date: "2024-04-28", label: "2024 EKPSS (28 Nisan 2024 — 2028'e Kadar Geçerli)", status: "valid", note: "Resmî tarih: 28.04.2024 • EKPSS puanı sınav tarihinden itibaren 4 yıl geçerlidir." },
    { year: "2022", date: "2022-04-24", label: "2022 EKPSS (24 Nisan 2022 — Süresi Doldu)", status: "expired", note: "2022 EKPSS puanının 4 yıllık geçerlilik süresi dolmuştur." }
  ];

  var QUICK_CERTS = [
    { code: "6225", label: "Bilgisayar (6225)" },
    { code: "6519", label: "B Ehliyet (6519)" },
    { code: "6551", label: "C Ehliyet (6551)" },
    { code: "6555", label: "SRC (6555)" },
    { code: "6217", label: "ÖGG Silahsız (6217)" },
    { code: "6218", label: "ÖGG Silahlı (6218)" },
    { code: "6506", label: "Klavye/Katip (6506)" },
    { code: "6229", label: "Hijyen/Aşçı (6229)" }
  ];

  var state = {
    sdkPromise: null,
    authBound: false,
    user: null,
    memberRecord: null,
    authMode: "login",
    osymCodes: null,
    osymLoading: false,
    selectedCerts: new Set(),
    kpssMode: "scored",
    eduLevel: "lisans",
    gradStatus: "mezun",
    hasPriorOnlisans: false,
    activeModal: null,
    toastTimer: null,
    pendingAction: null,
    consentSaving: false,
    unreadInboxCount: 0,
    inboxThreads: [],
    inboxMeta: null,
    inboxLoaded: false,
    inboxLoading: false,
    inboxError: "",
    inboxSchemaMissing: false,
    accountTab: "profile",
    activeThreadId: null,
    authResolved: false,
    authReadyWaiters: []
  };

  /* ------------------------------------------------------------------
     YARDIMCI FONKSİYONLAR
     ------------------------------------------------------------------ */
  function escHtml(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function foldTr(text) {
    return String(text || "")
      .replace(/İ/g, "i")
      .replace(/I/g, "i")
      .toLowerCase()
      .replace(/ı/g, "i")
      .replace(/ğ/g, "g")
      .replace(/ü/g, "u")
      .replace(/ş/g, "s")
      .replace(/ö/g, "o")
      .replace(/ç/g, "c")
      .replace(/[^a-z0-9\s]/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function showToast(msg) {
    var el = document.getElementById("kpr-auth-toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "kpr-auth-toast";
      el.className = "kpr-auth-toast";
      el.setAttribute("role", "status");
      el.setAttribute("aria-live", "polite");
      document.body.appendChild(el);
    }
    el.textContent = String(msg || "");
    el.classList.add("show");
    if (state.toastTimer) clearTimeout(state.toastTimer);
    state.toastTimer = setTimeout(function () {
      el.classList.remove("show");
    }, 3600);
  }

  function getAuthHint() {
    try {
      var raw = localStorage.getItem(AUTH_HINT_LS_KEY);
      if (!raw) return null;
      var parsed = JSON.parse(raw);
      return parsed && parsed.uid ? parsed : null;
    } catch (_) {
      return null;
    }
  }

  function saveAuthHint(user, memberRec) {
    if (!user || !user.uid) {
      try { localStorage.removeItem(AUTH_HINT_LS_KEY); } catch (_) {}
      return;
    }
    var prof = (memberRec && memberRec.profile_json) || {};
    var fullName = String((memberRec && memberRec.full_name) || prof.full_name || user.displayName || "").trim();
    var unreadVal = (memberRec && memberRec.unread_inbox_count !== undefined && memberRec.unread_inbox_count !== null)
      ? Math.max(0, Number(memberRec.unread_inbox_count) || 0)
      : Math.max(0, Number(state.unreadInboxCount) || 0);
    var hint = {
      uid: user.uid,
      email: user.email || "",
      name: fullName || (user.email ? user.email.split("@")[0] : "Üye"),
      pre_completed: Boolean(prof.robot_pre_profile_completed || (memberRec && memberRec.onboarding_completed)),
      consent_ok: hasValidLegalConsent(memberRec),
      unread_count: unreadVal
    };
    try { localStorage.setItem(AUTH_HINT_LS_KEY, JSON.stringify(hint)); } catch (_) {}
  }

  function getInitials(nameOrEmail) {
    var clean = String(nameOrEmail || "Ü").trim();
    if (!clean) return "Ü";
    var parts = clean.split(/\s+/).filter(Boolean);
    if (parts.length >= 2) {
      return (parts[0][0] + parts[parts.length - 1][0]).toLocaleUpperCase("tr-TR");
    }
    return clean.slice(0, 2).toLocaleUpperCase("tr-TR");
  }

  function getFirstName(nameOrEmail) {
    var clean = String(nameOrEmail || "").trim();
    if (!clean) return "Hesabım";
    var part = clean.split(/\s+/)[0];
    if (part.indexOf("@") !== -1) part = part.split("@")[0];
    return part.length > 12 ? part.slice(0, 11) + "…" : part;
  }

  function getLocalRobotProfile() {
    try {
      var raw = localStorage.getItem(PROFILE_LS_KEY);
      if (!raw) return {};
      var p = JSON.parse(raw);
      return p && typeof p === "object" ? p : {};
    } catch (_) {
      return {};
    }
  }

  function saveLocalRobotProfile(prof) {
    try { localStorage.setItem(PROFILE_LS_KEY, JSON.stringify(prof || {})); } catch (_) {}
  }

  function getPendingConsentDraft() {
    try {
      var raw = sessionStorage.getItem(PENDING_CONSENT_KEY);
      if (!raw) return null;
      var parsed = JSON.parse(raw);
      return parsed && parsed.terms_accepted ? parsed : null;
    } catch (_) {
      return null;
    }
  }

  function setPendingConsentDraft(obj) {
    try {
      if (obj) sessionStorage.setItem(PENDING_CONSENT_KEY, JSON.stringify(obj));
      else sessionStorage.removeItem(PENDING_CONSENT_KEY);
    } catch (_) {}
  }

  /* ------------------------------------------------------------------
     ÇEREZ TERCİH YÖNETİMİ (kpr_cookie_consent_v1)
     ------------------------------------------------------------------ */
  function getCookieConsent() {
    try {
      var raw = localStorage.getItem(COOKIE_LS_KEY);
      if (!raw) return null;
      var obj = JSON.parse(raw);
      if (obj && typeof obj === "object" && obj.decided) return obj;
      return null;
    } catch (_) {
      return null;
    }
  }

  function applyCookieConsentSideEffects(consent) {
    var analyticsOn = Boolean(consent && consent.analytics);
    var adsOn = Boolean(consent && consent.ads);
    try {
      root.adsbygoogle = root.adsbygoogle || [];
      root.adsbygoogle.requestNonPersonalizedAds = adsOn ? 0 : 1;
    } catch (_) {}
    if (typeof root.gtag === "function") {
      try {
        root.gtag("consent", "update", {
          analytics_storage: analyticsOn ? "granted" : "denied",
          ad_storage: adsOn ? "granted" : "denied",
          ad_user_data: adsOn ? "granted" : "denied",
          ad_personalization: adsOn ? "granted" : "denied"
        });
      } catch (_) {}
    }
    try {
      document.dispatchEvent(new CustomEvent("kpr:cookie-consent-updated", { detail: consent }));
    } catch (_) {}
  }

  function saveCookieConsent(analytics, ads, closeBannerAndModal) {
    var obj = {
      version: LEGAL_CONSENT_VERSION,
      decided: true,
      updated_at: new Date().toISOString(),
      necessary: true,
      analytics: Boolean(analytics),
      ads: Boolean(ads)
    };
    try { localStorage.setItem(COOKIE_LS_KEY, JSON.stringify(obj)); } catch (_) {}
    applyCookieConsentSideEffects(obj);
    if (closeBannerAndModal !== false) {
      var bar = document.getElementById("kpr-cookie-bar");
      if (bar) bar.classList.remove("open");
      if (state.activeModal === "cookie") closeModal();
    }
    return obj;
  }

  function renderCookieBanner() {
    var existing = getCookieConsent();
    if (existing) {
      applyCookieConsentSideEffects(existing);
      return;
    }
    var bar = document.getElementById("kpr-cookie-bar");
    if (!bar) {
      bar = document.createElement("aside");
      bar.id = "kpr-cookie-bar";
      bar.className = "kpr-cookie-bar";
      bar.setAttribute("role", "region");
      bar.setAttribute("aria-label", "Çerez Bilgilendirme ve Onay");
      bar.innerHTML =
        '<div class="kpr-cookie-copy">' +
          '<strong>Çerez ve Gizlilik Tercihleri:</strong> Platform güvenliği, tema ve oturum için zorunlu çerezler kullanılır. ' +
          'Anonim performans ölçümü ve Google AdSense reklam kişiselleştirme tercihlerinizi yönetebilirsiniz. ' +
          '<a href="/cerez-politikasi/" target="_blank" rel="noopener noreferrer">Çerez Politikası</a>' +
        '</div>' +
        '<div class="kpr-cookie-actions">' +
          '<button type="button" class="kpr-btn-secondary kpr-btn-sm" data-cookie-act="necessary">Yalnızca Zorunlu</button>' +
          '<button type="button" class="kpr-btn-secondary kpr-btn-sm" data-cookie-act="manage">Tercihleri Yönet</button>' +
          '<button type="button" class="kpr-btn-primary kpr-btn-sm" data-cookie-act="accept_all">Tümünü Kabul Et</button>' +
        '</div>';
      document.body.appendChild(bar);
      bar.addEventListener("click", function (ev) {
        var btn = ev.target.closest("[data-cookie-act]");
        if (!btn) return;
        var act = btn.getAttribute("data-cookie-act");
        if (act === "accept_all") {
          saveCookieConsent(true, true, true);
          showToast("Tüm çerez tercihleri kaydedildi ✓");
        } else if (act === "necessary") {
          saveCookieConsent(false, false, true);
          showToast("Yalnızca zorunlu çerezler aktif bırakıldı ✓");
        } else if (act === "manage") {
          openCookiePrefsModal();
        }
      });
    }
    bar.classList.add("open");
  }

  /* ------------------------------------------------------------------
     RESMÎ ÖSYM KPSS / EKPSS SINAV YILI & DÜZEY EŞLEŞTİRME YARDIMCILARI
     ------------------------------------------------------------------ */
  function resolveEffectiveEduForKpss(edu, grad, hasPriorOnlisans) {
    var e = String(edu || "lisans").trim();
    if (e === "ilkogretim") return "ilkogretim";
    if (e === "lisans" && grad === "ogrenci") {
      return hasPriorOnlisans ? "onlisans" : "ortaogretim";
    }
    if (e === "onlisans" && grad === "ogrenci") return "ortaogretim";
    return (e === "onlisans" || e === "ortaogretim") ? e : "lisans";
  }

  function extractYearFromIso(dateOrYear) {
    var m = /^(20\d{2})/.exec(String(dateOrYear || "").trim());
    return m ? m[1] : "";
  }

  function getKpssCyclesForEdu(effEdu) {
    if (effEdu === "onlisans") return OFFICIAL_KPSS_CYCLES.onlisans;
    if (effEdu === "ortaogretim") return OFFICIAL_KPSS_CYCLES.ortaogretim;
    if (effEdu === "ilkogretim") return [];
    return OFFICIAL_KPSS_CYCLES.lisans;
  }

  function resolveKpssDateForEduYear(effEdu, yearOrIso) {
    var yr = extractYearFromIso(yearOrIso);
    if (!yr) return "";
    var list = getKpssCyclesForEdu(effEdu);
    for (var i = 0; i < list.length; i++) {
      if (list[i].year === yr) return list[i].date;
    }
    return "";
  }

  function resolveEkpssDateForYear(yearOrIso) {
    var yr = extractYearFromIso(yearOrIso);
    if (!yr) return "";
    for (var i = 0; i < OFFICIAL_EKPSS_CYCLES.length; i++) {
      if (OFFICIAL_EKPSS_CYCLES[i].year === yr) return OFFICIAL_EKPSS_CYCLES[i].date;
    }
    return "";
  }

  function getKpssCycleMeta(effEdu, dateOrYear) {
    var yr = extractYearFromIso(dateOrYear);
    if (!yr) return null;
    var list = getKpssCyclesForEdu(effEdu);
    for (var i = 0; i < list.length; i++) {
      if (list[i].year === yr || list[i].date === dateOrYear) return list[i];
    }
    return null;
  }

  function buildKpssYearOptionsHtml(effEdu, currentDateOrYear) {
    var resolved = resolveKpssDateForEduYear(effEdu, currentDateOrYear);
    var opts = ['<option value="">Yıl Seçiniz</option>'];
    var list = getKpssCyclesForEdu(effEdu);
    for (var i = 0; i < list.length; i++) {
      var item = list[i];
      opts.push(
        '<option value="' + escHtml(item.date) + '"' + (resolved === item.date ? " selected" : "") + '>' +
          escHtml(item.label) +
        '</option>'
      );
    }
    return opts.join("");
  }

  function buildEkpssYearOptionsHtml(currentDateOrYear) {
    var resolved = resolveEkpssDateForYear(currentDateOrYear);
    var opts = ['<option value="">Yıl Seçiniz</option>'];
    for (var i = 0; i < OFFICIAL_EKPSS_CYCLES.length; i++) {
      var item = OFFICIAL_EKPSS_CYCLES[i];
      opts.push(
        '<option value="' + escHtml(item.date) + '"' + (resolved === item.date ? " selected" : "") + '>' +
          escHtml(item.label) +
        '</option>'
      );
    }
    return opts.join("");
  }

  /* ------------------------------------------------------------------
     EKSİK ATAMA ROBOTU PROFİL ALANI DENETLEYİCİSİ (ORTAK KURAL)
     ------------------------------------------------------------------ */
  function getMissingRobotProfileFields(profile) {
    var p = profile && typeof profile === "object" ? profile : {};
    var missing = [];
    var edu = String(p.education_level || "").trim();
    var hasConfirmedEdu = Boolean(
      p.education_level_confirmed ||
      p.robot_pre_profile_completed ||
      p.onboarding_completed
    );
    if (!edu || !hasConfirmedEdu) {
      missing.push({ key: "education_level", label: "Öğrenim Düzeyi", fieldId: "prof-edu" });
    }
    var effectiveEdu = resolveEffectiveEduForKpss(edu || "lisans", p.graduation_status, p.has_prior_onlisans);
    var deptText = String(p.department_text || "").trim();
    var genericSet = { "2001": 1, "3001": 1, "4001": 1 };
    var hasSpecificDeptCode = Array.isArray(p.dept_osym_codes) && p.dept_osym_codes.some(function (c) {
      return c && !genericSet[String(c)];
    });
    if (effectiveEdu !== "ilkogretim" && !deptText && !hasSpecificDeptCode) {
      missing.push({ key: "department_text", label: "Mezun Olunan Bölüm / ÖSYM Kodu", fieldId: "prof-dept" });
    }
    var kpssScores = p.kpss_scores && typeof p.kpss_scores === "object" ? p.kpss_scores : {};
    var scoreKey = effectiveEdu === "lisans" ? "P3" : (effectiveEdu === "onlisans" ? "P93" : (effectiveEdu === "ortaogretim" ? "P94" : ""));
    var rawScore = scoreKey ? kpssScores[scoreKey] : null;
    var hasScore = rawScore !== null && rawScore !== undefined && rawScore !== "" && Number.isFinite(Number(rawScore));
    var isKpssSiz = p.kpss_mode === "kpss_siz";
    if (effectiveEdu !== "ilkogretim" && !hasScore && !isKpssSiz) {
      missing.push({
        key: "kpss_scores",
        label: "KPSS " + scoreKey + " Puanı (veya KPSS'siz Seçimi)",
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

  function hasValidLegalConsent(memberRec) {
    if (!memberRec || typeof memberRec !== "object") return false;
    var prof = (memberRec.profile_json && typeof memberRec.profile_json === "object") ? memberRec.profile_json : {};
    var lc = prof.legal_consents;
    if (lc && typeof lc === "object") {
      if (lc.terms_accepted && lc.kvkk_acknowledged && lc.mandatory_cookies_acknowledged) {
        return true;
      }
    }
    var hasAccepted = Boolean(
      memberRec.consent_accepted_at ||
      memberRec.consent_accepted ||
      prof.consent_accepted_at ||
      prof.consent_accepted
    );
    var hasVersion = Boolean(memberRec.consent_version || prof.consent_version);
    return Boolean(hasAccepted && hasVersion);
  }

  /* ------------------------------------------------------------------
     LAZY FIREBASE SDK & OTURUM YÖNETİMİ
     ------------------------------------------------------------------ */
  function loadScriptOnce(src) {
    return new Promise(function (resolve, reject) {
      var selector = 'script[src="' + src + '"]';
      var existing = document.querySelector(selector);
      if (existing) {
        if (existing.getAttribute("data-loaded") === "1") { resolve(); return; }
        existing.addEventListener("load", function () { resolve(); }, { once: true });
        existing.addEventListener("error", function () { reject(new Error("Script yüklenemedi: " + src)); }, { once: true });
        return;
      }
      var s = document.createElement("script");
      s.src = src;
      s.async = false;
      s.defer = true;
      s.addEventListener("load", function () {
        s.setAttribute("data-loaded", "1");
        resolve();
      }, { once: true });
      s.addEventListener("error", function () { reject(new Error("Script yüklenemedi: " + src)); }, { once: true });
      document.head.appendChild(s);
    });
  }

  function ensureFirebaseLoaded() {
    if (root.KPRFirebase && typeof root.KPRFirebase.onAuthStateChanged === "function") {
      bindAuthListenerOnce();
      return Promise.resolve(root.KPRFirebase);
    }
    if (state.sdkPromise) return state.sdkPromise;
    state.sdkPromise = (async function () {
      for (var i = 0; i < FIREBASE_SCRIPTS.length; i++) {
        var src = FIREBASE_SCRIPTS[i];
        if (i === 0 && root.firebase && root.firebase.apps) continue;
        if (i === 1 && root.firebase && typeof root.firebase.auth === "function") continue;
        if (i === 2 && root.KPRFirebase) continue;
        await loadScriptOnce(src);
      }
      if (!root.KPRFirebase) throw new Error("Kimlik doğrulama servisi başlatılamadı.");
      bindAuthListenerOnce();
      return root.KPRFirebase;
    })().catch(function (err) {
      state.sdkPromise = null;
      throw err;
    });
    return state.sdkPromise;
  }

  function resolveAuthReadyWaiters(user) {
    state.authResolved = true;
    var waiters = state.authReadyWaiters || [];
    state.authReadyWaiters = [];
    for (var i = 0; i < waiters.length; i++) {
      try { waiters[i](user || null); } catch (_) {}
    }
  }

  async function waitForAuthReady(timeoutMs) {
    var ms = Math.max(500, Number(timeoutMs) || 6000);
    try {
      await ensureFirebaseLoaded();
    } catch (_) {
      return state.user || null;
    }
    var current = state.user || (root.KPRFirebase && typeof root.KPRFirebase.getCurrentUser === "function" ? root.KPRFirebase.getCurrentUser() : null);
    if (current) {
      state.user = current;
      return current;
    }
    if (state.authResolved) {
      return null;
    }
    return await new Promise(function (resolve) {
      var settled = false;
      var finish = function (u) {
        if (settled) return;
        settled = true;
        if (timerId !== null) clearTimeout(timerId);
        var resolvedUser = u || state.user || (root.KPRFirebase && typeof root.KPRFirebase.getCurrentUser === "function" ? root.KPRFirebase.getCurrentUser() : null) || null;
        if (resolvedUser && !state.user) state.user = resolvedUser;
        resolve(resolvedUser);
      };
      var timerId = setTimeout(function () { finish(null); }, ms);
      state.authReadyWaiters.push(finish);
    });
  }

  function bindAuthListenerOnce() {
    if (state.authBound || !root.KPRFirebase) return;
    state.authBound = true;
    if (typeof root.KPRFirebase.consumeRedirectResult === "function") {
      root.KPRFirebase.consumeRedirectResult().then(function () {
        try { sessionStorage.removeItem(REDIRECT_FLAG_KEY); } catch (_) {}
      }).catch(function () {});
    }
    root.KPRFirebase.onAuthStateChanged(async function (user) {
      state.user = user || null;
      resolveAuthReadyWaiters(user);
      if (!user) {
        state.memberRecord = null;
        state.unreadInboxCount = 0;
        state.inboxThreads = [];
        state.inboxMeta = null;
        state.inboxLoaded = false;
        state.inboxError = "";
        state.inboxSchemaMissing = false;
        state.activeThreadId = null;
        saveAuthHint(null, null);
        renderHeaderButton();
        return;
      }
      renderHeaderButton();
      if (state.consentSaving) return;
      try {
        var rec = await root.KPRFirebase.fetchMemberRecord(user);
        if (state.consentSaving) return;
        state.memberRecord = rec;
        if (rec && rec.unread_inbox_count !== undefined && rec.unread_inbox_count !== null) {
          state.unreadInboxCount = Math.max(0, Number(rec.unread_inbox_count) || 0);
        }
        saveAuthHint(user, rec);
        renderHeaderButton();

        // /kariyer-robotu/ sayfasında KPRCareerRobot kendi panelini açar; burada sadece kayıt/onay kontrolü yap
        var isRobotPage = location.pathname.indexOf("/kariyer-robotu") === 0;
        var pendingConsent = getPendingConsentDraft();

        // 1. Yeni kayıt veya eksik yasal onay (özellikle ilk kez Google ile giriş!)
        if (!hasValidLegalConsent(rec)) {
          if (pendingConsent && pendingConsent.terms_accepted) {
            await persistLegalConsentRecord(pendingConsent);
            setPendingConsentDraft(null);
            if (!isRobotPage) {
              if (state.pendingAction === "support" || state.pendingAction === "inbox") {
                var actTab = state.pendingAction;
                state.pendingAction = null;
                openAccountModal(actTab);
              } else {
                openPostSignupWelcomeModal();
              }
            }
          } else {
            openMandatoryConsentGateModal();
          }
          return;
        }

        // Geçerli onay mevcutsa açık kalmış bir consent_gate modalını hemen kapat
        if (state.activeModal === "consent_gate") {
          closeModal();
        }

        // Bekleyen destek / mesaj kutusu yönlendirmesi
        if (state.pendingAction === "support" || state.pendingAction === "inbox") {
          var nextTab = state.pendingAction;
          state.pendingAction = null;
          openAccountModal(nextTab);
          return;
        }

        // 2. Kayıt tamam ama Atama Robotu ön profili hiç sorulmamışsa (ve robot sayfasında değilsek)
        var prof = (rec && rec.profile_json) || {};
        if (!isRobotPage && state.activeModal === "auth" && !prof.robot_pre_profile_prompted && !prof.robot_pre_profile_completed && !rec.onboarding_completed) {
          openPostSignupWelcomeModal();
        } else if (state.activeModal === "auth") {
          closeModal();
        } else if (state.activeModal === "account") {
          if (state.accountTab === "profile") {
            renderAccountModalView();
          } else if (state.accountTab === "inbox") {
            if (!state.inboxLoaded && !state.inboxLoading) {
              fetchMemberInboxData(true);
            }
          } else if (state.accountTab === "support") {
            var supSubjEl = document.getElementById("kpr-sup-subj");
            var supBodyEl = document.getElementById("kpr-sup-body");
            var hasDraft = Boolean((supSubjEl && supSubjEl.value.trim()) || (supBodyEl && supBodyEl.value.trim()));
            if (state.inboxSchemaMissing || !hasDraft) {
              renderAccountModalView();
            }
          }
        }
      } catch (e) {
        // Ağ hatasında kullanıcı oturumunu silme ve consent_gate açma
        renderHeaderButton();
      }
    });
  }

  async function persistLegalConsentRecord(consents) {
    if (!state.user || !root.KPRFirebase) throw new Error("Oturum bulunamadı.");
    state.consentSaving = true;
    try {
      var existingRec = state.memberRecord || {};
      var existingProf = (existingRec.profile_json && typeof existingRec.profile_json === "object")
        ? Object.assign({}, existingRec.profile_json)
        : {};
      var nowIso = new Date().toISOString();
      var legalObj = {
        version: LEGAL_CONSENT_VERSION,
        accepted_at: nowIso,
        terms_accepted: true,
        kvkk_acknowledged: true,
        mandatory_cookies_acknowledged: true,
        robot_profile_explicit_consent: Boolean(consents.robot_profile_explicit_consent),
        marketing_email_consent: Boolean(consents.marketing_email_consent)
      };
      existingProf.full_name = existingProf.full_name || consents.full_name || state.user.displayName || "";
      existingProf.legal_consents = legalObj;
      existingProf.cookie_consent = getCookieConsent() || { necessary: true, analytics: false, ads: false };
      if (consents.marketing_email_consent) {
        existingProf.notification_channels = Object.assign(
          {},
          existingProf.notification_channels || root.KPRFirebase.DEFAULT_NOTIFICATION_CHANNELS || {},
          {
            email_enabled: true,
            email_address: state.user.email || ""
          }
        );
      }
      var payload = {
        email: state.user.email || "",
        full_name: existingProf.full_name || state.user.displayName || "",
        education_level: existingProf.education_level || existingRec.education_level || "lisans",
        graduation_status: existingProf.graduation_status || existingRec.graduation_status || "mezun",
        department_text: existingProf.department_text || existingRec.department_text || "",
        dept_osym_codes: existingProf.dept_osym_codes || existingRec.dept_osym_codes || [],
        kpss_scores: existingProf.kpss_scores || existingRec.kpss_scores || {},
        kpss_exam_date: existingProf.kpss_exam_date || existingRec.kpss_exam_date || "",
        yds_score: existingProf.yds_score !== undefined ? existingProf.yds_score : (existingRec.yds_score !== undefined ? existingRec.yds_score : null),
        cert_osym_codes: existingProf.cert_osym_codes || existingRec.cert_osym_codes || [],
        onboarding_completed: Boolean(existingProf.onboarding_completed || existingRec.onboarding_completed),
        consent_accepted: true,
        consent_accepted_at: nowIso,
        consent_version: LEGAL_CONSENT_VERSION,
        profile_json: existingProf
      };
      var saved = await root.KPRFirebase.upsertMemberRecord(state.user, payload);
      state.memberRecord = saved ? Object.assign({}, saved, {
        consent_accepted: true,
        consent_accepted_at: saved.consent_accepted_at || nowIso,
        consent_version: saved.consent_version || LEGAL_CONSENT_VERSION,
        profile_json: Object.assign({}, existingProf, saved.profile_json || {}, { legal_consents: legalObj })
      }) : Object.assign({}, existingRec, payload);
      saveAuthHint(state.user, state.memberRecord);
      notifyProfileUpdated(existingProf);
      return state.memberRecord;
    } finally {
      state.consentSaving = false;
    }
  }

  function notifyProfileUpdated(prof) {
    try {
      document.dispatchEvent(new CustomEvent("kpr:member-profile-updated", {
        detail: { user: state.user, memberRecord: state.memberRecord, profile: prof }
      }));
    } catch (_) {}
  }

  /* ------------------------------------------------------------------
     HEADER BUTONU
     ------------------------------------------------------------------ */
  function renderHeaderButton() {
    var btn = document.getElementById("kpr-auth-header-btn");
    if (!btn) return;
    var hint = state.user ? null : getAuthHint();
    var isMember = Boolean(state.user || hint);
    if (isMember) {
      var prof = (state.memberRecord && state.memberRecord.profile_json) || {};
      var labelName = state.user
        ? (prof.full_name || state.user.displayName || state.user.email || "Üye")
        : (hint.name || hint.email || "Üye");
      var initials = getInitials(labelName);
      var first = getFirstName(labelName);
      var unread = state.user
        ? Math.max(0, Number(state.unreadInboxCount) || 0)
        : Math.max(0, Number(hint && hint.unread_count) || 0);
      var badgeHtml = unread > 0
        ? '<span class="header-auth-unread" aria-label="' + escHtml(String(unread)) + ' okunmamış mesaj">' + escHtml(unread > 9 ? "9+" : String(unread)) + '</span>'
        : '';
      btn.classList.add("is-member");
      btn.setAttribute("aria-label", unread > 0 ? ("Hesabım (" + first + ", " + unread + " okunmamış mesaj)") : ("Hesabım (" + first + ")"));
      btn.title = unread > 0 ? ("Hesabım • " + unread + " okunmamış mesajınız var") : "Hesabım, Mesaj Kutusu & Destek";
      btn.innerHTML =
        '<span class="header-auth-avatar" aria-hidden="true">' + escHtml(initials) + '</span>' +
        '<span class="header-auth-lbl-full">' + escHtml(first) + '</span>' +
        '<span class="header-auth-lbl-short">Hesap</span>' +
        badgeHtml;
    } else {
      btn.classList.remove("is-member");
      btn.setAttribute("aria-label", "Üye Ol veya Giriş Yap");
      btn.title = "Ücretsiz Üye Ol / Giriş Yap";
      btn.innerHTML =
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>' +
        '<span class="header-auth-lbl-full">Üye Ol / Giriş</span>' +
        '<span class="header-auth-lbl-short">Giriş</span>';
    }
  }

  /* ------------------------------------------------------------------
     MODAL ALTYAPISI
     ------------------------------------------------------------------ */
  function ensureModalRoot() {
    var backdrop = document.getElementById("kpr-member-modal-backdrop");
    if (backdrop) return backdrop;
    backdrop = document.createElement("div");
    backdrop.id = "kpr-member-modal-backdrop";
    backdrop.className = "kpr-modal-backdrop";
    backdrop.setAttribute("role", "dialog");
    backdrop.setAttribute("aria-modal", "true");
    backdrop.innerHTML = '<div class="kpr-modal-dialog" id="kpr-member-modal-dialog"></div>';
    backdrop.addEventListener("click", function (ev) {
      if (ev.target === backdrop && state.activeModal !== "consent_gate") {
        closeModal();
      }
    });
    document.body.appendChild(backdrop);
    return backdrop;
  }

  function openModal(modalType, html, isWide) {
    var backdrop = ensureModalRoot();
    var dialog = document.getElementById("kpr-member-modal-dialog");
    dialog.className = isWide ? "kpr-modal-dialog kpr-modal-wide" : "kpr-modal-dialog";
    dialog.innerHTML = html;
    state.activeModal = modalType;
    backdrop.classList.add("open");
    document.body.style.overflow = "hidden";
  }

  function closeModal() {
    var backdrop = document.getElementById("kpr-member-modal-backdrop");
    if (backdrop) backdrop.classList.remove("open");
    state.activeModal = null;
    document.body.style.overflow = "";
  }

  function setMsg(id, text, type) {
    var el = document.getElementById(id);
    if (!el) return;
    el.className = "kpr-auth-msg " + (type || "err");
    el.textContent = text || "";
    if (!text) {
      el.style.display = "none";
    } else {
      el.style.display = "block";
      if ((type || "err") === "err") {
        try { el.scrollIntoView({ behavior: "smooth", block: "nearest" }); } catch (_) {}
      }
    }
  }

  function legalCheckboxesHtml(prefix, includeOptionalRobot, includeOptionalMarketing) {
    return (
      '<div class="kpr-consent-group">' +
        '<label class="kpr-consent-item required" id="' + prefix + '-terms-wrap">' +
          '<input type="checkbox" id="' + prefix + '-terms-chk">' +
          '<span><span class="kpr-consent-badge req">Zorunlu</span>' +
          '<a href="/kullanim-kosullari/" target="_blank" rel="noopener noreferrer">Üyelik Sözleşmesi ve Kullanım Koşulları</a>&#39;nı okudum, anladım ve kabul ediyorum.</span>' +
        '</label>' +
        '<label class="kpr-consent-item required" id="' + prefix + '-kvkk-wrap">' +
          '<input type="checkbox" id="' + prefix + '-kvkk-chk">' +
          '<span><span class="kpr-consent-badge req">Zorunlu</span>' +
          '6698 sayılı KVKK kapsamındaki <a href="/gizlilik-politikasi/" target="_blank" rel="noopener noreferrer">Gizlilik Politikası ve Aydınlatma Metni</a> ile ' +
          '<a href="/cerez-politikasi/" target="_blank" rel="noopener noreferrer">Çerez Politikası</a>&#39;nı okudum; hesabımın oluşturulması, kimlik doğrulama ve güvenlik için zorunlu verilerin işlenmesini ve zorunlu çerezlerin kullanımını kabul ediyorum.</span>' +
        '</label>' +
        (includeOptionalRobot
          ? '<label class="kpr-consent-item">' +
              '<input type="checkbox" id="' + prefix + '-robot-chk">' +
              '<span><span class="kpr-consent-badge opt">İsteğe Bağlı</span>' +
              'Yakında ücretsiz açılacak Atama Robotu için paylaşacağım öğrenim, KPSS puanı ve belge bilgilerimin kişiye özel kadro analizi amacıyla işlenmesine 6698 sayılı KVKK md. 5/1 uyarınca açık rıza veriyorum.</span>' +
            '</label>'
          : '') +
        (includeOptionalMarketing
          ? '<label class="kpr-consent-item">' +
              '<input type="checkbox" id="' + prefix + '-mkt-chk">' +
              '<span><span class="kpr-consent-badge opt">İsteğe Bağlı</span>' +
              '6563 sayılı ETK kapsamında yeni kamu alımları, merkezi atama duyuruları ve Atama Robotu açılış bilgilendirmelerinin e-posta adresime gönderilmesine onay veriyorum.</span>' +
            '</label>'
          : '') +
      '</div>'
    );
  }

  function validateRequiredConsents(prefix, msgId) {
    var terms = document.getElementById(prefix + "-terms-chk");
    var kvkk = document.getElementById(prefix + "-kvkk-chk");
    var termsWrap = document.getElementById(prefix + "-terms-wrap");
    var kvkkWrap = document.getElementById(prefix + "-kvkk-wrap");
    if (termsWrap) termsWrap.classList.remove("consent-error");
    if (kvkkWrap) kvkkWrap.classList.remove("consent-error");

    if (!terms || !terms.checked) {
      if (termsWrap) termsWrap.classList.add("consent-error");
      if (terms) terms.focus();
      setMsg(msgId, "Devam etmek için Üyelik Sözleşmesi ve Kullanım Koşulları onay kutusunu işaretlemelisiniz.", "err");
      return null;
    }
    if (!kvkk || !kvkk.checked) {
      if (kvkkWrap) kvkkWrap.classList.add("consent-error");
      if (kvkk) kvkk.focus();
      setMsg(msgId, "Devam etmek için KVKK Aydınlatma Metni ve Zorunlu Çerezler onay kutusunu işaretlemelisiniz.", "err");
      return null;
    }
    return {
      terms_accepted: true,
      kvkk_acknowledged: true,
      mandatory_cookies_acknowledged: true,
      robot_profile_explicit_consent: Boolean(document.getElementById(prefix + "-robot-chk") && document.getElementById(prefix + "-robot-chk").checked),
      marketing_email_consent: Boolean(document.getElementById(prefix + "-mkt-chk") && document.getElementById(prefix + "-mkt-chk").checked)
    };
  }

  function googleSvg() {
    return '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">' +
      '<path fill="#4285F4" d="M23.49 12.27c0-.79-.07-1.54-.2-2.27H12v4.51h6.47c-.29 1.48-1.14 2.73-2.4 3.58v3h3.86c2.26-2.09 3.56-5.17 3.56-8.82z"/>' +
      '<path fill="#34A853" d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.86-3c-1.08.72-2.45 1.16-4.07 1.16-3.13 0-5.78-2.11-6.73-4.96H1.29v3.09C3.26 21.3 7.31 24 12 24z"/>' +
      '<path fill="#FBBC05" d="M5.27 14.29c-.25-.72-.38-1.49-.38-2.29s.14-1.57.38-2.29V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.98-3.09z"/>' +
      '<path fill="#EA4335" d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.98 3.09c.95-2.85 3.6-4.96 6.73-4.96z"/>' +
    '</svg>';
  }

  /* ------------------------------------------------------------------
     1. GİRİŞ / ÜCRETSİZ ÜYE OL MODALI
     ------------------------------------------------------------------ */
  function openAuthModal(mode) {
    state.authMode = mode === "signup" ? "signup" : "login";
    var isSignup = state.authMode === "signup";
    var html =
      '<div class="kpr-modal-head">' +
        '<div>' +
          '<div class="kpr-modal-kicker">KAMU PERSONEL REHBERİ ÜYELİK</div>' +
          '<h2 class="kpr-modal-title">' + (isSignup ? "Ücretsiz Üye Ol" : "Hesabına Giriş Yap") + '</h2>' +
        '</div>' +
        '<button type="button" class="kpr-modal-close" id="kpr-m-close" aria-label="Kapat">&times;</button>' +
      '</div>' +
      '<div class="kpr-modal-body">' +
        '<div class="kpr-auth-tabs" role="tablist">' +
          '<button type="button" class="kpr-auth-tab ' + (!isSignup ? "active" : "") + '" id="kpr-tab-login" role="tab" aria-selected="' + (!isSignup) + '">Giriş Yap</button>' +
          '<button type="button" class="kpr-auth-tab ' + (isSignup ? "active" : "") + '" id="kpr-tab-signup" role="tab" aria-selected="' + isSignup + '">Ücretsiz Üye Ol</button>' +
        '</div>' +
        '<div id="kpr-auth-msg" class="kpr-auth-msg" role="alert"></div>' +
        (isSignup
          ? '<p style="margin:0;font-size:0.8rem;color:var(--text-secondary);line-height:1.45;">Üyeliğiniz ücretsizdir. Kayıt sonrası yakında açılacak Atama Robotu için bilgilerinizi isteğe bağlı olarak şimdiden tanımlayabilirsiniz.</p>' +
            legalCheckboxesHtml("kpr-su", true, true)
          : '<p style="margin:0;font-size:0.79rem;color:var(--text-muted);line-height:1.45;">Google ile ilk kez giriş yapıyorsanız bir sonraki adımda zorunlu yasal ve KVKK onayları talep edilir.</p>') +
        '<button type="button" class="kpr-btn-google" id="kpr-google-btn">' +
          googleSvg() +
          '<span>' + (isSignup ? "Google ile Ücretsiz Üye Ol" : "Google ile Giriş Yap") + '</span>' +
        '</button>' +
        '<div class="kpr-divider">veya e-posta ile</div>' +
        '<form id="kpr-auth-form" class="kpr-form-grid">' +
          (isSignup
            ? '<div class="kpr-field"><label for="kpr-auth-name">Ad Soyad</label><input type="text" id="kpr-auth-name" class="kpr-input" autocomplete="name" placeholder="Örn: Zeynep Kaya" maxlength="80" required></div>'
            : '') +
          '<div class="kpr-field"><label for="kpr-auth-email">E-posta Adresi</label><input type="email" id="kpr-auth-email" class="kpr-input" autocomplete="email" placeholder="ornek@eposta.com" required></div>' +
          '<div class="kpr-field"><label for="kpr-auth-pass">Şifre (En az 6 karakter)</label><input type="password" id="kpr-auth-pass" class="kpr-input" autocomplete="' + (isSignup ? "new-password" : "current-password") + '" minlength="6" placeholder="••••••••" required></div>' +
          '<button type="submit" class="kpr-btn-primary kpr-btn-block" id="kpr-auth-submit">' + (isSignup ? "Ücretsiz Hesap Oluştur" : "Giriş Yap") + '</button>' +
        '</form>' +
        '<div class="kpr-auth-sublinks">' +
          '<button type="button" class="kpr-text-btn" id="kpr-reset-btn">Şifremi Unuttum</button>' +
          '<button type="button" class="kpr-text-btn" id="kpr-switch-link">' + (isSignup ? "Zaten üyeyim, giriş yap" : "Hesabım yok, üye ol") + '</button>' +
        '</div>' +
      '</div>';

    openModal("auth", html, false);

    document.getElementById("kpr-m-close").addEventListener("click", closeModal);
    document.getElementById("kpr-tab-login").addEventListener("click", function () { openAuthModal("login"); });
    document.getElementById("kpr-tab-signup").addEventListener("click", function () { openAuthModal("signup"); });
    document.getElementById("kpr-switch-link").addEventListener("click", function () { openAuthModal(isSignup ? "login" : "signup"); });

    document.getElementById("kpr-google-btn").addEventListener("click", async function () {
      var btn = this;
      if (state.authMode === "signup") {
        var consents = validateRequiredConsents("kpr-su", "kpr-auth-msg");
        if (!consents) return;
        setPendingConsentDraft(consents);
      } else {
        setPendingConsentDraft(null);
      }
      btn.disabled = true;
      setMsg("kpr-auth-msg", "Google bağlantısı başlatılıyor...", "info");
      try {
        var fb = await ensureFirebaseLoaded();
        try { sessionStorage.setItem(REDIRECT_FLAG_KEY, "1"); } catch (_) {}
        await fb.signInWithGoogle();
        try { sessionStorage.removeItem(REDIRECT_FLAG_KEY); } catch (_) {}
      } catch (e) {
        try { sessionStorage.removeItem(REDIRECT_FLAG_KEY); } catch (_) {}
        var txt = (root.KPRFirebase && root.KPRFirebase.translateFirebaseError)
          ? root.KPRFirebase.translateFirebaseError(e)
          : (e && e.message) || "Google girişi tamamlanamadı.";
        setMsg("kpr-auth-msg", txt, "err");
        btn.disabled = false;
      }
    });

    document.getElementById("kpr-reset-btn").addEventListener("click", async function () {
      var email = (document.getElementById("kpr-auth-email").value || "").trim();
      if (!email) {
        setMsg("kpr-auth-msg", "Şifre sıfırlama bağlantısı için önce e-posta adresinizi yazın.", "err");
        document.getElementById("kpr-auth-email").focus();
        return;
      }
      try {
        var fb = await ensureFirebaseLoaded();
        await fb.sendPasswordReset(email);
        setMsg("kpr-auth-msg", "Şifre sıfırlama bağlantısı e-posta adresinize gönderildi.", "ok");
      } catch (e) {
        var txt = (root.KPRFirebase && root.KPRFirebase.translateFirebaseError)
          ? root.KPRFirebase.translateFirebaseError(e)
          : "Sıfırlama e-postası gönderilemedi.";
        setMsg("kpr-auth-msg", txt, "err");
      }
    });

    document.getElementById("kpr-auth-form").addEventListener("submit", async function (ev) {
      ev.preventDefault();
      var submitBtn = document.getElementById("kpr-auth-submit");
      var email = (document.getElementById("kpr-auth-email").value || "").trim();
      var pass = document.getElementById("kpr-auth-pass").value || "";
      if (state.authMode === "signup") {
        var consents = validateRequiredConsents("kpr-su", "kpr-auth-msg");
        if (!consents) return;
        var fullName = (document.getElementById("kpr-auth-name").value || "").trim();
        consents.full_name = fullName;
        setPendingConsentDraft(consents);
        submitBtn.disabled = true;
        setMsg("kpr-auth-msg", "Hesabınız oluşturuluyor...", "info");
        try {
          var fb = await ensureFirebaseLoaded();
          await fb.signUpWithEmail(email, pass, fullName);
          showToast("Hesabınız başarıyla oluşturuldu ✓");
        } catch (e) {
          setPendingConsentDraft(null);
          var txt = (root.KPRFirebase && root.KPRFirebase.translateFirebaseError)
            ? root.KPRFirebase.translateFirebaseError(e)
            : (e && e.message) || "Kayıt tamamlanamadı.";
          setMsg("kpr-auth-msg", txt, "err");
          submitBtn.disabled = false;
        }
      } else {
        submitBtn.disabled = true;
        setMsg("kpr-auth-msg", "Giriş yapılıyor...", "info");
        try {
          var fb2 = await ensureFirebaseLoaded();
          await fb2.signInWithEmail(email, pass);
          showToast("Hoş geldiniz ✓");
        } catch (e) {
          var txt2 = (root.KPRFirebase && root.KPRFirebase.translateFirebaseError)
            ? root.KPRFirebase.translateFirebaseError(e)
            : (e && e.message) || "Giriş yapılamadı.";
          setMsg("kpr-auth-msg", txt2, "err");
          submitBtn.disabled = false;
        }
      }
    });
  }

  /* ------------------------------------------------------------------
     2. İLK KEZ GOOGLE İLE GELENLER İÇİN ZORUNLU YASAL ONAY KAPISI
     ------------------------------------------------------------------ */
  function openMandatoryConsentGateModal() {
    var html =
      '<div class="kpr-modal-head">' +
        '<div>' +
          '<div class="kpr-modal-kicker">ZORUNLU YASAL ONAYLAR</div>' +
          '<h2 class="kpr-modal-title">Üyeliğinizi Tamamlamak İçin Onaylar</h2>' +
        '</div>' +
      '</div>' +
      '<div class="kpr-modal-body">' +
        '<p style="margin:0;font-size:0.84rem;color:var(--text-secondary);line-height:1.5;">' +
          '<strong>' + escHtml((state.user && state.user.email) || "Hesabınız") + '</strong> ile ilk kez giriş yapıyorsunuz. ' +
          '6698 sayılı KVKK ve platform güvenliği kapsamında aşağıdaki zorunlu metinleri onaylamanız gerekmektedir.' +
        '</p>' +
        '<div id="kpr-gate-msg" class="kpr-auth-msg" role="alert"></div>' +
        legalCheckboxesHtml("kpr-gt", true, true) +
      '</div>' +
      '<div class="kpr-modal-foot">' +
        '<button type="button" class="kpr-btn-secondary" id="kpr-gate-cancel">Vazgeç ve Çıkış Yap</button>' +
        '<button type="button" class="kpr-btn-primary" id="kpr-gate-accept">Onayla ve Üyeliği Tamamla</button>' +
      '</div>';
    openModal("consent_gate", html, false);

    document.getElementById("kpr-gate-cancel").addEventListener("click", async function () {
      try { if (root.KPRFirebase) await root.KPRFirebase.signOut(); } catch (_) {}
      setPendingConsentDraft(null);
      saveAuthHint(null, null);
      closeModal();
      renderHeaderButton();
      showToast("Onay verilmediği için oturum kapatıldı.");
    });

    document.getElementById("kpr-gate-accept").addEventListener("click", async function () {
      var consents = validateRequiredConsents("kpr-gt", "kpr-gate-msg");
      if (!consents) return;
      var btn = this;
      btn.disabled = true;
      try {
        await persistLegalConsentRecord(consents);
        showToast("Üyelik ve yasal onaylarınız kaydedildi ✓");
        openPostSignupWelcomeModal();
      } catch (e) {
        setMsg("kpr-gate-msg", "Onay kaydedilemedi: " + ((e && e.message) || "Ağ hatası"), "err");
        btn.disabled = false;
      }
    });
  }

  /* ------------------------------------------------------------------
     3. KAYIT SONRASI OPSİYONEL ATAMA ROBOTU ÖN PROFİL DAVETİ
     ------------------------------------------------------------------ */
  function openPostSignupWelcomeModal() {
    var rec = state.memberRecord || {};
    var prof = rec.profile_json || {};
    var firstName = getFirstName(prof.full_name || (state.user && state.user.displayName) || "");
    var html =
      '<div class="kpr-modal-head">' +
        '<div>' +
          '<div class="kpr-modal-kicker">HOŞ GELDİNİZ • ÖN HAZIRLIK</div>' +
          '<h2 class="kpr-modal-title">Üyeliğiniz Hazır, ' + escHtml(firstName) + '!</h2>' +
        '</div>' +
        '<button type="button" class="kpr-modal-close" id="kpr-wl-close" aria-label="Kapat">&times;</button>' +
      '</div>' +
      '<div class="kpr-modal-body">' +
        '<div class="kpr-welcome-hero">' +
          '<span class="kpr-welcome-badge">YAKINDA ÜCRETSİZ</span>' +
          '<h3>Yakında açılacak ücretsiz Atama Robotu için bilgilerini şimdiden girmek ister misin?</h3>' +
          '<p>ÖSYM nitelik kodları ve resmî PDF kılavuzlara göre sana uygun kamu ilanlarını tarayacak Akıllı Atama Robotumuz hazırlanıyor. Bilgilerini şimdi girersen açıldığında hiçbir şey beklemeden kişisel eşleşmelerini görebilirsin.</p>' +
        '</div>' +
        '<ul class="kpr-welcome-benefits">' +
          '<li><span class="kpr-welcome-check">✓</span><span><strong>Tamamen İsteğe Bağlı:</strong> Dilersen bu adımı şimdi geçebilir, sadece ilan ve haberleri takip edebilirsin.</span></li>' +
          '<li><span class="kpr-welcome-check">✓</span><span><strong>392 Resmî ÖSYM Kodu:</strong> Bölümün, KPSS puanın ve sertifikalarınla otomatik eşleşme hazırlığı yapılır.</span></li>' +
          '<li><span class="kpr-welcome-check">✓</span><span><strong>Güvenli &amp; KVKK Uyumlu:</strong> İstediğin zaman <em>Hesabım</em> menüsünden güncelleyebilir veya tek tıkla silebilirsin.</span></li>' +
        '</ul>' +
        '<div class="kpr-choice-stack">' +
          '<button type="button" class="kpr-btn-primary kpr-btn-block" id="kpr-wl-yes">Evet, Bilgilerimi Şimdi Gireyim (Ücretsiz)</button>' +
          '<button type="button" class="kpr-btn-secondary kpr-btn-block" id="kpr-wl-skip">Şimdilik Geç, Sadece Siteyi Gezeceğim</button>' +
        '</div>' +
      '</div>';
    openModal("welcome", html, false);

    async function skipNow() {
      try {
        await updateMemberProfileFields({
          robot_pre_profile_prompted: true,
          robot_pre_profile_skipped: true
        });
      } catch (_) {}
      closeModal();
      showToast("Harika! Dilediğiniz zaman sağ üstteki Hesabım menüsünden bilgilerinizi girebilirsiniz.");
    }

    document.getElementById("kpr-wl-yes").addEventListener("click", function () { openQuickRobotProfileModal(); });
    document.getElementById("kpr-wl-skip").addEventListener("click", skipNow);
    document.getElementById("kpr-wl-close").addEventListener("click", skipNow);
  }

  /* ------------------------------------------------------------------
     4. HIZLI ATAMA ROBOTU ÖN PROFİL FORMU (LAZY 340+ ÖSYM AUTOCOMPLETE)
     ------------------------------------------------------------------ */
  async function loadOsymCodesLazy() {
    if (Array.isArray(state.osymCodes)) return state.osymCodes;
    if (state.osymLoading) return [];
    state.osymLoading = true;
    try {
      var res = await fetch("/data/osym_codes.json", { cache: "force-cache" });
      if (res.ok) {
        var json = await res.json();
        state.osymCodes = Array.isArray(json.codes) ? json.codes : [];
      } else {
        state.osymCodes = [];
      }
    } catch (_) {
      state.osymCodes = [];
    } finally {
      state.osymLoading = false;
    }
    return state.osymCodes;
  }

  async function updateMemberProfileFields(patch) {
    var existingRec = state.memberRecord || {};
    var existingProf = (existingRec.profile_json && typeof existingRec.profile_json === "object")
      ? Object.assign({}, getLocalRobotProfile(), existingRec.profile_json)
      : Object.assign({}, getLocalRobotProfile());
    var merged = Object.assign({}, existingProf, patch);
    saveLocalRobotProfile(merged);

    if (state.user && root.KPRFirebase) {
      var payload = {
        email: state.user.email || "",
        full_name: merged.full_name || state.user.displayName || "",
        education_level: merged.education_level || "lisans",
        graduation_status: merged.graduation_status || "mezun",
        department_text: merged.department_text || "",
        dept_osym_codes: merged.dept_osym_codes || [],
        kpss_scores: merged.kpss_scores || {},
        kpss_exam_date: merged.kpss_exam_date || "",
        yds_score: merged.yds_score !== undefined ? merged.yds_score : null,
        cert_osym_codes: merged.cert_osym_codes || [],
        preferred_cities: merged.preferred_cities || ["Türkiye Geneli"],
        birth_year: merged.birth_year || null,
        onboarding_completed: Boolean(merged.onboarding_completed),
        consent_accepted: true,
        consent_accepted_at: (merged.legal_consents && merged.legal_consents.accepted_at) || existingRec.consent_accepted_at || new Date().toISOString(),
        consent_version: LEGAL_CONSENT_VERSION,
        profile_json: merged
      };
      var saved = await root.KPRFirebase.upsertMemberRecord(state.user, payload);
      state.memberRecord = saved ? Object.assign({}, saved, {
        consent_accepted_at: saved.consent_accepted_at || payload.consent_accepted_at
      }) : Object.assign({}, existingRec, payload);
      saveAuthHint(state.user, state.memberRecord);
    }
    notifyProfileUpdated(merged);
    renderHeaderButton();
    return merged;
  }

  function openQuickRobotProfileModal() {
    var rec = state.memberRecord || {};
    var prof = Object.assign({}, getLocalRobotProfile(), rec.profile_json || {});
    state.eduLevel = prof.education_level || "lisans";
    state.gradStatus = prof.graduation_status || "mezun";
    state.hasPriorOnlisans = Boolean(prof.has_prior_onlisans);
    state.kpssMode = prof.kpss_mode === "kpss_siz" ? "kpss_siz" : "scored";
    state.selectedCerts = new Set(Array.isArray(prof.cert_osym_codes) ? prof.cert_osym_codes : []);
    var hasRobotExplicit = Boolean(prof.legal_consents && prof.legal_consents.robot_profile_explicit_consent);
    var effEduInit = resolveEffectiveEduForKpss(state.eduLevel, state.gradStatus, state.hasPriorOnlisans);
    var scoreKey = effEduInit === "lisans" ? "P3" : (effEduInit === "onlisans" ? "P93" : "P94");
    var existingScore = (prof.kpss_scores && prof.kpss_scores[scoreKey] !== null && prof.kpss_scores[scoreKey] !== undefined)
      ? prof.kpss_scores[scoreKey]
      : "";

    var certChipsHtml = QUICK_CERTS.map(function (c) {
      var sel = state.selectedCerts.has(c.code) ? " selected" : "";
      return '<button type="button" class="kpr-chip' + sel + '" data-qcert="' + c.code + '">' + escHtml(c.label) + '</button>';
    }).join("");

    var html =
      '<div class="kpr-modal-head">' +
        '<div>' +
          '<div class="kpr-modal-kicker">ÜCRETSİZ ATAMA ROBOTU ÖN PROFİLİ</div>' +
          '<h2 class="kpr-modal-title">Kariyer Bilgilerinizi Kaydedin</h2>' +
        '</div>' +
        '<button type="button" class="kpr-modal-close" id="kpr-qp-close" aria-label="Kapat">&times;</button>' +
      '</div>' +
      '<form id="kpr-qp-form" style="display:flex;flex-direction:column;flex:1;min-height:0;">' +
        '<div class="kpr-modal-body">' +
          '<div id="kpr-qp-msg" class="kpr-auth-msg" role="alert"></div>' +
          '<div class="kpr-form-grid cols-2">' +
            '<div class="kpr-field">' +
              '<label for="kpr-qp-edu">Öğrenim Düzeyi</label>' +
              '<select id="kpr-qp-edu" class="kpr-select">' +
                '<option value="ilkogretim"' + (state.eduLevel === "ilkogretim" ? " selected" : "") + '>İlköğretim / Ortaokul</option>' +
                '<option value="ortaogretim"' + (state.eduLevel === "ortaogretim" ? " selected" : "") + '>Ortaöğretim (Lise)</option>' +
                '<option value="onlisans"' + (state.eduLevel === "onlisans" ? " selected" : "") + '>Ön Lisans (MYO)</option>' +
                '<option value="lisans"' + (state.eduLevel === "lisans" ? " selected" : "") + '>Lisans (4+ Yıl)</option>' +
              '</select>' +
            '</div>' +
            '<div class="kpr-field">' +
              '<label for="kpr-qp-grad">Mezuniyet Durumu</label>' +
              '<select id="kpr-qp-grad" class="kpr-select">' +
                '<option value="mezun"' + (state.gradStatus === "mezun" ? " selected" : "") + '>Mezunum</option>' +
                '<option value="ogrenci"' + (state.gradStatus === "ogrenci" ? " selected" : "") + '>Öğrenciyim (Devam Ediyor)</option>' +
              '</select>' +
            '</div>' +
          '</div>' +
          '<label class="kpr-consent-item" id="kpr-qp-prior-wrap" style="display:none;">' +
            '<input type="checkbox" id="kpr-qp-prior"' + (state.hasPriorOnlisans ? " checked" : "") + '>' +
            '<span>Daha önce bitirdiğim <strong>Ön Lisans (MYO)</strong> diplomam var (P93 ile başvurabilirim; işaretli değilse Lise P94 esas alınır).</span>' +
          '</label>' +
          '<div class="kpr-dept-hint" id="kpr-qp-edu-note" style="display:none;"></div>' +
          '<div class="kpr-field" id="kpr-qp-dept-wrap">' +
            '<label for="kpr-qp-dept">Mezun Olunan / Okunan Bölüm (ÖSYM Kodu Ara)</label>' +
            '<input type="text" id="kpr-qp-dept" class="kpr-input" autocomplete="off" value="' + escHtml(prof.department_text || "") + '" placeholder="Örn: İşletme, Hemşirelik, Adalet, 3179...">' +
            '<div class="kpr-ac-list" id="kpr-qp-ac"></div>' +
            '<div class="kpr-dept-hint" id="kpr-qp-dept-hint">Yazmaya başladığınızda resmî ÖSYM nitelik kodlarından öneri getirilir.</div>' +
          '</div>' +
          '<div class="kpr-field" id="kpr-qp-kpss-mode-wrap">' +
            '<label>KPSS Puan Durumu</label>' +
            '<div class="kpr-chip-row">' +
              '<button type="button" class="kpr-chip' + (state.kpssMode === "scored" ? " selected" : "") + '" data-kmode="scored">KPSS Puanım Var</button>' +
              '<button type="button" class="kpr-chip' + (state.kpssMode === "kpss_siz" ? " selected" : "") + '" data-kmode="kpss_siz">KPSS Puanım Yok (KPSS&#39;siz / Kura)</button>' +
            '</div>' +
          '</div>' +
          '<div class="kpr-form-grid cols-2" id="kpr-qp-scores-wrap">' +
            '<div class="kpr-field">' +
              '<label for="kpr-qp-score" id="kpr-qp-score-lbl">KPSS ' + escHtml(scoreKey) + ' Puanı</label>' +
              '<input type="number" step="0.01" min="40" max="100" id="kpr-qp-score" class="kpr-input" value="' + escHtml(existingScore) + '" placeholder="Örn: 82.40">' +
            '</div>' +
            '<div class="kpr-field">' +
              '<label for="kpr-qp-kdate">KPSS Sınav Yılı</label>' +
              '<select id="kpr-qp-kdate" class="kpr-select">' + buildKpssYearOptionsHtml(effEduInit, prof.kpss_exam_date || prof.kpss_exam_year || "") + '</select>' +
              '<div class="kpr-kpss-year-hint" id="kpr-qp-kdate-hint"></div>' +
            '</div>' +
          '</div>' +
          '<div class="kpr-form-grid cols-2">' +
            '<div class="kpr-field">' +
              '<label for="kpr-qp-birth">Doğum Yılı (Yaş Şartı İçin)</label>' +
              '<input type="number" min="1960" max="2009" id="kpr-qp-birth" class="kpr-input" value="' + escHtml(prof.birth_year || "") + '" placeholder="Örn: 1998">' +
            '</div>' +
            '<div class="kpr-field">' +
              '<label for="kpr-qp-cities">Tercih Edilen Şehirler</label>' +
              '<input type="text" id="kpr-qp-cities" class="kpr-input" value="' + escHtml((prof.preferred_cities || ["Türkiye Geneli"]).join(", ")) + '" placeholder="Türkiye Geneli veya Ankara, İzmir">' +
            '</div>' +
          '</div>' +
          '<div class="kpr-field">' +
            '<label>Mevcut Belgeler / Sertifikalar (İsteğe Bağlı)</label>' +
            '<div class="kpr-chip-row" id="kpr-qp-certs">' + certChipsHtml + '</div>' +
          '</div>' +
          (!hasRobotExplicit
            ? '<label class="kpr-consent-item required" id="kpr-qp-consent-wrap">' +
                '<input type="checkbox" id="kpr-qp-consent-chk">' +
                '<span><span class="kpr-consent-badge req">Açık Rıza</span>' +
                'Paylaştığım öğrenim, KPSS puanı ve belge bilgilerimin yakında açılacak Atama Robotu kapsamında yalnızca bana özel kadro eşleştirmesi yapılması amacıyla işlenmesine 6698 sayılı KVKK md. 5/1 uyarınca açık rıza veriyorum.</span>' +
              '</label>'
            : '') +
        '</div>' +
        '<div class="kpr-modal-foot">' +
          '<button type="button" class="kpr-btn-secondary" id="kpr-qp-later">Şimdilik Geç</button>' +
          '<button type="submit" class="kpr-btn-primary" id="kpr-qp-save">Bilgilerimi Kaydet</button>' +
        '</div>' +
      '</form>';

    openModal("quick_profile", html, true);
    loadOsymCodesLazy();

    var selectedDeptCode = null;
    if (Array.isArray(prof.dept_osym_codes)) {
      var nonGen = prof.dept_osym_codes.find(function (c) { return c !== "2001" && c !== "3001" && c !== "4001"; });
      if (nonGen) selectedDeptCode = nonGen;
    }

    function updateKpssYearHint(effEdu) {
      var kSel = document.getElementById("kpr-qp-kdate");
      var hintEl = document.getElementById("kpr-qp-kdate-hint");
      if (!kSel || !hintEl) return;
      var meta = getKpssCycleMeta(effEdu, kSel.value);
      if (!meta) {
        hintEl.className = "kpr-kpss-year-hint";
        hintEl.textContent = (effEdu === "onlisans" || effEdu === "ortaogretim")
          ? "Bu düzeyde KPSS 2 yılda bir (yalnızca çift yıllarda) yapılır."
          : "Sınav yılı seçtiğinizde resmî ÖSYM tarihi otomatik tanımlanır.";
        return;
      }
      var cls = meta.status === "valid" ? "hint-valid" : (meta.status === "a_only" ? "hint-warn" : "hint-expired");
      hintEl.className = "kpr-kpss-year-hint " + cls;
      hintEl.textContent = meta.note;
    }

    function syncEduVisibility() {
      var edu = document.getElementById("kpr-qp-edu").value;
      var grad = document.getElementById("kpr-qp-grad").value;
      var priorChk = document.getElementById("kpr-qp-prior");
      var hasPrior = Boolean(priorChk && priorChk.checked);
      state.eduLevel = edu;
      state.gradStatus = grad;
      state.hasPriorOnlisans = hasPrior;

      var priorWrap = document.getElementById("kpr-qp-prior-wrap");
      if (priorWrap) priorWrap.style.display = (edu === "lisans" && grad === "ogrenci") ? "flex" : "none";

      var effEdu = resolveEffectiveEduForKpss(edu, grad, hasPrior);
      var eduNote = document.getElementById("kpr-qp-edu-note");
      if (eduNote) {
        if (edu === "lisans" && grad === "ogrenci") {
          eduNote.style.display = "block";
          eduNote.textContent = hasPrior
            ? "Lisans öğrencisi olduğunuz ve Ön Lisans diplomanız bulunduğu için KPSS P93 (çift yıllar) esas alınır."
            : "Lisans öğrencisi olduğunuz için mezuniyet öncesinde KPSS P94 (Ortaöğretim / çift yıllar) esas alınır.";
        } else if (edu === "onlisans" && grad === "ogrenci") {
          eduNote.style.display = "block";
          eduNote.textContent = "Ön Lisans öğrencisi olduğunuz için mezuniyet öncesinde KPSS P94 (Ortaöğretim / çift yıllar) esas alınır.";
        } else {
          eduNote.style.display = "none";
          eduNote.textContent = "";
        }
      }

      var sKey = effEdu === "lisans" ? "P3" : (effEdu === "onlisans" ? "P93" : "P94");
      document.getElementById("kpr-qp-score-lbl").textContent = "KPSS " + sKey + " Puanı";
      var kSel = document.getElementById("kpr-qp-kdate");
      if (kSel) {
        var curVal = kSel.value || prof.kpss_exam_date || prof.kpss_exam_year || "";
        kSel.innerHTML = buildKpssYearOptionsHtml(effEdu, curVal);
        updateKpssYearHint(effEdu);
      }

      var isElem = edu === "ilkogretim";
      document.getElementById("kpr-qp-dept-wrap").style.display = isElem ? "none" : "flex";
      document.getElementById("kpr-qp-kpss-mode-wrap").style.display = isElem ? "none" : "flex";
      document.getElementById("kpr-qp-scores-wrap").style.display = (isElem || state.kpssMode === "kpss_siz") ? "none" : "grid";
    }
    syncEduVisibility();

    document.getElementById("kpr-qp-edu").addEventListener("change", syncEduVisibility);
    document.getElementById("kpr-qp-grad").addEventListener("change", syncEduVisibility);
    var priorEl = document.getElementById("kpr-qp-prior");
    if (priorEl) priorEl.addEventListener("change", syncEduVisibility);
    document.getElementById("kpr-qp-kdate").addEventListener("change", function () {
      updateKpssYearHint(resolveEffectiveEduForKpss(state.eduLevel, state.gradStatus, state.hasPriorOnlisans));
    });
    document.getElementById("kpr-qp-score").addEventListener("input", function () {
      var raw = String(this.value || "").replace(",", ".").trim();
      var num = raw ? parseFloat(raw) : null;
      var kSel = document.getElementById("kpr-qp-kdate");
      if (num !== null && Number.isFinite(num) && num >= 40 && num <= 100 && kSel && !kSel.value) {
        var effEdu = resolveEffectiveEduForKpss(state.eduLevel, state.gradStatus, state.hasPriorOnlisans);
        var defDate = resolveKpssDateForEduYear(effEdu, "2026");
        if (defDate) {
          kSel.value = defDate;
          updateKpssYearHint(effEdu);
        }
      }
    });
    document.getElementById("kpr-qp-close").addEventListener("click", closeModal);
    document.getElementById("kpr-qp-later").addEventListener("click", async function () {
      try {
        await updateMemberProfileFields({ robot_pre_profile_prompted: true, robot_pre_profile_skipped: true });
      } catch (_) {}
      closeModal();
      showToast("Bilgilerinizi istediğiniz zaman Hesabım menüsünden tamamlayabilirsiniz.");
    });

    document.querySelectorAll("[data-kmode]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.kpssMode = btn.getAttribute("data-kmode");
        document.querySelectorAll("[data-kmode]").forEach(function (b) { b.classList.toggle("selected", b === btn); });
        syncEduVisibility();
      });
    });

    document.querySelectorAll("[data-qcert]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var code = btn.getAttribute("data-qcert");
        if (state.selectedCerts.has(code)) state.selectedCerts.delete(code);
        else state.selectedCerts.add(code);
        btn.classList.toggle("selected", state.selectedCerts.has(code));
      });
    });

    var deptInp = document.getElementById("kpr-qp-dept");
    var acList = document.getElementById("kpr-qp-ac");
    var deptHint = document.getElementById("kpr-qp-dept-hint");

    deptInp.addEventListener("input", async function () {
      selectedDeptCode = null;
      var q = foldTr(deptInp.value);
      if (q.length < 2) {
        acList.classList.remove("open");
        acList.innerHTML = "";
        return;
      }
      var codes = await loadOsymCodesLazy();
      var edu = document.getElementById("kpr-qp-edu").value;
      var matches = codes.filter(function (item) {
        if (item.category !== "mezuniyet") return false;
        var hay = foldTr(item.code + " " + item.title + " " + (item.keywords || []).join(" "));
        return hay.indexOf(q) !== -1;
      }).sort(function (a, b) {
        var aSame = a.education_level === edu ? 0 : 1;
        var bSame = b.education_level === edu ? 0 : 1;
        return aSame - bSame;
      }).slice(0, 10);

      if (!matches.length) {
        acList.classList.remove("open");
        acList.innerHTML = "";
        return;
      }
      acList.innerHTML = matches.map(function (m) {
        return '<button type="button" class="kpr-ac-item" data-ac-code="' + escHtml(m.code) + '" data-ac-edu="' + escHtml(m.education_level) + '" data-ac-title="' + escHtml(m.title) + '">' +
          '<span>' + escHtml(m.title.replace(/ (önlisans|lisans|programından|mezunu|olmak).*/i, "")) + '</span>' +
          '<span class="kpr-ac-code">' + escHtml(m.code) + '</span>' +
        '</button>';
      }).join("");
      acList.classList.add("open");
    });

    acList.addEventListener("click", function (ev) {
      var item = ev.target.closest("[data-ac-code]");
      if (!item) return;
      selectedDeptCode = item.getAttribute("data-ac-code");
      var cleanTitle = item.querySelector("span").textContent.trim();
      deptInp.value = cleanTitle;
      var acEdu = item.getAttribute("data-ac-edu");
      if (acEdu && ["ortaogretim", "onlisans", "lisans"].indexOf(acEdu) !== -1) {
        document.getElementById("kpr-qp-edu").value = acEdu;
        syncEduVisibility();
      }
      deptHint.textContent = "Seçilen ÖSYM Nitelik Kodu: " + selectedDeptCode;
      acList.classList.remove("open");
    });

    deptInp.addEventListener("blur", function () {
      setTimeout(function () { acList.classList.remove("open"); }, 180);
    });

    document.getElementById("kpr-qp-form").addEventListener("submit", async function (ev) {
      ev.preventDefault();
      var consentChk = document.getElementById("kpr-qp-consent-chk");
      if (consentChk && !consentChk.checked) {
        document.getElementById("kpr-qp-consent-wrap").classList.add("consent-error");
        consentChk.focus();
        setMsg("kpr-qp-msg", "Bilgilerinizi kaydetmek için Atama Robotu KVKK Açık Rıza kutusunu işaretleyin.", "err");
        return;
      }
      var edu = document.getElementById("kpr-qp-edu").value;
      var grad = document.getElementById("kpr-qp-grad").value;
      var hasPrior = Boolean(document.getElementById("kpr-qp-prior") && document.getElementById("kpr-qp-prior").checked);
      var effEdu = resolveEffectiveEduForKpss(edu, grad, hasPrior);
      var deptText = (deptInp.value || "").trim();
      var genCode = edu === "lisans" ? "4001" : (edu === "onlisans" ? "3001" : (edu === "ortaogretim" ? "2001" : null));
      var deptCodes = [];
      if (genCode) deptCodes.push(genCode);
      if (!selectedDeptCode && deptText) {
        var codesList = await loadOsymCodesLazy();
        var normQ = foldTr(deptText);
        if (normQ.length >= 2) {
          var autoMatch = codesList.filter(function (item) {
            if (item.category !== "mezuniyet") return false;
            if (item.code === "2001" || item.code === "3001" || item.code === "4001") return false;
            var hay = foldTr(item.code + " " + item.title + " " + (item.keywords || []).join(" "));
            return hay.indexOf(normQ) !== -1;
          }).sort(function (a, b) {
            return (a.education_level === edu ? 0 : 1) - (b.education_level === edu ? 0 : 1);
          })[0];
          if (autoMatch) selectedDeptCode = autoMatch.code;
        }
      }
      if (selectedDeptCode && deptCodes.indexOf(selectedDeptCode) === -1) deptCodes.push(selectedDeptCode);

      var sKey = effEdu === "lisans" ? "P3" : (effEdu === "onlisans" ? "P93" : "P94");
      var kpssScores = Object.assign({ P3: null, P93: null, P94: null }, prof.kpss_scores || {});
      if (edu !== "ilkogretim" && state.kpssMode === "scored") {
        var rawSc = String(document.getElementById("kpr-qp-score").value || "").replace(",", ".").trim();
        if (rawSc) {
          var numSc = parseFloat(rawSc);
          if (!Number.isFinite(numSc) || numSc < 40 || numSc > 100) {
            document.getElementById("kpr-qp-score").focus();
            setMsg("kpr-qp-msg", "KPSS puanı 40 ile 100 arasında olmalıdır.", "err");
            return;
          }
          kpssScores[sKey] = Math.round(numSc * 100) / 100;
        }
      }
      var kdateRaw = (document.getElementById("kpr-qp-kdate").value || "").trim();
      var kdate = state.kpssMode === "scored" ? resolveKpssDateForEduYear(effEdu, kdateRaw) : "";
      var kYearStr = extractYearFromIso(kdate);
      var byRaw = parseInt(document.getElementById("kpr-qp-birth").value || "", 10);
      var citiesRaw = (document.getElementById("kpr-qp-cities").value || "").split(",").map(function (x) { return x.trim(); }).filter(Boolean);
      var cities = citiesRaw.length ? citiesRaw : ["Türkiye Geneli"];

      var legalConsents = Object.assign({}, prof.legal_consents || {
        version: LEGAL_CONSENT_VERSION,
        accepted_at: new Date().toISOString(),
        terms_accepted: true,
        kvkk_acknowledged: true,
        mandatory_cookies_acknowledged: true,
        marketing_email_consent: false
      });
      if (consentChk && consentChk.checked) {
        legalConsents.robot_profile_explicit_consent = true;
        legalConsents.robot_consent_at = new Date().toISOString();
      }

      var patch = {
        education_level: edu,
        education_level_confirmed: true,
        graduation_status: grad,
        has_prior_onlisans: hasPrior,
        department_text: deptText,
        dept_osym_codes: deptCodes,
        kpss_mode: edu === "ilkogretim" ? "kpss_siz" : state.kpssMode,
        kpss_scores: kpssScores,
        kpss_exam_date: kdate,
        kpss_exam_year: kYearStr ? parseInt(kYearStr, 10) : null,
        birth_year: (Number.isFinite(byRaw) && byRaw >= 1960 && byRaw <= 2009) ? byRaw : null,
        preferred_cities: cities,
        cert_osym_codes: Array.from(state.selectedCerts),
        legal_consents: legalConsents,
        robot_pre_profile_prompted: true,
        robot_pre_profile_skipped: false,
        robot_pre_profile_completed: true
      };
      var missingAfter = getMissingRobotProfileFields(patch);
      patch.onboarding_completed = missingAfter.length === 0;

      var saveBtn = document.getElementById("kpr-qp-save");
      saveBtn.disabled = true;
      try {
        await updateMemberProfileFields(patch);
        closeModal();
        if (missingAfter.length === 0) {
          showToast("Atama Robotu ön profiliniz eksiksiz kaydedildi ✓");
        } else {
          showToast("Ön profiliniz kaydedildi! Eksik bilgileri robot açıldığında tamamlayabilirsiniz.");
        }
      } catch (e) {
        setMsg("kpr-qp-msg", "Profil kaydedilemedi: " + ((e && e.message) || "Ağ hatası"), "err");
        saveBtn.disabled = false;
      }
    });
  }

  /* ------------------------------------------------------------------
     5. HESABIM PANELİ: PROFİL + MESAJ KUTUSU + DESTEK / BİLDİR
     ------------------------------------------------------------------ */
  var INBOX_CATEGORY_META = {
    destek: { label: "Canlı Destek", cls: "" },
    istek: { label: "İstek / Öneri", cls: "" },
    sikayet: { label: "Şikayet", cls: "cat-uyari" },
    ilan_hatasi: { label: "İlan / PDF Hatası", cls: "" },
    kvkk: { label: "KVKK / Hesap", cls: "cat-duyuru" },
    patron_mesaj: { label: "Yönetim Mesajı", cls: "cat-mesaj" },
    patron_duyuru: { label: "Yönetim Duyurusu", cls: "cat-duyuru" },
    patron_uyari: { label: "Resmî Uyarı", cls: "cat-uyari" }
  };

  var INBOX_STATUS_META = {
    open: { label: "Açık", cls: "st-open" },
    in_progress: { label: "İnceleniyor", cls: "st-in_progress" },
    answered: { label: "Yanıtlandı", cls: "st-answered" },
    closed: { label: "Kapalı", cls: "st-closed" }
  };

  function getInboxCategoryMeta(cat) {
    return INBOX_CATEGORY_META[cat] || { label: String(cat || "Mesaj"), cls: "" };
  }

  function getInboxStatusMeta(st) {
    return INBOX_STATUS_META[st] || { label: String(st || "Açık"), cls: "st-open" };
  }

  function formatTrShortDate(iso) {
    if (!iso) return "";
    var d = new Date(iso);
    if (isNaN(d.getTime())) return "";
    try {
      return d.toLocaleString("tr-TR", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
    } catch (_) {
      return d.toLocaleDateString("tr-TR");
    }
  }

  function getMemberModerationState() {
    var rec = state.memberRecord || {};
    var meta = state.inboxMeta || {};
    var isBlocked = Boolean(meta.is_blocked !== undefined ? meta.is_blocked : rec.is_blocked);
    var blockReason = String(meta.block_reason || rec.block_reason || "").trim();
    var mutedFlag = Boolean(meta.messaging_muted !== undefined ? meta.messaging_muted : rec.messaging_muted);
    var mutedUntil = meta.muted_until !== undefined ? meta.muted_until : rec.muted_until;
    var muteReason = String(meta.mute_reason || rec.mute_reason || "").trim();
    var isMuted = false;
    if (mutedFlag) {
      if (!mutedUntil) {
        isMuted = true;
      } else {
        var expMs = Date.parse(mutedUntil);
        isMuted = isNaN(expMs) ? true : expMs > Date.now();
      }
    }
    var warnCount = Number(meta.warning_count !== undefined ? meta.warning_count : (rec.warning_count || 0)) || 0;
    return {
      isBlocked: isBlocked,
      blockReason: blockReason,
      isMuted: isMuted,
      mutedUntil: mutedUntil,
      muteReason: muteReason,
      warnCount: warnCount
    };
  }

  function renderModerationBannersHtml() {
    var mod = getMemberModerationState();
    var parts = [];
    var withPeriod = function (txt) {
      var s = String(txt || "").trim();
      if (!s) return "";
      return /[.!?]$/.test(s) ? s + " " : s + ". ";
    };
    if (mod.isBlocked) {
      parts.push(
        '<div class="kpr-mod-banner err" role="alert">' +
          '<strong>Hesabınız yönetici tarafından askıya alınmıştır</strong>' +
          '<span>' + escHtml(withPeriod(mod.blockReason || "Kötüye kullanım veya kural ihlali nedeniyle hesabınızın yeni işlem ve destek gönderme yetkisi durduruldu.")) + 'Yönetim bildirimlerini okuyabilir ve KVKK kapsamında hesabınızı silebilirsiniz.</span>' +
        '</div>'
      );
    } else if (mod.isMuted) {
      var untilTxt = mod.mutedUntil ? formatTrShortDate(mod.mutedUntil) + " tarihine kadar" : "süresiz olarak";
      parts.push(
        '<div class="kpr-mod-banner warn" role="alert">' +
          '<strong>Mesaj gönderme yetkiniz ' + escHtml(untilTxt) + ' kısıtlandı</strong>' +
          '<span>' + escHtml(withPeriod(mod.muteReason || "Spam veya kötüye kullanım önlemi nedeniyle yeni talep/yanıt gönderemezsiniz.")) + 'Mevcut yönetim mesajlarını görüntülemeye devam edebilirsiniz.</span>' +
        '</div>'
      );
    }
    return parts.join("");
  }

  async function fetchMemberInboxData(forceRender) {
    state.inboxLoading = true;
    state.inboxError = "";
    if (forceRender && state.activeModal === "account" && state.accountTab === "inbox") {
      renderAccountModalView();
    }
    var u = await waitForAuthReady(6000);
    if (u && !state.user) state.user = u;
    if (!state.user || !root.KPRFirebase || typeof root.KPRFirebase.listMemberInbox !== "function") {
      state.inboxLoading = false;
      state.inboxLoaded = true;
      state.inboxError = "Oturum doğrulanamadı veya süresi dolmuş. Lütfen tekrar giriş yapın.";
      if (!state.user) {
        saveAuthHint(null, null);
        renderHeaderButton();
      }
      if (state.activeModal === "account") {
        renderAccountModalView();
      }
      return;
    }
    try {
      var res = await root.KPRFirebase.listMemberInbox(state.user);
      state.inboxLoading = false;
      state.inboxLoaded = true;
      state.inboxSchemaMissing = false;
      state.inboxMeta = res || null;
      state.inboxThreads = (res && Array.isArray(res.threads)) ? res.threads : [];
      state.unreadInboxCount = Math.max(0, Number(res && res.unread_count) || 0);
      saveAuthHint(state.user, Object.assign({}, state.memberRecord || {}, { unread_inbox_count: state.unreadInboxCount }));
      renderHeaderButton();
    } catch (e) {
      state.inboxLoading = false;
      state.inboxLoaded = true;
      if (e && e.code === "SCHEMA_NOT_READY") {
        state.inboxSchemaMissing = true;
        state.inboxError = "";
      } else {
        state.inboxError = (root.KPRFirebase && root.KPRFirebase.translateFirebaseError)
          ? root.KPRFirebase.translateFirebaseError(e)
          : "Mesaj kutusu yüklenemedi.";
      }
    }
    if (state.activeModal === "account") {
      renderAccountModalView();
    }
  }

  function buildProfileTabBodyHtml() {
    var user = state.user;
    var rec = state.memberRecord || {};
    var prof = Object.assign({}, getLocalRobotProfile(), rec.profile_json || {});
    var fullName = prof.full_name || (user && user.displayName) || (getAuthHint() && getAuthHint().name) || "Üye";
    var email = (user && user.email) || (getAuthHint() && getAuthHint().email) || "";
    var verified = user ? Boolean(user.emailVerified) : true;
    var missing = getMissingRobotProfileFields(prof);
    var legal = prof.legal_consents || {};
    var acceptedIso = legal.accepted_at || rec.consent_accepted_at || "";
    var acceptedDate = acceptedIso ? new Date(acceptedIso).toLocaleDateString("tr-TR") : "Onaylı";
    var unread = Math.max(0, Number(state.unreadInboxCount) || 0);

    var missingHtml = missing.length
      ? '<div class="kpr-status-pill warn">Atama Robotu İçin ' + missing.length + ' Eksik Bilgi</div>' +
        '<div style="font-size:0.79rem;color:var(--text-secondary);">Yakında açılacak Atama Robotu&#39;ndan tam sonuç almak için aşağıdaki bilgileri tamamlayabilirsiniz:</div>' +
        '<div class="kpr-missing-chips">' + missing.map(function (m) { return '<span class="kpr-missing-chip">' + escHtml(m.label) + '</span>'; }).join("") + '</div>'
      : '<div class="kpr-status-pill ok">✓ Atama Robotu Ön Profiliniz Hazır</div>' +
        '<div style="font-size:0.79rem;color:var(--text-secondary);">' + escHtml((prof.department_text || prof.education_level || "") + (prof.preferred_cities && prof.preferred_cities.length ? " • " + prof.preferred_cities.slice(0, 2).join(", ") : "")) + '</div>';

    return (
      '<div class="kpr-account-card">' +
        '<div class="kpr-account-head">' +
          '<div class="kpr-account-avatar-lg">' + escHtml(getInitials(fullName)) + '</div>' +
          '<div style="min-width:0;">' +
            '<div class="kpr-account-name">' + escHtml(fullName) + '</div>' +
            '<div class="kpr-account-email">' + escHtml(email) + '</div>' +
          '</div>' +
        '</div>' +
        (verified
          ? '<span class="kpr-status-pill ok">✓ E-posta Doğrulandı</span>'
          : '<div class="kpr-account-actions" style="align-items:center;"><span class="kpr-status-pill warn">E-posta Doğrulaması Bekliyor</span><button type="button" class="kpr-text-btn" id="kpr-ac-verify">Tekrar Gönder</button></div>') +
      '</div>' +
      '<div class="kpr-account-card">' +
        '<div style="font-size:0.84rem;font-weight:800;color:var(--text-primary);">Ücretsiz Atama Robotu Ön Profili</div>' +
        missingHtml +
        '<div class="kpr-account-actions">' +
          '<button type="button" class="kpr-btn-primary kpr-btn-sm" id="kpr-ac-edit-robot">' + (missing.length ? "Eksik Bilgileri Tamamla" : "Bilgilerimi Güncelle") + '</button>' +
        '</div>' +
      '</div>' +
      '<div class="kpr-account-card">' +
        '<div style="font-size:0.84rem;font-weight:800;color:var(--text-primary);">Canlı Destek, İstek &amp; Şikayet</div>' +
        '<div style="font-size:0.78rem;color:var(--text-secondary);line-height:1.45;">' +
          (unread > 0
            ? 'Yönetimden <strong>' + escHtml(String(unread)) + ' okunmamış mesajınız</strong> bulunuyor.'
            : 'İlan düzeltme, öneri, teknik destek veya KVKK taleplerinizi doğrudan yönetime iletebilirsiniz.') +
        '</div>' +
        '<div class="kpr-account-actions">' +
          '<button type="button" class="kpr-btn-secondary kpr-btn-sm" data-ac-jump="inbox">Mesaj Kutusunu Aç' + (unread > 0 ? ' (' + escHtml(String(unread)) + ')' : '') + '</button>' +
          '<button type="button" class="kpr-btn-primary kpr-btn-sm" data-ac-jump="support">Yeni Bildirim Gönder</button>' +
        '</div>' +
      '</div>' +
      '<div class="kpr-account-card">' +
        '<div style="font-size:0.84rem;font-weight:800;color:var(--text-primary);">Yasal Onaylar ve Gizlilik</div>' +
        '<div style="font-size:0.78rem;color:var(--text-secondary);line-height:1.45;">' +
          'Sözleşme &amp; KVKK Sürümü: <strong>' + escHtml(legal.version || rec.consent_version || LEGAL_CONSENT_VERSION) + '</strong> (' + escHtml(acceptedDate) + ')<br>' +
          'Robot Açık Rızası: <strong>' + (legal.robot_profile_explicit_consent ? "Verildi" : "Henüz verilmedi") + '</strong> • ' +
          'E-posta Duyuru İzni: <strong>' + (legal.marketing_email_consent ? "Açık" : "Kapalı") + '</strong>' +
        '</div>' +
        '<div class="kpr-account-actions">' +
          '<button type="button" class="kpr-btn-secondary kpr-btn-sm" id="kpr-ac-cookies">Çerez Tercihlerim</button>' +
          '<a href="/gizlilik-politikasi/" class="kpr-btn-secondary kpr-btn-sm" target="_blank" rel="noopener noreferrer">KVKK Metni</a>' +
        '</div>' +
      '</div>'
    );
  }

  function buildInboxTabBodyHtml() {
    if (state.inboxSchemaMissing) {
      return (
        '<div class="kpr-inbox-empty">' +
          '<strong>Mesaj kutusu altyapısı bakım/kurulum aşamasındadır.</strong>' +
          '<span>Yeni canlı destek ve yönetim bildirim servisi aktifleştirildiğinde tüm mesajlarınız burada görünecektir.</span>' +
          '<div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:center;">' +
            '<button type="button" class="kpr-btn-primary kpr-btn-sm" id="kpr-inbox-retry">Yeniden Kontrol Et</button>' +
            '<a href="/iletisim/" class="kpr-btn-secondary kpr-btn-sm">İletişim Sayfası</a>' +
          '</div>' +
        '</div>'
      );
    }
    if (state.inboxLoading && !state.inboxLoaded) {
      return '<div class="kpr-inbox-empty">Mesajlarınız yükleniyor...</div>';
    }
    if (state.inboxError) {
      return (
        '<div class="kpr-inbox-empty">' +
          '<span>' + escHtml(state.inboxError) + '</span>' +
          '<button type="button" class="kpr-btn-secondary kpr-btn-sm" id="kpr-inbox-retry">Tekrar Dene</button>' +
        '</div>'
      );
    }

    var threads = state.inboxThreads || [];
    if (state.activeThreadId !== null) {
      var active = null;
      for (var i = 0; i < threads.length; i++) {
        if (String(threads[i].id) === String(state.activeThreadId)) { active = threads[i]; break; }
      }
      if (active) {
        var catM = getInboxCategoryMeta(active.category);
        var stM = getInboxStatusMeta(active.status);
        var mod = getMemberModerationState();
        var msgs = Array.isArray(active.messages) ? active.messages : [];
        var bubblesHtml = msgs.length
          ? msgs.map(function (m) {
              var isMem = m.sender_role === "member";
              var who = isMem ? "Siz" : (m.sender_name || "Kamu Personel Rehberi Yönetimi");
              return (
                '<div class="kpr-chat-bubble ' + (isMem ? "member" : "patron") + '">' +
                  '<div class="kpr-chat-meta"><span>' + escHtml(who) + '</span><span>' + escHtml(formatTrShortDate(m.created_at)) + '</span></div>' +
                  '<div>' + escHtml(m.body || "") + '</div>' +
                '</div>'
              );
            }).join("")
          : '<div class="kpr-support-note">Bu konuşmada henüz mesaj görünmüyor.</div>';

        var replyAreaHtml = "";
        if (active.initiated_by === "broadcast") {
          replyAreaHtml = '<div class="kpr-support-note">Bu bir toplu yönetim duyurusudur ve yalnızca okunabilir niteliktedir. Sorularınız için Destek / Bildir sekmesinden yeni talep oluşturabilirsiniz.</div>';
        } else if (active.status === "closed") {
          replyAreaHtml = '<div class="kpr-support-note">Bu destek talebi kapatılmıştır. Yeni bir konu için <button type="button" class="kpr-text-btn" data-ac-jump="support">Destek / Bildir</button> sekmesini kullanabilirsiniz.</div>';
        } else if (mod.isBlocked || mod.isMuted) {
          replyAreaHtml = '<div class="kpr-support-note">Hesabınız üzerindeki kısıtlama nedeniyle şu anda yanıt gönderemezsiniz.</div>';
        } else {
          replyAreaHtml = (
            '<form id="kpr-reply-form" class="kpr-reply-box">' +
              '<label for="kpr-reply-body" style="font-size:0.79rem;font-weight:700;">Yanıtınız</label>' +
              '<textarea id="kpr-reply-body" class="kpr-textarea" maxlength="2000" minlength="2" placeholder="Mesajınızı buraya yazın..." required></textarea>' +
              '<div class="kpr-char-row"><span>Yanıtınız doğrudan yönetime iletilir.</span><span id="kpr-reply-count">0 / 2000</span></div>' +
              '<div class="kpr-account-actions" style="justify-content:flex-end;">' +
                '<button type="submit" class="kpr-btn-primary kpr-btn-sm" id="kpr-reply-send">Yanıtı Gönder</button>' +
              '</div>' +
            '</form>'
          );
        }

        return (
          '<div class="kpr-thread-head">' +
            '<div class="kpr-inbox-toolbar">' +
              '<button type="button" class="kpr-btn-secondary kpr-btn-sm" id="kpr-thread-back">← Mesaj Kutusuna Dön</button>' +
              '<div class="kpr-inbox-pills">' +
                '<span class="kpr-cat-pill ' + escHtml(catM.cls) + '">' + escHtml(catM.label) + '</span>' +
                '<span class="kpr-st-pill ' + escHtml(stM.cls) + '">' + escHtml(stM.label) + '</span>' +
              '</div>' +
            '</div>' +
            '<div class="kpr-thread-title">' + escHtml(active.subject || "Konusuz") + '</div>' +
          '</div>' +
          '<div class="kpr-thread-chat" id="kpr-thread-chat">' + bubblesHtml + '</div>' +
          replyAreaHtml
        );
      }
      state.activeThreadId = null;
    }

    var toolbar = (
      '<div class="kpr-inbox-toolbar">' +
        '<div style="font-size:0.8rem;color:var(--text-secondary);">Toplam <strong>' + escHtml(String(threads.length)) + '</strong> kayıt</div>' +
        '<div style="display:flex;gap:6px;flex-wrap:wrap;">' +
          '<button type="button" class="kpr-btn-secondary kpr-btn-sm" id="kpr-inbox-refresh">Yenile</button>' +
          '<button type="button" class="kpr-btn-primary kpr-btn-sm" data-ac-jump="support">+ Yeni Bildirim</button>' +
        '</div>' +
      '</div>'
    );

    if (!threads.length) {
      return toolbar + (
        '<div class="kpr-inbox-empty">' +
          '<strong>Henüz mesajınız veya yönetim bildiriminiz yok.</strong>' +
          '<span>Destek, istek, şikayet veya ilan/PDF düzeltme taleplerinizi doğrudan yönetime gönderebilirsiniz.</span>' +
          '<button type="button" class="kpr-btn-primary kpr-btn-sm" data-ac-jump="support">Yönetime İlk Mesajını Gönder</button>' +
        '</div>'
      );
    }

    var listHtml = threads.map(function (t) {
      var catM = getInboxCategoryMeta(t.category);
      var stM = getInboxStatusMeta(t.status);
      var isUnread = Number(t.unread_by_member || 0) > 0;
      var cls = "kpr-inbox-item" + (isUnread ? " unread" : "") + (t.category === "patron_uyari" ? " is-warning" : "");
      return (
        '<button type="button" class="' + cls + '" data-open-thread="' + escHtml(String(t.id)) + '">' +
          '<div class="kpr-inbox-item-top">' +
            '<div class="kpr-inbox-pills">' +
              '<span class="kpr-cat-pill ' + escHtml(catM.cls) + '">' + escHtml(catM.label) + '</span>' +
              '<span class="kpr-st-pill ' + escHtml(stM.cls) + '">' + escHtml(stM.label) + '</span>' +
            '</div>' +
            '<span class="kpr-inbox-date">' + escHtml(formatTrShortDate(t.last_message_at || t.created_at)) + '</span>' +
          '</div>' +
          '<div class="kpr-inbox-subject">' + (isUnread ? '<span class="kpr-unread-dot" aria-label="Okunmamış"></span>' : '') + '<span>' + escHtml(t.subject || "Konusuz") + '</span></div>' +
          '<div class="kpr-inbox-preview">' + escHtml(t.last_message_preview || "") + '</div>' +
        '</button>'
      );
    }).join("");

    return toolbar + '<div class="kpr-inbox-list">' + listHtml + '</div>';
  }

  function buildSupportTabBodyHtml() {
    var mod = getMemberModerationState();
    var locked = mod.isBlocked || mod.isMuted;
    if (state.inboxSchemaMissing) {
      return (
        '<div class="kpr-inbox-empty">' +
          '<strong>Destek formu altyapısı güncelleniyor.</strong>' +
          '<span>Yeni mesaj sistemi aktifleştirilene kadar iletişim sayfamızdan bize ulaşabilirsiniz.</span>' +
          '<div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:center;">' +
            '<button type="button" class="kpr-btn-primary kpr-btn-sm" id="kpr-inbox-retry">Yeniden Kontrol Et</button>' +
            '<a href="/iletisim/" class="kpr-btn-secondary kpr-btn-sm">İletişim Sayfası</a>' +
          '</div>' +
        '</div>'
      );
    }
    var disAttr = locked ? " disabled" : "";
    return (
      '<form id="kpr-support-form" class="kpr-form-grid">' +
        '<div class="kpr-support-note">Aynı anda en fazla <strong>3 açık talep</strong> ve günde en fazla <strong>5 yeni bildirim</strong> oluşturulabilir. Yanıtlar profilinizin <strong>Mesaj Kutusu</strong> sekmesine düşer.</div>' +
        '<div class="kpr-field">' +
          '<label for="kpr-sup-cat">Bildirim Türü</label>' +
          '<select id="kpr-sup-cat" class="kpr-select"' + disAttr + '>' +
            '<option value="destek">Canlı Destek / Yardım</option>' +
            '<option value="istek">İstek &amp; Öneri</option>' +
            '<option value="sikayet">Şikayet / Kötüye Kullanım</option>' +
            '<option value="ilan_hatasi">İlan / PDF Düzeltme Talebi</option>' +
            '<option value="kvkk">KVKK / Hesap &amp; Gizlilik Talebi</option>' +
          '</select>' +
        '</div>' +
        '<div class="kpr-field">' +
          '<label for="kpr-sup-subj">Konu Başlığı</label>' +
          '<input type="text" id="kpr-sup-subj" class="kpr-input" maxlength="140" minlength="3" placeholder="Örn: Başvuru tarihi düzeltme talebi" required' + disAttr + '>' +
        '</div>' +
        '<div class="kpr-field">' +
          '<label for="kpr-sup-body">Mesajınız / Detay</label>' +
          '<textarea id="kpr-sup-body" class="kpr-textarea" rows="5" maxlength="2000" minlength="5" placeholder="Lütfen konuyu açıkça yazın. İlan bildirimi yapıyorsanız kurum/ilan adını belirtin..." required' + disAttr + '></textarea>' +
          '<div class="kpr-char-row"><span>Kişisel şifre veya T.C. kimlik numarası paylaşmayın.</span><span id="kpr-sup-count">0 / 2000</span></div>' +
        '</div>' +
        '<div class="kpr-account-actions" style="justify-content:flex-end;">' +
          '<button type="submit" class="kpr-btn-primary" id="kpr-sup-submit"' + disAttr + '>Yönetime Gönder</button>' +
        '</div>' +
      '</form>'
    );
  }

  function renderAccountModalView() {
    var tab = state.accountTab || "profile";
    var unread = Math.max(0, Number(state.unreadInboxCount) || 0);
    var bodyHtml = "";
    if (tab === "inbox") bodyHtml = buildInboxTabBodyHtml();
    else if (tab === "support") bodyHtml = buildSupportTabBodyHtml();
    else bodyHtml = buildProfileTabBodyHtml();

    var html =
      '<div class="kpr-modal-head">' +
        '<div>' +
          '<div class="kpr-modal-kicker">ÜYE HESABIM &amp; CANLI DESTEK</div>' +
          '<h2 class="kpr-modal-title">Profil, Mesaj Kutusu ve Destek</h2>' +
        '</div>' +
        '<button type="button" class="kpr-modal-close" id="kpr-ac-close" aria-label="Kapat">&times;</button>' +
      '</div>' +
      '<div class="kpr-modal-body">' +
        '<div class="kpr-account-tabs" role="tablist" aria-label="Hesap sekmeleri">' +
          '<button type="button" class="kpr-account-tab ' + (tab === "profile" ? "active" : "") + '" data-ac-tab="profile" role="tab" aria-selected="' + (tab === "profile") + '">Profilim &amp; Robot</button>' +
          '<button type="button" class="kpr-account-tab ' + (tab === "inbox" ? "active" : "") + '" data-ac-tab="inbox" role="tab" aria-selected="' + (tab === "inbox") + '">Mesaj Kutusu' + (unread > 0 ? ' <span class="kpr-tab-badge">' + escHtml(unread > 9 ? "9+" : String(unread)) + '</span>' : '') + '</button>' +
          '<button type="button" class="kpr-account-tab ' + (tab === "support" ? "active" : "") + '" data-ac-tab="support" role="tab" aria-selected="' + (tab === "support") + '">Destek / Bildir</button>' +
        '</div>' +
        '<div id="kpr-ac-msg" class="kpr-auth-msg" role="alert"></div>' +
        renderModerationBannersHtml() +
        bodyHtml +
      '</div>' +
      '<div class="kpr-modal-foot">' +
        '<div class="kpr-account-footer-bar">' +
          '<button type="button" class="kpr-btn-danger kpr-btn-sm" id="kpr-ac-delete">Hesabımı Kalıcı Sil (KVKK)</button>' +
          '<button type="button" class="kpr-btn-secondary kpr-btn-sm" id="kpr-ac-logout">Çıkış Yap</button>' +
        '</div>' +
      '</div>';

    openModal("account", html, true);
    bindAccountModalEvents();
  }

  function bindAccountModalEvents() {
    var closeBtn = document.getElementById("kpr-ac-close");
    if (closeBtn) closeBtn.addEventListener("click", closeModal);

    document.querySelectorAll("[data-ac-tab]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var next = btn.getAttribute("data-ac-tab") || "profile";
        state.accountTab = next;
        if (next === "inbox") {
          state.activeThreadId = null;
          renderAccountModalView();
          fetchMemberInboxData(true);
        } else {
          renderAccountModalView();
        }
      });
    });

    document.querySelectorAll("[data-ac-jump]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var next = btn.getAttribute("data-ac-jump") || "inbox";
        state.accountTab = next;
        state.activeThreadId = null;
        renderAccountModalView();
        if (next === "inbox") fetchMemberInboxData(true);
      });
    });

    var editBtn = document.getElementById("kpr-ac-edit-robot");
    if (editBtn) editBtn.addEventListener("click", function () { openQuickRobotProfileModal(); });

    var ckBtn = document.getElementById("kpr-ac-cookies");
    if (ckBtn) ckBtn.addEventListener("click", function () { openCookiePrefsModal(); });

    var vBtn = document.getElementById("kpr-ac-verify");
    if (vBtn) {
      vBtn.addEventListener("click", async function () {
        try {
          await root.KPRFirebase.sendVerificationEmail();
          setMsg("kpr-ac-msg", "Doğrulama e-postası gönderildi. Gelen kutunuzu kontrol edin.", "ok");
        } catch (e) {
          setMsg("kpr-ac-msg", "Doğrulama e-postası gönderilemedi.", "err");
        }
      });
    }

    var retryBtn = document.getElementById("kpr-inbox-retry");
    if (retryBtn) retryBtn.addEventListener("click", function () { fetchMemberInboxData(true); });

    var refBtn = document.getElementById("kpr-inbox-refresh");
    if (refBtn) refBtn.addEventListener("click", function () { fetchMemberInboxData(true); });

    var backBtn = document.getElementById("kpr-thread-back");
    if (backBtn) {
      backBtn.addEventListener("click", function () {
        state.activeThreadId = null;
        renderAccountModalView();
      });
    }

    document.querySelectorAll("[data-open-thread]").forEach(function (item) {
      item.addEventListener("click", async function () {
        var tid = Number(item.getAttribute("data-open-thread"));
        state.activeThreadId = tid;
        var target = null;
        for (var i = 0; i < (state.inboxThreads || []).length; i++) {
          if (Number(state.inboxThreads[i].id) === tid) { target = state.inboxThreads[i]; break; }
        }
        var wasUnread = target && Number(target.unread_by_member || 0) > 0;
        if (wasUnread) {
          var prevUnread = Number(target.unread_by_member || 0);
          target.unread_by_member = 0;
          state.unreadInboxCount = Math.max(0, (Number(state.unreadInboxCount) || 0) - prevUnread);
          saveAuthHint(state.user, Object.assign({}, state.memberRecord || {}, { unread_inbox_count: state.unreadInboxCount }));
          renderHeaderButton();
        }
        renderAccountModalView();
        var chatEl = document.getElementById("kpr-thread-chat");
        if (chatEl) chatEl.scrollTop = chatEl.scrollHeight;
        if (wasUnread && root.KPRFirebase && typeof root.KPRFirebase.markInboxThreadRead === "function") {
          try {
            var res = await root.KPRFirebase.markInboxThreadRead(tid, state.user);
            if (res && res.unread_count !== undefined) {
              state.unreadInboxCount = Math.max(0, Number(res.unread_count) || 0);
              saveAuthHint(state.user, Object.assign({}, state.memberRecord || {}, { unread_inbox_count: state.unreadInboxCount }));
              renderHeaderButton();
            }
          } catch (_) {}
        }
      });
    });

    var replyTa = document.getElementById("kpr-reply-body");
    var replyCnt = document.getElementById("kpr-reply-count");
    if (replyTa && replyCnt) {
      replyTa.addEventListener("input", function () {
        replyCnt.textContent = replyTa.value.length + " / 2000";
      });
    }

    var replyForm = document.getElementById("kpr-reply-form");
    if (replyForm) {
      replyForm.addEventListener("submit", async function (ev) {
        ev.preventDefault();
        var text = (replyTa ? replyTa.value : "").trim();
        if (text.length < 2) {
          setMsg("kpr-ac-msg", "Lütfen en az 2 karakterlik bir yanıt yazın.", "err");
          return;
        }
        var sendBtn = document.getElementById("kpr-reply-send");
        if (sendBtn) sendBtn.disabled = true;
        setMsg("kpr-ac-msg", "", "info");
        try {
          var replyUser = await waitForAuthReady(6000);
          if (replyUser && !state.user) state.user = replyUser;
          if (!state.user || !root.KPRFirebase) {
            if (sendBtn) sendBtn.disabled = false;
            setMsg("kpr-ac-msg", "Oturum doğrulanamadı. Lütfen çıkış yapıp tekrar giriş yapın.", "err");
            return;
          }
          await root.KPRFirebase.replySupportThread(state.activeThreadId, text, state.user);
          showToast("Yanıtınız yönetime iletildi ✓");
          await fetchMemberInboxData(false);
          if (state.activeModal === "account") {
            renderAccountModalView();
            var chatEl2 = document.getElementById("kpr-thread-chat");
            if (chatEl2) chatEl2.scrollTop = chatEl2.scrollHeight;
          }
        } catch (e) {
          if (sendBtn) sendBtn.disabled = false;
          var errTxt = (root.KPRFirebase && root.KPRFirebase.translateFirebaseError)
            ? root.KPRFirebase.translateFirebaseError(e)
            : "Yanıt gönderilemedi.";
          setMsg("kpr-ac-msg", errTxt, "err");
        }
      });
    }

    var supTa = document.getElementById("kpr-sup-body");
    var supCnt = document.getElementById("kpr-sup-count");
    if (supTa && supCnt) {
      supTa.addEventListener("input", function () {
        supCnt.textContent = supTa.value.length + " / 2000";
      });
    }

    var supForm = document.getElementById("kpr-support-form");
    if (supForm) {
      supForm.addEventListener("submit", async function (ev) {
        ev.preventDefault();
        var cat = (document.getElementById("kpr-sup-cat") || {}).value || "destek";
        var subj = ((document.getElementById("kpr-sup-subj") || {}).value || "").trim();
        var body = (supTa ? supTa.value : "").trim();
        if (subj.length < 3 || subj.length > 140) {
          setMsg("kpr-ac-msg", "Konu başlığı 3 ile 140 karakter arasında olmalıdır.", "err");
          return;
        }
        if (body.length < 5 || body.length > 2000) {
          setMsg("kpr-ac-msg", "Mesajınız 5 ile 2000 karakter arasında olmalıdır.", "err");
          return;
        }
        var btn = document.getElementById("kpr-sup-submit");
        if (btn) btn.disabled = true;
        setMsg("kpr-ac-msg", "", "info");
        try {
          var supUser = await waitForAuthReady(6000);
          if (supUser && !state.user) state.user = supUser;
          if (!state.user || !root.KPRFirebase) {
            if (btn) btn.disabled = false;
            setMsg("kpr-ac-msg", "Oturum doğrulanamadı. Lütfen çıkış yapıp tekrar giriş yapın.", "err");
            return;
          }
          var created = await root.KPRFirebase.createSupportThread({ category: cat, subject: subj, body: body }, state.user);
          state.accountTab = "inbox";
          state.activeThreadId = created && created.thread_id ? Number(created.thread_id) : null;
          showToast("Bildiriminiz yönetime iletildi ✓");
          await fetchMemberInboxData(true);
        } catch (e) {
          if (btn) btn.disabled = false;
          var errTxt = (root.KPRFirebase && root.KPRFirebase.translateFirebaseError)
            ? root.KPRFirebase.translateFirebaseError(e)
            : "Bildirim gönderilemedi.";
          setMsg("kpr-ac-msg", errTxt, "err");
        }
      });
    }

    var logoutBtn = document.getElementById("kpr-ac-logout");
    if (logoutBtn) {
      logoutBtn.addEventListener("click", async function () {
        try {
          var fb = await ensureFirebaseLoaded();
          await fb.signOut();
        } catch (_) {}
        state.user = null;
        state.memberRecord = null;
        state.unreadInboxCount = 0;
        state.inboxThreads = [];
        state.inboxMeta = null;
        state.inboxLoaded = false;
        state.activeThreadId = null;
        saveAuthHint(null, null);
        closeModal();
        renderHeaderButton();
        showToast("Oturumunuz kapatıldı.");
      });
    }

    var delBtn = document.getElementById("kpr-ac-delete");
    if (delBtn) {
      delBtn.addEventListener("click", async function () {
        if (!state.user) {
          setMsg("kpr-ac-msg", "Oturum doğrulanıyor, lütfen bir saniye bekleyip tekrar deneyin.", "info");
          return;
        }
        if (!confirm("6698 sayılı KVKK kapsamında hesabınız, profil bilgileriniz, mesaj kutunuz ve tercih kayıtlarınız kalıcı olarak silinecek. Onaylıyor musunuz?")) return;
        try {
          var fb = await ensureFirebaseLoaded();
          await fb.deleteMemberSelf(state.user);
          state.user = null;
          state.memberRecord = null;
          state.unreadInboxCount = 0;
          state.inboxThreads = [];
          state.inboxMeta = null;
          state.inboxLoaded = false;
          state.activeThreadId = null;
          saveAuthHint(null, null);
          saveLocalRobotProfile({});
          closeModal();
          renderHeaderButton();
          showToast("Hesabınız ve tüm kişisel verileriniz kalıcı olarak silindi ✓");
        } catch (e) {
          var txt = (root.KPRFirebase && root.KPRFirebase.translateFirebaseError)
            ? root.KPRFirebase.translateFirebaseError(e)
            : "Hesap silinemedi. Lütfen yeniden giriş yapıp deneyin.";
          setMsg("kpr-ac-msg", txt, "err");
        }
      });
    }
  }

  function openAccountModal(initialTab) {
    if (initialTab === "inbox" || initialTab === "support" || initialTab === "profile") {
      state.accountTab = initialTab;
    } else if (!state.accountTab) {
      state.accountTab = "profile";
    }
    if (state.accountTab === "inbox") {
      state.activeThreadId = null;
    }
    renderAccountModalView();
    if (state.accountTab === "inbox") {
      fetchMemberInboxData(true);
    } else if (state.user && !state.inboxLoaded) {
      fetchMemberInboxData(false);
    }
  }

  /* ------------------------------------------------------------------
     6. ÇEREZ TERCİHLERİ MODALI
     ------------------------------------------------------------------ */
  function openCookiePrefsModal() {
    var cur = getCookieConsent() || { analytics: true, ads: true };
    var html =
      '<div class="kpr-modal-head">' +
        '<div>' +
          '<div class="kpr-modal-kicker">GİZLİLİK VE ÇEREZ YÖNETİMİ</div>' +
          '<h2 class="kpr-modal-title">Çerez Tercihleri</h2>' +
        '</div>' +
        '<button type="button" class="kpr-modal-close" id="kpr-ck-close" aria-label="Kapat">&times;</button>' +
      '</div>' +
      '<div class="kpr-modal-body">' +
        '<p style="margin:0;font-size:0.81rem;color:var(--text-secondary);line-height:1.48;">Hangi çerez ve yerel depolama kategorilerine izin vermek istediğinizi aşağıdan yönetebilirsiniz. Ayrıntılar için <a href="/cerez-politikasi/" target="_blank" rel="noopener noreferrer" style="color:var(--brand-link);font-weight:700;text-decoration:underline;">Çerez Politikası</a> sayfamızı inceleyebilirsiniz.</p>' +
        '<div class="kpr-cookie-cat">' +
          '<div><div class="kpr-cookie-cat-title">Zorunlu ve Güvenlik Çerezleri</div><div class="kpr-cookie-cat-desc">Oturum doğrulama, tema seçimi, KVKK ve çerez onay hafızası için gereklidir. Kapatılamaz.</div></div>' +
          '<label class="kpr-switch" aria-label="Zorunlu çerezler her zaman açık"><input type="checkbox" checked disabled><span class="kpr-switch-slider"></span></label>' +
        '</div>' +
        '<div class="kpr-cookie-cat">' +
          '<div><div class="kpr-cookie-cat-title">Performans ve Anonim İstatistik</div><div class="kpr-cookie-cat-desc">Hangi ilan ve rehberlerin daha yararlı olduğunu anonim olarak ölçmemizi sağlar (T.C. kimlik/ad içermez).</div></div>' +
          '<label class="kpr-switch" aria-label="Analitik çerez izni"><input type="checkbox" id="kpr-ck-analytics"' + (cur.analytics ? " checked" : "") + '><span class="kpr-switch-slider"></span></label>' +
        '</div>' +
        '<div class="kpr-cookie-cat">' +
          '<div><div class="kpr-cookie-cat-title">Reklam ve Kişiselleştirme (Google AdSense)</div><div class="kpr-cookie-cat-desc">Ücretsiz hizmetin sürdürülebilmesi için Google AdSense reklamlarının ilgi alanınıza göre veya kişiselleştirilmeden gösterilmesini belirler.</div></div>' +
          '<label class="kpr-switch" aria-label="Reklam çerez izni"><input type="checkbox" id="kpr-ck-ads"' + (cur.ads ? " checked" : "") + '><span class="kpr-switch-slider"></span></label>' +
        '</div>' +
      '</div>' +
      '<div class="kpr-modal-foot">' +
        '<button type="button" class="kpr-btn-secondary kpr-btn-sm" id="kpr-ck-only">Yalnızca Zorunlu</button>' +
        '<button type="button" class="kpr-btn-secondary kpr-btn-sm" id="kpr-ck-save">Tercihleri Kaydet</button>' +
        '<button type="button" class="kpr-btn-primary kpr-btn-sm" id="kpr-ck-all">Tümünü Kabul Et</button>' +
      '</div>';
    openModal("cookie", html, false);

    document.getElementById("kpr-ck-close").addEventListener("click", closeModal);
    document.getElementById("kpr-ck-only").addEventListener("click", function () {
      saveCookieConsent(false, false, true);
      showToast("Yalnızca zorunlu çerezler kaydedildi ✓");
    });
    document.getElementById("kpr-ck-all").addEventListener("click", function () {
      saveCookieConsent(true, true, true);
      showToast("Tüm çerez tercihleri kabul edildi ✓");
    });
    document.getElementById("kpr-ck-save").addEventListener("click", function () {
      var an = Boolean(document.getElementById("kpr-ck-analytics").checked);
      var ad = Boolean(document.getElementById("kpr-ck-ads").checked);
      saveCookieConsent(an, ad, true);
      showToast("Çerez tercihleriniz güncellendi ✓");
    });
  }

  /* ------------------------------------------------------------------
     BAŞLATMA VE OLAY DİNLEYİCİLERİ
     ------------------------------------------------------------------ */
  function bindGlobalEvents() {
    document.addEventListener("click", async function (ev) {
      var authBtn = ev.target.closest("#kpr-auth-header-btn");
      if (authBtn) {
        ev.preventDefault();
        var hasHint = Boolean(state.user || getAuthHint());
        if (hasHint) {
          openAccountModal();
          ensureFirebaseLoaded().catch(function () {});
        } else {
          openAuthModal("login");
          ensureFirebaseLoaded().catch(function () {});
        }
        return;
      }
      var supportBtn = ev.target.closest("[data-open-member-support]");
      if (supportBtn) {
        ev.preventDefault();
        var targetTab = supportBtn.getAttribute("data-open-member-support") === "inbox" ? "inbox" : "support";
        if (state.user || getAuthHint()) {
          openAccountModal(targetTab);
          ensureFirebaseLoaded().catch(function () {});
        } else {
          state.pendingAction = targetTab;
          openAuthModal("login");
          ensureFirebaseLoaded().catch(function () {});
        }
        return;
      }
      var cookieBtn = ev.target.closest("[data-open-cookie-prefs]");
      if (cookieBtn) {
        ev.preventDefault();
        openCookiePrefsModal();
      }
    });

    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && state.activeModal && state.activeModal !== "consent_gate") {
        closeModal();
      }
    });
  }

  function init() {
    renderHeaderButton();
    bindGlobalEvents();
    renderCookieBanner();

    // Performans: SDK sadece mevcut kullanıcı, robot sayfası veya Google yönlendirme dönüşünde yüklenir
    var hasRedirectPending = false;
    try { hasRedirectPending = sessionStorage.getItem(REDIRECT_FLAG_KEY) === "1"; } catch (_) {}
    if (root.KPRFirebase) {
      bindAuthListenerOnce();
    } else if (getAuthHint() || hasRedirectPending) {
      var loadIdle = function () { ensureFirebaseLoaded().catch(function () {}); };
      if (typeof root.requestIdleCallback === "function") {
        root.requestIdleCallback(loadIdle, { timeout: 1200 });
      } else {
        setTimeout(loadIdle, 400);
      }
    }
  }

  root.KPRMember = {
    LEGAL_CONSENT_VERSION: LEGAL_CONSENT_VERSION,
    OFFICIAL_KPSS_CYCLES: OFFICIAL_KPSS_CYCLES,
    OFFICIAL_EKPSS_CYCLES: OFFICIAL_EKPSS_CYCLES,
    resolveEffectiveEduForKpss: resolveEffectiveEduForKpss,
    extractYearFromIso: extractYearFromIso,
    resolveKpssDateForEduYear: resolveKpssDateForEduYear,
    resolveEkpssDateForYear: resolveEkpssDateForYear,
    getKpssCycleMeta: getKpssCycleMeta,
    buildKpssYearOptionsHtml: buildKpssYearOptionsHtml,
    buildEkpssYearOptionsHtml: buildEkpssYearOptionsHtml,
    openAuthModal: openAuthModal,
    openAccountModal: openAccountModal,
    openInboxModal: function () { openAccountModal("inbox"); },
    openSupportModal: function () { openAccountModal("support"); },
    openQuickRobotProfileModal: openQuickRobotProfileModal,
    openCookiePrefsModal: openCookiePrefsModal,
    getCookieConsent: getCookieConsent,
    getMissingRobotProfileFields: getMissingRobotProfileFields,
    hasValidLegalConsent: hasValidLegalConsent,
    ensureFirebaseLoaded: ensureFirebaseLoaded
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})(typeof window !== "undefined" ? window : this);
