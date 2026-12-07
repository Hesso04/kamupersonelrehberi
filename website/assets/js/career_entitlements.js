/* ==========================================================================
   KAMU ATAMA VE KARİYER REHBER ROBOTU — SAAS YETKİ & PAYWALL KATMANI (v3.0)
   paywall_enabled: false iken tüm özellikler free katmanda %100 ücretsiz açılır.
   Patron Panelinden paywall_enabled: true yapıldığında Pro/VIP kısıtları,
   süresi dolan abonelik kota sınırı ve misafir 3 mesaj önizleme limiti devreye girer.
   calendar_ics_export ve shareable_comparison viral güven için her zaman ücretsizdir.
   ========================================================================== */
(function (root) {
  "use strict";

  var ALWAYS_FREE_FEATURES = {
    calendar_ics_export: true,
    shareable_comparison: true
  };

  var GUEST_AI_QUOTA = 3;
  var DEFAULT_CHECKOUT_URL = "/iletisim/";
  var CHECKOUT_URL_RE = /^(https:\/\/|\/[^/])/i;

  var TIER_LIMITS = {
    free: { ai_chat_quota: 15, near_miss_preview: 2, instant_alerts: false, label: "Ücretsiz (Free)" },
    pro:  { ai_chat_quota: 500, near_miss_preview: 999, instant_alerts: true, label: "Pro Aday" },
    vip:  { ai_chat_quota: 9999, near_miss_preview: 999, instant_alerts: true, label: "VIP Danışman" }
  };

  function escHtml(str) {
    return String(str === null || str === undefined ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function safeCheckoutUrl(rawUrl, fallbackUrl) {
    var fb = (typeof fallbackUrl === "string" && CHECKOUT_URL_RE.test(fallbackUrl.trim()))
      ? fallbackUrl.trim()
      : DEFAULT_CHECKOUT_URL;
    if (typeof rawUrl !== "string") return fb;
    var trimmed = rawUrl.trim();
    if (!trimmed || /[\s"'<>`]/.test(trimmed)) return fb;
    if (!CHECKOUT_URL_RE.test(trimmed)) return fb;
    return trimmed;
  }

  function parseGuestUsed(guestUsedOrOpts) {
    if (typeof guestUsedOrOpts === "number" && !isNaN(guestUsedOrOpts)) {
      return Math.max(0, Math.floor(guestUsedOrOpts));
    }
    if (guestUsedOrOpts && typeof guestUsedOrOpts === "object") {
      var n = Number(guestUsedOrOpts.guestUsed);
      if (!isNaN(n)) return Math.max(0, Math.floor(n));
    }
    return 0;
  }

  function getEffectiveTier(member) {
    if (!member) return "free";
    var tier = String(member.plan_tier || "free").toLowerCase();
    if (tier !== "free" && member.plan_expires_at) {
      var exp = new Date(member.plan_expires_at).getTime();
      if (!isNaN(exp) && exp < Date.now()) {
        return "free";
      }
    }
    return TIER_LIMITS[tier] ? tier : "free";
  }

  function getQuotaStatus(member, flag, guestUsedOrOpts) {
    var paywall = Boolean(flag && flag.paywall_enabled);
    var isGuest = !member;

    if (isGuest) {
      var guestUsed = parseGuestUsed(guestUsedOrOpts);
      var guestQuota = paywall ? GUEST_AI_QUOTA : TIER_LIMITS.free.ai_chat_quota;
      return {
        paywallEnabled: paywall,
        isGuest: true,
        tier: "free",
        tierLabel: paywall ? "Misafir (Önizleme)" : TIER_LIMITS.free.label,
        used: guestUsed,
        quota: guestQuota,
        remaining: Math.max(0, guestQuota - guestUsed),
        unlimited: !paywall
      };
    }

    var tier = getEffectiveTier(member);
    var defQuota = (TIER_LIMITS[tier] && TIER_LIMITS[tier].ai_chat_quota) || 15;
    var rawQuota = (member.ai_chat_quota !== undefined && member.ai_chat_quota !== null)
      ? Number(member.ai_chat_quota)
      : defQuota;
    if (isNaN(rawQuota) || rawQuota <= 0) rawQuota = defQuota;

    // Süresi dolmuş Pro/VIP kullanıcı free katmana düştüğünde kota en fazla 15 ile sınırlandırılır
    var quota = tier === "free" ? Math.min(rawQuota || 15, 15) : rawQuota;
    var used = member.ai_chat_used ? Math.max(0, Number(member.ai_chat_used)) : 0;

    return {
      paywallEnabled: paywall,
      isGuest: false,
      tier: tier,
      tierLabel: TIER_LIMITS[tier].label,
      used: used,
      quota: quota,
      remaining: Math.max(0, quota - used),
      unlimited: !paywall || tier === "vip"
    };
  }

  function canAccess(feature, member, flag, guestUsedOrOpts) {
    if (member && member.is_blocked) {
      return {
        allowed: false,
        blocked: true,
        tier: "free",
        reason: "Hesabınız askıya alınmıştır. Destek için iletişim sayfasından ulaşabilirsiniz."
      };
    }

    var paywall = Boolean(flag && flag.paywall_enabled);
    var tier = getEffectiveTier(member);
    var qs = getQuotaStatus(member, flag, guestUsedOrOpts);

    if (!paywall || tier === "vip") {
      return { allowed: true, tier: tier, isGuest: qs.isGuest, remaining: qs.remaining, reason: "" };
    }

    if (ALWAYS_FREE_FEATURES[feature]) {
      return { allowed: true, tier: tier, isGuest: qs.isGuest, remaining: qs.remaining, reason: "" };
    }

    if (tier === "pro") {
      if (feature === "unlimited_ai_chat" && qs.used >= qs.quota) {
        return {
          allowed: false,
          tier: tier,
          isGuest: false,
          remaining: 0,
          reason: "Aylık Pro AI Danışman sohbet kotanız (" + qs.quota + " mesaj) doldu."
        };
      }
      return { allowed: true, tier: tier, isGuest: false, remaining: qs.remaining, reason: "" };
    }

    if (feature === "unlimited_ai_chat") {
      if (qs.isGuest) {
        if (qs.used >= qs.quota) {
          return {
            allowed: false,
            tier: tier,
            isGuest: true,
            remaining: 0,
            quota: qs.quota,
            used: qs.used,
            reason: "Misafir önizleme AI Danışman kotanız (" + qs.quota + " mesaj) doldu. Devam etmek için ücretsiz hesap oluşturabilir veya Pro pakete geçebilirsiniz."
          };
        }
        return {
          allowed: true,
          tier: tier,
          isGuest: true,
          remaining: qs.remaining,
          quota: qs.quota,
          used: qs.used,
          reason: ""
        };
      }

      if (qs.used >= qs.quota) {
        return {
          allowed: false,
          tier: tier,
          isGuest: false,
          remaining: 0,
          quota: qs.quota,
          used: qs.used,
          reason: "Aylık ücretsiz AI Danışman sohbet kotanız (" + qs.quota + " mesaj) doldu. Sınırsız sohbet için Pro pakete geçebilirsiniz."
        };
      }
      return {
        allowed: true,
        tier: tier,
        isGuest: false,
        remaining: qs.remaining,
        quota: qs.quota,
        used: qs.used,
        reason: ""
      };
    }

    if (feature === "near_miss_details") {
      return {
        allowed: false,
        tier: tier,
        isGuest: qs.isGuest,
        previewLimit: TIER_LIMITS.free.near_miss_preview,
        reason: "Tüm Kıl Payı Kaçan Fırsat detayları ve sertifika etki analizleri Pro üyelikte tam açılır."
      };
    }

    if (feature === "instant_alerts") {
      return {
        allowed: false,
        tier: tier,
        isGuest: qs.isGuest,
        reason: "Anlık kişisel Telegram / E-posta fırsat radarı bildirimleri Pro üyelik özelliğidir."
      };
    }

    if (feature === "strategy_optimizer") {
      return {
        allowed: false,
        tier: tier,
        isGuest: qs.isGuest,
        reason: "Kişisel atama strateji optimizasyonu ve puan/sertifika senaryo simülatörü Pro üyelik özelliğidir."
      };
    }

    if (feature === "saved_scenarios") {
      return {
        allowed: false,
        tier: tier,
        isGuest: qs.isGuest,
        reason: "Kayıtlı kariyer senaryoları ve çoklu profil karşılaştırma arşivi Pro üyelik özelliğidir."
      };
    }

    if (feature === "pdf_dossier_export") {
      return {
        allowed: false,
        tier: tier,
        isGuest: qs.isGuest,
        reason: "Kişisel PDF Kariyer Dosyası dışa aktarma özelliği Pro üyelikte tam açılır."
      };
    }

    return { allowed: true, tier: tier, isGuest: qs.isGuest, remaining: qs.remaining, reason: "" };
  }

  function buildUpgradeCalloutHtml(reason, flag) {
    var safeUrl = safeCheckoutUrl(flag && flag.checkout_url, DEFAULT_CHECKOUT_URL);
    var safeReason = escHtml(reason || "Bu özellik Pro abonelik gerektirir.");
    return (
      '<div class="match-card" style="border-left:4px solid var(--brand-navy);">' +
        '<div style="font-size:0.75rem;font-weight:800;color:var(--brand-link);text-transform:uppercase;">PRO ÖZELLİK</div>' +
        '<p style="font-size:0.88rem;color:var(--text-primary);margin:6px 0 12px 0;">' + safeReason + '</p>' +
        '<a href="' + escHtml(safeUrl) + '" target="_blank" rel="noopener noreferrer" class="btn-robot-primary" style="font-size:0.82rem;padding:8px 14px;">Pro Paketi İncele →</a>' +
      '</div>'
    );
  }

  var api = {
    TIER_LIMITS: TIER_LIMITS,
    GUEST_AI_QUOTA: GUEST_AI_QUOTA,
    ALWAYS_FREE_FEATURES: ALWAYS_FREE_FEATURES,
    escHtml: escHtml,
    safeCheckoutUrl: safeCheckoutUrl,
    getEffectiveTier: getEffectiveTier,
    getQuotaStatus: getQuotaStatus,
    canAccess: canAccess,
    buildUpgradeCalloutHtml: buildUpgradeCalloutHtml
  };

  if (root) {
    root.KPREntitlements = api;
    root.KPRCareerEntitlements = api;
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
})(typeof window !== "undefined" ? window : (typeof globalThis !== "undefined" ? globalThis : this));
