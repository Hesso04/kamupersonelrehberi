/* ==========================================================================
   KAMU PERSONEL REHBERİ — PATRON PANELİ SOSYAL MEDYA STÜDYOSU v3.0
   Kill Switch (Acil Durdurma) • Çok Kanallı (IG + FB + TG) • Manuel Tarama
   3 Ultra-HD Şablon • 44 Kurum Logosu • Canlı Güvenlik & Webhook Kalkanı
   ========================================================================== */
(function (root) {
  "use strict";

  const GH_REPO = "Hesso04/kamupersonelrehberi";

  const SS = {
    initialized: false,
    logos: [],
    stockManifest: null,
    stockList: [],
    jobs: [],
    news: [],
    queue: [],
    queueFilter: "all",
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
      facebook_publish: false,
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
      headline: "İÇİŞLERİ BAKANLIĞI",
      subheadline: "1.170 SÖZLEŞMELİ PERSONEL ALIMI",
      cta_text: "BAŞVURU LİNKİ HİKAYEMİZDE",
      photo_url: "/assets/img/stock_library/kamu_resmi/kamu_resmi_01.webp",
      rows: [
        { label: "Kontenjan", value: "1.170 Sözleşmeli Personel" },
        { label: "KPSS Şartı", value: "2026 KPSS En Az 60 Puan" },
        { label: "Son Başvuru", value: "11 Aralık 2026" },
        { label: "Öğrenim Düzeyi", value: "Lisans / Ön Lisans / Lise" },
        { label: "Görev Yeri", value: "81 İl Valilik & Merkez" }
      ],
      caption: ""
    }
  };

  function trUpper(s) {
    return String(s || "").toLocaleUpperCase("tr-TR");
  }

  function escHtml(s) {
    return String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function toast(msg) {
    if (typeof root.toast === "function") root.toast(msg);
  }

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

  async function init() {
    updateSocialAuthBar();
    if (SS.initialized) {
      await loadQueue();
      await fetchStudioRuns();
      return;
    }
    try {
      const ts = Date.now();
      const [logoR, stockR, jobR, newsR] = await Promise.all([
        fetch("/data/institution_logos.json?t=" + ts).catch(() => null),
        fetch("/data/stock_library_manifest.json?t=" + ts).catch(() => null),
        fetch("/data/jobs.json?t=" + ts).catch(() => null),
        fetch("/data/editorial_news.json?t=" + ts).catch(() => null)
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
          .sort((a, b) => (Number(b.total_positions) || 0) - (Number(a.total_positions) || 0));
      }
      if (newsR && newsR.ok) {
        const nd = await newsR.json();
        SS.news = nd.articles || [];
      }

      SS.initialized = true;
      populateSelectors();
      if (SS.jobs.length) {
        applyJobToStudio(SS.jobs[0]);
      } else {
        syncFormToInputs();
        renderLivePreview();
      }
      renderLogosShowcase();
      await loadQueue();
      await fetchStudioRuns();
    } catch (e) {
      console.error("SocialStudio init error:", e);
    }
  }

  function resolveBrandClient(institution, title) {
    const hay = String((institution || "") + " " + (title || "")).toLocaleLowerCase("tr-TR");
    for (const item of SS.logos) {
      if (item.slug === "tc_genel") continue;
      if ((item.keywords || []).some((kw) => hay.includes(String(kw).toLocaleLowerCase("tr-TR")))) {
        return item;
      }
    }
    return SS.logos.find((x) => x.slug === "tc_genel") || SS.logos[0] || null;
  }

  function pickStockByTheme(theme) {
    const found = SS.stockList.find((x) => x.theme === theme);
    return (found && found.url) || (SS.stockList[0] && SS.stockList[0].url) || "/assets/img/stock_library/kamu_resmi/kamu_resmi_01.webp";
  }

  function populateSelectors() {
    const candSel = document.getElementById("ss-candidate-sel");
    if (candSel) {
      let opts = '<option value="">— Canlı İlan veya Haber Seçin —</option>';
      SS.jobs.slice(0, 60).forEach((j) => {
        const q = Number(j.total_positions) || 0;
        const qTxt = q > 0 ? ` (${q} Kişi)` : "";
        opts += `<option value="job:${escHtml(j.id)}">[İLAN] ${escHtml((j.institution || "").slice(0, 42))}${qTxt}</option>`;
      });
      SS.news.slice(0, 20).forEach((n) => {
        opts += `<option value="news:${escHtml(n.slug || n.id)}">[HABER] ${escHtml((n.headline || "").slice(0, 48))}</option>`;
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
      stockSel.innerHTML = SS.stockList
        .map((s) => `<option value="${escHtml(s.url)}">${escHtml(s.themeLabel)} — ${escHtml(s.label)}</option>`)
        .join("");
    }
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
    const brand = resolveBrandClient(j.institution, j.title);
    const pos = String(j.position || j.title || "");
    const parts = pos.split(/[,/;]+|\bve\b/i).map((x) => x.trim()).filter((x) => x.length >= 3);
    const isMulti = parts.length >= 3;
    const quota = Number(j.total_positions) || 0;
    const quotaStr = j.quota_display || (quota > 0 ? `${quota} Personel Alımı` : "Sözleşmeli / Kadrolu Alım");

    SS.form.source_type = "job";
    SS.form.source_id = String(j.id || "");
    SS.form.template_type = isMulti ? "coklu_kadro" : "kurumsal_ilan";
    SS.form.institution_slug = brand ? brand.slug : "tc_genel";
    SS.form.top_badge = isMulti ? "GÜNCEL ALIM LİSTESİ" : "YENİ İLAN GELDİ";
    SS.form.top_right_tag = isMulti ? "2026 İLAN" : ("TEYİTLİ • " + (brand ? brand.abbr : "KAMU"));
    SS.form.institution_chip = brand ? brand.short_name : (j.institution || "T.C. Kamu Kurumu");
    SS.form.headline = trUpper(j.institution || "KAMU KURUMU").slice(0, 48);
    SS.form.subheadline = trUpper(quota > 0 ? quotaStr : pos).slice(0, 56);
    SS.form.cta_text = isMulti ? "TÜM ŞARTLAR VE KADROLAR HİKAYEMİZDE" : "BAŞVURU VE DETAYLAR HİKAYEMİZDE";
    SS.form.photo_url = pickStockByTheme(brand ? brand.photo_theme : "kamu_resmi");

    const kpss = j.kpss_requirement || (j.inferred_is_kpss_free ? "KPSS Şartsız" : (j.inferred_min_kpss ? `En Az ${j.inferred_min_kpss} Puan` : "KPSS / Kılavuz"));
    const edu = j.education_level || "Resmi Kılavuzda";
    const dl = j.end_date_str || "Resmi Kılavuzda";
    const city = j.city || "Türkiye Geneli";

    if (isMulti) {
      SS.form.rows = parts.slice(0, 5).map((p, idx) => ({
        label: p.slice(0, 34),
        value: idx === 0 && quota > 0 ? `${quota} Toplam` : "Kadrolu / 4B"
      }));
    } else {
      SS.form.rows = [
        { label: "Kontenjan", value: quota > 0 ? quotaStr : pos.slice(0, 38) },
        { label: "KPSS Şartı", value: String(kpss).slice(0, 40) },
        { label: "Son Başvuru", value: String(dl).slice(0, 32) },
        { label: "Öğrenim Düzeyi", value: String(edu).slice(0, 38) },
        { label: "Görev Yeri", value: String(city).slice(0, 34) }
      ];
    }

    const link = j.id ? `https://kamupersonelrehberiniz.me/?ilan=${j.id}` : "https://kamupersonelrehberiniz.me/";
    SS.form.caption =
      `📢 ${j.institution} — ${quotaStr}\n\n` +
      `📌 Kadro / Pozisyon: ${pos.slice(0, 110)}\n` +
      `🎓 Öğrenim: ${edu}\n` +
      `📊 KPSS Şartı: ${kpss}\n` +
      `📍 Şehir: ${city}\n` +
      `🗓 Son Başvuru: ${dl}\n\n` +
      `👉 Resmi kılavuz ve başvuru bağlantısı: ${link}\n` +
      `💬 Yoruma KILAVUZ yazarak da ilana hızlıca ulaşabilirsiniz.\n\n` +
      `#KamuPersoneli #MemurAlımı #KPSS #Yeniİlan #İşİlanları #${(brand?.abbr || "KAMU").replace(/\W+/g, "")}`;

    syncFormToInputs();
    renderLivePreview();
  }

  function applyNewsToStudio(n) {
    if (!n) return;
    const brand = resolveBrandClient(n.institution, n.headline);
    SS.form.source_type = "news";
    SS.form.source_id = String(n.slug || n.id || "");
    SS.form.template_type = "son_dakika_bulten";
    SS.form.institution_slug = brand ? brand.slug : "tc_genel";
    SS.form.top_badge = "SON DAKİKA";
    SS.form.top_right_tag = "RESMİ BÜLTEN • " + (brand ? brand.abbr : "KAMU");
    SS.form.institution_chip = brand ? brand.short_name : (n.institution || "Resmi Kurum");
    SS.form.headline = trUpper(n.headline || "KAMU GÜNDEMİ").slice(0, 52);
    SS.form.subheadline = trUpper(n.excerpt || n.institution || "RESMİ DUYURU ÖZETİ").slice(0, 58);
    SS.form.cta_text = "DETAYLI KILAVUZ HİKAYEMİZDE";
    SS.form.photo_url = n.cover_image || pickStockByTheme(brand ? brand.photo_theme : "kamu_resmi");
    SS.form.rows = [
      { label: "Kurum / Kaynak", value: String(n.institution || "Resmi Kaynak").slice(0, 32) },
      { label: "Kategori", value: String(n.category_label || "Resmi Bülten").slice(0, 28) },
      { label: "Yayın Tarihi", value: String(n.publish_date_formatted || "Güncel").slice(0, 28) },
      { label: "Doğrulama", value: `Teyitli (${String(n.source_name || "Resmi").slice(0, 22)})` },
      { label: "Detay & Kılavuz", value: "kamupersonelrehberiniz.me" }
    ];
    const slugPart = String(n.slug || "").trim();
    const newsUrl = slugPart ? `https://kamupersonelrehberiniz.me/haber/${slugPart}/` : "https://kamupersonelrehberiniz.me/haberler/";
    SS.form.caption =
      `🚨 ${n.headline}\n\n` +
      `🏛 Kurum: ${n.institution || "Resmi Kurum"}\n` +
      `🗓 Tarih: ${n.publish_date_formatted || "Güncel"}\n` +
      `📝 Özet: ${String(n.excerpt || "").slice(0, 220)}\n\n` +
      `👉 Resmi metin ve kılavuz: ${newsUrl}\n\n` +
      `#SonDakika #KamuPersoneli #KPSS #Atama #MemurHaber`;

    syncFormToInputs();
    renderLivePreview();
  }

  function syncFormToInputs() {
    const setVal = (id, v) => { const el = document.getElementById(id); if (el) el.value = v || ""; };
    setVal("ss-tpl-sel", SS.form.template_type);
    setVal("ss-logo-sel", SS.form.institution_slug);
    setVal("ss-photo-sel", SS.form.photo_url);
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
      if (found) applyNewsToStudio(found);
    }
  }

  function suggestBestCandidate() {
    if (!SS.jobs.length) return;
    const topPool = SS.jobs.slice(0, Math.min(12, SS.jobs.length));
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
    const g = (id) => document.getElementById(id)?.value || "";
    SS.form.template_type = g("ss-tpl-sel") || "kurumsal_ilan";
    SS.form.institution_slug = g("ss-logo-sel") || "tc_genel";
    SS.form.photo_url = g("ss-photo-sel") || SS.form.photo_url;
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

  function computeClientAlgoScore() {
    let score = 55;
    const tips = [];
    const h = SS.form.headline || "";
    const sub = SS.form.subheadline || "";
    const cap = SS.form.caption || "";
    if (/\d/.test(h) || /\d/.test(sub)) score += 15;
    else tips.push("Alt başlıkta sayı/kontenjan vurgulayın (+15)");
    if (SS.form.institution_slug) score += 10;
    if (h.length <= 44) score += 8;
    else tips.push("Ana başlığı 44 karakter altında tutun (+8)");
    if (/hikaye|kılavuz/i.test(SS.form.cta_text + " " + cap)) score += 7;
    const hashCount = (cap.match(/#/g) || []).length;
    if (hashCount >= 4 && hashCount <= 10) score += 5;
    else tips.push("Açıklamaya 4-10 adet etiket ekleyin (+5)");
    return { score: Math.min(100, score), tips };
  }

  function renderLivePreview() {
    const container = document.getElementById("ss-live-preview-stage");
    if (!container) return;
    const tpl = SS.form.template_type;
    const brand = SS.logos.find((l) => l.slug === SS.form.institution_slug) || SS.logos[0];
    const logoUri = brand ? brand.logo_data_uri : "";
    const hLen = (SS.form.headline || "").length;
    const hPx = hLen > 36 ? 38 : (hLen > 24 ? 44 : 50);

    let centerHtml = "";
    if (tpl === "kurumsal_ilan") {
      centerHtml =
        `<div style="background:linear-gradient(180deg,rgba(16,33,66,0.88),rgba(10,22,46,0.94));border:1.5px solid rgba(147,197,253,0.3);border-radius:22px;padding:16px 26px;">` +
        SS.form.rows
          .slice(0, 5)
          .map(
            (r) =>
              `<div style="display:flex;align-items:center;gap:14px;padding:13px 0;border-bottom:1px solid rgba(255,255,255,0.09);">` +
              `<div style="width:38px;height:38px;border-radius:10px;background:rgba(245,184,46,0.16);border:1px solid rgba(245,184,46,0.4);color:#FCD34D;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:18px;">•</div>` +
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
              `<div style="display:flex;align-items:center;justify-content:space-between;background:linear-gradient(90deg,rgba(18,38,74,0.94),rgba(11,24,50,0.92));border:1px solid rgba(255,255,255,0.13);border-left:6px solid ${i % 2 === 0 ? "#F5B82E" : "#EF4444"};border-radius:16px;padding:16px 22px;">` +
              `<div style="font-size:23px;font-weight:800;color:#fff;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:700px;">${escHtml(r.label)}</div>` +
              `<div style="background:linear-gradient(135deg,#F5B82E,#D97706);color:#071124;font-weight:900;font-size:19px;padding:7px 18px;border-radius:999px;">${escHtml(r.value)}</div>` +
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

    container.innerHTML =
      `<div style="width:1080px;height:1350px;transform:scale(${scale});transform-origin:top left;background:radial-gradient(circle at 50% -8%,rgba(37,99,235,0.34),transparent 52%),linear-gradient(170deg,#050B18 0%,#0A1832 52%,#0D2246 100%);padding:36px 52px;display:flex;flex-direction:column;justify-content:space-between;color:#fff;font-family:'Plus Jakarta Sans',sans-serif;position:relative;overflow:hidden;border-radius:24px;">` +
        `<div style="position:absolute;top:0;left:0;right:0;height:6px;background:linear-gradient(90deg,#DC2626,#F5B82E,#38BDF8);"></div>` +
        `<div style="display:flex;align-items:center;justify-content:space-between;background:rgba(15,29,58,0.75);border:1px solid rgba(255,255,255,0.14);border-radius:999px;padding:10px 20px 10px 12px;">` +
          `<div style="display:inline-flex;align-items:center;gap:10px;background:linear-gradient(135deg,#EF4444,#B91C1C);color:#fff;font-weight:800;font-size:20px;padding:9px 22px;border-radius:999px;">● ${escHtml(trUpper(SS.form.top_badge))}</div>` +
          `<span style="font-size:17px;font-weight:700;letter-spacing:1.4px;color:#93C5FD;">${escHtml(SS.form.top_right_tag)}</span>` +
        `</div>` +
        `<div style="position:relative;width:100%;height:${tpl === "coklu_kadro" ? 278 : 318}px;border-radius:24px;overflow:hidden;border:1.5px solid rgba(245,184,46,0.45);background:#0A152C;">` +
          `<img src="${escHtml(SS.form.photo_url)}" style="width:100%;height:100%;object-fit:cover;">` +
          `<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(5,11,24,0.08),rgba(5,11,24,0.82));"></div>` +
          `<div style="position:absolute;left:20px;bottom:18px;background:rgba(7,17,36,0.82);border:1px solid rgba(255,255,255,0.22);border-radius:999px;padding:7px 16px;font-size:16px;font-weight:700;">${escHtml(SS.form.institution_chip)}</div>` +
          (logoUri ? `<div style="position:absolute;right:20px;bottom:16px;width:100px;height:100px;border-radius:50%;background:#fff;padding:4px;box-shadow:0 0 0 3px rgba(245,184,46,0.6);"><img src="${logoUri}" style="width:100%;height:100%;border-radius:50%;object-fit:contain;"></div>` : "") +
        `</div>` +
        `<div style="text-align:center;">` +
          `<div style="font-size:${hPx}px;font-weight:900;line-height:1.12;margin-bottom:8px;">${escHtml(trUpper(SS.form.headline))}</div>` +
          `<div style="font-size:30px;font-weight:800;color:#F5B82E;line-height:1.18;">${escHtml(trUpper(SS.form.subheadline))}</div>` +
        `</div>` +
        centerHtml +
        `<div style="display:flex;flex-direction:column;align-items:center;gap:12px;">` +
          `<div style="font-size:21px;font-weight:800;color:#FDE68A;">${escHtml(trUpper(SS.form.cta_text))}</div>` +
          `<div style="width:100%;display:flex;align-items:center;justify-content:space-between;">` +
            `<div style="background:rgba(255,255,255,0.09);border:1.5px solid rgba(255,255,255,0.34);border-radius:999px;padding:10px 26px;font-size:21px;font-weight:800;">www.kamupersonelrehberiniz.me</div>` +
            `<div style="background:rgba(245,184,46,0.16);border:1px solid rgba(245,184,46,0.45);border-radius:999px;padding:9px 18px;font-size:17px;font-weight:700;color:#FCD34D;">🔖 Kaydet &amp; Paylaş</div>` +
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
    ctx.roundRect ? ctx.roundRect(x, y, w, h, r) : ctx.rect(x, y, w, h);
    ctx.closePath();
  }

  async function downloadHD() {
    toast("1080×1350 Ultra-HD görsel hazırlanıyor...");
    const canvas = document.createElement("canvas");
    canvas.width = 1080;
    canvas.height = 1350;
    const ctx = canvas.getContext("2d");

    const bg = ctx.createLinearGradient(0, 0, 200, 1350);
    bg.addColorStop(0, "#050B18");
    bg.addColorStop(0.55, "#0A1832");
    bg.addColorStop(1, "#0D2246");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, 1080, 1350);

    const topBarG = ctx.createLinearGradient(0, 0, 1080, 0);
    topBarG.addColorStop(0, "#DC2626");
    topBarG.addColorStop(0.5, "#F5B82E");
    topBarG.addColorStop(1, "#38BDF8");
    ctx.fillStyle = topBarG;
    ctx.fillRect(0, 0, 1080, 7);

    ctx.fillStyle = "rgba(15,29,58,0.8)";
    _roundRect(ctx, 52, 36, 976, 66, 33);
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.16)";
    ctx.lineWidth = 1.5;
    ctx.stroke();

    const redG = ctx.createLinearGradient(64, 44, 340, 94);
    redG.addColorStop(0, "#EF4444");
    redG.addColorStop(1, "#B91C1C");
    ctx.fillStyle = redG;
    _roundRect(ctx, 64, 44, 320, 50, 25);
    ctx.fill();
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "800 20px 'Plus Jakarta Sans', Arial, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("● " + trUpper(SS.form.top_badge).slice(0, 22), 224, 76);

    ctx.textAlign = "right";
    ctx.fillStyle = "#93C5FD";
    ctx.font = "700 17px 'Plus Jakarta Sans', Arial, sans-serif";
    ctx.fillText(SS.form.top_right_tag || "KAMU PERSONEL REHBERİ", 1004, 75);

    const [heroImg, logoImg] = await Promise.all([
      _loadImage(SS.form.photo_url),
      _loadImage((SS.logos.find((l) => l.slug === SS.form.institution_slug) || {}).logo_data_uri)
    ]);

    ctx.save();
    _roundRect(ctx, 52, 124, 976, 310, 24);
    ctx.clip();
    if (heroImg) {
      ctx.drawImage(heroImg, 52, 124, 976, 310);
    } else {
      ctx.fillStyle = "#0A152C";
      ctx.fillRect(52, 124, 976, 310);
    }
    const vig = ctx.createLinearGradient(0, 124, 0, 434);
    vig.addColorStop(0, "rgba(5,11,24,0.08)");
    vig.addColorStop(1, "rgba(5,11,24,0.82)");
    ctx.fillStyle = vig;
    ctx.fillRect(52, 124, 976, 310);
    ctx.restore();

    ctx.strokeStyle = "rgba(245,184,46,0.5)";
    ctx.lineWidth = 2;
    _roundRect(ctx, 52, 124, 976, 310, 24);
    ctx.stroke();

    if (logoImg) {
      ctx.save();
      ctx.beginPath();
      ctx.arc(960, 372, 50, 0, Math.PI * 2);
      ctx.fillStyle = "#ffffff";
      ctx.fill();
      ctx.lineWidth = 3;
      ctx.strokeStyle = "#F5B82E";
      ctx.stroke();
      ctx.clip();
      ctx.drawImage(logoImg, 912, 324, 96, 96);
      ctx.restore();
    }

    ctx.textAlign = "center";
    ctx.fillStyle = "#FFFFFF";
    const hl = trUpper(SS.form.headline);
    ctx.font = (hl.length > 34 ? "900 38px " : "900 46px ") + "'Plus Jakarta Sans', Arial, sans-serif";
    ctx.fillText(hl.slice(0, 44), 540, 495);

    ctx.fillStyle = "#F5B82E";
    ctx.font = "800 28px 'Plus Jakarta Sans', Arial, sans-serif";
    ctx.fillText(trUpper(SS.form.subheadline).slice(0, 52), 540, 540);

    ctx.fillStyle = "rgba(13,27,54,0.9)";
    _roundRect(ctx, 52, 576, 976, 560, 22);
    ctx.fill();
    ctx.strokeStyle = "rgba(147,197,253,0.3)";
    ctx.lineWidth = 1.5;
    ctx.stroke();

    SS.form.rows.slice(0, 5).forEach((r, idx) => {
      const y = 635 + idx * 105;
      if (idx > 0) {
        ctx.strokeStyle = "rgba(255,255,255,0.09)";
        ctx.beginPath();
        ctx.moveTo(82, y - 48);
        ctx.lineTo(998, y - 48);
        ctx.stroke();
      }
      ctx.fillStyle = "rgba(245,184,46,0.18)";
      _roundRect(ctx, 82, y - 24, 40, 40, 10);
      ctx.fill();
      ctx.fillStyle = "#FCD34D";
      ctx.textAlign = "center";
      ctx.font = "800 22px Arial, sans-serif";
      ctx.fillText("•", 102, y + 4);

      ctx.textAlign = "left";
      ctx.fillStyle = "#94A3B8";
      ctx.font = "600 21px 'Plus Jakarta Sans', Arial, sans-serif";
      ctx.fillText(String(r.label || "").slice(0, 22), 142, y + 3);

      ctx.fillStyle = "#F8FAFC";
      ctx.font = "800 23px 'Plus Jakarta Sans', Arial, sans-serif";
      ctx.fillText(String(r.value || "").slice(0, 40), 390, y + 3);
    });

    ctx.textAlign = "center";
    ctx.fillStyle = "#FDE68A";
    ctx.font = "800 22px 'Plus Jakarta Sans', Arial, sans-serif";
    ctx.fillText(trUpper(SS.form.cta_text).slice(0, 48), 540, 1205);

    ctx.fillStyle = "rgba(255,255,255,0.1)";
    _roundRect(ctx, 52, 1242, 460, 58, 29);
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.35)";
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "800 21px 'Plus Jakarta Sans', Arial, sans-serif";
    ctx.fillText("www.kamupersonelrehberiniz.me", 282, 1278);

    ctx.fillStyle = "rgba(245,184,46,0.16)";
    _roundRect(ctx, 790, 1244, 238, 54, 27);
    ctx.fill();
    ctx.fillStyle = "#FCD34D";
    ctx.font = "700 18px 'Plus Jakarta Sans', Arial, sans-serif";
    ctx.fillText("Kaydet & Paylaş", 909, 1277);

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

  async function enqueuePost(immediate = false) {
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) {
      toast("Kuyruğa eklemek için yukarıdan Yönetici Google oturumunuzu bağlayın.");
      return;
    }
    try {
      const algo = computeClientAlgoScore();
      const waitMin = Number(SS.config.approval_wait_minutes) || 30;
      await root.KPRFirebase.patronCallRpc("rpc_patron_social_enqueue", {
        p_item: {
          source_type: SS.form.source_type,
          source_id: SS.form.source_id,
          template_type: SS.form.template_type,
          institution_slug: SS.form.institution_slug,
          title: SS.form.headline,
          subtitle: SS.form.subheadline,
          payload_json: {
            top_badge: SS.form.top_badge,
            top_right_tag: SS.form.top_right_tag,
            institution_chip: SS.form.institution_chip,
            rows: SS.form.rows,
            cta_text: SS.form.cta_text,
            photo_url: SS.form.photo_url
          },
          caption: SS.form.caption,
          image_url: "",
          algo_score: algo.score,
          status: immediate ? "approved" : "pending_approval",
          wait_minutes: waitMin
        }
      });
      toast(immediate ? "Gönderi anında onaylı olarak kuyruğa alındı ✓" : `${waitMin} dk onay kuyruğuna eklendi ✓`);
      await loadQueue();
    } catch (e) {
      toast("Kuyruk hatası: " + (e.message || e));
    }
  }

  async function loadQueue() {
    updateSocialAuthBar();
    const tbody = document.getElementById("ss-queue-tbody");
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) {
      if (tbody) tbody.innerHTML = '<tr><td colspan="6" style="color:var(--text-3);">Onay kuyruğunu görmek için yukarıdan Yönetici Google oturumunuzu bağlayın.</td></tr>';
      renderAutopilotBanner();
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
      await loadChannelSettings();
    } catch (e) {
      if (tbody) tbody.innerHTML = `<tr><td colspan="6" style="color:var(--err);">Kuyruk yüklenemedi: ${escHtml(e.message)}</td></tr>`;
    }
  }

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
    setChk("ss-cfg-fb", Boolean(SS.config.facebook_publish));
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
      facebook_publish: Boolean(document.getElementById("ss-cfg-fb")?.checked),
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

  function setQueueFilter(flt) {
    SS.queueFilter = flt || "all";
    document.querySelectorAll("[data-ss-qflt]").forEach((btn) => {
      btn.classList.toggle("btn-white", btn.getAttribute("data-ss-qflt") === SS.queueFilter);
      btn.classList.toggle("btn-outline", btn.getAttribute("data-ss-qflt") !== SS.queueFilter);
    });
    renderQueueTable();
  }

  function _renderChannelChips(q) {
    const ch = q.channels_json || {};
    const parts = [];
    if (q.instagram_media_id || ch.instagram?.ok) parts.push('<span class="badge badge-ok" style="font-size:10px;padding:1px 6px;">IG ✓</span>');
    else if (ch.instagram && ch.instagram.ok === false) parts.push('<span class="badge badge-err" style="font-size:10px;padding:1px 6px;">IG ✕</span>');
    if (q.facebook_post_id || ch.facebook?.ok) parts.push('<span class="badge badge-ok" style="font-size:10px;padding:1px 6px;">FB ✓</span>');
    else if (ch.facebook && ch.facebook.ok === false) parts.push('<span class="badge badge-err" style="font-size:10px;padding:1px 6px;">FB ✕</span>');
    if (q.telegram_message_id || ch.telegram?.ok) parts.push('<span class="badge badge-ok" style="font-size:10px;padding:1px 6px;">TG ✓</span>');
    else if (ch.telegram && ch.telegram.ok === false) parts.push('<span class="badge badge-err" style="font-size:10px;padding:1px 6px;">TG ✕</span>');
    return parts.length ? parts.join(" ") : '<span style="font-size:11px;color:var(--text-3);">—</span>';
  }

  function renderQueueTable() {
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
        const thumbHtml = q.image_url
          ? `<a href="${escHtml(q.image_url)}" target="_blank" rel="noopener noreferrer" style="flex-shrink:0;"><img src="${escHtml(q.image_url)}" alt="" style="width:36px;height:45px;object-fit:cover;border-radius:5px;border:1px solid var(--border);display:block;"></a>`
          : `<div style="width:36px;height:45px;border-radius:5px;border:1px dashed var(--border);display:flex;align-items:center;justify-content:center;font-size:10px;color:var(--text-3);flex-shrink:0;">HD</div>`;
        return (
          `<tr>` +
            `<td><div style="display:flex;align-items:center;gap:10px;">${thumbHtml}<div><div style="font-weight:600;">#${q.id} • ${escHtml((q.title || "").slice(0, 42))}</div><div style="font-size:11px;color:var(--text-3);">${escHtml(q.template_type)} • ${escHtml(q.institution_slug)}</div></div></div></td>` +
            `<td><span class="mono">${escHtml(q.algo_score)}/100</span></td>` +
            `<td><span class="badge ${cls}">${escHtml(stLbl)}</span>${q.error_message ? `<div style="font-size:10.5px;color:var(--err);margin-top:3px;">${escHtml(q.error_message.slice(0, 75))}</div>` : ""}</td>` +
            `<td>${_renderChannelChips(q)}</td>` +
            `<td class="mono" style="font-size:11px;color:var(--text-3);">${q.created_at ? new Date(q.created_at).toLocaleString("tr-TR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : "-"}</td>` +
            `<td style="text-align:right;white-space:nowrap;">` +
              (canApprove ? `<button class="btn-outline btn-sm" onclick="window.KPRSocialStudio.decideQueue(${q.id},'approve_now')">Onayla</button> ` : "") +
              (canPublishNow ? `<button class="btn-white btn-sm" onclick="window.KPRSocialStudio.publishQueueNow(${q.id})">Şimdi Yayınla</button> ` : "") +
              (canPause ? `<button class="btn-outline btn-sm" onclick="window.KPRSocialStudio.decideQueue(${q.id},'pause')">Duraklat</button> ` : "") +
              (q.status !== "published" ? `<button class="btn-outline btn-sm" onclick="window.KPRSocialStudio.editQueueCaption(${q.id})">Metin</button> ` : "") +
              (q.status === "pending_approval" ? `<button class="btn-outline btn-sm" onclick="window.KPRSocialStudio.decideQueue(${q.id},'reject')">İptal</button> ` : "") +
              `<button class="btn-outline btn-sm" onclick="window.KPRSocialStudio.decideQueue(${q.id},'delete')">Sil</button>` +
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
        inputs.source_type = SS.form.source_type;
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
    if (!tok) {
      tbody.innerHTML = '<tr><td colspan="4" style="color:var(--text-3);">Repo gizli (Private) olduğu için canlı çalışma geçmişi ve tek tıkla manuel tarama için <button class="btn-outline btn-sm" style="margin-left:6px;" onclick="switchTabById(\'tab-system\')">GitHub PAT Bağla</button></td></tr>';
      return;
    }
    try {
      const r = await fetch(`https://api.github.com/repos/${GH_REPO}/actions/runs?per_page=6`, {
        headers: { Authorization: "Bearer " + tok, Accept: "application/vnd.github+json" }
      });
      if (!r.ok) throw new Error("HTTP " + r.status);
      const data = await r.json();
      const runs = data.workflow_runs || [];
      let hasActive = false;

      // Hatalı son çalışmaların hangi adımda takıldığını canlı çek
      const failDetails = {};
      await Promise.all(
        runs
          .filter((run) => run.status === "completed" && run.conclusion === "failure")
          .slice(0, 3)
          .map(async (run) => {
            try {
              const jr = await fetch(`https://api.github.com/repos/${GH_REPO}/actions/runs/${run.id}/jobs`, {
                headers: { Authorization: "Bearer " + tok, Accept: "application/vnd.github+json" }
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
              const rerunBtn = run.status === "completed" && run.conclusion === "failure"
                ? `<button class="btn-outline btn-sm" style="margin-right:4px;" onclick="window.KPRSocialStudio?.rerunWorkflow(${run.id})">↻ Tekrar</button>`
                : "";
              return `<tr>
                <td><span class="badge ${cls}">${escHtml(lbl)}</span></td>
                <td><div>${escHtml((run.name || run.display_title || "").replace("Kamu Personel Rehberi - ", "").slice(0, 48))}</div>${failNote}</td>
                <td class="mono" style="text-align:right;color:var(--text-3);">${dt}</td>
                <td style="text-align:right;white-space:nowrap;">${rerunBtn}<a href="${escHtml(run.html_url)}" target="_blank" rel="noopener noreferrer" class="btn-outline btn-sm">Log ↗</a></td>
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
            `<img src="${l.logo_data_uri}" style="width:42px;height:42px;border-radius:50%;object-fit:contain;background:#fff;">` +
            `<span style="font-size:10px;font-weight:700;text-align:center;">${escHtml(l.abbr)}</span>` +
          `</button>`
      )
      .join("");
  }

  function pickLogo(slug) {
    SS.form.institution_slug = slug;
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
        .map((p) => `<span class="badge ${granted.has(p) ? "badge-ok" : "badge-warn"}" style="font-size:10px;margin:2px;">${granted.has(p) ? "✓" : "✕"} ${p}</span>`)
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

      // Güvenlik kalkanı: her zaman yabancı webhook ve bekleyen kirli update'leri temizle
      await fetch(`https://api.telegram.org/bot${encodeURIComponent(tok)}/deleteWebhook?drop_pending_updates=true`, { method: "POST" });

      if (out) {
        out.innerHTML =
          `✅ <strong>Telegram Botu Temiz &amp; Aktif:</strong> @${escHtml(meD.result.username)} (${escHtml(meD.result.first_name)})<br>` +
          (oldWhUrl
            ? `🛡️ <strong style="color:var(--err);">UYARI:</strong> Yabancı webhook tespit edilip SİLİNDİ (<code>${escHtml(oldWhUrl)}</code>, ${pendCnt} bekleyen mesaj temizlendi)!`
            : `🛡️ Webhook temiz (${pendCnt} bekleyen güncelleme sıfırlandı). "Anahtarları DB'ye Kaydet" ile kaydedebilirsiniz.`);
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
