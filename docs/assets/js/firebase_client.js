/* ==========================================================================
   KAMU PERSONEL REHBERİ — FIREBASE AUTH + GÜVENLİ RPC & IN-APP BROWSER İSTEMCİSİ
   Proje: kamurehberiniz (Google / E-posta Doğrulama / Patron Admin JWT / Strict RPC)
   ========================================================================== */
(function (root) {
  "use strict";

  var FIREBASE_CONFIG = {
    apiKey: "AIzaSyB-cYc5zpqiGKvULpqagJiIHOdeXRmBS7E",
    authDomain: "kamurehberiniz.firebaseapp.com",
    projectId: "kamurehberiniz",
    storageBucket: "kamurehberiniz.firebasestorage.app",
    messagingSenderId: "179193448956",
    appId: "1:179193448956:web:0db2a6480196ffe8c8ca79",
    measurementId: "G-G1SW8MNVK2"
  };

  var SUPA_URL = "https://lxffirosgbrfptnbjvdg.supabase.co";
  var SUPA_KEY = "sb_publishable_VHW7Sg89AM9NV6DqOHLTzQ_BMO4BBV9";

  var _app = null;
  var _auth = null;
  var _db = null;

  function ensureInit() {
    if (!root.firebase) return false;
    if (!_app) {
      _app = root.firebase.apps && root.firebase.apps.length
        ? root.firebase.app()
        : root.firebase.initializeApp(FIREBASE_CONFIG);
      _auth = root.firebase.auth();
      _auth.languageCode = "tr";
      try {
        if (root.firebase.firestore) _db = root.firebase.firestore();
      } catch (e) {}
    }
    return true;
  }

  function detectInAppBrowser() {
    var ua = (navigator.userAgent || navigator.vendor || "").toLowerCase();
    if (ua.indexOf("instagram") !== -1) return { isInApp: true, source: "instagram", label: "Instagram Uygulama İçi Tarayıcı" };
    if (ua.indexOf("telegram") !== -1 || ua.indexOf("tgweb") !== -1) return { isInApp: true, source: "telegram", label: "Telegram Uygulama İçi Tarayıcı" };
    if (ua.indexOf("fban") !== -1 || ua.indexOf("fbav") !== -1) return { isInApp: true, source: "facebook", label: "Facebook Uygulama İçi Tarayıcı" };
    if (ua.indexOf("; wv)") !== -1 || ua.indexOf("wv)") !== -1) return { isInApp: true, source: "webview", label: "Uygulama İçi Tarayıcı" };
    return { isInApp: false, source: "", label: "" };
  }

  function supaHeaders(extra) {
    return Object.assign({
      apikey: SUPA_KEY,
      Authorization: "Bearer " + SUPA_KEY,
      "Content-Type": "application/json"
    }, extra || {});
  }

  async function callRpc(rpcName, params) {
    var r = await fetch(SUPA_URL + "/rest/v1/rpc/" + rpcName, {
      method: "POST",
      headers: supaHeaders(),
      body: JSON.stringify(params || {})
    });
    var txt = await r.text();
    var data = null;
    try { data = txt ? JSON.parse(txt) : null; } catch (e) { data = txt; }
    if (!r.ok) {
      var msg = (data && (data.message || data.hint || data.details)) || ("HTTP " + r.status);
      var err = new Error(msg);
      err.status = r.status;
      throw err;
    }
    return data;
  }

  async function fetchRobotFeatureFlag() {
    var fallback = {
      enabled: false,
      allow_guest: true,
      require_email_verification: false,
      paywall_enabled: false,
      checkout_url: "",
      maintenance_message: "Kamu Atama ve Kariyer Rehber Robotu şu anda geliştirme ve test aşamasındadır. Tamamlandığında burada aktif edilecektir."
    };
    try {
      var r = await fetch(
        SUPA_URL + "/rest/v1/site_feature_flags?key=eq.career_robot&select=value&t=" + Date.now(),
        { headers: supaHeaders() }
      );
      if (r.ok) {
        var rows = await r.json();
        if (rows && rows.length && rows[0].value) {
          return Object.assign(fallback, rows[0].value);
        }
      }
    } catch (e) {}

    try {
      var cr = await fetch("/data/patron_config.json?t=" + Date.now());
      if (cr.ok) {
        var cfg = await cr.json();
        if (cfg && cfg.career_robot) return Object.assign(fallback, cfg.career_robot);
      }
    } catch (e) {}

    return fallback;
  }

  async function fetchMemberRecord(user) {
    if (!user || !user.uid) return null;
    try {
      var token = await user.getIdToken();
      return await callRpc("rpc_member_get_self", {
        p_firebase_uid: user.uid,
        p_id_token: token
      });
    } catch (e) {
      return null;
    }
  }

  async function upsertMemberRecord(user, profileObj) {
    if (!user || !user.uid) return null;
    var providerId = "password";
    if (user.providerData && user.providerData.length) {
      providerId = user.providerData[0].providerId || "password";
    }
    var p = profileObj || {};
    var token = await user.getIdToken();

    var payload = {
      email: user.email || "",
      full_name: p.full_name || user.displayName || "",
      photo_url: user.photoURL || "",
      auth_provider: providerId,
      email_verified: Boolean(user.emailVerified),
      education_level: p.education_level || "lisans",
      graduation_status: p.graduation_status || "mezun",
      department_text: p.department_text || "",
      dept_osym_codes: p.dept_osym_codes || [],
      kpss_scores: p.kpss_scores || {},
      kpss_exam_date: p.kpss_exam_date || "",
      yds_score: (p.yds_score !== null && p.yds_score !== undefined && p.yds_score !== "") ? Number(p.yds_score) : null,
      cert_osym_codes: p.cert_osym_codes || [],
      onboarding_completed: Boolean(p.onboarding_completed),
      profile_json: p,
      consent_accepted_at: p.consent_accepted_at || null,
      consent_version: p.consent_version || "v1.0",
      telegram_chat_id: p.telegram_chat_id || "",
      notification_preferences: p.notification_preferences || { instant_high_match: true, weekly_digest: true, kpss_expiry_reminder: true },
      referred_by: p.referred_by || "",
      exam_profiles: p.exam_profiles || {}
    };

    var saved = await callRpc("rpc_member_upsert_self", {
      p_firebase_uid: user.uid,
      p_id_token: token,
      p_payload: payload
    });

    if (_db) {
      try {
        _db.collection("career_members").doc(user.uid).set(payload, { merge: true }).catch(function () {});
      } catch (fe) {}
    }
    return saved || payload;
  }

  async function deleteMemberSelf(user) {
    if (!user || !user.uid) return false;
    var token = await user.getIdToken(true);
    await callRpc("rpc_member_delete_self", {
      p_firebase_uid: user.uid,
      p_id_token: token
    });
    if (_db) {
      try { await _db.collection("career_members").doc(user.uid).delete(); } catch (fe) {}
    }
    try { await user.delete(); } catch (ae) {}
    return true;
  }

  async function consumeAiQuota(user) {
    if (!user || !user.uid) return { allowed: true, remaining: 15, plan_tier: "free" };
    try {
      var token = await user.getIdToken();
      return await callRpc("rpc_member_consume_ai_quota", {
        p_firebase_uid: user.uid,
        p_id_token: token
      });
    } catch (e) {
      return { allowed: true, remaining: 15, plan_tier: "free" };
    }
  }

  async function submitMatchFeedback(user, fb) {
    var params = {
      p_job_id: String((fb && fb.job_id) || "unknown"),
      p_job_title: String((fb && fb.job_title) || ""),
      p_reason: String((fb && fb.reason) || "Diğer"),
      p_note: String((fb && fb.note) || ""),
      p_firebase_uid: null,
      p_id_token: null
    };
    if (user && user.uid) {
      params.p_firebase_uid = user.uid;
      params.p_id_token = await user.getIdToken();
    }
    return await callRpc("rpc_submit_match_feedback", params);
  }

  async function consumeRedirectResult() {
    ensureInit();
    if (!_auth) return null;
    try {
      return await _auth.getRedirectResult();
    } catch (e) {
      return null;
    }
  }

  async function signInWithGoogle() {
    ensureInit();
    var provider = new root.firebase.auth.GoogleAuthProvider();
    provider.setCustomParameters({ prompt: "select_account" });
    var inApp = detectInAppBrowser();
    if (inApp.isInApp) {
      return await _auth.signInWithRedirect(provider);
    }
    try {
      return await _auth.signInWithPopup(provider);
    } catch (err) {
      if (err && (err.code === "auth/popup-blocked" || err.code === "auth/operation-not-supported-in-this-environment")) {
        return await _auth.signInWithRedirect(provider);
      }
      throw err;
    }
  }

  async function signUpWithEmail(email, password, displayName) {
    ensureInit();
    var cred = await _auth.createUserWithEmailAndPassword(email, password);
    if (displayName && cred.user) {
      try { await cred.user.updateProfile({ displayName: displayName }); } catch (e) {}
    }
    if (cred.user && !cred.user.emailVerified) {
      try { await cred.user.sendEmailVerification(); } catch (e) {}
    }
    return cred;
  }

  async function signInWithEmail(email, password) {
    ensureInit();
    return await _auth.signInWithEmailAndPassword(email, password);
  }

  async function sendVerificationEmail() {
    ensureInit();
    if (_auth.currentUser) {
      await _auth.currentUser.sendEmailVerification();
      return true;
    }
    return false;
  }

  async function sendPasswordReset(email) {
    ensureInit();
    await _auth.sendPasswordResetEmail(email);
  }

  async function signOut() {
    ensureInit();
    if (_auth) await _auth.signOut();
  }

  function getCurrentUser() {
    ensureInit();
    return _auth ? _auth.currentUser : null;
  }

  async function patronCallRpc(rpcName, extraParams) {
    ensureInit();
    var user = _auth ? _auth.currentUser : null;
    if (!user) {
      var err = new Error("Önce yetkili Firebase yönetici hesabıyla bağlanın.");
      err.code = "ADMIN_AUTH_REQUIRED";
      throw err;
    }
    var idToken = await user.getIdToken(true);
    return await callRpc(rpcName, Object.assign({
      p_id_token: idToken,
      p_admin_uid: user.uid
    }, extraParams || {}));
  }

  function onAuthStateChanged(cb) {
    if (!ensureInit()) {
      cb(null);
      return function () {};
    }
    return _auth.onAuthStateChanged(cb);
  }

  function translateFirebaseError(err) {
    var code = (err && err.code) || "";
    var map = {
      "auth/email-already-in-use": "Bu e-posta adresi zaten kayıtlı. Giriş yapmayı deneyin.",
      "auth/invalid-email": "Geçersiz e-posta adresi.",
      "auth/weak-password": "Şifre en az 6 karakter olmalıdır.",
      "auth/user-not-found": "Bu e-posta ile kayıtlı hesap bulunamadı.",
      "auth/wrong-password": "Şifre hatalı.",
      "auth/invalid-credential": "E-posta veya şifre hatalı.",
      "auth/popup-closed-by-user": "Google giriş penceresi kapatıldı.",
      "auth/requires-recent-login": "Güvenlik gereği hesabınızı silmeden önce çıkış yapıp yeniden giriş yapın.",
      "auth/unauthorized-domain": "Bu alan adı Firebase Auth Yetkili Alan Adları listesinde tanımlı değil.",
      "auth/operation-not-allowed": "Bu giriş yöntemi henüz Firebase Console -> Authentication -> Sign-in method bölümünden etkinleştirilmemiş.",
      "auth/too-many-requests": "Çok fazla deneme yapıldı. Lütfen birkaç dakika sonra tekrar deneyin."
    };
    return map[code] || (err && err.message) || "Kimlik doğrulama hatası oluştu.";
  }

  root.KPRFirebase = {
    config: FIREBASE_CONFIG,
    ensureInit: ensureInit,
    detectInAppBrowser: detectInAppBrowser,
    callRpc: callRpc,
    fetchRobotFeatureFlag: fetchRobotFeatureFlag,
    fetchMemberRecord: fetchMemberRecord,
    upsertMemberRecord: upsertMemberRecord,
    deleteMemberSelf: deleteMemberSelf,
    consumeAiQuota: consumeAiQuota,
    submitMatchFeedback: submitMatchFeedback,
    consumeRedirectResult: consumeRedirectResult,
    signInWithGoogle: signInWithGoogle,
    signUpWithEmail: signUpWithEmail,
    signInWithEmail: signInWithEmail,
    sendVerificationEmail: sendVerificationEmail,
    sendPasswordReset: sendPasswordReset,
    signOut: signOut,
    getCurrentUser: getCurrentUser,
    patronCallRpc: patronCallRpc,
    onAuthStateChanged: onAuthStateChanged,
    translateFirebaseError: translateFirebaseError
  };
})(window);
