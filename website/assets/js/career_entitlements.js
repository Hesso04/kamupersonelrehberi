/* ==========================================================================
   KAMU ATAMA VE KARİYER REHBER ROBOTU — SAAS YETKİ & PAYWALL KATMANI (v1.0)
   paywall_enabled: false iken tüm özellikler free katmanda %100 ücretsiz açılır.
   Patron Panelinden paywall_enabled: true yapıldığında Pro/VIP kısıtları devreye girer.
   ========================================================================== */
(function (root) {
  "use strict";

  var TIER_LIMITS = {
    free: { ai_chat_quota: 15, near_miss_preview: 2, instant_alerts: false, label: "Ücretsiz (Free)" },
    pro:  { ai_chat_quota: 500, near_miss_preview: 999, instant_alerts: true, label: "Pro Aday" },
    vip:  { ai_chat_quota: 9999, near_miss_preview: 999, instant_alerts: true, label: "VIP Danışman" }
  };

  function getEffectiveTier(member) {
    if (!member) return "free";
    var tier = (member.plan_tier || "free").toLowerCase();
    if (tier !== "free" && member.plan_expires_at) {
      var exp = new Date(member.plan_expires_at).getTime();
      if (!isNaN(exp) && exp < Date.now()) {
        return "free";
      }
    }
    return TIER_LIMITS[tier] ? tier : "free";
  }

  function getQuotaStatus(member, flag) {
    var paywall = Boolean(flag && flag.paywall_enabled);
    var tier = getEffectiveTier(member);
    var defQuota = (TIER_LIMITS[tier] && TIER_LIMITS[tier].ai_chat_quota) || 15;
    var quota = member && member.ai_chat_quota ? Number(member.ai_chat_quota) : defQuota;
    var used = member && member.ai_chat_used ? Number(member.ai_chat_used) : 0;
    return {
      paywallEnabled: paywall,
      tier: tier,
      tierLabel: TIER_LIMITS[tier].label,
      used: used,
      quota: quota,
      remaining: Math.max(0, quota - used),
      unlimited: !paywall || tier === "vip"
    };
  }

  function canAccess(feature, member, flag) {
    var paywall = Boolean(flag && flag.paywall_enabled);
    var tier = getEffectiveTier(member);
    if (!paywall || tier === "pro" || tier === "vip") {
      return { allowed: true, tier: tier, reason: "" };
    }

    var qs = getQuotaStatus(member, flag);
    if (feature === "unlimited_ai_chat") {
      if (qs.used >= qs.quota) {
        return {
          allowed: false,
          tier: tier,
          reason: "Aylık ücretsiz AI Danışman sohbet kotanız (" + qs.quota + " mesaj) doldu. Sınırsız sohbet için Pro pakete geçebilirsiniz."
        };
      }
      return { allowed: true, tier: tier, reason: "" };
    }

    if (feature === "near_miss_details") {
      return {
        allowed: false,
        tier: tier,
        previewLimit: TIER_LIMITS.free.near_miss_preview,
        reason: "Tüm Kıl Payı Kaçan Fırsat detayları ve sertifika etki analizleri Pro üyelikte tam açılır."
      };
    }

    if (feature === "instant_alerts") {
      return {
        allowed: false,
        tier: tier,
        reason: "Anlık kişisel Telegram / E-posta fırsat radarı bildirimleri Pro üyelik özelliğidir."
      };
    }

    return { allowed: true, tier: tier, reason: "" };
  }

  function buildUpgradeCalloutHtml(reason, flag) {
    var url = (flag && flag.checkout_url) || "/iletisim/";
    return (
      '<div class="match-card" style="border-left:4px solid var(--brand-navy);">' +
        '<div style="font-size:0.75rem;font-weight:800;color:var(--brand-link);text-transform:uppercase;">PRO ÖZELLİK</div>' +
        '<p style="font-size:0.88rem;color:var(--text-primary);margin:6px 0 12px 0;">' + String(reason || "Bu özellik Pro abonelik gerektirir.") + '</p>' +
        '<a href="' + String(url) + '" target="_blank" rel="noopener noreferrer" class="btn-robot-primary" style="font-size:0.82rem;padding:8px 14px;">Pro Paketi İncele →</a>' +
      '</div>'
    );
  }

  root.KPREntitlements = {
    TIER_LIMITS: TIER_LIMITS,
    getEffectiveTier: getEffectiveTier,
    getQuotaStatus: getQuotaStatus,
    canAccess: canAccess,
    buildUpgradeCalloutHtml: buildUpgradeCalloutHtml
  };
})(window);
