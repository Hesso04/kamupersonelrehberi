/* Kamu Personel Rehberi — Link-in-Bio Hub JS (v2.0)
 * - Statik ön-derlenmiş HTML üzerinde sıfır titreme (zero-flicker) ile hidrasyon yapar.
 * - 1.3 MB jobs.json dosyasını ASLA indirmez; opsiyonel sayaç/ilanlar için ~1 KB bio_summary.json kullanır.
 * - Patron Paneli güncellemesi (updated_at farkı) varsa sessizce yeniler.
 * - Linktree tarzı alt paylaşım çekmecesi (⋮ ve üst Paylaş butonu) ve gerçek BIO_CLICK analitiği içerir.
 */
(function () {
  "use strict";

  var SUPABASE_URL = "https://lxffirosgbrfptnbjvdg.supabase.co";
  var SUPABASE_KEY = "sb_publishable_VHW7Sg89AM9NV6DqOHLTzQ_BMO4BBV9";
  var IS_PREVIEW = new URLSearchParams(location.search).get("preview") === "1";
  var PUBLIC_BIO_URL = "https://kamupersonelrehberiniz.me/bio/";

  var THEME_COLOR_MAP = {
    indigo: "#6B60B4",
    obsidian: "#111114",
    snow: "#F4F4F6",
    glass: "#F4F4F6",
    forest: "#233D35",
    emerald: "#233D35",
    ocean: "#162B42",
    midnight: "#162B42",
  };

  var VALID_THEMES = Object.keys(THEME_COLOR_MAP);
  var VALID_BTN_STYLES = ["rounded", "pill", "outline"];

  var STATE = {
    config: null,
    summary: null,
    sheetEl: null,
    lastFocus: null,
  };

  if (IS_PREVIEW) {
    document.documentElement.classList.add("bio-no-anim");
  }

  function esc(val) {
    return String(val == null ? "" : val)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function safeUrl(raw) {
    var s = String(raw || "").trim();
    if (!s) return "";
    if (s.charAt(0) === "/" && s.charAt(1) !== "/") return s;
    try {
      var u = new URL(s);
      if (u.protocol === "https:" || u.protocol === "http:" || u.protocol === "mailto:") {
        return u.href;
      }
    } catch (_e) {}
    return "";
  }

  function absoluteUrl(raw) {
    var s = safeUrl(raw);
    if (!s) return PUBLIC_BIO_URL;
    if (s.charAt(0) === "/") return "https://kamupersonelrehberiniz.me" + s;
    return s;
  }

  function isExternal(url) {
    return /^https?:\/\//i.test(url) && url.indexOf("kamupersonelrehberiniz.me") === -1;
  }

  function getVisitorId() {
    try {
      var vid = localStorage.getItem("kpr_vid");
      if (!vid || !/^v_[a-f0-9]{12,24}$/i.test(vid)) {
        var rnd = new Uint8Array(8);
        if (window.crypto && window.crypto.getRandomValues) window.crypto.getRandomValues(rnd);
        else for (var i = 0; i < 8; i++) rnd[i] = Math.floor(Math.random() * 256);
        vid = "v_" + Array.prototype.map.call(rnd, function (b) { return ("0" + b.toString(16)).slice(-2); }).join("");
        localStorage.setItem("kpr_vid", vid);
      }
      return vid;
    } catch (_e) {
      return null;
    }
  }

  function track(eventType, title, category) {
    if (IS_PREVIEW) return;
    try {
      var ref = (document.referrer || "").toLowerCase();
      var refLbl = ref.indexOf("instagram") !== -1
        ? "Instagram"
        : (ref.indexOf("t.me") !== -1
          ? "Telegram Kanalı"
          : (ref.indexOf("whatsapp") !== -1
            ? "WhatsApp"
            : (ref.indexOf("google.") !== -1
              ? "Google Arama"
              : (ref && ref.indexOf("kamupersonelrehberiniz.me") === -1
                ? ref.replace(/^https?:\/\//, "").split("/")[0]
                : "Instagram Bio / Doğrudan"))));
      fetch(SUPABASE_URL + "/rest/v1/site_analytics_events", {
        method: "POST",
        headers: {
          apikey: SUPABASE_KEY,
          Authorization: "Bearer " + SUPABASE_KEY,
          "Content-Type": "application/json",
          Prefer: "return=minimal",
        },
        body: JSON.stringify({
          event_type: eventType,
          job_id: null,
          job_title: String(title || "Bio Link Hub").slice(0, 160),
          category: category || "Bio Link Hub",
          referrer: refLbl,
          ip_hash: getVisitorId(),
          user_agent: (navigator.userAgent || "").slice(0, 240),
        }),
        keepalive: true,
      }).catch(function () {});
    } catch (_e) {}
  }

  var toastTimer = null;
  function showToast(msg) {
    var el = document.getElementById("bio-toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "bio-toast";
      el.className = "bio-toast";
      el.setAttribute("role", "status");
      el.setAttribute("aria-live", "polite");
      document.body.appendChild(el);
    }
    el.textContent = msg;
    requestAnimationFrame(function () { el.classList.add("show"); });
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove("show"); }, 2200);
  }

  function iconSvg(kind) {
    var k = String(kind || "link").toLowerCase();
    var map = {
      globe: '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>',
      telegram: '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M22 2L11 13"/><path d="M22 2l-7 20-4-9-9-4 20-7z"/></svg>',
      whatsapp: '<svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor"><path d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2 22l5.25-1.38a9.9 9.9 0 0 0 4.79 1.22h.01c5.46 0 9.91-4.45 9.91-9.91S17.5 2 12.04 2zm0 18.14h-.01a8.2 8.2 0 0 1-4.18-1.15l-.3-.18-3.11.82.83-3.04-.2-.31a8.18 8.18 0 0 1-1.26-4.37c0-4.54 3.69-8.23 8.23-8.23 2.2 0 4.27.86 5.82 2.41a8.18 8.18 0 0 1 2.41 5.82c0 4.54-3.69 8.23-8.23 8.23zm4.52-6.16c-.25-.12-1.47-.72-1.69-.81-.23-.08-.39-.12-.56.12-.16.25-.64.81-.79.97-.14.16-.29.19-.54.06-.25-.12-1.05-.39-1.99-1.23-.74-.66-1.23-1.47-1.38-1.72-.14-.25-.02-.38.11-.5.11-.11.25-.29.37-.43.12-.14.16-.25.25-.41.08-.16.04-.31-.02-.43-.06-.12-.56-1.34-.76-1.84-.2-.48-.41-.42-.56-.43h-.47c-.16 0-.43.06-.66.31-.23.25-.86.85-.86 2.07 0 1.22.89 2.4 1.01 2.56.12.16 1.75 2.67 4.24 3.74.59.26 1.05.41 1.41.52.59.19 1.13.16 1.56.1.48-.07 1.47-.6 1.67-1.18.21-.58.21-1.07.14-1.18-.06-.1-.22-.16-.47-.29z"/></svg>',
      instagram: '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none"/></svg>',
      youtube: '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="5" width="20" height="14" rx="4"/><polygon points="10 9 15 12 10 15 10 9" fill="currentColor" stroke="none"/></svg>',
      calculator: '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2" width="16" height="20" rx="2"/><line x1="8" y1="6" x2="16" y2="6"/><line x1="8" y1="11" x2="10" y2="11"/><line x1="14" y1="11" x2="16" y2="11"/><line x1="8" y1="15" x2="10" y2="15"/><line x1="14" y1="15" x2="16" y2="15"/></svg>',
      wallet: '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12V7H5a2 2 0 0 1 0-4h14v4"/><path d="M3 5v14a2 2 0 0 0 2 2h16v-5"/><path d="M18 12a2 2 0 0 0 0 4h4v-4h-4z"/></svg>',
      book: '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>',
      bell: '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>',
      briefcase: '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/></svg>',
      link: '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>',
    };
    return map[k] || map.link;
  }

  function formatDateTr(iso) {
    if (!iso) return "";
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso));
    if (!m) return String(iso);
    var months = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"];
    return parseInt(m[3], 10) + " " + (months[parseInt(m[2], 10) - 1] || m[2]);
  }

  function applyTheme(theme, btnStyle) {
    var t = VALID_THEMES.indexOf(theme) !== -1 ? theme : "indigo";
    var b = VALID_BTN_STYLES.indexOf(btnStyle) !== -1 ? btnStyle : "rounded";
    document.documentElement.setAttribute("data-bio-theme", t);
    document.documentElement.setAttribute("data-bio-btn", b);
    var metaTheme = document.querySelector('meta[name="theme-color"]');
    if (metaTheme) metaTheme.setAttribute("content", THEME_COLOR_MAP[t] || "#6B60B4");
  }

  function copyText(text, onDone) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () {
        if (onDone) onDone();
        showToast("Bağlantı kopyalandı");
      }).catch(function () {
        fallbackCopy(text, onDone);
      });
    } else {
      fallbackCopy(text, onDone);
    }
  }

  function fallbackCopy(text, onDone) {
    try {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
      if (onDone) onDone();
      showToast("Bağlantı kopyalandı");
    } catch (_e) {
      showToast(text);
    }
  }

  function ensureSheet() {
    if (STATE.sheetEl) return STATE.sheetEl;
    var bd = document.createElement("div");
    bd.className = "bio-sheet-backdrop";
    bd.id = "bio-sheet-backdrop";
    bd.setAttribute("aria-hidden", "true");
    bd.innerHTML =
      '<div class="bio-sheet" role="dialog" aria-modal="true" aria-labelledby="bio-sheet-title">' +
        '<div class="bio-sheet-handle" aria-hidden="true"></div>' +
        '<div class="bio-sheet-head">' +
          '<div style="min-width:0;">' +
            '<h2 class="bio-sheet-title" id="bio-sheet-title">Paylaş</h2>' +
            '<div class="bio-sheet-url" id="bio-sheet-url"></div>' +
          '</div>' +
          '<button type="button" class="bio-sheet-close" id="bio-sheet-close" aria-label="Kapat">&times;</button>' +
        '</div>' +
        '<div class="bio-sheet-actions" id="bio-sheet-actions"></div>' +
      '</div>';
    document.body.appendChild(bd);
    bd.addEventListener("click", function (ev) {
      if (ev.target === bd) closeSheet();
    });
    bd.querySelector("#bio-sheet-close").addEventListener("click", closeSheet);
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && bd.classList.contains("open")) closeSheet();
    });
    STATE.sheetEl = bd;
    return bd;
  }

  function openSheet(title, rawUrl, isProfile) {
    STATE.lastFocus = document.activeElement;
    var url = absoluteUrl(rawUrl);
    var displayUrl = url.replace(/^https?:\/\//, "").replace(/\/$/, "");
    var bd = ensureSheet();
    bd.querySelector("#bio-sheet-title").textContent = title || "Bağlantıyı Paylaş";
    bd.querySelector("#bio-sheet-url").textContent = displayUrl;

    var waShare = "https://wa.me/?text=" + encodeURIComponent((title ? title + " — " : "") + url);
    var tgShare = "https://t.me/share/url?url=" + encodeURIComponent(url) + "&text=" + encodeURIComponent(title || "Kamu Personel Rehberi");
    var actions =
      '<button type="button" class="bio-sheet-row" id="bio-act-copy">' +
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>' +
        '<span>Bağlantıyı kopyala</span>' +
      '</button>' +
      (navigator.share
        ? '<button type="button" class="bio-sheet-row" id="bio-act-native">' +
            '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><polyline points="16 6 12 2 8 6"/><line x1="12" y1="2" x2="12" y2="15"/></svg>' +
            '<span>Paylaş...</span>' +
          '</button>'
        : "") +
      '<a class="bio-sheet-row" href="' + esc(waShare) + '" target="_blank" rel="noopener noreferrer">' +
        iconSvg("whatsapp") +
        '<span>WhatsApp ile paylaş</span>' +
      '</a>' +
      '<a class="bio-sheet-row" href="' + esc(tgShare) + '" target="_blank" rel="noopener noreferrer">' +
        iconSvg("telegram") +
        '<span>Telegram ile paylaş</span>' +
      '</a>' +
      (!isProfile
        ? '<a class="bio-sheet-row" href="' + esc(safeUrl(rawUrl) || url) + '"' + (isExternal(url) ? ' target="_blank" rel="noopener noreferrer"' : "") + '>' +
            '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>' +
            '<span>Bağlantıyı aç</span>' +
          '</a>'
        : "");

    bd.querySelector("#bio-sheet-actions").innerHTML = actions;
    bd.querySelector("#bio-act-copy").addEventListener("click", function () {
      var btnSpan = this.querySelector("span");
      copyText(url, function () {
        if (btnSpan) btnSpan.textContent = "Kopyalandı ✓";
        setTimeout(closeSheet, 550);
      });
    });
    var nativeBtn = bd.querySelector("#bio-act-native");
    if (nativeBtn) {
      nativeBtn.addEventListener("click", function () {
        navigator.share({ title: title || "Kamu Personel Rehberi", url: url }).catch(function () {});
        closeSheet();
      });
    }

    bd.classList.remove("closing");
    bd.setAttribute("aria-hidden", "false");
    requestAnimationFrame(function () {
      bd.classList.add("open");
      var closeBtn = bd.querySelector("#bio-sheet-close");
      if (closeBtn) closeBtn.focus();
    });
  }

  function closeSheet() {
    var bd = STATE.sheetEl;
    if (!bd || !bd.classList.contains("open")) return;
    bd.classList.add("closing");
    bd.classList.remove("open");
    bd.setAttribute("aria-hidden", "true");
    if (STATE.lastFocus && typeof STATE.lastFocus.focus === "function") {
      try { STATE.lastFocus.focus(); } catch (_e) {}
    }
  }

  function bindInteractiveEvents() {
    var shareBtn = document.getElementById("bio-share-btn");
    if (shareBtn && !shareBtn.dataset.bound) {
      shareBtn.dataset.bound = "1";
      shareBtn.addEventListener("click", function () {
        var nameEl = document.querySelector(".bio-name");
        openSheet(nameEl ? nameEl.textContent : "Kamu Personel Rehberi", PUBLIC_BIO_URL, true);
      });
    }

    document.querySelectorAll(".bio-link-more").forEach(function (btn) {
      if (btn.dataset.bound) return;
      btn.dataset.bound = "1";
      btn.addEventListener("click", function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        openSheet(btn.getAttribute("data-share-title") || "Bağlantı", btn.getAttribute("data-share-url") || PUBLIC_BIO_URL, false);
      });
    });

    document.querySelectorAll("[data-bio-click]").forEach(function (el) {
      if (el.dataset.boundClick) return;
      el.dataset.boundClick = "1";
      el.addEventListener("click", function () {
        track("BIO_CLICK", el.getAttribute("data-bio-click"), "Bio Link");
      });
    });
  }

  function loadSummaryIfNeeded(cfg) {
    var p = (cfg && cfg.profile) || {};
    if (!p.show_live_stats && !p.show_featured_jobs) return Promise.resolve(STATE.summary);
    if (STATE.summary) return Promise.resolve(STATE.summary);
    return fetch("/data/bio_summary.json?t=" + Date.now())
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (data) STATE.summary = data;
        return STATE.summary;
      })
      .catch(function () { return null; });
  }

  function render(cfg) {
    var root = document.getElementById("bio-root");
    if (!root || !cfg) return;
    var profile = cfg.profile || {};
    applyTheme(profile.theme, profile.button_style);

    var avatar = safeUrl(profile.avatar_url || "/assets/img/kpr_avatar_192.webp") || "/assets/img/kpr_avatar_192.webp";
    var links = Array.isArray(cfg.links) ? cfg.links.filter(function (l) {
      return l && l.enabled !== false && Boolean(safeUrl(l.url));
    }) : [];
    var socials = Array.isArray(cfg.socials) ? cfg.socials.filter(function (s) {
      return s && s.enabled !== false && Boolean(safeUrl(s.url));
    }) : [];

    var html = "";
    if (IS_PREVIEW) {
      html += '<div class="bio-preview-banner">Canlı Önizleme</div>';
    }

    html +=
      '<div class="bio-topbar">' +
        '<a href="/" class="bio-icon-circle" aria-label="Ana sayfaya git" title="Ana Sayfa" data-bio-click="Üst Logo Ana Sayfa">' +
          '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 10.5L12 3l9 7.5"/><path d="M5 10v10h14V10"/></svg>' +
        '</a>' +
        '<button type="button" class="bio-icon-circle" id="bio-share-btn" aria-label="Sayfayı paylaş" title="Paylaş">' +
          '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><polyline points="16 6 12 2 8 6"/><line x1="12" y1="2" x2="12" y2="15"/></svg>' +
        '</button>' +
      '</div>';

    var verifiedHtml = profile.verified
      ? '<span class="bio-verified" title="Doğrulanmış" aria-label="Doğrulanmış"><svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg></span>'
      : "";

    var sum = STATE.summary || {};
    var statsHtml = "";
    if (profile.show_live_stats && (sum.open_jobs_count || sum.news_count)) {
      statsHtml =
        '<div class="bio-stats-row">' +
          (sum.open_jobs_count ? '<div class="bio-stat-chip">' + esc(sum.open_jobs_count) + ' <span>açık ilan</span></div>' : "") +
          (sum.news_count ? '<div class="bio-stat-chip">' + esc(sum.news_count) + ' <span>haber</span></div>' : "") +
        '</div>';
    }

    html +=
      '<header class="bio-profile">' +
        '<img class="bio-avatar" src="' + esc(avatar) + '" alt="' + esc(profile.name || "Kamu Personel Rehberi") + '" width="96" height="96" decoding="async" fetchpriority="high">' +
        '<div class="bio-name-row">' +
          '<h1 class="bio-name">' + esc(profile.name || "Kamu Personel Rehberi") + '</h1>' +
          verifiedHtml +
        '</div>' +
        (profile.handle ? '<div class="bio-handle">' + esc(profile.handle) + '</div>' : "") +
        (profile.bio ? '<p class="bio-desc">' + esc(profile.bio) + '</p>' : "") +
        statsHtml +
      '</header>';

    if (links.length) {
      html += '<nav class="bio-links-list" aria-label="Bağlantılar">';
      links.forEach(function (l, idx) {
        var u = safeUrl(l.url);
        var ext = isExternal(u);
        var badge = l.badge ? '<span class="bio-link-badge">' + esc(l.badge) + '</span>' : "";
        html +=
          '<div class="bio-link-row' + (l.featured ? ' featured' : '') + '" style="--i:' + idx + '">' +
            '<a href="' + esc(u) + '" class="bio-link-btn" data-bio-click="' + esc(l.title || l.id || "Bağlantı") + '"' +
            (ext ? ' target="_blank" rel="noopener noreferrer"' : "") + '>' +
              '<span class="bio-link-icon" aria-hidden="true">' + iconSvg(l.icon) + '</span>' +
              '<span class="bio-link-body">' +
                '<span class="bio-link-title">' + esc(l.title) + badge + '</span>' +
                (l.subtitle ? '<span class="bio-link-sub">' + esc(l.subtitle) + '</span>' : "") +
              '</span>' +
              '<span aria-hidden="true"></span>' +
            '</a>' +
            '<button type="button" class="bio-link-more" aria-label="' + esc((l.title || "Bağlantı") + " seçenekleri") + '" data-share-title="' + esc(l.title || "Bağlantı") + '" data-share-url="' + esc(u) + '">' +
              '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><circle cx="12" cy="5" r="1.8"/><circle cx="12" cy="12" r="1.8"/><circle cx="12" cy="19" r="1.8"/></svg>' +
            '</button>' +
          '</div>';
      });
      html += '</nav>';
    }

    if (profile.show_quick_tools) {
      html +=
        '<section class="bio-section-block" aria-label="Hızlı Araçlar">' +
          '<div class="bio-section-head">' +
            '<h2 class="bio-section-title">Hızlı Araçlar</h2>' +
            '<a href="/araclar/" class="bio-section-more" data-bio-click="Tüm Araçlar">Tümü →</a>' +
          '</div>' +
          '<div class="bio-tools-grid">' +
            '<a href="/araclar/kpss-puan-hesaplama/" class="bio-tool-pill" data-bio-click="KPSS Hesapla">KPSS Puan</a>' +
            '<a href="/araclar/memur-maas-hesaplama/" class="bio-tool-pill" data-bio-click="Maaş Hesapla">2027 Maaş</a>' +
            '<a href="/araclar/emekli-ikramiyesi-ve-kidem-tazminati/" class="bio-tool-pill" data-bio-click="İkramiye Kıdem">İkramiye &amp; Kıdem</a>' +
            '<a href="/araclar/4b-kadro-ve-bekleme-suresi/" class="bio-tool-pill" data-bio-click="4B 3+1">4/B 3+1</a>' +
          '</div>' +
        '</section>';
    }

    var topJobs = Array.isArray(sum.top_jobs) ? sum.top_jobs : [];
    if (profile.show_featured_jobs && topJobs.length) {
      var cnt = Math.max(1, Math.min(6, parseInt(profile.featured_jobs_count, 10) || 3));
      html +=
        '<section class="bio-section-block" aria-label="Son Açık İlanlar">' +
          '<div class="bio-section-head">' +
            '<h2 class="bio-section-title">Son Açık İlanlar</h2>' +
            '<a href="/" class="bio-section-more" data-bio-click="Tüm İlanlar">Tümü →</a>' +
          '</div>' +
          '<div class="bio-jobs-list">';
      topJobs.slice(0, cnt).forEach(function (j) {
        var href = safeUrl(j.url) || ("/?ilan=" + encodeURIComponent(j.id));
        var dt = j.end_date ? ("Son: " + formatDateTr(j.end_date)) : "Aktif";
        html +=
          '<a href="' + esc(href) + '" class="bio-job-row" data-bio-click="İlan: ' + esc(j.institution || j.title) + '">' +
            '<div class="bio-job-meta"><span>' + esc(j.institution || "Kamu Kurumu") + '</span><span>' + esc(dt) + '</span></div>' +
            '<div class="bio-job-title">' + esc(j.title) + '</div>' +
          '</a>';
      });
      html += '</div></section>';
    }

    if (socials.length) {
      html += '<div class="bio-socials-row" aria-label="Sosyal Medya">';
      socials.forEach(function (s) {
        var u = safeUrl(s.url);
        if (!u) return;
        html +=
          '<a href="' + esc(u) + '" class="bio-social-btn" target="_blank" rel="noopener noreferrer" aria-label="' + esc(s.label || s.platform) + '" title="' + esc(s.label || s.platform) + '" data-bio-click="Sosyal: ' + esc(s.label || s.platform) + '">' +
            iconSvg(s.platform) +
          '</a>';
      });
      html += '</div>';
    }

    html +=
      '<footer class="bio-footer">' +
        '<a href="/" class="bio-footer-cta" data-bio-click="Alt Buton Siteye Git">kamupersonelrehberiniz.me</a>' +
        '<div class="bio-footer-note">Bağımsız kamu istihdam &amp; ilan portalı</div>' +
      '</footer>';

    root.innerHTML = html;
    root.setAttribute("data-bio-version", String(cfg.updated_at || ""));
    bindInteractiveEvents();
  }

  function init() {
    var root = document.getElementById("bio-root");
    var staticVer = root ? (root.getAttribute("data-bio-version") || "") : "";

    // 1. Ön-derlenmiş statik HTML varsa anında bağla (sıfır bekleme, sıfır titreme)
    bindInteractiveEvents();

    // 2. Canlı analitik (ana içerik çizimini engellemez)
    track("PAGEVIEW", "Kamu Personel Rehberi — Bio Link Hub", "Bio Link Hub");

    // 3. Önizleme modu (Patron Paneli postMessage dinleyici)
    window.addEventListener("message", function (ev) {
      if (ev.origin !== location.origin) return;
      if (ev.data && ev.data.type === "kpr-bio-preview" && ev.data.payload && typeof ev.data.payload === "object") {
        document.documentElement.classList.add("bio-no-anim");
        STATE.config = ev.data.payload;
        loadSummaryIfNeeded(STATE.config).then(function () {
          render(STATE.config);
        });
      }
    });

    // 4. Sessiz sürüm kontrolü: Patron Paneli güncellemesi varsa SSG beklemeden yansıt
    if (!IS_PREVIEW) {
      fetch("/data/bio_links.json?t=" + Date.now(), { cache: "no-store" })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (cfg) {
          if (!cfg || !cfg.updated_at) return;
          STATE.config = cfg;
          if (!staticVer || String(cfg.updated_at) !== staticVer) {
            return loadSummaryIfNeeded(cfg).then(function () {
              document.documentElement.classList.add("bio-no-anim");
              render(cfg);
            });
          }
        })
        .catch(function () {});
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
