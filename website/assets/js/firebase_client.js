/* ==========================================================================
   KAMU PERSONEL REHBERİ — FIREBASE AUTH + ÜYELİK & ÖZELLİK BAYRAĞI İSTEMCİSİ
   Proje: kamurehberiniz (Google ile Giriş, E-posta/Şifre, E-posta Doğrulama)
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

  function supaHeaders(extra) {
    return Object.assign({
      apikey: SUPA_KEY,
      Authorization: "Bearer " + SUPA_KEY,
      "Content-Type": "application/json"
    }, extra || {});
  }

  async function fetchRobotFeatureFlag() {
    var fallback = {
      enabled: false,
      allow_guest: true,
      require_email_verification: false,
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

    // Yedek olarak statik patron_config.json oku
    try {
      var cr = await fetch("/data/patron_config.json?t=" + Date.now());
      if (cr.ok) {
        var cfg = await cr.json();
        if (cfg && cfg.career_robot) return Object.assign(fallback, cfg.career_robot);
      }
    } catch (e) {}

    return fallback;
  }

  async function fetchMemberRecord(uid) {
    if (!uid) return null;
    try {
      var r = await fetch(
        SUPA_URL + "/rest/v1/career_members?firebase_uid=eq." + encodeURIComponent(uid) + "&select=*&t=" + Date.now(),
        { headers: supaHeaders() }
      );
      if (r.ok) {
        var rows = await r.json();
        if (rows && rows.length) return rows[0];
      }
    } catch (e) {}
    return null;
  }

  async function upsertMemberRecord(user, profileObj) {
    if (!user || !user.uid) return null;
    var providerId = "password";
    if (user.providerData && user.providerData.length) {
      providerId = user.providerData[0].providerId || "password";
    }
    var p = profileObj || {};
    var nowIso = new Date().toISOString();
    var payload = {
      firebase_uid: user.uid,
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
      last_login_at: nowIso,
      updated_at: nowIso
    };

    try {
      var r = await fetch(SUPA_URL + "/rest/v1/career_members", {
        method: "POST",
        headers: supaHeaders({ Prefer: "resolution=merge-duplicates,return=representation" }),
        body: JSON.stringify(payload)
      });
      if (_db) {
        try {
          _db.collection("career_members").doc(user.uid).set(payload, { merge: true }).catch(function () {});
        } catch (fe) {}
      }
      if (r.ok) {
        var rows = await r.json();
        return (rows && rows[0]) || payload;
      }
    } catch (e) {}
    return payload;
  }

  async function signInWithGoogle() {
    ensureInit();
    var provider = new root.firebase.auth.GoogleAuthProvider();
    provider.setCustomParameters({ prompt: "select_account" });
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
      "auth/unauthorized-domain": "Bu alan adı Firebase Auth Yetkili Alan Adları listesinde tanımlı değil (Firebase Console -> Authentication -> Settings -> Authorized domains kısmına kamupersonelrehberiniz.me ekleyin).",
      "auth/operation-not-allowed": "Bu giriş yöntemi henüz Firebase Console -> Authentication -> Sign-in method bölümünden etkinleştirilmemiş.",
      "auth/too-many-requests": "Çok fazla deneme yapıldı. Lütfen birkaç dakika sonra tekrar deneyin."
    };
    return map[code] || (err && err.message) || "Kimlik doğrulama hatası oluştu.";
  }

  root.KPRFirebase = {
    config: FIREBASE_CONFIG,
    ensureInit: ensureInit,
    fetchRobotFeatureFlag: fetchRobotFeatureFlag,
    fetchMemberRecord: fetchMemberRecord,
    upsertMemberRecord: upsertMemberRecord,
    signInWithGoogle: signInWithGoogle,
    signUpWithEmail: signUpWithEmail,
    signInWithEmail: signInWithEmail,
    sendVerificationEmail: sendVerificationEmail,
    sendPasswordReset: sendPasswordReset,
    signOut: signOut,
    onAuthStateChanged: onAuthStateChanged,
    translateFirebaseError: translateFirebaseError
  };
})(window);
