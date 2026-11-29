/* ==========================================================================
   KAMU PERSONEL REHBERİ — PATRON PANELİ SOSYAL MEDYA STÜDYOSU v3.6
   Kill Switch (Acil Durdurma) • Çok Kanallı (IG + FB + TG) • Manuel Tarama
   5 KPI Şeridi • Tarihe Göre Sıralı Veri Gezgini • Kaynak Sağlığı (İlan+Haber)
   Görselsiz Kurumsal Mod (Falso Riski Sıfır) • 1080x1350 Live + Canvas Senkron
   ========================================================================== */
(function (root) {
  "use strict";

  const GH_REPO = "Hesso04/kamupersonelrehberi";
  const TR_MONTHS = {
    ocak: 0, subat: 1, "şubat": 1, mart: 2, nisan: 3, mayis: 4, "mayıs": 4,
    haziran: 5, temmuz: 6, agustos: 7, "ağustos": 7, eylul: 8, "eylül": 8,
    ekim: 9, kasim: 10, "kasım": 10, aralik: 11, "aralık": 11
  };

  const SS = {
    initialized: false,
    logos: [],
    stockManifest: null,
    stockList: [],
    jobs: [],
    news: [],
    rawNews: [],
    scraperHealth: null,
    newsScraperHealth: null,
    queue: [],
    queueFilter: "all",
    explorerTab: "jobs",
    explorerLimit: 25,
    ghPollTimer: null,
    config: {
      enabled: false,
      emergency_stopped: false,
      pause_reason: "",
      mode: "hybrid_30m",
      approval_wait_minutes: 30,
      peak_hours_tsi: ["10:00", "15:00", "20:00"],
      instagram_publish: true,
      instagram_first_comment: true,
      instagram_dm_cta: false,
      facebook_publish: false,
      threads_publish: false,
      telegram_channel_publish: true,
      telegram_preview: true,
      channel: "multi_channel"
    },
    form: {
      source_type: "job",
      source_id: "",
      template_type: "kurumsal_ilan",
      institution_slug: "tc_genel",
      top_badge: "YENİ İLAN GELDİ",
      top_right_tag: "KAMU PERSONEL REHBERİ",
      institution_chip: "T.C. Resmi Kamu Kurumu",
      headline: "T.C. RESMİ KAMU İLANI",
      subheadline: "GÜNCEL PERSONEL ALIMI BAŞLADI",
      cta_text: "BAŞVURU LİNKİ HİKAYEMİZDE",
      photo_url: "",
      rows: [
        { label: "Kontenjan", value: "Resmi Kılavuzda" },
        { label: "KPSS Şartı", value: "Resmi Kılavuzda" },
        { label: "Son Başvuru", value: "Resmi Kılavuzda" },
        { label: "Öğrenim Düzeyi", value: "Lisans / Ön Lisans / Lise" },
        { label: "Görev Yeri", value: "Türkiye Geneli" }
      ],
      caption: ""
    }
  };

  function trUpper(s) {
    return String(s || "").toLocaleUpperCase("tr-TR");
  }

  function trLower(s) {
    return String(s || "").toLocaleLowerCase("tr-TR");
  }

  function escHtml(s) {
    return String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function safeUrl(u) {
    const s = String(u || "").trim();
    if (!s) return "";
    if (/^https?:\/\//i.test(s) || /^\/[^/]/.test(s)) return s;
    return "";
  }

  function toast(msg) {
    if (typeof root.toast === "function") root.toast(msg);
  }

  /* =====================================================================
     TARİH AYRIŞTIRMA & SIRALAMA YARDIMCILARI
     ===================================================================== */
  function _parseDateMs(val) {
    if (val === null || val === undefined || val === "") return 0;
    if (typeof val === "number" && Number.isFinite(val)) {
      if (val > 1e12) return val;
      if (val > 1e9) return val * 1000;
      const str8 = String(Math.trunc(val));
      if (/^\d{8}$/.test(str8)) {
        const y = Number(str8.slice(0, 4));
        const m = Number(str8.slice(4, 6)) - 1;
        const d = Number(str8.slice(6, 8));
        return Date.UTC(y, m, d);
      }
      return 0;
    }
    const raw = String(val).trim();
    if (!raw) return 0;
    if (/^\d{8}$/.test(raw)) {
      return Date.UTC(Number(raw.slice(0, 4)), Number(raw.slice(4, 6)) - 1, Number(raw.slice(6, 8)));
    }
    const dmY = raw.match(/^(\d{1,2})\.(\d{1,2})\.(\d{4})/);
    if (dmY) {
      return Date.UTC(Number(dmY[3]), Number(dmY[2]) - 1, Number(dmY[1]));
    }
    const trTxt = trLower(raw).match(/^(\d{1,2})\s+([a-zçğıöşü]+)(?:\s+(\d{4}))?/i);
    if (trTxt && Object.prototype.hasOwnProperty.call(TR_MONTHS, trTxt[2])) {
      const yr = trTxt[3] ? Number(trTxt[3]) : new Date().getFullYear();
      return Date.UTC(yr, TR_MONTHS[trTxt[2]], Number(trTxt[1]));
    }
    const iso = Date.parse(raw);
    return Number.isFinite(iso) ? iso : 0;
  }

  function _getItemSortTs(item, type) {
    if (!item) return 0;
    const candidates = type === "job"
      ? [item.sort_timestamp, item.created_at, item.created_date_str, item.publish_date, item.sort_key, item.pub_date_group]
      : [item.sort_timestamp, item.publish_date, item.created_at, item.publish_date_formatted];
    for (const c of candidates) {
      const ms = _parseDateMs(c);
      if (ms > 0) return ms;
    }
    return 0;
  }

  function _getDeadlineTs(item) {
    if (!item) return Infinity;
    const candidates = [item.application_end_date, item.end_date_str];
    for (const c of candidates) {
      const ms = _parseDateMs(c);
      if (ms > 0) return ms;
    }
    return Infinity;
  }

  function _compareNewestFirst(a, b, type) {
    const tsDiff = _getItemSortTs(b, type) - _getItemSortTs(a, type);
    if (tsDiff !== 0) return tsDiff;
    return (Number(b?.id) || 0) - (Number(a?.id) || 0);
  }

  function _shortDateTag(item, type) {
    const ms = _getItemSortTs(item, type);
    if (ms > 0) {
      const d = new Date(ms);
      const dd = String(d.getUTCDate()).padStart(2, "0");
      const mm = String(d.getUTCMonth() + 1).padStart(2, "0");
      return `${dd}.${mm}`;
    }
    return "Güncel";
  }

  function _formatDateDisplay(item, type) {
    if (type === "job") {
      if (item.created_date_str) return String(item.created_date_str);
      if (item.created_at) {
        const ms = _parseDateMs(item.created_at);
        if (ms > 0) return new Date(ms).toLocaleDateString("tr-TR", { day: "2-digit", month: "short", year: "numeric" });
      }
      if (item.pub_date_group) return String(item.pub_date_group);
      const ms = _getItemSortTs(item, "job");
      if (ms > 0) return new Date(ms).toLocaleDateString("tr-TR", { day: "2-digit", month: "short", year: "numeric" });
      return "Güncel";
    }
    if (item.publish_date_formatted) return String(item.publish_date_formatted);
    const ms = _getItemSortTs(item, type);
    if (ms > 0) return new Date(ms).toLocaleDateString("tr-TR", { day: "2-digit", month: "short", year: "numeric" });
    return "Güncel";
  }

  /* =====================================================================
     FIREBASE & VERİ YÜKLEME
     ===================================================================== */
  function updateSocialAuthBar() {
    const bar = document.getElementById("ss-fb-auth-bar");
    const txt = document.getElementById("ss-fb-auth-text");
    const btn = document.getElementById("ss-fb-auth-btn");
    const user = root.KPRFirebase && root.KPRFirebase.getCurrentUser();
    if (!bar) return;
    if (user) {
      bar.style.borderColor = "rgba(34,197,94,0.3)";
      if (txt) txt.textContent = `Firebase Yönetici Bağlı: ${user.email} ✓`;
      if (btn) btn.style.display = "none";
    } else {
      bar.style.borderColor = "rgba(234,179,8,0.35)";
      if (txt) txt.textContent = "Otopilot kontrolü, Acil Durdurma, Kuyruk ve Anahtar Kasası için Yönetici Google oturumunuzu bağlayın.";
      if (btn) btn.style.display = "inline-flex";
    }
  }

  async function _fetchHealthJsonFiles() {
    const ts = Date.now();
    const [shR, nshR] = await Promise.all([
      fetch("/data/scraper_health.json?t=" + ts).catch(() => null),
      fetch("/data/news_scraper_health.json?t=" + ts).catch(() => null)
    ]);
    if (shR && shR.ok) {
      try { SS.scraperHealth = await shR.json(); } catch (_) {}
    }
    if (nshR && nshR.ok) {
      try { SS.newsScraperHealth = await nshR.json(); } catch (_) {}
    }
  }

  function _bindExplorerEvents() {
    const tbody = document.getElementById("ss-exp-tbody");
    if (!tbody || tbody.dataset.bound === "1") return;
    tbody.dataset.bound = "1";
    tbody.addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-exp-action]");
      if (!btn) return;
      const act = btn.getAttribute("data-exp-action");
      const typ = btn.getAttribute("data-exp-type");
      const id = btn.getAttribute("data-exp-id");
      if (act === "open") openInStudio(typ, id);
      else if (act === "enqueue") quickEnqueueFromExplorer(typ, id);
    });
  }

  async function init() {
    updateSocialAuthBar();
    _bindExplorerEvents();
    if (SS.initialized) {
      await loadQueue();
      await fetchStudioRuns();
      return;
    }
    try {
      const ts = Date.now();
      const [logoR, stockR, jobR, newsR, rawNewsR, shR, nshR] = await Promise.all([
        fetch("/data/institution_logos.json?t=" + ts).catch(() => null),
        fetch("/data/stock_library_manifest.json?t=" + ts).catch(() => null),
        fetch("/data/jobs.json?t=" + ts).catch(() => null),
        fetch("/data/editorial_news.json?t=" + ts).catch(() => null),
        fetch("/data/news.json?t=" + ts).catch(() => null),
        fetch("/data/scraper_health.json?t=" + ts).catch(() => null),
        fetch("/data/news_scraper_health.json?t=" + ts).catch(() => null)
      ]);
      if (logoR && logoR.ok) {
        const ld = await logoR.json();
        SS.logos = ld.institutions || [];
      }
      if (stockR && stockR.ok) {
        SS.stockManifest = await stockR.json();
        const flat = [];
        Object.entries(SS.stockManifest.themes || {}).forEach(([tKey, tVal]) => {
          (tVal.images || []).forEach((img) => {
            flat.push({ theme: tKey, themeLabel: tVal.label || tKey, url: img.url, label: img.label || img.file });
          });
        });
        SS.stockList = flat;
      }
      if (jobR && jobR.ok) {
        const jd = await jobR.json();
        SS.jobs = (jd.jobs || [])
          .filter((j) => !j.is_cancellation && j.status !== "SÜRESİ DOLDU")
          .sort((a, b) => _compareNewestFirst(a, b, "job"));
      }
      if (newsR && newsR.ok) {
        const nd = await newsR.json();
        SS.news = (nd.articles || [])
          .slice()
          .sort((a, b) => _compareNewestFirst(a, b, "editorial"));
      }
      if (rawNewsR && rawNewsR.ok) {
        const rnd = await rawNewsR.json();
        SS.rawNews = (rnd.news || [])
          .slice()
          .sort((a, b) => _compareNewestFirst(a, b, "raw_news"));
      }
      if (shR && shR.ok) {
        try { SS.scraperHealth = await shR.json(); } catch (_) {}
      }
      if (nshR && nshR.ok) {
        try { SS.newsScraperHealth = await nshR.json(); } catch (_) {}
      }

      SS.initialized = true;
      populateSelectors();
      if (SS.jobs.length) {
        applyJobToStudio(SS.jobs[0]);
        const candSel = document.getElementById("ss-candidate-sel");
        if (candSel) candSel.value = "job:" + SS.jobs[0].id;
      } else {
        syncFormToInputs();
        renderLivePreview();
      }
      renderLogosShowcase();
      renderKpiStrip();
      populateExplorerSourceFilter();
      renderExplorer();
      renderHealthTables();
      await loadQueue();
      await fetchStudioRuns();
    } catch (e) {
      console.error("SocialStudio init error:", e);
    }
  }

  function resolveBrandClient(institution, title) {
    const hay = trLower((institution || "") + " " + (title || ""));
    for (const item of SS.logos) {
      if (item.slug === "tc_genel") continue;
      if ((item.keywords || []).some((kw) => hay.includes(trLower(kw)))) {
        return item;
      }
    }
    return SS.logos.find((x) => x.slug === "tc_genel") || SS.logos[0] || null;
  }

  function pickStockByTheme(theme) {
    if (!theme) return "";
    const found = SS.stockList.find((x) => x.theme === theme);
    return found && found.url ? found.url : "";
  }

  function populateSelectors() {
    const candSel = document.getElementById("ss-candidate-sel");
    if (candSel) {
      let opts = '<option value="">— Canlı İlan veya Haber Seçin —</option>';
      const seenJobs = new Set();
      SS.jobs.forEach((j) => {
        const key = String(j.id);
        if (!key || seenJobs.has(key) || seenJobs.size >= 80) return;
        seenJobs.add(key);
        const tag = _shortDateTag(j, "job");
        const q = Number(j.total_positions) || 0;
        const qTxt = q > 0 ? ` (${q.toLocaleString("tr-TR")} Kişi)` : "";
        opts += `<option value="job:${escHtml(key)}">[${escHtml(tag)}] ${escHtml(trUpper(j.institution || "").slice(0, 42))}${escHtml(qTxt)}</option>`;
      });
      const seenNews = new Set();
      SS.news.forEach((n) => {
        const key = String(n.slug || n.id);
        if (!key || seenNews.has(key) || seenNews.size >= 30) return;
        seenNews.add(key);
        const tag = _shortDateTag(n, "editorial");
        opts += `<option value="news:${escHtml(key)}">[${escHtml(tag)}] [HABER] ${escHtml((n.headline || "").slice(0, 46))}</option>`;
      });
      candSel.innerHTML = opts;
    }

    const logoSel = document.getElementById("ss-logo-sel");
    if (logoSel) {
      logoSel.innerHTML = SS.logos
        .map((l) => `<option value="${escHtml(l.slug)}">${escHtml(l.abbr)} — ${escHtml(l.short_name)}</option>`)
        .join("");
    }

    const stockSel = document.getElementById("ss-photo-sel");
    if (stockSel) {
      stockSel.innerHTML =
        '<option value="">✨ Görselsiz Kurumsal Şablon (Önerilen — Falso Riski Sıfır)</option>' +
        SS.stockList
          .map((s) => `<option value="${escHtml(s.url)}">${escHtml(s.themeLabel)} — ${escHtml(s.label)}</option>`)
          .join("");
    }
  }

  /* =====================================================================
     STÜDYO VERİ HAZIRLAMA (TEK KAYNAK YARDIMCILARI)
     ===================================================================== */
  function _buildStudioDataFromJob(j) {
    const brand = resolveBrandClient(j.institution, j.title);
    const pos = String(j.position || j.title || "");
    const parts = pos.split(/[,/;]+|\bve\b/i).map((x) => x.trim()).filter((x) => x.length >= 3);
    const isMulti = parts.length >= 3;
    const quota = Number(j.total_positions) || 0;
    const quotaFmt = quota > 0 ? quota.toLocaleString("tr-TR") : "";
    const quotaStr = j.quota_display || (quota > 0 ? `${quotaFmt} Personel Alımı` : "Sözleşmeli / Kadrolu Alım");

    const kpss = j.kpss_requirement || (j.inferred_is_kpss_free ? "KPSS Şartsız" : (j.inferred_min_kpss ? `En Az ${j.inferred_min_kpss} Puan` : "KPSS / Kılavuz"));
    const edu = j.education_level || "Resmi Kılavuzda";
    const dl = j.end_date_str || "Resmi Kılavuzda";
    const city = j.city || "Türkiye Geneli";

    const rows = isMulti
      ? parts.slice(0, 5).map((p, idx) => ({
          label: p.slice(0, 34),
          value: idx === 0 && quota > 0 ? `${quotaFmt} Toplam` : "Kadrolu / 4B"
        }))
      : [
          { label: "Kontenjan", value: quota > 0 ? `${quotaFmt} Kişi (${quotaStr})`.slice(0, 38) : pos.slice(0, 38) },
          { label: "KPSS Şartı", value: String(kpss).slice(0, 40) },
          { label: "Son Başvuru", value: String(dl).slice(0, 32) },
          { label: "Öğrenim Düzeyi", value: String(edu).slice(0, 38) },
          { label: "Görev Yeri", value: String(city).slice(0, 34) }
        ];

    const link = j.id ? `https://kamupersonelrehberiniz.me/?ilan=${j.id}` : "https://kamupersonelrehberiniz.me/";
    const dmLine = SS.config.instagram_dm_cta
      ? `💬 Yoruma KILAVUZ yazarak da ilana hızlıca ulaşabilirsiniz.\n`
      : ``;
    const caption =
      `📢 ${j.institution} — ${quotaStr}\n\n` +
      `📌 Kadro / Pozisyon: ${pos.slice(0, 110)}\n` +
      `🎓 Öğrenim: ${edu}\n` +
      `📊 KPSS Şartı: ${kpss}\n` +
      `📍 Şehir: ${city}\n` +
      `🗓 Son Başvuru: ${dl}\n\n` +
      `👉 Resmi kılavuz ve başvuru bağlantısı: ${link}\n` +
      `${dmLine}\n` +
      `#KamuPersoneli #MemurAlımı #KPSS #Yeniİlan #İşİlanları #${(brand?.abbr || "KAMU").replace(/\W+/g, "")}`;

    return {
      source_type: "job",
      source_id: String(j.id || ""),
      template_type: isMulti ? "coklu_kadro" : "kurumsal_ilan",
      institution_slug: brand ? brand.slug : "tc_genel",
      top_badge: isMulti ? "GÜNCEL ALIM LİSTESİ" : "YENİ İLAN GELDİ",
      top_right_tag: isMulti ? "2026 İLAN" : ("TEYİTLİ • " + (brand ? brand.abbr : "KAMU")),
      institution_chip: brand ? brand.short_name : (j.institution || "T.C. Kamu Kurumu"),
      headline: trUpper(j.institution || "KAMU KURUMU").slice(0, 48),
      subheadline: trUpper(quota > 0 ? `${quotaFmt} PERSONEL ALIMI` : pos).slice(0, 56),
      cta_text: isMulti ? "TÜM ŞARTLAR VE KADROLAR HİKAYEMİZDE" : "BAŞVURU VE DETAYLAR HİKAYEMİZDE",
      photo_url: "",
      rows,
      caption
    };
  }

  function _buildStudioDataFromNews(n, isRaw = false) {
    const rawHeadline = String(isRaw ? (n.title || n.headline || "") : (n.headline || n.title || "")).replace(/^[\p{Emoji_Presentation}\p{Extended_Pictographic}\s]+/u, "").trim();
    const headlineTxt = rawHeadline || "KAMU GÜNDEMİ";
    const inst = n.institution || "Resmi Kurum";
    const brand = resolveBrandClient(inst, headlineTxt);
    const excerptTxt = isRaw ? (n.summary || n.content || "") : (n.excerpt || n.meta_description || "");
    const pubDate = n.publish_date_formatted || _formatDateDisplay(n, isRaw ? "raw_news" : "editorial");
    const slugPart = !isRaw ? String(n.slug || "").trim() : "";
    const srcClean = String(n.source_name || "Resmi Kaynak").replace(/\s*[—–-]\s*.*$/, "").trim() || "Resmi Kaynak";
    const newsUrl = slugPart
      ? `https://kamupersonelrehberiniz.me/haber/${slugPart}/`
      : (safeUrl(n.source_url) || "https://kamupersonelrehberiniz.me/#resmi-haberler");

    return {
      source_type: isRaw ? "raw_news" : "news",
      source_id: String(isRaw ? (n.id || "") : (n.slug || n.id || "")),
      portal_link: newsUrl,
      template_type: "son_dakika_bulten",
      institution_slug: brand ? brand.slug : "tc_genel",
      top_badge: "SON DAKİKA",
      top_right_tag: "RESMİ BÜLTEN • " + (brand ? brand.abbr : "KAMU"),
      institution_chip: brand ? brand.short_name : inst,
      headline: trUpper(headlineTxt).slice(0, 52),
      subheadline: trUpper(excerptTxt || inst || "RESMİ DUYURU ÖZETİ").slice(0, 58),
      cta_text: "DETAYLI KILAVUZ HİKAYEMİZDE",
      photo_url: "",
      rows: [
        { label: "Kurum / Kaynak", value: String(inst).slice(0, 32) },
        { label: "Kategori", value: String(n.category_label || "Resmi Bülten").slice(0, 28) },
        { label: "Yayın Tarihi", value: String(pubDate).slice(0, 28) },
        { label: "Doğrulama", value: `Teyitli (${srcClean.slice(0, 28)})` },
        { label: "Detay & Kılavuz", value: "kamupersonelrehberiniz.me" }
      ],
      caption:
        `🚨 ${headlineTxt}\n\n` +
        `🏛 Kurum: ${inst}\n` +
        `🗓 Tarih: ${pubDate}\n` +
        `📝 Özet: ${String(excerptTxt).slice(0, 220)}\n\n` +
        `👉 Resmi metin ve kılavuz: ${newsUrl}\n\n` +
        `#SonDakika #KamuPersoneli #KPSS #Atama #MemurHaber`
    };
  }

  function startCustomPost() {
    SS.form.source_type = "custom";
    SS.form.source_id = "";
    SS.form.template_type = "son_dakika_bulten";
    SS.form.institution_slug = "tc_genel";
    SS.form.top_badge = "ÖNEMLİ DUYURU";
    SS.form.top_right_tag = "KAMU PERSONEL REHBERİ";
    SS.form.institution_chip = "Resmi Bilgilendirme";
    SS.form.headline = "ÖNEMLİ KAMU DUYURUSU";
    SS.form.subheadline = "DETAYLAR VE BAŞVURU TAKVİMİ AÇIKLANDI";
    SS.form.cta_text = "DETAYLAR HİKAYEMİZDE VE SİTEMİZDE";
    SS.form.photo_url = "";
    SS.form.rows = [
      { label: "Konu", value: "Önemli Güncelleme" },
      { label: "Kapsam", value: "Tüm Kamu Adayları" },
      { label: "Tarih", value: new Date().toLocaleDateString("tr-TR") },
      { label: "Kaynak", value: "Resmi Duyuru" },
      { label: "Web Portal", value: "kamupersonelrehberiniz.me" }
    ];
    SS.form.caption =
      "📢 ÖNEMLİ KAMU DUYURUSU\n\n" +
      "Detaylar ve resmi kaynak bağlantısı web sitemizde:\n" +
      "👉 https://kamupersonelrehberiniz.me/\n\n" +
      "#KamuPersoneli #SonDakika #KPSS #MemurAlımı #Duyuru";
    const candSel = document.getElementById("ss-candidate-sel");
    if (candSel) candSel.value = "";
    syncFormToInputs();
    renderLivePreview();
    toast("Sıfırdan özel duyuru taslağı açıldı ✓");
  }

  function applyJobToStudio(j) {
    if (!j) return;
    SS.form = _buildStudioDataFromJob(j);
    syncFormToInputs();
    renderLivePreview();
  }

  function applyNewsToStudio(n, isRaw = false) {
    if (!n) return;
    SS.form = _buildStudioDataFromNews(n, isRaw);
    syncFormToInputs();
    renderLivePreview();
  }

  function syncFormToInputs() {
    const setVal = (id, v) => {
      const el = document.getElementById(id);
      if (el) el.value = v ?? "";
    };
    setVal("ss-tpl-sel", SS.form.template_type);
    setVal("ss-logo-sel", SS.form.institution_slug);
    setVal("ss-photo-sel", SS.form.photo_url || "");
    setVal("ss-badge-inp", SS.form.top_badge);
    setVal("ss-headline-inp", SS.form.headline);
    setVal("ss-sub-inp", SS.form.subheadline);
    setVal("ss-cta-inp", SS.form.cta_text);
    setVal("ss-caption-inp", SS.form.caption);

    const rowsWrap = document.getElementById("ss-rows-editor");
    if (rowsWrap) {
      rowsWrap.innerHTML = SS.form.rows
        .map(
          (r, idx) =>
            `<div style="display:grid;grid-template-columns:0.85fr 1.15fr;gap:6px;margin-bottom:6px;">` +
            `<input type="text" class="input" style="padding:5px 8px;font-size:12px;" value="${escHtml(r.label)}" oninput="window.KPRSocialStudio.updateRow(${idx},'label',this.value)" placeholder="Etiket / Kadro">` +
            `<input type="text" class="input" style="padding:5px 8px;font-size:12px;" value="${escHtml(r.value)}" oninput="window.KPRSocialStudio.updateRow(${idx},'value',this.value)" placeholder="Değer / Kontenjan">` +
            `</div>`
        )
        .join("");
    }
  }

  function onCandidateChange(val) {
    if (!val) return;
    const [typ, ...rest] = val.split(":");
    const id = rest.join(":");
    if (typ === "job") {
      const found = SS.jobs.find((j) => String(j.id) === id);
      if (found) applyJobToStudio(found);
    } else if (typ === "news") {
      const found = SS.news.find((n) => String(n.slug || n.id) === id);
      if (found) applyNewsToStudio(found, false);
    }
  }

  function suggestBestCandidate() {
    if (!SS.jobs.length) return;
    const byQuota = SS.jobs.slice().sort((a, b) => (Number(b.total_positions) || 0) - (Number(a.total_positions) || 0));
    const topPool = byQuota.slice(0, Math.min(12, byQuota.length));
    const pick = topPool[Math.floor(Math.random() * topPool.length)];
    const candSel = document.getElementById("ss-candidate-sel");
    if (candSel) candSel.value = "job:" + pick.id;
    applyJobToStudio(pick);
    toast("En yüksek kontenjanlı ilanlardan biri yüklendi ✓");
  }

  function selectTemplate(tpl) {
    SS.form.template_type = tpl;
    if (tpl === "son_dakika_bulten") SS.form.top_badge = "SON DAKİKA";
    else if (tpl === "coklu_kadro") SS.form.top_badge = "GÜNCEL ALIM LİSTESİ";
    else SS.form.top_badge = "YENİ İLAN GELDİ";
    syncFormToInputs();
    renderLivePreview();
  }

  function onFieldInput() {
    const g = (id) => document.getElementById(id)?.value ?? "";
    SS.form.template_type = g("ss-tpl-sel") || "kurumsal_ilan";
    SS.form.institution_slug = g("ss-logo-sel") || "tc_genel";
    SS.form.photo_url = document.getElementById("ss-photo-sel")?.value ?? "";
    SS.form.top_badge = g("ss-badge-inp");
    SS.form.headline = g("ss-headline-inp");
    SS.form.subheadline = g("ss-sub-inp");
    SS.form.cta_text = g("ss-cta-inp");
    SS.form.caption = g("ss-caption-inp");
    const brand = SS.logos.find((l) => l.slug === SS.form.institution_slug);
    if (brand) SS.form.institution_chip = brand.short_name;
    renderLivePreview();
  }

  function updateRow(idx, key, val) {
    if (SS.form.rows[idx]) {
      SS.form.rows[idx][key] = val;
      renderLivePreview();
    }
  }

  function computeClientAlgoScore(formObj = SS.form) {
    let score = 55;
    const tips = [];
    const h = formObj.headline || "";
    const sub = formObj.subheadline || "";
    const cap = formObj.caption || "";
    if (/\d/.test(h) || /\d/.test(sub)) score += 15;
    else tips.push("Alt başlıkta sayı/kontenjan vurgulayın (+15)");
    if (formObj.institution_slug) score += 10;
    if (h.length <= 44) score += 8;
    else tips.push("Ana başlığı 44 karakter altında tutun (+8)");
    if (/hikaye|kılavuz/i.test((formObj.cta_text || "") + " " + cap)) score += 7;
    const hashCount = (cap.match(/#/g) || []).length;
    if (hashCount >= 4 && hashCount <= 10) score += 5;
    else tips.push("Açıklamaya 4-10 adet etiket ekleyin (+5)");
    return { score: Math.min(100, score), tips };
  }

  /* =====================================================================
     CANLI 1080x1350 ÖNİZLEME & CANVAS HD RENDER (v3.0 SENKRON)
     ===================================================================== */
  function _hexToRgba(hex, alpha) {
    const clean = String(hex || "").replace("#", "");
    if (!/^[0-9a-f]{6}$/i.test(clean)) return `rgba(37,99,235,${alpha})`;
    const r = parseInt(clean.slice(0, 2), 16);
    const g = parseInt(clean.slice(2, 4), 16);
    const b = parseInt(clean.slice(4, 6), 16);
    return `rgba(${r},${g},${b},${alpha})`;
  }

  function _templateLabelPill(tpl) {
    if (tpl === "coklu_kadro") return "ÇOKLU KADRO LİSTESİ";
    if (tpl === "son_dakika_bulten") return "RESMİ BÜLTEN";
    return "TEYİTLİ KAMU İLANI";
  }

  function renderLivePreview() {
    const container = document.getElementById("ss-live-preview-stage");
    if (!container) return;
    const tpl = SS.form.template_type;
    const brand = SS.logos.find((l) => l.slug === SS.form.institution_slug) || SS.logos[0];
    const logoUri = brand ? brand.logo_data_uri : "";
    const brandTint = _hexToRgba(brand?.primary_color || "#1E3A8A", 0.34);
    const hasPhoto = Boolean(String(SS.form.photo_url || "").trim());
    const hLen = (SS.form.headline || "").length;
    const hPx = hLen > 42 ? 36 : (hLen > 30 ? 42 : 48);

    let heroHtml = "";
    if (!hasPhoto) {
      // v3.0 Görselsiz Kurumsal Mod (Executive Header Card)
      const crestHtml = logoUri
        ? `<div style="width:118px;height:118px;border-radius:50%;background:#fff;padding:5px;flex-shrink:0;box-shadow:0 12px 28px rgba(0,0,0,0.5),0 0 0 3.5px rgba(245,184,46,0.75);display:flex;align-items:center;justify-content:center;"><img src="${logoUri}" alt="" style="width:100%;height:100%;border-radius:50%;object-fit:contain;"></div>`
        : `<div style="width:118px;height:118px;border-radius:50%;background:${brandTint};border:3px solid rgba(245,184,46,0.75);flex-shrink:0;display:flex;align-items:center;justify-content:center;font-weight:900;font-size:28px;color:#FCD34D;">T.C.</div>`;

      const borderCol = tpl === "son_dakika_bulten" ? "rgba(125,211,252,0.42)" : "rgba(245,184,46,0.45)";
      heroHtml =
        `<div style="position:relative;width:100%;min-height:208px;border-radius:24px;border:1.5px solid ${borderCol};background:radial-gradient(circle at 18% 50%,${brandTint},transparent 62%),linear-gradient(135deg,rgba(14,28,58,0.96),rgba(8,18,38,0.98));padding:28px 34px;display:flex;align-items:center;gap:28px;overflow:hidden;box-shadow:0 20px 48px rgba(0,0,0,0.45);">` +
          `<div style="position:absolute;inset:0;pointer-events:none;background-image:linear-gradient(rgba(255,255,255,0.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,0.035) 1px,transparent 1px);background-size:36px 36px;opacity:0.7;"></div>` +
          `<div style="position:relative;z-index:1;">${crestHtml}</div>` +
          `<div style="position:relative;z-index:1;flex:1;min-width:0;display:flex;flex-direction:column;gap:10px;">` +
            `<div style="font-size:16px;font-weight:800;letter-spacing:1.6px;color:#93C5FD;text-transform:uppercase;">T.C. RESMİ KAYNAK • ${escHtml(brand?.abbr || "KAMU")}</div>` +
            `<div style="font-size:31px;font-weight:900;color:#FFFFFF;line-height:1.18;word-break:break-word;">${escHtml(SS.form.institution_chip || "T.C. Resmi Kamu Kurumu")}</div>` +
            `<div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:2px;">` +
              `<span style="display:inline-flex;align-items:center;gap:6px;background:rgba(34,197,94,0.16);border:1px solid rgba(34,197,94,0.45);color:#86EFAC;font-size:15px;font-weight:800;padding:6px 14px;border-radius:999px;">✓ T.C. Resmi Kaynak Teyitli</span>` +
              `<span style="display:inline-flex;align-items:center;background:rgba(245,184,46,0.16);border:1px solid rgba(245,184,46,0.45);color:#FCD34D;font-size:15px;font-weight:800;padding:6px 14px;border-radius:999px;">${escHtml(_templateLabelPill(tpl))}</span>` +
            `</div>` +
          `</div>` +
        `</div>`;
    } else {
      // Doğrulanmış Görsel Modu (270px Fotoğraf Çerçevesi)
      const safePhoto = safeUrl(SS.form.photo_url);
      const logoBadgeStyle = tpl === "coklu_kadro"
        ? "position:absolute;left:20px;bottom:16px;"
        : "position:absolute;right:20px;bottom:16px;";
      const chipHtml = tpl === "coklu_kadro"
        ? ""
        : `<div style="position:absolute;left:20px;bottom:18px;background:rgba(7,17,36,0.84);border:1px solid rgba(255,255,255,0.22);border-radius:999px;padding:7px 16px;font-size:16px;font-weight:700;color:#E2E8F0;">${escHtml(SS.form.institution_chip)}</div>`;
      heroHtml =
        `<div style="position:relative;width:100%;height:270px;border-radius:24px;overflow:hidden;border:1.5px solid rgba(245,184,46,0.45);background:#0A152C;">` +
          (safePhoto ? `<img src="${escHtml(safePhoto)}" alt="" style="width:100%;height:100%;object-fit:cover;display:block;">` : "") +
          `<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(5,11,24,0.08),rgba(5,11,24,0.84));"></div>` +
          chipHtml +
          (logoUri ? `<div style="${logoBadgeStyle}width:100px;height:100px;border-radius:50%;background:#fff;padding:4px;box-shadow:0 0 0 3px rgba(245,184,46,0.65);"><img src="${logoUri}" alt="" style="width:100%;height:100%;border-radius:50%;object-fit:contain;"></div>` : "") +
        `</div>`;
    }

    let centerHtml = "";
    if (tpl === "kurumsal_ilan") {
      centerHtml =
        `<div style="background:linear-gradient(180deg,rgba(16,33,66,0.88),rgba(10,22,46,0.94));border:1.5px solid rgba(147,197,253,0.3);border-radius:22px;padding:16px 26px;">` +
        SS.form.rows
          .slice(0, 5)
          .map(
            (r, i, arr) =>
              `<div style="display:flex;align-items:center;gap:14px;padding:13px 0;${i < arr.length - 1 ? "border-bottom:1px solid rgba(255,255,255,0.09);" : ""}">` +
              `<div style="width:38px;height:38px;border-radius:10px;background:rgba(245,184,46,0.16);border:1px solid rgba(245,184,46,0.4);color:#FCD34D;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:18px;flex-shrink:0;">•</div>` +
              `<div style="width:190px;font-size:20px;font-weight:600;color:#94A3B8;flex-shrink:0;">${escHtml(r.label)}</div>` +
              `<div style="flex:1;font-size:22px;font-weight:800;color:#F8FAFC;">${escHtml(r.value)}</div>` +
              `</div>`
          )
          .join("") +
        `</div>`;
    } else if (tpl === "coklu_kadro") {
      centerHtml =
        `<div style="display:flex;flex-direction:column;gap:12px;">` +
        SS.form.rows
          .slice(0, 5)
          .map(
            (r, i) =>
              `<div style="display:flex;align-items:center;justify-content:space-between;gap:14px;background:linear-gradient(90deg,rgba(18,38,74,0.94),rgba(11,24,50,0.92));border:1px solid rgba(255,255,255,0.13);border-left:6px solid ${i % 2 === 0 ? "#F5B82E" : "#EF4444"};border-radius:16px;padding:16px 22px;">` +
              `<div style="font-size:23px;font-weight:800;color:#fff;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:660px;">${escHtml(r.label)}</div>` +
              `<div style="background:linear-gradient(135deg,#F5B82E,#D97706);color:#071124;font-weight:900;font-size:19px;padding:7px 18px;border-radius:999px;flex-shrink:0;">${escHtml(r.value)}</div>` +
              `</div>`
          )
          .join("") +
        `</div>`;
    } else {
      centerHtml =
        `<div style="background:rgba(12,24,48,0.92);border:1.5px solid rgba(125,211,252,0.35);border-radius:22px;overflow:hidden;">` +
        `<div style="display:grid;grid-template-columns:1fr 1.3fr;background:rgba(56,189,248,0.2);padding:14px 24px;font-size:18px;font-weight:800;color:#7DD3FC;"><div>BİLGİ ALANI</div><div style="text-align:right;">RESMİ DETAY</div></div>` +
        SS.form.rows
          .slice(0, 5)
          .map(
            (r) =>
              `<div style="display:grid;grid-template-columns:1fr 1.3fr;padding:15px 24px;border-top:1px solid rgba(255,255,255,0.08);">` +
              `<div style="font-size:20px;font-weight:700;color:#CBD5E1;">${escHtml(r.label)}</div>` +
              `<div style="font-size:21px;font-weight:800;color:#FDE68A;text-align:right;">${escHtml(r.value)}</div>` +
              `</div>`
          )
          .join("") +
        `</div>`;
    }

    const scale = Math.min(0.36, Math.max(0.28, (container.clientWidth || 380) / 1080));
    container.style.height = Math.round(1350 * scale) + "px";

    const bgStyle = tpl === "son_dakika_bulten"
      ? "radial-gradient(circle at 50% -5%,rgba(220,38,38,0.24),transparent 48%),linear-gradient(170deg,#060B16 0%,#0C162B 55%,#11213C 100%)"
      : "radial-gradient(circle at 50% -8%,rgba(37,99,235,0.34),transparent 52%),linear-gradient(170deg,#050B18 0%,#0A1832 52%,#0D2246 100%)";

    container.innerHTML =
      `<div style="width:1080px;height:1350px;transform:scale(${scale});transform-origin:top left;background:${bgStyle};padding:36px 52px;display:flex;flex-direction:column;justify-content:space-between;color:#fff;font-family:'Inter','Plus Jakarta Sans',sans-serif;position:relative;overflow:hidden;border-radius:24px;">` +
        `<div style="position:absolute;top:0;left:0;right:0;height:6px;background:linear-gradient(90deg,#DC2626,#F5B82E,#38BDF8);"></div>` +
        `<div style="display:flex;align-items:center;justify-content:space-between;background:rgba(15,29,58,0.75);border:1px solid rgba(255,255,255,0.14);border-radius:999px;padding:10px 20px 10px 12px;">` +
          `<div style="display:inline-flex;align-items:center;gap:10px;background:linear-gradient(135deg,#EF4444,#B91C1C);color:#fff;font-weight:800;font-size:20px;padding:9px 22px;border-radius:999px;">● ${escHtml(trUpper(SS.form.top_badge))}</div>` +
          `<span style="font-size:17px;font-weight:700;letter-spacing:1.4px;color:#93C5FD;">${escHtml(SS.form.top_right_tag)}</span>` +
        `</div>` +
        heroHtml +
        `<div style="text-align:center;padding:0 8px;">` +
          `<div style="font-size:${hPx}px;font-weight:900;line-height:1.14;margin-bottom:8px;">${escHtml(trUpper(SS.form.headline))}</div>` +
          `<div style="font-size:29px;font-weight:800;color:#F5B82E;line-height:1.2;">${escHtml(trUpper(SS.form.subheadline))}</div>` +
        `</div>` +
        centerHtml +
        `<div style="display:flex;flex-direction:column;align-items:center;gap:12px;">` +
          `<div style="font-size:21px;font-weight:800;color:#FDE68A;">${escHtml(trUpper(SS.form.cta_text))}</div>` +
          `<div style="width:100%;display:flex;align-items:center;justify-content:space-between;gap:10px;">` +
            `<div style="background:rgba(255,255,255,0.09);border:1.5px solid rgba(255,255,255,0.34);border-radius:999px;padding:10px 24px;font-size:19px;font-weight:800;">www.kamupersonelrehberiniz.me</div>` +
            `<div style="background:rgba(34,197,94,0.14);border:1px solid rgba(34,197,94,0.45);border-radius:999px;padding:9px 16px;font-size:15px;font-weight:800;color:#86EFAC;">✓ T.C. Resmi Kaynak Teyitli</div>` +
            `<div style="background:rgba(245,184,46,0.16);border:1px solid rgba(245,184,46,0.45);border-radius:999px;padding:9px 18px;font-size:16px;font-weight:700;color:#FCD34D;">🔖 Kaydet &amp; Paylaş</div>` +
          `</div>` +
        `</div>` +
      `</div>`;

    const algo = computeClientAlgoScore();
    const scoreEl = document.getElementById("ss-algo-score");
    const barEl = document.getElementById("ss-algo-bar");
    const tipsEl = document.getElementById("ss-algo-tips");
    if (scoreEl) scoreEl.textContent = algo.score + "/100";
    if (barEl) {
      barEl.style.width = algo.score + "%";
      barEl.style.background = algo.score >= 85 ? "#10B981" : (algo.score >= 70 ? "#F59E0B" : "#EF4444");
    }
    if (tipsEl) {
      tipsEl.textContent = algo.tips.length ? ("İpucu: " + algo.tips.join(" • ")) : "Mükemmel! Instagram Keşfet algoritması için ideal denge.";
    }
  }

  function _loadImage(src) {
    return new Promise((resolve) => {
      if (!src) { resolve(null); return; }
      const img = new Image();
      img.crossOrigin = "anonymous";
      img.onload = () => resolve(img);
      img.onerror = () => resolve(null);
      img.src = src;
    });
  }

  function _roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(x, y, w, h, r);
    else ctx.rect(x, y, w, h);
    ctx.closePath();
  }

  function _drawImageCover(ctx, img, x, y, w, h) {
    const iw = img.naturalWidth || img.width || w;
    const ih = img.naturalHeight || img.height || h;
    const scale = Math.max(w / iw, h / ih);
    const sw = w / scale;
    const sh = h / scale;
    const sx = Math.max(0, (iw - sw) / 2);
    const sy = Math.max(0, (ih - sh) / 2);
    ctx.drawImage(img, sx, sy, sw, sh, x, y, w, h);
  }

  function _wrapCanvasLines(ctx, text, maxWidth, maxLines) {
    const words = String(text || "").split(/\s+/).filter(Boolean);
    const lines = [];
    let curr = "";
    for (const w of words) {
      const test = curr ? curr + " " + w : w;
      if (ctx.measureText(test).width <= maxWidth) {
        curr = test;
      } else {
        if (curr) lines.push(curr);
        curr = w;
        if (lines.length >= maxLines) break;
      }
    }
    if (curr && lines.length < maxLines) lines.push(curr);
    if (lines.length === maxLines && words.length > 0) {
      const last = lines[maxLines - 1];
      if (ctx.measureText(last).width > maxWidth) {
        lines[maxLines - 1] = last.slice(0, Math.max(1, last.length - 3)) + "...";
      }
    }
    return lines;
  }

  async function downloadHD() {
    toast("1080×1350 Ultra-HD görsel hazırlanıyor...");
    const canvas = document.createElement("canvas");
    canvas.width = 1080;
    canvas.height = 1350;
    const ctx = canvas.getContext("2d");
    const tpl = SS.form.template_type;
    const brand = SS.logos.find((l) => l.slug === SS.form.institution_slug) || SS.logos[0];
    const hasPhoto = Boolean(String(SS.form.photo_url || "").trim());

    // Arka plan gradient
    const bg = ctx.createLinearGradient(0, 0, 200, 1350);
    if (tpl === "son_dakika_bulten") {
      bg.addColorStop(0, "#060B16");
      bg.addColorStop(0.55, "#0C162B");
      bg.addColorStop(1, "#11213C");
    } else {
      bg.addColorStop(0, "#050B18");
      bg.addColorStop(0.55, "#0A1832");
      bg.addColorStop(1, "#0D2246");
    }
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, 1080, 1350);

    // Üst radial glow
    const topGlow = ctx.createRadialGradient(540, -60, 20, 540, 80, 580);
    topGlow.addColorStop(0, tpl === "son_dakika_bulten" ? "rgba(220,38,38,0.24)" : "rgba(37,99,235,0.34)");
    topGlow.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = topGlow;
    ctx.fillRect(0, 0, 1080, 650);

    // Üst 6px vurgu şeridi
    const topBarG = ctx.createLinearGradient(0, 0, 1080, 0);
    topBarG.addColorStop(0, "#DC2626");
    topBarG.addColorStop(0.5, "#F5B82E");
    topBarG.addColorStop(1, "#38BDF8");
    ctx.fillStyle = topBarG;
    ctx.fillRect(0, 0, 1080, 7);

    // Topbar
    ctx.fillStyle = "rgba(15,29,58,0.8)";
    _roundRect(ctx, 52, 36, 976, 66, 33);
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.16)";
    ctx.lineWidth = 1.5;
    ctx.stroke();

    const redG = ctx.createLinearGradient(64, 44, 384, 94);
    redG.addColorStop(0, "#EF4444");
    redG.addColorStop(1, "#B91C1C");
    ctx.fillStyle = redG;
    _roundRect(ctx, 64, 44, 330, 50, 25);
    ctx.fill();
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "800 20px Inter, Arial, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("● " + trUpper(SS.form.top_badge).slice(0, 22), 229, 76);

    ctx.textAlign = "right";
    ctx.fillStyle = "#93C5FD";
    ctx.font = "700 17px Inter, Arial, sans-serif";
    ctx.fillText(String(SS.form.top_right_tag || "KAMU PERSONEL REHBERİ").slice(0, 32), 1004, 75);

    const [heroImg, logoImg] = await Promise.all([
      hasPhoto ? _loadImage(safeUrl(SS.form.photo_url)) : Promise.resolve(null),
      _loadImage(brand ? brand.logo_data_uri : "")
    ]);

    let heroBottomY = 334;
    if (!hasPhoto) {
      // v3.0 Görselsiz Kurumsal Başlık Kartı (Executive Header Card: y=122, h=212)
      const hx = 52, hy = 122, hw = 976, hh = 212;
      heroBottomY = hy + hh;

      ctx.save();
      _roundRect(ctx, hx, hy, hw, hh, 24);
      ctx.clip();

      const cardBg = ctx.createLinearGradient(hx, hy, hx + hw, hy + hh);
      cardBg.addColorStop(0, "#0E1C3A");
      cardBg.addColorStop(1, "#081226");
      ctx.fillStyle = cardBg;
      ctx.fillRect(hx, hy, hw, hh);

      const bGlow = ctx.createRadialGradient(hx + 160, hy + hh / 2, 10, hx + 160, hy + hh / 2, 340);
      bGlow.addColorStop(0, _hexToRgba(brand?.primary_color || "#1E3A8A", 0.42));
      bGlow.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = bGlow;
      ctx.fillRect(hx, hy, hw, hh);

      // İnce kurumsal ızgara çizgileri
      ctx.strokeStyle = "rgba(255,255,255,0.035)";
      ctx.lineWidth = 1;
      for (let gx = hx + 36; gx < hx + hw; gx += 36) {
        ctx.beginPath(); ctx.moveTo(gx, hy); ctx.lineTo(gx, hy + hh); ctx.stroke();
      }
      for (let gy = hy + 36; gy < hy + hh; gy += 36) {
        ctx.beginPath(); ctx.moveTo(hx, gy); ctx.lineTo(hx + hw, gy); ctx.stroke();
      }
      ctx.restore();

      ctx.strokeStyle = tpl === "son_dakika_bulten" ? "rgba(125,211,252,0.45)" : "rgba(245,184,46,0.48)";
      ctx.lineWidth = 2;
      _roundRect(ctx, hx, hy, hw, hh, 24);
      ctx.stroke();

      // Solda 118px dairesel kurum arması
      const cx = hx + 96, cy = hy + hh / 2, cr = 59;
      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy, cr, 0, Math.PI * 2);
      ctx.fillStyle = "#FFFFFF";
      ctx.fill();
      ctx.lineWidth = 4;
      ctx.strokeStyle = "#F5B82E";
      ctx.stroke();
      ctx.clip();
      if (logoImg) {
        ctx.drawImage(logoImg, cx - 53, cy - 53, 106, 106);
      } else {
        ctx.fillStyle = "#0A1832";
        ctx.font = "900 30px Inter, Arial, sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("T.C.", cx, cy + 10);
      }
      ctx.restore();

      // Sağda resmi eyebrow + kurum chip + teyit/şablon rozetleri
      const rx = cx + cr + 32;
      const rMaxW = hx + hw - rx - 30;
      ctx.textAlign = "left";
      ctx.fillStyle = "#93C5FD";
      ctx.font = "800 16px Inter, Arial, sans-serif";
      ctx.fillText(`T.C. RESMİ KAYNAK • ${brand?.abbr || "KAMU"}`, rx, hy + 56);

      ctx.fillStyle = "#FFFFFF";
      ctx.font = "900 30px Inter, Arial, sans-serif";
      const chipLines = _wrapCanvasLines(ctx, SS.form.institution_chip || "T.C. Resmi Kamu Kurumu", rMaxW, 2);
      chipLines.forEach((ln, i) => ctx.fillText(ln, rx, hy + 96 + i * 36));

      const pillY = hy + (chipLines.length > 1 ? 148 : 132);
      ctx.fillStyle = "rgba(34,197,94,0.18)";
      _roundRect(ctx, rx, pillY, 272, 34, 17);
      ctx.fill();
      ctx.strokeStyle = "rgba(34,197,94,0.5)";
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.fillStyle = "#86EFAC";
      ctx.font = "800 15px Inter, Arial, sans-serif";
      ctx.fillText("✓ T.C. Resmi Kaynak Teyitli", rx + 16, pillY + 22);

      const tplBadgeTxt = _templateLabelPill(tpl);
      ctx.fillStyle = "rgba(245,184,46,0.16)";
      _roundRect(ctx, rx + 284, pillY, 232, 34, 17);
      ctx.fill();
      ctx.strokeStyle = "rgba(245,184,46,0.45)";
      ctx.stroke();
      ctx.fillStyle = "#FCD34D";
      ctx.fillText(tplBadgeTxt, rx + 300, pillY + 22);
    } else {
      // Doğrulanmış Görsel Modu (270px Fotoğraf Çerçevesi)
      const hx = 52, hy = 122, hw = 976, hh = 270;
      heroBottomY = hy + hh;

      ctx.save();
      _roundRect(ctx, hx, hy, hw, hh, 24);
      ctx.clip();
      if (heroImg) {
        _drawImageCover(ctx, heroImg, hx, hy, hw, hh);
      } else {
        ctx.fillStyle = "#0A152C";
        ctx.fillRect(hx, hy, hw, hh);
      }
      const vig = ctx.createLinearGradient(0, hy, 0, hy + hh);
      vig.addColorStop(0, "rgba(5,11,24,0.08)");
      vig.addColorStop(1, "rgba(5,11,24,0.84)");
      ctx.fillStyle = vig;
      ctx.fillRect(hx, hy, hw, hh);
      ctx.restore();

      ctx.strokeStyle = "rgba(245,184,46,0.5)";
      ctx.lineWidth = 2;
      _roundRect(ctx, hx, hy, hw, hh, 24);
      ctx.stroke();

      if (tpl !== "coklu_kadro") {
        ctx.font = "700 16px Inter, Arial, sans-serif";
        const chipTxt = String(SS.form.institution_chip || "T.C. Kamu Kurumu").slice(0, 38);
        const chipW = Math.min(540, ctx.measureText(chipTxt).width + 36);
        ctx.fillStyle = "rgba(7,17,36,0.84)";
        _roundRect(ctx, hx + 20, hy + hh - 52, chipW, 34, 17);
        ctx.fill();
        ctx.strokeStyle = "rgba(255,255,255,0.22)";
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.textAlign = "left";
        ctx.fillStyle = "#E2E8F0";
        ctx.fillText(chipTxt, hx + 38, hy + hh - 29);
      }

      if (logoImg) {
        const lcx = tpl === "coklu_kadro" ? hx + 70 : hx + hw - 70;
        const lcy = hy + hh - 66;
        ctx.save();
        ctx.beginPath();
        ctx.arc(lcx, lcy, 50, 0, Math.PI * 2);
        ctx.fillStyle = "#ffffff";
        ctx.fill();
        ctx.lineWidth = 3;
        ctx.strokeStyle = "#F5B82E";
        ctx.stroke();
        ctx.clip();
        ctx.drawImage(logoImg, lcx - 46, lcy - 46, 92, 92);
        ctx.restore();
      }
    }

    // Ana Başlık & Alt Başlık
    const hlText = trUpper(SS.form.headline);
    const hlFontSize = hlText.length > 42 ? 36 : (hlText.length > 30 ? 41 : 46);
    ctx.textAlign = "center";
    ctx.fillStyle = "#FFFFFF";
    ctx.font = `900 ${hlFontSize}px Inter, Arial, sans-serif`;
    const hlLines = _wrapCanvasLines(ctx, hlText, 960, 2);
    const hlStartY = heroBottomY + (hlLines.length > 1 ? 52 : 60);
    hlLines.forEach((ln, i) => ctx.fillText(ln, 540, hlStartY + i * (hlFontSize + 6)));

    const subText = trUpper(SS.form.subheadline);
    ctx.fillStyle = "#F5B82E";
    ctx.font = "800 28px Inter, Arial, sans-serif";
    const subLines = _wrapCanvasLines(ctx, subText, 960, 2);
    const subStartY = hlStartY + hlLines.length * (hlFontSize + 6) + 14;
    subLines.forEach((ln, i) => ctx.fillText(ln, 540, subStartY + i * 34));

    // Orta Kart (3 Şablonun Birebir Çizimi)
    const cardTop = Math.max(hasPhoto ? 535 : 495, subStartY + subLines.length * 34 + 14);
    const cardBottom = 1138;
    const cardH = cardBottom - cardTop;

    if (tpl === "kurumsal_ilan") {
      ctx.fillStyle = "rgba(13,27,54,0.92)";
      _roundRect(ctx, 52, cardTop, 976, cardH, 22);
      ctx.fill();
      ctx.strokeStyle = "rgba(147,197,253,0.3)";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      const rows = SS.form.rows.slice(0, 5);
      const step = cardH / Math.max(1, rows.length);
      rows.forEach((r, idx) => {
        const cy = cardTop + step * idx + step / 2;
        if (idx > 0) {
          ctx.strokeStyle = "rgba(255,255,255,0.09)";
          ctx.beginPath();
          ctx.moveTo(82, cardTop + step * idx);
          ctx.lineTo(998, cardTop + step * idx);
          ctx.stroke();
        }
        ctx.fillStyle = "rgba(245,184,46,0.18)";
        _roundRect(ctx, 82, cy - 20, 40, 40, 10);
        ctx.fill();
        ctx.strokeStyle = "rgba(245,184,46,0.45)";
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.fillStyle = "#FCD34D";
        ctx.textAlign = "center";
        ctx.font = "800 22px Arial, sans-serif";
        ctx.fillText("•", 102, cy + 7);

        ctx.textAlign = "left";
        ctx.fillStyle = "#94A3B8";
        ctx.font = "600 21px Inter, Arial, sans-serif";
        ctx.fillText(String(r.label || "").slice(0, 22), 142, cy + 7);

        ctx.fillStyle = "#F8FAFC";
        ctx.font = "800 22px Inter, Arial, sans-serif";
        const valLines = _wrapCanvasLines(ctx, String(r.value || "Resmi Kılavuzda"), 595, 2);
        if (valLines.length === 1) {
          ctx.fillText(valLines[0], 390, cy + 7, 595);
        } else {
          ctx.fillText(valLines[0], 390, cy - 5, 595);
          ctx.fillText(valLines[1], 390, cy + 21, 595);
        }
      });
    } else if (tpl === "coklu_kadro") {
      const rows = SS.form.rows.slice(0, 5);
      const gap = 14;
      const stripH = Math.min(106, Math.floor((cardH - gap * (rows.length - 1)) / Math.max(1, rows.length)));
      rows.forEach((r, idx) => {
        const sy = cardTop + idx * (stripH + gap);
        ctx.fillStyle = "rgba(15,32,64,0.94)";
        _roundRect(ctx, 52, sy, 976, stripH, 16);
        ctx.fill();
        ctx.strokeStyle = "rgba(255,255,255,0.14)";
        ctx.lineWidth = 1;
        ctx.stroke();

        // Sol vurgu çizgisi
        ctx.fillStyle = idx % 2 === 0 ? "#F5B82E" : "#EF4444";
        _roundRect(ctx, 52, sy, 8, stripH, 4);
        ctx.fill();

        ctx.textAlign = "left";
        ctx.fillStyle = "#FFFFFF";
        ctx.font = "800 23px Inter, Arial, sans-serif";
        ctx.fillText(String(r.label || "").slice(0, 38), 82, sy + stripH / 2 + 8);

        const pillTxt = String(r.value || "Detay").slice(0, 18);
        ctx.font = "900 19px Inter, Arial, sans-serif";
        const pw = Math.max(140, Math.min(260, ctx.measureText(pillTxt).width + 38));
        const pg = ctx.createLinearGradient(1004 - pw, sy, 1004, sy + stripH);
        pg.addColorStop(0, "#F5B82E");
        pg.addColorStop(1, "#D97706");
        ctx.fillStyle = pg;
        _roundRect(ctx, 1004 - pw, sy + (stripH - 42) / 2, pw, 42, 21);
        ctx.fill();

        ctx.textAlign = "center";
        ctx.fillStyle = "#071124";
        ctx.fillText(pillTxt, 1004 - pw / 2, sy + stripH / 2 + 7);
      });
    } else {
      ctx.fillStyle = "rgba(12,24,48,0.92)";
      _roundRect(ctx, 52, cardTop, 976, cardH, 22);
      ctx.fill();
      ctx.strokeStyle = "rgba(125,211,252,0.35)";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      // Başlık şeridi
      ctx.save();
      _roundRect(ctx, 52, cardTop, 976, 56, 22);
      ctx.clip();
      ctx.fillStyle = "rgba(56,189,248,0.22)";
      ctx.fillRect(52, cardTop, 976, 56);
      ctx.restore();

      ctx.fillStyle = "#7DD3FC";
      ctx.font = "800 18px Inter, Arial, sans-serif";
      ctx.textAlign = "left";
      ctx.fillText("BİLGİ ALANI", 82, cardTop + 35);
      ctx.textAlign = "right";
      ctx.fillText("RESMİ DETAY", 998, cardTop + 35);

      const rows = SS.form.rows.slice(0, 5);
      const bodyH = cardH - 56;
      const step = bodyH / Math.max(1, rows.length);
      rows.forEach((r, idx) => {
        const ry = cardTop + 56 + step * idx + step / 2;
        ctx.strokeStyle = "rgba(255,255,255,0.08)";
        ctx.beginPath();
        ctx.moveTo(52, cardTop + 56 + step * idx);
        ctx.lineTo(1028, cardTop + 56 + step * idx);
        ctx.stroke();

        ctx.textAlign = "left";
        ctx.fillStyle = "#CBD5E1";
        ctx.font = "700 20px Inter, Arial, sans-serif";
        ctx.fillText(String(r.label || "").slice(0, 26), 82, ry + 7);

        ctx.textAlign = "right";
        ctx.fillStyle = "#FDE68A";
        ctx.font = "800 21px Inter, Arial, sans-serif";
        ctx.fillText(String(r.value || "").slice(0, 38), 998, ry + 7, 520);
      });
    }

    // Alt CTA & Teyit Mührü Footer Barı
    ctx.textAlign = "center";
    ctx.fillStyle = "#FDE68A";
    ctx.font = "800 21px Inter, Arial, sans-serif";
    ctx.fillText(trUpper(SS.form.cta_text).slice(0, 48), 540, 1200);

    // Sol: Domain pill
    ctx.fillStyle = "rgba(255,255,255,0.1)";
    _roundRect(ctx, 52, 1242, 405, 56, 28);
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.35)";
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "800 19px Inter, Arial, sans-serif";
    ctx.fillText("www.kamupersonelrehberiniz.me", 254, 1277);

    // Orta: Resmi Kaynak Teyit Mührü
    ctx.fillStyle = "rgba(34,197,94,0.14)";
    _roundRect(ctx, 474, 1243, 300, 54, 27);
    ctx.fill();
    ctx.strokeStyle = "rgba(34,197,94,0.45)";
    ctx.lineWidth = 1.2;
    ctx.stroke();
    ctx.fillStyle = "#86EFAC";
    ctx.font = "800 16px Inter, Arial, sans-serif";
    ctx.fillText("✓ T.C. Resmi Kaynak Teyitli", 624, 1276);

    // Sağ: Kaydet & Paylaş
    ctx.fillStyle = "rgba(245,184,46,0.16)";
    _roundRect(ctx, 790, 1243, 238, 54, 27);
    ctx.fill();
    ctx.strokeStyle = "rgba(245,184,46,0.45)";
    ctx.stroke();
    ctx.fillStyle = "#FCD34D";
    ctx.font = "700 17px Inter, Arial, sans-serif";
    ctx.fillText("🔖 Kaydet & Paylaş", 909, 1276);

    const a = document.createElement("a");
    a.download = `kpr-instagram-1080x1350-${Date.now()}.jpg`;
    a.href = canvas.toDataURL("image/jpeg", 0.94);
    a.click();
    toast("1080×1350 HD görsel indirildi ✓");
  }

  function copyCaption() {
    const cap = SS.form.caption || "";
    if (!cap) { toast("Kopyalanacak açıklama boş."); return; }
    navigator.clipboard.writeText(cap).then(() => toast("Açıklama kopyalandı ✓"));
  }

  /* =====================================================================
     KUYRUK & ÇAPRAZ REFERANS YARDIMCILARI
     ===================================================================== */
  function _classifyQueueSourceType(q) {
    const st = String(q?.source_type || "").toLowerCase();
    if (st === "job") return "job";
    if (st === "news" || st === "editorial" || st === "raw_news") return "news";
    return "other";
  }

  function _findQueueMatch(tabType, item) {
    if (!item || !SS.queue.length) return null;
    const idStr = String(item.id ?? "");
    const slugStr = String(item.slug ?? "");
    const matches = SS.queue.filter((q) => {
      const qst = String(q.source_type || "").toLowerCase();
      const qsid = String(q.source_id ?? "");
      if (!qsid) return false;
      if (tabType === "jobs") return qst === "job" && qsid === idStr;
      if (tabType === "editorial") return (qst === "news" || qst === "editorial") && (qsid === slugStr || (idStr && qsid === idStr));
      if (tabType === "raw_news") return (qst === "raw_news" || qst === "news") && ((idStr && qsid === idStr) || (slugStr && qsid === slugStr));
      return false;
    });
    if (!matches.length) return null;
    const active = matches.filter((q) => q.status !== "rejected");
    const pool = active.length ? active : matches;
    return pool.slice().sort((a, b) => (Number(b.id) || 0) - (Number(a.id) || 0))[0];
  }

  function _normalizeEnqueueSourceType(srcType) {
    return srcType || "custom";
  }

  async function _enqueueFormObject(formObj, immediate = false) {
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) {
      toast("Kuyruğa eklemek için yukarıdan Yönetici Google oturumunuzu bağlayın.");
      return false;
    }
    const algo = computeClientAlgoScore(formObj);
    const waitMin = Number(SS.config.approval_wait_minutes) || 30;
    const mappedType = _normalizeEnqueueSourceType(formObj.source_type);
    const payloadJson = {
      top_badge: formObj.top_badge,
      top_right_tag: formObj.top_right_tag,
      institution_chip: formObj.institution_chip,
      rows: formObj.rows,
      cta_text: formObj.cta_text,
      photo_url: formObj.photo_url || ""
    };
    if (formObj.portal_link) payloadJson.portal_link = formObj.portal_link;
    await root.KPRFirebase.patronCallRpc("rpc_patron_social_enqueue", {
      p_item: {
        source_type: mappedType,
        source_id: String(formObj.source_id || ""),
        template_type: formObj.template_type,
        institution_slug: formObj.institution_slug,
        title: formObj.headline,
        subtitle: formObj.subheadline,
        payload_json: payloadJson,
        caption: formObj.caption,
        image_url: "",
        algo_score: algo.score,
        status: immediate ? "approved" : "pending_approval",
        wait_minutes: waitMin
      }
    });
    toast(immediate ? "Gönderi anında onaylı olarak kuyruğa alındı ✓" : `${waitMin} dk onay kuyruğuna eklendi ✓`);
    await loadQueue();
    return true;
  }

  async function enqueuePost(immediate = false) {
    try {
      await _enqueueFormObject(SS.form, immediate);
    } catch (e) {
      toast("Kuyruk hatası: " + (e.message || e));
    }
  }

  async function loadQueue() {
    updateSocialAuthBar();
    const tbody = document.getElementById("ss-queue-tbody");
    await _fetchHealthJsonFiles();
    renderHealthTables();

    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) {
      if (tbody) tbody.innerHTML = '<tr><td colspan="6" style="color:var(--text-3);">Onay kuyruğunu görmek için yukarıdan Yönetici Google oturumunuzu bağlayın.</td></tr>';
      renderAutopilotBanner();
      renderQueueFilterPills();
      renderKpiStrip();
      renderExplorer();
      return;
    }
    try {
      const res = await root.KPRFirebase.patronCallRpc("rpc_patron_social_list", { p_limit: 40 });
      SS.queue = (res && res.queue) || [];
      if (res && res.config && Object.keys(res.config).length) {
        SS.config = Object.assign({}, SS.config, res.config);
      }
      renderConfigUI();
      renderAutopilotBanner();
      renderQueueTable();
      renderKpiStrip();
      renderExplorer();
      await loadChannelSettings();
    } catch (e) {
      if (tbody) tbody.innerHTML = `<tr><td colspan="6" style="color:var(--err);">Kuyruk yüklenemedi: ${escHtml(e.message)}</td></tr>`;
    }
  }

  /* =====================================================================
     ÜST 5 KPI KOMUTA ŞERİDİ (#ss-kpi-strip)
     ===================================================================== */
  function renderKpiStrip() {
    const setTxt = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
    const countBySource = (list) => {
      let jobs = 0, news = 0, other = 0;
      list.forEach((q) => {
        const cls = _classifyQueueSourceType(q);
        if (cls === "job") jobs++;
        else if (cls === "news") news++;
        else other++;
      });
      return { total: list.length, jobs, news, other };
    };
    const fmtBreakdown = (b) => {
      let s = `${b.jobs} İlan • ${b.news} Haber`;
      if (b.other > 0) s += ` • ${b.other} Özel`;
      return s;
    };

    const pending = countBySource(SS.queue.filter((q) => q.status === "pending_approval"));
    const approved = countBySource(SS.queue.filter((q) => q.status === "approved"));
    const publishedCnt = SS.queue.filter((q) => q.status === "published").length;
    const pausedCnt = SS.queue.filter((q) => q.status === "paused").length;
    const failedCnt = SS.queue.filter((q) => q.status === "failed").length;

    setTxt("ss-kpi-pending-val", pending.total.toLocaleString("tr-TR"));
    setTxt("ss-kpi-pending-sub", fmtBreakdown(pending));

    setTxt("ss-kpi-approved-val", approved.total.toLocaleString("tr-TR"));
    setTxt("ss-kpi-approved-sub", fmtBreakdown(approved));

    setTxt("ss-kpi-pub-val", publishedCnt.toLocaleString("tr-TR"));
    setTxt("ss-kpi-pub-sub", `${pausedCnt} Duraklatıldı • ${failedCnt} Hata`);

    // Çekilen İlan Havuzu & Henüz Paylaşılmamış
    const queuedJobIds = new Set(
      SS.queue
        .filter((q) => q.status !== "rejected" && String(q.source_type || "").toLowerCase() === "job" && q.source_id)
        .map((q) => String(q.source_id))
    );
    const unsharedJobs = SS.jobs.filter((j) => !queuedJobIds.has(String(j.id))).length;
    setTxt("ss-kpi-pool-val", SS.jobs.length.toLocaleString("tr-TR"));
    setTxt("ss-kpi-pool-sub", `${unsharedJobs.toLocaleString("tr-TR")} Henüz Paylaşılmamış`);

    // Haber & Kaynak Sağlığı
    setTxt("ss-kpi-health-val", `${SS.news.length} AI Haber / ${SS.rawNews.length} Ham Haber`);
    const jobSources = SS.scraperHealth?.sources || [];
    const jobOk = jobSources.filter((s) => s.status === "ok").length;
    const jobTot = jobSources.length || SS.scraperHealth?.total_sources || 8;
    const newsSources = SS.newsScraperHealth?.sources || [];
    const newsOk = newsSources.filter((s) => s.status === "ok").length;
    const newsTot = newsSources.length || SS.newsScraperHealth?.total_sources || 0;
    const newsHealthStr = newsTot > 0 ? `${newsOk}/${newsTot} ✓` : "Bekleniyor";
    setTxt("ss-kpi-health-sub", `İlan: ${jobSources.length ? jobOk : "-"}/${jobTot} ✓ • Haber: ${newsHealthStr}`);
  }

  /* =====================================================================
     ÇEKİLEN VERİLER GEZGİNİ (TARİHE GÖRE SIRALI İLAN & HABER HAVUZU)
     ===================================================================== */
  function _getActiveExplorerRawList() {
    if (SS.explorerTab === "jobs") return SS.jobs;
    if (SS.explorerTab === "editorial") return SS.news;
    if (SS.explorerTab === "raw_news") return SS.rawNews;
    return [];
  }

  function populateExplorerSourceFilter() {
    const sel = document.getElementById("ss-exp-source");
    if (!sel) return;
    const prev = sel.value;
    const items = _getActiveExplorerRawList();
    const sources = Array.from(new Set(items.map((x) => String(x.source_name || "").trim()).filter(Boolean))).sort((a, b) =>
      a.localeCompare(b, "tr-TR")
    );
    sel.innerHTML =
      '<option value="">Tüm Kaynaklar</option>' +
      sources.map((s) => `<option value="${escHtml(s)}">${escHtml(s)}</option>`).join("");
    if (prev && sources.includes(prev)) sel.value = prev;
    else sel.value = "";
  }

  function setExplorerTab(tab) {
    SS.explorerTab = tab || "jobs";
    SS.explorerLimit = 25;
    document.querySelectorAll("[data-ss-exptab]").forEach((btn) => {
      const isAct = btn.getAttribute("data-ss-exptab") === SS.explorerTab;
      btn.classList.toggle("btn-white", isAct);
      btn.classList.toggle("btn-outline", !isAct);
    });
    const isHealth = SS.explorerTab === "health";
    const ctrl = document.getElementById("ss-exp-controls");
    const tblWrap = document.getElementById("ss-exp-table-wrap");
    const hWrap = document.getElementById("ss-exp-health-wrap");
    if (ctrl) ctrl.style.display = isHealth ? "none" : "grid";
    if (tblWrap) tblWrap.style.display = isHealth ? "none" : "block";
    if (hWrap) hWrap.style.display = isHealth ? "block" : "none";

    if (!isHealth) {
      populateExplorerSourceFilter();
      renderExplorer();
    } else {
      renderHealthTables();
    }
  }

  function onExplorerFilterChange() {
    SS.explorerLimit = 25;
    renderExplorer();
  }

  function showMoreExplorer(delta) {
    SS.explorerLimit = delta === Infinity ? Infinity : SS.explorerLimit + Number(delta || 25);
    renderExplorer();
  }

  function _renderQueueStatusBadge(qMatch) {
    if (!qMatch || qMatch.status === "rejected") {
      return '<span class="badge">Paylaşılmadı</span>';
    }
    const idTag = `#${escHtml(qMatch.id)}`;
    if (qMatch.status === "published") return `<span class="badge badge-ok">Yayında ✓ (${idTag})</span>`;
    if (qMatch.status === "approved") return `<span class="badge badge-ok">Onaylı (${idTag})</span>`;
    if (qMatch.status === "pending_approval") return `<span class="badge badge-warn">Onay Bekliyor (${idTag})</span>`;
    if (qMatch.status === "paused") return `<span class="badge badge-warn">Duraklatıldı (${idTag})</span>`;
    if (qMatch.status === "failed") return `<span class="badge badge-err">Hata (${idTag})</span>`;
    return `<span class="badge">${escHtml(qMatch.status)} (${idTag})</span>`;
  }

  function renderExplorer() {
    const cntJobs = document.getElementById("ss-exp-cnt-jobs");
    const cntEd = document.getElementById("ss-exp-cnt-editorial");
    const cntRaw = document.getElementById("ss-exp-cnt-raw");
    if (cntJobs) cntJobs.textContent = SS.jobs.length;
    if (cntEd) cntEd.textContent = SS.news.length;
    if (cntRaw) cntRaw.textContent = SS.rawNews.length;

    if (SS.explorerTab === "health") return;

    const tbody = document.getElementById("ss-exp-tbody");
    const infoEl = document.getElementById("ss-exp-count-info");
    const moreBtn = document.getElementById("ss-exp-more-btn");
    const allBtn = document.getElementById("ss-exp-all-btn");
    if (!tbody) return;

    const query = trLower((document.getElementById("ss-exp-search")?.value || "").trim());
    const sortMode = document.getElementById("ss-exp-sort")?.value || "date_desc";
    const srcFilter = document.getElementById("ss-exp-source")?.value || "";
    const pubFilter = document.getElementById("ss-exp-pubfilter")?.value || "all";

    const rawList = _getActiveExplorerRawList();
    let list = rawList.filter((item) => {
      if (srcFilter && String(item.source_name || "").trim() !== srcFilter) return false;
      if (query) {
        const hay = trLower(
          [
            item.institution,
            item.title,
            item.headline,
            item.position,
            item.summary,
            item.excerpt,
            item.source_name,
            item.city,
            item.category_label
          ].join(" ")
        );
        if (!hay.includes(query)) return false;
      }
      if (pubFilter !== "all") {
        const qm = _findQueueMatch(SS.explorerTab, item);
        const st = qm && qm.status !== "rejected" ? qm.status : "unshared";
        if (pubFilter === "unshared" && st !== "unshared") return false;
        if (pubFilter === "published" && st !== "published") return false;
        if (pubFilter === "queued" && !["pending_approval", "approved", "paused", "failed"].includes(st)) return false;
      }
      return true;
    });

    list = list.slice().sort((a, b) => {
      if (sortMode === "deadline_asc") {
        const da = _getDeadlineTs(a);
        const db = _getDeadlineTs(b);
        if (da !== db) return da - db;
        return _compareNewestFirst(a, b, SS.explorerTab);
      }
      if (sortMode === "quota_desc") {
        const qa = Number(a.total_positions) || 0;
        const qb = Number(b.total_positions) || 0;
        if (qb !== qa) return qb - qa;
        return _compareNewestFirst(a, b, SS.explorerTab);
      }
      return _compareNewestFirst(a, b, SS.explorerTab);
    });

    const totalCount = list.length;
    const limit = SS.explorerLimit === Infinity ? totalCount : Math.min(totalCount, SS.explorerLimit);
    const visible = list.slice(0, limit);

    if (infoEl) infoEl.textContent = `${visible.length.toLocaleString("tr-TR")} / ${totalCount.toLocaleString("tr-TR")} kayıt gösteriliyor`;
    if (moreBtn) moreBtn.style.display = limit < totalCount ? "inline-flex" : "none";
    if (allBtn) allBtn.style.display = limit < totalCount ? "inline-flex" : "none";

    if (!visible.length) {
      tbody.innerHTML = '<tr><td colspan="6" style="color:var(--text-3);">Filtreye uyan kayıt bulunamadı.</td></tr>';
      return;
    }

    tbody.innerHTML = visible
      .map((item) => {
        const isJob = SS.explorerTab === "jobs";
        const isEd = SS.explorerTab === "editorial";
        const itemId = isEd ? String(item.slug || item.id || "") : String(item.id || "");
        const dateDisp = _formatDateDisplay(item, SS.explorerTab);
        const dateHtml = isJob
          ? `<div class="mono" style="font-size:12px;">${escHtml(dateDisp)}</div><div style="margin-top:3px;"><span class="badge" style="font-size:10.5px;padding:1px 6px;">Son: ${escHtml(item.end_date_str || "Kılavuz")}</span></div>`
          : `<div class="mono" style="font-size:12px;">${escHtml(dateDisp)}</div>`;

        const instName = item.institution || "Resmi Kurum";
        const titleRaw = isJob ? (item.title || item.position || instName) : (item.headline || item.title || "");
        const subRaw = isJob ? (item.position || item.city || "") : (item.excerpt || item.summary || "");
        const extUrl = safeUrl(item.source_url);
        const portalUrl = isJob && item.id
          ? `/?ilan=${encodeURIComponent(item.id)}`
          : (isEd && item.slug ? `/haber/${encodeURIComponent(item.slug)}/` : extUrl);
        const primaryHref = portalUrl || extUrl;
        const titleHtml = primaryHref
          ? `<a href="${escHtml(primaryHref)}" target="_blank" rel="noopener noreferrer" style="color:var(--text-2);text-decoration:underline;text-underline-offset:3px;">${escHtml(titleRaw.slice(0, 88))}</a>`
          : `<span>${escHtml(titleRaw.slice(0, 88))}</span>`;
        const extBadge = extUrl && extUrl !== primaryHref
          ? ` <a href="${escHtml(extUrl)}" target="_blank" rel="noopener noreferrer" class="badge" style="font-size:10px;padding:1px 5px;" title="Resmi Kaynak">Kaynak ↗</a>`
          : "";

        let col3Html = "";
        if (isJob) {
          const q = Number(item.total_positions) || 0;
          col3Html = q > 0
            ? `<span class="badge badge-ok">${q.toLocaleString("tr-TR")} Kişi</span>`
            : `<span class="badge">${escHtml((item.quota_display || item.category || "İlan").slice(0, 26))}</span>`;
        } else {
          col3Html = `<span class="badge">${escHtml((item.category_label || item.category || "Haber").slice(0, 26))}</span>`;
        }

        const qMatch = _findQueueMatch(SS.explorerTab, item);
        const statusHtml = _renderQueueStatusBadge(qMatch);

        return (
          `<tr>` +
            `<td style="white-space:nowrap;">${dateHtml}</td>` +
            `<td>` +
              `<div style="font-weight:700;color:var(--text);">${escHtml(instName)}</div>` +
              `<div style="font-size:12.5px;margin-top:2px;">${titleHtml}${extBadge}</div>` +
              (subRaw ? `<div style="font-size:11px;color:var(--text-3);margin-top:2px;">${escHtml(String(subRaw).slice(0, 96))}</div>` : "") +
            `</td>` +
            `<td>${col3Html}</td>` +
            `<td style="font-size:12px;color:var(--text-2);">${escHtml(item.source_name || "Resmi Kaynak")}</td>` +
            `<td>${statusHtml}</td>` +
            `<td style="text-align:right;white-space:nowrap;">` +
              `<button type="button" class="btn-outline btn-sm" data-exp-action="open" data-exp-type="${escHtml(SS.explorerTab)}" data-exp-id="${escHtml(itemId)}">Stüdyoda Aç</button> ` +
              `<button type="button" class="btn-white btn-sm" data-exp-action="enqueue" data-exp-type="${escHtml(SS.explorerTab)}" data-exp-id="${escHtml(itemId)}">+ Kuyruğa Al</button>` +
            `</td>` +
          `</tr>`
        );
      })
      .join("");
  }

  function _findExplorerItem(tabType, itemId) {
    const idStr = String(itemId ?? "");
    if (tabType === "jobs") return SS.jobs.find((j) => String(j.id) === idStr) || null;
    if (tabType === "editorial") return SS.news.find((n) => String(n.slug || n.id) === idStr) || null;
    if (tabType === "raw_news") return SS.rawNews.find((n) => String(n.id) === idStr) || null;
    return null;
  }

  function openInStudio(tabType, itemId) {
    const item = _findExplorerItem(tabType, itemId);
    if (!item) { toast("Kayıt bulunamadı."); return; }
    const candSel = document.getElementById("ss-candidate-sel");
    if (tabType === "jobs") {
      applyJobToStudio(item);
      if (candSel) candSel.value = "job:" + item.id;
    } else if (tabType === "editorial") {
      applyNewsToStudio(item, false);
      if (candSel) candSel.value = "news:" + (item.slug || item.id);
    } else if (tabType === "raw_news") {
      applyNewsToStudio(item, true);
      if (candSel) candSel.value = "";
    }
    const edSec = document.getElementById("ss-studio-editor-section");
    if (edSec) edSec.scrollIntoView({ behavior: "smooth", block: "start" });
    toast("Kayıt Stüdyo editörüne yüklendi ✓");
  }

  async function quickEnqueueFromExplorer(tabType, itemId) {
    const item = _findExplorerItem(tabType, itemId);
    if (!item) { toast("Kayıt bulunamadı."); return; }
    const formObj = tabType === "jobs"
      ? _buildStudioDataFromJob(item)
      : _buildStudioDataFromNews(item, tabType === "raw_news");
    try {
      await _enqueueFormObject(formObj, false);
    } catch (e) {
      toast("Kuyruğa ekleme hatası: " + (e.message || e));
    }
  }

  function _renderHealthStatusBadge(status) {
    const st = trLower(status);
    if (st === "ok") return '<span class="badge badge-ok">✓ Aktif</span>';
    if (st === "empty" || st === "bos" || st === "boş") return '<span class="badge badge-warn">⚠ Boş</span>';
    if (st === "blocked_waf" || st === "waf" || st === "blocked" || st.includes("waf")) return '<span class="badge badge-err">🛑 WAF</span>';
    return '<span class="badge badge-err">✕ Hata</span>';
  }

  function _renderHealthTableInto(tbodyId, tsId, data, emptyMsg) {
    const tbody = document.getElementById(tbodyId);
    const tsEl = document.getElementById(tsId);
    if (tsEl) {
      tsEl.textContent = data?.generated_at ? new Date(data.generated_at).toLocaleString("tr-TR") : "—";
    }
    if (!tbody) return;
    const sources = data?.sources || [];
    if (!sources.length) {
      tbody.innerHTML = `<tr><td colspan="6" style="color:var(--text-3);">${escHtml(emptyMsg)}</td></tr>`;
      return;
    }
    tbody.innerHTML = sources
      .map((s) => {
        const note = s.error || s.note || "—";
        const addedVal = s.added ?? s.saved ?? 0;
        const dupVal = s.duplicates ?? "—";
        return (
          `<tr>` +
            `<td style="font-weight:600;">${escHtml(s.source_name || "-")}</td>` +
            `<td>${_renderHealthStatusBadge(s.status)}</td>` +
            `<td class="mono" style="text-align:right;">${escHtml(s.found ?? 0)}</td>` +
            `<td class="mono" style="text-align:right;">${escHtml(addedVal)}</td>` +
            `<td class="mono" style="text-align:right;">${escHtml(dupVal)}</td>` +
            `<td style="font-size:11.5px;color:${s.error ? "var(--err)" : "var(--text-3)"};">${escHtml(String(note).slice(0, 72))}</td>` +
          `</tr>`
        );
      })
      .join("");
  }

  function renderHealthTables() {
    _renderHealthTableInto(
      "ss-health-jobs-tbody",
      "ss-health-jobs-ts",
      SS.scraperHealth,
      "İlan tarama raporu (scraper_health.json) henüz oluşmadı."
    );
    _renderHealthTableInto(
      "ss-health-news-tbody",
      "ss-health-news-ts",
      SS.newsScraperHealth,
      "Haber tarama raporu (news_scraper_health.json) henüz oluşmadı — Manuel Haber Taraması çalıştırıldığında dolacaktır."
    );
  }

  /* =====================================================================
     OTOPİLOT BANNER & AYARLAR
     ===================================================================== */
  function renderAutopilotBanner() {
    const card = document.getElementById("ss-killswitch-card");
    const badge = document.getElementById("ss-autopilot-pill");
    const sbBadge = document.getElementById("sb-social-badge");
    const desc = document.getElementById("ss-autopilot-status-desc");
    const stopBtn = document.getElementById("ss-btn-kill");
    const startBtn = document.getElementById("ss-btn-resume");
    if (!card || !badge) return;

    const isKill = Boolean(SS.config.emergency_stopped);
    const isOn = Boolean(SS.config.enabled) && !isKill;

    if (isKill) {
      card.style.borderColor = "rgba(239,68,68,0.6)";
      badge.className = "badge badge-err";
      badge.textContent = "🔴 ACİL DURDURMA (KILL SWITCH) AKTİF";
      if (sbBadge) sbBadge.textContent = "KİLİTLİ";
      if (desc) desc.textContent = SS.config.pause_reason || "Tüm otomatik yayınlar ve kuyruk kalemleri acil durum kilidiyle durduruldu.";
      if (stopBtn) stopBtn.style.display = "none";
      if (startBtn) startBtn.style.display = "inline-flex";
    } else if (!isOn) {
      card.style.borderColor = "rgba(234,179,8,0.45)";
      badge.className = "badge badge-warn";
      badge.textContent = "🟡 OTOPİLOT DURAKLATILDI";
      if (sbBadge) sbBadge.textContent = "DURAK";
      if (desc) desc.textContent = SS.config.pause_reason || "Otomatik paylaşımlar duraklatıldı. Hazır olduğunuzda tek tıkla başlatabilirsiniz.";
      if (stopBtn) stopBtn.style.display = "inline-flex";
      if (startBtn) startBtn.style.display = "inline-flex";
    } else {
      card.style.borderColor = "rgba(34,197,94,0.4)";
      badge.className = "badge badge-ok";
      badge.textContent = "🟢 OTOPİLOT CANLI AKTİF";
      if (sbBadge) sbBadge.textContent = "AKTİF";
      const chList = [];
      if (SS.config.instagram_publish !== false) chList.push("Instagram");
      if (SS.config.facebook_publish) chList.push("Facebook");
      if (SS.config.threads_publish) chList.push("Threads");
      if (SS.config.telegram_channel_publish !== false) chList.push("Telegram");
      const modeLbl = SS.config.mode === "manual_only" ? "Tam Manuel Onay" : `Hibrit ${SS.config.approval_wait_minutes || 30} Dk Onay`;
      if (desc) desc.textContent = `Aktif kanallar: ${chList.join(" + ") || "Yok"} • Mod: ${modeLbl} • Pik Saatler (TSİ): 10:00, 15:00, 20:00`;
      if (stopBtn) stopBtn.style.display = "inline-flex";
      if (startBtn) startBtn.style.display = "none";
    }
  }

  function renderConfigUI() {
    const setChk = (id, v) => { const el = document.getElementById(id); if (el) el.checked = Boolean(v); };
    const setVal = (id, v) => { const el = document.getElementById(id); if (el) el.value = String(v); };
    setChk("ss-cfg-enabled", SS.config.enabled && !SS.config.emergency_stopped);
    setVal("ss-cfg-mode", SS.config.mode || "hybrid_30m");
    setVal("ss-cfg-wait", SS.config.approval_wait_minutes || 30);
    setChk("ss-cfg-ig", SS.config.instagram_publish !== false);
    setChk("ss-cfg-ig-comment", SS.config.instagram_first_comment !== false);
    setChk("ss-cfg-ig-dm-cta", Boolean(SS.config.instagram_dm_cta));
    setChk("ss-cfg-fb", Boolean(SS.config.facebook_publish));
    setChk("ss-cfg-threads", Boolean(SS.config.threads_publish));
    setChk("ss-cfg-tg-channel", SS.config.telegram_channel_publish !== false);
    setChk("ss-cfg-tg", SS.config.telegram_preview !== false);
  }

  async function saveConfig() {
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) {
      toast("Ayar kaydetmek için yönetici Google oturumu gerekli.");
      return;
    }
    const enabledVal = Boolean(document.getElementById("ss-cfg-enabled")?.checked);
    const cfg = {
      enabled: enabledVal,
      emergency_stopped: enabledVal ? false : Boolean(SS.config.emergency_stopped),
      pause_reason: enabledVal ? "" : (SS.config.pause_reason || "Patron tarafından manuel duraklatıldı"),
      mode: document.getElementById("ss-cfg-mode")?.value || "hybrid_30m",
      approval_wait_minutes: Math.max(5, Math.min(1440, parseInt(document.getElementById("ss-cfg-wait")?.value || "30", 10) || 30)),
      peak_hours_tsi: ["10:00", "15:00", "20:00"],
      instagram_publish: Boolean(document.getElementById("ss-cfg-ig")?.checked),
      instagram_first_comment: Boolean(document.getElementById("ss-cfg-ig-comment")?.checked),
      instagram_dm_cta: Boolean(document.getElementById("ss-cfg-ig-dm-cta")?.checked),
      facebook_publish: Boolean(document.getElementById("ss-cfg-fb")?.checked),
      threads_publish: Boolean(document.getElementById("ss-cfg-threads")?.checked),
      telegram_channel_publish: Boolean(document.getElementById("ss-cfg-tg-channel")?.checked),
      telegram_preview: Boolean(document.getElementById("ss-cfg-tg")?.checked),
      channel: "multi_channel"
    };
    try {
      await root.KPRFirebase.patronCallRpc("rpc_patron_social_config_set", { p_config: cfg });
      if (enabledVal) {
        await root.KPRFirebase.patronCallRpc("rpc_patron_social_decide", { p_queue_id: 0, p_action: "resume_autopilot" });
      }
      SS.config = cfg;
      renderAutopilotBanner();
      toast("Otopilot & kanal ayarları kaydedildi ✓");
    } catch (e) {
      toast("Ayar kayıt hatası: " + e.message);
    }
  }

  async function emergencyStop() {
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) {
      toast("Acil Durdurma için yönetici Google oturumunuzu bağlayın.");
      return;
    }
    if (!confirm("🛑 ACİL DURDURMA (KILL SWITCH)\n\nSosyal medya otopilotu anında kapatılacak ve kuyruktaki tüm bekleyen/onaylı gönderiler duraklatılacak. Onaylıyor musunuz?")) {
      return;
    }
    try {
      const res = await root.KPRFirebase.patronCallRpc("rpc_patron_social_decide", {
        p_queue_id: 0,
        p_action: "emergency_stop_all"
      });
      toast(`🛑 ACİL DURDURMA DEVREDE! (${res?.paused_queue_count || 0} bekleyen gönderi duraklatıldı)`);
      await loadQueue();
    } catch (e) {
      toast("Acil durdurma hatası: " + e.message);
    }
  }

  async function resumeAutopilot() {
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) {
      toast("Otopilotu başlatmak için yönetici Google oturumunuzu bağlayın.");
      return;
    }
    try {
      await root.KPRFirebase.patronCallRpc("rpc_patron_social_decide", {
        p_queue_id: 0,
        p_action: "resume_autopilot"
      });
      toast("🟢 Sosyal Medya Otopilotu yeniden aktifleştirildi ✓");
      await loadQueue();
    } catch (e) {
      toast("Başlatma hatası: " + e.message);
    }
  }

  /* =====================================================================
     KUYRUK FİLTRE SAYAÇLARI & TABLOSU
     ===================================================================== */
  function setQueueFilter(flt) {
    SS.queueFilter = flt || "all";
    document.querySelectorAll("[data-ss-qflt]").forEach((btn) => {
      btn.classList.toggle("btn-white", btn.getAttribute("data-ss-qflt") === SS.queueFilter);
      btn.classList.toggle("btn-outline", btn.getAttribute("data-ss-qflt") !== SS.queueFilter);
    });
    renderQueueTable();
  }

  function renderQueueFilterPills() {
    const pendingList = SS.queue.filter((q) => q.status === "pending_approval");
    let pJobs = 0, pNews = 0;
    pendingList.forEach((q) => {
      const cls = _classifyQueueSourceType(q);
      if (cls === "job") pJobs++;
      else if (cls === "news") pNews++;
    });
    const labels = {
      all: `Tümü (${SS.queue.length})`,
      pending_approval: `Onay Bekleyen (${pJobs} İlan / ${pNews} Haber)`,
      approved: `Onaylı (${SS.queue.filter((q) => q.status === "approved").length})`,
      paused: `Duraklatıldı (${SS.queue.filter((q) => q.status === "paused").length})`,
      published: `Yayında (${SS.queue.filter((q) => q.status === "published").length})`,
      failed: `Hatalı (${SS.queue.filter((q) => q.status === "failed").length})`
    };
    document.querySelectorAll("[data-ss-qflt]").forEach((btn) => {
      const key = btn.getAttribute("data-ss-qflt");
      if (Object.prototype.hasOwnProperty.call(labels, key)) {
        btn.textContent = labels[key];
      }
    });
  }

  function _renderChannelChips(q) {
    const ch = q.channels_json || {};
    const parts = [];
    if (q.instagram_media_id || ch.instagram?.ok) parts.push('<span class="badge badge-ok" style="font-size:10px;padding:1px 6px;">IG ✓</span>');
    else if (ch.instagram && ch.instagram.ok === false) parts.push('<span class="badge badge-err" style="font-size:10px;padding:1px 6px;">IG ✕</span>');
    if (q.facebook_post_id || ch.facebook?.ok) parts.push('<span class="badge badge-ok" style="font-size:10px;padding:1px 6px;">FB ✓</span>');
    else if (ch.facebook && ch.facebook.ok === false) parts.push('<span class="badge badge-err" style="font-size:10px;padding:1px 6px;">FB ✕</span>');
    if (ch.threads?.ok) parts.push('<span class="badge badge-ok" style="font-size:10px;padding:1px 6px;">TH ✓</span>');
    else if (ch.threads && ch.threads.ok === false) parts.push('<span class="badge badge-err" style="font-size:10px;padding:1px 6px;">TH ✕</span>');
    if (q.telegram_message_id || ch.telegram?.ok) parts.push('<span class="badge badge-ok" style="font-size:10px;padding:1px 6px;">TG ✓</span>');
    else if (ch.telegram && ch.telegram.ok === false) parts.push('<span class="badge badge-err" style="font-size:10px;padding:1px 6px;">TG ✕</span>');
    return parts.length ? parts.join(" ") : '<span style="font-size:11px;color:var(--text-3);">—</span>';
  }

  function renderQueueTable() {
    renderQueueFilterPills();
    const tbody = document.getElementById("ss-queue-tbody");
    if (!tbody) return;
    const filtered = SS.queue.filter((q) => SS.queueFilter === "all" || q.status === SS.queueFilter);
    if (!filtered.length) {
      tbody.innerHTML = '<tr><td colspan="6" style="color:var(--text-3);">Bu filtrede kuyruk kaydı bulunmuyor.</td></tr>';
      return;
    }
    const now = Date.now();
    tbody.innerHTML = filtered
      .map((q) => {
        let cls = "badge-warn", stLbl = q.status;
        if (q.status === "published") { cls = "badge-ok"; stLbl = "Yayında ✓"; }
        else if (q.status === "approved") { cls = "badge-ok"; stLbl = "Onaylı (Hazır)"; }
        else if (q.status === "paused") { cls = "badge-warn"; stLbl = "Duraklatıldı"; }
        else if (q.status === "rejected") { cls = "badge-err"; stLbl = "İptal Edildi"; }
        else if (q.status === "failed") { cls = "badge-err"; stLbl = "Hata"; }
        else if (q.status === "pending_approval") {
          const leftMin = q.auto_publish_at ? Math.max(0, Math.round((new Date(q.auto_publish_at).getTime() - now) / 60000)) : 30;
          stLbl = SS.config.mode === "manual_only" ? "Manuel Onay Bekliyor" : `Onay Bekliyor (${leftMin} dk)`;
        }
        const canApprove = ["pending_approval", "failed", "paused"].includes(q.status);
        const canPause = ["pending_approval", "approved"].includes(q.status);
        const canPublishNow = ["pending_approval", "approved", "failed"].includes(q.status);
        const qImg = safeUrl(q.image_url);
        const thumbHtml = qImg
          ? `<a href="${escHtml(qImg)}" target="_blank" rel="noopener noreferrer" style="flex-shrink:0;"><img src="${escHtml(qImg)}" alt="" style="width:36px;height:45px;object-fit:cover;border-radius:5px;border:1px solid var(--border);display:block;"></a>`
          : `<div style="width:36px;height:45px;border-radius:5px;border:1px dashed var(--border);display:flex;align-items:center;justify-content:center;font-size:10px;color:var(--text-3);flex-shrink:0;">HD</div>`;
        const qIdNum = Number(q.id) || 0;
        return (
          `<tr>` +
            `<td><div style="display:flex;align-items:center;gap:10px;">${thumbHtml}<div><div style="font-weight:600;">#${qIdNum} • ${escHtml((q.title || "").slice(0, 42))}</div><div style="font-size:11px;color:var(--text-3);">${escHtml(q.template_type)} • ${escHtml(q.institution_slug)}</div></div></div></td>` +
            `<td><span class="mono">${escHtml(q.algo_score)}/100</span></td>` +
            `<td><span class="badge ${cls}">${escHtml(stLbl)}</span>${q.error_message ? `<div style="font-size:10.5px;color:var(--err);margin-top:3px;">${escHtml(q.error_message.slice(0, 75))}</div>` : ""}</td>` +
            `<td>${_renderChannelChips(q)}</td>` +
            `<td class="mono" style="font-size:11px;color:var(--text-3);">${q.created_at ? new Date(q.created_at).toLocaleString("tr-TR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : "-"}</td>` +
            `<td style="text-align:right;white-space:nowrap;">` +
              (canApprove ? `<button class="btn-outline btn-sm" onclick="window.KPRSocialStudio.decideQueue(${qIdNum},'approve_now')">Onayla</button> ` : "") +
              (canPublishNow ? `<button class="btn-white btn-sm" onclick="window.KPRSocialStudio.publishQueueNow(${qIdNum})">Şimdi Yayınla</button> ` : "") +
              (canPause ? `<button class="btn-outline btn-sm" onclick="window.KPRSocialStudio.decideQueue(${qIdNum},'pause')">Duraklat</button> ` : "") +
              (q.status !== "published" ? `<button class="btn-outline btn-sm" onclick="window.KPRSocialStudio.editQueueCaption(${qIdNum})">Metin</button> ` : "") +
              (q.status === "pending_approval" ? `<button class="btn-outline btn-sm" onclick="window.KPRSocialStudio.decideQueue(${qIdNum},'reject')">İptal</button> ` : "") +
              `<button class="btn-outline btn-sm" onclick="window.KPRSocialStudio.decideQueue(${qIdNum},'delete')">Sil</button>` +
            `</td>` +
          `</tr>`
        );
      })
      .join("");
  }

  async function decideQueue(queueId, action, captionVal = null) {
    try {
      const args = { p_queue_id: queueId, p_action: action };
      if (captionVal !== null) args.p_caption = captionVal;
      await root.KPRFirebase.patronCallRpc("rpc_patron_social_decide", args);
      toast("Kuyruk güncellendi ✓");
      await loadQueue();
    } catch (e) {
      toast("İşlem hatası: " + e.message);
    }
  }

  async function editQueueCaption(queueId) {
    const item = SS.queue.find((x) => Number(x.id) === Number(queueId));
    if (!item) return;
    const updated = prompt("Gönderi açıklamasını (caption) düzenleyin:", item.caption || "");
    if (updated === null) return;
    await decideQueue(queueId, "update_caption", updated);
  }

  async function publishQueueNow(queueId) {
    if (!confirm(`#${queueId} numaralı gönderi onaylanıp bulut ajanı üzerinden aktif kanallarda hemen yayınlansın mı?`)) return;
    await decideQueue(queueId, "approve_now");
    await triggerCloudStudio("publish", true, String(queueId));
  }

  /* =====================================================================
     MANUEL TARAMA & BULUT OPERASYON KOMUTA MERKEZİ (GitHub Actions)
     ===================================================================== */
  function _setOpsStatus(msg, isErr = false) {
    const el = document.getElementById("ss-ops-status");
    if (!el) return;
    el.style.color = isErr ? "var(--err)" : "var(--text-2)";
    el.textContent = msg;
  }

  async function dispatchAutoSync(mode, label) {
    const tok = localStorage.getItem("kpr_gh_token");
    if (!tok) {
      _setOpsStatus("⚠️ Bulut tetikleme için önce Sistem & Ayarlar sekmesinden GitHub PAT bağlayın.", true);
      toast("Önce GitHub Token bağlayın.");
      if (typeof root.switchTabById === "function") root.switchTabById("tab-system");
      return;
    }
    _setOpsStatus(`Bulut ajanı tetikleniyor: ${label || mode}...`);
    try {
      const r = await fetch(`https://api.github.com/repos/${GH_REPO}/actions/workflows/auto_sync_jobs.yml/dispatches`, {
        method: "POST",
        headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json", Accept: "application/vnd.github+json" },
        body: JSON.stringify({ ref: "main", inputs: { mode } })
      });
      if (r.status === 204 || r.ok) {
        _setOpsStatus(`✅ ${label || mode} kuyruğa alındı! Canlı takip tablosu otomatik güncelleniyor...`);
        toast(`${label || mode} başlatıldı ✓`);
        setTimeout(fetchStudioRuns, 3500);
      } else {
        const txt = await r.text();
        throw new Error(`HTTP ${r.status} ${txt.slice(0, 90)}`);
      }
    } catch (e) {
      _setOpsStatus("❌ Tetikleme hatası: " + e.message, true);
      toast("GitHub dispatch hatası.");
    }
  }

  async function triggerCloudStudio(action, force = true, queueId = "") {
    const tok = localStorage.getItem("kpr_gh_token");
    if (!tok) {
      _setOpsStatus("⚠️ Bulut tetikleme için önce Sistem & Ayarlar sekmesinden GitHub PAT bağlayın.", true);
      toast("Önce Sistem & Ayarlar sekmesinden GitHub Token bağlayın.");
      return;
    }
    try {
      const inputs = { action, force: force ? "true" : "false" };
      if (action === "prepare" && SS.form.source_id) {
        inputs.source_type = _normalizeEnqueueSourceType(SS.form.source_type);
        inputs.source_id = SS.form.source_id;
      }
      if (action === "publish" && queueId) {
        inputs.queue_id = String(queueId);
      }
      const r = await fetch(`https://api.github.com/repos/${GH_REPO}/actions/workflows/social_studio_autopilot.yml/dispatches`, {
        method: "POST",
        headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json", Accept: "application/vnd.github+json" },
        body: JSON.stringify({ ref: "main", inputs })
      });
      if (r.status === 204 || r.ok) {
        _setOpsStatus(`✅ Sosyal Medya Stüdyosu (${action}${queueId ? " #" + queueId : ""}) bulutta başlatıldı!`);
        toast(`Sosyal Medya Stüdyosu tetiklendi (${action}) ✓`);
        setTimeout(fetchStudioRuns, 3500);
      } else {
        const txt = await r.text();
        throw new Error(`HTTP ${r.status} ${txt.slice(0, 90)}`);
      }
    } catch (e) {
      _setOpsStatus("❌ Sosyal Stüdyo dispatch hatası: " + e.message, true);
      toast("GitHub dispatch hatası: " + e.message);
    }
  }

  async function fetchStudioRuns() {
    const tbody = document.getElementById("ss-gh-runs-tbody");
    if (!tbody) return;
    const tok = localStorage.getItem("kpr_gh_token");
    const hdr = { Accept: "application/vnd.github+json" };
    if (tok) hdr.Authorization = "Bearer " + tok;
    try {
      const r = await fetch(`https://api.github.com/repos/${GH_REPO}/actions/runs?per_page=6`, {
        headers: hdr
      });
      if (!r.ok) {
        if (!tok && (r.status === 404 || r.status === 403)) {
          tbody.innerHTML = '<tr><td colspan="4" style="color:var(--text-3);">Canlı çalışma geçmişi ve tetikleme için <button class="btn-outline btn-sm" style="margin-left:6px;" onclick="switchTabById(\'tab-system\')">GitHub PAT Bağla</button></td></tr>';
          return;
        }
        throw new Error("HTTP " + r.status);
      }
      const data = await r.json();
      const runs = data.workflow_runs || [];
      let hasActive = false;

      const failDetails = {};
      await Promise.all(
        runs
          .filter((run) => run.status === "completed" && run.conclusion === "failure")
          .slice(0, 3)
          .map(async (run) => {
            try {
              const jr = await fetch(`https://api.github.com/repos/${GH_REPO}/actions/runs/${run.id}/jobs`, {
                headers: hdr
              });
              if (!jr.ok) return;
              const jd = await jr.json();
              const failedSteps = [];
              (jd.jobs || []).forEach((j) => {
                (j.steps || []).forEach((s) => {
                  if (s.conclusion === "failure") failedSteps.push(s.name);
                });
              });
              if (failedSteps.length) failDetails[run.id] = failedSteps.join(" • ");
            } catch (_) {}
          })
      );

      tbody.innerHTML = runs.length
        ? runs
            .map((run) => {
              if (run.status !== "completed") hasActive = true;
              const cls = run.status !== "completed" ? "badge-warn" : (run.conclusion === "success" ? "badge-ok" : "badge-err");
              const lbl = run.status !== "completed" ? (run.status === "queued" ? "Sırada" : "Çalışıyor...") : (run.conclusion === "success" ? "Başarılı" : run.conclusion);
              const dt = new Date(run.created_at).toLocaleString("tr-TR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
              const failNote = failDetails[run.id]
                ? `<div style="font-size:10.5px;color:var(--err);margin-top:3px;">↳ Başarısız adım: ${escHtml(failDetails[run.id].slice(0, 85))}</div>`
                : "";
              const runIdNum = Number(run.id) || 0;
              const rerunBtn = run.status === "completed" && run.conclusion === "failure"
                ? `<button class="btn-outline btn-sm" style="margin-right:4px;" onclick="window.KPRSocialStudio?.rerunWorkflow(${runIdNum})">↻ Tekrar</button>`
                : "";
              const runUrl = safeUrl(run.html_url);
              return `<tr>
                <td><span class="badge ${cls}">${escHtml(lbl)}</span></td>
                <td><div>${escHtml((run.name || run.display_title || "").replace("Kamu Personel Rehberi - ", "").slice(0, 48))}</div>${failNote}</td>
                <td class="mono" style="text-align:right;color:var(--text-3);">${escHtml(dt)}</td>
                <td style="text-align:right;white-space:nowrap;">${rerunBtn}${runUrl ? `<a href="${escHtml(runUrl)}" target="_blank" rel="noopener noreferrer" class="btn-outline btn-sm">Log ↗</a>` : ""}</td>
              </tr>`;
            })
            .join("")
        : '<tr><td colspan="4" style="color:var(--text-3);">Henüz bulut çalışması yok.</td></tr>';

      clearTimeout(SS.ghPollTimer);
      if (hasActive) {
        SS.ghPollTimer = setTimeout(fetchStudioRuns, 12000);
      }
    } catch (e) {
      tbody.innerHTML = `<tr><td colspan="4" style="color:var(--text-3);">Çalışma geçmişi alınamadı (${escHtml(e.message)}).</td></tr>`;
    }
  }

  async function rerunWorkflow(runId) {
    const tok = localStorage.getItem("kpr_gh_token");
    if (!tok) return;
    _setOpsStatus(`#${runId} yeniden çalıştırılıyor...`);
    try {
      const r = await fetch(`https://api.github.com/repos/${GH_REPO}/actions/runs/${runId}/rerun`, {
        method: "POST",
        headers: { Authorization: "Bearer " + tok, Accept: "application/vnd.github+json" }
      });
      if (r.status === 201 || r.ok) {
        _setOpsStatus(`✅ Çalışma #${runId} yeniden sıraya alındı!`);
        toast("Görev yeniden başlatıldı ✓");
        setTimeout(fetchStudioRuns, 3000);
      } else {
        throw new Error("HTTP " + r.status);
      }
    } catch (e) {
      _setOpsStatus("❌ Yeniden başlatma hatası: " + e.message, true);
    }
  }

  function renderLogosShowcase() {
    const wrap = document.getElementById("ss-logos-showcase");
    if (!wrap) return;
    wrap.innerHTML = SS.logos
      .map(
        (l) =>
          `<button type="button" onclick="window.KPRSocialStudio.pickLogo('${escHtml(l.slug)}')" title="${escHtml(l.short_name)}" style="display:flex;flex-direction:column;align-items:center;gap:5px;padding:8px;border:1px solid var(--border);border-radius:10px;background:var(--surface-2);color:var(--text);cursor:pointer;">` +
            `<img src="${escHtml(l.logo_data_uri)}" alt="" style="width:42px;height:42px;border-radius:50%;object-fit:contain;background:#fff;">` +
            `<span style="font-size:10px;font-weight:700;text-align:center;">${escHtml(l.abbr)}</span>` +
          `</button>`
      )
      .join("");
  }

  function pickLogo(slug) {
    SS.form.institution_slug = slug;
    const brand = SS.logos.find((l) => l.slug === slug);
    if (brand) SS.form.institution_chip = brand.short_name;
    syncFormToInputs();
    renderLivePreview();
    toast("Kurum logosu uygulandı ✓");
  }

  /* =====================================================================
     GÜVENLİK KALKANI, META TOKEN ASİSTANI & TELEGRAM WEBHOOK TEMİZLEYİCİ
     ===================================================================== */
  async function loadChannelSettings() {
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) return;
    try {
      const st = await root.KPRFirebase.patronCallRpc("rpc_patron_settings_status");
      if (!st || typeof st !== "object") return;

      const badge = document.getElementById("ss-db-keys-summary");
      if (badge) {
        const igOk = st.INSTAGRAM_ACCESS_TOKEN?.is_set;
        const tgOk = st.TELEGRAM_BOT_TOKEN?.is_set;
        badge.textContent = `IG/Meta Token: ${igOk ? "Kayıtlı (" + st.INSTAGRAM_ACCESS_TOKEN.masked + ")" : "Eksik"} • TG Bot: ${tgOk ? "Kayıtlı (" + st.TELEGRAM_BOT_TOKEN.masked + ")" : "Eksik"}`;
      }

      const secBox = document.getElementById("ss-security-health-bar");
      if (secBox) {
        const sh = st._security_health || {};
        const rlsOk = Boolean(sh.rls_hardened);
        const legLocked = String(st.MANUAL_APPROVAL_REQUIRED?.value || "") === "true";
        const killOn = String(st.SOCIAL_AUTOPILOT_EMERGENCY_STOP?.value || "") === "true";
        secBox.innerHTML =
          `<span class="badge ${rlsOk ? "badge-ok" : "badge-err"}">DB RLS &amp; Yetki: ${rlsOk ? "KİLİTLİ (0 anon)" : "RİSKLİ"}</span> ` +
          `<span class="badge ${legLocked ? "badge-ok" : "badge-warn"}">Eski Otopilot: ${legLocked ? "DEVRE DIŞI ✓" : "AÇIK"}</span> ` +
          `<span class="badge ${killOn ? "badge-err" : "badge-ok"}">Acil Kilidi: ${killOn ? "AKTİF" : "NORMAL"}</span>`;
      }

      const setV = (id, v) => { const el = document.getElementById(id); if (el && v !== undefined) el.value = v || ""; };
      setV("ss-ig-acc-inp", st.INSTAGRAM_ACCOUNT_ID?.value);
      setV("ss-fb-page-inp", st.FACEBOOK_PAGE_ID?.value);
      setV("ss-tg-ch-inp", st.TELEGRAM_CHANNEL_ID?.value);
      setV("ss-tg-adm-inp", st.TELEGRAM_ADMIN_CHAT_ID?.value);
    } catch (e) {
      console.debug("loadChannelSettings:", e);
    }
  }

  async function saveChannelSettings() {
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) {
      toast("Ayar kaydetmek için yönetici Google oturumu gerekli.");
      return;
    }
    const g = (id) => (document.getElementById(id)?.value || "").trim();
    const updates = {
      INSTAGRAM_ACCOUNT_ID: g("ss-ig-acc-inp"),
      FACEBOOK_PAGE_ID: g("ss-fb-page-inp"),
      TELEGRAM_CHANNEL_ID: g("ss-tg-ch-inp"),
      TELEGRAM_ADMIN_CHAT_ID: g("ss-tg-adm-inp")
    };
    const igTok = g("ss-ig-tok-inp");
    const tgTok = g("ss-tg-bot-inp");
    if (igTok) {
      updates.INSTAGRAM_ACCESS_TOKEN = igTok;
      updates.FACEBOOK_ACCESS_TOKEN = igTok;
    }
    if (tgTok) updates.TELEGRAM_BOT_TOKEN = tgTok;

    try {
      const res = await root.KPRFirebase.patronCallRpc("rpc_patron_settings_update", { p_updates: updates });
      toast(`Veritabanı anahtarları güvenli kaydedildi (${res?.updated_count || 0} alan) ✓`);
      const igEl = document.getElementById("ss-ig-tok-inp");
      const tgEl = document.getElementById("ss-tg-bot-inp");
      if (igEl) igEl.value = "";
      if (tgEl) tgEl.value = "";
      await loadChannelSettings();
    } catch (e) {
      toast("Anahtar kayıt hatası: " + e.message);
    }
  }

  async function diagnoseAndDiscoverMeta() {
    const tok = (document.getElementById("ss-ig-tok-inp")?.value || "").trim();
    const out = document.getElementById("ss-meta-diag-out");
    if (!tok) {
      if (out) out.textContent = "Canlı Meta testi için yukarıdaki 'Yeni Instagram / Meta Token' kutusuna belirteci yapıştırın.";
      toast("Önce Meta token yapıştırın.");
      return;
    }
    if (out) out.textContent = "Meta Graph API v19.0 ile belirteç, izinler ve bağlı sayfalar sorgulanıyor...";
    try {
      const [meR, permR, accR] = await Promise.all([
        fetch(`https://graph.facebook.com/v19.0/me?fields=id,name&access_token=${encodeURIComponent(tok)}`),
        fetch(`https://graph.facebook.com/v19.0/me/permissions?access_token=${encodeURIComponent(tok)}`),
        fetch(`https://graph.facebook.com/v19.0/me/accounts?fields=id,name,instagram_business_account{id,username,name}&access_token=${encodeURIComponent(tok)}`)
      ]);
      const meData = await meR.json();
      if (!meR.ok || meData.error) {
        throw new Error(meData?.error?.message || ("HTTP " + meR.status));
      }
      const permData = permR.ok ? await permR.json() : { data: [] };
      const granted = new Set((permData.data || []).filter((p) => p.status === "granted").map((p) => p.permission));
      const accData = accR.ok ? await accR.json() : { data: [] };
      const pages = accData.data || [];
      let igFound = null;
      pages.forEach((p) => {
        if (!igFound && p.instagram_business_account) {
          igFound = { page_id: p.id, page_name: p.name, ...p.instagram_business_account };
        }
      });

      const checkPerms = ["instagram_content_publish", "instagram_manage_comments", "pages_manage_posts", "pages_read_engagement"];
      const permHtml = checkPerms
        .map((p) => `<span class="badge ${granted.has(p) ? "badge-ok" : "badge-warn"}" style="font-size:10px;margin:2px;">${granted.has(p) ? "✓" : "✕"} ${escHtml(p)}</span>`)
        .join("");

      if (igFound) {
        const igInp = document.getElementById("ss-ig-acc-inp");
        const fbInp = document.getElementById("ss-fb-page-inp");
        if (igInp) igInp.value = igFound.id || "";
        if (fbInp) fbInp.value = igFound.page_id || "";
        if (out) {
          out.innerHTML =
            `✅ <strong>Aktif!</strong> Kullanıcı: <strong>${escHtml(meData.name)}</strong> • IG: <strong>@${escHtml(igFound.username || igFound.id)}</strong> • FB Sayfa: <strong>${escHtml(igFound.page_name)}</strong><br>` +
            `<div style="margin-top:4px;">${permHtml}</div>`;
        }
      } else {
        if (out) out.innerHTML = `✅ Token geçerli (${escHtml(meData.name)}), bağlı Instagram Business hesabı dönmedi.<div style="margin-top:4px;">${permHtml}</div>`;
      }
    } catch (e) {
      if (out) out.textContent = "❌ Meta Token Hatası: " + e.message;
    }
  }

  async function exchangeMetaLongLivedToken() {
    const shortTok = (document.getElementById("ss-ig-tok-inp")?.value || "").trim();
    const appId = (document.getElementById("ss-meta-appid")?.value || "").trim();
    const appSec = (document.getElementById("ss-meta-appsec")?.value || "").trim();
    const out = document.getElementById("ss-meta-diag-out");
    if (!shortTok || !appId || !appSec) {
      toast("Kısa Token, Meta App ID ve App Secret alanlarının tümü dolu olmalı.");
      return;
    }
    if (out) out.textContent = "60 günlük uzun ömürlü token'a dönüştürülüyor...";
    try {
      const url = `https://graph.facebook.com/v19.0/oauth/access_token?grant_type=fb_exchange_token&client_id=${encodeURIComponent(appId)}&client_secret=${encodeURIComponent(appSec)}&fb_exchange_token=${encodeURIComponent(shortTok)}`;
      const r = await fetch(url);
      const data = await r.json();
      if (!r.ok || !data.access_token) {
        throw new Error(data?.error?.message || "Dönüştürme başarısız");
      }
      const days = Math.round((Number(data.expires_in) || 5184000) / 86400);
      const tokInp = document.getElementById("ss-ig-tok-inp");
      if (tokInp) tokInp.value = data.access_token;
      if (out) out.textContent = `✅ Token ${days} günlük uzun ömürlü belirtece dönüştürüldü ve alana yerleştirildi! Şimdi "Anahtarları DB'ye Kaydet" deyin.`;
      toast(`${days} günlük token hazır ✓`);
    } catch (e) {
      if (out) out.textContent = "❌ Dönüştürme hatası: " + e.message;
    }
  }

  async function testAndCleanTelegramBot() {
    const tok = (document.getElementById("ss-tg-bot-inp")?.value || "").trim();
    const out = document.getElementById("ss-meta-diag-out");
    if (!tok) {
      toast("Canlı test ve webhook temizliği için Telegram Bot Token kutusuna yeni tokenı yapıştırın.");
      return;
    }
    if (out) out.textContent = "Telegram Bot doğrulanıyor ve yabancı webhook kontrolü yapılıyor...";
    try {
      const [meR, whR] = await Promise.all([
        fetch(`https://api.telegram.org/bot${encodeURIComponent(tok)}/getMe`),
        fetch(`https://api.telegram.org/bot${encodeURIComponent(tok)}/getWebhookInfo`)
      ]);
      const meD = await meR.json();
      if (!meD.ok) throw new Error(meD.description || "Bot token geçersiz");
      const whD = await whR.json();
      const oldWhUrl = (whD.ok && whD.result && whD.result.url) || "";
      const pendCnt = (whD.ok && whD.result && whD.result.pending_update_count) || 0;

      await fetch(`https://api.telegram.org/bot${encodeURIComponent(tok)}/deleteWebhook?drop_pending_updates=true`, { method: "POST" });

      if (out) {
        out.innerHTML =
          `✅ <strong>Telegram Botu Temiz &amp; Aktif:</strong> @${escHtml(meD.result.username)} (${escHtml(meD.result.first_name)})<br>` +
          (oldWhUrl
            ? `🛡️ <strong style="color:var(--err);">UYARI:</strong> Yabancı webhook tespit edilip SİLİNDİ (<code>${escHtml(oldWhUrl)}</code>, ${escHtml(pendCnt)} bekleyen mesaj temizlendi)!`
            : `🛡️ Webhook temiz (${escHtml(pendCnt)} bekleyen güncelleme sıfırlandı). "Anahtarları DB'ye Kaydet" ile kaydedebilirsiniz.`);
      }
      toast("Telegram botu doğrulandı ve webhook temizlendi ✓");
    } catch (e) {
      if (out) out.textContent = "❌ Telegram Hatası: " + e.message;
    }
  }

  async function discoverTelegramAdminChatId() {
    const tok = (document.getElementById("ss-tg-bot-inp")?.value || "").trim();
    const out = document.getElementById("ss-meta-diag-out");
    if (!tok) {
      if (out) out.textContent = "Chat ID bulmak için önce Telegram'dan @Kamualim_bot hesabına '/start' yazın, ardından yeni Bot Token'ınızı yukarıdaki kutuya yapıştırıp tekrar basın.";
      toast("Önce Telegram Bot Token kutusuna tokenı yapıştırın.");
      return;
    }
    try {
      const r = await fetch(`https://api.telegram.org/bot${encodeURIComponent(tok)}/getUpdates?limit=15`);
      const d = await r.json();
      if (!d.ok) throw new Error(d.description || "getUpdates hatası");
      let found = null;
      (d.result || []).slice().reverse().forEach((u) => {
        if (found) return;
        const msg = u.message || u.edited_message || {};
        const c = msg.chat || {};
        if (c.type === "private" && c.id) {
          found = { id: String(c.id), name: c.first_name || c.username || "Admin" };
        }
      });
      if (found) {
        const inp = document.getElementById("ss-tg-adm-inp");
        if (inp) inp.value = found.id;
        if (out) out.innerHTML = `✅ <strong>Admin Chat ID Bulundu:</strong> <code>${escHtml(found.id)}</code> (${escHtml(found.name)}) — Kutuya dolduruldu, "Anahtarları DB'ye Kaydet" butonuna basın.`;
        toast("Admin Chat ID otomatik dolduruldu ✓");
      } else {
        if (out) out.textContent = "ℹ️ Henüz özel mesaj bulunamadı. Telegram'da @Kamualim_bot sohbetine '/start' yazıp 2 saniye sonra bu butona tekrar basın.";
      }
    } catch (e) {
      if (out) out.textContent = "❌ Chat ID bulma hatası: " + e.message;
    }
  }

  async function submitManualJob() {
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) {
      toast("Manuel ilan eklemek için yönetici Google oturumu gerekli.");
      return;
    }
    const g = (id) => (document.getElementById(id)?.value || "").trim();
    const payload = {
      institution: g("ss-mj-inst"),
      title: g("ss-mj-title"),
      position: g("ss-mj-pos") || "Sözleşmeli / Kadrolu Personel",
      total_positions: parseInt(g("ss-mj-quota") || "1", 10) || 1,
      city: g("ss-mj-city") || "Türkiye Geneli",
      kpss_requirement: g("ss-mj-kpss") || "Resmi Kılavuzda",
      education_level: g("ss-mj-edu") || "Resmi Kılavuzda",
      application_end_date: g("ss-mj-end"),
      source_url: g("ss-mj-url")
    };
    const st = document.getElementById("ss-mj-status");
    try {
      const res = await root.KPRFirebase.patronCallRpc("rpc_patron_add_manual_job", { p_job: payload });
      if (st) st.textContent = `✅ İlan DB'ye eklendi (#${res.id}). Sitede yayınlamak için yukarıdaki "Manuel İlan Taraması" veya "Temizlik & İhraç" butonuna basın.`;
      toast(`Resmi ilan eklendi (#${res.id}) ✓`);
    } catch (e) {
      if (st) st.textContent = "❌ Hata: " + e.message;
    }
  }

  root.KPRSocialStudio = {
    init,
    loadQueue,
    saveConfig,
    emergencyStop,
    resumeAutopilot,
    setQueueFilter,
    setExplorerTab,
    onExplorerFilterChange,
    showMoreExplorer,
    openInStudio,
    quickEnqueueFromExplorer,
    startCustomPost,
    suggestBestCandidate,
    selectTemplate,
    onCandidateChange,
    onFieldInput,
    updateRow,
    downloadHD,
    copyCaption,
    enqueuePost,
    decideQueue,
    editQueueCaption,
    publishQueueNow,
    dispatchAutoSync,
    triggerCloudStudio,
    fetchStudioRuns,
    rerunWorkflow,
    pickLogo,
    pickStockByTheme,
    loadChannelSettings,
    saveChannelSettings,
    diagnoseAndDiscoverMeta,
    exchangeMetaLongLivedToken,
    testTelegramBot: testAndCleanTelegramBot,
    testAndCleanTelegramBot,
    discoverTelegramAdminChatId,
    submitManualJob,
    updateSocialAuthBar
  };
})(window);
