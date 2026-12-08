/* ==========================================================================
   KAMU ATAMA VE KARİYER REHBER ROBOTU — SAAS YETKİ & PRO BLUR MATRİSİ (v4.0)
   paywall_enabled: false ve preview_paywall: false iken tüm özellikler %100
   ücretsiz açılır. Patron Panelinden paywall_enabled: true yapıldığında veya
   Patron canlı önizleme için preview_paywall: true açtığında Freemium / Pro
   Blur kısıtları devreye girer.
   Tekil .ics takvim, paylaşılabilir karşılaştırma, 4/A-4/B-4/D rehberi ve
   başlangıç sihirbazı güven ve viral erişim için HER ZAMAN ücretsizdir.
   ========================================================================== */
(function (root) {
  "use strict";

  var VERSION = "4.0";

  var FREE_VISIBLE_MATCH_LIMIT = 4;
  var FREE_VISIBLE_NEARMISS_LIMIT = 2;
  var FREE_STRATEGY_SLOT_LIMIT = 10;
  var PRO_STRATEGY_SLOT_LIMIT = 30;
  var FREE_SAVED_SCENARIOS_LIMIT = 1;
  var PRO_SAVED_SCENARIOS_LIMIT = 5;
  var VIP_SAVED_SCENARIOS_LIMIT = 20;

  var ALWAYS_FREE_FEATURES = {
    calendar_ics_export: true,
    shareable_comparison: true,
    status_matrix_guide: true,
    onboarding_wizard: true
  };

  var GUEST_AI_QUOTA = 3;
  var DEFAULT_CHECKOUT_URL = "/iletisim/";
  var CHECKOUT_URL_RE = /^(https:\/\/|\/[^/])/i;

  var TIER_LIMITS = {
    free: {
      ai_chat_quota: 15,
      visible_match_limit: FREE_VISIBLE_MATCH_LIMIT,
      near_miss_preview: FREE_VISIBLE_NEARMISS_LIMIT,
      strategy_slots: FREE_STRATEGY_SLOT_LIMIT,
      saved_scenarios: FREE_SAVED_SCENARIOS_LIMIT,
      instant_alerts: false,
      pdf_table_full: false,
      near_miss_coaching: false,
      pdf_dossier_export: false,
      label: "Ücretsiz (Free)"
    },
    pro: {
      ai_chat_quota: 500,
      visible_match_limit: 9999,
      near_miss_preview: 999,
      strategy_slots: PRO_STRATEGY_SLOT_LIMIT,
      saved_scenarios: PRO_SAVED_SCENARIOS_LIMIT,
      instant_alerts: true,
      pdf_table_full: true,
      near_miss_coaching: true,
      pdf_dossier_export: true,
      label: "Pro Aday"
    },
    vip: {
      ai_chat_quota: 9999,
      visible_match_limit: 9999,
      near_miss_preview: 999,
      strategy_slots: PRO_STRATEGY_SLOT_LIMIT,
      saved_scenarios: VIP_SAVED_SCENARIOS_LIMIT,
      instant_alerts: true,
      pdf_table_full: true,
      near_miss_coaching: true,
      pdf_dossier_export: true,
      label: "VIP Danışman"
    }
  };

  var PLAN_ORDER = ["free", "pro", "vip"];

  var PLAN_CATALOG = {
    free: {
      id: "free",
      name: "Ücretsiz Aday",
      shortName: "Free",
      badge: "Başlangıç",
      highlighted: false,
      priceMonthlyTry: 0,
      priceTermTry: 0,
      priceLabel: "0 ₺",
      termPriceLabel: "Süresiz Ücretsiz",
      billingPeriod: "Ücretsiz",
      termDescription: "KPSS / 4-B uygunluk kontrolü, 4/A-4/B-4/D rehberi ve tekil takvim araçları her zaman ücretsiz.",
      ctaLabel: "Ücretsiz Devam Et",
      limits: {
        visible_matches: FREE_VISIBLE_MATCH_LIMIT,
        near_miss_preview: FREE_VISIBLE_NEARMISS_LIMIT,
        strategy_slots: FREE_STRATEGY_SLOT_LIMIT,
        saved_scenarios: FREE_SAVED_SCENARIOS_LIMIT,
        ai_chat_quota: 15
      },
      perks: [
        "İlk " + FREE_VISIBLE_MATCH_LIMIT + " PDF-doğrulanmış uyumlu ilan tam ve net görünüm",
        "İlk " + FREE_VISIBLE_NEARMISS_LIMIT + " kıl payı kaçan fırsat kartı önizlemesi",
        FREE_STRATEGY_SLOT_LIMIT + " slotluk Tercih Sepeti ve temel son gün uyarıları",
        FREE_SAVED_SCENARIOS_LIMIT + " kayıtlı kariyer profili senaryosu",
        "Aylık 15 AI Kariyer Danışmanı mesajı (Misafir: " + GUEST_AI_QUOTA + " önizleme)",
        "Tekil ilan .ics takvim, paylaşılabilir karşılaştırma & 4/A-4/B-4/D rehberi (Her zaman ücretsiz)"
      ],
      lockedPerks: [
        "Tüm PDF-doğrulanmış uyumlu ilanlar ve tam PDF kadro tabloları",
        "\"Yetişir mi?\" belge analizi & 90 günlük kıl payı koçluk planı",
        PRO_STRATEGY_SLOT_LIMIT + " slotluk Tercih Optimizasyonu, tek tık otomatik sıralama & toplu .ics",
        "Telegram + E-posta otomatik yeni ilan, son 3 gün ve başvuru bitiş bildirimleri",
        "Kişisel PDF Kariyer Dosyası (Dossier) dışa aktarımı"
      ]
    },
    pro: {
      id: "pro",
      name: "Pro Aday",
      shortName: "Pro",
      badge: "En Popüler",
      highlighted: true,
      priceMonthlyTry: 149,
      priceTermTry: 399,
      priceLabel: "149 ₺ / ay",
      termPriceLabel: "399 ₺ / 3 Aylık Tercih Dönemi",
      billingPeriod: "Aylık veya 3 Aylık Tercih Paketi",
      termDescription: "Aktif atama ve 4/B başvuru dönemlerinde hiçbir uygun kadroyu ve son günü kaçırmamak isteyen adaylar için.",
      ctaLabel: "Pro Aday'a Geç →",
      limits: {
        visible_matches: 9999,
        near_miss_preview: 999,
        strategy_slots: PRO_STRATEGY_SLOT_LIMIT,
        saved_scenarios: PRO_SAVED_SCENARIOS_LIMIT,
        ai_chat_quota: 500
      },
      perks: [
        "Sınırsız PDF-doğrulanmış uyumlu ilan ve tam PDF nitelik tabloları",
        "Tüm kıl payı fırsatlar için \"Yetişir mi?\" zamanlama analizi & 90 günlük koçluk",
        PRO_STRATEGY_SLOT_LIMIT + " slotluk Strateji Optimizasyonu, tek tık Otomatik Sıralama & toplu .ics takvim",
        "Telegram + E-posta otomatik yeni ilan, son 3 gün ve süresi dolan başvuru bildirimleri",
        PRO_SAVED_SCENARIOS_LIMIT + " farklı kayıtlı puan/sertifika senaryosu karşılaştırması",
        "Aylık 500 AI Kariyer Danışmanı mesajı",
        "Kişisel PDF Kariyer Dosyası (Dossier) dışa aktarımı"
      ],
      lockedPerks: []
    },
    vip: {
      id: "vip",
      name: "VIP Danışman",
      shortName: "VIP",
      badge: "Tam Yetki",
      highlighted: false,
      priceMonthlyTry: 349,
      priceTermTry: 899,
      priceLabel: "349 ₺ / ay",
      termPriceLabel: "899 ₺ / 6 Aylık KPSS Sezon Paketi",
      billingPeriod: "Aylık veya 6 Aylık Sezon Paketi",
      termDescription: "KPSS A/B, EKPSS, YDS ve kurum sınavlarını birlikte yöneten, sınırsız AI ve öncelikli takip isteyen adaylar için.",
      ctaLabel: "VIP Danışman'a Geç →",
      limits: {
        visible_matches: 9999,
        near_miss_preview: 999,
        strategy_slots: PRO_STRATEGY_SLOT_LIMIT,
        saved_scenarios: VIP_SAVED_SCENARIOS_LIMIT,
        ai_chat_quota: 9999
      },
      perks: [
        "Tüm Pro Aday özellikleri eksiksiz ve limitsiz dahil",
        "Sınırsız AI Kariyer Danışmanı sohbeti (aylık kota sınırı yok)",
        "Öncelikli Telegram + E-posta acil kadro ve son gün radarı",
        VIP_SAVED_SCENARIOS_LIMIT + " adede kadar kayıtlı çoklu sınav (KPSS A/B, EKPSS, YDS) senaryosu",
        "Sınırsız PDF Kariyer Dosyası ve dönem bazlı strateji karşılaştırması",
        "Yeni kurum ve mülakat hazırlık modüllerine erken erişim"
      ],
      lockedPerks: []
    }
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

  function isPaywallFlagOn(flag) {
    return Boolean(flag && (flag.paywall_enabled === true || flag.preview_paywall === true));
  }

  function isPreviewPaywallMode(flag) {
    return Boolean(flag && flag.preview_paywall === true && flag.paywall_enabled !== true);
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

  function isPaywallActive(flag, memberRecord) {
    if (!isPaywallFlagOn(flag)) return false;
    return getEffectiveTier(memberRecord) === "free";
  }

  function getPlanCatalogList() {
    return [PLAN_CATALOG.free, PLAN_CATALOG.pro, PLAN_CATALOG.vip];
  }

  function getQuotaStatus(member, flag, guestUsedOrOpts) {
    var paywall = isPaywallFlagOn(flag);
    var previewMode = isPreviewPaywallMode(flag);
    var isGuest = !member;

    if (isGuest) {
      var guestUsed = parseGuestUsed(guestUsedOrOpts);
      var guestQuota = paywall ? GUEST_AI_QUOTA : TIER_LIMITS.free.ai_chat_quota;
      return {
        paywallEnabled: paywall,
        paywallActive: paywall,
        previewMode: previewMode,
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
      paywallActive: paywall && tier === "free",
      previewMode: previewMode,
      isGuest: false,
      tier: tier,
      tierLabel: TIER_LIMITS[tier].label,
      used: used,
      quota: quota,
      remaining: Math.max(0, quota - used),
      unlimited: !paywall || tier === "vip"
    };
  }

  function getFeatureLimits(memberRecord, flag) {
    var tier = getEffectiveTier(memberRecord);
    var active = isPaywallActive(flag, memberRecord);
    var previewMode = isPreviewPaywallMode(flag);
    if (!active) {
      var effectiveCfg = tier === "vip" ? TIER_LIMITS.vip : TIER_LIMITS.pro;
      return {
        tier: tier,
        paywallActive: false,
        previewMode: previewMode,
        visibleMatches: effectiveCfg.visible_match_limit,
        visibleNearMisses: effectiveCfg.near_miss_preview,
        strategySlots: effectiveCfg.strategy_slots,
        savedScenarios: effectiveCfg.saved_scenarios,
        aiChatQuota: effectiveCfg.ai_chat_quota
      };
    }
    return {
      tier: "free",
      paywallActive: true,
      previewMode: previewMode,
      visibleMatches: FREE_VISIBLE_MATCH_LIMIT,
      visibleNearMisses: FREE_VISIBLE_NEARMISS_LIMIT,
      strategySlots: FREE_STRATEGY_SLOT_LIMIT,
      savedScenarios: FREE_SAVED_SCENARIOS_LIMIT,
      aiChatQuota: memberRecord ? TIER_LIMITS.free.ai_chat_quota : GUEST_AI_QUOTA
    };
  }

  function canAccess(feature, memberRecord, flag, guestAiUsed) {
    if (memberRecord && memberRecord.is_blocked) {
      return {
        allowed: false,
        blocked: true,
        tier: "free",
        paywallActive: false,
        previewMode: isPreviewPaywallMode(flag),
        reason: "Hesabınız askıya alınmıştır. Destek için iletişim sayfasından ulaşabilirsiniz."
      };
    }

    var paywall = isPaywallFlagOn(flag);
    var previewMode = isPreviewPaywallMode(flag);
    var tier = getEffectiveTier(memberRecord);
    var qs = getQuotaStatus(memberRecord, flag, guestAiUsed);
    var paywallActive = paywall && tier === "free";

    if (ALWAYS_FREE_FEATURES[feature]) {
      return {
        allowed: true,
        alwaysFree: true,
        tier: tier,
        isGuest: qs.isGuest,
        remaining: qs.remaining,
        paywallActive: paywallActive,
        previewMode: previewMode,
        reason: ""
      };
    }

    if (!paywall || tier === "vip") {
      return {
        allowed: true,
        tier: tier,
        isGuest: qs.isGuest,
        remaining: qs.remaining,
        paywallActive: false,
        previewMode: previewMode,
        slotLimit: PRO_STRATEGY_SLOT_LIMIT,
        maxScenarios: tier === "vip" ? VIP_SAVED_SCENARIOS_LIMIT : PRO_SAVED_SCENARIOS_LIMIT,
        reason: ""
      };
    }

    if (tier === "pro") {
      if (feature === "unlimited_ai_chat" && qs.used >= qs.quota) {
        return {
          allowed: false,
          tier: tier,
          isGuest: false,
          remaining: 0,
          quota: qs.quota,
          used: qs.used,
          paywallActive: false,
          previewMode: previewMode,
          upgradeTier: "vip",
          reason: "Aylık Pro AI Danışman sohbet kotanız (" + qs.quota + " mesaj) doldu. Sınırsız sohbet için VIP Danışman paketine geçebilirsiniz."
        };
      }
      return {
        allowed: true,
        tier: tier,
        isGuest: false,
        remaining: qs.remaining,
        paywallActive: false,
        previewMode: previewMode,
        slotLimit: PRO_STRATEGY_SLOT_LIMIT,
        maxScenarios: PRO_SAVED_SCENARIOS_LIMIT,
        reason: ""
      };
    }

    // Effective tier === "free" ve paywall (live veya Patron preview) AKTİF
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
            paywallActive: true,
            previewMode: previewMode,
            upgradeTier: "pro",
            reason: "Misafir önizleme AI Danışman kotanız (" + qs.quota + " mesaj) doldu. Devam etmek için ücretsiz hesap oluşturabilir veya Pro Aday paketine geçebilirsiniz."
          };
        }
        return {
          allowed: true,
          tier: tier,
          isGuest: true,
          remaining: qs.remaining,
          quota: qs.quota,
          used: qs.used,
          paywallActive: true,
          previewMode: previewMode,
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
          paywallActive: true,
          previewMode: previewMode,
          upgradeTier: "pro",
          reason: "Aylık ücretsiz AI Danışman sohbet kotanız (" + qs.quota + " mesaj) doldu. Aylık 500 mesaj için Pro Aday paketine geçebilirsiniz."
        };
      }
      return {
        allowed: true,
        tier: tier,
        isGuest: false,
        remaining: qs.remaining,
        quota: qs.quota,
        used: qs.used,
        paywallActive: true,
        previewMode: previewMode,
        reason: ""
      };
    }

    if (feature === "all_verified_matches") {
      return {
        allowed: false,
        tier: tier,
        isGuest: qs.isGuest,
        paywallActive: true,
        previewMode: previewMode,
        visibleLimit: FREE_VISIBLE_MATCH_LIMIT,
        previewLimit: FREE_VISIBLE_MATCH_LIMIT,
        blurAfter: FREE_VISIBLE_MATCH_LIMIT,
        upgradeTier: "pro",
        reason: "Ücretsiz planda ilk " + FREE_VISIBLE_MATCH_LIMIT + " PDF-doğrulanmış uyumlu ilan net olarak açılır. Tüm uyumlu ilanların kilidini açmak için Pro Aday'a geçin."
      };
    }

    if (feature === "pdf_table_full") {
      return {
        allowed: false,
        tier: tier,
        isGuest: qs.isGuest,
        paywallActive: true,
        previewMode: previewMode,
        visibleLimit: FREE_VISIBLE_MATCH_LIMIT,
        previewLimit: FREE_VISIBLE_MATCH_LIMIT,
        blurAfter: FREE_VISIBLE_MATCH_LIMIT,
        upgradeTier: "pro",
        reason: "Ücretsiz planda ilk " + FREE_VISIBLE_MATCH_LIMIT + " PDF kadro kartı açıktır. Tüm PDF nitelik tabloları Pro Aday paketinde sınırsız açılır."
      };
    }

    if (feature === "near_miss_coaching" || feature === "near_miss_details") {
      return {
        allowed: false,
        tier: tier,
        isGuest: qs.isGuest,
        paywallActive: true,
        previewMode: previewMode,
        visibleLimit: FREE_VISIBLE_NEARMISS_LIMIT,
        previewLimit: FREE_VISIBLE_NEARMISS_LIMIT,
        blurAfter: FREE_VISIBLE_NEARMISS_LIMIT,
        upgradeTier: "pro",
        reason: "İlk " + FREE_VISIBLE_NEARMISS_LIMIT + " kıl payı fırsat önizlemesi açıktır. \"Yetişir mi?\" analizi, tüm kaçan kadrolar ve 90 günlük belge/puan koçluğu Pro Aday paketinde açılır."
      };
    }

    if (feature === "strategy_optimizer") {
      return {
        allowed: false,
        tier: tier,
        isGuest: qs.isGuest,
        paywallActive: true,
        previewMode: previewMode,
        slotLimit: FREE_STRATEGY_SLOT_LIMIT,
        proSlotLimit: PRO_STRATEGY_SLOT_LIMIT,
        upgradeTier: "pro",
        reason: "Ücretsiz planda en fazla " + FREE_STRATEGY_SLOT_LIMIT + " tercih slotu ve temel uyarılar açıktır. " + PRO_STRATEGY_SLOT_LIMIT + " slot, tek tık Otomatik Optimize ve toplu .ics takvim Pro Aday paketindedir."
      };
    }

    if (feature === "instant_alerts") {
      return {
        allowed: false,
        tier: tier,
        isGuest: qs.isGuest,
        paywallActive: true,
        previewMode: previewMode,
        upgradeTier: "pro",
        reason: "Telegram + E-posta otomatik yeni ilan, son 3 gün ve başvuru bitiş bildirimleri Pro Aday üyelik özelliğidir."
      };
    }

    if (feature === "saved_scenarios") {
      return {
        allowed: false,
        tier: tier,
        isGuest: qs.isGuest,
        paywallActive: true,
        previewMode: previewMode,
        maxScenarios: FREE_SAVED_SCENARIOS_LIMIT,
        proMaxScenarios: PRO_SAVED_SCENARIOS_LIMIT,
        upgradeTier: "pro",
        reason: "Ücretsiz planda " + FREE_SAVED_SCENARIOS_LIMIT + " kayıtlı kariyer senaryosu saklanabilir. " + PRO_SAVED_SCENARIOS_LIMIT + " farklı senaryoyu karşılaştırmak için Pro Aday paketine geçin."
      };
    }

    if (feature === "pdf_dossier_export") {
      return {
        allowed: false,
        tier: tier,
        isGuest: qs.isGuest,
        paywallActive: true,
        previewMode: previewMode,
        upgradeTier: "pro",
        reason: "Kişisel PDF Kariyer Dosyası (Dossier) dışa aktarma özelliği Pro Aday üyelikte tam açılır."
      };
    }

    return {
      allowed: true,
      tier: tier,
      isGuest: qs.isGuest,
      remaining: qs.remaining,
      paywallActive: paywallActive,
      previewMode: previewMode,
      reason: ""
    };
  }

  function buildUpgradeCalloutHtml(reason, flag) {
    var safeUrl = safeCheckoutUrl(flag && flag.checkout_url, DEFAULT_CHECKOUT_URL);
    var safeReason = escHtml(reason || "Bu özellik Pro Aday aboneliği gerektirir.");
    var previewBadge = isPreviewPaywallMode(flag)
      ? ' <span style="margin-left:6px;padding:2px 6px;border-radius:999px;background:rgba(217,119,6,0.14);color:#b45309;font-size:0.68rem;">ÖNİZLEME</span>'
      : "";
    return (
      '<div class="match-card" style="border-left:4px solid var(--brand-navy);">' +
        '<div style="font-size:0.75rem;font-weight:800;color:var(--brand-link);text-transform:uppercase;">PRO ÖZELLİK' + previewBadge + '</div>' +
        '<p style="font-size:0.88rem;color:var(--text-primary);margin:6px 0 12px 0;">' + safeReason + '</p>' +
        '<a href="' + escHtml(safeUrl) + '" target="_blank" rel="noopener noreferrer" class="btn-robot-primary" style="font-size:0.82rem;padding:8px 14px;">Pro Paketi İncele →</a>' +
      '</div>'
    );
  }

  function buildProBlurOverlayHtml(title, reason, flag) {
    var safeUrl = safeCheckoutUrl(flag && flag.checkout_url, DEFAULT_CHECKOUT_URL);
    var safeTitle = escHtml(title || "Pro Aday ile Tüm Kadroları Aç");
    var safeReason = escHtml(reason || "Bu alandaki tüm detaylı analizler Pro Aday üyeliğinde anında açılır.");
    var previewTag = isPreviewPaywallMode(flag)
      ? '<span class="pro-blur-preview-tag" style="display:inline-block;margin-left:6px;padding:2px 7px;border-radius:999px;background:rgba(217,119,6,0.16);color:#b45309;font-size:0.7rem;font-weight:800;">PATRON ÖNİZLEME</span>'
      : "";
    return (
      '<div class="pro-blur-cta-card">' +
        '<div class="pro-blur-badge">PRO ADAY' + previewTag + '</div>' +
        '<h4 class="pro-blur-title">' + safeTitle + '</h4>' +
        '<p class="pro-blur-desc">' + safeReason + '</p>' +
        '<a href="' + escHtml(safeUrl) + '" target="_blank" rel="noopener noreferrer" class="btn-robot-primary pro-blur-btn">Planları İncele &amp; Kilidi Aç →</a>' +
      '</div>'
    );
  }

  var api = {
    VERSION: VERSION,
    FREE_VISIBLE_MATCH_LIMIT: FREE_VISIBLE_MATCH_LIMIT,
    FREE_VISIBLE_NEARMISS_LIMIT: FREE_VISIBLE_NEARMISS_LIMIT,
    FREE_STRATEGY_SLOT_LIMIT: FREE_STRATEGY_SLOT_LIMIT,
    PRO_STRATEGY_SLOT_LIMIT: PRO_STRATEGY_SLOT_LIMIT,
    FREE_SAVED_SCENARIOS_LIMIT: FREE_SAVED_SCENARIOS_LIMIT,
    PRO_SAVED_SCENARIOS_LIMIT: PRO_SAVED_SCENARIOS_LIMIT,
    VIP_SAVED_SCENARIOS_LIMIT: VIP_SAVED_SCENARIOS_LIMIT,
    TIER_LIMITS: TIER_LIMITS,
    PLAN_ORDER: PLAN_ORDER,
    PLAN_CATALOG: PLAN_CATALOG,
    GUEST_AI_QUOTA: GUEST_AI_QUOTA,
    ALWAYS_FREE_FEATURES: ALWAYS_FREE_FEATURES,
    escHtml: escHtml,
    safeCheckoutUrl: safeCheckoutUrl,
    getEffectiveTier: getEffectiveTier,
    isPaywallActive: isPaywallActive,
    isPreviewPaywallMode: isPreviewPaywallMode,
    getPlanCatalogList: getPlanCatalogList,
    getFeatureLimits: getFeatureLimits,
    getQuotaStatus: getQuotaStatus,
    canAccess: canAccess,
    buildUpgradeCalloutHtml: buildUpgradeCalloutHtml,
    buildProBlurOverlayHtml: buildProBlurOverlayHtml
  };

  if (root) {
    root.KPREntitlements = api;
    root.KPRCareerEntitlements = api;
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
})(typeof window !== "undefined" ? window : (typeof globalThis !== "undefined" ? globalThis : this));
