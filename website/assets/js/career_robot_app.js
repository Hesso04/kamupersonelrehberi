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
  const MAX_SHORTLIST = 30;
  const PAGE_SIZE = 24;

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
      kpss_exam_date: "2026-07-19",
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
      kpss_exam_date: "2026-09-06",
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
      kpss_exam_date: "2026-07-19",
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
      yds_score: null,
      certificates_text: "",
      cert_osym_codes: [],
      has_6225_transcript_exemption: false,
      birth_year: 1998,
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
      telegram_chat_id: "",
      notif_high: true,
      notif_weekly: true,
      notif_expiry: true,
      last_seen_job_ids: [],
      onboarding_completed: false
    };
  }

  const STATE = {
    flag: {
      enabled: false,
      allow_guest: true,
      require_email_verification: false,
      paywall_enabled: false,
      checkout_url: "",
      maintenance_message: "Kamu Atama ve Kariyer Rehber Robotu şu anda geliştirme ve test aşamasındadır."
    },
    isPatronPreview: false,
    fbUser: null,
    memberRecord: null,
    cloudFetchFailed: false,
    authMode: "login",
    profile: createDefaultProfile(),
    jobs: [],
    placements: [],
    osymCodes: [],
    osymMap: {},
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

  function getEnt() {
    return root.KPRCareerEntitlements || root.KPREntitlements || null;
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
        profile_json: p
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
          saveLocalProfile();
        } else if (STATE.profile.onboarding_completed) {
          await syncProfileToCloud(false);
        }
      } else {
        // Gerçekten yeni kayıt (fetchMemberRecord hata atmadan null döndü)
        if (STATE.profile.onboarding_completed) {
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
    const subBtn = document.getElementById("auth-submit-btn");
    if (lBtn) lBtn.classList.toggle("active", STATE.authMode === "login");
    if (sBtn) sBtn.classList.toggle("active", STATE.authMode === "signup");
    if (nameWrap) nameWrap.style.display = STATE.authMode === "signup" ? "block" : "none";
    if (subBtn) subBtn.textContent = STATE.authMode === "signup" ? "Ücretsiz Hesap Oluştur" : "Giriş Yap";
  }

  function setAuthMsg(text, type = "err") {
    const el = document.getElementById("auth-msg-box");
    if (!el) return;
    el.className = "auth-msg-box " + type;
    el.textContent = text;
  }

  function requireKvkkChecked() {
    const chk = document.getElementById("kvkk-consent-chk");
    if (chk && !chk.checked) {
      setAuthMsg("Devam etmek için KVKK Aydınlatma Metni açık rıza kutucuğunu işaretleyin.");
      chk.focus();
      return false;
    }
    return true;
  }

  async function robotGoogleSignIn() {
    if (!requireKvkkChecked()) return;
    if (!root.KPRFirebase) { setAuthMsg("Firebase bağlantısı hazır değil."); return; }
    try {
      await root.KPRFirebase.signInWithGoogle();
      closeModal("auth-modal");
      showToast("Google hesabınızla bağlandınız ✓");
    } catch (e) {
      setAuthMsg(root.KPRFirebase.translateFirebaseError ? root.KPRFirebase.translateFirebaseError(e) : (e.message || "Giriş hatası"));
    }
  }

  async function robotHandleAuthSubmit(ev) {
    ev.preventDefault();
    if (STATE.authMode === "signup" && !requireKvkkChecked()) return;
    if (!root.KPRFirebase) { setAuthMsg("Firebase bağlantısı hazır değil."); return; }
    const email = (document.getElementById("auth-email")?.value || "").trim();
    const pass = document.getElementById("auth-password")?.value || "";
    const fullName = (document.getElementById("auth-fullname")?.value || "").trim();
    const btn = document.getElementById("auth-submit-btn");
    if (btn) btn.disabled = true;
    try {
      if (STATE.authMode === "signup") {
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
      setAuthMsg(e.message || "Sıfırlama maili gönderilemedi.");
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
          const gen = p.education_level === "lisans" ? "4001" : (p.education_level === "onlisans" ? "3001" : "2001");
          p.dept_osym_codes = Array.from(new Set([gen].concat(mapped)));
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
      if (g("wiz-kpss-date")) p.kpss_exam_date = g("wiz-kpss-date").value || "";
      if (g("wiz-yds-inp")) p.yds_score = parseScore("wiz-yds-inp");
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
    }
    saveLocalProfile();
    updateWizardLivePreview();
  }

  function wizSelectEdu(edu) {
    wizSyncCurrentStepInputs();
    STATE.profile.education_level = edu;
    const gen = edu === "lisans" ? "4001" : (edu === "onlisans" ? "3001" : "2001");
    const mapped = root.KPRCareerEngine
      ? root.KPRCareerEngine.mapTextToOsymCodes(STATE.profile.department_text, edu, "mezuniyet", STATE.osymCodes)
      : [];
    STATE.profile.dept_osym_codes = Array.from(new Set([gen].concat(mapped)));
    saveLocalProfile();
    renderWizard();
  }

  function wizSelectGrad(grad) {
    wizSyncCurrentStepInputs();
    STATE.profile.graduation_status = grad;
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
    const ev = root.KPRCareerEngine.evaluateAll(STATE.profile, STATE.jobs, STATE.placements, STATE.osymCodes);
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
        `<div class="robot-field"><label for="wiz-dept-inp">Mezun Olunan / Okunan Bölüm</label>` +
          `<input type="text" id="wiz-dept-inp" class="robot-input" value="${escHtml(p.department_text)}" placeholder="Örn: İşletme, Hemşirelik, Bilgisayar Mühendisliği, Adalet, Elektrik..." oninput="wizSyncCurrentStepInputs()"></div>` +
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
      const recKey = activeScoreKeyForEdu(p.education_level);
      body.innerHTML =
        `<h2 class="wiz-step-title">2. KPSS Puanların ve YDS</h2>` +
        `<p class="wiz-step-desc">KPSS puanın yoksa boş bırakabilirsin — sistem seni otomatik olarak <strong>KPSS'siz / İŞKUR Kura</strong> ilanlarına ve hazırlık yol haritasına yönlendirir.</p>` +
        `<div class="profile-edit-grid-3">` +
          `<div class="robot-field"><label for="wiz-kpss-p3">KPSS P3 (Lisans) ${recKey === "P3" ? "★" : ""}</label><input type="number" step="0.01" min="40" max="100" id="wiz-kpss-p3" class="robot-input" value="${p.kpss_scores.P3 ?? ""}" placeholder="Örn: 82.40" oninput="wizSyncCurrentStepInputs()"></div>` +
          `<div class="robot-field"><label for="wiz-kpss-p93">KPSS P93 (Ön Lisans) ${recKey === "P93" ? "★" : ""}</label><input type="number" step="0.01" min="40" max="100" id="wiz-kpss-p93" class="robot-input" value="${p.kpss_scores.P93 ?? ""}" placeholder="Örn: 78.50" oninput="wizSyncCurrentStepInputs()"></div>` +
          `<div class="robot-field"><label for="wiz-kpss-p94">KPSS P94 (Lise) ${recKey === "P94" ? "★" : ""}</label><input type="number" step="0.01" min="40" max="100" id="wiz-kpss-p94" class="robot-input" value="${p.kpss_scores.P94 ?? ""}" placeholder="Örn: 75.00" oninput="wizSyncCurrentStepInputs()"></div>` +
        `</div>` +
        `<div class="profile-edit-grid">` +
          `<div class="robot-field"><label for="wiz-kpss-date">KPSS Sınav Tarihi (2 Yıllık Geçerlilik İçin)</label><input type="date" id="wiz-kpss-date" class="robot-input" value="${escHtml(p.kpss_exam_date)}" oninput="wizSyncCurrentStepInputs()"></div>` +
          `<div class="robot-field"><label for="wiz-yds-inp">YDS / YÖKDİL Puanı (0–100, Opsiyonel)</label><input type="number" step="0.5" min="0" max="100" id="wiz-yds-inp" class="robot-input" value="${p.yds_score ?? ""}" placeholder="Örn: 70" oninput="wizSyncCurrentStepInputs()"></div>` +
        `</div>`;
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
          `<div class="robot-field"><label for="wiz-birth-inp">Doğum Yılı</label><input type="number" min="1965" max="2010" id="wiz-birth-inp" class="robot-input" value="${p.birth_year ?? ""}" oninput="wizSyncCurrentStepInputs()"></div>` +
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
      body.innerHTML =
        `<h2 class="wiz-step-title">4. Şehir ve Alım Kanalı Tercihlerin</h2>` +
        `<p class="wiz-step-desc">Hangi şehirleri ve kamu alım kanallarını incelemek istediğini belirle; analizi anında başlatalım.</p>` +
        `<div class="robot-field"><label for="wiz-cities-inp">Öncelikli Şehirler (virgülle ayırın)</label>` +
          `<input type="text" id="wiz-cities-inp" class="robot-input" value="${escHtml((p.preferred_cities || ["Türkiye Geneli"]).join(", "))}" placeholder="Türkiye Geneli veya Ankara, İstanbul, İzmir" oninput="wizSyncCurrentStepInputs()"></div>` +
        `<div class="checkbox-stack">` +
          `<label class="checkbox-row"><input type="checkbox" id="wiz-open-4b" ${p.open_to_4b !== false ? "checked" : ""} onchange="wizSyncCurrentStepInputs()"><span><strong>4/B Sözleşmeli Personel</strong> alımlarını dahil et</span></label>` +
          `<label class="checkbox-row"><input type="checkbox" id="wiz-open-iskur" ${p.open_to_iskur !== false ? "checked" : ""} onchange="wizSyncCurrentStepInputs()"><span><strong>İŞKUR Sürekli İşçi / KPSS'siz Kura</strong> ilanlarını dahil et</span></label>` +
          `<label class="checkbox-row"><input type="checkbox" id="wiz-open-askeri" ${p.open_to_askeri !== false ? "checked" : ""} onchange="wizSyncCurrentStepInputs()"><span><strong>Askeri / Emniyet / Jandarma</strong> ilanlarını dahil et</span></label>` +
        `</div>`;
    }

    foot.innerHTML =
      `<button type="button" class="btn-robot-secondary" ${STATE.wizStep === 0 ? "disabled" : ""} onclick="wizPrevStep()">← Geri</button>` +
      `<div style="display:flex;gap:8px;flex-wrap:wrap;">` +
        (STATE.wizStep < 3
          ? `<button type="button" class="btn-robot-secondary" onclick="wizFinish()">Hemen Analizi Gör</button><button type="button" class="btn-robot-primary" onclick="wizNextStep()">Sonraki Adım →</button>`
          : `<button type="button" class="btn-robot-primary" onclick="wizFinish()">Kişisel Atama Analizini Başlat →</button>`) +
      `</div>`;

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
    const loginBtn = document.getElementById("robot-login-cta");
    const logoutBtn = document.getElementById("robot-logout-btn");

    const isDash = STATE.profile.onboarding_completed && Boolean(STATE.evalResult);
    if (personaSel) personaSel.style.display = isDash ? "inline-flex" : "none";
    if (editBtn) editBtn.style.display = isDash ? "inline-flex" : "none";
    if (slBtn) slBtn.style.display = isDash ? "inline-flex" : "none";
    if (printBtn) printBtn.style.display = isDash ? "inline-flex" : "none";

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

  function onCmdPersonaChange(val) {
    const sel = document.getElementById("cmd-persona-sel");
    if (sel) sel.value = "";
    if (!val) return;
    if (val === "__wizard__") {
      restartOnboarding();
      return;
    }
    applyQuickPersona(val);
  }

  function renderWorkspace() {
    hideAllViews();
    const previewBanner = document.getElementById("patron-preview-banner");
    const verifyBanner = document.getElementById("email-verify-banner");
    if (previewBanner) {
      const showPrev = (STATE.isPatronPreview && !STATE.flag.enabled) && !STATE.dismissedBanners["patron-preview-banner"];
      previewBanner.style.display = showPrev ? "flex" : "none";
    }
    if (verifyBanner) verifyBanner.style.display = "none";

    // 1. Pasif / Bakım modu (Yönetici önizlemesi hariç)
    if (!STATE.flag.enabled && !STATE.isPatronPreview) {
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
    renderDashboard();
    updateCommandBar();
  }

  function reEvaluateAndRender() {
    if (!root.KPRCareerEngine) return;
    STATE.evalResult = root.KPRCareerEngine.evaluateAll(STATE.profile, STATE.jobs, STATE.placements, STATE.osymCodes);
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
    setTxt("kpi-shortlist-sub", `${STATE.shortlist.length}/${MAX_SHORTLIST} slot • Karşılaştır`);

    // Sekme sayaç rozetleri
    setTxt("badge-matches", visibleActive.length);
    setTxt("badge-nearmiss", ev.near_miss_jobs.length);
    setTxt("badge-eliminated", ev.eliminated_jobs.length);
    setTxt("badge-history", ev.historical_matches.length);

    renderWorkbench();
    renderActiveMatchesTab();
    renderNearMissTab();
    renderEliminatedTab();
    renderHistoricalTab();
    renderRoadmapTab();
    updateShortlistBadges();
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
    const shortLbl = info ? `${code} ${info.title.slice(0, 22)}` : String(code);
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
    if (m.is_4b) return `<span class="ms-pill ms-info">657/4-B</span>`;
    return `<span class="status-pill">KPSS B</span>`;
  }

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

  function renderMatchCardV2(m, mode = "active") {
    const jid = String(m.job_id || m.id);
    const inShortlist = STATE.shortlist.some((x) => String(x.job_id) === jid);
    const chkObj = STATE.checklists[jid] || {};
    const chkDone = CHECKLIST_ITEMS.filter((it) => chkObj[it.key]).length;
    const urgHtml = formatUrgencyBadge(m);
    const scoreCls = scoreBandClass(m.band);
    const scoreLabel = mode === "nearmiss"
      ? `Kıl Payı • Potansiyel %${m.potential_score ?? m.score}`
      : `${m.band} • %${m.score}`;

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
    const portalDetailUrl = m.job_id ? `/?ilan=${encodeURIComponent(m.job_id)}` : rawUrl;
    const dateTxt = m.is_upcoming
      ? `Başlangıç: ${m.start_date_str || m.application_start_date || "Yakında"}`
      : `Son: ${m.end_date_str || m.application_end_date || "Kılavuzda"}`;

    return (
      `<article class="match-card-v2">` +
        `<div class="match-card-top">` +
          `<div class="match-card-head-left">` +
            `<div class="match-eyebrow-row">` +
              `<span class="match-inst">${escHtml(m.institution)}</span>` +
              formatTrackBadge(m) +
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
        `</div>` +
        (stripChecks ? `<div class="breakdown-strip">${stripChecks}</div>` : "") +
        (missingHtml ? `<div class="breakdown-strip">${missingHtml}</div>` : "") +
        `<details class="match-accordion">` +
          `<summary>Uygunluk Analizi &amp; Kural Kırılımı (${checks.length} kriter)</summary>` +
          `<div class="checks-detail-list">${detailRows}</div>` +
          (m.is_4b ? `<div class="card-4b-note"><strong>657/4-B Bilgilendirme:</strong> Sözleşmeli pozisyona atanıp istifa edilmesi halinde 1 yıl başka 4/B pozisyona atanamama kuralı geçerlidir (unvan değişikliği hariç).</div>` : "") +
        `</details>` +
        `<div class="match-actions-bar">` +
          `<div class="match-actions-left">` +
            `<button type="button" class="btn-robot-secondary btn-sm ${inShortlist ? "btn-shortlist-active" : ""}" onclick="toggleShortlistJob('${escHtml(jid)}')">${inShortlist ? "★ Sepette" : "☆ Sepet"}</button>` +
            `<button type="button" class="btn-robot-secondary btn-sm" onclick="openChecklistModal('${escHtml(jid)}')">📋 Evrak (${chkDone}/6)</button>` +
            (mode === "active" ? `<button type="button" class="btn-robot-secondary btn-sm" onclick="hideMatchJob('${escHtml(jid)}')" title="Bu ilanı listeden gizle">Gizle</button>` : "") +
          `</div>` +
          `<div class="match-actions-right">` +
            (portalDetailUrl ? `<a href="${escHtml(portalDetailUrl)}" target="_blank" rel="noopener noreferrer" class="btn-robot-primary btn-sm">İlan &amp; Kılavuz ↗</a>` : "") +
            `<button type="button" class="btn-robot-secondary btn-sm" onclick="openFeedbackModal('${escHtml(jid)}')" title="Eşleşme hatası bildir">Bildir</button>` +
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

    const visible = filtered.slice(0, STATE.matchVisibleCount);
    const metaBar = document.getElementById("matches-meta-bar");
    if (metaBar) {
      metaBar.innerHTML =
        `<span><strong>${filtered.length}</strong> ilandan <strong>${visible.length}</strong> tanesi gösteriliyor</span>` +
        `<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">` +
          (hiddenActiveCnt > 0 ? `<button type="button" class="text-link-btn" style="min-height:auto;padding:2px 4px;font-size:12px;" onclick="restoreAllHiddenJobs()">Gizlenen (${hiddenActiveCnt}) • Geri Göster</button>` : "") +
          (STATE.matchFilter !== "all" || q ? `<button type="button" class="text-link-btn" style="min-height:auto;padding:2px 4px;font-size:12px;" onclick="document.getElementById('match-search-inp').value='';setMatchFilter('all')">Filtreyi Temizle</button>` : "") +
        `</div>`;
    }

    const listEl = document.getElementById("active-matches-list");
    if (listEl) {
      listEl.innerHTML = visible.length
        ? visible.map((m) => renderMatchCardV2(m, "active")).join("")
        : `<div class="robot-state-card" style="margin:12px auto;"><h3>Bu filtreye uyan aktif ilan bulunamadı</h3><p class="state-card-desc">Filtreleri temizleyebilir, <strong>Kıl Payı &amp; Simülatör</strong> veya <strong>Neden Elendi?</strong> sekmesinden diğer ilanları inceleyebilirsin.</p></div>`;
    }

    const moreWrap = document.getElementById("matches-load-more-wrap");
    const moreBtn = document.getElementById("matches-load-more-btn");
    if (moreWrap && moreBtn) {
      const rem = filtered.length - visible.length;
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
      STATE.osymCodes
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

    const ent = getEnt();
    const canSeeNear = ent ? ent.canAccess("near_miss_details", STATE.memberRecord, STATE.flag, getGuestAiUsed()) : { allowed: true };

    const grid = document.getElementById("cert-impact-grid");
    if (grid) {
      const roi = ev.cert_impact_summary || [];
      if (!roi.length) {
        grid.innerHTML = `<div class="profile-section-card" style="grid-column:1/-1;margin:0;color:var(--text-secondary);">Eksik belge kaynaklı kaçan ek ilan görünmüyor.</div>`;
      } else {
        const shown = canSeeNear.allowed ? roi : roi.slice(0, 2);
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
        ).join("") + (!canSeeNear.allowed && ent ? `<div style="grid-column:1/-1;">${ent.buildUpgradeCalloutHtml(canSeeNear.reason, STATE.flag)}</div>` : "");
      }
    }

    const listEl = document.getElementById("near-miss-list");
    if (listEl) {
      const items = ev.near_miss_jobs || [];
      if (!items.length) {
        listEl.innerHTML = `<div class="robot-state-card" style="margin:12px auto;"><h3>Kıl payı kaçan ilan bulunmuyor</h3><p class="state-card-desc">Yukarıdaki What-If Simülatörü ile puan artışının etkisini test edebilirsin.</p></div>`;
      } else {
        const shown = canSeeNear.allowed ? items.slice(0, 40) : items.slice(0, 3);
        listEl.innerHTML = shown.map((m) => renderMatchCardV2(m, "nearmiss")).join("") +
          (!canSeeNear.allowed && ent ? ent.buildUpgradeCalloutHtml(canSeeNear.reason, STATE.flag) : "");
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

    listEl.innerHTML = filtered.slice(0, 50).map((m) => {
      const checks = (m.checks || []).map((ch) => {
        const cls = ch.state === "PASS" ? "ms-pass" : (ch.state === "WARN" ? "ms-warn" : "ms-fail");
        const tag = ch.state === "PASS" ? "UYGUN" : (ch.state === "WARN" ? "UYARI" : "ENGEL");
        return `<div class="check-detail-row"><span class="check-state-tag ${cls}">${tag}</span><div><strong>${escHtml(ch.label)}:</strong> ${escHtml(ch.detail)}</div></div>`;
      }).join("");
      return (
        `<article class="match-card-v2">` +
          `<div class="match-card-top">` +
            `<div class="match-card-head-left">` +
              `<div class="match-eyebrow-row"><span class="match-inst">${escHtml(m.institution)}</span><span class="status-pill">${escHtml(m.track || "")}</span></div>` +
              `<h3 class="match-title">${escHtml(m.title || m.position)}</h3>` +
            `</div>` +
            `<div class="match-score-box"><span class="ms-pill ms-fail">✕ Elendi</span></div>` +
          `</div>` +
          `<div style="margin:6px 0 10px;"><span class="ms-pill ms-fail">Ana Engel: ${escHtml(m.primary_blocker || (m.blockers || [])[0] || "Şart uyumsuzluğu")}</span></div>` +
          `<details class="match-accordion"><summary>Tüm Kural Denetimi (${(m.checks || []).length} madde)</summary><div class="checks-detail-list">${checks}</div></details>` +
        `</article>`
      );
    }).join("");
  }

  /* =====================================================================
     SEKME 4: GEÇMİŞ TABAN PUANLAR
     ===================================================================== */
  function renderHistoricalTab() {
    const ev = STATE.evalResult;
    const listEl = document.getElementById("historical-matches-list");
    if (!ev || !listEl) return;

    const q = (document.getElementById("hist-search-inp")?.value || "").toLocaleLowerCase("tr-TR").trim();
    const chFilter = document.getElementById("hist-type-sel")?.value || "all";
    const items = (ev.historical_matches || []).filter((h) => {
      if (chFilter !== "all" && h.channel !== chFilter) return false;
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
      const cls = scoreBandClass(h.band);
      const userSc = ev.user_score;
      const minSc = h.min_score;
      const deltaTxt = (userSc !== null && minSc != null)
        ? `Sen: <strong>${userSc.toFixed(2)}</strong> vs Taban: <strong>${Number(minSc).toFixed(2)}</strong> (${(userSc - minSc) >= 0 ? "+" : ""}${(userSc - minSc).toFixed(2)})`
        : (minSc != null ? `Taban Puan: <strong>${Number(minSc).toFixed(2)}</strong>` : "KPSS'siz / Kura Yerleştirmesi");
      const codeChips = (h.required_dept_codes || []).concat(h.required_cert_codes || []).map((c) => renderOsymCodeChip(c)).join(" ");

      return (
        `<article class="match-card-v2">` +
          `<div class="match-card-top">` +
            `<div class="match-card-head-left">` +
              `<div class="match-eyebrow-row"><span class="match-inst">${escHtml(h.institution)}</span><span class="status-pill">${escHtml(h.period || "2025")}</span></div>` +
              `<h3 class="match-title">${escHtml(h.title)}</h3>` +
            `</div>` +
            `<div class="match-score-box"><span class="score-ring-pill ${cls}">${escHtml(h.band)} (%${h.score})</span></div>` +
          `</div>` +
          `<div class="match-meta-row"><span>📍 ${escHtml(h.city || "Türkiye Geneli")}</span><span>👥 ${escHtml(h.quota ? h.quota + " Kadro" : "-")}</span><span>📌 ${escHtml(h.score_type || "")}</span></div>` +
          `<div class="score-delta-meter">${deltaTxt}</div>` +
          (codeChips ? `<div class="osym-chip-list" style="margin-top:8px;">${codeChips}</div>` : "") +
        `</article>`
      );
    }).join("");
  }

  /* =====================================================================
     SEKME 5: YOL HARİTASI & AI DANIŞMAN
     ===================================================================== */
  function renderRoadmapTab() {
    const ev = STATE.evalResult;
    if (!ev) return;

    // 1. KPSS Geçerlilik Çubuğu
    const ks = ev.kpss_status || {};
    const hl = document.getElementById("rm-kpss-headline");
    const bar = document.getElementById("rm-kpss-bar");
    const sub = document.getElementById("rm-kpss-sub");
    if (hl) hl.textContent = ks.label || "-";
    if (bar) {
      let pct = 0;
      if (ks.code === "VALID" || ks.code === "EXPIRING_SOON") {
        pct = Math.max(5, Math.min(100, Math.round(((ks.days_left || 0) / 730) * 100)));
      } else if (ks.code === "ASSUMED_VALID_NO_DATE") {
        pct = 75;
      }
      bar.style.width = pct + "%";
      bar.style.background = ks.code === "EXPIRED" ? "#B91C1C" : (ks.code === "EXPIRING_SOON" ? "#B45309" : "var(--brand-navy)");
    }
    if (sub) {
      sub.textContent = ks.warning || (ks.expires_on ? `Tahmini bitiş: ${ks.expires_on} (2 yıllık ÖSYM geçerlilik penceresi)` : "KPSS sınav tarihinizi profilinizden girerek kesin geri sayım başlatabilirsiniz.");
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
        text: `Merhaba! Profilin analiz edildi: ${ev.active_matches.length} uygun aktif ilan, ${ev.near_miss_jobs.length} kıl payı fırsat ve ${ev.historical_matches.length} geçmiş taban kaydı tespit edildi. Aşağıdaki hızlı sorulardan birine tıklayabilir veya puan/belge simülasyonu sorabilirsin.`
      });
    }
    renderAdvisorLog();
  }

  function updateAdvisorQuotaBadge() {
    const badge = document.getElementById("advisor-quota-badge");
    if (!badge) return;
    const ent = getEnt();
    if (!ent) { badge.textContent = "Açık"; return; }
    const q = ent.getQuotaStatus(STATE.memberRecord, STATE.flag, getGuestAiUsed());
    if (!STATE.flag.paywall_enabled) {
      badge.textContent = "Ücretsiz Erişim";
    } else if (!STATE.fbUser) {
      badge.textContent = `Misafir Önizleme: ${q.remaining}/${ent.GUEST_AI_QUOTA || 3}`;
    } else {
      badge.textContent = `Plan: ${String(q.tier || "free").toUpperCase()} • Kalan: ${q.remaining}`;
    }
  }

  function renderAdvisorLog() {
    const log = document.getElementById("advisor-log");
    if (!log) return;
    log.innerHTML = STATE.advisorMessages.map((m) =>
      `<div class="adv-msg ${m.role === "user" ? "user" : "bot"}">${escHtml(m.text).replace(/\n/g, "<br>")}</div>`
    ).join("");
    log.scrollTop = log.scrollHeight;
  }

  function buildLocalCounselorReply(question) {
    const q = question.toLocaleLowerCase("tr-TR");
    const ev = STATE.evalResult;
    if (!ev) return "Önce profilinizi tamamlayın.";

    // "Puanım +3 artsa" simülasyonu
    const mPlus = q.match(/\+\s*(\d+(?:[.,]\d+)?)/);
    if (mPlus && root.KPRCareerEngine) {
      const delta = Math.min(15, parseFloat(mPlus[1].replace(",", ".")) || 3);
      const sim = root.KPRCareerEngine.simulateWhatIf(STATE.profile, delta, [], STATE.jobs, STATE.placements, STATE.osymCodes);
      return `Puanın +${delta} artarsa:\n• +${sim.delta.active_diff} yeni aktif ilan (toplam ${sim.simulated.active_count})\n• +${sim.delta.high_diff} yeni yüksek uyum (toplam ${sim.simulated.high_count})\n• +${sim.delta.historical_diff} yeni geçmiş merkezi kadro açılıyor.\nDetaylı inceleme için 'Kıl Payı & Simülatör' sekmesini kullanabilirsin.`;
    }

    if (q.includes("4/b") || q.includes("4b") || q.includes("ceza") || q.includes("istifa")) {
      return "657/4-B 1 Yıl Kuralı Özeti:\n• Sözleşmesini tek taraflı feshedenler 1 yıl süreyle başka 4/B pozisyonuna atanamaz.\n• İstisnalar: Unvan değişikliği (öğrenimle kazanılan üst/farklı unvana geçiş), eş/sağlık mazereti ile yer değişikliği yapılamaması, doğum ve askerlik.\n• Bu kısıt ÖSYM 4/A (kadrolu memurluk) ve İŞKUR 4/D işçi alımlarını ETKİLEMEZ.";
    }

    if (q.includes("sertifika") || q.includes("belge") || q.includes("getiri")) {
      const top = (ev.cert_impact_summary || []).slice(0, 3);
      if (!top.length) return "Mevcut profilinde eksik belge nedeniyle kaçan yüksek öncelikli ilan görünmüyor.";
      return "Senin için en yüksek getirili belgeler:\n" + top.map((c, i) => `${i + 1}) ${c.code} ${c.title}: +${c.unlocked_count} fırsat (~${c.weeks} hafta, ${c.source})`).join("\n");
    }

    if (q.includes("geçerlilik") || q.includes("gecerlilik") || q.includes("öncelik") || q.includes("oncelik")) {
      const first30 = (ev.roadmap?.steps_30d || [])[0] || "Aktif ilanların son başvuru tarihlerini kontrol et.";
      return `KPSS Durumun: ${ev.kpss_status.label}.\nSegmentin: ${ev.roadmap?.tier_title}.\nİlk öncelikli adım: ${first30}`;
    }

    if (q.includes("bilgisayar sertifikası aldım") || q.includes("6225 aldım")) {
      quickAddCertAndReeval("6225");
      return "6225 Bilgisayar İşletmenliği Sertifikası profiline eklendi ve tüm eşleşmeler yeniden hesaplandı ✓";
    }

    return `Profil özetin: ${ev.active_matches.length} uygun aktif ilan (${ev.urgency_summary?.critical_3d || 0} tanesi son 3 günde), ${ev.near_miss_jobs.length} kıl payı fırsat.\nSorabileceğin örnekler: "En yüksek getirili sertifika hangisi?", "4/B 1 yıl cezası istisnaları neler?", "Puanım +3 artsa ne değişir?"`;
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

    const ent = getEnt();
    if (ent && STATE.flag.paywall_enabled) {
      const access = ent.canAccess("unlimited_ai_chat", STATE.memberRecord, STATE.flag, getGuestAiUsed());
      if (!access.allowed) {
        STATE.advisorMessages.push({ role: "bot", text: access.reason || "AI danışman kotanız doldu." });
        renderAdvisorLog();
        showToast(access.reason || "Kota sınırına ulaşıldı.");
        return;
      }
    }

    if (STATE.fbUser && root.KPRFirebase && STATE.flag.paywall_enabled) {
      const qRes = await root.KPRFirebase.consumeAiQuota(STATE.fbUser, { paywall_enabled: true });
      if (!qRes.allowed) {
        if (qRes.blocked) {
          STATE.memberRecord = Object.assign({}, STATE.memberRecord || {}, { is_blocked: true });
          renderWorkspace();
          return;
        }
        STATE.advisorMessages.push({ role: "bot", text: qRes.error || "AI sohbet kotanız doldu." });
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
    const reply = buildLocalCounselorReply(q);
    STATE.advisorMessages.push({ role: "bot", text: reply });
    updateAdvisorQuotaBadge();
    renderAdvisorLog();
  }

  /* =====================================================================
     TERCİH SEPETİ (30 SLOT), YAN YANA KARŞILAŞTIRMA & EVRAK KONTROL LİSTESİ
     ===================================================================== */
  function updateShortlistBadges() {
    const cnt = STATE.shortlist.length;
    const setTxt = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = String(v); };
    setTxt("cmd-shortlist-count", cnt);
    setTxt("kpi-shortlist-cnt", cnt);
    setTxt("kpi-shortlist-sub", `${cnt}/${MAX_SHORTLIST} slot • Karşılaştır & Evrak`);
    setTxt("tray-shortlist-count", `${cnt} / ${MAX_SHORTLIST}`);
    setTxt("sl-tab-list-cnt", cnt);
    setTxt("sl-tab-cmp-cnt", STATE.compareIds.length);

    const tray = document.getElementById("shortlist-tray");
    const isDash = STATE.profile.onboarding_completed && Boolean(STATE.evalResult) && (STATE.flag.enabled || STATE.isPatronPreview);
    if (tray) tray.style.display = (isDash && cnt > 0) ? "block" : "none";
  }

  async function toggleShortlistJob(jobId) {
    const jid = String(jobId);
    const idx = STATE.shortlist.findIndex((x) => String(x.job_id) === jid);
    if (idx >= 0) {
      STATE.shortlist.splice(idx, 1);
      STATE.compareIds = STATE.compareIds.filter((id) => id !== jid);
      saveLocalShortlist();
      if (STATE.fbUser && root.KPRFirebase?.deleteShortlistItem) {
        root.KPRFirebase.deleteShortlistItem(jid, STATE.fbUser).catch(() => {});
      }
      showToast("İlan Tercih Sepetinden çıkarıldı.");
    } else {
      if (STATE.shortlist.length >= MAX_SHORTLIST) {
        showToast(`Tercih Sepetinde en fazla ${MAX_SHORTLIST} ilan tutabilirsiniz.`);
        return;
      }
      const m = findJobById(jid);
      const item = {
        job_id: jid,
        job_title: (m && (m.title || m.position)) || `İlan #${jid}`,
        institution: (m && m.institution) || "",
        deadline_date: (m && m.application_end_date) || "",
        status: "saved",
        notes: ""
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
      showToast("İlan Tercih Sepetine eklendi ★");
    }
    updateShortlistBadges();
    renderActiveMatchesTab();
    renderNearMissTab();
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
        showToast("Yan yana en fazla 3 ilan karşılaştırabilirsiniz.");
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
    STATE.shortlistTab = tab === "compare" ? "compare" : "list";
    document.getElementById("sl-tab-list")?.classList.toggle("active", STATE.shortlistTab === "list");
    document.getElementById("sl-tab-compare")?.classList.toggle("active", STATE.shortlistTab === "compare");
    const pList = document.getElementById("shortlist-panel-list");
    const pCmp = document.getElementById("shortlist-panel-compare");
    if (pList) pList.style.display = STATE.shortlistTab === "list" ? "block" : "none";
    if (pCmp) pCmp.style.display = STATE.shortlistTab === "compare" ? "block" : "none";
    renderShortlistModalContent();
  }

  function renderShortlistModalContent() {
    const listBox = document.getElementById("shortlist-panel-list");
    const cmpBox = document.getElementById("shortlist-panel-compare");
    updateShortlistBadges();

    if (listBox) {
      if (!STATE.shortlist.length) {
        listBox.innerHTML = `<div class="robot-state-card" style="margin:8px auto;"><h3>Tercih Sepetin Henüz Boş</h3><p class="state-card-desc">Beğendiğin ilanlardaki <strong>☆ Sepete Ekle</strong> butonuna basarak 30 kadroya kadar takip listesi ve yan yana karşılaştırma oluşturabilirsin.</p></div>`;
      } else {
        listBox.innerHTML = STATE.shortlist.map((item) => {
          const jid = String(item.job_id);
          const m = findJobById(jid);
          const inCmp = STATE.compareIds.includes(jid);
          const chkDone = CHECKLIST_ITEMS.filter((it) => (STATE.checklists[jid] || {})[it.key]).length;
          return (
            `<div class="shortlist-item-row">` +
              `<div style="flex:1 1 260px;min-width:0;">` +
                `<div class="match-inst">${escHtml(item.institution || (m && m.institution) || "")}</div>` +
                `<div style="font-weight:800;font-size:13.5px;margin:2px 0 4px;">${escHtml(item.job_title)}</div>` +
                `<div style="font-size:12px;color:var(--text-secondary);">Son: ${escHtml((m && m.end_date_str) || item.deadline_date || "Kılavuzda")} ${m ? `• Uyum: %${m.score}` : ""}</div>` +
                `<input type="text" class="robot-input shortlist-note-inp" value="${escHtml(item.notes || "")}" placeholder="Kişisel not ekle (örn: Mülakat tarihi, eksik belge)..." onchange="updateShortlistNotes('${escHtml(jid)}', this.value)">` +
              `</div>` +
              `<div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">` +
                `<select class="robot-select" style="width:auto;min-height:36px;padding:4px 8px;font-size:12px;" onchange="updateShortlistStatus('${escHtml(jid)}', this.value)">` +
                  `<option value="saved" ${item.status === "saved" ? "selected" : ""}>İncelenecek</option>` +
                  `<option value="applied" ${item.status === "applied" ? "selected" : ""}>Başvuruldu</option>` +
                  `<option value="interview" ${item.status === "interview" ? "selected" : ""}>Mülakat / Süreçte</option>` +
                  `<option value="archived" ${item.status === "archived" ? "selected" : ""}>Arşiv</option>` +
                `</select>` +
                `<button type="button" class="btn-robot-secondary btn-sm ${inCmp ? "btn-shortlist-active" : ""}" onclick="toggleCompareSelect('${escHtml(jid)}')">${inCmp ? "✓ Karşılaştırmada" : "Karşılaştır"}</button>` +
                `<button type="button" class="btn-robot-secondary btn-sm" onclick="openChecklistModal('${escHtml(jid)}')">📋 ${chkDone}/6</button>` +
                `<button type="button" class="btn-robot-danger btn-sm" onclick="toggleShortlistJob('${escHtml(jid)}')">Çıkar</button>` +
              `</div>` +
            `</div>`
          );
        }).join("");
      }
    }

    if (cmpBox) {
      const picked = STATE.compareIds.map((id) => findJobById(id)).filter(Boolean);
      if (picked.length < 2) {
        cmpBox.innerHTML = `<div class="robot-state-card" style="margin:8px auto;"><h3>Karşılaştırma İçin En Az 2 İlan Seçin</h3><p class="state-card-desc">Tercih Listem sekmesinden 2 veya 3 ilanı <strong>Karşılaştır</strong> olarak işaretleyin.</p></div>`;
      } else {
        const rows = [
          { lbl: "Kurum", fn: (m) => m.institution || "-" },
          { lbl: "Uyum & Bant", fn: (m) => `${m.band} (%${m.score})` },
          { lbl: "Statü / Kulvar", fn: (m) => (m.is_4b ? "657/4-B Sözleşmeli" : (m.is_kpss_free ? "KPSS'siz / Kura" : m.track || "Kamu")) },
          { lbl: "Şehir", fn: (m) => m.city || "Türkiye Geneli" },
          { lbl: "Kontenjan", fn: (m) => m.quota_display || (m.total_positions ? `${m.total_positions} Kişi` : "Kılavuzda") },
          { lbl: "Son Başvuru", fn: (m) => m.end_date_str || m.application_end_date || "Kılavuzda" },
          { lbl: "4/B 1 Yıl Riski", fn: (m) => m.is_4b ? "⚠️ 1 yıl fesih kuralı geçerli" : "✓ 4/B kısıtı yok" },
          { lbl: "Özet Kırılım", fn: (m) => (m.checks || []).map((c) => `${c.state === "PASS" ? "✓" : (c.state === "WARN" ? "!" : "✕")} ${c.label}`).join(" • ") }
        ];
        cmpBox.innerHTML =
          `<div class="compare-table-wrap"><table class="compare-table"><thead><tr><th>Kriter</th>` +
          picked.map((m) => `<th>${escHtml((m.title || m.institution || "").slice(0, 48))}</th>`).join("") +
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
    const cur = STATE.checklists[jid] || {};
    const done = CHECKLIST_ITEMS.filter((it) => cur[it.key]).length;
    const lbl = document.getElementById("checklist-progress-label");
    const bar = document.getElementById("checklist-progress-bar");
    const list = document.getElementById("checklist-items-list");
    if (lbl) lbl.textContent = `${done} / ${CHECKLIST_ITEMS.length} evrak hazır`;
    if (bar) bar.style.width = `${Math.round((done / CHECKLIST_ITEMS.length) * 100)}%`;
    if (list) {
      list.innerHTML = CHECKLIST_ITEMS.map((it) =>
        `<label class="checkbox-row"><input type="checkbox" ${cur[it.key] ? "checked" : ""} onchange="toggleChecklistItem('${escHtml(jid)}','${it.key}')"><span>${escHtml(it.label)}</span></label>`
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
  function openProfileModal() {
    const p = STATE.profile;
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
    setV("prof-kpss-date", p.kpss_exam_date || "");
    setV("prof-yds", p.yds_score ?? "");
    setC("prof-6225-transcript", p.has_6225_transcript_exemption);
    setV("prof-certs-text", p.certificates_text || "");
    setV("prof-birth", p.birth_year ?? "");
    setV("prof-gender", p.gender || "belirtilmedi");
    setV("prof-military", p.military_status || "muaf");
    setV("prof-4b-status", p.employment_4b_status || "");
    setV("prof-cities", (p.preferred_cities || ["Türkiye Geneli"]).join(", "));
    setC("prof-strict-city", Boolean(p.strict_city_only));
    setC("prof-open-kpss-a", p.open_to_kpss_a !== false);
    setC("prof-open-4b", p.open_to_4b !== false);
    setC("prof-open-iskur", p.open_to_iskur !== false);
    setC("prof-open-askeri", p.open_to_askeri !== false);
    setV("prof-telegram-id", p.telegram_chat_id || "");
    setC("prof-notif-high", p.notif_high !== false);
    setC("prof-notif-weekly", p.notif_weekly !== false);
    setC("prof-notif-expiry", p.notif_expiry !== false);

    const refEl = document.getElementById("prof-ref-code");
    if (refEl) refEl.textContent = (STATE.memberRecord && STATE.memberRecord.referral_code) || "MİSAFİR";
    const planEl = document.getElementById("prof-plan-badge");
    if (planEl) {
      const tier = (STATE.memberRecord && STATE.memberRecord.plan_tier) || "free";
      planEl.textContent = `${tier.toUpperCase()} Plan`;
    }
    const delBtn = document.getElementById("prof-delete-btn");
    if (delBtn) delBtn.style.display = STATE.fbUser ? "inline-flex" : "none";

    const msgBox = document.getElementById("profile-save-msg");
    if (msgBox) { msgBox.className = "auth-msg-box"; msgBox.textContent = ""; }

    onProfileEduChange();
    renderProfileCertChipsOnly();
    openModal("profile-modal");
  }

  function onProfileEduChange() {
    const edu = document.getElementById("prof-edu")?.value || "lisans";
    const grad = document.getElementById("prof-grad")?.value || "mezun";
    const wrap = document.getElementById("prof-prior-onlisans-wrap");
    if (wrap) wrap.style.display = (edu === "lisans" && grad === "ogrenci") ? "flex" : "none";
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
    p.kpss_exam_date = g("prof-kpss-date")?.value || "";
    p.yds_score = parseOptNum("prof-yds");
    p.has_6225_transcript_exemption = Boolean(g("prof-6225-transcript")?.checked);
    p.certificates_text = (g("prof-certs-text")?.value || "").trim();
    const by = parseInt(g("prof-birth")?.value || "", 10);
    p.birth_year = Number.isFinite(by) ? by : null;
    p.gender = g("prof-gender")?.value || "belirtilmedi";
    p.military_status = g("prof-military")?.value || "muaf";
    p.employment_4b_status = g("prof-4b-status")?.value || "";
    const cities = (g("prof-cities")?.value || "").split(",").map((s) => s.trim()).filter(Boolean);
    p.preferred_cities = cities.length ? cities : ["Türkiye Geneli"];
    p.strict_city_only = Boolean(g("prof-strict-city")?.checked) && p.preferred_cities[0] !== "Türkiye Geneli";
    p.open_to_kpss_a = Boolean(g("prof-open-kpss-a")?.checked);
    p.open_to_4b = Boolean(g("prof-open-4b")?.checked);
    p.open_to_iskur = Boolean(g("prof-open-iskur")?.checked);
    p.open_to_askeri = Boolean(g("prof-open-askeri")?.checked);
    p.telegram_chat_id = (g("prof-telegram-id")?.value || "").trim();
    p.notif_high = Boolean(g("prof-notif-high")?.checked);
    p.notif_weekly = Boolean(g("prof-notif-weekly")?.checked);
    p.notif_expiry = Boolean(g("prof-notif-expiry")?.checked);
    p.onboarding_completed = true;

    // Bölüm kodlarını yeni metinden tazele (kategori: "mezuniyet")
    if (root.KPRCareerEngine) {
      const gen = p.education_level === "lisans" ? "4001" : (p.education_level === "onlisans" ? "3001" : "2001");
      const mapped = root.KPRCareerEngine.mapTextToOsymCodes(p.department_text, p.education_level, "mezuniyet", STATE.osymCodes);
      p.dept_osym_codes = Array.from(new Set([gen].concat(mapped)));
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
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `kpr-kariyer-profili-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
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

    const p = STATE.profile;
    const todayTr = new Date().toLocaleDateString("tr-TR", { day: "2-digit", month: "long", year: "numeric" });
    const topMatches = (ev.active_matches || []).slice(0, 10);
    const slRows = STATE.shortlist.map((s) => {
      const m = findJobById(s.job_id);
      return `<tr><td>${escHtml(s.institution)}</td><td>${escHtml(s.job_title)}</td><td>${escHtml(s.status)}</td><td>${escHtml((m && m.end_date_str) || s.deadline_date || "-")}</td></tr>`;
    }).join("");

    const matchRows = topMatches.map((m) =>
      `<tr><td>${escHtml(m.institution)}</td><td>${escHtml((m.title || "").slice(0, 72))}</td><td>${escHtml(m.city || "Türkiye Geneli")}</td><td>${escHtml(m.band)} (%${m.score})</td><td>${escHtml(m.end_date_str || "Kılavuzda")}</td></tr>`
    ).join("");

    const roiRows = (ev.cert_impact_summary || []).slice(0, 5).map((c) =>
      `<tr><td>${escHtml(c.code)} — ${escHtml(c.title)}</td><td>+${c.unlocked_count} fırsat</td><td>~${c.weeks} hafta</td><td>${escHtml(c.source || "-")}</td></tr>`
    ).join("");

    box.innerHTML =
      `<h1>Kamu Personel Rehberi — Kişisel Atama &amp; Kariyer Dosyası</h1>` +
      `<div style="font-size:9.5pt;color:#475569;margin-bottom:10pt;">Rapor Tarihi: ${escHtml(todayTr)} • kamupersonelrehberiniz.me/kariyer-robotu/</div>` +
      `<h2>1. Aday Profili &amp; ÖSYM Özeti</h2>` +
      `<table><tbody>` +
        `<tr><th>Ad Soyad / Öğrenim</th><td>${escHtml(p.full_name || "Aday")} — ${escHtml(getEduLabel(ev.effective_education))} (${p.graduation_status === "ogrenci" ? "Öğrenci" : "Mezun"})</td></tr>` +
        `<tr><th>KPSS &amp; Geçerlilik</th><td>${ev.user_score !== null ? `${escHtml(ev.score_type)}: ${ev.user_score.toFixed(2)}` : "KPSS Yok / Kura"} — ${escHtml(ev.kpss_status.label)}</td></tr>` +
        `<tr><th>ÖSYM Kodları</th><td>${escHtml((ev.dept_osym_codes || []).concat(ev.cert_osym_codes || []).join(", ") || "-")}</td></tr>` +
        `<tr><th>Eşleşme Özeti</th><td>${ev.active_matches.length} Uygun İlan • ${ev.near_miss_jobs.length} Kıl Payı • ${ev.historical_matches.length} Geçmiş Taban • ${STATE.shortlist.length} Tercih Sepeti</td></tr>` +
      `</tbody></table>` +
      (slRows ? `<h2>2. Tercih Sepetim (${STATE.shortlist.length} Kadro)</h2><table><thead><tr><th>Kurum</th><th>Pozisyon</th><th>Durum</th><th>Son Tarih</th></tr></thead><tbody>${slRows}</tbody></table>` : "") +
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
     BAŞLATMA (INIT)
     ===================================================================== */
  async function initCareerRobotApp() {
    loadLocalProfile();
    loadLocalShortlist();
    loadLocalChecklists();
    loadLocalHiddenJobs();

    // Yönetici önizleme kontrolü
    try {
      const sp = new URLSearchParams(window.location.search);
      const exp = parseInt(localStorage.getItem("kpr_patron_preview_exp") || "0", 10);
      if (sp.get("preview") === "patron" && exp > Date.now()) {
        STATE.isPatronPreview = true;
      }
    } catch (_) {}

    // Özellik bayrağı + canlı verileri paralel yükle (Sıfır HTTP 400!)
    const fetchJson = async (url) => {
      try {
        const r = await fetch(url, { cache: "no-store" });
        return r.ok ? await r.json() : null;
      } catch (_) {
        return null;
      }
    };

    const [flagRes, jobsJson, osymJson, histJson] = await Promise.all([
      (root.KPRFirebase && typeof root.KPRFirebase.fetchRobotFeatureFlag === "function")
        ? root.KPRFirebase.fetchRobotFeatureFlag().catch(() => null)
        : Promise.resolve(null),
      fetchJson("/data/jobs.json"),
      fetchJson("/data/osym_codes.json"),
      fetchJson("/data/historical_placements.json")
    ]);

    if (flagRes && typeof flagRes === "object") {
      STATE.flag = Object.assign({}, STATE.flag, flagRes);
    }

    STATE.jobs = Array.isArray(jobsJson) ? jobsJson : (jobsJson && Array.isArray(jobsJson.jobs) ? jobsJson.jobs : []);
    STATE.osymCodes = Array.isArray(osymJson) ? osymJson : (osymJson && Array.isArray(osymJson.codes) ? osymJson.codes : []);
    STATE.placements = Array.isArray(histJson) ? histJson : (histJson && Array.isArray(histJson.placements) ? histJson.placements : []);

    STATE.osymMap = {};
    STATE.osymCodes.forEach((c) => { STATE.osymMap[String(c.code)] = c; });

    const tickerSum = document.getElementById("ticker-live-summary");
    if (tickerSum && STATE.jobs.length) {
      tickerSum.textContent = `${STATE.jobs.length} Tekil Aktif Kamu İlanı • ${STATE.osymCodes.length} ÖSYM Nitelik Kodu • 3-Durumlu Uygunluk & 4/B Analizi`;
    }

    if (STATE.profile.onboarding_completed && root.KPRCareerEngine) {
      STATE.evalResult = root.KPRCareerEngine.evaluateAll(STATE.profile, STATE.jobs, STATE.placements, STATE.osymCodes);
    }
    renderWorkspace();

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
  }

  // Global HTML onclick bağlantıları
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
    toggleShortlistJob,
    updateShortlistStatus,
    updateShortlistNotes,
    toggleCompareSelect,
    hideMatchJob,
    unhideMatchJob,
    restoreAllHiddenJobs,
    dismissBanner,
    onCmdPersonaChange,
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
    profToggleCert,
    saveProfileFromForm,
    copyReferralLink,
    exportProfileJson,
    restartOnboarding
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initCareerRobotApp);
  } else {
    initCareerRobotApp();
  }
})(window);
