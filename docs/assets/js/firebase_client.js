/* ==========================================================================
   KAMU PERSONEL REHBERİ — FIREBASE AUTH + GÜVENLİ RPC & SHORTLIST İSTEMCİSİ (v2.2)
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
    var nav = typeof navigator !== "undefined" ? navigator : null;
    var ua = ((nav && (nav.userAgent || nav.vendor)) || "").toLowerCase();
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

  var RPC_TIMEOUT_MS = 15000;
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
        var timeoutErr = new Error("Sunucu yanıt vermedi (15 saniye zaman aşımı). Lütfen tekrar deneyin.");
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
      var msgStr = String(msg || "");
      var pgCode = (data && data.code) ? String(data.code) : "";
      if (r.status === 404 || pgCode === "PGRST202" || /could not find the function/i.test(msgStr)) err.code = "SCHEMA_NOT_READY";
      else if (msgStr.indexOf("ACCOUNT_BLOCKED") !== -1) err.code = "ACCOUNT_BLOCKED";
      else if (msgStr.indexOf("MESSAGING_MUTED") !== -1) err.code = "MESSAGING_MUTED";
      else if (msgStr.indexOf("RATE_LIMIT_OPEN_THREADS") !== -1) err.code = "RATE_LIMIT_OPEN_THREADS";
      else if (msgStr.indexOf("RATE_LIMIT_DAILY") !== -1) err.code = "RATE_LIMIT_DAILY";
      else if (msgStr.indexOf("RATE_LIMIT_COOLDOWN") !== -1) err.code = "RATE_LIMIT_COOLDOWN";
      else if (msgStr.indexOf("RATE_LIMIT_REPLY") !== -1) err.code = "RATE_LIMIT_REPLY";
      else if (msgStr.indexOf("THREAD_CLOSED") !== -1) err.code = "THREAD_CLOSED";
      else if (msgStr.indexOf("BROADCAST_READONLY") !== -1) err.code = "BROADCAST_READONLY";
      else if (msgStr.indexOf("INVALID_CATEGORY") !== -1) err.code = "INVALID_CATEGORY";
      else if (msgStr.indexOf("INVALID_SUBJECT") !== -1) err.code = "INVALID_SUBJECT";
      else if (msgStr.indexOf("INVALID_BODY") !== -1) err.code = "INVALID_BODY";
      else if (msgStr.indexOf("UNAUTHORIZED_TOKEN") !== -1 || /jwt\s*expired/i.test(msgStr)) err.code = "UNAUTHORIZED_TOKEN";
      else if (msgStr.indexOf("FORBIDDEN_ADMIN") !== -1) err.code = "FORBIDDEN_ADMIN";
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
      preview_paywall: false,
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

  var DEFAULT_NOTIFICATION_CHANNELS = {
    email_enabled: false,
    email_address: "",
    telegram_enabled: false,
    telegram_chat_id: "",
    web_push_enabled: false,
    alert_new_match: true,
    alert_deadline_3d: true,
    alert_applied_expiry: true
  };

  function isPlainObject(val) {
    return Boolean(val && typeof val === "object" && !Array.isArray(val));
  }

  function sanitizeEmailAddress(raw) {
    if (typeof raw !== "string") return "";
    var cleaned = raw.trim().replace(/[\s"'<>`\r\n\t]/g, "").slice(0, 160);
    if (!cleaned) return "";
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(cleaned)) return "";
    return cleaned;
  }

  function sanitizeTelegramChatId(raw) {
    if (raw === null || raw === undefined) return "";
    var cleaned = String(raw).trim().replace(/[\s"'<>`\r\n\t]/g, "").slice(0, 64);
    if (!cleaned) return "";
    if (/^-?\d{4,20}$/.test(cleaned)) return cleaned;
    if (/^@[A-Za-z0-9_]{4,32}$/.test(cleaned)) return cleaned;
    return cleaned.replace(/[^A-Za-z0-9_@-]/g, "").slice(0, 64);
  }

  function sanitizeNotificationChannels(raw, fallbackEmail, fallbackChatId) {
    var src = isPlainObject(raw) ? raw : {};
    var rawEmail = src.email_address !== undefined ? src.email_address : (fallbackEmail || "");
    var rawChatId = src.telegram_chat_id !== undefined ? src.telegram_chat_id : (fallbackChatId || "");
    return {
      email_enabled: Boolean(src.email_enabled),
      email_address: sanitizeEmailAddress(rawEmail),
      telegram_enabled: Boolean(src.telegram_enabled),
      telegram_chat_id: sanitizeTelegramChatId(rawChatId),
      web_push_enabled: Boolean(src.web_push_enabled),
      alert_new_match: src.alert_new_match === undefined ? true : Boolean(src.alert_new_match),
      alert_deadline_3d: src.alert_deadline_3d === undefined ? true : Boolean(src.alert_deadline_3d),
      alert_applied_expiry: src.alert_applied_expiry === undefined ? true : Boolean(src.alert_applied_expiry)
    };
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

    var innerProfile = isPlainObject(p.profile_json) ? p.profile_json : null;
    var profileJsonOut = innerProfile ? Object.assign({}, innerProfile) : Object.assign({}, p);
    if (innerProfile) {
      Object.keys(p).forEach(function (k) {
        if (k !== "profile_json" && p[k] !== undefined) {
          if (k === "legal_consents" && p[k] === null) return;
          profileJsonOut[k] = p[k];
        }
      });
    }
    delete profileJsonOut.profile_json;
    if (profileJsonOut.legal_consents === null || profileJsonOut.legal_consents === undefined) {
      delete profileJsonOut.legal_consents;
    }

    var rawNotifChannels = isPlainObject(p.notification_channels)
      ? p.notification_channels
      : (innerProfile && isPlainObject(innerProfile.notification_channels) ? innerProfile.notification_channels : null);

    var explicitChatId = p.telegram_chat_id !== undefined
      ? p.telegram_chat_id
      : (innerProfile && innerProfile.telegram_chat_id !== undefined ? innerProfile.telegram_chat_id : undefined);

    var explicitNotifPrefs = isPlainObject(p.notification_preferences)
      ? p.notification_preferences
      : (innerProfile && isPlainObject(innerProfile.notification_preferences) ? innerProfile.notification_preferences : undefined);

    var cleanNotifChannels = null;
    if (rawNotifChannels) {
      cleanNotifChannels = sanitizeNotificationChannels(
        rawNotifChannels,
        targetUser.email || "",
        explicitChatId !== undefined ? explicitChatId : ""
      );
      profileJsonOut.notification_channels = cleanNotifChannels;
    }

    var hasLegalAccepted = Boolean(
      p.consent_accepted ||
      p.consent_accepted_at ||
      (profileJsonOut.legal_consents && profileJsonOut.legal_consents.terms_accepted)
    );
    var resolvedConsentAt = p.consent_accepted_at || (hasLegalAccepted ? new Date().toISOString() : null);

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
      profile_json: profileJsonOut,
      consent_accepted: hasLegalAccepted,
      consent_accepted_at: resolvedConsentAt,
      consent_version: p.consent_version || "v1.0",
      referred_by: p.referred_by || "",
      exam_profiles: p.exam_profiles || {}
    };

    if (cleanNotifChannels) {
      payload.notification_channels = cleanNotifChannels;
      if (rawNotifChannels.telegram_chat_id !== undefined || cleanNotifChannels.telegram_chat_id) {
        payload.telegram_chat_id = cleanNotifChannels.telegram_chat_id;
      } else if (explicitChatId !== undefined) {
        payload.telegram_chat_id = sanitizeTelegramChatId(explicitChatId);
      }
      var mergedPrefs = Object.assign(
        { instant_high_match: true, weekly_digest: true, kpss_expiry_reminder: true },
        explicitNotifPrefs || {},
        {
          instant_high_match: cleanNotifChannels.alert_new_match,
          alert_new_match: cleanNotifChannels.alert_new_match,
          alert_deadline_3d: cleanNotifChannels.alert_deadline_3d,
          alert_applied_expiry: cleanNotifChannels.alert_applied_expiry,
          email_enabled: cleanNotifChannels.email_enabled,
          telegram_enabled: cleanNotifChannels.telegram_enabled,
          web_push_enabled: cleanNotifChannels.web_push_enabled
        }
      );
      if (cleanNotifChannels.email_address) {
        mergedPrefs.email_address = cleanNotifChannels.email_address;
      }
      payload.notification_preferences = mergedPrefs;
    } else {
      if (explicitChatId !== undefined) {
        payload.telegram_chat_id = sanitizeTelegramChatId(explicitChatId);
      }
      if (explicitNotifPrefs !== undefined) {
        payload.notification_preferences = explicitNotifPrefs;
      }
    }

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

  async function listMemberInbox(user) {
    var targetUser = resolveUser(user);
    if (!targetUser || !targetUser.uid) {
      var err = new Error("Mesaj kutusunu görüntülemek için üye girişi gereklidir.");
      err.code = "AUTH_REQUIRED";
      throw err;
    }
    var token = await getIdToken(false, targetUser);
    return await callRpc("rpc_member_inbox_list", {
      p_firebase_uid: targetUser.uid,
      p_id_token: token
    });
  }

  async function createSupportThread(payload, user) {
    var targetUser = isFirebaseUserObj(payload) ? payload : resolveUser(user);
    var data = isFirebaseUserObj(payload) ? (user || {}) : (payload || {});
    if (!targetUser || !targetUser.uid) {
      var err = new Error("Destek talebi göndermek için üye girişi gereklidir.");
      err.code = "AUTH_REQUIRED";
      throw err;
    }
    var token = await getIdToken(false, targetUser);
    return await callRpc("rpc_member_create_thread", {
      p_firebase_uid: targetUser.uid,
      p_id_token: token,
      p_category: String(data.category || "destek"),
      p_subject: String(data.subject || "").trim(),
      p_body: String(data.body || "").trim()
    });
  }

  async function replySupportThread(threadId, body, user) {
    var targetUser = resolveUser(user);
    if (!targetUser || !targetUser.uid) {
      var err = new Error("Mesaj yanıtlamak için üye girişi gereklidir.");
      err.code = "AUTH_REQUIRED";
      throw err;
    }
    var token = await getIdToken(false, targetUser);
    return await callRpc("rpc_member_reply_thread", {
      p_firebase_uid: targetUser.uid,
      p_id_token: token,
      p_thread_id: Number(threadId),
      p_body: String(body || "").trim()
    });
  }

  async function markInboxThreadRead(threadId, user) {
    var targetUser = resolveUser(user);
    if (!targetUser || !targetUser.uid) return null;
    var token = await getIdToken(false, targetUser);
    return await callRpc("rpc_member_mark_thread_read", {
      p_firebase_uid: targetUser.uid,
      p_id_token: token,
      p_thread_id: threadId !== null && threadId !== undefined ? Number(threadId) : null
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
    var idToken = await getIdToken(false, user);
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
      "MESSAGING_MUTED": "Mesaj gönderme yetkiniz geçici olarak kısıtlanmıştır. Mevcut yönetim bildirimlerini okuyabilirsiniz.",
      "RATE_LIMIT_OPEN_THREADS": "Aynı anda en fazla 3 açık destek talebiniz olabilir. Lütfen mevcut talebinizden devam edin veya yanıt bekleyin.",
      "RATE_LIMIT_DAILY": "24 saat içinde en fazla 5 yeni destek talebi oluşturabilirsiniz. Lütfen daha sonra tekrar deneyin.",
      "RATE_LIMIT_COOLDOWN": "Lütfen yeni bir mesaj göndermeden önce birkaç saniye bekleyin.",
      "RATE_LIMIT_REPLY": "Saatlik mesaj sınırına ulaştınız. Lütfen biraz sonra tekrar deneyin.",
      "THREAD_CLOSED": "Bu talep kapatılmıştır. Yeni bir konu için Destek / Bildir sekmesini kullanabilirsiniz.",
      "BROADCAST_READONLY": "Toplu yönetim duyuruları yalnızca okunabilir niteliktedir.",
      "INVALID_CATEGORY": "Lütfen geçerli bir bildirim kategorisi seçin.",
      "INVALID_SUBJECT": "Konu başlığı 3 ile 140 karakter arasında olmalıdır.",
      "INVALID_BODY": "Mesaj metni 5 ile 2000 karakter arasında olmalıdır.",
      "SCHEMA_NOT_READY": "Mesaj kutusu altyapısı henüz güncelleniyor (v2.2 migrasyonu bekleniyor).",
      "AUTH_REQUIRED": "Bu işlem için üye girişi yapmanız gerekmektedir.",
      "FORBIDDEN_ADMIN": "Bu hesap Patron yönetici listesinde yetkili değil. Lütfen yönetici Google hesabınızla bağlanın.",
      "ADMIN_AUTH_REQUIRED": "Önce yetkili yönetici Google hesabınızla bağlanın.",
      "UNAUTHORIZED_TOKEN": "Oturum doğrulaması geçersiz veya süresi dolmuş. Lütfen yeniden giriş yapın.",
      "RPC_TIMEOUT": "Sunucu yanıt vermedi (zaman aşımı). Lütfen bağlantınızı kontrol edip tekrar deneyin."
    };
    return map[code] || (err && err.message) || "Kimlik doğrulama hatası oluştu.";
  }

  var api = {
    config: FIREBASE_CONFIG,
    DEFAULT_NOTIFICATION_CHANNELS: DEFAULT_NOTIFICATION_CHANNELS,
    sanitizeNotificationChannels: sanitizeNotificationChannels,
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
    listMemberInbox: listMemberInbox,
    createSupportThread: createSupportThread,
    replySupportThread: replySupportThread,
    markInboxThreadRead: markInboxThreadRead,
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

  if (root) {
    root.KPRFirebase = api;
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
})(typeof window !== "undefined" ? window : (typeof globalThis !== "undefined" ? globalThis : this));
