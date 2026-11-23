/* ==========================================================================
   KAMU ATAMA VE KARİYER REHBER ROBOTU — SAAS UYGULAMA KONTROLCÜSÜ (v1.0)
   Supabase Auth + PostgREST RLS + Sohbet Onboarding + 5 Sekmeli Kariyer Paneli
   ========================================================================== */
(function () {
  "use strict";

  var PROFILE_LS_KEY = "kpr_career_profile_v1";
  var ENGINE = window.KPRCareerEngine;
  var FB = window.KPRFirebase;
  var ENT = window.KPREntitlements;

  var DATA = {
    jobs: [],
    placements: [],
    osymCodes: [],
    codeMap: {},
    evalResult: null
  };

  var STATE = {
    fbUser: null,
    memberRecord: null,
    featureFlag: { enabled: false, allow_guest: true, require_email_verification: false, maintenance_message: "" },
    isPatronPreview: false,
    guestMode: false,
    authMode: "login",
    profile: createDefaultProfile(),
    activeTab: "tab-matches",
    advisorMessages: [],
    chatHistory: []
  };

  function createDefaultProfile() {
    return {
      full_name: "",
      education_level: "lisans",
      graduation_status: "mezun",
      department_text: "",
      dept_osym_codes: ["4001"],
      kpss_scores: { P3: null, P93: null, P94: null },
      kpss_exam_date: "",
      yds_score: null,
      certificates_text: "",
      cert_osym_codes: [],
      birth_year: 1999,
      gender: "belirtilmedi",
      military_status: "muaf",
      preferred_cities: ["Türkiye Geneli"],
      preferred_institutions: [],
      open_to_4b: true,
      open_to_iskur: true,
      onboarding_completed: false,
      onboarding_step: 0,
      last_seen_job_ids: [],
      consent_accepted_at: null,
      consent_version: "v1.0",
      telegram_chat_id: "",
      notification_preferences: { instant_high_match: true, weekly_digest: true, kpss_expiry_reminder: true },
      referred_by: "",
      exam_profiles: {}
    };
  }

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function showToast(msg) {
    var el = document.getElementById("robot-toast");
    if (!el) return;
    el.textContent = msg;
    el.style.display = "block";
    clearTimeout(el._t);
    el._t = setTimeout(function () { el.style.display = "none"; }, 3400);
  }

  function scoreTypeForEdu(edu, grad) {
    var e = (edu || "lisans").toLowerCase();
    if (grad === "ogrenci") {
      if (e === "lisans") e = "onlisans";
      else if (e === "onlisans") e = "ortaogretim";
    }
    return e === "ortaogretim" ? "P94" : (e === "onlisans" ? "P93" : "P3");
  }

  function codeTitle(code) {
    return (DATA.codeMap[code] && DATA.codeMap[code].title) || code;
  }

  /* ========================================================================
     1. FIREBASE AUTH (GOOGLE + E-POSTA + DOĞRULAMA) & BULUT SENKRONİZASYONU
     ======================================================================== */
  function loadLocalState() {
    try {
      var pRaw = localStorage.getItem(PROFILE_LS_KEY);
      if (pRaw) STATE.profile = Object.assign(createDefaultProfile(), JSON.parse(pRaw));
      STATE.guestMode = localStorage.getItem("kpr_career_guest") === "1";
    } catch (e) {}
  }

  function saveLocalProfile() {
    try {
      localStorage.setItem(PROFILE_LS_KEY, JSON.stringify(STATE.profile));
    } catch (e) {}
  }

  async function syncProfileToCloud(silent) {
    saveLocalProfile();
    if (!STATE.fbUser || !FB) return false;
    try {
      var rec = await FB.upsertMemberRecord(STATE.fbUser, STATE.profile);
      if (rec) STATE.memberRecord = rec;
      if (!silent) showToast("Profil Firebase bulut hesabınıza kaydedildi.");
      return true;
    } catch (e) {
      return false;
    }
  }

  async function loadProfileFromCloud() {
    if (!STATE.fbUser || !FB) return;
    try {
      var rec = await FB.fetchMemberRecord(STATE.fbUser);
      if (rec) {
        STATE.memberRecord = rec;
        if (rec.profile_json && Object.keys(rec.profile_json).length) {
          STATE.profile = Object.assign(createDefaultProfile(), rec.profile_json);
          if (rec.telegram_chat_id) STATE.profile.telegram_chat_id = rec.telegram_chat_id;
          if (rec.notification_preferences) STATE.profile.notification_preferences = rec.notification_preferences;
          if (rec.consent_accepted_at) STATE.profile.consent_accepted_at = rec.consent_accepted_at;
          saveLocalProfile();
        } else if (STATE.profile.department_text || STATE.profile.onboarding_completed) {
          await syncProfileToCloud(true);
        }
      } else {
        if (!STATE.profile.full_name && STATE.fbUser.displayName) {
          STATE.profile.full_name = STATE.fbUser.displayName;
        }
        if (!STATE.profile.consent_accepted_at) {
          STATE.profile.consent_accepted_at = new Date().toISOString();
        }
        var refSaved = localStorage.getItem("kpr_referred_by");
        if (refSaved && !STATE.profile.referred_by) STATE.profile.referred_by = refSaved;
        await syncProfileToCloud(true);
      }
    } catch (e) {}
  }

  window.robotSwitchAuthMode = function (mode) {
    STATE.authMode = mode;
    document.getElementById("auth-tab-login").classList.toggle("active", mode === "login");
    document.getElementById("auth-tab-signup").classList.toggle("active", mode === "signup");
    document.getElementById("auth-submit-btn").textContent = mode === "signup" ? "Ücretsiz Hesap Oluştur" : "Giriş Yap";
    document.getElementById("auth-name-wrap").style.display = mode === "signup" ? "block" : "none";
    setAuthMsg("", "");
  };

  function setAuthMsg(type, txt) {
    var box = document.getElementById("auth-msg-box");
    if (!box) return;
    box.className = "auth-msg-box" + (type ? " " + type : "");
    box.textContent = txt || "";
  }

  function ensureConsentChecked() {
    var chk = document.getElementById("kvkk-consent-chk");
    if (chk && !chk.checked) {
      setAuthMsg("err", "Devam etmek için KVKK Aydınlatma Metni ve açık rıza onay kutucuğunu işaretleyin.");
      return false;
    }
    if (!STATE.profile.consent_accepted_at) {
      STATE.profile.consent_accepted_at = new Date().toISOString();
      STATE.profile.consent_version = "v1.0";
    }
    var refSaved = localStorage.getItem("kpr_referred_by");
    if (refSaved && !STATE.profile.referred_by) STATE.profile.referred_by = refSaved;
    saveLocalProfile();
    return true;
  }

  window.robotCopyCurrentUrl = function () {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(window.location.href).then(function () {
      showToast("Bağlantı kopyalandı! Chrome veya Safari tarayıcısına yapıştırıp açabilirsiniz.");
    }).catch(function () {});
  };

  window.robotGoogleSignIn = async function () {
    setAuthMsg("", "");
    if (!ensureConsentChecked()) return;
    var btn = document.getElementById("google-signin-btn");
    if (btn) btn.disabled = true;
    try {
      await FB.signInWithGoogle();
      STATE.guestMode = false;
      localStorage.removeItem("kpr_career_guest");
      showToast("Google hesabınızla giriş yapıldı!");
    } catch (err) {
      setAuthMsg("err", FB.translateFirebaseError(err));
    } finally {
      if (btn) btn.disabled = false;
    }
  };

  window.robotHandleAuthSubmit = async function (e) {
    if (e) e.preventDefault();
    if (!ensureConsentChecked()) return;
    var email = (document.getElementById("auth-email").value || "").trim();
    var password = document.getElementById("auth-password").value || "";
    var name = (document.getElementById("auth-fullname").value || "").trim();
    if (!email || password.length < 6) {
      setAuthMsg("err", "Geçerli bir e-posta ve en az 6 karakterli şifre girin.");
      return;
    }

    var btn = document.getElementById("auth-submit-btn");
    btn.disabled = true;
    setAuthMsg("", "");

    try {
      if (STATE.authMode === "signup") {
        if (name) STATE.profile.full_name = name;
        saveLocalProfile();
        await FB.signUpWithEmail(email, password, name);
        STATE.guestMode = false;
        localStorage.removeItem("kpr_career_guest");
        showToast("Hesap oluşturuldu! E-postanıza doğrulama bağlantısı gönderildi.");
      } else {
        await FB.signInWithEmail(email, password);
        STATE.guestMode = false;
        localStorage.removeItem("kpr_career_guest");
        showToast("Oturumunuz açıldı.");
      }
    } catch (err) {
      setAuthMsg("err", FB.translateFirebaseError(err));
    } finally {
      btn.disabled = false;
    }
  };

  window.robotResetPassword = async function () {
    var email = (document.getElementById("auth-email").value || "").trim();
    if (!email) {
      setAuthMsg("err", "Şifre sıfırlama bağlantısı için önce e-posta adresinizi yazın.");
      return;
    }
    try {
      await FB.sendPasswordReset(email);
      setAuthMsg("ok", "Şifre sıfırlama bağlantısı " + email + " adresine gönderildi.");
    } catch (err) {
      setAuthMsg("err", FB.translateFirebaseError(err));
    }
  };

  window.robotResendVerification = async function () {
    try {
      await FB.sendVerificationEmail();
      showToast("Doğrulama e-postası tekrar gönderildi. Gelen kutunuzu ve spam klasörünü kontrol edin.");
    } catch (err) {
      showToast(FB.translateFirebaseError(err));
    }
  };

  window.robotCheckVerification = async function () {
    if (!STATE.fbUser) return;
    try {
      await STATE.fbUser.reload();
      await syncProfileToCloud(true);
      renderWorkspace();
      if (STATE.fbUser.emailVerified) showToast("E-posta adresiniz doğrulandı ✓");
      else showToast("Henüz doğrulanmamış görünüyor; lütfen maildeki linke tıklayın.");
    } catch (e) {}
  };

  window.robotStartGuest = function () {
    if (STATE.featureFlag && STATE.featureFlag.allow_guest === false) {
      showToast("Misafir girişi şu an yönetici tarafından kapatılmıştır. Lütfen üye olun.");
      return;
    }
    STATE.guestMode = true;
    localStorage.setItem("kpr_career_guest", "1");
    renderWorkspace();
  };

  window.robotOpenAuthView = function () {
    STATE.guestMode = false;
    localStorage.removeItem("kpr_career_guest");
    renderWorkspace();
  };

  window.robotLogout = async function () {
    try { if (FB) await FB.signOut(); } catch (e) {}
    STATE.fbUser = null;
    STATE.memberRecord = null;
    STATE.guestMode = false;
    localStorage.removeItem("kpr_career_guest");
    renderWorkspace();
    showToast("Çıkış yapıldı.");
  };

  /* ========================================================================
     2. SOHBET TABANLI AKILLI ONBOARDING (8 ADIM)
     ======================================================================== */
  var QUICK_DEPTS = {
    lisans: ["Bilgisayar Mühendisliği", "İşletme / İİBF", "İktisat / Maliye / Kamu Yön.", "Hukuk", "Hemşirelik / Sağlık", "İnşaat / Elektrik Müh.", "Psikoloji / Sosyal Hizmet", "Öğretmenlik"],
    onlisans: ["Bilgisayar Programcılığı", "Büro Yönetimi", "Adalet MYO", "Muhasebe ve Vergi", "Paramedik / Tıbbi Sekreter", "Özel Güvenlik ve Koruma", "Elektrik / Makine / İnşaat Tek.", "Tapu ve Kadastro"],
    ortaogretim: ["Düz / Anadolu Lisesi (2001)", "Bilişim Teknolojileri", "Elektrik-Elektronik / Makine", "Sağlık Meslek Lisesi", "Muhasebe / Büro", "Aşçılık / Yiyecek İçecek"]
  };

  var CERT_CHOICES = [
    { code: "6225", label: "6225 Bilgisayar İşletmenliği" },
    { code: "6519", label: "6519 B Sınıfı Ehliyet" },
    { code: "6551", label: "6551 C / D / CE Ağır Vasıta" },
    { code: "6555", label: "6555 SRC-2/4 & Psikoteknik" },
    { code: "6217", label: "6217 Özel Güvenlik (ÖGG)" },
    { code: "6506", label: "6506 Zabıt Katipliği Klavye" },
    { code: "6229", label: "6229 Hijyen / Aşçılık" },
    { code: "6341", label: "6341 MYK Mesleki Yeterlilik" },
    { code: "6514", label: "6514 İş Makinesi (G Sınıfı)" },
    { code: "6325", label: "6325 İlk Yardım" }
  ];

  var POPULAR_CITIES = ["Türkiye Geneli", "Ankara", "İstanbul", "İzmir", "Bursa", "Antalya", "Konya", "Adana", "Kocaeli", "Gaziantep", "Kayseri", "Trabzon", "Samsun"];

  function renderOnboarding() {
    var step = Math.max(0, Math.min(7, parseInt(STATE.profile.onboarding_step || 0, 10)));
    var p = STATE.profile;
    var pct = Math.round(((step + 1) / 8) * 100);
    document.getElementById("wiz-step-label").textContent = "Adım " + (step + 1) + " / 8";
    document.getElementById("wiz-progress-fill").style.width = pct + "%";

    var msgsEl = document.getElementById("wiz-messages");
    var ctrlEl = document.getElementById("wiz-controls");
    var bubbles = [];

    bubbles.push({
      who: "bot",
      html: "Merhaba" + (p.full_name ? " <strong>" + esc(p.full_name) + "</strong>" : "") + "! Ben <strong>Kamu Atama ve Kariyer Rehberi</strong>. Karmaşık formlar doldurmadan birkaç kısa sohbet adımıyla ÖSYM nitelik kodlarını çıkarıp sana özel atama stratejini hazırlayacağım."
    });

    if (step >= 1) {
      var eduLbl = p.education_level === "ortaogretim" ? "Ortaöğretim (Lise)" : (p.education_level === "onlisans" ? "Ön Lisans" : "Lisans");
      var gradLbl = p.graduation_status === "ogrenci" ? "Öğrenci (Devam Ediyor)" : "Mezun";
      bubbles.push({ who: "user", html: (p.full_name ? esc(p.full_name) + " • " : "") + eduLbl + " (" + gradLbl + ")" });
    }
    if (step >= 2) {
      bubbles.push({ who: "bot", html: "Mezun olduğun veya okuduğun bölümü yazar mısın? Serbest metnini otomatik olarak ÖSYM nitelik kodlarıyla eşleştireceğim." });
      bubbles.push({
        who: "user",
        html: esc(p.department_text || "Genel") + " → Kodlar: <strong>" + esc((p.dept_osym_codes || []).join(", ")) + "</strong>"
      });
    }
    if (step >= 3) {
      var st = scoreTypeForEdu(p.education_level, p.graduation_status);
      var sc = p.kpss_scores && p.kpss_scores[st];
      var val = ENGINE.evaluateKpssValidity(p.kpss_exam_date);
      bubbles.push({ who: "bot", html: "Geçerli KPSS puanını ve sınava girdiğin tarihi paylaşır mısın? (2 yıllık ÖSYM geçerlilik takibin için gerekli)" });
      bubbles.push({ who: "user", html: sc ? (st + ": <strong>" + sc + "</strong> • " + esc(val.label)) : "KPSS puanım yok / KPSS'siz alımlara bakacağım" });
    }
    if (step >= 4) {
      bubbles.push({ who: "bot", html: "YDS / e-YDS veya YÖKDİL puanın var mı? Bazı merkezi uzmanlık ve bilişim kadrolarında D (60+), C (70+) düzeyi istenebiliyor." });
      bubbles.push({ who: "user", html: p.yds_score ? ("YDS/YÖKDİL: <strong>" + p.yds_score + "</strong> (Düzey " + ENGINE.ydsScoreToLevel(p.yds_score) + ")") : "YDS/YÖKDİL puanım yok" });
    }
    if (step >= 5) {
      bubbles.push({ who: "bot", html: "Sahip olduğun ehliyet, bilgisayar işletmenliği, ÖGG, SRC veya mesleki belgeleri seçebilir veya serbest yazabilirsin." });
      bubbles.push({
        who: "user",
        html: (p.cert_osym_codes && p.cert_osym_codes.length)
          ? ("Belgeler: <strong>" + p.cert_osym_codes.map(function (c) { return c + " (" + codeTitle(c).split(" ")[0] + ")"; }).join(", ") + "</strong>")
          : "Şu an ek belgem / sertifikam yok"
      });
    }
    if (step >= 6) {
      bubbles.push({ who: "bot", html: "Yaş sınırı olan Zabıta/İtfaiye/İKM ve cinsiyet şartlı kadroları doğru süzebilmem için doğum yılın ve askerlik durumun nedir?" });
      var age = p.birth_year ? (new Date().getFullYear() - parseInt(p.birth_year, 10)) : "-";
      bubbles.push({ who: "user", html: "Doğum: " + esc(p.birth_year) + " (~" + age + " yaş) • Askerlik: " + esc(p.military_status) });
    }
    if (step >= 7) {
      bubbles.push({ who: "bot", html: "Hangi şehirlerdeki ilanları ve sözleşmeli (4/B) / İŞKUR kura alımlarını öne çıkarmamı istersin?" });
      bubbles.push({ who: "user", html: "Tercihler: " + esc((p.preferred_cities || []).join(", ")) });
    }

    // Aktif adım sorusu
    var currentPrompt = "";
    if (step === 0) currentPrompt = "Adın (isteğe bağlı) ve güncel öğrenim düzeyin nedir?";
    else if (step === 1) currentPrompt = "Hangi bölümden mezun oldun veya hangi bölümü okuyorsun? Yazdıkça ÖSYM kodlarını canlı eşleyeceğim.";
    else if (step === 2) currentPrompt = "KPSS puanın ve sınav tarihin nedir? Puanın yoksa doğrudan KPSS'siz / Kura modunda ilerleyebilirsin.";
    else if (step === 3) currentPrompt = "YDS / YÖKDİL yabancı dil puanın var mı?";
    else if (step === 4) currentPrompt = "Elindeki belge ve sertifikaları seç veya yaz. Eksik oldukların varsa daha sonra 'Kıl Payı Kaçan Fırsatlar' sekmesinde etkilerini göstereceğim.";
    else if (step === 5) currentPrompt = "Doğum yılın, cinsiyetin ve askerlik durumunu seç (sadece yaş/askerlik şartı içeren resmi ilanları doğrulamak için).";
    else if (step === 6) currentPrompt = "Görev almak istediğin şehirleri ve alım türlerini belirle:";
    else if (step === 7) currentPrompt = "Harika! Profilin ve ÖSYM nitelik kodların hazır. Sağdaki özetten kontrol edip analizini oluşturabilirsin.";

    bubbles.push({ who: "bot", html: currentPrompt });

    msgsEl.innerHTML = bubbles.map(function (b) {
      return '<div class="chat-bubble ' + b.who + '">' + b.html + "</div>";
    }).join("");
    msgsEl.scrollTop = msgsEl.scrollHeight;

    // Kontroller
    var ctrlHtml = "";
    if (step === 0) {
      ctrlHtml =
        '<div class="robot-field"><label>Ad Soyad (Opsiyonel)</label><input type="text" id="wiz-fullname" class="robot-input" value="' + esc(p.full_name) + '" placeholder="Örn: Ahmet Yılmaz"></div>' +
        '<div class="quick-chip-row">' +
          '<button type="button" class="quick-chip ' + (p.education_level === "ortaogretim" ? "selected" : "") + '" onclick="wizSetEdu(\'ortaogretim\')">Ortaöğretim (Lise)</button>' +
          '<button type="button" class="quick-chip ' + (p.education_level === "onlisans" ? "selected" : "") + '" onclick="wizSetEdu(\'onlisans\')">Ön Lisans</button>' +
          '<button type="button" class="quick-chip ' + (p.education_level === "lisans" ? "selected" : "") + '" onclick="wizSetEdu(\'lisans\')">Lisans</button>' +
        "</div>" +
        '<div class="quick-chip-row">' +
          '<button type="button" class="quick-chip ' + (p.graduation_status === "mezun" ? "selected" : "") + '" onclick="wizSetGrad(\'mezun\')">Mezunum</button>' +
          '<button type="button" class="quick-chip ' + (p.graduation_status === "ogrenci" ? "selected" : "") + '" onclick="wizSetGrad(\'ogrenci\')">Öğrenciyim (Devam Ediyor)</button>' +
        "</div>" +
        '<div style="display:flex;justify-content:flex-end;"><button type="button" class="btn-robot-primary" onclick="wizNext()">Devam Et →</button></div>';
    } else if (step === 1) {
      var suggs = QUICK_DEPTS[p.education_level] || QUICK_DEPTS.lisans;
      ctrlHtml =
        '<div class="quick-chip-row">' +
          suggs.map(function (s) {
            return '<button type="button" class="quick-chip" onclick="wizPickDept(' + esc(JSON.stringify(s)) + ')">' + esc(s) + "</button>";
          }).join("") +
        "</div>" +
        '<div class="robot-field"><label>Bölüm Adını Yaz (Serbest Metin)</label><input type="text" id="wiz-dept-inp" class="robot-input" value="' + esc(p.department_text) + '" placeholder="Örn: Bilgisayar Mühendisliği, Adalet, Muhasebe..." oninput="wizOnDeptInput(this.value)"></div>' +
        '<div id="wiz-live-dept-codes" class="osym-chip-list" style="margin-bottom:12px;"></div>' +
        '<div style="display:flex;justify-content:space-between;gap:10px;"><button type="button" class="btn-robot-secondary" onclick="wizPrev()">← Geri</button><button type="button" class="btn-robot-primary" onclick="wizNext()">Bölümü Onayla &amp; Devam →</button></div>';
    } else if (step === 2) {
      var st2 = scoreTypeForEdu(p.education_level, p.graduation_status);
      var scVal = (p.kpss_scores && p.kpss_scores[st2]) || "";
      ctrlHtml =
        '<div class="profile-edit-grid" style="margin-bottom:12px;">' +
          '<div class="robot-field"><label>KPSS ' + st2 + ' Puanın</label><input type="number" step="0.01" min="40" max="100" id="wiz-kpss-score" class="robot-input" value="' + esc(scVal) + '" placeholder="Örn: 81.45"></div>' +
          '<div class="robot-field"><label>KPSS Sınav Tarihi</label><input type="date" id="wiz-kpss-date" class="robot-input" value="' + esc(p.kpss_exam_date || "2024-09-15") + '"></div>' +
        "</div>" +
        '<div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;">' +
          '<button type="button" class="btn-robot-secondary" onclick="wizPrev()">← Geri</button>' +
          '<div style="display:flex;gap:8px;flex-wrap:wrap;">' +
            '<button type="button" class="btn-robot-secondary" onclick="wizSkipKpss()">KPSS Puanım Yok (KPSS\'siz Ara)</button>' +
            '<button type="button" class="btn-robot-primary" onclick="wizSaveKpssAndNext()">Devam Et →</button>' +
          "</div>" +
        "</div>";
    } else if (step === 3) {
      ctrlHtml =
        '<div class="quick-chip-row">' +
          '<button type="button" class="quick-chip" onclick="wizSetYds(null)">Dil Puanım Yok</button>' +
          '<button type="button" class="quick-chip" onclick="wizSetYds(65)">60–69 (D Düzeyi)</button>' +
          '<button type="button" class="quick-chip" onclick="wizSetYds(75)">70–79 (C Düzeyi)</button>' +
          '<button type="button" class="quick-chip" onclick="wizSetYds(85)">80+ (B/A Düzeyi)</button>' +
        "</div>" +
        '<div class="robot-field"><label>Veya Tam YDS/YÖKDİL Puanını Gir</label><input type="number" step="0.5" min="0" max="100" id="wiz-yds-inp" class="robot-input" value="' + esc(p.yds_score ?? "") + '" placeholder="Boş bırakılabilir"></div>' +
        '<div style="display:flex;justify-content:space-between;gap:10px;"><button type="button" class="btn-robot-secondary" onclick="wizPrev()">← Geri</button><button type="button" class="btn-robot-primary" onclick="wizSaveYdsAndNext()">Devam Et →</button></div>';
    } else if (step === 4) {
      ctrlHtml =
        '<div class="quick-chip-row">' +
          CERT_CHOICES.map(function (c) {
            var sel = (p.cert_osym_codes || []).indexOf(c.code) !== -1;
            return '<button type="button" class="quick-chip ' + (sel ? "selected" : "") + '" onclick="wizToggleCert(\'' + c.code + '\')">' + esc(c.label) + "</button>";
          }).join("") +
        "</div>" +
        '<div class="robot-field"><label>Diğer Sertifika / Ehliyetler (Serbest Metin)</label><input type="text" id="wiz-cert-text" class="robot-input" value="' + esc(p.certificates_text) + '" placeholder="Örn: F klavye, SRC4, hijyen sertifikası..."></div>' +
        '<div style="display:flex;justify-content:space-between;gap:10px;"><button type="button" class="btn-robot-secondary" onclick="wizPrev()">← Geri</button><button type="button" class="btn-robot-primary" onclick="wizSaveCertsAndNext()">Belgeleri Onayla &amp; Devam →</button></div>';
    } else if (step === 5) {
      ctrlHtml =
        '<div class="profile-edit-grid" style="margin-bottom:12px;">' +
          '<div class="robot-field"><label>Doğum Yılı</label><input type="number" min="1965" max="2009" id="wiz-birth-year" class="robot-input" value="' + esc(p.birth_year || 1999) + '"></div>' +
          '<div class="robot-field"><label>Cinsiyet</label><select id="wiz-gender" class="robot-select"><option value="belirtilmedi">Belirtmek İstemiyorum</option><option value="erkek">Erkek</option><option value="kadin">Kadın</option></select></div>' +
        "</div>" +
        '<div class="robot-field"><label>Askerlik Durumu</label><select id="wiz-military" class="robot-select"><option value="muaf">Muaf / İlişiği Yok (Kadın dahil)</option><option value="yapildi">Tamamlandı</option><option value="tecilli">Tecilli</option></select></div>' +
        '<div style="display:flex;justify-content:space-between;gap:10px;"><button type="button" class="btn-robot-secondary" onclick="wizPrev()">← Geri</button><button type="button" class="btn-robot-primary" onclick="wizSaveBioAndNext()">Devam Et →</button></div>';
    } else if (step === 6) {
      ctrlHtml =
        '<div class="quick-chip-row">' +
          POPULAR_CITIES.map(function (c) {
            var sel = (p.preferred_cities || []).indexOf(c) !== -1;
            return '<button type="button" class="quick-chip ' + (sel ? "selected" : "") + '" onclick="wizToggleCity(' + esc(JSON.stringify(c)) + ')">' + esc(c) + "</button>";
          }).join("") +
        "</div>" +
        '<div class="quick-chip-row">' +
          '<button type="button" class="quick-chip ' + (p.open_to_4b !== false ? "selected" : "") + '" onclick="wizToggleFlag(\'open_to_4b\')">4/B Sözleşmeli Alımlar Dahil</button>' +
          '<button type="button" class="quick-chip ' + (p.open_to_iskur !== false ? "selected" : "") + '" onclick="wizToggleFlag(\'open_to_iskur\')">İŞKUR / Kura Alımları Dahil</button>' +
        "</div>" +
        '<div style="display:flex;justify-content:space-between;gap:10px;"><button type="button" class="btn-robot-secondary" onclick="wizPrev()">← Geri</button><button type="button" class="btn-robot-primary" onclick="wizNext()">Özeti Gör →</button></div>';
    } else {
      ctrlHtml =
        '<div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px;">' +
          '<button type="button" class="btn-robot-secondary" onclick="wizPrev()">← Düzenle</button>' +
          '<button type="button" class="btn-robot-primary" onclick="wizFinishOnboarding()">Analizi ve Kişisel Yol Haritamı Oluştur →</button>' +
        "</div>";
    }

    ctrlEl.innerHTML = ctrlHtml;
    if (step === 1) renderLiveDeptPreview();
    if (step === 5) {
      var gEl = document.getElementById("wiz-gender");
      var mEl = document.getElementById("wiz-military");
      if (gEl) gEl.value = p.gender || "belirtilmedi";
      if (mEl) mEl.value = p.military_status || "muaf";
    }
    renderLiveProfileSidebar();
  }

  function renderLiveDeptPreview() {
    var box = document.getElementById("wiz-live-dept-codes");
    if (!box) return;
    var codes = STATE.profile.dept_osym_codes || [];
    box.innerHTML = codes.map(function (c) {
      return '<span class="osym-code-chip">' + esc(c) + " — " + esc(codeTitle(c).slice(0, 46)) + "</span>";
    }).join("");
  }

  function renderLiveProfileSidebar() {
    var box = document.getElementById("wiz-live-summary");
    if (!box) return;
    var p = STATE.profile;
    var st = scoreTypeForEdu(p.education_level, p.graduation_status);
    var sc = p.kpss_scores && p.kpss_scores[st];
    var val = ENGINE.evaluateKpssValidity(p.kpss_exam_date);
    box.innerHTML =
      '<div class="profile-summary-row"><span>Aday</span><strong>' + esc(p.full_name || "Aday") + "</strong></div>" +
      '<div class="profile-summary-row"><span>Öğrenim</span><strong>' + esc(p.education_level.toUpperCase() + " (" + p.graduation_status + ")") + "</strong></div>" +
      '<div class="profile-summary-row"><span>Bölüm</span><strong>' + esc(p.department_text || "-") + "</strong></div>" +
      '<div class="profile-summary-row"><span>KPSS (' + st + ')</span><strong>' + (sc ? esc(sc) : "Girilmedi") + "</strong></div>" +
      '<div class="profile-summary-row"><span>Geçerlilik</span><strong>' + esc(val.label) + "</strong></div>" +
      '<div class="profile-summary-row"><span>YDS / YÖKDİL</span><strong>' + (p.yds_score ? esc(p.yds_score) : "Yok") + "</strong></div>" +
      '<div style="margin-top:8px;"><div style="font-size:0.75rem;color:var(--text-muted);font-weight:700;">EŞLEŞEN ÖSYM KODLARI</div>' +
      '<div class="osym-chip-list">' +
      (p.dept_osym_codes || []).concat(p.cert_osym_codes || []).map(function (c) {
        return '<span class="osym-code-chip">' + esc(c) + "</span>";
      }).join("") +
      "</div></div>";
  }

  window.wizSetEdu = function (lvl) {
    var fn = document.getElementById("wiz-fullname");
    if (fn) STATE.profile.full_name = fn.value.trim();
    STATE.profile.education_level = lvl;
    STATE.profile.dept_osym_codes = ENGINE.mapTextToOsymCodes(STATE.profile.department_text, lvl, "mezuniyet", DATA.osymCodes);
    saveLocalProfile();
    renderOnboarding();
  };

  window.wizSetGrad = function (st) {
    var fn = document.getElementById("wiz-fullname");
    if (fn) STATE.profile.full_name = fn.value.trim();
    STATE.profile.graduation_status = st;
    saveLocalProfile();
    renderOnboarding();
  };

  window.wizPickDept = function (txt) {
    STATE.profile.department_text = txt;
    STATE.profile.dept_osym_codes = ENGINE.mapTextToOsymCodes(txt, STATE.profile.education_level, "mezuniyet", DATA.osymCodes);
    var inp = document.getElementById("wiz-dept-inp");
    if (inp) inp.value = txt;
    saveLocalProfile();
    renderLiveDeptPreview();
    renderLiveProfileSidebar();
  };

  window.wizOnDeptInput = function (txt) {
    STATE.profile.department_text = txt;
    STATE.profile.dept_osym_codes = ENGINE.mapTextToOsymCodes(txt, STATE.profile.education_level, "mezuniyet", DATA.osymCodes);
    saveLocalProfile();
    renderLiveDeptPreview();
    renderLiveProfileSidebar();
  };

  window.wizSaveKpssAndNext = function () {
    var st = scoreTypeForEdu(STATE.profile.education_level, STATE.profile.graduation_status);
    var sc = document.getElementById("wiz-kpss-score").value;
    var dt = document.getElementById("wiz-kpss-date").value;
    if (!STATE.profile.kpss_scores) STATE.profile.kpss_scores = {};
    STATE.profile.kpss_scores[st] = sc ? parseFloat(sc) : null;
    STATE.profile.kpss_exam_date = sc ? dt : "";
    wizNext();
  };

  window.wizSkipKpss = function () {
    var st = scoreTypeForEdu(STATE.profile.education_level, STATE.profile.graduation_status);
    if (!STATE.profile.kpss_scores) STATE.profile.kpss_scores = {};
    STATE.profile.kpss_scores[st] = null;
    STATE.profile.kpss_exam_date = "";
    wizNext();
  };

  window.wizSetYds = function (val) {
    STATE.profile.yds_score = val;
    wizNext();
  };

  window.wizSaveYdsAndNext = function () {
    var v = document.getElementById("wiz-yds-inp").value;
    STATE.profile.yds_score = v !== "" ? parseFloat(v) : null;
    wizNext();
  };

  window.wizToggleCert = function (code) {
    var arr = STATE.profile.cert_osym_codes || [];
    var idx = arr.indexOf(code);
    if (idx === -1) arr.push(code);
    else arr.splice(idx, 1);
    STATE.profile.cert_osym_codes = arr;
    saveLocalProfile();
    renderOnboarding();
  };

  window.wizSaveCertsAndNext = function () {
    var txt = (document.getElementById("wiz-cert-text").value || "").trim();
    STATE.profile.certificates_text = txt;
    var mapped = ENGINE.mapTextToOsymCodes(txt, null, "sertifika", DATA.osymCodes);
    var combined = new Set((STATE.profile.cert_osym_codes || []).concat(mapped));
    STATE.profile.cert_osym_codes = Array.from(combined);
    wizNext();
  };

  window.wizSaveBioAndNext = function () {
    STATE.profile.birth_year = parseInt(document.getElementById("wiz-birth-year").value, 10) || 1999;
    STATE.profile.gender = document.getElementById("wiz-gender").value;
    STATE.profile.military_status = document.getElementById("wiz-military").value;
    wizNext();
  };

  window.wizToggleCity = function (c) {
    var arr = STATE.profile.preferred_cities || [];
    var idx = arr.indexOf(c);
    if (idx === -1) arr.push(c);
    else arr.splice(idx, 1);
    if (!arr.length) arr = ["Türkiye Geneli"];
    STATE.profile.preferred_cities = arr;
    saveLocalProfile();
    renderOnboarding();
  };

  window.wizToggleFlag = function (k) {
    STATE.profile[k] = !STATE.profile[k];
    saveLocalProfile();
    renderOnboarding();
  };

  window.wizPrev = function () {
    STATE.profile.onboarding_step = Math.max(0, (STATE.profile.onboarding_step || 0) - 1);
    saveLocalProfile();
    renderOnboarding();
  };

  window.wizNext = function () {
    if (STATE.profile.onboarding_step === 0) {
      var fn = document.getElementById("wiz-fullname");
      if (fn) STATE.profile.full_name = fn.value.trim();
    }
    STATE.profile.onboarding_step = Math.min(7, (STATE.profile.onboarding_step || 0) + 1);
    saveLocalProfile();
    renderOnboarding();
  };

  window.wizFinishOnboarding = async function () {
    STATE.profile.onboarding_completed = true;
    recomputeAndSeedSeen();
    await syncProfileToCloud(true);
    renderWorkspace();
    showToast("Kariyer analizin ve kişisel yol haritan oluşturuldu!");
  };

  window.restartOnboarding = function () {
    STATE.profile.onboarding_completed = false;
    STATE.profile.onboarding_step = 0;
    saveLocalProfile();
    renderWorkspace();
  };

  /* ========================================================================
     3. EŞLEŞTİRME, KIL PAYI FIRSATLAR & 5 SEKMELİ PANEL
     ======================================================================== */
  function recomputeAndSeedSeen() {
    DATA.evalResult = ENGINE.evaluateAll(STATE.profile, DATA.jobs, DATA.placements, DATA.osymCodes);
    if (!STATE.profile.last_seen_job_ids || !STATE.profile.last_seen_job_ids.length) {
      STATE.profile.last_seen_job_ids = DATA.evalResult.active_matches.map(function (m) { return m.id; });
      saveLocalProfile();
    }
  }

  window.acknowledgeNewMatches = async function () {
    if (!DATA.evalResult) return;
    STATE.profile.last_seen_job_ids = DATA.evalResult.active_matches.map(function (m) { return m.id; });
    recomputeAndSeedSeen();
    await syncProfileToCloud(true);
    renderDashboard();
    showToast("Yeni yüksek eşleşmeli ilanlar incelendi olarak işaretlendi.");
  };

  window.quickAddCertificate = async function (code) {
    var set = new Set(STATE.profile.cert_osym_codes || []);
    set.add(code);
    if (code === "6551") set.add("6519");
    STATE.profile.cert_osym_codes = Array.from(set);
    recomputeAndSeedSeen();
    await syncProfileToCloud(false);
    renderDashboard();
    showToast(code + " (" + codeTitle(code) + ") profiline eklendi ve eşleşmeler güncellendi!");
  };

  window.robotSwitchTab = function (tabId) {
    STATE.activeTab = tabId;
    document.querySelectorAll(".robot-tab-btn").forEach(function (b) {
      b.classList.toggle("active", b.getAttribute("data-tab") === tabId);
    });
    document.querySelectorAll(".tab-panel").forEach(function (p) {
      p.classList.toggle("active", p.id === tabId);
    });
  };

  function renderDashboard() {
    DATA.evalResult = ENGINE.evaluateAll(STATE.profile, DATA.jobs, DATA.placements, DATA.osymCodes);
    var res = DATA.evalResult;

    var guestBanner = document.getElementById("guest-convert-banner");
    if (guestBanner) {
      guestBanner.style.display = (!STATE.fbUser && STATE.guestMode) ? "flex" : "none";
    }
    var printDateEl = document.getElementById("print-report-date");
    if (printDateEl) {
      printDateEl.textContent = new Date().toLocaleDateString("tr-TR", { day: "2-digit", month: "long", year: "numeric" });
    }
    var delBtn = document.getElementById("prof-delete-btn");
    if (delBtn) delBtn.style.display = STATE.fbUser ? "inline-flex" : "none";

    // Yeni Yüksek Eşleşme Bildirimi
    var newAlert = document.getElementById("new-match-alert");
    if (res.new_high_matches && res.new_high_matches.length) {
      newAlert.style.display = "flex";
      document.getElementById("new-match-count").textContent = res.new_high_matches.length;
    } else {
      newAlert.style.display = "none";
    }

    // 4 KPI Kartı
    var highCnt = res.active_matches.filter(function (m) { return m.probability === "Yüksek"; }).length;
    document.getElementById("kpi-active-cnt").textContent = res.active_matches.length;
    document.getElementById("kpi-active-sub").textContent = highCnt + " Yüksek olasılıklı ilan";
    document.getElementById("kpi-near-cnt").textContent = res.near_misses.length;
    document.getElementById("kpi-hist-cnt").textContent = res.historical_matches.length;
    document.getElementById("kpi-kpss-val").textContent = res.user_score ? (res.score_type + " • " + res.user_score.toFixed(2)) : "KPSS'siz";
    document.getElementById("kpi-kpss-sub").textContent = res.validity.label;

    renderActiveMatchesTab();
    renderNearMissTab();
    renderHistoricalTab();
    renderRoadmapAndAdvisorTab();
    renderProfileEditorTab();
    robotSwitchTab(STATE.activeTab);
  }

  window.renderActiveMatchesTab = function () {
    if (!DATA.evalResult) return;
    var list = DATA.evalResult.active_matches.slice();
    var q = ENGINE.normalizeTr((document.getElementById("match-search-inp") || {}).value || "");
    var probF = (document.getElementById("match-prob-sel") || {}).value || "all";

    list = list.filter(function (m) {
      if (probF === "high" && m.probability !== "Yüksek") return false;
      if (probF === "med" && m.probability !== "Orta") return false;
      if (probF === "kpss_free" && !m.is_kpss_free) return false;
      if (probF === "city" && !m.city_matched) return false;
      if (q) {
        var hay = ENGINE.normalizeTr(m.institution + " " + m.title + " " + m.city);
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    });

    var container = document.getElementById("active-matches-list");
    var fallbackHtml = "";
    var fbs = (DATA.evalResult.roadmap && DATA.evalResult.roadmap.fallback_recommendations) || [];
    if (list.length < 3 && fbs.length) {
      fallbackHtml =
        '<div class="match-card" style="border-left:4px solid var(--brand-navy);">' +
          '<div style="font-size:0.74rem;font-weight:800;color:var(--brand-link);text-transform:uppercase;">ALTERNATİF ATAMA &amp; SERTİFİKA YOLLARI</div>' +
          '<p style="font-size:0.86rem;color:var(--text-secondary);margin-top:4px;">Mevcut puan ve belge profilin için doğrudan değerlendirebileceğin paralel kanallar:</p>' +
          '<div class="fallback-rec-grid">' +
            fbs.map(function (fb) {
              return '<div style="background:var(--bg-subtle);border:1px solid var(--border-color);border-radius:8px;padding:12px;">' +
                '<div style="font-size:0.72rem;font-weight:800;color:var(--brand-link);">' + esc(fb.channel) + '</div>' +
                '<div style="font-weight:700;font-size:0.88rem;margin:3px 0;color:var(--text-primary);">' + esc(fb.title) + '</div>' +
                '<div style="font-size:0.8rem;color:var(--text-secondary);">' + esc(fb.desc) + '</div>' +
              '</div>';
            }).join("") +
          '</div>' +
        '</div>';
    }

    if (!list.length) {
      container.innerHTML =
        '<div class="match-card"><p style="color:var(--text-secondary);">Seçilen filtreye uygun doğrudan KPSS/kurum ilanı şu an az veya yok. Aşağıdaki alternatif yolları ve "Kıl Payı" sekmesindeki sertifikaları inceleyebilirsiniz.</p></div>' +
        fallbackHtml;
      return;
    }

    container.innerHTML = list.slice(0, 60).map(function (m) {
      var pCls = m.probability === "Yüksek" ? "prob-yuksek" : (m.probability === "Orta" ? "prob-orta" : "prob-dusuk");
      return (
        '<article class="match-card">' +
          '<div class="match-card-top">' +
            '<div>' +
              '<div class="match-inst">' + (m.is_new ? '<span class="badge-new-match">YENİ EŞLEŞME</span>' : "") + esc(m.institution) + "</div>" +
              '<h3 class="match-title">' + esc(m.title) + "</h3>" +
            "</div>" +
            '<span class="prob-badge ' + pCls + '">' + esc(m.probability) + " Olasılık (%" + m.score + ")</span>" +
          "</div>" +
          '<div style="font-size:0.82rem;color:var(--text-secondary);">' +
            esc(m.city || "Türkiye Geneli") + " • " + esc(m.quota_display || "Kılavuzda") + " • Son: " + esc(m.end_date_str || "Aktif") +
          "</div>" +
          '<div class="match-reasons">' +
            (m.reasons || []).map(function (r) { return '<span class="reason-pill">✓ ' + esc(r) + "</span>"; }).join("") +
          "</div>" +
          '<div style="margin-top:8px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;">' +
            (m.source_url ? '<a href="' + esc(m.source_url) + '" target="_blank" rel="noopener noreferrer" class="btn-robot-secondary" style="font-size:0.8rem;padding:6px 12px;">Resmi İlan Kaynağını Aç ↗</a>' : "") +
            '<button type="button" class="btn-robot-secondary" style="font-size:0.78rem;padding:6px 10px;" onclick="openFeedbackModal(' + esc(JSON.stringify(String(m.id || ""))) + ', ' + esc(JSON.stringify(String(m.title || ""))) + ')">Hata Bildir</button>' +
          "</div>" +
        "</article>"
      );
    }).join("") + fallbackHtml;
  };

  function renderNearMissTab() {
    var res = DATA.evalResult;
    var impactBox = document.getElementById("cert-impact-grid");
    var nmBox = document.getElementById("near-miss-list");

    if (!res.cert_impact_summary.length) {
      impactBox.innerHTML = "";
    } else {
      impactBox.innerHTML = res.cert_impact_summary.map(function (ci) {
        return (
          '<div class="cert-impact-card">' +
            '<div style="font-size:0.75rem;font-weight:800;color:var(--brand-link);">ÖSYM KODU ' + esc(ci.code) + " • ~" + ci.weeks + " HAFTA</div>" +
            '<div style="font-weight:800;color:var(--text-primary);">' + esc(ci.title) + "</div>" +
            '<div style="font-size:0.84rem;color:var(--text-secondary);">Bu belgeyi alarak doğrudan <strong>+' + ci.unlocked_count + " kadro/fırsat</strong> açabilirsiniz (" + esc(ci.source) + ").</div>" +
            '<div><button type="button" class="btn-robot-primary" style="font-size:0.78rem;padding:7px 12px;" onclick="quickAddCertificate(\'' + esc(ci.code) + '\')">+ Bu Belgeyi Profilime Ekle / Simüle Et</button></div>' +
          "</div>"
        );
      }).join("");
    }

    if (!res.near_misses.length) {
      nmBox.innerHTML = '<div class="match-card"><p style="color:var(--text-secondary);">Şu an eksik belge sebebiyle kıl payı kaçan ek bir kadro görünmüyor. Tüm uygun kadrolar açık durumda!</p></div>';
      return;
    }

    var access = ENT ? ENT.canAccess("near_miss_details", STATE.memberRecord, STATE.featureFlag) : { allowed: true };
    var visibleLimit = access.allowed ? 40 : (access.previewLimit || 2);
    var paywallTail = (!access.allowed && res.near_misses.length > visibleLimit && ENT)
      ? ENT.buildUpgradeCalloutHtml(access.reason + " (+" + (res.near_misses.length - visibleLimit) + " ek fırsat)", STATE.featureFlag)
      : "";

    nmBox.innerHTML = res.near_misses.slice(0, visibleLimit).map(function (m) {
      var missTags = (m.missing_certs || []).map(function (cc) {
        return '<span class="reason-pill" style="border-color:rgba(198,40,40,0.4);color:#B91C1C;">Eksik Belge: ' + esc(cc) + " (" + esc(codeTitle(cc).split("(")[0].slice(0, 32)) + ")</span>";
      });
      if (m.missing_dil) {
        missTags.push('<span class="reason-pill" style="border-color:rgba(198,40,40,0.4);">Eksik Dil: YDS/YÖKDİL ' + esc(m.missing_dil) + " Düzeyi</span>");
      }
      var addBtn = (m.missing_certs && m.missing_certs[0])
        ? '<button type="button" class="btn-robot-secondary" style="font-size:0.78rem;padding:6px 12px;" onclick="quickAddCertificate(\'' + esc(m.missing_certs[0]) + '\')">+ ' + esc(m.missing_certs[0]) + ' Ekle</button>'
        : "";
      return (
        '<article class="match-card">' +
          '<div class="match-card-top">' +
            '<div>' +
              '<div class="match-inst">' + esc(m.period || "Dönem") + " • " + esc(m.institution) + "</div>" +
              '<h3 class="match-title">' + esc(m.title) + "</h3>" +
            "</div>" +
            '<span class="prob-badge prob-kilpayi">Kıl Payı Kaçıyor</span>' +
          "</div>" +
          '<div style="font-size:0.82rem;color:var(--text-secondary);">' +
            esc(m.city || "Türkiye Geneli") + (m.min_score ? " • Taban Puan: " + m.min_score : " • KPSS'siz") +
          "</div>" +
          '<div class="match-reasons">' + missTags.join("") + (m.reasons || []).map(function (r) { return '<span class="reason-pill">✓ ' + esc(r) + "</span>"; }).join("") + "</div>" +
          (addBtn ? '<div style="margin-top:8px;">' + addBtn + "</div>" : "") +
        "</article>"
      );
    }).join("") + paywallTail;
  }

  window.renderHistoricalTab = function () {
    if (!DATA.evalResult) return;
    var typeF = (document.getElementById("hist-type-sel") || {}).value || "all";
    var list = DATA.evalResult.historical_matches.filter(function (h) {
      return typeF === "all" || h.placement_type === typeF;
    });

    var box = document.getElementById("historical-matches-list");
    if (!list.length) {
      box.innerHTML = '<div class="match-card"><p style="color:var(--text-secondary);">Mevcut puan ve öğrenim düzeyiniz için seçili türde geçmiş atama referansı bulunamadı. Diğer atama kanallarını veya "Kıl Payı" sekmesini kontrol edin.</p></div>';
      return;
    }

    box.innerHTML = list.map(function (h) {
      var pCls = h.probability === "Yüksek" ? "prob-yuksek" : (h.probability === "Orta" ? "prob-orta" : "prob-dusuk");
      var deltaStr = h.score_delta !== null && h.score_delta !== undefined
        ? (" (Fark: " + (h.score_delta >= 0 ? "+" : "") + h.score_delta.toFixed(2) + ")")
        : "";
      var typeLbl = h.placement_type === "merkezi" ? "Merkezi Atama" : (h.placement_type === "aciktan_4b" ? "Açıktan / 4B" : "İŞKUR Kura");
      return (
        '<article class="match-card">' +
          '<div class="match-card-top">' +
            '<div>' +
              '<div class="match-inst">' + esc(h.period) + " • " + typeLbl + " • " + esc(h.institution) + "</div>" +
              '<h3 class="match-title">' + esc(h.title) + "</h3>" +
            "</div>" +
            '<span class="prob-badge ' + pCls + '">' + esc(h.probability) + " (%" + h.score + ")</span>" +
          "</div>" +
          '<div style="font-size:0.84rem;color:var(--text-secondary);">' +
            esc(h.city) + " • Kontenjan: <strong>" + esc(h.quota) + "</strong>" +
            (h.min_score ? (" • Taban: <strong>" + h.min_score + "</strong>" + esc(deltaStr)) : " • <strong>KPSS'siz</strong>") +
          "</div>" +
          '<div class="match-reasons">' +
            (h.required_dept_codes || []).concat(h.required_cert_codes || []).map(function (c) {
              return '<span class="osym-code-chip">' + esc(c) + "</span>";
            }).join("") +
          "</div>" +
          (h.notes ? '<p style="font-size:0.82rem;color:var(--text-muted);margin-top:6px;">' + esc(h.notes) + "</p>" : "") +
        "</article>"
      );
    }).join("");
  };

  function renderRoadmapAndAdvisorTab() {
    var rm = DATA.evalResult.roadmap;
    document.getElementById("roadmap-tier-title").textContent = rm.tier_title;
    document.getElementById("rm-30d").innerHTML = (rm.steps_30d || []).map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("");
    document.getElementById("rm-90d").innerHTML = (rm.steps_90d || []).map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("");
    document.getElementById("rm-180d").innerHTML = (rm.steps_180d || []).map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("");

    if (!STATE.advisorMessages.length) {
      STATE.advisorMessages.push({
        role: "bot",
        text: "Profilin analiz edildi: " + rm.tier_title + ". Bana atama stratejin, hangi belgeyi alman gerektiği veya \"Puanım 83 oldu\", \"Bilgisayar sertifikası aldım\" gibi profil güncelleme komutları yazabilirsin."
      });
    }
    renderAdvisorChat();
  }

  function renderAdvisorChat() {
    var log = document.getElementById("advisor-log");
    if (!log) return;
    log.innerHTML = STATE.advisorMessages.map(function (m) {
      return '<div class="chat-bubble ' + (m.role === "user" ? "user" : "bot") + '">' + esc(m.text).replace(/\n/g, "<br>") + "</div>";
    }).join("");
    log.scrollTop = log.scrollHeight;
  }

  async function processChatProfileCommands(msg) {
    var low = ENGINE.normalizeTr(msg);
    var changed = [];
    if (low.indexOf("bilgisayar") !== -1 && (low.indexOf("aldim") !== -1 || low.indexOf("ekle") !== -1 || low.indexOf("var") !== -1)) {
      var s = new Set(STATE.profile.cert_osym_codes || []);
      s.add("6225");
      STATE.profile.cert_osym_codes = Array.from(s);
      changed.push("6225 Bilgisayar Sertifikası");
    }
    if ((low.indexOf("ehliyet") !== -1 || low.indexOf("src") !== -1 || low.indexOf("ogg") !== -1 || low.indexOf("hijyen") !== -1) && (low.indexOf("aldim") !== -1 || low.indexOf("var") !== -1 || low.indexOf("ekle") !== -1)) {
      var extra = ENGINE.mapTextToOsymCodes(msg, null, "sertifika", DATA.osymCodes);
      if (extra.length) {
        var cs = new Set((STATE.profile.cert_osym_codes || []).concat(extra));
        STATE.profile.cert_osym_codes = Array.from(cs);
        changed.push(extra.join(", "));
      }
    }
    var pm = low.match(/(?:puanim|kpss)\D{0,10}(\d{2}(?:[.,]\d{1,2})?)/);
    if (pm) {
      var val = parseFloat(pm[1].replace(",", "."));
      if (val >= 40 && val <= 100) {
        var st = scoreTypeForEdu(STATE.profile.education_level, STATE.profile.graduation_status);
        if (!STATE.profile.kpss_scores) STATE.profile.kpss_scores = {};
        STATE.profile.kpss_scores[st] = val;
        if (!STATE.profile.kpss_exam_date) STATE.profile.kpss_exam_date = new Date().toISOString().slice(0, 10);
        changed.push(st + " puanı → " + val);
      }
    }
    if (changed.length) {
      recomputeAndSeedSeen();
      await syncProfileToCloud(true);
      renderDashboard();
    }
    return changed;
  }

  function buildDeterministicAdvisorReply(q, changed) {
    var res = DATA.evalResult;
    var prefix = changed.length ? ("Profilin otomatik güncellendi (" + changed.join(", ") + ") ve tüm eşleşmeler yeniden hesaplandı!\n\n") : "";
    var low = ENGINE.normalizeTr(q);

    if (low.indexOf("kil payi") !== -1 || low.indexOf("sertifika") !== -1 || low.indexOf("belge") !== -1) {
      if (!res.cert_impact_summary.length) return prefix + "Mevcut puanınla belge eksikliği nedeniyle kaçırdığın ilave bir kadro görünmüyor.";
      return prefix + "Sertifika Yatırım Getirisi (ROI) Analizin:\n" + res.cert_impact_summary.map(function (c) {
        return "• " + c.code + " (" + c.title + "): +" + c.unlocked_count + " kadro açar (~" + c.weeks + " hafta, " + c.source + ")";
      }).join("\n");
    }

    if (low.indexOf("gecmis") !== -1 || low.indexOf("taban") !== -1 || low.indexOf("kacla") !== -1) {
      var topH = res.historical_matches.slice(0, 4);
      if (!topH.length) return prefix + "Mevcut KPSS puanınla merkezi atamalarda taban puanlar 80+ bandında seyrettiği için 4/B ve İŞKUR kura kanallarına odaklanmanı öneririm.";
      return prefix + "Profiline uyan öne çıkan geçmiş atamalar:\n" + topH.map(function (h) {
        return "• " + h.period + " — " + h.institution + " / " + h.title + " (" + (h.min_score ? "Taban: " + h.min_score : "KPSS'siz") + ", " + h.probability + " olasılık)";
      }).join("\n");
    }

    return prefix +
      "Güncel Analiz Özeti:\n" +
      "• Segment: " + res.roadmap.tier_title + "\n" +
      "• Uygun Canlı İlan: " + res.active_matches.length + " (Yüksek olasılık: " + res.active_matches.filter(function (m) { return m.probability === "Yüksek"; }).length + ")\n" +
      "• Kıl Payı Kaçan Fırsat: " + res.near_misses.length + "\n" +
      "• Öncelikli İlk Adım: " + (res.roadmap.steps_30d[0] || "Aktif ilanları takip et.");
  }

  window.handleAdvisorSubmit = async function (e) {
    if (e) e.preventDefault();
    var inp = document.getElementById("advisor-input");
    var txt = (inp.value || "").trim();
    if (!txt) return;
    inp.value = "";
    STATE.advisorMessages.push({ role: "user", text: txt });
    renderAdvisorChat();

    if (ENT) {
      var chatAcc = ENT.canAccess("unlimited_ai_chat", STATE.memberRecord, STATE.featureFlag);
      if (!chatAcc.allowed) {
        STATE.advisorMessages.push({ role: "bot", text: chatAcc.reason });
        renderAdvisorChat();
        return;
      }
    }
    if (STATE.fbUser && FB) {
      var qRes = await FB.consumeAiQuota(STATE.fbUser);
      if (STATE.memberRecord && qRes && typeof qRes.used === "number") {
        STATE.memberRecord.ai_chat_used = qRes.used;
      }
      if (qRes && qRes.allowed === false) {
        STATE.advisorMessages.push({ role: "bot", text: "Aylık ücretsiz AI sohbet kotanız doldu. Pro üyelik ile sınırsız devam edebilirsiniz." });
        renderAdvisorChat();
        return;
      }
    }

    var changed = await processChatProfileCommands(txt);

    // Opsiyonel kullanıcı API anahtarı tanımlıysa canlı LLM'e sor, yoksa veya hata verirse deterministik danışman yanıtla
    var apiKey = localStorage.getItem("kpr_robot_llm_key") || localStorage.getItem("kpr_ai_key") || "";
    var provUrl = localStorage.getItem("kpr_robot_llm_url") || "https://api.groq.com/openai/v1/chat/completions";
    var model = localStorage.getItem("kpr_robot_llm_model") || "llama-3.3-70b-versatile";

    if (apiKey) {
      try {
        var r = await fetch(provUrl, {
          method: "POST",
          headers: { "Content-Type": "application/json", Authorization: "Bearer " + apiKey },
          body: JSON.stringify({
            model: model,
            temperature: 0.35,
            messages: [
              {
                role: "system",
                content: "Sen Kamu Personel Rehberi Kariyer Robotusun. Adayın profili ve eşleşme verilerine göre Türkçe, net, uydurmasız tavsiye ver. VERİ: " + JSON.stringify({
                  edu: DATA.evalResult.effective_education,
                  score_type: DATA.evalResult.score_type,
                  score: DATA.evalResult.user_score,
                  validity: DATA.evalResult.validity.label,
                  active_count: DATA.evalResult.active_matches.length,
                  near_miss_count: DATA.evalResult.near_misses.length,
                  top_certs: DATA.evalResult.cert_impact_summary,
                  top_jobs: DATA.evalResult.active_matches.slice(0, 4).map(function (j) { return j.institution + " - " + j.title + " (" + j.probability + ")"; })
                })
              },
              { role: "user", content: txt }
            ]
          })
        });
        if (r.ok) {
          var jd = await r.json();
          var reply = (jd.choices && jd.choices[0] && jd.choices[0].message && jd.choices[0].message.content || "").trim();
          if (reply) {
            STATE.advisorMessages.push({ role: "bot", text: (changed.length ? "Profilin güncellendi (" + changed.join(", ") + ").\n\n" : "") + reply });
            renderAdvisorChat();
            return;
          }
        }
      } catch (err) {}
    }

    STATE.advisorMessages.push({ role: "bot", text: buildDeterministicAdvisorReply(txt, changed) });
    renderAdvisorChat();
  };

  function renderProfileEditorTab() {
    var p = STATE.profile;
    var st = scoreTypeForEdu(p.education_level, p.graduation_status);
    document.getElementById("prof-fullname").value = p.full_name || "";
    document.getElementById("prof-edu").value = p.education_level || "lisans";
    document.getElementById("prof-grad").value = p.graduation_status || "mezun";
    document.getElementById("prof-dept").value = p.department_text || "";
    document.getElementById("prof-kpss-score").value = (p.kpss_scores && p.kpss_scores[st]) || "";
    document.getElementById("prof-kpss-date").value = p.kpss_exam_date || "";
    document.getElementById("prof-yds").value = p.yds_score ?? "";
    document.getElementById("prof-certs-text").value = p.certificates_text || "";
    document.getElementById("prof-birth").value = p.birth_year || 1999;
    document.getElementById("prof-cities").value = (p.preferred_cities || []).join(", ");

    var certChecks = document.getElementById("prof-cert-checks");
    certChecks.innerHTML = CERT_CHOICES.map(function (c) {
      var chk = (p.cert_osym_codes || []).indexOf(c.code) !== -1;
      return '<button type="button" class="quick-chip ' + (chk ? "selected" : "") + '" onclick="profToggleCert(\'' + c.code + '\')">' + esc(c.label) + "</button>";
    }).join("");

    document.getElementById("prof-osym-chips").innerHTML =
      (DATA.evalResult.dept_osym_codes || []).concat(DATA.evalResult.cert_osym_codes || []).map(function (c) {
        return '<span class="osym-code-chip" title="' + esc(codeTitle(c)) + '">' + esc(c) + " — " + esc(codeTitle(c).slice(0, 38)) + "</span>";
      }).join("");

    var np = p.notification_preferences || {};
    var tgEl = document.getElementById("prof-telegram-id");
    if (tgEl) tgEl.value = p.telegram_chat_id || "";
    var n1 = document.getElementById("prof-notif-high");
    var n2 = document.getElementById("prof-notif-weekly");
    var n3 = document.getElementById("prof-notif-expiry");
    if (n1) n1.checked = np.instant_high_match !== false;
    if (n2) n2.checked = np.weekly_digest !== false;
    if (n3) n3.checked = np.kpss_expiry_reminder !== false;

    var qs = ENT ? ENT.getQuotaStatus(STATE.memberRecord, STATE.featureFlag) : { tierLabel: "Ücretsiz (Free)", unlimited: true };
    var pbEl = document.getElementById("prof-plan-badge");
    if (pbEl) {
      pbEl.textContent = qs.tierLabel + (qs.unlimited ? " (Tüm Özellikler Açık)" : (" • AI Kota: " + qs.used + "/" + qs.quota));
    }
    var refEl = document.getElementById("prof-ref-code");
    if (refEl) refEl.textContent = (STATE.memberRecord && STATE.memberRecord.referral_code) || "Üye Girişinde Oluşur";
  }

  window.profToggleCert = function (code) {
    var s = new Set(STATE.profile.cert_osym_codes || []);
    if (s.has(code)) s.delete(code); else s.add(code);
    STATE.profile.cert_osym_codes = Array.from(s);
    renderProfileEditorTab();
  };

  window.saveProfileFromForm = async function (e) {
    if (e) e.preventDefault();
    var p = STATE.profile;
    p.full_name = document.getElementById("prof-fullname").value.trim();
    p.education_level = document.getElementById("prof-edu").value;
    p.graduation_status = document.getElementById("prof-grad").value;
    p.department_text = document.getElementById("prof-dept").value.trim();
    p.dept_osym_codes = ENGINE.mapTextToOsymCodes(p.department_text, p.education_level, "mezuniyet", DATA.osymCodes);

    var st = scoreTypeForEdu(p.education_level, p.graduation_status);
    var sc = document.getElementById("prof-kpss-score").value;
    if (!p.kpss_scores) p.kpss_scores = {};
    p.kpss_scores[st] = sc ? parseFloat(sc) : null;
    p.kpss_exam_date = document.getElementById("prof-kpss-date").value || "";

    var yds = document.getElementById("prof-yds").value;
    p.yds_score = yds !== "" ? parseFloat(yds) : null;
    p.certificates_text = document.getElementById("prof-certs-text").value.trim();

    var extraCerts = ENGINE.mapTextToOsymCodes(p.certificates_text, null, "sertifika", DATA.osymCodes);
    p.cert_osym_codes = Array.from(new Set((p.cert_osym_codes || []).concat(extraCerts)));
    p.birth_year = parseInt(document.getElementById("prof-birth").value, 10) || 1999;

    var tgEl = document.getElementById("prof-telegram-id");
    if (tgEl) p.telegram_chat_id = tgEl.value.trim();
    p.notification_preferences = {
      instant_high_match: document.getElementById("prof-notif-high")?.checked !== false,
      weekly_digest: document.getElementById("prof-notif-weekly")?.checked !== false,
      kpss_expiry_reminder: document.getElementById("prof-notif-expiry")?.checked !== false
    };
    if (!p.consent_accepted_at) p.consent_accepted_at = new Date().toISOString();

    var cStr = document.getElementById("prof-cities").value;
    p.preferred_cities = cStr.split(",").map(function (x) { return x.trim(); }).filter(Boolean);
    if (!p.preferred_cities.length) p.preferred_cities = ["Türkiye Geneli"];

    recomputeAndSeedSeen();
    await syncProfileToCloud(false);
    renderDashboard();
    showToast("Aday Profili & Kariyer Dosyan güncellendi!");
  };

  window.copyReferralLink = function () {
    var code = (STATE.memberRecord && STATE.memberRecord.referral_code) || "KPR";
    var url = "https://kamupersonelrehberiniz.me/kariyer-robotu/?ref=" + encodeURIComponent(code);
    if (navigator.clipboard) {
      navigator.clipboard.writeText(url).then(function () {
        showToast("Davet bağlantın kopyalandı!");
      }).catch(function () {});
    }
  };

  window.robotDeleteAccount = async function () {
    if (!STATE.fbUser || !FB) return;
    if (!confirm("KVKK Silme Talebi: Tüm kariyer profiliniz, KPSS/sertifika verileriniz ve Firebase hesabınız kalıcı olarak silinecektir. Onaylıyor musunuz?")) return;
    if (!confirm("Bu işlem geri alınamaz. Hesabınızı kalıcı olarak silmek istediğinize emin misiniz?")) return;
    try {
      await FB.deleteMemberSelf(STATE.fbUser);
      localStorage.removeItem(PROFILE_LS_KEY);
      localStorage.removeItem("kpr_career_guest");
      STATE.fbUser = null;
      STATE.memberRecord = null;
      STATE.profile = createDefaultProfile();
      renderWorkspace();
      showToast("Hesabınız ve tüm verileriniz KVKK kapsamında kalıcı olarak silindi.");
    } catch (err) {
      showToast(FB.translateFirebaseError(err));
    }
  };

  window.openFeedbackModal = function (jobId, jobTitle) {
    document.getElementById("fb-job-id").value = jobId || "";
    document.getElementById("fb-job-title").textContent = jobTitle || "İlan";
    document.getElementById("fb-note").value = "";
    document.getElementById("feedback-modal").classList.add("open");
  };

  window.closeFeedbackModal = function () {
    document.getElementById("feedback-modal").classList.remove("open");
  };

  window.submitMatchFeedbackForm = async function () {
    if (!FB) return;
    var jobId = document.getElementById("fb-job-id").value;
    var jobTitle = document.getElementById("fb-job-title").textContent;
    var reason = document.getElementById("fb-reason").value;
    var note = document.getElementById("fb-note").value.trim();
    try {
      await FB.submitMatchFeedback(STATE.fbUser, { job_id: jobId, job_title: jobTitle, reason: reason, note: note });
      closeFeedbackModal();
      showToast("Geri bildiriminiz yönetici incelemesine iletildi. Teşekkürler!");
    } catch (err) {
      showToast("Bildirim gönderilemedi: " + err.message);
    }
  };

  window.exportProfileJson = function () {
    var payload = {
      exported_at: new Date().toISOString(),
      profile: STATE.profile,
      roadmap: DATA.evalResult && DATA.evalResult.roadmap,
      summary: {
        active_matches: DATA.evalResult ? DATA.evalResult.active_matches.length : 0,
        near_misses: DATA.evalResult ? DATA.evalResult.near_misses.length : 0,
        historical_matches: DATA.evalResult ? DATA.evalResult.historical_matches.length : 0
      }
    };
    var blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "kamu-kariyer-dosyam.json";
    a.click();
  };

  /* ========================================================================
     4. GÖRÜNÜM YÖNETİCİSİ & BAŞLATMA
     ======================================================================== */
  function renderWorkspace() {
    var passiveSec = document.getElementById("robot-passive-view");
    var blockedSec = document.getElementById("robot-blocked-view");
    var previewBanner = document.getElementById("patron-preview-banner");
    var verifyBanner = document.getElementById("email-verify-banner");
    var authSec = document.getElementById("robot-auth-view");
    var wizSec = document.getElementById("robot-onboarding-view");
    var dashSec = document.getElementById("robot-dashboard-view");
    var pill = document.getElementById("robot-cloud-pill");
    var logoutBtn = document.getElementById("robot-logout-btn");
    var switchCloudBtn = document.getElementById("robot-login-cta");
    var guestBtn = document.getElementById("guest-start-btn");

    var hideAll = function () {
      passiveSec.style.display = "none";
      blockedSec.style.display = "none";
      authSec.style.display = "none";
      wizSec.style.display = "none";
      dashSec.style.display = "none";
      verifyBanner.style.display = "none";
    };

    // 1. Yönetici Pasif/Aktif Kapısı
    var flag = STATE.featureFlag || {};
    if (!flag.enabled && !STATE.isPatronPreview) {
      hideAll();
      previewBanner.style.display = "none";
      passiveSec.style.display = "grid";
      document.getElementById("robot-passive-msg").textContent =
        flag.maintenance_message || "Kamu Atama ve Kariyer Rehber Robotu şu anda geliştirme aşamasındadır.";
      pill.className = "status-pill";
      pill.textContent = "Geliştirme Aşamasında";
      logoutBtn.style.display = "none";
      switchCloudBtn.style.display = "none";
      return;
    }

    previewBanner.style.display = (!flag.enabled && STATE.isPatronPreview) ? "flex" : "none";
    if (guestBtn) guestBtn.style.display = flag.allow_guest === false ? "none" : "inline-flex";

    // 2. Kötüye Kullanım / Engellenmiş Hesap Kontrolü
    if (STATE.fbUser && STATE.memberRecord && STATE.memberRecord.is_blocked) {
      hideAll();
      blockedSec.style.display = "grid";
      document.getElementById("robot-blocked-reason").textContent =
        STATE.memberRecord.block_reason || "Kötüye kullanım veya kural ihlali nedeniyle hesabınız yönetici tarafından askıya alınmıştır.";
      pill.className = "status-pill";
      pill.textContent = "Hesap Engelli";
      logoutBtn.style.display = "inline-flex";
      switchCloudBtn.style.display = "none";
      return;
    }

    var isAuthed = Boolean(STATE.fbUser);
    if (isAuthed) {
      pill.className = "status-pill cloud";
      pill.textContent = "Firebase: " + (STATE.fbUser.email || "Bağlı") + (STATE.fbUser.emailVerified ? " ✓" : "");
      logoutBtn.style.display = "inline-flex";
      switchCloudBtn.style.display = "none";
      if (!STATE.fbUser.emailVerified) {
        verifyBanner.style.display = "flex";
        if (flag.require_email_verification) {
          hideAll();
          verifyBanner.style.display = "flex";
          return;
        }
      } else {
        verifyBanner.style.display = "none";
      }
    } else if (STATE.guestMode && flag.allow_guest !== false) {
      pill.className = "status-pill";
      pill.textContent = "Yerel Tarayıcı Taslağı (Misafir)";
      logoutBtn.style.display = "none";
      switchCloudBtn.style.display = "inline-flex";
      verifyBanner.style.display = "none";
    } else {
      pill.className = "status-pill";
      pill.textContent = "Giriş Bekleniyor";
      logoutBtn.style.display = "none";
      switchCloudBtn.style.display = "none";
      verifyBanner.style.display = "none";
    }

    hideAll();
    if (isAuthed && !STATE.fbUser.emailVerified) verifyBanner.style.display = "flex";

    if (!isAuthed && !(STATE.guestMode && flag.allow_guest !== false)) {
      authSec.style.display = "grid";
    } else if (!STATE.profile.onboarding_completed) {
      wizSec.style.display = "grid";
      renderOnboarding();
    } else {
      dashSec.style.display = "block";
      renderDashboard();
    }
  }

  async function boot() {
    loadLocalState();
    var params = new URLSearchParams(window.location.search);
    var refParam = (params.get("ref") || "").trim();
    if (refParam) {
      try { localStorage.setItem("kpr_referred_by", refParam.slice(0, 32)); } catch (e) {}
    }
    var previewExp = 0;
    try { previewExp = parseInt(localStorage.getItem("kpr_patron_preview_exp") || "0", 10); } catch (e) {}
    STATE.isPatronPreview =
      params.get("preview") === "patron" &&
      (Boolean(sessionStorage.getItem("kpr_patron_auth")) || previewExp > Date.now());

    if (FB) {
      var inApp = FB.detectInAppBrowser();
      var inAppEl = document.getElementById("inapp-browser-banner");
      if (inApp.isInApp && inAppEl) {
        inAppEl.style.display = "block";
        var nmEl = document.getElementById("inapp-browser-name");
        if (nmEl) nmEl.textContent = inApp.label;
      }
      await FB.consumeRedirectResult();
    }

    try {
      var res = await Promise.all([
        FB ? FB.fetchRobotFeatureFlag() : Promise.resolve({ enabled: false }),
        fetch("/data/jobs.json").then(function (r) { return r.json(); }),
        fetch("/data/historical_placements.json").then(function (r) { return r.json(); }),
        fetch("/data/osym_codes.json").then(function (r) { return r.json(); })
      ]);
      STATE.featureFlag = res[0] || { enabled: false };
      DATA.jobs = res[1].jobs || [];
      DATA.placements = res[2].placements || [];
      DATA.osymCodes = res[3].codes || [];
      DATA.osymCodes.forEach(function (c) { DATA.codeMap[c.code] = c; });

      if (FB) {
        FB.onAuthStateChanged(async function (user) {
          STATE.fbUser = user || null;
          if (user) {
            await loadProfileFromCloud();
          } else {
            STATE.memberRecord = null;
          }
          renderWorkspace();
        });
      } else {
        renderWorkspace();
      }
    } catch (e) {
      console.error(e);
      showToast("Veri dosyaları yüklenirken bir hata oluştu.");
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
