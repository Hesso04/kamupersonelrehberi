/* ==========================================================================
   KAMU PERSONEL REHBERİ — PORTAL INTERACTION & LIVE DATA ENGINE (v8.0)
   ========================================================================== */
(function () {
  "use strict";

  var SUPA_URL = "https://lxffirosgbrfptnbjvdg.supabase.co";
  var SUPA_KEY = "sb_publishable_VHW7Sg89AM9NV6DqOHLTzQ_BMO4BBV9";

  function detectReferrer() {
    var r = (document.referrer || "").toLowerCase();
    var u = (navigator.userAgent || "").toLowerCase();
    if (u.indexOf("instagram") !== -1 || r.indexOf("instagram") !== -1) return "Instagram";
    if (r.indexOf("t.me") !== -1 || r.indexOf("telegram") !== -1) return "Telegram Kanalı";
    if (r.indexOf("google.") !== -1) return "Google Arama";
    if (r.indexOf("bing.") !== -1 || r.indexOf("yandex.") !== -1) return "Diğer Arama Motoru";
    if (r.indexOf("facebook.") !== -1 || r.indexOf("fb.") !== -1) return "Facebook";
    if (r.indexOf("twitter.") !== -1 || r.indexOf("x.com") !== -1) return "X (Twitter)";
    if (r && r.indexOf("kamupersonelrehberiniz.me") === -1) return r.replace(/^https?:\/\//, "").split("/")[0];
    return "Doğrudan (Direct)";
  }

  function trackEvent(eventType, jobId, jobTitle, category) {
    try {
      try {
        var rawCk = localStorage.getItem("kpr_cookie_consent_v1");
        if (rawCk) {
          var ck = JSON.parse(rawCk);
          if (ck && ck.decided && ck.analytics === false) return;
        }
      } catch (_ck) {}
      fetch(SUPA_URL + "/rest/v1/site_analytics_events", {
        method: "POST",
        headers: {
          "apikey": SUPA_KEY,
          "Authorization": "Bearer " + SUPA_KEY,
          "Content-Type": "application/json",
          "Prefer": "return=minimal"
        },
        body: JSON.stringify({
          event_type: eventType,
          job_id: jobId || null,
          job_title: jobTitle ? String(jobTitle).slice(0, 180) : null,
          category: category ? String(category).slice(0, 100) : null,
          referrer: detectReferrer(),
          user_agent: (navigator.userAgent || "").slice(0, 240)
        }),
        keepalive: true
      }).catch(function () {});
    } catch (e) {}
  }

  function scheduleSearchTrack(rawQuery, immediate) {
    if (SEARCH_LOG_TIMER) {
      clearTimeout(SEARCH_LOG_TIMER);
      SEARCH_LOG_TIMER = null;
    }
    var q = String(rawQuery || "").trim();
    var minLen = immediate ? 2 : 3;
    if (q.length < minLen) {
      if (!q) LAST_LOGGED_SEARCH = "";
      return;
    }
    var normQ = norm(q);
    if (normQ === LAST_LOGGED_SEARCH) return;
    var emit = function () {
      SEARCH_LOG_TIMER = null;
      var latest = String(SEARCH_QUERY || "").trim();
      if (latest.length < minLen) return;
      var latestNorm = norm(latest);
      if (latestNorm === LAST_LOGGED_SEARCH) return;
      LAST_LOGGED_SEARCH = latestNorm;
      trackEvent("SEARCH", null, latest.slice(0, 120), "Site İçi Arama");
    };
    if (immediate) emit();
    else SEARCH_LOG_TIMER = setTimeout(emit, 600);
  }

  var ALL_JOBS = [];
  var ARCHIVE_JOBS = [];
  var FILTERED_JOBS = [];
  var SHOWN_COUNT = 24;
  var ACTIVE_CAT = "all";
  var ACTIVE_EDU = "all";
  var ACTIVE_SORT = "newest";
  var SEARCH_QUERY = "";
  var SEARCH_LOG_TIMER = null;
  var LAST_LOGGED_SEARCH = "";

  var TR_MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];

  function esc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function cleanPlaceholder(str, fallback) {
    var s = String(str || "").trim();
    if (!s || /Belirtilmiştir/i.test(s)) return fallback || "Kılavuzda";
    return s;
  }

  function norm(str) {
    return String(str || "")
      .toLocaleLowerCase("tr-TR")
      .replace(/ğ/g, "g").replace(/ü/g, "u").replace(/ş/g, "s")
      .replace(/ı/g, "i").replace(/ö/g, "o").replace(/ç/g, "c");
  }

  function getTodayIstanbulISO() {
    try {
      var parts = new Intl.DateTimeFormat("en-CA", {
        timeZone: "Europe/Istanbul",
        year: "numeric",
        month: "2-digit",
        day: "2-digit"
      }).formatToParts(new Date());
      var map = {};
      parts.forEach(function (p) { map[p.type] = p.value; });
      if (map.year && map.month && map.day) return map.year + "-" + map.month + "-" + map.day;
    } catch (e) {}
    var d = new Date();
    var m = String(d.getMonth() + 1).padStart(2, "0");
    var day = String(d.getDate()).padStart(2, "0");
    return d.getFullYear() + "-" + m + "-" + day;
  }

  function formatIsoShortTr(iso) {
    if (!iso || String(iso).length < 10) return "";
    var parts = String(iso).slice(0, 10).split("-");
    var mIdx = parseInt(parts[1], 10) - 1;
    var day = parseInt(parts[2], 10);
    if (isNaN(day) || mIdx < 0 || mIdx > 11) return iso;
    return day + " " + TR_MONTHS[mIdx];
  }

  function normalizeJobDatesClient(job, todayIso) {
    if (!job) return job;
    var endIso = String(job.application_end_date || "").slice(0, 10);
    var startIso = String(job.application_start_date || "").slice(0, 10);
    if (endIso && /^\d{4}-\d{2}-\d{2}$/.test(endIso) && endIso < todayIso) {
      job.status = "SÜRESİ DOLDU";
      job.is_upcoming = false;
    } else if (startIso && /^\d{4}-\d{2}-\d{2}$/.test(startIso) && startIso > todayIso) {
      job.status = "YAKINDA BAŞLIYOR";
      job.is_upcoming = true;
      if (!job.start_date_str) job.start_date_str = formatIsoShortTr(startIso) + " " + startIso.slice(0, 4);
    } else {
      job.is_upcoming = false;
    }
    return job;
  }

  function setTodayDate() {
    var el = document.getElementById("header-today-date");
    if (!el) return;
    var d = new Date();
    el.textContent = d.getDate() + " " + TR_MONTHS[d.getMonth()] + " " + d.getFullYear();
  }

  function matchCategory(job, cat) {
    if (cat === "all") return true;
    var slug = String(job.category_slug || "").toLowerCase();
    var text = norm((job.title || "") + " " + (job.institution || "") + " " + (job.position || "") + " " + (job.category || "") + " " + (job.kpss_requirement || ""));
    if (cat === "kpss_sartsiz") return Boolean(job.inferred_is_kpss_free) || text.indexOf("sartsiz") !== -1 || text.indexOf("kpss'siz") !== -1 || text.indexOf("aranmaz") !== -1 || text.indexOf("iskur") !== -1;
    if (cat === "belediye") return slug === "belediye" || text.indexOf("belediye") !== -1 || text.indexOf("zabita") !== -1 || text.indexOf("itfaiye") !== -1;
    if (cat === "universite") return slug === "akademik" || text.indexOf("universite") !== -1 || text.indexOf("rektor") !== -1;
    if (cat === "bilisim") return slug === "bilisim" || text.indexOf("bilisim") !== -1 || text.indexOf("yazilim") !== -1 || text.indexOf("programci") !== -1 || text.indexOf("cozumleyici") !== -1;
    if (cat === "akademik") return slug === "akademik" || text.indexOf("ogretim") !== -1 || text.indexOf("akademik") !== -1 || text.indexOf("arastirma gorevlisi") !== -1 || text.indexOf("ogretmen") !== -1;
    if (cat === "saglik") return slug === "saglik" || text.indexOf("saglik") !== -1 || text.indexOf("hemsire") !== -1 || text.indexOf("hastane") !== -1 || text.indexOf("doktor") !== -1 || text.indexOf("tip") !== -1;
    if (cat === "guvenlik") return slug === "askeri" || text.indexOf("guvenlik") !== -1 || text.indexOf("zabita") !== -1 || text.indexOf("polis") !== -1 || text.indexOf("infaz") !== -1 || text.indexOf("bekci") !== -1;
    if (cat === "sozlesmeli") return slug === "sozlesmeli" || Boolean(job.inferred_is_4b) || text.indexOf("sozlesmeli") !== -1 || text.indexOf("4/b") !== -1;
    if (cat === "memur") return slug === "memur" || text.indexOf("memur") !== -1 || text.indexOf("uzman yardimci") !== -1 || text.indexOf("mufettis") !== -1 || text.indexOf("kontrolor") !== -1;
    return true;
  }

  function matchEdu(job, edu) {
    if (edu === "all") return true;
    var inf = Array.isArray(job.inferred_education) ? job.inferred_education.map(function (x) { return norm(x); }) : [];
    if (inf.length) {
      if (edu === "ilkokul") return inf.indexOf("ilkogretim") !== -1 || inf.indexOf("ilkokul") !== -1;
      if (edu === "lise") return inf.indexOf("ortaogretim") !== -1 || inf.indexOf("lise") !== -1;
      if (edu === "onlisans") return inf.indexOf("onlisans") !== -1;
      if (edu === "lisans") return inf.indexOf("lisans") !== -1;
    }
    var text = norm((job.education_level || "") + " " + (job.title || "") + " " + (job.position || ""));
    if (edu === "ilkokul") return text.indexOf("ilkokul") !== -1 || text.indexOf("ortaokul") !== -1 || text.indexOf("ilkogretim") !== -1 || text.indexOf("isci") !== -1 || text.indexOf("destek") !== -1;
    if (edu === "lise") return text.indexOf("lise") !== -1 || text.indexOf("ortaogretim") !== -1 || text.indexOf("teknisyen") !== -1 || text.indexOf("sofor") !== -1;
    if (edu === "onlisans") return text.indexOf("onlisans") !== -1 || text.indexOf("on lisans") !== -1 || text.indexOf("tekniker") !== -1;
    if (edu === "lisans") return text.indexOf("lisans") !== -1 || text.indexOf("muhendis") !== -1 || text.indexOf("uzman") !== -1 || text.indexOf("ogretim") !== -1 || text.indexOf("memur") !== -1;
    return true;
  }

  function pickCategoryPhoto(job) {
    if (matchCategory(job, "bilisim")) return "/assets/img/categories/bilisim.webp";
    if (matchCategory(job, "belediye")) return "/assets/img/categories/belediye.webp";
    if (matchCategory(job, "saglik")) return "/assets/img/categories/saglik.webp";
    if (matchCategory(job, "universite")) return "/assets/img/categories/universite.webp";
    if (matchCategory(job, "guvenlik")) return "/assets/img/categories/guvenlik.webp";
    if (matchCategory(job, "akademik")) return "/assets/img/categories/ogretmen.webp";
    if (matchCategory(job, "sozlesmeli")) return "/assets/img/categories/sozlesmeli.webp";
    return "/assets/img/categories/kamu-personel.webp";
  }

  function renderVisualCard(job) {
    var photo = pickCategoryPhoto(job);
    var isUpcoming = Boolean(job.is_upcoming || job.status === "YAKINDA BAŞLIYOR");
    var startShort = formatIsoShortTr(job.application_start_date) || job.start_date_str || "";
    var endShort = formatIsoShortTr(job.application_end_date) || "";
    var deadline = isUpcoming
      ? ("🕒 " + (startShort && endShort ? (startShort + " - " + endShort) : ("Başl: " + (startShort || "Yakında"))))
      : (job.application_end_date ? ("Son: " + String(job.end_date_str || job.date_interval).slice(0, 18)) : "Resmi Kılavuzda");
    var quota = job.quota_display || ((job.total_positions || 1) + " Kadro");
    var kpss = cleanPlaceholder(job.kpss_requirement, "Kılavuzda");
    var city = job.city || "Türkiye Geneli";
    var isKpssFree = norm(kpss).indexOf("sartsiz") !== -1;

    var cardBodyHtml =
        '<div class="job-visual-media">' +
          '<img src="' + photo + '" alt="' + esc(job.institution) + '" loading="lazy" decoding="async" width="480" height="270">' +
          '<div class="job-badge-row">' +
            '<span class="badge-deadline"' + (isUpcoming ? ' style="background:#b45309;color:#fff;"' : '') + '>' + esc(deadline) + '</span>' +
            '<span class="badge-days-left' + (isKpssFree ? ' urgent' : '') + '">' + (isUpcoming ? "Yakında" : (isKpssFree ? "KPSS'siz" : esc(quota))) + '</span>' +
          '</div>' +
          '<div class="job-media-inst">' + esc(job.institution) + '</div>' +
        '</div>' +
        '<div class="job-visual-body">' +
          '<h3 class="job-visual-title">' + esc(job.title) + '</h3>' +
          '<div class="job-visual-meta">' +
            '<span class="meta-chip quota">' + esc(quota) + '</span>' +
            '<span class="meta-chip">' + esc(city) + '</span>' +
            '<span class="meta-chip">' + esc(kpss) + '</span>' +
          '</div>' +
        '</div>';

    if (job.detail_url) {
      return '<a href="' + esc(job.detail_url) + '" class="job-visual-card" style="text-decoration:none;color:inherit;">' + cardBodyHtml + '</a>';
    }
    return '<article class="job-visual-card" onclick="openJobModal(' + Number(job.id) + ')" style="cursor:pointer;">' + cardBodyHtml + '</article>';
  }

  function renderTicker(jobs) {
    var track = document.getElementById("ticker-track");
    if (!track || !jobs.length) return;
    var items = jobs.slice(0, 10).map(function (j) {
      var label = '• ' + esc(j.institution) + ' — ' + esc(j.position || j.title) + ' (' + esc(j.quota_display || "Aktif") + ')';
      if (j.detail_url) {
        return '<a href="' + esc(j.detail_url) + '" class="ticker-item">' + label + '</a>';
      }
      return '<a href="#tum-ilanlar" class="ticker-item" onclick="openJobModal(' + Number(j.id) + ');return false;">' + label + '</a>';
    }).join("");
    track.innerHTML = items + items;
  }

  function updateCounters(jobs) {
    var set = function (id, val, suffix) {
      var el = document.getElementById(id);
      if (el) el.textContent = val > 0 || !suffix ? (val.toLocaleString("tr-TR") + (suffix || "")) : "Güncel yok";
    };
    var cAll = jobs.length;
    var cKpssSiz = jobs.filter(function (j) { return matchCategory(j, "kpss_sartsiz"); }).length;
    var cSoz = jobs.filter(function (j) { return matchCategory(j, "sozlesmeli"); }).length;
    var cBel = jobs.filter(function (j) { return matchCategory(j, "belediye"); }).length;
    var cAka = jobs.filter(function (j) { return matchCategory(j, "akademik"); }).length;
    var cGuv = jobs.filter(function (j) { return matchCategory(j, "guvenlik"); }).length;
    var cBil = jobs.filter(function (j) { return matchCategory(j, "bilisim"); }).length;
    var cUni = jobs.filter(function (j) { return matchCategory(j, "universite"); }).length;
    var cSag = jobs.filter(function (j) { return matchCategory(j, "saglik"); }).length;
    var cMem = jobs.filter(function (j) { return matchCategory(j, "memur"); }).length;

    set("cnt-all-jobs", cAll, " ilan");
    set("cnt-kpss-siz", cKpssSiz, " ilan");
    set("cnt-sozlesmeli", cSoz, " ilan");
    set("cnt-belediye", cBel, " ilan");
    set("cnt-akademik", cAka, " ilan");
    set("cnt-guvenlik", cGuv, " ilan");
    set("cnt-bilisim", cBil, " ilan");
    set("cnt-universite", cUni, " ilan");
    set("cnt-saglik", cSag, " ilan");

    set("pop-belediye", cBel, "");
    set("pop-sozlesmeli", cSoz, "");
    set("pop-bilisim", cBil, "");
    set("pop-universite", cUni, "");
    set("pop-kpss-siz", cKpssSiz, "");
    set("pop-memur", cMem, "");
    set("pop-akademik", cAka, "");

    set("edu-cnt-ilkokul", jobs.filter(function (j) { return matchEdu(j, "ilkokul"); }).length, " ilan");
    set("edu-cnt-lise", jobs.filter(function (j) { return matchEdu(j, "lise"); }).length, " ilan");
    set("edu-cnt-onlisans", jobs.filter(function (j) { return matchEdu(j, "onlisans"); }).length, " ilan");
    set("edu-cnt-lisans", jobs.filter(function (j) { return matchEdu(j, "lisans"); }).length, " ilan");
  }

  function renderCategoryShowcases(jobs) {
    var fill = function (elId, cat) {
      var el = document.getElementById(elId);
      if (!el) return;
      var matched = jobs.filter(function (j) { return matchCategory(j, cat); }).slice(0, 3);
      if (!matched.length) {
        el.innerHTML = '<p style="grid-column:1/-1;color:var(--text-muted);font-size:0.9rem;">Bu kategoride şu an açık ilan bulunmamaktadır.</p>';
        return;
      }
      el.innerHTML = matched.map(renderVisualCard).join("");
    };
    fill("grid-memur", "memur");
    fill("grid-belediye", "belediye");
    fill("grid-sozlesmeli", "sozlesmeli");
  }

  var CAT_LABELS = {
    all: "Tüm Kategoriler",
    kpss_sartsiz: "KPSS'siz Alımlar",
    memur: "Kadrolu Memur Alımları",
    sozlesmeli: "4/B Sözleşmeli Personel",
    belediye: "Belediye & Zabıta Alımları",
    universite: "Üniversite Personel Alımları",
    bilisim: "Bilişim Personeli Alımları",
    akademik: "Öğretmen & Akademik Kadrolar",
    saglik: "Sağlık Personeli Alımları",
    guvenlik: "Zabıta, Polis & Güvenlik"
  };

  var EDU_LABELS = {
    all: "Tüm Mezuniyetler",
    ilkokul: "İlkokul / Ortaokul",
    lise: "Lise (Ortaöğretim)",
    onlisans: "Önlisans",
    lisans: "Lisans"
  };

  function syncActiveFilterUI() {
    var bar = document.getElementById("active-filter-bar");
    var txt = document.getElementById("active-filter-text");
    var heading = document.getElementById("active-list-heading");

    var parts = [];
    if (ACTIVE_CAT !== "all") parts.push("Kategori: " + (CAT_LABELS[ACTIVE_CAT] || ACTIVE_CAT));
    if (ACTIVE_EDU !== "all") parts.push("Mezuniyet: " + (EDU_LABELS[ACTIVE_EDU] || ACTIVE_EDU));
    if (ACTIVE_SORT === "deadline_asc") parts.push("Sıralama: Son Başvurusu Yaklaşanlar");
    if (SEARCH_QUERY.trim()) parts.push('Arama: "' + SEARCH_QUERY.trim() + '"');

    if (bar && txt) {
      if (parts.length) {
        txt.textContent = "Aktif Filtre — " + parts.join(" • ");
        bar.classList.add("visible");
      } else {
        bar.classList.remove("visible");
      }
    }

    if (heading) {
      if (ACTIVE_CAT !== "all") heading.textContent = CAT_LABELS[ACTIVE_CAT] || "Filtrelenmiş İlanlar";
      else if (ACTIVE_EDU !== "all") heading.textContent = (EDU_LABELS[ACTIVE_EDU] || "") + " İlanları";
      else if (ACTIVE_SORT === "deadline_asc") heading.textContent = "Son Başvurusu Yaklaşan İlanlar";
      else heading.textContent = "Tüm Güncel Kamu İlanları";
    }

    // Üst menü aktif sekmesini senkronize et
    var navLinks = document.querySelectorAll(".header-nav-link[data-nav-key]");
    navLinks.forEach(function (link) {
      var key = link.getAttribute("data-nav-key");
      if (key === "urgent") {
        link.classList.toggle("active", ACTIVE_SORT === "deadline_asc");
      } else if (key === "kpss_sartsiz") {
        link.classList.toggle("active", ACTIVE_CAT === "kpss_sartsiz" && ACTIVE_SORT !== "deadline_asc");
      } else if (key === "all") {
        link.classList.toggle("active", ACTIVE_CAT === "all" && ACTIVE_EDU === "all" && ACTIVE_SORT !== "deadline_asc");
      }
    });

    // "Ne Mezunusunuz?" kartlarında aktif durumu senkronize et
    var eduCards = document.querySelectorAll(".edu-pill-card[data-edu]");
    eduCards.forEach(function (card) {
      card.classList.toggle("active", card.getAttribute("data-edu") === ACTIVE_EDU);
    });

    // Mobil alt menüde İlanlar / KPSS'siz aktif durumunu senkronize et
    var mobBtns = document.querySelectorAll(".mob-nav-btn[data-mob]");
    mobBtns.forEach(function (btn) {
      var key = btn.getAttribute("data-mob");
      if (key === "all") btn.classList.toggle("active", ACTIVE_CAT !== "kpss_sartsiz");
      else if (key === "kpss_sartsiz") btn.classList.toggle("active", ACTIVE_CAT === "kpss_sartsiz");
    });
  }

  function applyFilters(resetCount) {
    if (resetCount) SHOWN_COUNT = 24;
    var q = norm(SEARCH_QUERY);
    var pool = (ACTIVE_SORT === "archive") ? ARCHIVE_JOBS : ALL_JOBS;
    var todayIso = getTodayIstanbulISO();
    FILTERED_JOBS = pool.filter(function (job) {
      if (!matchCategory(job, ACTIVE_CAT)) return false;
      if (!matchEdu(job, ACTIVE_EDU)) return false;
      if (q) {
        var hay = norm((job.institution || "") + " " + (job.title || "") + " " + (job.position || "") + " " + (job.city || "") + " " + (job.kpss_requirement || ""));
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    });
    if (ACTIVE_SORT === "quota_desc") {
      FILTERED_JOBS.sort(function (a, b) {
        return (Number(b.total_positions) || 0) - (Number(a.total_positions) || 0) || ((b.sort_key || 0) - (a.sort_key || 0));
      });
    } else if (ACTIVE_SORT === "deadline_asc") {
      FILTERED_JOBS.sort(function (a, b) {
        var aUp = Boolean(a.is_upcoming || a.status === "YAKINDA BAŞLIYOR");
        var bUp = Boolean(b.is_upcoming || b.status === "YAKINDA BAŞLIYOR");
        var aEnd = String(a.application_end_date || "").slice(0, 10);
        var bEnd = String(b.application_end_date || "").slice(0, 10);
        var aOpen = !aUp && /^\d{4}-\d{2}-\d{2}$/.test(aEnd) && aEnd >= todayIso;
        var bOpen = !bUp && /^\d{4}-\d{2}-\d{2}$/.test(bEnd) && bEnd >= todayIso;
        if (aOpen !== bOpen) return aOpen ? -1 : 1;
        if (aOpen && bOpen) return aEnd.localeCompare(bEnd);
        if (aUp !== bUp) return aUp ? -1 : 1;
        if (aUp && bUp) {
          var aStart = String(a.application_start_date || "9999-12-31").slice(0, 10);
          var bStart = String(b.application_start_date || "9999-12-31").slice(0, 10);
          return aStart.localeCompare(bStart);
        }
        return (b.sort_key || 0) - (a.sort_key || 0);
      });
    } else {
      FILTERED_JOBS.sort(function (a, b) { return (b.sort_key || 0) - (a.sort_key || 0); });
    }
    syncActiveFilterUI();
    renderJobsList();
  }

  window.resetAllFilters = function () {
    ACTIVE_CAT = "all";
    ACTIVE_EDU = "all";
    ACTIVE_SORT = "newest";
    SEARCH_QUERY = "";
    if (SEARCH_LOG_TIMER) {
      clearTimeout(SEARCH_LOG_TIMER);
      SEARCH_LOG_TIMER = null;
    }
    LAST_LOGGED_SEARCH = "";
    var s1 = document.getElementById("main-search-input");
    var s2 = document.getElementById("header-search-input");
    var c1 = document.getElementById("main-cat-select");
    var e1 = document.getElementById("main-edu-select");
    var sort1 = document.getElementById("main-sort-select");
    if (s1) s1.value = "";
    if (s2) s2.value = "";
    if (c1) c1.value = "all";
    if (e1) e1.value = "all";
    if (sort1) sort1.value = "newest";
    applyFilters(true);
  };

  function renderJobsList() {
    var container = document.getElementById("main-jobs-list");
    var lbl = document.getElementById("filtered-count-label");
    var moreBtn = document.getElementById("load-more-btn");
    if (!container) return;

    if (lbl) lbl.textContent = FILTERED_JOBS.length.toLocaleString("tr-TR") + " aktif ilan listeleniyor";

    if (!FILTERED_JOBS.length) {
      container.innerHTML =
        '<div style="padding:36px 20px;text-align:center;color:var(--text-secondary);">' +
          '<p style="margin-bottom:14px;font-weight:600;">Aradığınız kriterlere uygun aktif ilan bulunamadı.</p>' +
          '<button type="button" class="btn-portal-primary" onclick="resetAllFilters()">Tüm Filtreleri Temizle</button>' +
        '</div>';
      if (moreBtn) moreBtn.style.display = "none";
      return;
    }

    var slice = FILTERED_JOBS.slice(0, SHOWN_COUNT);
    container.innerHTML = slice.map(function (job) {
      var quota = job.quota_display || ((job.total_positions || 1) + " Kadro");
      var isUpcoming = Boolean(job.is_upcoming || job.status === "YAKINDA BAŞLIYOR");
      var dates = isUpcoming
        ? ("🕒 Başlangıç: " + (formatIsoShortTr(job.application_start_date) || job.start_date_str || "Yakında"))
        : (job.date_interval || job.end_date_str || "Resmi Kılavuzda");
      var city = job.city || "Türkiye Geneli";
      var kpss = cleanPlaceholder(job.kpss_requirement, "Kılavuzda");
      var rowInner =
          '<div class="job-row-main">' +
            '<div class="job-row-inst">' + esc(job.institution) + (isUpcoming ? ' <span class="badge-upcoming-inline">Yakında Başlıyor</span>' : '') + '</div>' +
            '<div class="job-row-title">' + esc(job.title) + '</div>' +
            '<div class="job-row-tags">' +
              '<span>' + esc(city) + '</span><span>•</span>' +
              '<span>' + esc(kpss) + '</span><span>•</span>' +
              '<span>' + esc(job.source_name || "Resmi Kaynak") + '</span>' +
            '</div>' +
          '</div>' +
          '<div class="job-row-right">' +
            '<span class="job-row-quota">' + esc(quota) + '</span>' +
            '<span class="job-row-date">' + esc(dates) + '</span>' +
          '</div>';
      if (job.detail_url) {
        return '<a href="' + esc(job.detail_url) + '" class="job-row-item" style="text-decoration:none;color:inherit;">' + rowInner + '</a>';
      }
      return '<div class="job-row-item" onclick="openJobModal(' + Number(job.id) + ')">' + rowInner + '</div>';
    }).join("");

    if (moreBtn) {
      moreBtn.style.display = FILTERED_JOBS.length > SHOWN_COUNT ? "inline-flex" : "none";
    }
  }

  function renderEditorialNews(articles) {
    var grid = document.getElementById("grid-news");
    var side = document.getElementById("sidebar-news-list");
    var cnt = document.getElementById("cnt-haberler");
    if (cnt) cnt.textContent = articles.length + " haber";

    if (grid && articles.length) {
      grid.innerHTML = articles.slice(0, 6).map(function (a) {
        return (
          '<a href="/haber/' + esc(a.slug) + '/" class="job-visual-card">' +
            '<div class="job-visual-media">' +
              '<img src="' + esc(a.cover_image || "/assets/img/og-banner.png") + '" alt="' + esc(a.cover_alt || a.headline) + '" loading="lazy" decoding="async" width="600" height="338">' +
              '<div class="job-badge-row"><span class="badge-deadline">' + esc(a.publish_date_formatted || "Güncel") + '</span></div>' +
              '<div class="job-media-inst">' + esc(a.institution) + '</div>' +
            '</div>' +
            '<div class="job-visual-body">' +
              '<h3 class="job-visual-title">' + esc(a.headline) + '</h3>' +
              '<div class="job-visual-meta">' +
                '<span class="meta-chip">' + esc(a.category_label || "Resmi Duyuru") + '</span>' +
                '<span class="meta-chip quota">Haberi Oku →</span>' +
              '</div>' +
            '</div>' +
          '</a>'
        );
      }).join("");
    }

    if (side && articles.length) {
      side.innerHTML = articles.slice(0, 5).map(function (a) {
        return '<li class="popular-item"><a href="/haber/' + esc(a.slug) + '/" style="font-size:0.84rem;line-height:1.4;font-weight:600;">' + esc(a.headline) + '</a></li>';
      }).join("");
    }
  }

  function _renderJobModalObject(job) {
    if (!job) return;
    var modal = document.getElementById("job-modal");
    if (!modal) return;
    var deepLink = job.detail_url
      ? ("https://kamupersonelrehberiniz.me" + job.detail_url)
      : ("https://kamupersonelrehberiniz.me/?ilan=" + encodeURIComponent(job.id));
    document.getElementById("modal-job-inst").textContent = job.institution || "T.C. Kamu Kurumu";
    document.getElementById("modal-job-title").textContent = job.title || "";
    var expiredNotice = (job.status === "SÜRESİ DOLDU")
      ? '<div class="modal-notice-expired">Bu ilanın son başvuru tarihi geçmiş olabilir. Güncel ilanlar için ana listeye göz atabilirsiniz.</div>'
      : ((job.is_upcoming || job.status === "YAKINDA BAŞLIYOR")
          ? '<div class="modal-notice-upcoming">🕒 Başvurular henüz başlamadı — Başlangıç tarihi: ' + esc(job.start_date_str || formatIsoShortTr(job.application_start_date) || "Kılavuzda") + '.</div>'
          : '');
    document.getElementById("modal-job-body").innerHTML =
      expiredNotice +
      '<div class="modal-meta-grid">' +
        '<div class="modal-meta-card"><div class="modal-meta-lbl">Kontenjan</div><div class="modal-meta-val">' + esc(job.quota_display || (job.total_positions ? job.total_positions + " Kişi" : "Kılavuzda")) + '</div></div>' +
        '<div class="modal-meta-card"><div class="modal-meta-lbl">Başvuru Tarihleri</div><div class="modal-meta-val">' + esc(job.date_interval || job.end_date_str || "Kılavuzda") + '</div></div>' +
        '<div class="modal-meta-card"><div class="modal-meta-lbl">KPSS Şartı</div><div class="modal-meta-val">' + esc(cleanPlaceholder(job.kpss_requirement, "Kılavuzda")) + '</div></div>' +
        '<div class="modal-meta-card"><div class="modal-meta-lbl">Şehir / Öğrenim</div><div class="modal-meta-val">' + esc(job.city || "Türkiye Geneli") + ' • ' + esc(cleanPlaceholder(job.education_level, "Kılavuzda")) + '</div></div>' +
        (job.application_method ? '<div class="modal-meta-card"><div class="modal-meta-lbl">Başvuru Şekli</div><div class="modal-meta-val">' + esc(job.application_method) + '</div></div>' : '') +
        (job.exam_date_str ? '<div class="modal-meta-card"><div class="modal-meta-lbl">Sınav Tarihi</div><div class="modal-meta-val">' + esc(job.exam_date_str) + '</div></div>' : '') +
      '</div>' +
      '<p style="font-size:0.9rem;color:var(--text-secondary);line-height:1.65;">Bu ilan <strong>' + esc(job.source_name || "Resmi Kaynak") + '</strong> üzerinden teyit edilmiştir. Özel başvuru şartları, nitelik kodları ve istenen belgeler için aşağıdaki resmi kılavuz bağlantısını açınız.</p>' +
      '<div class="share-btn-row">' +
        '<a class="share-chip-btn" href="https://wa.me/?text=' + encodeURIComponent((job.institution || "") + " — " + (job.title || "") + " " + deepLink) + '" target="_blank" rel="noopener noreferrer">WhatsApp\'ta Paylaş</a>' +
        '<button type="button" class="share-chip-btn" id="copy-job-link-btn" onclick="copyJobSummary(' + Number(job.id) + ')">İlan Linkini Kopyala</button>' +
      '</div>';

    var btns = "";
    if (job.detail_url) {
      btns += '<a href="' + esc(job.detail_url) + '" class="btn-portal-primary" style="background:var(--brand-navy);">Detaylı Kadro &amp; Analiz Sayfasını Aç →</a>';
    }
    if (job.pdf_url) {
      var href = job.pdf_url.indexOf("http") === 0 ? job.pdf_url : "/" + job.pdf_url.replace(/^\/+/, "");
      btns += '<a href="' + esc(href) + '" target="_blank" rel="noopener noreferrer" onclick="window._kprTrack(\'PDF_DOWNLOAD\',' + Number(job.id) + ')" class="btn-portal-primary">Resmi PDF Kılavuzunu Aç ↗</a>';
    }
    if (job.source_url) {
      btns += '<a href="' + esc(job.source_url) + '" target="_blank" rel="noopener noreferrer nofollow" onclick="window._kprTrack(\'APPLY_CLICK\',' + Number(job.id) + ')" class="btn-portal-primary" style="background:var(--brand-blue);">Resmi İlan Kaynağı ↗</a>';
    }
    btns += '<button type="button" onclick="closeJobModal()" class="btn-portal-ghost">Kapat</button>';
    document.getElementById("modal-job-foot").innerHTML = btns;
    modal.classList.add("open");
    document.body.style.overflow = "hidden";
    try {
      var u = new URL(window.location.href);
      u.searchParams.set("ilan", String(job.id));
      window.history.replaceState({}, "", u.toString());
    } catch (e) {}
    trackEvent("JOB_VIEW", Number(job.id), job.title || job.position, job.category || job.institution);
  }

  window.openJobModal = function (jobId) {
    var numId = Number(jobId);
    if (!numId || isNaN(numId)) return;
    var job = ALL_JOBS.find(function (j) { return Number(j.id) === numId; })
      || ARCHIVE_JOBS.find(function (j) { return Number(j.id) === numId; });
    if (job) {
      _renderJobModalObject(job);
      return;
    }
    // Henüz statik jobs.json önbelleğine düşmemiş yeni ilanlar için güvenli SECURITY DEFINER RPC yedeği
    fetch(SUPA_URL + "/rest/v1/rpc/rpc_public_get_job", {
      method: "POST",
      headers: {
        apikey: SUPA_KEY,
        Authorization: "Bearer " + SUPA_KEY,
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ p_id: numId })
    })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (r0) {
        if (r0 && r0.id) {
          var todayIso = getTodayIstanbulISO();
          var liveJob = normalizeJobDatesClient({
            id: r0.id,
            title: r0.title,
            institution: r0.institution,
            category: r0.category || "Kamu Personel Alımı",
            city: r0.city || "Türkiye Geneli",
            position: r0.position,
            total_positions: r0.total_positions,
            quota_display: r0.total_positions ? (r0.total_positions + " Kişi") : "Resmi Kılavuzda",
            kpss_requirement: r0.kpss_requirement || "Resmi Kılavuzda",
            education_level: r0.education_level || "Resmi Kılavuzda",
            application_start_date: r0.application_start_date ? String(r0.application_start_date).slice(0, 10) : "",
            application_end_date: r0.application_end_date ? String(r0.application_end_date).slice(0, 10) : "",
            end_date_str: r0.application_end_date ? String(r0.application_end_date).slice(0, 10) : "Resmi Kılavuzda",
            source_name: r0.source_name || "Resmi Kaynak",
            source_url: r0.source_url,
            pdf_url: null,
            status: "BAŞVURUYA AÇIK"
          }, todayIso);
          ARCHIVE_JOBS.unshift(liveJob);
          _renderJobModalObject(liveJob);
        }
      })
      .catch(function () {});
  };

  window._kprTrack = function (evType, jobId) {
    var job = ALL_JOBS.find(function (j) { return Number(j.id) === Number(jobId); })
      || ARCHIVE_JOBS.find(function (j) { return Number(j.id) === Number(jobId); });
    trackEvent(evType, jobId, job ? (job.title || job.position) : null, job ? (job.category || job.institution) : null);
  };

  window.copyJobSummary = function (jobId) {
    var job = ALL_JOBS.find(function (j) { return Number(j.id) === Number(jobId); })
      || ARCHIVE_JOBS.find(function (j) { return Number(j.id) === Number(jobId); });
    if (!job || !navigator.clipboard) return;
    var deepLink = job.detail_url
      ? ("https://kamupersonelrehberiniz.me" + job.detail_url)
      : ("https://kamupersonelrehberiniz.me/?ilan=" + encodeURIComponent(job.id));
    var text = (job.institution || "") + " — " + (job.title || "") + " (" + (job.quota_display || "") + ") | " + deepLink;
    navigator.clipboard.writeText(text).then(function () {
      var btn = document.getElementById("copy-job-link-btn");
      if (btn) { btn.textContent = "Kopyalandı ✓"; setTimeout(function () { btn.textContent = "İlan Linkini Kopyala"; }, 1800); }
    }).catch(function () {});
  };

  window.closeJobModal = function () {
    var modal = document.getElementById("job-modal");
    if (modal) modal.classList.remove("open");
    document.body.style.overflow = "";
    try {
      var u = new URL(window.location.href);
      if (u.searchParams.has("ilan") || u.searchParams.has("job")) {
        u.searchParams.delete("ilan");
        u.searchParams.delete("job");
        window.history.replaceState({}, "", u.toString());
      }
    } catch (e) {}
  };

  window.portalFilter = function (cat) {
    ACTIVE_CAT = cat;
    ACTIVE_EDU = "all";
    if (ACTIVE_SORT === "deadline_asc") {
      ACTIVE_SORT = "newest";
      var sortSel = document.getElementById("main-sort-select");
      if (sortSel) sortSel.value = "newest";
    }
    var sel = document.getElementById("main-cat-select");
    if (sel) sel.value = cat;
    var eduSel = document.getElementById("main-edu-select");
    if (eduSel) eduSel.value = "all";
    applyFilters(true);
    var target = document.getElementById("tum-ilanlar");
    if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  window.portalFilterUrgent = function () {
    ACTIVE_CAT = "all";
    ACTIVE_EDU = "all";
    ACTIVE_SORT = "deadline_asc";
    var sel = document.getElementById("main-cat-select");
    if (sel) sel.value = "all";
    var eduSel = document.getElementById("main-edu-select");
    if (eduSel) eduSel.value = "all";
    var sortSel = document.getElementById("main-sort-select");
    if (sortSel) sortSel.value = "deadline_asc";
    applyFilters(true);
    var target = document.getElementById("tum-ilanlar");
    if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  window.portalFilterEdu = function (edu) {
    ACTIVE_EDU = edu;
    ACTIVE_CAT = "all";
    if (ACTIVE_SORT === "deadline_asc") {
      ACTIVE_SORT = "newest";
      var sortSel = document.getElementById("main-sort-select");
      if (sortSel) sortSel.value = "newest";
    }
    var eduSel = document.getElementById("main-edu-select");
    if (eduSel) eduSel.value = edu;
    var catSel = document.getElementById("main-cat-select");
    if (catSel) catSel.value = "all";
    applyFilters(true);
    var target = document.getElementById("tum-ilanlar");
    if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  function updateThemeIcon() {
    var themeBtn = document.getElementById("theme-toggle-btn");
    if (!themeBtn) return;
    var isDark = document.documentElement.classList.contains("dark");
    themeBtn.innerHTML = isDark
      ? '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>'
      : '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z"/></svg>';
    themeBtn.title = isDark ? "Açık Temaya Geç" : "Koyu Temaya Geç";
    themeBtn.setAttribute("aria-label", themeBtn.title);
  }

  function initEvents() {
    updateThemeIcon();
    var themeBtn = document.getElementById("theme-toggle-btn");
    if (themeBtn) {
      themeBtn.addEventListener("click", function () {
        var isDark = document.documentElement.classList.toggle("dark");
        try { localStorage.setItem("kpr_theme", isDark ? "dark" : "light"); } catch (e) {}
        updateThemeIcon();
      });
    }

    var searchIn = document.getElementById("main-search-input");
    if (searchIn) {
      searchIn.addEventListener("input", function (e) {
        SEARCH_QUERY = e.target.value;
        applyFilters(true);
        scheduleSearchTrack(SEARCH_QUERY, false);
      });
      searchIn.addEventListener("keydown", function (e) {
        if (e.key === "Enter") {
          scheduleSearchTrack(searchIn.value, true);
        }
      });
    }

    var headerForm = document.getElementById("header-search-form");
    var headerInput = document.getElementById("header-search-input");
    if (headerForm && headerInput) {
      headerForm.addEventListener("submit", function (e) {
        e.preventDefault();
        SEARCH_QUERY = headerInput.value;
        if (searchIn) searchIn.value = SEARCH_QUERY;
        applyFilters(true);
        scheduleSearchTrack(SEARCH_QUERY, true);
        var t = document.getElementById("tum-ilanlar");
        if (t) t.scrollIntoView({ behavior: "smooth" });
      });
    }

    var catSel = document.getElementById("main-cat-select");
    if (catSel) {
      catSel.addEventListener("change", function (e) {
        ACTIVE_CAT = e.target.value;
        applyFilters(true);
      });
    }

    var eduSel = document.getElementById("main-edu-select");
    if (eduSel) {
      eduSel.addEventListener("change", function (e) {
        ACTIVE_EDU = e.target.value;
        applyFilters(true);
      });
    }

    var sortSel = document.getElementById("main-sort-select");
    if (sortSel) {
      sortSel.addEventListener("change", function (e) {
        ACTIVE_SORT = e.target.value;
        applyFilters(false);
      });
    }

    var moreBtn = document.getElementById("load-more-btn");
    if (moreBtn) {
      moreBtn.addEventListener("click", function () {
        SHOWN_COUNT += 30;
        renderJobsList();
      });
    }

    var modal = document.getElementById("job-modal");
    if (modal) {
      modal.addEventListener("click", function (e) {
        if (e.target === modal) closeJobModal();
      });
    }

    // ESC ile modal kapatma
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") closeJobModal();
    });

    // Klavye erişilebilirliği (role="button" kartlar için Enter / Space)
    document.querySelectorAll('[role="button"][tabindex="0"]').forEach(function (el) {
      el.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          el.click();
        }
      });
    });

    // Mobil arama butonu -> arama alanına kaydır ve odakla
    var mobSearch = document.getElementById("mobile-search-btn");
    if (mobSearch && searchIn) {
      mobSearch.addEventListener("click", function () {
        var target = document.getElementById("tum-ilanlar");
        if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
        setTimeout(function () { searchIn.focus(); }, 350);
      });
    }

    // Yukarı çık butonu
    var topBtn = document.getElementById("back-to-top-btn");
    if (topBtn) {
      window.addEventListener("scroll", function () {
        topBtn.classList.toggle("visible", window.scrollY > 420);
      }, { passive: true });
      topBtn.addEventListener("click", function () {
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
    }
  }

  function boot() {
    setTodayDate();
    initEvents();
    trackEvent("PAGEVIEW", null, document.title, "Ana Sayfa");

    fetch("/data/jobs.json")
      .then(function (r) { return r.json(); })
      .then(function (data) {
        var todayIso = getTodayIstanbulISO();
        ARCHIVE_JOBS = (data.jobs || [])
          .filter(function (j) { return !j.is_cancellation && !j.is_non_recruitment; })
          .map(function (j) { return normalizeJobDatesClient(j, todayIso); });
        ARCHIVE_JOBS.sort(function (a, b) { return (b.sort_key || 0) - (a.sort_key || 0); });
        ALL_JOBS = ARCHIVE_JOBS.filter(function (j) { return j.status !== "SÜRESİ DOLDU" && j.status !== "İPTAL / DÜZELTME"; });
        if (!ALL_JOBS.length) ALL_JOBS = ARCHIVE_JOBS;
        var trustEl = document.getElementById("trust-meta-updated");
        if (trustEl) {
          var openQuota = ALL_JOBS.reduce(function (acc, j) { return acc + (Number(j.total_positions) || 0); }, 0);
          var rawQuota = openQuota || (data.meta && (data.meta.total_quotas || data.meta.total_quota)) || 0;
          var qTot = rawQuota ? Number(rawQuota).toLocaleString("tr-TR") + "+ Kontenjan" : "";
          trustEl.textContent = ALL_JOBS.length.toLocaleString("tr-TR") + " Başvuruya Açık İlan" + (qTot ? " • " + qTot : "");
        }
        renderTicker(ALL_JOBS);
        updateCounters(ALL_JOBS);
        renderCategoryShowcases(ALL_JOBS);
        // URL arama & filtre parametrelerini uygula (?q=..., ?cat=..., ?edu=...)
        var didUrlFilter = false;
        try {
          var sp = new URLSearchParams(window.location.search);
          var qParam = (sp.get("q") || sp.get("search") || "").trim();
          var catParam = (sp.get("cat") || "").trim();
          var eduParam = (sp.get("edu") || "").trim();
          if (catParam && Object.prototype.hasOwnProperty.call(CAT_LABELS, catParam)) {
            ACTIVE_CAT = catParam;
            var catEl = document.getElementById("main-cat-select");
            if (catEl) catEl.value = catParam;
            didUrlFilter = true;
          }
          if (eduParam && Object.prototype.hasOwnProperty.call(EDU_LABELS, eduParam)) {
            ACTIVE_EDU = eduParam;
            var eduEl = document.getElementById("main-edu-select");
            if (eduEl) eduEl.value = eduParam;
            didUrlFilter = true;
          }
          if (qParam) {
            SEARCH_QUERY = qParam;
            var sMain = document.getElementById("main-search-input");
            var sHdr = document.getElementById("header-search-input");
            if (sMain) sMain.value = qParam;
            if (sHdr) sHdr.value = qParam;
            didUrlFilter = true;
            if (qParam.length >= 2) {
              LAST_LOGGED_SEARCH = norm(qParam);
              trackEvent("SEARCH", null, qParam.slice(0, 120), "Google/URL Arama");
            }
          }
        } catch (e) {}

        applyFilters(true);
        if (didUrlFilter) {
          var listTarget = document.getElementById("tum-ilanlar");
          if (listTarget) listTarget.scrollIntoView({ behavior: "smooth", block: "start" });
        }

        // Deep-link kontrolü (?ilan=1751, ?job=1751 veya #ilan-1751)
        try {
          var spDeep = new URLSearchParams(window.location.search);
          var deepId = spDeep.get("ilan") || spDeep.get("job") || "";
          if (!deepId && window.location.hash) {
            var hm = window.location.hash.match(/^#(?:ilan|job)-(\d+)$/i);
            if (hm) deepId = hm[1];
          }
          if (deepId && /^\d+$/.test(String(deepId).trim())) {
            window.openJobModal(Number(deepId));
          }
        } catch (e) {}
      })
      .catch(function () {
        var c = document.getElementById("main-jobs-list");
        if (c) c.innerHTML = '<div style="padding:24px;text-align:center;">İlan verisi yüklenirken geçici bir hata oluştu. Lütfen sayfayı yenileyin.</div>';
      });

    fetch("/data/editorial_news.json")
      .then(function (r) { return r.json(); })
      .then(function (data) {
        renderEditorialNews(data.articles || []);
      })
      .catch(function () {});

    // Atama Robotu Özellik Bayrağı Kontrolü (Patron Panelinden Aktif Edildiğinde Göster)
    var applyRobotFlag = function (enabled) {
      document.querySelectorAll('[data-career-robot-entry="1"]').forEach(function (el) {
        el.style.display = enabled ? "" : "none";
      });
      document.querySelectorAll('[data-career-robot-fallback="1"]').forEach(function (el) {
        el.style.display = enabled ? "none" : "";
      });
    };
    fetch(SUPA_URL + "/rest/v1/rpc/rpc_public_get_career_robot_flag", {
      method: "POST",
      headers: {
        apikey: SUPA_KEY,
        Authorization: "Bearer " + SUPA_KEY,
        "Content-Type": "application/json"
      },
      body: "{}",
      cache: "no-store"
    })
      .then(function (r) {
        if (r.ok) return r.json();
        return fetch(SUPA_URL + "/rest/v1/site_feature_flags?key=eq.career_robot&select=value", {
          headers: { apikey: SUPA_KEY, Authorization: "Bearer " + SUPA_KEY },
          cache: "no-store"
        }).then(function (fr) { return fr.ok ? fr.json() : []; });
      })
      .then(function (data) {
        var enabled = false;
        if (Array.isArray(data)) {
          enabled = Boolean(data.length && data[0].value && data[0].value.enabled);
        } else if (data && typeof data === "object") {
          enabled = Boolean(data.enabled);
        }
        applyRobotFlag(enabled);
      })
      .catch(function () {});
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
