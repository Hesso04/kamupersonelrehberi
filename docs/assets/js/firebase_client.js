/* ==========================================================================
   KAMU PERSONEL REHBERİ — FIREBASE AUTH + GÜVENLİ RPC & SHORTLIST İSTEMCİSİ (v2.1)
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
  var _lastRobotFlag = null;

  function ensureInit() {
    if (!root.firebase) return false;
    if (!_app) {
      _app = root.firebase.apps && root.firebase.apps.length
        ? root.firebase.app()
        : root.firebase.initializeApp(FIREBASE_CONFIG);
      _auth = root.firebase.auth();
      _auth.languageCode = "tr";
    }
    return true;
  }

  function isFirebaseUserObj(obj) {
    return Boolean(obj && typeof obj === "object" && typeof obj.uid === "string" && typeof obj.getIdToken === "function");
  }

  function resolveUser(userOverride) {
    ensureInit();
    if (isFirebaseUserObj(userOverride)) return userOverride;
    return _auth ? _auth.currentUser : null;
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

  var RPC_TIMEOUT_MS = 8000;
  var RECENT_LOGIN_MAX_AGE_MS = 5 * 60 * 1000;

  function isTokenExpiredError(status, msg) {
    if (status === 401) return true;
    var s = String(msg || "");
    return s.indexOf("UNAUTHORIZED_TOKEN") !== -1 || /jwt\s*expired/i.test(s);
  }

  async function callRpc(rpcName, params, _retryCount) {
    var attempt = Number(_retryCount || 0);
    var payload = params || {};
    var hasAuthToken = Boolean(payload && typeof payload === "object" && typeof payload.p_id_token === "string" && payload.p_id_token.length > 0);
    var controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    var timerId = null;

    if (controller) {
      timerId = setTimeout(function () {
        try { controller.abort(); } catch (e) {}
      }, RPC_TIMEOUT_MS);
    }

    var r;
    try {
      var fetchOpts = {
        method: "POST",
        headers: supaHeaders(),
        body: JSON.stringify(payload),
        cache: "no-store"
      };
      if (controller) fetchOpts.signal = controller.signal;
      r = await fetch(SUPA_URL + "/rest/v1/rpc/" + rpcName, fetchOpts);
    } catch (fetchErr) {
      if (fetchErr && fetchErr.name === "AbortError") {
        var timeoutErr = new Error("Sunucu yanıt vermedi (8 saniye zaman aşımı). Lütfen tekrar deneyin.");
        timeoutErr.code = "RPC_TIMEOUT";
        timeoutErr.status = 408;
        throw timeoutErr;
      }
      throw fetchErr;
    } finally {
      if (timerId !== null) {
        clearTimeout(timerId);
        timerId = null;
      }
    }

    var txt = await r.text();
    var data = null;
    try { data = txt ? JSON.parse(txt) : null; } catch (e) { data = txt; }
    if (!r.ok) {
      var msg = (data && (data.message || data.hint || data.details)) || ("HTTP " + r.status);
      if (attempt === 0 && hasAuthToken && isTokenExpiredError(r.status, msg)) {
        try {
          var freshToken = await getIdToken(true);
          if (freshToken) {
            var retryParams = Object.assign({}, payload, { p_id_token: freshToken });
            return await callRpc(rpcName, retryParams, 1);
          }
        } catch (refreshErr) {
          // Refresh failed; fall through and throw the original RPC error
        }
      }
      var err = new Error(msg);
      err.status = r.status;
      if (String(msg).indexOf("ACCOUNT_BLOCKED") !== -1) err.code = "ACCOUNT_BLOCKED";
      else if (String(msg).indexOf("UNAUTHORIZED_TOKEN") !== -1 || /jwt\s*expired/i.test(String(msg))) err.code = "UNAUTHORIZED_TOKEN";
      else if (String(msg).indexOf("FORBIDDEN_ADMIN") !== -1) err.code = "FORBIDDEN_ADMIN";
      throw err;
    }
    return data;
  }

  async function getIdToken(forceRefresh, userOverride) {
    var targetUser = null;
    var refresh = false;
    if (isFirebaseUserObj(forceRefresh)) {
      targetUser = forceRefresh;
      refresh = Boolean(userOverride);
    } else {
      targetUser = resolveUser(userOverride);
      refresh = Boolean(forceRefresh);
    }
    if (!targetUser) {
      var err = new Error("Aktif kullanıcı oturumu bulunamadı.");
      err.code = "AUTH_REQUIRED";
      throw err;
    }
    return await targetUser.getIdToken(refresh);
  }

  async function fetchRobotFeatureFlag() {
    var fallback = {
      enabled: false,
      allow_guest: true,
      require_email_verification: false,
      paywall_enabled: false,
      checkout_url: "",
      maintenance_message: "Kamu Atama ve Kariyer Rehber Robotu şu anda geliştirme ve test aşamasındadır. Tamamlandığında burada aktif edilecektir.",
      updated_at: null
    };

    try {
      var rpcResp = await fetch(SUPA_URL + "/rest/v1/rpc/rpc_public_get_career_robot_flag", {
        method: "POST",
        headers: supaHeaders(),
        body: "{}",
        cache: "no-store"
      });
      if (rpcResp.ok) {
        var rpcFlag = await rpcResp.json();
        if (rpcFlag && typeof rpcFlag === "object" && !Array.isArray(rpcFlag)) {
          _lastRobotFlag = Object.assign({}, fallback, rpcFlag);
          return _lastRobotFlag;
        }
      }
    } catch (e) {}

    try {
      var r = await fetch(
        SUPA_URL + "/rest/v1/site_feature_flags?key=eq.career_robot&select=value",
        { headers: supaHeaders(), cache: "no-store" }
      );
      if (r.ok) {
        var rows = await r.json();
        if (rows && rows.length && rows[0].value) {
          _lastRobotFlag = Object.assign({}, fallback, rows[0].value);
          return _lastRobotFlag;
        }
      }
    } catch (e) {}

    try {
      var cr = await fetch("/data/patron_config.json", { cache: "no-store" });
      if (cr.ok) {
        var cfg = await cr.json();
        if (cfg && cfg.career_robot) {
          _lastRobotFlag = Object.assign({}, fallback, cfg.career_robot);
          return _lastRobotFlag;
        }
      }
    } catch (e) {}

    _lastRobotFlag = fallback;
    return fallback;
  }

  async function fetchMemberRecord(user) {
    var targetUser = resolveUser(user);
    if (!targetUser || !targetUser.uid) return null;
    var token = await getIdToken(false, targetUser);
    var rec = await callRpc("rpc_member_get_self", {
      p_firebase_uid: targetUser.uid,
      p_id_token: token
    });
    return rec || null;
  }

  async function upsertMemberRecord(user, profileObj) {
    var targetUser = isFirebaseUserObj(user) ? user : resolveUser(null);
    var p = isFirebaseUserObj(user) ? (profileObj || {}) : (user || {});
    if (!targetUser || !targetUser.uid) return null;

    var providerId = "password";
    if (targetUser.providerData && targetUser.providerData.length) {
      providerId = targetUser.providerData[0].providerId || "password";
    }
    var token = await getIdToken(false, targetUser);

    var payload = {
      email: targetUser.email || "",
      full_name: p.full_name || targetUser.displayName || "",
      photo_url: targetUser.photoURL || "",
      auth_provider: providerId,
      email_verified: Boolean(targetUser.emailVerified),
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
      consent_accepted: Boolean(p.consent_accepted || p.consent_accepted_at),
      consent_version: p.consent_version || "v1.0",
      telegram_chat_id: p.telegram_chat_id || "",
      notification_preferences: p.notification_preferences || { instant_high_match: true, weekly_digest: true, kpss_expiry_reminder: true },
      referred_by: p.referred_by || "",
      exam_profiles: p.exam_profiles || {}
    };

    var saved = await callRpc("rpc_member_upsert_self", {
      p_firebase_uid: targetUser.uid,
      p_id_token: token,
      p_payload: payload
    });
    return saved || payload;
  }

  async function deleteMemberSelf(user) {
    var targetUser = resolveUser(user);
    if (!targetUser || !targetUser.uid) return false;

    // Split-brain koruması: Supabase kaydını silmeden önce oturum tazeliğini (< 5 dk) doğrula
    if (typeof targetUser.getIdTokenResult === "function") {
      var tokenResult = await targetUser.getIdTokenResult();
      var authTimeMs = NaN;
      if (tokenResult) {
        if (tokenResult.authTime) authTimeMs = Date.parse(tokenResult.authTime);
        if (isNaN(authTimeMs) && tokenResult.claims && tokenResult.claims.auth_time) {
          authTimeMs = Number(tokenResult.claims.auth_time) * 1000;
        }
      }
      if (!isNaN(authTimeMs) && (Date.now() - authTimeMs) >= RECENT_LOGIN_MAX_AGE_MS) {
        var staleErr = new Error("Güvenlik gereği hesap silme için son 5 dakika içinde giriş yapmış olmalısınız. Çıkış yapıp tekrar giriş yaparak deneyin.");
        staleErr.code = "requires_recent_login";
        staleErr.requires_recent_login = true;
        throw staleErr;
      }
    }

    var token = await getIdToken(true, targetUser);

    await callRpc("rpc_member_delete_self", {
      p_firebase_uid: targetUser.uid,
      p_id_token: token
    });

    try {
      await targetUser.delete();
    } catch (ae) {
      if (ae && ae.code === "auth/requires-recent-login") {
        var reauthErr = new Error("Güvenlik gereği hesabınızı silmeden önce çıkış yapıp yeniden giriş yapın.");
        reauthErr.code = "requires_recent_login";
        reauthErr.firebaseCode = "auth/requires-recent-login";
        reauthErr.requires_recent_login = true;
        reauthErr.dbDeleted = true;
        throw reauthErr;
      }
      if (ae && typeof ae === "object") {
        ae.dbDeleted = true;
      }
      throw ae;
    }
    return true;
  }

  async function consumeAiQuota(user, opts) {
    var targetUser = isFirebaseUserObj(user) ? user : resolveUser(null);
    var options = (opts && typeof opts === "object")
      ? opts
      : (!isFirebaseUserObj(user) && user && typeof user === "object" ? user : {});
    var paywallEnabled = Boolean(
      options.paywallEnabled ?? options.paywall_enabled ?? (_lastRobotFlag && _lastRobotFlag.paywall_enabled)
    );

    if (!targetUser || !targetUser.uid) {
      return {
        allowed: true,
        guest: true,
        blocked: false,
        remaining: paywallEnabled ? 3 : 15,
        quota: paywallEnabled ? 3 : 15,
        plan_tier: "free",
        paywall_enabled: paywallEnabled
      };
    }

    try {
      var token = await getIdToken(false, targetUser);
      var res = await callRpc("rpc_member_consume_ai_quota", {
        p_firebase_uid: targetUser.uid,
        p_id_token: token
      });
      return Object.assign({ blocked: false }, res || {});
    } catch (e) {
      var msg = (e && e.message) ? String(e.message) : "";
      if ((e && e.code === "ACCOUNT_BLOCKED") || msg.indexOf("ACCOUNT_BLOCKED") !== -1) {
        return {
          allowed: false,
          blocked: true,
          plan_tier: "free",
          remaining: 0,
          code: "ACCOUNT_BLOCKED",
          error: "Hesabınız askıya alınmıştır. Destek için iletişim sayfasından ulaşabilirsiniz."
        };
      }
      if (
        paywallEnabled
        || (e && (e.status === 401 || e.status === 403 || e.code === "UNAUTHORIZED_TOKEN" || e.code === "AUTH_REQUIRED"))
      ) {
        return {
          allowed: false,
          blocked: false,
          plan_tier: "free",
          remaining: 0,
          code: (e && e.code) || "QUOTA_CHECK_FAILED",
          error: msg || "AI sohbet kotası doğrulanamadı. Lütfen bağlantınızı kontrol edip tekrar deneyin."
        };
      }
      return {
        allowed: true,
        blocked: false,
        remaining: 15,
        plan_tier: "free",
        paywall_enabled: false,
        error: msg
      };
    }
  }

  async function listShortlist(user) {
    var targetUser = resolveUser(user);
    if (!targetUser || !targetUser.uid) {
      var err = new Error("Kaydedilen ilan listesi için üye girişi gereklidir.");
      err.code = "AUTH_REQUIRED";
      throw err;
    }
    var token = await getIdToken(false, targetUser);
    var rows = await callRpc("rpc_member_shortlist_list", {
      p_id_token: token,
      p_uid: targetUser.uid
    });
    return Array.isArray(rows) ? rows : [];
  }

  async function upsertShortlistItem(item, user) {
    var targetUser = null;
    var payloadItem = item;
    if (isFirebaseUserObj(item)) {
      targetUser = item;
      payloadItem = user;
    } else {
      targetUser = resolveUser(user);
    }
    if (!targetUser || !targetUser.uid) {
      var err = new Error("İlan kaydetmek için üye girişi gereklidir.");
      err.code = "AUTH_REQUIRED";
      throw err;
    }
    var token = await getIdToken(false, targetUser);
    return await callRpc("rpc_member_shortlist_upsert", {
      p_id_token: token,
      p_uid: targetUser.uid,
      p_item: payloadItem || {}
    });
  }

  async function deleteShortlistItem(jobId, user) {
    var targetUser = null;
    var targetJobId = jobId;
    if (isFirebaseUserObj(jobId)) {
      targetUser = jobId;
      targetJobId = user;
    } else {
      targetUser = resolveUser(user);
    }
    if (!targetUser || !targetUser.uid) {
      var err = new Error("Kaydedilen ilanı silmek için üye girişi gereklidir.");
      err.code = "AUTH_REQUIRED";
      throw err;
    }
    var token = await getIdToken(false, targetUser);
    return await callRpc("rpc_member_shortlist_delete", {
      p_id_token: token,
      p_uid: targetUser.uid,
      p_job_id: String(targetJobId || "")
    });
  }

  async function submitMatchFeedback(user, fb) {
    var targetUser = isFirebaseUserObj(user) ? user : resolveUser(null);
    var feedback = isFirebaseUserObj(user) ? (fb || {}) : (user || {});
    var params = {
      p_job_id: String(feedback.job_id || "unknown"),
      p_job_title: String(feedback.job_title || ""),
      p_reason: String(feedback.reason || "Diğer"),
      p_note: String(feedback.note || ""),
      p_firebase_uid: null,
      p_id_token: null
    };
    if (targetUser && targetUser.uid) {
      params.p_firebase_uid = targetUser.uid;
      params.p_id_token = await getIdToken(false, targetUser);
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
    var idToken = await getIdToken(true, user);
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
      "requires_recent_login": "Güvenlik gereği hesabınızı silmeden önce çıkış yapıp yeniden giriş yapın.",
      "auth/unauthorized-domain": "Bu alan adı Firebase Auth Yetkili Alan Adları listesinde tanımlı değil.",
      "auth/operation-not-allowed": "Bu giriş yöntemi henüz Firebase Console -> Authentication -> Sign-in method bölümünden etkinleştirilmemiş.",
      "auth/too-many-requests": "Çok fazla deneme yapıldı. Lütfen birkaç dakika sonra tekrar deneyin.",
      "ACCOUNT_BLOCKED": "Hesabınız askıya alınmıştır. Destek için iletişim sayfasından ulaşabilirsiniz.",
      "AUTH_REQUIRED": "Bu işlem için üye girişi yapmanız gerekmektedir.",
      "UNAUTHORIZED_TOKEN": "Oturum doğrulaması geçersiz veya süresi dolmuş. Lütfen yeniden giriş yapın.",
      "RPC_TIMEOUT": "Sunucu yanıt vermedi (zaman aşımı). Lütfen bağlantınızı kontrol edip tekrar deneyin."
    };
    return map[code] || (err && err.message) || "Kimlik doğrulama hatası oluştu.";
  }

  root.KPRFirebase = {
    config: FIREBASE_CONFIG,
    ensureInit: ensureInit,
    detectInAppBrowser: detectInAppBrowser,
    callRpc: callRpc,
    getIdToken: getIdToken,
    fetchRobotFeatureFlag: fetchRobotFeatureFlag,
    fetchMemberRecord: fetchMemberRecord,
    upsertMemberRecord: upsertMemberRecord,
    deleteMemberSelf: deleteMemberSelf,
    consumeAiQuota: consumeAiQuota,
    listShortlist: listShortlist,
    upsertShortlistItem: upsertShortlistItem,
    deleteShortlistItem: deleteShortlistItem,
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
