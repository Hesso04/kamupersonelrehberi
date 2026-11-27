/* ==========================================================================
   KAMU PERSONEL REHBERİ — PATRON PANELİ SOSYAL MEDYA STÜDYOSU (v1.0)
   3 Ultra-HD Şablon • 44 Kurum Logosu • Canlı Instagram Algoritma Skoru
   HTML5 Canvas 1080×1350 HD İndirme • Hibrit 30 Dk Onay Kuyruğu
   ========================================================================== */
(function (root) {
  "use strict";

  const SS = {
    initialized: false,
    logos: [],
    stockManifest: null,
    stockList: [],
    jobs: [],
    news: [],
    queue: [],
    config: {
      enabled: true,
      mode: "hybrid_30m",
      approval_wait_minutes: 30,
      peak_hours_tsi: ["10:00", "15:00", "20:00"],
      telegram_preview: true,
      telegram_channel_publish: true,
      channel: "instagram_feed"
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

  async function init() {
    if (SS.initialized) {
      await loadQueue();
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
    const [typ, id] = val.split(":");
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

    // Top Floating Pill Bar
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

    // Hero Photo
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

    // Headlines
    ctx.textAlign = "center";
    ctx.fillStyle = "#FFFFFF";
    const hl = trUpper(SS.form.headline);
    ctx.font = (hl.length > 34 ? "900 38px " : "900 46px ") + "'Plus Jakarta Sans', Arial, sans-serif";
    ctx.fillText(hl.slice(0, 44), 540, 495);

    ctx.fillStyle = "#F5B82E";
    ctx.font = "800 28px 'Plus Jakarta Sans', Arial, sans-serif";
    ctx.fillText(trUpper(SS.form.subheadline).slice(0, 52), 540, 540);

    // Center Card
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

    // Footer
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
    navigator.clipboard.writeText(cap).then(() => toast("Instagram açıklaması kopyalandı ✓"));
  }

  async function enqueuePost(immediate = false) {
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) {
      toast("Kuyruğa eklemek için Atama Robotu sekmesinden veya aşağıdan Google Yönetici oturumunu bağlayın.");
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
      toast(immediate ? "Gönderi anında onaylı olarak kuyruğa alındı ✓" : `30 dk hibrit onay kuyruğuna eklendi ✓`);
      await loadQueue();
    } catch (e) {
      toast("Kuyruk hatası: " + (e.message || e));
    }
  }

  async function loadQueue() {
    const tbody = document.getElementById("ss-queue-tbody");
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) {
      if (tbody) tbody.innerHTML = '<tr><td colspan="5" style="color:var(--text-3);">Onay kuyruğunu görmek için üstten Firebase Yönetici hesabınızı bağlayın.</td></tr>';
      return;
    }
    try {
      const res = await root.KPRFirebase.patronCallRpc("rpc_patron_social_list", { p_limit: 30 });
      SS.queue = (res && res.queue) || [];
      if (res && res.config && Object.keys(res.config).length) {
        SS.config = Object.assign({}, SS.config, res.config);
      }
      renderConfigUI();
      renderQueueTable();
      await loadChannelSettings();
    } catch (e) {
      if (tbody) tbody.innerHTML = `<tr><td colspan="5" style="color:var(--err);">Kuyruk yüklenemedi: ${escHtml(e.message)}</td></tr>`;
    }
  }

  function renderConfigUI() {
    const enEl = document.getElementById("ss-cfg-enabled");
    const waitEl = document.getElementById("ss-cfg-wait");
    const tgEl = document.getElementById("ss-cfg-tg");
    const tgChEl = document.getElementById("ss-cfg-tg-channel");
    if (enEl) enEl.checked = Boolean(SS.config.enabled);
    if (waitEl) waitEl.value = String(SS.config.approval_wait_minutes || 30);
    if (tgEl) tgEl.checked = Boolean(SS.config.telegram_preview);
    if (tgChEl) tgChEl.checked = SS.config.telegram_channel_publish !== false;
  }

  async function saveConfig() {
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) {
      toast("Ayar kaydetmek için yönetici Google oturumu gerekli.");
      return;
    }
    const cfg = {
      enabled: Boolean(document.getElementById("ss-cfg-enabled")?.checked),
      mode: "hybrid_30m",
      approval_wait_minutes: parseInt(document.getElementById("ss-cfg-wait")?.value || "30", 10) || 30,
      peak_hours_tsi: ["10:00", "15:00", "20:00"],
      telegram_preview: Boolean(document.getElementById("ss-cfg-tg")?.checked),
      telegram_channel_publish: Boolean(document.getElementById("ss-cfg-tg-channel")?.checked),
      channel: "instagram_feed"
    };
    try {
      await root.KPRFirebase.patronCallRpc("rpc_patron_social_config_set", { p_config: cfg });
      SS.config = cfg;
      toast("Otopilot ayarları kaydedildi ✓");
    } catch (e) {
      toast("Ayar kayıt hatası: " + e.message);
    }
  }

  function renderQueueTable() {
    const tbody = document.getElementById("ss-queue-tbody");
    if (!tbody) return;
    if (!SS.queue.length) {
      tbody.innerHTML = '<tr><td colspan="5" style="color:var(--text-3);">Kuyrukta bekleyen veya tamamlanmış kayıt yok.</td></tr>';
      return;
    }
    const now = Date.now();
    tbody.innerHTML = SS.queue
      .map((q) => {
        let cls = "badge-warn", stLbl = q.status;
        if (q.status === "published") { cls = "badge-ok"; stLbl = "Yayında ✓"; }
        else if (q.status === "approved") { cls = "badge-ok"; stLbl = "Onaylı (Bekliyor)"; }
        else if (q.status === "rejected") { cls = "badge-err"; stLbl = "İptal Edildi"; }
        else if (q.status === "failed") { cls = "badge-err"; stLbl = "Hata"; }
        else if (q.status === "pending_approval") {
          const leftMin = q.auto_publish_at ? Math.max(0, Math.round((new Date(q.auto_publish_at).getTime() - now) / 60000)) : 30;
          stLbl = `Onay Bekliyor (${leftMin} dk)`;
        }
        return (
          `<tr>` +
            `<td><div style="font-weight:600;">${escHtml((q.title || "").slice(0, 44))}</div><div style="font-size:11px;color:var(--text-3);">${escHtml(q.template_type)} • ${escHtml(q.institution_slug)}</div></td>` +
            `<td><span class="mono">${escHtml(q.algo_score)}/100</span></td>` +
            `<td><span class="badge ${cls}">${escHtml(stLbl)}</span>${q.error_message ? `<div style="font-size:10.5px;color:var(--err);margin-top:3px;">${escHtml(q.error_message.slice(0, 65))}</div>` : ""}</td>` +
            `<td class="mono" style="font-size:11px;color:var(--text-3);">${q.created_at ? new Date(q.created_at).toLocaleString("tr-TR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : "-"}</td>` +
            `<td style="text-align:right;white-space:nowrap;">` +
              (q.status === "pending_approval" || q.status === "failed" ? `<button class="btn-outline btn-sm" onclick="window.KPRSocialStudio.decideQueue(${q.id},'approve_now')">Onayla</button> ` : "") +
              (q.status === "pending_approval" ? `<button class="btn-outline btn-sm" onclick="window.KPRSocialStudio.decideQueue(${q.id},'reject')">İptal</button> ` : "") +
              `<button class="btn-outline btn-sm" onclick="window.KPRSocialStudio.decideQueue(${q.id},'delete')">Sil</button>` +
            `</td>` +
          `</tr>`
        );
      })
      .join("");
  }

  async function decideQueue(queueId, action) {
    try {
      await root.KPRFirebase.patronCallRpc("rpc_patron_social_decide", { p_queue_id: queueId, p_action: action });
      toast("Kuyruk güncellendi ✓");
      await loadQueue();
    } catch (e) {
      toast("İşlem hatası: " + e.message);
    }
  }

  async function triggerCloudStudio(action) {
    const tok = localStorage.getItem("kpr_gh_token");
    if (!tok) {
      toast("Önce Sistem & Ayarlar sekmesinden GitHub Token bağlayın.");
      return;
    }
    try {
      const inputs = { action };
      if (action === "prepare" && SS.form.source_id) {
        inputs.source_type = SS.form.source_type;
        inputs.source_id = SS.form.source_id;
      }
      const r = await fetch("https://api.github.com/repos/Hesso04/kamupersonelrehberi/actions/workflows/social_studio_autopilot.yml/dispatches", {
        method: "POST",
        headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" },
        body: JSON.stringify({ ref: "main", inputs })
      });
      if (r.status === 204 || r.ok) {
        toast(`Bulut Sosyal Medya Otopilotu tetiklendi (${action}) ✓`);
      } else {
        throw new Error("HTTP " + r.status);
      }
    } catch (e) {
      toast("GitHub dispatch hatası: " + e.message);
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
     STREAMLIT'TEN TAŞINAN META TOKEN ASİSTANI, DB ANAHTAR KASASI & MANUEL İLAN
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
        badge.textContent = `IG Token: ${igOk ? "Kayıtlı (" + st.INSTAGRAM_ACCESS_TOKEN.masked + ")" : "Eksik"} • TG Bot: ${tgOk ? "Kayıtlı (" + st.TELEGRAM_BOT_TOKEN.masked + ")" : "Eksik"}`;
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
      toast(`Veritabanı anahtarları güncellendi (${res?.updated_count || 0} alan) ✓`);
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
    if (out) out.textContent = "Meta Graph API v19.0 ile belirteç ve bağlı Instagram hesapları sorgulanıyor...";
    try {
      const [meR, accR] = await Promise.all([
        fetch(`https://graph.facebook.com/v19.0/me?fields=id,name&access_token=${encodeURIComponent(tok)}`),
        fetch(`https://graph.facebook.com/v19.0/me/accounts?fields=id,name,instagram_business_account{id,username,name}&access_token=${encodeURIComponent(tok)}`)
      ]);
      const meData = await meR.json();
      if (!meR.ok || meData.error) {
        throw new Error(meData?.error?.message || ("HTTP " + meR.status));
      }
      const accData = accR.ok ? await accR.json() : { data: [] };
      const pages = accData.data || [];
      let igFound = null;
      pages.forEach((p) => {
        if (!igFound && p.instagram_business_account) {
          igFound = { page_id: p.id, page_name: p.name, ...p.instagram_business_account };
        }
      });
      if (igFound) {
        const igInp = document.getElementById("ss-ig-acc-inp");
        const fbInp = document.getElementById("ss-fb-page-inp");
        if (igInp) igInp.value = igFound.id || "";
        if (fbInp) fbInp.value = igFound.page_id || "";
        if (out) out.innerHTML = `✅ <strong>Aktif!</strong> Kullanıcı: ${escHtml(meData.name)} • Bulunan IG: <strong>@${escHtml(igFound.username || igFound.id)}</strong> (ID otomatik dolduruldu; "DB'ye Kaydet" butonuna basın).`;
      } else {
        if (out) out.textContent = `✅ Token geçerli (${meData.name}), ancak bağlı Instagram Business hesabı dönmedi.`;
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

  async function testTelegramBot() {
    const tok = (document.getElementById("ss-tg-bot-inp")?.value || "").trim();
    const out = document.getElementById("ss-meta-diag-out");
    if (!tok) {
      toast("Canlı test için Telegram Bot Token kutusuna token girin.");
      return;
    }
    try {
      const r = await fetch(`https://api.telegram.org/bot${encodeURIComponent(tok)}/getMe`);
      const d = await r.json();
      if (!d.ok) throw new Error(d.description || "Bot token geçersiz");
      if (out) out.textContent = `✅ Telegram Botu Aktif: @${d.result.username} (${d.result.first_name})`;
      toast("Telegram botu doğrulandı ✓");
    } catch (e) {
      if (out) out.textContent = "❌ Telegram Hatası: " + e.message;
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
      if (st) st.textContent = `✅ İlan DB'ye eklendi (#${res.id}). Sitede görünmesi için "Ajan Takibi → Hygiene/Tam Tarama" ile yayınlayın.`;
      toast(`Resmi ilan eklendi (#${res.id}) ✓`);
    } catch (e) {
      if (st) st.textContent = "❌ Hata: " + e.message;
    }
  }

  root.KPRSocialStudio = {
    init,
    loadQueue,
    saveConfig,
    suggestBestCandidate,
    selectTemplate,
    onCandidateChange,
    onFieldInput,
    updateRow,
    downloadHD,
    copyCaption,
    enqueuePost,
    decideQueue,
    triggerCloudStudio,
    pickLogo,
    loadChannelSettings,
    saveChannelSettings,
    diagnoseAndDiscoverMeta,
    exchangeMetaLongLivedToken,
    testTelegramBot,
    submitManualJob
  };
})(window);
