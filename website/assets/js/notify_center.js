/* ==========================================================================
   KAMU PERSONEL REHBERİ — BİLDİRİM MERKEZİ (v1.0)
   - Header çan butonu (#kpr-notify-btn) + okunmamış rozeti (#kpr-notify-badge)
   - Canlı son ilanlar & son haberler çekmecesi (dark/light, erişilebilir)
   - AdSense / Better Ads uyumlu kompakt kayan pop-up (tam ekran karartma YOK)
   - Tarayıcı Bildirimleri + Telegram & WhatsApp kanalı entegrasyonu
   ========================================================================== */
(function () {
  "use strict";

  var SUPA_URL = "https://lxffirosgbrfptnbjvdg.supabase.co";
  var SUPA_KEY = "sb_publishable_VHW7Sg89AM9NV6DqOHLTzQ_BMO4BBV9";
  var TG_URL = "https://t.me/kamupersonelrehberi";
  var DISMISS_DAYS = 14;
  var POPUP_BLOCKED_PREFIXES = [
    "/patron",
    "/bio",
    "/link",
    "/gizlilik-politikasi",
    "/cerez-politikasi",
    "/kullanim-kosullari",
    "/hakkimizda",
    "/iletisim"
  ];

  var STORE = {
    enabled: "kpr_web_notify",
    seenIds: "kpr_notify_seen_ids",
    dismissedAt: "kpr_notify_popup_dismissed_at",
    pref: "kpr_notify_pref",
    nativeSentAt: "kpr_notify_native_sent_at"
  };

  var STATE = {
    loaded: false,
    loading: false,
    open: false,
    tab: "jobs",
    jobs: [],
    news: [],
    waUrl: "",
    seenSet: new Set(),
    unreadCount: 0,
    popupShown: false,
    pref: "all"
  };

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function safeUrl(u, fallback) {
    var s = String(u || "").trim();
    if (!s) return fallback || "/";
    if (s.charAt(0) === "/" && s.indexOf("//") !== 0) return s;
    if (/^https?:\/\//i.test(s)) return s;
    return fallback || "/";
  }

  function readStorage(k) {
    try { return localStorage.getItem(k); } catch (e) { return null; }
  }

  function writeStorage(k, v) {
    try { localStorage.setItem(k, v); } catch (e) {}
  }

  function isBlockedPath() {
    var p = (location.pathname || "/").toLowerCase();
    for (var i = 0; i < POPUP_BLOCKED_PREFIXES.length; i++) {
      if (p === POPUP_BLOCKED_PREFIXES[i] || p.indexOf(POPUP_BLOCKED_PREFIXES[i] + "/") === 0) {
        return true;
      }
    }
    return false;
  }

  function trackNotify(evType, label) {
    try {
      fetch(SUPA_URL + "/rest/v1/site_analytics_events", {
        method: "POST",
        headers: {
          "apikey": SUPA_KEY,
          "Authorization": "Bearer " + SUPA_KEY,
          "Content-Type": "application/json",
          "Prefer": "return=minimal"
        },
        body: JSON.stringify({
          event_type: evType,
          job_id: null,
          job_title: String(label || "").slice(0, 120),
          category: "Bildirim Merkezi",
          referrer: "Site İçi",
          user_agent: (navigator.userAgent || "").slice(0, 240)
        }),
        keepalive: true
      }).catch(function () {});
    } catch (e) {}
  }

  function loadSeenIds() {
    STATE.seenSet = new Set();
    try {
      var raw = readStorage(STORE.seenIds);
      if (raw) {
        var arr = JSON.parse(raw);
        if (Array.isArray(arr)) {
          arr.forEach(function (x) { STATE.seenSet.add(String(x)); });
        }
      }
    } catch (e) {}
    var pref = readStorage(STORE.pref);
    if (pref === "kpss_free" || pref === "sozlesmeli" || pref === "news" || pref === "all") {
      STATE.pref = pref;
    }
  }

  function persistSeenIds() {
    try {
      var arr = Array.from(STATE.seenSet).slice(-120);
      writeStorage(STORE.seenIds, JSON.stringify(arr));
    } catch (e) {}
  }

  function isBrowserNotifyOn() {
    return (
      typeof Notification !== "undefined" &&
      Notification.permission === "granted" &&
      readStorage(STORE.enabled) === "on"
    );
  }

  function registerSW() {
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(function () {});
    }
  }

  function formatShortDate(raw) {
    var s = String(raw || "").trim();
    var m = s.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (!m) return s || "";
    var months = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"];
    var mi = parseInt(m[2], 10) - 1;
    return parseInt(m[3], 10) + " " + (months[mi] || m[2]);
  }

  function filterJobsByPref(list) {
    if (STATE.pref === "kpss_free") {
      return list.filter(function (j) { return Boolean(j.inferred_is_kpss_free); });
    }
    if (STATE.pref === "sozlesmeli") {
      return list.filter(function (j) {
        return /sözleşmeli|4\/b/i.test(String(j.category || "") + " " + String(j.title || ""));
      });
    }
    return list;
  }

  function computeItems(jobsJson, newsJson, bioJson) {
    var rawJobs = (jobsJson && Array.isArray(jobsJson.jobs)) ? jobsJson.jobs : [];
    var openJobs = rawJobs.filter(function (j) {
      return (
        j &&
        !j.is_cancellation &&
        !j.is_non_recruitment &&
        j.status !== "SÜRESİ DOLDU" &&
        j.status !== "İPTAL / DÜZELTME"
      );
    });
    openJobs.sort(function (a, b) {
      var da = String(a.created_at || "");
      var db = String(b.created_at || "");
      if (db !== da) return db.localeCompare(da);
      return (Number(b.sort_key) || 0) - (Number(a.sort_key) || 0);
    });
    STATE.jobs = openJobs.slice(0, 12);

    var rawNews = (newsJson && Array.isArray(newsJson.articles)) ? newsJson.articles : [];
    rawNews.sort(function (a, b) {
      return String(b.publish_date || "").localeCompare(String(a.publish_date || ""));
    });
    STATE.news = rawNews.slice(0, 6);

    STATE.waUrl = "";
    if (bioJson && Array.isArray(bioJson.socials)) {
      bioJson.socials.forEach(function (soc) {
        if (soc && soc.platform === "whatsapp" && soc.enabled && soc.url && /^https:\/\//i.test(soc.url)) {
          STATE.waUrl = soc.url.trim();
        }
      });
    }
    if (!STATE.waUrl && bioJson && Array.isArray(bioJson.links)) {
      bioJson.links.forEach(function (lnk) {
        if (lnk && lnk.icon === "whatsapp" && lnk.enabled && lnk.url && /^https:\/\//i.test(lnk.url)) {
          STATE.waUrl = lnk.url.trim();
        }
      });
    }

    var unread = 0;
    STATE.jobs.slice(0, 6).forEach(function (j) {
      if (!STATE.seenSet.has("j:" + j.id)) unread += 1;
    });
    STATE.news.slice(0, 5).forEach(function (a) {
      if (!STATE.seenSet.has("n:" + (a.slug || a.id))) unread += 1;
    });
    STATE.unreadCount = unread;
    updateBellBadge();
    maybeSendSummaryNotification();
  }

  function updateBellBadge() {
    var badge = document.getElementById("kpr-notify-badge");
    if (!badge) return;
    if (STATE.unreadCount > 0) {
      badge.textContent = STATE.unreadCount > 9 ? "9+" : String(STATE.unreadCount);
      badge.hidden = false;
    } else {
      badge.hidden = true;
    }
    var btn = document.getElementById("kpr-notify-btn");
    if (btn) {
      btn.classList.toggle("notify-active", isBrowserNotifyOn());
      btn.setAttribute("aria-label", STATE.unreadCount > 0 ? "Bildirimler (" + STATE.unreadCount + " yeni)" : "Bildirimler");
    }
  }

  function maybeSendSummaryNotification() {
    if (!isBrowserNotifyOn() || STATE.unreadCount <= 0) return;
    var lastSent = parseInt(readStorage(STORE.nativeSentAt) || "0", 10) || 0;
    if (Date.now() - lastSent < 12 * 3600 * 1000) return;
    var firstJob = filterJobsByPref(STATE.jobs)[0] || STATE.jobs[0];
    if (!firstJob) return;
    var key = "j:" + firstJob.id;
    if (STATE.seenSet.has(key)) return;
    var title = "Yeni Kamu İlanları (" + STATE.unreadCount + ")";
    var body = (firstJob.institution ? firstJob.institution + " — " : "") + (firstJob.title || "Güncel duyurular yayımlandı.");
    var url = firstJob.detail_url ? safeUrl("/" + String(firstJob.detail_url).replace(/^\/+/, "")) : "/";
    writeStorage(STORE.nativeSentAt, String(Date.now()));
    sendNativeNotification(title, body, url);
  }

  function sendNativeNotification(title, body, url) {
    if (typeof Notification === "undefined" || Notification.permission !== "granted") return;
    try {
      if (navigator.serviceWorker && navigator.serviceWorker.ready) {
        navigator.serviceWorker.ready.then(function (reg) {
          if (reg && typeof reg.showNotification === "function") {
            reg.showNotification(title, {
              body: body,
              icon: "/assets/img/apple-touch-icon.png",
              badge: "/favicon.ico",
              data: { url: url || "/" }
            });
          }
        }).catch(function () {});
        return;
      }
      var n = new Notification(title, { body: body, icon: "/assets/img/apple-touch-icon.png" });
      n.onclick = function () {
        window.focus();
        location.href = url || "/";
      };
    } catch (e) {}
  }

  function loadData() {
    if (STATE.loaded || STATE.loading) return Promise.resolve();
    STATE.loading = true;
    return Promise.all([
      fetch("/data/jobs.json").then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }),
      fetch("/data/editorial_news.json").then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }),
      fetch("/data/bio_links.json").then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; })
    ]).then(function (res) {
      STATE.loaded = true;
      STATE.loading = false;
      computeItems(res[0], res[1], res[2]);
      if (STATE.open) renderDrawerContent();
    }).catch(function () {
      STATE.loading = false;
    });
  }

  function showMiniToast(msg) {
    var old = document.getElementById("kpr-notify-toast");
    if (old) old.remove();
    var el = document.createElement("div");
    el.id = "kpr-notify-toast";
    el.className = "kpr-notify-toast";
    el.setAttribute("role", "status");
    el.textContent = msg;
    document.body.appendChild(el);
    setTimeout(function () { if (el.parentNode) el.remove(); }, 3400);
  }

  function toggleBrowserNotify(fromPopup) {
    if (typeof Notification === "undefined") {
      showMiniToast("Tarayıcınız masaüstü/mobil web bildirimlerini desteklemiyor. Telegram kanalımıza katılabilirsiniz.");
      return;
    }
    if (isBrowserNotifyOn() && !fromPopup) {
      writeStorage(STORE.enabled, "off");
      updateBellBadge();
      if (STATE.open) renderDrawerContent();
      showMiniToast("Tarayıcı bildirimleri kapatıldı.");
      return;
    }
    if (Notification.permission === "denied") {
      showMiniToast("Bildirim izni tarayıcıda engellenmiş. Adres çubuğundan izin verebilir veya Telegram'ı kullanabilirsiniz.");
      return;
    }
    Notification.requestPermission().then(function (perm) {
      if (perm === "granted") {
        writeStorage(STORE.enabled, "on");
        hidePopup();
        updateBellBadge();
        if (STATE.open) renderDrawerContent();
        sendNativeNotification(
          "Bildirimler Açıldı",
          "Yeni kamu alım ilanları ve haberleri için buradan özet bildirim alacaksınız.",
          "/"
        );
        showMiniToast("Tarayıcı bildirimleri açıldı ✓");
        trackNotify("NOTIFY_ALLOW", "Tarayıcı Bildirimi Açıldı");
      } else {
        showMiniToast("Bildirim izni verilmedi. Telegram kanalından anlık takip edebilirsiniz.");
      }
    }).catch(function () {});
  }

  function markAllSeen() {
    STATE.jobs.slice(0, 6).forEach(function (j) { STATE.seenSet.add("j:" + j.id); });
    STATE.news.slice(0, 5).forEach(function (a) { STATE.seenSet.add("n:" + (a.slug || a.id)); });
    persistSeenIds();
    STATE.unreadCount = 0;
    updateBellBadge();
  }

  function ensureDrawer() {
    var existing = document.getElementById("kpr-notify-drawer");
    if (existing) return existing;
    var el = document.createElement("aside");
    el.id = "kpr-notify-drawer";
    el.className = "kpr-notify-drawer";
    el.setAttribute("role", "dialog");
    el.setAttribute("aria-label", "Bildirim Merkezi");
    el.hidden = true;
    document.body.appendChild(el);
    return el;
  }

  function renderDrawerContent() {
    var drawer = ensureDrawer();
    var on = isBrowserNotifyOn();
    var filteredJobs = filterJobsByPref(STATE.jobs).slice(0, 6);
    var feedHtml = "";

    if (!STATE.loaded) {
      feedHtml = '<div class="kpr-nd-empty">Güncel ilan ve haberler yükleniyor...</div>';
    } else if (STATE.tab === "jobs") {
      if (!filteredJobs.length) {
        feedHtml = '<div class="kpr-nd-empty">Bu filtrede yeni ilan bulunamadı.</div>';
      } else {
        feedHtml = filteredJobs.map(function (j) {
          var key = "j:" + j.id;
          var isNew = !STATE.seenSet.has(key);
          var href = j.detail_url ? safeUrl("/" + String(j.detail_url).replace(/^\/+/, "")) : ("/?ilan=" + encodeURIComponent(String(j.id || "")));
          var dateLbl = formatShortDate(j.created_at);
          return (
            '<a class="kpr-nd-item" href="' + esc(href) + '">' +
              '<div class="kpr-nd-item-top">' +
                '<span class="kpr-nd-inst">' + esc(j.institution || "Kamu Kurumu") + '</span>' +
                (isNew ? '<span class="kpr-nd-new">YENİ</span>' : (dateLbl ? '<span class="kpr-nd-date">' + esc(dateLbl) + '</span>' : '')) +
              '</div>' +
              '<div class="kpr-nd-item-title">' + esc(j.title || "Kamu Personel Alımı") + '</div>' +
            '</a>'
          );
        }).join("");
      }
    } else {
      var newsItems = STATE.news.slice(0, 5);
      if (!newsItems.length) {
        feedHtml = '<div class="kpr-nd-empty">Güncel haber bulunamadı.</div>';
      } else {
        feedHtml = newsItems.map(function (a) {
          var key = "n:" + (a.slug || a.id);
          var isNew = !STATE.seenSet.has(key);
          var href = a.slug ? "/haber/" + encodeURIComponent(a.slug) + "/" : "/haberler/";
          var dateLbl = a.publish_date_formatted || formatShortDate(a.publish_date);
          return (
            '<a class="kpr-nd-item" href="' + esc(href) + '">' +
              '<div class="kpr-nd-item-top">' +
                '<span class="kpr-nd-inst">' + esc(a.category_label || "Kamu Haber") + '</span>' +
                (isNew ? '<span class="kpr-nd-new">YENİ</span>' : (dateLbl ? '<span class="kpr-nd-date">' + esc(dateLbl) + '</span>' : '')) +
              '</div>' +
              '<div class="kpr-nd-item-title">' + esc(a.headline || "Güncel Duyuru") + '</div>' +
            '</a>'
          );
        }).join("");
      }
    }

    var prefs = [
      ["all", "Tümü"],
      ["kpss_free", "KPSS'siz"],
      ["sozlesmeli", "4/B"],
      ["news", "Haberler"]
    ];
    var prefsHtml = prefs.map(function (p) {
      return '<button type="button" class="kpr-nd-pref' + (STATE.pref === p[0] ? ' active' : '') + '" data-nd-pref="' + p[0] + '">' + p[1] + '</button>';
    }).join("");

    var waBtn = STATE.waUrl
      ? '<a href="' + esc(STATE.waUrl) + '" target="_blank" rel="noopener noreferrer" class="kpr-nd-chan wa">WhatsApp Kanalı ↗</a>'
      : '';

    drawer.innerHTML =
      '<div class="kpr-nd-head">' +
        '<div>' +
          '<div class="kpr-nd-title">Bildirim Merkezi</div>' +
          '<div class="kpr-nd-sub">Yeni ilanlar &amp; doğrulanmış kamu haberleri</div>' +
        '</div>' +
        '<button type="button" class="kpr-nd-close" id="kpr-nd-close" aria-label="Bildirim merkezini kapat">&times;</button>' +
      '</div>' +
      '<div class="kpr-nd-control">' +
        '<div class="kpr-nd-ctrl-row">' +
          '<span class="kpr-nd-ctrl-label">Tarayıcı Bildirimleri</span>' +
          '<button type="button" class="kpr-nd-toggle' + (on ? ' on' : '') + '" id="kpr-nd-toggle">' + (on ? 'Açık ✓' : 'Aç') + '</button>' +
        '</div>' +
        '<p class="kpr-nd-help">Tarayıcı bildirimleri siteyi tekrar ziyaret ettiğinizde yeni kayıtları özetler. Telefonunuza 7/24 anlık düşmesi için aşağıdaki kanallara katılabilirsiniz.</p>' +
        '<div class="kpr-nd-chans">' +
          '<a href="' + esc(TG_URL) + '" target="_blank" rel="noopener noreferrer" class="kpr-nd-chan tg">Telegram Kanalı ↗</a>' +
          waBtn +
        '</div>' +
        '<div class="kpr-nd-prefs" aria-label="Bildirim filtresi">' + prefsHtml + '</div>' +
      '</div>' +
      '<div class="kpr-nd-tabs" role="tablist">' +
        '<button type="button" class="kpr-nd-tab' + (STATE.tab === 'jobs' ? ' active' : '') + '" data-nd-tab="jobs">Son İlanlar (' + Math.min(6, filteredJobs.length) + ')</button>' +
        '<button type="button" class="kpr-nd-tab' + (STATE.tab === 'news' ? ' active' : '') + '" data-nd-tab="news">Son Haberler (' + Math.min(5, STATE.news.length) + ')</button>' +
      '</div>' +
      '<div class="kpr-nd-list">' + feedHtml + '</div>' +
      '<div class="kpr-nd-foot">' +
        '<a href="/ilanlar/">Tüm İl &amp; Kategori İlanları →</a>' +
        '<a href="/haberler/">Haberler →</a>' +
      '</div>';

    var closeBtn = document.getElementById("kpr-nd-close");
    if (closeBtn) closeBtn.addEventListener("click", closeDrawer);

    var toggleBtn = document.getElementById("kpr-nd-toggle");
    if (toggleBtn) toggleBtn.addEventListener("click", function (ev) { ev.stopPropagation(); toggleBrowserNotify(false); });

    drawer.querySelectorAll("[data-nd-tab]").forEach(function (b) {
      b.addEventListener("click", function (ev) {
        ev.stopPropagation();
        STATE.tab = b.getAttribute("data-nd-tab") || "jobs";
        renderDrawerContent();
      });
    });

    drawer.querySelectorAll("[data-nd-pref]").forEach(function (b) {
      b.addEventListener("click", function (ev) {
        ev.stopPropagation();
        STATE.pref = b.getAttribute("data-nd-pref") || "all";
        writeStorage(STORE.pref, STATE.pref);
        if (STATE.pref === "news") STATE.tab = "news";
        else if (STATE.tab === "news") STATE.tab = "jobs";
        renderDrawerContent();
      });
    });
  }

  function openDrawer() {
    var btn = document.getElementById("kpr-notify-btn");
    var drawer = ensureDrawer();
    STATE.open = true;
    drawer.hidden = false;
    if (btn) btn.setAttribute("aria-expanded", "true");
    hidePopup();
    if (!STATE.loaded) {
      renderDrawerContent();
      loadData().then(function () {
        renderDrawerContent();
        markAllSeen();
      });
    } else {
      renderDrawerContent();
      setTimeout(markAllSeen, 200);
    }
    trackNotify("NOTIFY_OPEN", "Bildirim Merkezi Açıldı");
  }

  function closeDrawer() {
    var btn = document.getElementById("kpr-notify-btn");
    var drawer = document.getElementById("kpr-notify-drawer");
    STATE.open = false;
    if (drawer) drawer.hidden = true;
    if (btn) btn.setAttribute("aria-expanded", "false");
  }

  function canShowPopup() {
    if (STATE.popupShown || STATE.open || isBlockedPath() || isBrowserNotifyOn()) return false;
    if (typeof Notification !== "undefined" && Notification.permission === "denied") return false;
    var dismissed = parseInt(readStorage(STORE.dismissedAt) || "0", 10) || 0;
    if (dismissed && Date.now() - dismissed < DISMISS_DAYS * 86400 * 1000) return false;
    return true;
  }

  function hidePopup() {
    var p = document.getElementById("kpr-notify-popup");
    if (p) p.remove();
  }

  function dismissPopup() {
    writeStorage(STORE.dismissedAt, String(Date.now()));
    hidePopup();
    trackNotify("NOTIFY_DISMISS", "Kompakt Bildirim Kapatıldı");
  }

  function showPopup() {
    if (!canShowPopup()) return;
    STATE.popupShown = true;
    var el = document.createElement("div");
    el.id = "kpr-notify-popup";
    el.className = "kpr-notify-popup";
    el.setAttribute("role", "region");
    el.setAttribute("aria-label", "Yeni ilan bildirim daveti");
    el.innerHTML =
      '<div class="kpr-np-top">' +
        '<div class="kpr-np-icon" aria-hidden="true">' +
          '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>' +
        '</div>' +
        '<div class="kpr-np-text">' +
          '<strong>Yeni kamu ilanlarını kaçırmayın</strong>' +
          '<span>Resmî duyurular yayımlandığında özet bildirim veya Telegram uyarısı alın.</span>' +
        '</div>' +
        '<button type="button" class="kpr-np-close" id="kpr-np-close" aria-label="Kapat">&times;</button>' +
      '</div>' +
      '<div class="kpr-np-actions">' +
        '<button type="button" class="kpr-np-allow" id="kpr-np-allow">Bildirimleri Aç</button>' +
        '<a href="' + esc(TG_URL) + '" target="_blank" rel="noopener noreferrer" class="kpr-np-tg">Telegram Kanalı</a>' +
      '</div>';
    document.body.appendChild(el);
    document.getElementById("kpr-np-close").addEventListener("click", dismissPopup);
    document.getElementById("kpr-np-allow").addEventListener("click", function () {
      toggleBrowserNotify(true);
    });
  }

  function init() {
    loadSeenIds();
    registerSW();

    var btn = document.getElementById("kpr-notify-btn");
    if (btn) {
      btn.setAttribute("aria-expanded", "false");
      btn.setAttribute("aria-controls", "kpr-notify-drawer");
      btn.addEventListener("click", function (ev) {
        ev.stopPropagation();
        if (STATE.open) closeDrawer();
        else openDrawer();
      });
    }

    document.addEventListener("click", function (ev) {
      if (!STATE.open) return;
      if (ev.target && ev.target.isConnected === false) return;
      var drawer = document.getElementById("kpr-notify-drawer");
      var bell = document.getElementById("kpr-notify-btn");
      if (drawer && !drawer.contains(ev.target) && (!bell || !bell.contains(ev.target))) {
        closeDrawer();
      }
    });

    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && STATE.open) closeDrawer();
    });

    // Sayfa ilk yüklenişini yavaşlatmadan arka planda veriyi çek
    setTimeout(loadData, 1200);

    // AdSense / Better Ads uyumlu, tam ekran karartmayan kompakt pop-up
    if (!isBlockedPath()) {
      setTimeout(showPopup, 12000);
      var onScroll = function () {
        var docH = Math.max(document.documentElement.scrollHeight - window.innerHeight, 1);
        if (window.scrollY / docH >= 0.35) {
          window.removeEventListener("scroll", onScroll);
          showPopup();
        }
      };
      window.addEventListener("scroll", onScroll, { passive: true });
    }
  }

  window.KPRNotifyCenter = { open: openDrawer, close: closeDrawer, showPopup: showPopup, loadData: loadData };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
