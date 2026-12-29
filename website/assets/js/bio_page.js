/* Kamu Personel Rehberi — Markalı Link-in-Bio Hub JS (v1.0)
 * - /data/bio_links.json ve /data/jobs.json verilerini okur
 * - ?preview=1 modunda Patron Paneli postMessage canlı güncellemelerini dinler
 * - Boş URL'li veya pasif linkleri asla göstermez
 * - Gerçek BIO_CLICK ve PAGEVIEW olaylarını Supabase analitiğe kaydeder
 */
(function () {
  "use strict";

  var SUPABASE_URL = "https://lxffirosgbrfptnbjvdg.supabase.co";
  var SUPABASE_KEY = "sb_publishable_VHW7Sg89AM9NV6DqOHLTzQ_BMO4BBV9";
  var IS_PREVIEW = new URLSearchParams(location.search).get("preview") === "1";

  var STATE = {
    config: null,
    jobs: [],
    newsCount: 0,
  };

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
      var refLbl = ref.indexOf("instagram") !== -1 ? "Instagram" : (ref.indexOf("t.me") !== -1 ? "Telegram Kanalı" : (ref.indexOf("google.") !== -1 ? "Google Arama" : (ref && ref.indexOf("kamupersonelrehberiniz.me") === -1 ? ref.replace(/^https?:\/\//, "").split("/")[0] : "Instagram Bio / Doğrudan")));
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

  function showToast(msg) {
    var old = document.getElementById("bio-toast");
    if (old) old.remove();
    var el = document.createElement("div");
    el.id = "bio-toast";
    el.className = "bio-toast";
    el.setAttribute("role", "status");
    el.textContent = msg;
    document.body.appendChild(el);
    setTimeout(function () { if (el.parentNode) el.remove(); }, 2600);
  }

  function iconSvg(kind) {
    var k = String(kind || "link").toLowerCase();
    var map = {
      globe: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>',
      telegram: '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm4.64 6.8c-.15 1.58-.8 5.42-1.13 7.19-.14.75-.42 1-.68 1.03-.58.05-1.02-.38-1.58-.75-.88-.58-1.38-.94-2.23-1.5-.99-.65-.35-1.01.22-1.59.15-.15 2.71-2.48 2.76-2.69a.2.2 0 00-.05-.18c-.06-.05-.14-.03-.21-.02-.09.02-1.49.95-4.22 2.79-.4.27-.76.41-1.08.4-.36-.01-1.04-.2-1.55-.37-.63-.2-1.12-.31-1.08-.66.02-.18.27-.36.74-.55 2.92-1.27 4.86-2.11 5.83-2.51 2.78-1.16 3.35-1.36 3.73-1.36.08 0 .27.02.39.12.1.08.13.19.14.27-.01.06.01.24 0 .37z"/></svg>',
      whatsapp: '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2 22l5.25-1.38a9.9 9.9 0 004.79 1.22h.01c5.46 0 9.91-4.45 9.91-9.91S17.5 2 12.04 2zm5.79 14.12c-.24.68-1.4 1.3-1.93 1.38-.5.08-1.14.11-1.84-.11-.42-.14-.97-.32-1.67-.62-2.94-1.27-4.86-4.24-5.01-4.44-.15-.2-1.2-1.59-1.2-3.04 0-1.44.75-2.15 1.02-2.44.27-.29.59-.36.78-.36h.56c.18 0 .42-.07.66.5.24.58.83 2.02.9 2.17.07.15.12.32.02.52-.1.2-.15.32-.29.49-.15.17-.31.38-.44.51-.15.15-.3.31-.13.6.17.29.76 1.25 1.63 2.03 1.12.99 2.06 1.3 2.35 1.44.29.15.46.12.63-.07.17-.2.73-.85.93-1.14.2-.29.39-.24.66-.15.27.1 1.71.81 2 .95.29.15.49.22.56.34.07.12.07.7-.17 1.38z"/></svg>',
      instagram: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none"/></svg>',
      youtube: '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M23.5 6.2a3 3 0 00-2.1-2.1C19.5 3.6 12 3.6 12 3.6s-7.5 0-9.4.5A3 3 0 00.5 6.2 31 31 0 000 12a31 31 0 00.5 5.8 3 3 0 002.1 2.1c1.9.5 9.4.5 9.4.5s7.5 0 9.4-.5a3 3 0 002.1-2.1A31 31 0 0024 12a31 31 0 00-.5-5.8zM9.6 15.6V8.4l6.3 3.6-6.3 3.6z"/></svg>',
      calculator: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="4" y="2" width="16" height="20" rx="2"/><line x1="8" y1="6" x2="16" y2="6"/><line x1="8" y1="11" x2="10" y2="11"/><line x1="14" y1="11" x2="16" y2="11"/><line x1="8" y1="15" x2="10" y2="15"/><line x1="14" y1="15" x2="16" y2="15"/></svg>',
      wallet: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12V7H5a2 2 0 010-4h14v4"/><path d="M3 5v14a2 2 0 002 2h16v-5"/><path d="M18 12a2 2 0 000 4h4v-4h-4z"/></svg>',
      book: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5A2.5 2.5 0 016.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 014 19.5v-15A2.5 2.5 0 016.5 2z"/></svg>',
      bell: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 8A6 6 0 006 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 01-3.46 0"/></svg>',
      briefcase: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 00-2-2h-4a2 2 0 00-2 2v2"/></svg>',
      link: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10 13a5 5 0 007.54.54l3-3a5 5 0 00-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 00-7.54-.54l-3 3a5 5 0 007.07 7.07l1.71-1.71"/></svg>',
    };
    return map[k] || map.link;
  }

  function formatDateTr(iso) {
    if (!iso) return "";
    var s = String(iso).slice(0, 10);
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
    if (!m) return s;
    var months = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"];
    return parseInt(m[3], 10) + " " + (months[parseInt(m[2], 10) - 1] || m[2]);
  }

  function filterOpenJobs(rawJobs) {
    if (!Array.isArray(rawJobs)) return [];
    return rawJobs.filter(function (j) {
      if (!j || j.is_cancellation || j.is_non_recruitment) return false;
      var st = String(j.status || "").toLocaleUpperCase("tr-TR");
      if (st.indexOf("DOLDU") !== -1 || st.indexOf("İPTAL") !== -1) return false;
      return Boolean(j.title);
    });
  }

  function render() {
    var root = document.getElementById("bio-root");
    if (!root || !STATE.config) return;
    var cfg = STATE.config;
    var profile = cfg.profile || {};
    var theme = ["midnight", "glass", "emerald"].indexOf(profile.theme) !== -1 ? profile.theme : "midnight";
    document.documentElement.setAttribute("data-bio-theme", theme);

    var avatar = safeUrl(profile.avatar_url || "/assets/img/kpr_brand_logo.png") || "/assets/img/kpr_brand_logo.png";
    var links = Array.isArray(cfg.links) ? cfg.links.filter(function (l) {
      return l && l.enabled !== false && Boolean(safeUrl(l.url));
    }) : [];
    var socials = Array.isArray(cfg.socials) ? cfg.socials.filter(function (s) {
      return s && s.enabled !== false && Boolean(safeUrl(s.url));
    }) : [];

    var html = "";
    if (IS_PREVIEW) {
      html += '<div class="bio-preview-banner">Canlı Önizleme Modu — Değişiklikler henüz kaydedilmedi</div>';
    }

    html +=
      '<div class="bio-topbar">' +
        '<a href="/" class="bio-top-pill"><span class="bio-live-dot" aria-hidden="true"></span> kamupersonelrehberiniz.me</a>' +
        '<button type="button" class="bio-share-btn" id="bio-share-btn" aria-label="Bu sayfayı paylaş">' +
          '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/></svg>' +
          'Paylaş' +
        '</button>' +
      '</div>';

    var verifiedHtml = profile.verified
      ? '<span class="bio-verified" title="Resmî Kanal" aria-label="Doğrulanmış"><svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.5"><polyline points="20 6 9 17 4 12"/></svg></span>'
      : "";

    var statsHtml = "";
    if (profile.show_live_stats !== false && (STATE.jobs.length > 0 || STATE.newsCount > 0)) {
      statsHtml =
        '<div class="bio-stats-row">' +
          (STATE.jobs.length > 0 ? '<div class="bio-stat-chip">' + STATE.jobs.length + ' <span>açık ilan</span></div>' : "") +
          (STATE.newsCount > 0 ? '<div class="bio-stat-chip">' + STATE.newsCount + ' <span>güncel haber</span></div>' : "") +
          '<div class="bio-stat-chip">Ücretsiz <span>5 araç</span></div>' +
        '</div>';
    }

    html +=
      '<header class="bio-profile-card">' +
        '<div class="bio-avatar-wrap">' +
          '<img class="bio-avatar" src="' + esc(avatar) + '" alt="' + esc(profile.name || "Kamu Personel Rehberi") + '" width="86" height="86">' +
        '</div>' +
        '<div class="bio-name-row">' +
          '<h1 class="bio-name">' + esc(profile.name || "Kamu Personel Rehberi") + '</h1>' +
          verifiedHtml +
        '</div>' +
        (profile.handle ? '<div class="bio-handle">' + esc(profile.handle) + '</div>' : "") +
        (profile.bio ? '<p class="bio-desc">' + esc(profile.bio) + '</p>' : "") +
        statsHtml +
      '</header>';

    if (links.length) {
      html += '<nav class="bio-links-list" aria-label="Öne Çıkan Bağlantılar">';
      links.forEach(function (l) {
        var u = safeUrl(l.url);
        var ext = isExternal(u);
        var cls = "bio-link-card" + (l.featured ? " featured" : "");
        var badge = l.badge ? '<span class="bio-link-badge">' + esc(l.badge) + '</span>' : "";
        html +=
          '<a href="' + esc(u) + '" class="' + cls + '" data-bio-click="' + esc(l.title || l.id || "Bağlantı") + '"' +
          (ext ? ' target="_blank" rel="noopener noreferrer"' : "") + '>' +
            '<span class="bio-link-icon" aria-hidden="true">' + iconSvg(l.icon) + '</span>' +
            '<span class="bio-link-body">' +
              '<span class="bio-link-title-row"><span class="bio-link-title">' + esc(l.title) + '</span>' + badge + '</span>' +
              (l.subtitle ? '<div class="bio-link-sub">' + esc(l.subtitle) + '</div>' : "") +
            '</span>' +
            '<span class="bio-link-arrow" aria-hidden="true">→</span>' +
          '</a>';
      });
      html += '</nav>';
    }

    if (profile.show_quick_tools !== false) {
      html +=
        '<section class="bio-section-card" aria-label="Hızlı Araçlar">' +
          '<div class="bio-section-head">' +
            '<h2 class="bio-section-title">Hızlı Araçlar</h2>' +
            '<a href="/araclar/" class="bio-section-more" data-bio-click="Tüm Araçlar">Tümü →</a>' +
          '</div>' +
          '<div class="bio-tools-grid">' +
            '<a href="/araclar/kpss-puan-hesaplama/" class="bio-tool-pill" data-bio-click="KPSS Hesapla">KPSS Puan</a>' +
            '<a href="/araclar/memur-maas-hesaplama/" class="bio-tool-pill" data-bio-click="Maaş Hesapla">2027 Maaş</a>' +
            '<a href="/araclar/emekli-ikramiyesi-ve-kidem-tazminati/" class="bio-tool-pill" data-bio-click="İkramiye Kıdem">İkramiye &amp; Kıdem</a>' +
            '<a href="/araclar/4b-kadro-ve-bekleme-suresi/" class="bio-tool-pill" data-bio-click="4B 3+1">4/B 3+1 Hesapla</a>' +
          '</div>' +
        '</section>';
    }

    if (profile.show_featured_jobs !== false && STATE.jobs.length > 0) {
      var cnt = Math.max(1, Math.min(6, parseInt(profile.featured_jobs_count, 10) || 3));
      var top = STATE.jobs.slice(0, cnt);
      html +=
        '<section class="bio-section-card" aria-label="Son Açık İlanlar">' +
          '<div class="bio-section-head">' +
            '<h2 class="bio-section-title">Son Açık İlanlar</h2>' +
            '<a href="/" class="bio-section-more" data-bio-click="Tüm İlanlar">Tümü →</a>' +
          '</div>' +
          '<div class="bio-jobs-list">';
      top.forEach(function (j) {
        var href = j.detail_url ? safeUrl("/" + String(j.detail_url).replace(/^\/+/, "")) : "/?ilan=" + encodeURIComponent(j.id);
        var dt = j.application_end_date ? "Son: " + formatDateTr(j.application_end_date) : (j.status || "Aktif");
        html +=
          '<a href="' + esc(href) + '" class="bio-job-row" data-bio-click="İlan: ' + esc(j.institution || j.title) + '">' +
            '<div class="bio-job-meta"><span>' + esc(j.institution || "Kamu Kurumu") + '</span><span>' + esc(dt) + '</span></div>' +
            '<div class="bio-job-title">' + esc(j.title) + '</div>' +
          '</a>';
      });
      html += '</div></section>';
    }

    if (socials.length) {
      html += '<div class="bio-socials-row" aria-label="Sosyal Medya Kanalları">';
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
        'Bağımsız kamu istihdam portalı · <a href="/">kamupersonelrehberiniz.me</a>' +
      '</footer>';

    root.innerHTML = html;

    var shareBtn = document.getElementById("bio-share-btn");
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var url = "https://kamupersonelrehberiniz.me/bio/";
        if (navigator.share) {
          navigator.share({ title: profile.name || "Kamu Personel Rehberi", text: profile.bio || "", url: url }).catch(function () {});
        } else if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(url).then(function () { showToast("Bio bağlantısı kopyalandı!"); }).catch(function () { showToast(url); });
        } else {
          showToast(url);
        }
      });
    }

    root.querySelectorAll("[data-bio-click]").forEach(function (el) {
      el.addEventListener("click", function () {
        track("BIO_CLICK", el.getAttribute("data-bio-click"), "Bio Link");
      });
    });
  }

  function init() {
    var ts = Date.now();
    Promise.all([
      fetch("/data/bio_links.json?t=" + ts).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }),
      fetch("/data/jobs.json?t=" + ts).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }),
      fetch("/data/editorial_news.json?t=" + ts).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }),
    ]).then(function (res) {
      if (res[0]) STATE.config = res[0];
      if (res[1] && Array.isArray(res[1].jobs)) STATE.jobs = filterOpenJobs(res[1].jobs);
      if (res[2] && Array.isArray(res[2].articles)) STATE.newsCount = res[2].articles.length;
      render();
      track("PAGEVIEW", "Kamu Personel Rehberi — Bio Link Hub", "Bio Link Hub");
    });

    window.addEventListener("message", function (ev) {
      if (ev.origin !== location.origin) return;
      if (ev.data && ev.data.type === "kpr-bio-preview" && ev.data.payload && typeof ev.data.payload === "object") {
        STATE.config = ev.data.payload;
        render();
      }
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
