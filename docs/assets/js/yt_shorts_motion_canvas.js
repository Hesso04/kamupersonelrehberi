/* ==========================================================================
   KAMU PERSONEL REHBERİ — SİNEMATİK FEED MOTION STUDIO (v2.1.0)
   1080×1920 (9:16) V1 Master Feed Kimliği + 2.5D Sinematik Kamera Hareketi
   + Hibrit Video Klibi Desteği + Kelime Kelime Haber Jeneriği Yazı Akışı
   + Frame-0 Kapak Karesi + IG Reels Tam Ekran (4:5 Grid) & YT Shorts Güvenli Alan
   + Kapanış Takip/Kaydet & Abone Etkileşim Barı + FastStart H.264/AAC MP4 Export
   ========================================================================== */
(function (root) {
  "use strict";

  const W = 1080;
  const H = 1920;

  const THEMES = {
    gold_prestige: {
      key: "gold_prestige",
      label: "🏛️ V1 Altın Prestij (Feed Kimliği)",
      accent: "#F5B82E",
      gold: "#F5B82E",
      badgeRed: "#C81E1E",
      dotColor: "#EF4444",
      bgBase: "#06080C",
      bgMid: "#0E131D",
      tintRgb: "6, 8, 12",
      scrimTop: 0.78,
      scrimMid: 0.04,
      scrimBot: 0.94,
      bokehColors: ["rgba(245, 184, 46, 0.24)", "rgba(255, 255, 255, 0.14)", "rgba(251, 191, 36, 0.18)"]
    },
    breaking_crimson: {
      key: "breaking_crimson",
      label: "🚨 Son Dakika Kırmızı Bülten",
      accent: "#EF4444",
      gold: "#F5B82E",
      badgeRed: "#B91C1C",
      dotColor: "#EF4444",
      bgBase: "#0C0608",
      bgMid: "#1B0B10",
      tintRgb: "12, 6, 8",
      scrimTop: 0.80,
      scrimMid: 0.06,
      scrimBot: 0.95,
      bokehColors: ["rgba(239, 68, 68, 0.24)", "rgba(245, 184, 46, 0.18)", "rgba(255, 255, 255, 0.11)"]
    },
    midnight_navy: {
      key: "midnight_navy",
      label: "🌌 Gece Devlet Laciverti",
      accent: "#38BDF8",
      gold: "#F5B82E",
      badgeRed: "#0284C7",
      bgBase: "#050A14",
      bgMid: "#0C182D",
      tintRgb: "5, 10, 20",
      scrimTop: 0.78,
      scrimMid: 0.05,
      scrimBot: 0.95,
      bokehColors: ["rgba(56, 189, 248, 0.22)", "rgba(245, 184, 46, 0.18)", "rgba(255, 255, 255, 0.12)"]
    }
  };

  const CAMERA_MODES = {
    gimbal_orbit: { key: "gimbal_orbit", label: "🎥 Sinematik Gimbal (Önerilen)" },
    drone_push: { key: "drone_push", label: "🚁 Drone Yaklaşma" },
    editorial_pan: { key: "editorial_pan", label: "🎞️ Yatay Sinema Panı" },
    subtle_breathe: { key: "subtle_breathe", label: "✨ Hafif Canlı Nefes" }
  };

  const BOKEH_SEEDS = [
    { x: 0.14, y: 0.28, r: 4.5, sp: 0.28, ph: 0.3, ci: 0 },
    { x: 0.78, y: 0.22, r: 6.2, sp: 0.22, ph: 1.4, ci: 1 },
    { x: 0.31, y: 0.42, r: 3.8, sp: 0.34, ph: 2.1, ci: 2 },
    { x: 0.63, y: 0.35, r: 5.0, sp: 0.26, ph: 3.2, ci: 0 },
    { x: 0.22, y: 0.56, r: 4.0, sp: 0.31, ph: 4.0, ci: 1 },
    { x: 0.84, y: 0.49, r: 5.6, sp: 0.20, ph: 0.9, ci: 2 },
    { x: 0.48, y: 0.26, r: 3.4, sp: 0.37, ph: 2.8, ci: 0 },
    { x: 0.55, y: 0.58, r: 4.6, sp: 0.25, ph: 5.1, ci: 1 },
    { x: 0.11, y: 0.45, r: 3.2, sp: 0.29, ph: 1.7, ci: 2 },
    { x: 0.71, y: 0.61, r: 4.2, sp: 0.23, ph: 3.9, ci: 0 },
    { x: 0.39, y: 0.19, r: 5.4, sp: 0.19, ph: 4.6, ci: 1 },
    { x: 0.90, y: 0.34, r: 3.6, sp: 0.33, ph: 0.5, ci: 2 }
  ];

  const TR_UPPER_MAP = { i: "İ", ı: "I", ğ: "Ğ", ü: "Ü", ş: "Ş", ö: "Ö", ç: "Ç" };
  const TR_LOWER_MAP = { İ: "i", I: "ı", Ğ: "ğ", Ü: "ü", Ş: "ş", Ö: "ö", Ç: "ç" };
  const trUpper = (s) => String(s || "").replace(/[iığüşöç]/g, (ch) => TR_UPPER_MAP[ch] || ch).toUpperCase();
  const trLower = (s) => String(s || "").replace(/[İIĞÜŞÖÇ]/g, (ch) => TR_LOWER_MAP[ch] || ch).toLowerCase();

  const clamp01 = (v) => Math.max(0, Math.min(1, v));
  const prog = (t, t0, t1) => clamp01((t - t0) / Math.max(0.001, t1 - t0));
  const easeOutCubic = (x) => 1 - Math.pow(1 - clamp01(x), 3);
  const easeInOutSine = (x) => -(Math.cos(Math.PI * clamp01(x)) - 1) / 2;
  const easeOutBack = (x) => {
    const t = clamp01(x);
    const c1 = 1.45;
    const c3 = c1 + 1;
    return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
  };

  function resolveTheme(themeKey, isNews) {
    const k = String(themeKey || "auto").trim().toLowerCase();
    if (THEMES[k]) return k;
    return isNews ? "breaking_crimson" : "gold_prestige";
  }

  function resolveCameraMode(mode) {
    const m = String(mode || "gimbal_orbit").trim().toLowerCase();
    if (CAMERA_MODES[m]) return m;
    return "gimbal_orbit";
  }

  function getSafeBox(safeProfile) {
    if (String(safeProfile || "shorts").toLowerCase() === "reels") {
      return {
        profile: "reels",
        // Tam ekran mimari çerçeve & simetrik üst Masthead
        frameLeft: 28,
        frameRight: 1052,
        frameTop: 58,
        frameBottom: 1862,
        mastLeft: 56,
        mastRight: 1024,
        mastW: 968,
        top: 132,
        // İçerik alanı (IG sağ ikon rayı x>945'i temizler, 4:5 profil gridde optik merkezli)
        left: 68,
        right: 936,
        w: 868,
        cx: 502,
        // Dikey ritim (4:5 profil grid y=285..1635 ve IG alt UI y>1645 üstünde)
        eyeY: 836,
        headStartY3: 920,
        headStartY2: 956,
        subY: 1350,
        followPillY: 1446,
        footerLeft: 56,
        footerRight: 936,
        footerY: 1554,
        progressLeft: 56,
        progressRight: 1024,
        progressY: 1606,
        bottom: 1635,
        watermarkX: 966,
        watermarkY: 292
      };
    }
    return {
      profile: "shorts",
      frameLeft: 36,
      frameRight: 924,
      frameTop: 138,
      frameBottom: 1498,
      mastLeft: 52,
      mastRight: 910,
      mastW: 858,
      top: 145,
      left: 52,
      right: 910,
      w: 858,
      cx: 481,
      eyeY: 824,
      headStartY3: 910,
      headStartY2: 948,
      subY: 1330,
      followPillY: 1390,
      footerLeft: 52,
      footerRight: 910,
      footerY: 1450,
      progressLeft: 52,
      progressRight: 910,
      progressY: 1490,
      bottom: 1495,
      watermarkX: 866,
      watermarkY: 290
    };
  }

  function roundRectPath(ctx, x, y, w, h, r) {
    const rad = Math.max(0, Math.min(r, w / 2, h / 2));
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.arcTo(x + w, y, x + w, y + h, rad);
    ctx.arcTo(x + w, y + h, x, y + h, rad);
    ctx.arcTo(x, y + h, x, y, rad);
    ctx.arcTo(x, y, x + w, y, rad);
    ctx.closePath();
  }

  function wordSafeTrunc(s, maxLen) {
    const txt = String(s || "").replace(/\s+/g, " ").trim();
    if (txt.length <= maxLen) return txt;
    let cut = txt.slice(0, maxLen);
    const sp = cut.lastIndexOf(" ");
    if (sp >= Math.floor(maxLen * 0.45)) cut = cut.slice(0, sp);
    return cut.replace(/[\s,;:\-–—]+$/, "");
  }

  function smartInstHeadline(inst, maxLen = 28) {
    let s = trUpper(String(inst || "KAMU KURUMU").replace(/\s+/g, " ").trim());
    if (s.length > maxLen) s = s.replace(/^T\.?\s*C\.?\s+/, "").trim();
    if (s.length > maxLen) s = s.replace(/\s+REKTÖRLÜĞÜ(?:NDEN)?$/, "").trim();
    if (s.length > maxLen) s = s.replace(/\s+BELEDİYE\s+BAŞKANLIĞI(?:NDAN)?$/, " BELEDİYESİ").trim();
    if (s.length > maxLen) s = s.replace(/\s+GENEL\s+MÜDÜRLÜĞÜ(?:NDEN)?$/, " GM").trim();
    if (s.length > maxLen) {
      s = s.replace(/\s+(?:BAŞKANLIĞI|BAKANLIĞI|MÜDÜRLÜĞÜ)(?:NDAN|NDEN)?$/, (m) => m.includes("BAKANLIĞ") ? " BAK." : "").trim();
    }
    return wordSafeTrunc(s, maxLen) || "KAMU KURUMU";
  }

  function dedupeMetaItems(items, fallbacks) {
    const norm = (v) => trLower(String(v || "")).replace(/î/g, "i").replace(/â/g, "a").replace(/û/g, "u").replace(/[^a-z0-9çğışöü]/g, "");
    const pool = ["KPSS / KILAVUZ", "GÜNCEL DUYURU", "DETAYLAR AÇIKLAMADA", "TÜRKİYE GENELİ"];
    const out = [];
    const seen = new Set();
    for (let i = 0; i < Math.min(3, items.length); i++) {
      let cand = trUpper(String(items[i] || "").trim()).slice(0, 24);
      let key = norm(cand);
      if (!key || seen.has(key)) {
        const alt = trUpper(String((fallbacks && fallbacks[i]) || "GÜNCEL DUYURU")).slice(0, 24);
        const altKey = norm(alt);
        if (altKey && !seen.has(altKey)) {
          cand = alt;
          key = altKey;
        } else {
          cand = "";
          for (const fb of pool) {
            const fk = norm(fb);
            if (!seen.has(fk)) { cand = fb; key = fk; break; }
          }
        }
      }
      if (cand && !seen.has(key)) {
        seen.add(key);
        out.push(cand);
      }
    }
    return out;
  }

  function extractFeedModel(form, isNews) {
    const f = form || {};
    const tpl = f.template_type || (isNews ? "son_dakika_bulten" : "kurumsal_ilan");
    const statusRaw = trUpper(f.top_badge || f.ust_rozet || (isNews ? "SON DAKİKA" : (tpl === "coklu_kadro" ? "ÇOKLU ALIM" : "YENİ İLAN")));
    const statusTxt = statusRaw.replace("YENİ İLAN GELDİ", "YENİ İLAN").slice(0, 20);
    const eyebrowTxt = trUpper(f.eyebrow_text || f.top_right_tag || f.eyebrow || (isNews ? "RESMİ BÜLTEN" : "RESMİ PERSONEL ALIMI")).slice(0, 32);

    const now = new Date();
    const months = ["OCAK", "ŞUBAT", "MART", "NİSAN", "MAYIS", "HAZİRAN", "TEMMUZ", "AĞUSTOS", "EYLÜL", "EKİM", "KASIM", "ARALIK"];
    const fallbackDate = `${now.getDate()} ${months[now.getMonth()]} ${now.getFullYear()} • ${isNews ? "BÜLTEN" : "RESMİ"}`;
    const dateTxt = trUpper(String(f.date_text || f.tarih || fallbackDate)).slice(0, 34);

    let l1 = trUpper(String(f.line1_manual || f.line1 || "").trim());
    let l2 = trUpper(String(f.line2_manual || f.line2 || "").trim());
    let l3 = trUpper(String(f.line3 || "").trim());
    if (!l1 || !l2) {
      const head = trUpper(String(f.headline || f.kurum_adi || f.institution_title || f.institution_chip || "KAMU KURUMU").replace(/\s+/g, " ").trim());
      const sub = trUpper(String(f.subheadline || f.alt_baslik || f.subtitle || "").replace(/\s+/g, " ").trim());
      if (isNews) {
        const words = head.split(" ").filter(Boolean);
        const lines = [];
        let cur = "";
        for (const w of words) {
          const cand = cur ? `${cur} ${w}` : w;
          if (cand.length <= 22 || !cur) cur = cand;
          else { lines.push(cur); cur = w; if (lines.length === 2) break; }
        }
        if (cur) lines.push(cur);
        while (lines.length < 3) lines.push(lines.length === 1 ? "RESMİ DUYURU" : "DETAYLAR AÇIKLAMADA");
        l1 = l1 || wordSafeTrunc(lines[0], 26);
        l2 = l2 || wordSafeTrunc(lines[1], 26);
        l3 = f.line3_manual ? l3 : (l3 || wordSafeTrunc(lines[2], 26));
      } else {
        const instU = smartInstHeadline(head, 26);
        const cleanSub = sub.replace(/^['’]?(?:NDEN|NDAN|DEN|DAN|TEN|TAN)\b[\s\-–—:,.]*/i, "").trim();
        const safeSub = cleanSub.length >= 4 ? cleanSub : "PERSONEL ALIMI";
        const isUpcoming = Boolean(f.is_upcoming) || /YAKLAŞAN/.test(statusTxt);
        const hasVerified = Boolean(f.date_verified || f.son_basvuru || f.deadline_text || f.application_end_date);
        const tailFallback = isUpcoming ? trUpper(f.line3_upcoming || "BAŞVURULARI YAKINDA") : (hasVerified ? "BAŞVURULARI BAŞLADI" : "RESMİ DUYURU YAYIMLANDI");
        l1 = l1 || instU;
        l2 = l2 || wordSafeTrunc(safeSub, 24) || "PERSONEL ALIMI";
        l3 = f.line3_manual ? l3 : (l3 || tailFallback);
      }
    }
    l1 = l1.slice(0, 32);
    l2 = l2.slice(0, 30);
    l3 = l3.slice(0, 30);

    // Meta 3'lü şerit (tekrarsız)
    const fallbacks = isNews
      ? ["RESMİ BÜLTEN", `${now.getDate()} ${months[now.getMonth()]} ${now.getFullYear()}`, "KILAVUZ YAYINDA"]
      : ["KPSS / KILAVUZ", "GÜNCEL DUYURU", "TÜRKİYE GENELİ"];

    let metaItems = [];
    if (Array.isArray(f.meta_items) && f.meta_items.length) {
      metaItems = dedupeMetaItems(f.meta_items.slice(0, 3), fallbacks);
    } else {
      const map = {};
      (Array.isArray(f.rows) ? f.rows : []).forEach((r) => {
        if (r && r.label) map[trLower(r.label)] = String(r.value || "").trim();
      });
      if (isNews) {
        metaItems = dedupeMetaItems([map["kategori"] || "RESMİ BÜLTEN", map["yayın tarihi"] || fallbacks[1], "KILAVUZ YAYINDA"], fallbacks);
      } else {
        let kpss = map["kpss şartı"] || f.kpss_text || f.kpss || "KPSS / KILAVUZ";
        if (/aranmıyor|şartsız/i.test(kpss)) kpss = "KPSS ŞARTSIZ";
        else {
          const clean = kpss.replace(/\bP\d{1,3}\b/gi, "").replace(/\b20\d{2}\b/g, "");
          const mp = clean.match(/\b([5-9]\d)\b/);
          kpss = mp ? `KPSS ${mp[1]}+` : ((kpss.length > 18 || /k[ıiî]lavuz/i.test(kpss)) ? "KPSS / KILAVUZ" : kpss);
        }
        let dl = map["son başvuru"] || f.deadline_text || f.son_basvuru || "GÜNCEL DUYURU";
        if (/k[ıiî]lavuz/i.test(dl)) dl = "GÜNCEL DUYURU";
        else if (!/güncel|son:/i.test(dl)) dl = `SON: ${dl}`;
        let city = map["görev yeri"] || f.city_text || f.sehir || "TÜRKİYE GENELİ";
        if (/81 il|belirtil|k[ıiî]lavuz/i.test(city)) city = "TÜRKİYE GENELİ";
        metaItems = dedupeMetaItems([kpss, dl, city], fallbacks);
      }
    }
    if (Array.isArray(f.meta_manual)) {
      for (let i = 0; i < 3; i++) {
        const ov = f.meta_manual[i];
        if (ov !== null && ov !== undefined && String(ov).trim() !== "") {
          metaItems[i] = trUpper(String(ov).trim()).slice(0, 26);
        }
      }
    }

    const cuePrefix = String(f.cue_prefix || (isNews ? "Resmî duyuru metni ve tüm detaylar" : "Tüm başvuru şartları ve resmî kılavuz")).slice(0, 56);
    const cueHighlight = String(f.cue_highlight || "açıklamada ↓").slice(0, 22);
    let sourceTxt = String(f.source_text || f.institution_chip || "T.C. Resmî Kaynak").trim();
    if (!/^kaynak:/i.test(sourceTxt)) sourceTxt = `Kaynak: ${wordSafeTrunc(sourceTxt, 24)}`;
    sourceTxt = sourceTxt.slice(0, 32);

    return { statusTxt, eyebrowTxt, dateTxt, l1, l2, l3, metaItems, cuePrefix, cueHighlight, sourceTxt };
  }

  function buildWordPhrases(scriptText, durationSec) {
    const words = String(scriptText || "").trim().split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    const speechDur = Math.max(2.6, Math.min(durationSec * 0.78, words.length * 0.40));
    const weights = words.map((w) => Math.max(2, w.replace(/[^\wçğıöşüÇĞİÖŞÜ]/g, "").length) + (/[.!?]$/.test(w) ? 2.2 : 0));
    const totalW = weights.reduce((a, b) => a + b, 0) || 1;
    let cur = 0.42;
    const timed = words.map((w, i) => {
      const d = speechDur * (weights[i] / totalW);
      const item = { text: w, start: cur, end: cur + d };
      cur += d;
      return item;
    });
    const phrases = [];
    let buf = [];
    let chLen = 0;
    for (const item of timed) {
      if (buf.length && (buf.length >= 4 || chLen + item.text.length > 26)) {
        phrases.push({ start: buf[0].start, end: buf[buf.length - 1].end, words: buf });
        buf = [];
        chLen = 0;
      }
      buf.push(item);
      chLen += item.text.length + 1;
      if (/[.!?]$/.test(item.text) && buf.length >= 2) {
        phrases.push({ start: buf[0].start, end: buf[buf.length - 1].end, words: buf });
        buf = [];
        chLen = 0;
      }
    }
    if (buf.length) phrases.push({ start: buf[0].start, end: buf[buf.length - 1].end, words: buf });
    return phrases;
  }

  function loadCorsImage(url) {
    return new Promise((resolve) => {
      if (!url) { resolve(null); return; }
      const img = new Image();
      if (!/^data:/i.test(url) && !/^blob:/i.test(url)) img.crossOrigin = "anonymous";
      const timer = setTimeout(() => resolve(null), 5000);
      img.onload = () => { clearTimeout(timer); resolve(img); };
      img.onerror = () => { clearTimeout(timer); resolve(null); };
      img.src = url;
    });
  }

  function loadVideoElement(url) {
    return new Promise((resolve) => {
      if (!url || typeof document === "undefined") { resolve(null); return; }
      const v = document.createElement("video");
      v.muted = true;
      v.loop = true;
      v.playsInline = true;
      v.preload = "auto";
      if (!/^data:/i.test(url) && !/^blob:/i.test(url)) v.crossOrigin = "anonymous";
      let done = false;
      const fin = (res) => {
        if (done) return;
        done = true;
        clearTimeout(tm);
        resolve(res);
      };
      const tm = setTimeout(() => fin(null), 6000);
      v.onloadeddata = () => fin(v.videoWidth > 0 && v.videoHeight > 0 ? v : null);
      v.onerror = () => fin(null);
      v.src = url;
    });
  }

  function seekVideoFrame(videoEl, targetSec) {
    return new Promise((resolve) => {
      if (!videoEl || !videoEl.videoWidth || !Number.isFinite(videoEl.duration) || videoEl.duration <= 0) {
        resolve();
        return;
      }
      const clamped = Math.max(0, Math.min(videoEl.duration - 0.04, targetSec % videoEl.duration));
      if (Math.abs(videoEl.currentTime - clamped) < 0.016) {
        resolve();
        return;
      }
      let finished = false;
      const done = () => {
        if (finished) return;
        finished = true;
        clearTimeout(tm);
        videoEl.removeEventListener("seeked", done);
        resolve();
      };
      const tm = setTimeout(done, 250);
      videoEl.addEventListener("seeked", done, { once: true });
      try {
        videoEl.currentTime = clamped;
      } catch (_) {
        done();
      }
    });
  }

  /* ==========================================================================
     2.5D SİNEMATİK KAMERA HAREKETİ & HİBRİT ARKA PLAN ÇİZİCİSİ
     ========================================================================== */
  function _computeCameraTransform(camMode, pAll, t, isCoverFrame) {
    if (isCoverFrame) {
      return { scale: 1.03, tx: 0, ty: -14 };
    }
    const e = easeInOutSine(pAll);
    if (camMode === "drone_push") {
      return {
        scale: 1.01 + 0.17 * e,
        tx: Math.sin(t * 0.42) * 10,
        ty: 18 - 44 * e
      };
    }
    if (camMode === "editorial_pan") {
      return {
        scale: 1.14 + 0.02 * Math.sin(t * 0.55),
        tx: (e - 0.5) * -86,
        ty: Math.sin(t * 0.48) * 10 - 12
      };
    }
    if (camMode === "subtle_breathe") {
      return {
        scale: 1.02 + 0.05 * e + 0.008 * Math.sin(t * 0.9),
        tx: Math.sin(t * 0.35) * 8,
        ty: Math.cos(t * 0.28) * 8 - 10
      };
    }
    // gimbal_orbit (varsayılan)
    return {
      scale: 1.03 + 0.12 * e + 0.008 * Math.sin(t * 0.85),
      tx: Math.sin(t * 0.52) * 24 + (e - 0.5) * -18,
      ty: Math.sin(t * 0.36) * 14 + (0.5 - e) * 22 - 12
    };
  }

  function _drawCoverMedia(ctx, media, mediaW, mediaH, scale, tx, ty, bgPosYRatio) {
    const baseScale = Math.max(W / mediaW, H / mediaH);
    const drawW = mediaW * baseScale * scale;
    const drawH = mediaH * baseScale * scale;
    const posY = Math.max(0.0, Math.min(0.65, bgPosYRatio));
    const dx = (W - drawW) / 2 + tx;
    const dy = (H - drawH) * posY + ty;
    ctx.drawImage(media, dx, dy, drawW, drawH);
  }

  function drawBackgroundLayer(ctx, state, th, t, dur, isCoverFrame) {
    const pAll = clamp01(t / Math.max(0.1, dur));
    const camMode = resolveCameraMode(state.cameraMode);
    const cam = _computeCameraTransform(camMode, pAll, t, isCoverFrame);
    const form = state.form || {};
    const bgPosYRatio = Number.isFinite(Number(form.bg_pos_y)) ? (Number(form.bg_pos_y) / 100) : 0.20;

    // 1. Baz koyu zemin
    ctx.fillStyle = th.bgBase;
    ctx.fillRect(0, 0, W, H);

    const vEl = state.bgVideoEl;
    const hasVideo = Boolean(vEl && vEl.readyState >= 2 && vEl.videoWidth > 0 && vEl.videoHeight > 0);
    const img = state.bgImg;
    const hasImg = Boolean(img && img.width > 0 && img.height > 0);

    ctx.save();
    if (hasVideo) {
      const vScale = isCoverFrame ? 1.02 : (1.02 + 0.04 * pAll);
      _drawCoverMedia(ctx, vEl, vEl.videoWidth, vEl.videoHeight, vScale, 0, 0, 0.35);
    } else if (hasImg) {
      _drawCoverMedia(ctx, img, img.width, img.height, cam.scale, cam.tx, cam.ty, bgPosYRatio);
    } else {
      const g = ctx.createLinearGradient(0, 0, W, H);
      g.addColorStop(0, th.bgMid);
      g.addColorStop(0.45, th.bgBase);
      g.addColorStop(1, th.bgMid);
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, W, H);
      const rg = ctx.createRadialGradient(W * 0.45 + cam.tx * 2, H * 0.30, 40, W * 0.45, H * 0.30, 680);
      rg.addColorStop(0, th.bokehColors[0]);
      rg.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = rg;
      ctx.fillRect(0, 0, W, H);
    }
    ctx.restore();

    // 2. Hafif sinematik kontrast & kadifemsi V1 scrim (orta fotoğraf penceresi açık!)
    const sK = Math.max(0.75, Math.min(1.22, Number(form.scrim_strength) || 1.0));
    const a = (v) => Math.min(0.99, Math.max(0, v * sK));
    const scrim = ctx.createLinearGradient(0, 0, 0, H);
    scrim.addColorStop(0.00, `rgba(${th.tintRgb}, ${a(0.90).toFixed(3)})`);
    scrim.addColorStop(0.11, `rgba(${th.tintRgb}, ${a(th.scrimTop).toFixed(3)})`);
    scrim.addColorStop(0.20, `rgba(${th.tintRgb}, ${a(0.28).toFixed(3)})`);
    scrim.addColorStop(0.32, `rgba(${th.tintRgb}, ${th.scrimMid.toFixed(3)})`);
    scrim.addColorStop(0.44, `rgba(${th.tintRgb}, ${a(0.54).toFixed(3)})`);
    scrim.addColorStop(0.56, `rgba(${th.tintRgb}, ${a(0.86).toFixed(3)})`);
    scrim.addColorStop(0.72, `rgba(${th.tintRgb}, ${a(th.scrimBot).toFixed(3)})`);
    scrim.addColorStop(1.00, th.bgBase);
    ctx.fillStyle = scrim;
    ctx.fillRect(0, 0, W, H);

    // 3. Radial Vignette
    const vig = ctx.createRadialGradient(W * 0.46, H * 0.31, 220, W * 0.46, H * 0.42, 1080);
    vig.addColorStop(0, "rgba(0,0,0,0)");
    vig.addColorStop(1, "rgba(0,0,0,0.48)");
    ctx.fillStyle = vig;
    ctx.fillRect(0, 0, W, H);

    // 4. Yumuşak diyagonal sinema ışık süpürmesi (canlılık)
    if (!isCoverFrame) {
      const sweepX = -320 + ((t * 145) % (W + 760));
      const sw = ctx.createLinearGradient(sweepX - 180, 0, sweepX + 180, 760);
      sw.addColorStop(0, "rgba(255,255,255,0)");
      sw.addColorStop(0.5, th.key === "breaking_crimson" ? "rgba(239,68,68,0.06)" : "rgba(245,184,46,0.07)");
      sw.addColorStop(1, "rgba(255,255,255,0)");
      ctx.fillStyle = sw;
      ctx.fillRect(0, 0, W, 980);
    }

    // 5. Yüzen atmosferik bokeh toz parçacıkları
    ctx.save();
    for (let i = 0; i < BOKEH_SEEDS.length; i++) {
      const b = BOKEH_SEEDS[i];
      const bx = (b.x + Math.sin(t * b.sp + b.ph) * 0.025) * W;
      const by = (b.y + Math.cos(t * (b.sp * 0.8) + b.ph) * 0.022 - (isCoverFrame ? 0 : (t * 0.008) % 0.14)) * H;
      const alphaMul = isCoverFrame ? 0.55 : (0.55 + 0.45 * Math.sin(t * 1.4 + b.ph));
      ctx.globalAlpha = alphaMul;
      ctx.fillStyle = th.bokehColors[b.ci];
      ctx.beginPath();
      ctx.arc(bx, by < 140 ? by + 560 : by, b.r * (1 + 0.25 * Math.sin(t + b.ph)), 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  /* ==========================================================================
     V1 MASTER ÇERÇEVE, MASTHEAD & FİLİGRAN
     ========================================================================== */
  function _drawWatermark(ctx, x, y, alpha) {
    if (alpha <= 0.01) return;
    ctx.save();
    ctx.translate(x, y);
    ctx.globalAlpha = alpha;
    ctx.strokeStyle = "#FFFFFF";
    ctx.lineWidth = 2.4;
    ctx.beginPath();
    ctx.arc(0, 0, 44, 0, Math.PI * 2);
    ctx.stroke();

    ctx.setLineDash([4, 5]);
    ctx.lineWidth = 1.1;
    ctx.globalAlpha = alpha * 0.55;
    ctx.beginPath();
    ctx.arc(0, 0, 38, 0, Math.PI * 2);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.globalAlpha = alpha * 0.95;
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "900 44px 'Montserrat','Plus Jakarta Sans',sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("K", 0, 2);
    ctx.restore();
  }

  function _drawArchitecturalFrame(ctx, sb, th, pFrame) {
    const { frameLeft: fl, frameRight: fr, frameTop: ft, frameBottom: fb } = sb;
    const fw = fr - fl;
    const fh = fb - ft;

    ctx.save();
    ctx.globalAlpha = pFrame;
    ctx.strokeStyle = "rgba(255,255,255,0.16)";
    ctx.lineWidth = 1.5;
    ctx.strokeRect(fl, ft, fw, fh);

    // Üst iç ince altın çizgi
    const topLine = ctx.createLinearGradient(sb.mastLeft, 0, sb.mastRight, 0);
    topLine.addColorStop(0, "rgba(245,184,46,0)");
    topLine.addColorStop(0.22, th.gold + "55");
    topLine.addColorStop(0.78, th.gold + "55");
    topLine.addColorStop(1, "rgba(245,184,46,0)");
    ctx.fillStyle = topLine;
    ctx.fillRect(sb.mastLeft, ft + 6, sb.mastW, 1.5);

    // 4 köşe altın L köşebent
    const len = 26 * easeOutCubic(pFrame);
    ctx.strokeStyle = th.gold;
    ctx.lineWidth = 3;
    ctx.beginPath();
    // TL
    ctx.moveTo(fl - 1, ft + len); ctx.lineTo(fl - 1, ft - 1); ctx.lineTo(fl + len, ft - 1);
    // TR
    ctx.moveTo(fr - len, ft - 1); ctx.lineTo(fr + 1, ft - 1); ctx.lineTo(fr + 1, ft + len);
    // BL
    ctx.moveTo(fl - 1, fb - len); ctx.lineTo(fl - 1, fb + 1); ctx.lineTo(fl + len, fb + 1);
    // BR
    ctx.moveTo(fr - len, fb + 1); ctx.lineTo(fr + 1, fb + 1); ctx.lineTo(fr + 1, fb - len);
    ctx.stroke();

    // Üst (ve Reels'te alt) orta küçük altın çentik
    ctx.fillStyle = th.gold;
    ctx.fillRect((fl + fr) / 2 - 1, ft, 2, 12);
    if (sb.profile === "reels") {
      ctx.fillRect((fl + fr) / 2 - 1, fb - 12, 2, 12);
    }
    ctx.restore();
  }

  function _drawMasthead(ctx, sb, th, model, logoImg, t, pMast, isCoverFrame) {
    const yTop = sb.top + 20;
    const shiftY = isCoverFrame ? 0 : (1 - pMast) * -18;

    ctx.save();
    ctx.globalAlpha = pMast;
    ctx.translate(0, shiftY);

    // Alt ince çizgi + uç altın şeritler
    const lineY = yTop + 74;
    ctx.fillStyle = "rgba(255,255,255,0.16)";
    ctx.fillRect(sb.mastLeft, lineY, sb.mastW, 1.5);
    ctx.fillStyle = th.accent;
    ctx.fillRect(sb.mastLeft, lineY - 0.5, 68, 2.5);
    ctx.fillRect(sb.mastRight - 68, lineY - 0.5, 68, 2.5);

    // Sol: Dairesel Logo + KAMU PERSONEL [REHBERİ]
    const logoR = 27;
    const lx = sb.mastLeft + logoR + 2;
    const ly = yTop + 31;
    ctx.save();
    ctx.beginPath();
    ctx.arc(lx, ly, logoR, 0, Math.PI * 2);
    ctx.closePath();
    ctx.fillStyle = "#0F172A";
    ctx.fill();
    ctx.clip();
    if (logoImg && logoImg.width > 0) {
      ctx.drawImage(logoImg, lx - logoR, ly - logoR, logoR * 2, logoR * 2);
    } else {
      ctx.fillStyle = "#1E293B";
      ctx.fillRect(lx - logoR, ly - logoR, logoR * 2, logoR * 2);
      ctx.fillStyle = th.gold;
      ctx.font = "900 22px 'Montserrat',sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("K", lx, ly + 1);
    }
    ctx.restore();
    ctx.strokeStyle = "rgba(255,255,255,0.34)";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(lx, ly, logoR, 0, Math.PI * 2);
    ctx.stroke();

    const bx = lx + logoR + 14;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "900 21px 'Montserrat','Plus Jakarta Sans',sans-serif";
    ctx.fillText("KAMU PERSONEL", bx, yTop + 21);
    const kpW = ctx.measureText("KAMU PERSONEL").width;

    // Kırmızı/Accent REHBERİ rozeti
    const rx = bx + kpW + 9;
    const ry = yTop + 8;
    const rw = 94;
    const rh = 24;
    roundRectPath(ctx, rx, ry, rw, rh, 3);
    ctx.fillStyle = th.badgeRed;
    ctx.fill();
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "800 13px 'Montserrat','Plus Jakarta Sans',sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("REHBERİ", rx + rw / 2, ry + rh / 2 + 0.5);

    ctx.textAlign = "left";
    ctx.fillStyle = "rgba(255,255,255,0.74)";
    ctx.font = "700 11px 'Montserrat','Plus Jakarta Sans',sans-serif";
    ctx.fillText("GÜNCEL • DOĞRU • HIZLI", bx, yTop + 47);

    // Sağ: Nabız atan nokta + YENİ İLAN / SON DAKİKA + tarih
    const pulse = isCoverFrame ? 1.0 : (0.7 + 0.3 * Math.sin(t * 6.0));
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    ctx.font = "800 19px 'Montserrat','Plus Jakarta Sans',sans-serif";
    const statusW = ctx.measureText(model.statusTxt).width;
    const dotX = sb.mastRight - statusW - 18;
    const dotY = yTop + 21;

    ctx.save();
    ctx.globalAlpha = 0.28 * pulse * pMast;
    ctx.fillStyle = th.dotColor;
    ctx.beginPath();
    ctx.arc(dotX, dotY, 12 * (0.85 + 0.25 * pulse), 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    ctx.fillStyle = th.dotColor;
    ctx.beginPath();
    ctx.arc(dotX, dotY, 6, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = th.accent;
    ctx.fillText(model.statusTxt, sb.mastRight, dotY + 1);

    ctx.fillStyle = "rgba(255,255,255,0.68)";
    ctx.font = "600 11.5px 'Montserrat','Plus Jakarta Sans',sans-serif";
    ctx.fillText(model.dateTxt, sb.mastRight, yTop + 47);

    ctx.restore();
  }

  /* ==========================================================================
     HABER JENERİĞİ STİLİ KELİME KELİME MANŞET ÇİZİCİSİ
     ========================================================================== */
  function _fitHeadlineFontSize(ctx, lines, maxW) {
    let size = 78;
    const minSize = 48;
    while (size >= minSize) {
      ctx.font = `800 ${size}px 'Barlow Condensed','Montserrat',sans-serif`;
      let allFit = true;
      for (const ln of lines) {
        if (!ln) continue;
        if (ctx.measureText(ln).width > maxW) {
          allFit = false;
          break;
        }
      }
      if (allFit) return size;
      size -= 2;
    }
    return minSize;
  }

  function _drawWordLine(ctx, lineText, y, fontSize, color, sb, t, lineStartSec, wordStepSec, isCoverFrame, shimmerX, isAccentLine) {
    if (!lineText) return 0;
    const words = lineText.split(/\s+/).filter(Boolean);
    if (!words.length) return 0;

    ctx.font = `800 ${fontSize}px 'Barlow Condensed','Montserrat',sans-serif`;
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";

    const spaceW = ctx.measureText(" ").width;
    const widths = words.map((w) => ctx.measureText(w).width);
    const totalW = widths.reduce((a, b) => a + b, 0) + spaceW * Math.max(0, words.length - 1);
    let curX = sb.cx - totalW / 2;

    for (let i = 0; i < words.length; i++) {
      const w = words[i];
      const ww = widths[i];
      const wStart = lineStartSec + i * wordStepSec;
      const p = isCoverFrame ? 1 : prog(t, wStart, wStart + 0.30);
      if (p > 0.005) {
        const ep = easeOutCubic(p);
        const shiftY = isCoverFrame ? 0 : (1 - ep) * 30;
        const sc = isCoverFrame ? 1 : (1.10 - 0.10 * easeOutBack(p));
        const cx = curX + ww / 2;

        ctx.save();
        ctx.translate(cx, y + shiftY);
        ctx.scale(sc, sc);
        ctx.globalAlpha = clamp01(p * 1.45);
        ctx.shadowColor = "rgba(0,0,0,0.82)";
        ctx.shadowBlur = 24;
        ctx.shadowOffsetY = 6;
        ctx.fillStyle = color;
        ctx.fillText(w, -ww / 2, 0);

        // Altın satır tamamlanınca diyagonal ışık parıltısı
        if (isAccentLine && shimmerX !== null) {
          ctx.shadowBlur = 0;
          ctx.shadowOffsetY = 0;
          const dist = Math.abs(cx - shimmerX);
          if (dist < 130) {
            ctx.globalAlpha = (1 - dist / 130) * 0.72;
            ctx.fillStyle = "#FFF7D6";
            ctx.fillText(w, -ww / 2, 0);
          }
        }
        ctx.restore();
      }
      curX += ww + spaceW;
    }
    return words.length;
  }

  function _drawContentOverlay(ctx, sb, th, model, t, dur, isCoverFrame) {
    const maxTextW = sb.w - 36;
    const hScale = Math.max(0.82, Math.min(1.16, Number(state_hScale_placeholder) || 1.0));
    const baseSize = _fitHeadlineFontSize(ctx, [model.l1, model.l2, model.l3], maxTextW);
    const fontSize = Math.min(baseSize, Math.round(Math.min(78, Math.max(48, baseSize * hScale))));
    const lineH = Math.round(fontSize * 1.08);
    const hasL3 = Boolean(model.l3);

    // 1. Eyebrow
    const eyeY = sb.eyeY || 824;
    const pEye = isCoverFrame ? 1 : easeOutCubic(prog(t, 0.30, 0.72));
    if (pEye > 0.01) {
      ctx.save();
      ctx.globalAlpha = pEye;
      ctx.font = "700 15px 'Montserrat','Plus Jakarta Sans',sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      const tw = ctx.measureText(model.eyebrowTxt).width;
      const armW = 46 * pEye;
      const gap = 14;
      ctx.fillStyle = "rgba(255,255,255,0.92)";
      ctx.fillText(model.eyebrowTxt, sb.cx, eyeY);

      // Sol ve sağ altın çizgi + küçük elmas
      ctx.fillStyle = th.accent;
      ctx.fillRect(sb.cx - tw / 2 - gap - armW, eyeY - 0.8, armW, 1.8);
      ctx.fillRect(sb.cx + tw / 2 + gap, eyeY - 0.8, armW, 1.8);

      [sb.cx - tw / 2 - gap + 1, sb.cx + tw / 2 + gap - 1].forEach((dx) => {
        ctx.save();
        ctx.translate(dx, eyeY);
        ctx.rotate(Math.PI / 4);
        ctx.fillStyle = th.accent;
        ctx.fillRect(-3, -3, 6, 6);
        ctx.restore();
      });
      ctx.restore();
    }

    // 2. Kelime Kelime Haber Jeneriği Manşet
    const w1Count = model.l1.split(/\s+/).filter(Boolean).length;
    const w2Count = model.l2.split(/\s+/).filter(Boolean).length;
    const l1Start = 0.56;
    const wordStep = 0.22;
    const l2Start = Math.max(1.30, l1Start + w1Count * wordStep + 0.14);
    const l3Start = Math.max(2.25, l2Start + w2Count * wordStep + 0.16);
    const shimmerP = prog(t, l2Start + w2Count * wordStep + 0.12, l2Start + w2Count * wordStep + 0.95);
    const shimmerX = (!isCoverFrame && shimmerP > 0 && shimmerP < 1)
      ? (sb.left - 80 + shimmerP * (sb.w + 160))
      : null;

    const headStartY = hasL3 ? (sb.headStartY3 || 912) : (sb.headStartY2 || 950);
    _drawWordLine(ctx, model.l1, headStartY, fontSize, "#FFFFFF", sb, t, l1Start, wordStep, isCoverFrame, null, false);
    _drawWordLine(ctx, model.l2, headStartY + lineH, fontSize, th.gold, sb, t, l2Start, wordStep, isCoverFrame, shimmerX, true);
    if (hasL3) {
      _drawWordLine(ctx, model.l3, headStartY + lineH * 2, fontSize, "#FFFFFF", sb, t, l3Start, wordStep, isCoverFrame, null, false);
    }

    // 3. Altın Elmas Ayırıcı (— | ◇ | —)
    const divY = hasL3 ? (headStartY + lineH * 2 + Math.round(fontSize * 0.88)) : (headStartY + lineH + Math.round(fontSize * 0.94));
    const pDiv = isCoverFrame ? 1 : easeOutCubic(prog(t, 3.65, 4.20));
    if (pDiv > 0.01) {
      const halfSpan = 225 * pDiv;
      ctx.save();
      ctx.globalAlpha = pDiv;
      const gl = ctx.createLinearGradient(sb.cx - halfSpan, divY, sb.cx - 24, divY);
      gl.addColorStop(0, "rgba(245,184,46,0)");
      gl.addColorStop(1, th.gold + "DD");
      ctx.fillStyle = gl;
      ctx.fillRect(sb.cx - halfSpan, divY - 0.8, Math.max(0, halfSpan - 24), 1.8);

      const gr = ctx.createLinearGradient(sb.cx + 24, divY, sb.cx + halfSpan, divY);
      gr.addColorStop(0, th.gold + "DD");
      gr.addColorStop(1, "rgba(245,184,46,0)");
      ctx.fillStyle = gr;
      ctx.fillRect(sb.cx + 24, divY - 0.8, Math.max(0, halfSpan - 24), 1.8);

      ctx.fillStyle = "rgba(255,255,255,0.42)";
      ctx.fillRect(sb.cx - 16, divY - 5, 1.5, 10);
      ctx.fillRect(sb.cx + 15, divY - 5, 1.5, 10);

      ctx.translate(sb.cx, divY);
      ctx.rotate(Math.PI / 4);
      ctx.strokeStyle = th.gold;
      ctx.lineWidth = 2;
      ctx.strokeRect(-5, -5, 10, 10);
      ctx.restore();
    }

    // 4. Tekrarsız 3'lü Meta Şeridi (sırayla parlayarak açılır, 5.45s'de tamamı oturur)
    const metaY = divY + 46;
    const metas = model.metaItems.slice(0, 3);
    if (metas.length) {
      let mFontSize = 17.5;
      ctx.font = `700 ${mFontSize}px 'Montserrat','Plus Jakarta Sans',sans-serif`;
      const sepGap = 24;
      let totalMetaW = metas.reduce((acc, m) => acc + ctx.measureText(m).width, 0) + sepGap * (metas.length - 1);
      while (totalMetaW > maxTextW && mFontSize > 12.5) {
        mFontSize -= 0.5;
        ctx.font = `700 ${mFontSize}px 'Montserrat','Plus Jakarta Sans',sans-serif`;
        totalMetaW = metas.reduce((acc, m) => acc + ctx.measureText(m).width, 0) + sepGap * (metas.length - 1);
      }
      let mx = sb.cx - totalMetaW / 2;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      metas.forEach((txt, idx) => {
        const mw = ctx.measureText(txt).width;
        const mStart = 4.05 + idx * 0.48;
        const pm = isCoverFrame ? 1 : easeOutCubic(prog(t, mStart, mStart + 0.42));
        const focusGlow = (!isCoverFrame && t >= mStart && t <= mStart + 0.72)
          ? Math.sin(prog(t, mStart, mStart + 0.72) * Math.PI)
          : 0;
        if (pm > 0.01) {
          ctx.save();
          ctx.globalAlpha = pm;
          if (idx > 0) {
            ctx.fillStyle = th.gold + "BB";
            ctx.fillRect(mx - sepGap / 2 - 0.8, metaY - 8, 1.6, 16);
          }
          ctx.translate(0, isCoverFrame ? 0 : (1 - pm) * 14);
          if (focusGlow > 0.05) {
            ctx.shadowColor = th.gold;
            ctx.shadowBlur = 16 * focusGlow;
          }
          ctx.fillStyle = focusGlow > 0.35 ? th.gold : "rgba(255,255,255,0.95)";
          ctx.fillText(txt, mx, metaY);
          ctx.restore();
        }
        mx += mw + sepGap;
      });
    }

    // 5. CTA Satırı + Son 2.8 sn vurgu
    const ctaY = metaY + 50;
    const pCta = isCoverFrame ? 1 : easeOutCubic(prog(t, 5.65, 6.20));
    const endStart = Math.max(6.8, dur - 2.8);
    const ctaPulse = (!isCoverFrame && t >= endStart) ? (0.5 + 0.5 * Math.sin((t - endStart) * 6.5)) : 0;
    const arrowBob = (!isCoverFrame && t >= endStart) ? Math.sin((t - endStart) * 7.5) * 4 : 0;

    if (pCta > 0.01) {
      ctx.save();
      ctx.globalAlpha = pCta;
      ctx.translate(0, isCoverFrame ? 0 : (1 - pCta) * 16);
      let cSize = 18;
      ctx.textBaseline = "middle";
      ctx.textAlign = "left";
      const measureCta = (sz) => {
        ctx.font = `500 ${sz}px 'Plus Jakarta Sans',sans-serif`;
        const wA = ctx.measureText(model.cuePrefix + " ").width;
        ctx.font = `800 ${sz}px 'Plus Jakarta Sans',sans-serif`;
        const wB = ctx.measureText(model.cueHighlight).width;
        return { wA, wB, total: wA + wB };
      };
      let dims = measureCta(cSize);
      while (dims.total > maxTextW && cSize > 13.5) {
        cSize -= 0.5;
        dims = measureCta(cSize);
      }
      const startX = sb.cx - dims.total / 2;
      ctx.font = `500 ${cSize}px 'Plus Jakarta Sans',sans-serif`;
      ctx.fillStyle = "rgba(255,255,255,0.72)";
      ctx.fillText(model.cuePrefix + " ", startX, ctaY);

      ctx.font = `800 ${cSize}px 'Plus Jakarta Sans',sans-serif`;
      if (ctaPulse > 0.1) {
        ctx.shadowColor = th.gold;
        ctx.shadowBlur = 18 * ctaPulse;
      }
      ctx.fillStyle = ctaPulse > 0.35 ? "#FFF3B0" : th.gold;
      const hiText = model.cueHighlight.replace(/↓\s*$/, "").trim();
      const hasArrow = model.cueHighlight.includes("↓");
      ctx.fillText(hiText, startX + dims.wA, ctaY);
      if (hasArrow) {
        const hiW = ctx.measureText(hiText + " ").width;
        ctx.fillText("↓", startX + dims.wA + hiW, ctaY + arrowBob);
      }
      ctx.restore();
    }
  }

  // state_hScale_placeholder referansını temiz tutmak için yardımcı değişken
  let state_hScale_placeholder = 1.0;

  function _drawSubtitles(ctx, sb, th, phrases, t, isCoverFrame) {
    if (isCoverFrame || !Array.isArray(phrases) || !phrases.length) return;
    let active = null;
    for (let i = 0; i < phrases.length; i++) {
      const ph = phrases[i];
      if (t >= ph.start - 0.06 && t <= ph.end + 0.22) {
        active = ph;
        break;
      }
    }
    if (!active || !Array.isArray(active.words) || !active.words.length) return;

    ctx.save();
    ctx.font = "700 26px 'Plus Jakarta Sans','Montserrat',sans-serif";
    const gap = 10;
    const items = active.words.map((w) => ({
      text: w.text,
      w: ctx.measureText(w.text).width,
      on: t >= w.start - 0.04 && t <= w.end + 0.10
    }));
    const rawW = items.reduce((a, b) => a + b.w, 0) + gap * Math.max(0, items.length - 1);
    const pillW = Math.min(sb.w - 30, rawW + 40);
    const pillH = 52;
    const px = sb.cx - pillW / 2;
    const py = sb.subY - pillH / 2;

    roundRectPath(ctx, px, py, pillW, pillH, 999);
    ctx.fillStyle = "rgba(6, 8, 12, 0.72)";
    ctx.fill();
    ctx.strokeStyle = "rgba(255, 255, 255, 0.18)";
    ctx.lineWidth = 1.4;
    ctx.stroke();

    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    let cx = sb.cx - Math.min(pillW - 32, rawW) / 2;
    items.forEach((it) => {
      if (it.on) {
        ctx.fillStyle = th.gold;
      } else {
        ctx.fillStyle = "rgba(255, 255, 255, 0.90)";
      }
      ctx.fillText(it.text, cx, sb.subY + 1);
      cx += it.w + gap;
    });
    ctx.restore();
  }

  function _drawFollowPill(ctx, sb, th, isNews, t, dur, isCoverFrame) {
    if (isCoverFrame) return;
    const isReels = sb.profile === "reels";
    const showStart = isReels ? Math.max(6.8, dur - 3.0) : Math.max(7.2, dur - 2.6);
    if (t < showStart) return;

    const pIn = prog(t, showStart, showStart + 0.48);
    const ep = easeOutBack(pIn);
    const sc = 0.88 + 0.12 * ep;
    const shiftY = (1 - easeOutCubic(pIn)) * 18;
    const pulse = 0.5 + 0.5 * Math.sin((t - showStart) * 5.2);

    ctx.save();
    ctx.translate(sb.cx, sb.followPillY + shiftY);
    ctx.scale(sc, sc);
    ctx.globalAlpha = clamp01(pIn * 1.6);

    if (isReels) {
      const pillW = Math.min(sb.w - 24, 796);
      const pillH = 64;
      const x0 = -pillW / 2;
      const y0 = -pillH / 2;

      ctx.shadowColor = "rgba(245,184,46," + (0.28 + 0.24 * pulse).toFixed(2) + ")";
      ctx.shadowBlur = 22;
      roundRectPath(ctx, x0, y0, pillW, pillH, 999);
      ctx.fillStyle = "rgba(10, 14, 22, 0.92)";
      ctx.fill();
      ctx.shadowBlur = 0;

      // Hafif altın ışıltı süpürmesi
      ctx.save();
      roundRectPath(ctx, x0, y0, pillW, pillH, 999);
      ctx.clip();
      const swX = x0 - 120 + (((t - showStart) * 260) % (pillW + 240));
      const sg = ctx.createLinearGradient(swX - 90, 0, swX + 90, 0);
      sg.addColorStop(0, "rgba(245,184,46,0)");
      sg.addColorStop(0.5, "rgba(245,184,46,0.18)");
      sg.addColorStop(1, "rgba(245,184,46,0)");
      ctx.fillStyle = sg;
      ctx.fillRect(x0, y0, pillW, pillH);
      ctx.restore();

      roundRectPath(ctx, x0, y0, pillW, pillH, 999);
      ctx.strokeStyle = pulse > 0.45 ? "#FDE68A" : th.gold;
      ctx.lineWidth = 2;
      ctx.stroke();

      const leadTxt = isNews ? "🔔 KAMU GÜNDEMİ İÇİN TAKİP ET" : "🔔 YENİ ALIMLAR İÇİN TAKİP ET";
      const sepTxt = "  •  ";
      const handleTxt = "@kamupersonelrehberi";
      const badgeTxt = "KAYDET";

      ctx.textBaseline = "middle";
      ctx.textAlign = "left";
      ctx.font = "800 17px 'Montserrat','Plus Jakarta Sans',sans-serif";
      const wLead = ctx.measureText(leadTxt).width;
      const wSep = ctx.measureText(sepTxt).width;
      ctx.font = "700 16px 'Plus Jakarta Sans','Montserrat',sans-serif";
      const wHandle = ctx.measureText(handleTxt).width;
      ctx.font = "800 12.5px 'Montserrat','Plus Jakarta Sans',sans-serif";
      const wBadgeTxt = ctx.measureText(badgeTxt).width;
      const bW = wBadgeTxt + 20;
      const bH = 28;
      const totalInnerW = wLead + wSep + wHandle + 16 + bW;

      let cx = -totalInnerW / 2;
      ctx.font = "800 17px 'Montserrat','Plus Jakarta Sans',sans-serif";
      ctx.fillStyle = th.gold;
      ctx.fillText(leadTxt, cx, 1);
      cx += wLead;

      ctx.fillStyle = "rgba(255,255,255,0.45)";
      ctx.fillText(sepTxt, cx, 1);
      cx += wSep;

      ctx.font = "700 16px 'Plus Jakarta Sans','Montserrat',sans-serif";
      ctx.fillStyle = "#FFFFFF";
      ctx.fillText(handleTxt, cx, 1);
      cx += wHandle + 16;

      roundRectPath(ctx, cx, -bH / 2, bW, bH, 999);
      ctx.fillStyle = th.gold;
      ctx.fill();
      ctx.font = "800 12.5px 'Montserrat','Plus Jakarta Sans',sans-serif";
      ctx.fillStyle = "#090D16";
      ctx.textAlign = "center";
      ctx.fillText(badgeTxt, cx + bW / 2, 1);
    } else {
      const pillW = Math.min(sb.w - 36, 620);
      const pillH = 44;
      const x0 = -pillW / 2;
      const y0 = -pillH / 2;
      roundRectPath(ctx, x0, y0, pillW, pillH, 999);
      ctx.fillStyle = "rgba(18, 8, 12, 0.90)";
      ctx.fill();
      ctx.strokeStyle = pulse > 0.45 ? "#FCA5A5" : "#EF4444";
      ctx.lineWidth = 1.6;
      ctx.stroke();

      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.font = "800 15.5px 'Montserrat','Plus Jakarta Sans',sans-serif";
      ctx.fillStyle = "#FFFFFF";
      ctx.fillText("🔔 YENİ ALIMLAR İÇİN ABONE OL • BİLDİRİMLERİ AÇ", 0, 1);
    }
    ctx.restore();
  }

  function _drawFooter(ctx, sb, th, model, t, dur, isCoverFrame) {
    const fy = sb.footerY;
    const lineY = fy - 24;
    const endStart = Math.max(6.8, dur - 2.8);
    const domPulse = (!isCoverFrame && t >= endStart) ? (0.5 + 0.5 * Math.sin((t - endStart) * 5.0)) : 0;
    const pLeft = sb.progressLeft !== undefined ? sb.progressLeft : sb.left;
    const pRight = sb.progressRight !== undefined ? sb.progressRight : sb.right;
    const pW = pRight - pLeft;
    const fLeft = sb.footerLeft !== undefined ? sb.footerLeft : sb.left;
    const fRight = sb.footerRight !== undefined ? sb.footerRight : sb.right;

    ctx.save();
    ctx.fillStyle = "rgba(255,255,255,0.16)";
    ctx.fillRect(pLeft, lineY, pW, 1.4);
    ctx.fillStyle = th.accent;
    ctx.fillRect((pLeft + pRight) / 2 - 58, lineY - 0.5, 116, 2.5);

    ctx.textBaseline = "middle";
    ctx.font = "600 13.5px 'Plus Jakarta Sans',sans-serif";
    ctx.fillStyle = "rgba(255,255,255,0.68)";
    ctx.textAlign = "left";
    ctx.fillText("@kamupersonelrehberi", fLeft, fy);

    ctx.textAlign = "center";
    ctx.font = "800 15px 'Montserrat','Plus Jakarta Sans',sans-serif";
    if (domPulse > 0.1) {
      ctx.shadowColor = th.gold;
      ctx.shadowBlur = 14 * domPulse;
    }
    ctx.fillStyle = domPulse > 0.4 ? th.gold : "#FFFFFF";
    ctx.fillText("KAMUPERSONELREHBERINIZ.ME", sb.cx, fy);
    ctx.shadowBlur = 0;

    ctx.textAlign = "right";
    ctx.font = "600 12.5px 'Plus Jakarta Sans',sans-serif";
    ctx.fillStyle = "rgba(255,255,255,0.58)";
    ctx.fillText(model.sourceTxt, fRight, fy);
    ctx.restore();

    // Alt ince altın ilerleme çubuğu
    const pAll = clamp01(t / Math.max(0.1, dur));
    ctx.fillStyle = "rgba(255,255,255,0.14)";
    ctx.fillRect(pLeft, sb.progressY, pW, 5);
    const pg = ctx.createLinearGradient(pLeft, sb.progressY, pRight, sb.progressY);
    pg.addColorStop(0, th.accent);
    pg.addColorStop(1, th.gold);
    ctx.fillStyle = pg;
    ctx.fillRect(pLeft, sb.progressY, pW * (isCoverFrame ? 0.08 : pAll), 5);
  }

  function _drawSafeZoneGuide(ctx, sb) {
    ctx.save();
    if (sb.profile === "reels") {
      // Mavi: Instagram Reels üst bar, sağ aksiyon rayı, alt açıklama/ses barı
      ctx.fillStyle = "rgba(56, 189, 248, 0.13)";
      ctx.fillRect(0, 0, W, 145);
      ctx.fillRect(942, 940, W - 942, 700);
      ctx.fillRect(0, 1640, W, H - 1640);

      // İçerik güvenli alanı çizgisi (mavi)
      ctx.strokeStyle = "rgba(56, 189, 248, 0.65)";
      ctx.lineWidth = 2;
      ctx.setLineDash([8, 8]);
      ctx.strokeRect(sb.left, 145, sb.right - sb.left, 1495);

      // Altın kesikli: 4:5 Profil Izgarası Kırpma Çerçevesi (y=285..1635)
      ctx.strokeStyle = "rgba(245, 184, 46, 0.90)";
      ctx.lineWidth = 3;
      ctx.setLineDash([14, 10]);
      ctx.strokeRect(14, 285, W - 28, 1350);
      ctx.setLineDash([]);

      roundRectPath(ctx, 28, 298, 636, 36, 8);
      ctx.fillStyle = "rgba(6, 8, 12, 0.84)";
      ctx.fill();
      ctx.fillStyle = "#F5B82E";
      ctx.font = "800 17px 'Plus Jakarta Sans',sans-serif";
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText("📐 IG REELS GÜVENLİ ALAN + 4:5 PROFİL GRID (y:285–1635)", 44, 316);
    } else {
      ctx.strokeStyle = "rgba(239, 68, 68, 0.72)";
      ctx.lineWidth = 2.5;
      ctx.setLineDash([12, 10]);
      ctx.strokeRect(sb.left, sb.top, sb.w, sb.bottom - sb.top);
      ctx.fillStyle = "rgba(239, 68, 68, 0.14)";
      ctx.fillRect(928, 720, W - 928, 790);
      ctx.fillRect(0, 1502, W, H - 1502);
      ctx.setLineDash([]);
      ctx.fillStyle = "#FCA5A5";
      ctx.font = "700 18px 'Plus Jakarta Sans',sans-serif";
      ctx.textAlign = "left";
      ctx.fillText("YT SHORTS GÜVENLİ ALAN • SAĞ/ALT İKONLAR DIŞTA", sb.left + 10, sb.top - 16);
    }
    ctx.restore();
  }

  function drawFrame(ctx, state, elapsedSec) {
    if (!ctx) return;
    const st = state || {};
    const form = st.form || {};
    const isNews = (form.template_type || "") === "son_dakika_bulten";
    const themeKey = resolveTheme(st.theme || st.style, isNews);
    const th = THEMES[themeKey] || THEMES.gold_prestige;
    const sb = getSafeBox(st.safeProfile || "shorts");
    const dur = Math.max(8, Math.min(20, Number(st.durationSec) || 14));
    const t = Math.max(0, Math.min(dur, Number(elapsedSec) || 0));
    const isCoverFrame = t <= 0.18;
    state_hScale_placeholder = Number(form.headline_scale) || 1.0;

    const model = extractFeedModel(form, isNews);

    // 1. Hibrit Arka Plan + 2.5D Kamera + Bokeh + Scrim
    drawBackgroundLayer(ctx, st, th, t, dur, isCoverFrame);

    // 2. 0.18s–0.30s ince sinematik ışık flaşı
    if (t > 0.18 && t < 0.30) {
      const flash = Math.sin(prog(t, 0.18, 0.30) * Math.PI) * 0.18;
      ctx.fillStyle = `rgba(255, 248, 220, ${flash.toFixed(3)})`;
      ctx.fillRect(0, 0, W, H);
    }

    // 3. Altın Mimari Çerçeve & Filigran
    const pFrame = isCoverFrame ? 1 : easeOutCubic(prog(t, 0.20, 0.62));
    _drawArchitecturalFrame(ctx, sb, th, pFrame);
    if (form.show_watermark !== false) {
      _drawWatermark(ctx, sb.watermarkX, sb.watermarkY, 0.12 * pFrame);
    }

    // 4. Üst Masthead
    const pMast = isCoverFrame ? 1 : easeOutCubic(prog(t, 0.20, 0.60));
    _drawMasthead(ctx, sb, th, model, st.logoImg || null, t, pMast, isCoverFrame);

    // 5. Dev Feed Manşet (kelime kelime giriş) + Elmas Ayırıcı + Meta Şeridi + CTA
    _drawContentOverlay(ctx, sb, th, model, t, dur, isCoverFrame);

    // 6. İnce Şeffaf Karaoke Alt Yazı
    if (st.showSubtitles !== false) {
      _drawSubtitles(ctx, sb, th, st.phrases || [], t, isCoverFrame);
    }

    // 6b. Kapanış Takip/Kaydet (Reels) veya Abone (Shorts) Etkileşim Barı
    _drawFollowPill(ctx, sb, th, isNews, t, dur, isCoverFrame);

    // 7. Footer & İlerleme Çubuğu
    _drawFooter(ctx, sb, th, model, t, dur, isCoverFrame);

    // 8. Opsiyonel Güvenli Alan Önizleme Kılavuzu (export'ta kapalı)
    if (st.showSafeZone) {
      _drawSafeZoneGuide(ctx, sb);
    }
  }

  /* ==========================================================================
     PROSEDÜREL WEB AUDIO SFX (Haber Jeneriği Senkronize)
     ========================================================================== */
  function _playSoftWhoosh(ctx, dest, t, dur, f0, f1, gMul) {
    try {
      const len = Math.max(1, Math.floor(ctx.sampleRate * dur));
      const buf = ctx.createBuffer(1, len, ctx.sampleRate);
      const d = buf.getChannelData(0);
      for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.sin((i / len) * Math.PI);
      const src = ctx.createBufferSource();
      src.buffer = buf;
      const flt = ctx.createBiquadFilter();
      flt.type = "bandpass";
      flt.Q.value = 1.6;
      flt.frequency.setValueAtTime(f0, t);
      flt.frequency.exponentialRampToValueAtTime(f1, t + dur);
      const g = ctx.createGain();
      g.gain.setValueAtTime(0.0001, t);
      g.gain.linearRampToValueAtTime(0.075 * gMul, t + dur * 0.35);
      g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      src.connect(flt);
      flt.connect(g);
      g.connect(dest);
      src.start(t);
    } catch (_) {}
  }

  function _playTone(ctx, dest, t, freq, dur, gainPeak, type = "sine") {
    try {
      const osc = ctx.createOscillator();
      osc.type = type;
      osc.frequency.setValueAtTime(freq, t);
      const g = ctx.createGain();
      g.gain.setValueAtTime(0.0001, t);
      g.gain.linearRampToValueAtTime(gainPeak, t + 0.012);
      g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      osc.connect(g);
      g.connect(dest);
      osc.start(t);
      osc.stop(t + dur + 0.02);
    } catch (_) {}
  }

  function buildSfxCues(durationSec) {
    const dur = Math.max(8, Math.min(20, Number(durationSec) || 14));
    return [
      { type: "boom", time: 0.20, idx: 0 },
      { type: "tick", time: 0.62, idx: 0 },
      { type: "tick", time: 1.38, idx: 1 },
      { type: "tick", time: 2.30, idx: 2 },
      { type: "whoosh", time: 3.66, idx: 0 },
      { type: "pop", time: 4.10, idx: 0 },
      { type: "pop", time: 4.58, idx: 1 },
      { type: "pop", time: 5.06, idx: 2 },
      { type: "bell", time: Math.max(6.8, dur - 2.95), idx: 0 }
    ];
  }

  function scheduleSfxTimeline(audioCtx, destNode, startTime, durationSec, opts = {}) {
    const preset = String(opts.preset || "soft").toLowerCase();
    if (!audioCtx || !destNode || preset === "off") return { stop: () => {}, cues: [] };
    const gMul = preset === "vivid" ? 1.35 : 0.85;
    const master = audioCtx.createGain();
    master.gain.value = 0.88;
    master.connect(destNode);

    const cues = buildSfxCues(durationSec);
    cues.forEach((c) => {
      const t = startTime + Math.max(0, c.time);
      if (c.type === "boom") {
        _playTone(audioCtx, master, t, 110, 0.28, 0.16 * gMul, "triangle");
        _playSoftWhoosh(audioCtx, master, t, 0.28, 280, 960, gMul * 0.8);
      } else if (c.type === "tick") {
        _playTone(audioCtx, master, t, 740 + c.idx * 90, 0.075, 0.055 * gMul, "sine");
      } else if (c.type === "whoosh") {
        _playSoftWhoosh(audioCtx, master, t, 0.36, 360, 1420, gMul);
      } else if (c.type === "pop") {
        _playTone(audioCtx, master, t, 520 + c.idx * 110, 0.11, 0.065 * gMul, "sine");
      } else if (c.type === "bell") {
        _playTone(audioCtx, master, t, 587.3, 0.55, 0.08 * gMul, "sine");
        _playTone(audioCtx, master, t + 0.09, 880, 0.65, 0.065 * gMul, "sine");
      }
    });

    return {
      cues,
      stop: () => {
        try {
          const now = audioCtx.currentTime;
          master.gain.cancelScheduledValues(now);
          master.gain.setValueAtTime(0.0001, now);
          master.disconnect();
        } catch (_) {}
      }
    };
  }

  function previewSfxSample(preset = "soft") {
    if (String(preset).toLowerCase() === "off") return false;
    const AC = root.AudioContext || root.webkitAudioContext;
    if (!AC) return false;
    try {
      const ctx = new AC();
      const comp = ctx.createDynamicsCompressor();
      comp.connect(ctx.destination);
      const gMul = String(preset).toLowerCase() === "vivid" ? 1.35 : 0.85;
      const t0 = ctx.currentTime + 0.03;
      _playTone(ctx, comp, t0, 110, 0.28, 0.16 * gMul, "triangle");
      _playTone(ctx, comp, t0 + 0.28, 820, 0.08, 0.06 * gMul, "sine");
      _playSoftWhoosh(ctx, comp, t0 + 0.45, 0.32, 360, 1420, gMul);
      _playTone(ctx, comp, t0 + 0.78, 587.3, 0.55, 0.08 * gMul, "sine");
      _playTone(ctx, comp, t0 + 0.88, 880, 0.65, 0.065 * gMul, "sine");
      setTimeout(() => { try { ctx.close(); } catch (_) {} }, 2200);
      return true;
    } catch (_) {
      return false;
    }
  }

  /* ==========================================================================
     HARDENED H.264/WebM MP4 EXPORT (Hibrit Video Klip + Ses + Müzik + SFX)
     ========================================================================== */
  function pickBestRecorderMime(preferWebmFallback = false) {
    if (root.KPRReelsCanvas && typeof root.KPRReelsCanvas.pickBestRecorderMime === "function") {
      return root.KPRReelsCanvas.pickBestRecorderMime(preferWebmFallback);
    }
    if (typeof MediaRecorder === "undefined" || typeof MediaRecorder.isTypeSupported !== "function") {
      return { mimeType: "", ext: "webm" };
    }
    const candidates = preferWebmFallback
      ? [
          { mimeType: "video/webm;codecs=vp8,opus", ext: "webm" },
          { mimeType: "video/webm;codecs=vp9,opus", ext: "webm" },
          { mimeType: "video/webm", ext: "webm" }
        ]
      : [
          { mimeType: "video/mp4;codecs=avc1.640028,mp4a.40.2", ext: "mp4" },
          { mimeType: "video/mp4;codecs=avc1.64002a,mp4a.40.2", ext: "mp4" },
          { mimeType: "video/mp4;codecs=avc1.4d4028,mp4a.40.2", ext: "mp4" },
          { mimeType: "video/mp4;codecs=avc1.420028,mp4a.40.2", ext: "mp4" },
          { mimeType: "video/mp4;codecs=avc1,mp4a.40.2", ext: "mp4" },
          { mimeType: "video/webm;codecs=vp9,opus", ext: "webm" },
          { mimeType: "video/webm;codecs=vp8,opus", ext: "webm" },
          { mimeType: "video/mp4", ext: "mp4" },
          { mimeType: "video/webm", ext: "webm" }
        ];
    const isAndroid = typeof navigator !== "undefined" && /android/i.test(navigator.userAgent || "");
    for (const c of candidates) {
      if (!preferWebmFallback && isAndroid && c.ext === "mp4" && (/opus/i.test(c.mimeType) || c.mimeType === "video/mp4")) continue;
      try { if (MediaRecorder.isTypeSupported(c.mimeType)) return c; } catch (_) {}
    }
    return { mimeType: "", ext: "webm" };
  }

  function probeVideoBlob(blob, expectedDurationSec = 0) {
    if (root.KPRReelsCanvas && typeof root.KPRReelsCanvas.probeVideoBlob === "function") {
      return root.KPRReelsCanvas.probeVideoBlob(blob, expectedDurationSec);
    }
    return new Promise((resolve) => {
      if (!blob || blob.size === 0) {
        resolve({ ok: false, duration: 0, width: 0, height: 0, reason: "empty" });
        return;
      }
      const v = document.createElement("video");
      v.muted = true;
      v.preload = "metadata";
      let url = "";
      let done = false;
      const fin = (r) => {
        if (done) return;
        done = true;
        clearTimeout(tm);
        if (url) try { URL.revokeObjectURL(url); } catch (_) {}
        resolve(r);
      };
      const tm = setTimeout(() => fin({ ok: blob.size >= 40000, duration: 0, width: 0, height: 0, reason: "timeout" }), 3500);
      v.onloadedmetadata = () => {
        const d = Number.isFinite(v.duration) ? v.duration : 0;
        const minDur = expectedDurationSec > 0 ? expectedDurationSec * 0.80 : 0;
        const durOk = !(minDur > 0 && d > 0 && d < minDur);
        fin({ ok: v.videoWidth > 0 && v.videoHeight > 0 && blob.size >= 40000 && durOk, duration: d, width: v.videoWidth || 0, height: v.videoHeight || 0, reason: durOk ? "metadata" : "truncated_duration" });
      };
      v.onerror = () => fin({ ok: false, duration: 0, width: 0, height: 0, reason: "decode_error" });
      url = URL.createObjectURL(blob);
      v.src = url;
    });
  }

  function _extFromMime(mime, fallbackExt) {
    const m = String(mime || "").toLowerCase();
    if (m.includes("mp4")) return "mp4";
    if (m.includes("webm")) return "webm";
    return fallbackExt || "mp4";
  }

  async function _preloadAudioBuffer(audioCtx, url) {
    if (!audioCtx || !url) return null;
    try {
      const resp = await fetch(url);
      if (!resp.ok) return null;
      const ab = await resp.arrayBuffer();
      return await audioCtx.decodeAudioData(ab.slice(0));
    } catch (_) {
      return null;
    }
  }

  function _timingsToPhrases(wordTimings, fallbackScript, dur) {
    if (Array.isArray(wordTimings) && wordTimings.length) {
      const out = [];
      let buf = [];
      let clen = 0;
      wordTimings.forEach((w) => {
        const wt = String(w.text || "").trim();
        if (!wt) return;
        if (buf.length && (buf.length >= 4 || clen + wt.length > 26)) {
          out.push({ start: buf[0].start, end: buf[buf.length - 1].end, words: buf });
          buf = [];
          clen = 0;
        }
        buf.push({ text: wt, start: Number(w.start) || 0, end: Number(w.end) || 0 });
        clen += wt.length + 1;
        if (/[.!?]$/.test(wt) && buf.length >= 2) {
          out.push({ start: buf[0].start, end: buf[buf.length - 1].end, words: buf });
          buf = [];
          clen = 0;
        }
      });
      if (buf.length) out.push({ start: buf[0].start, end: buf[buf.length - 1].end, words: buf });
      return out;
    }
    return buildWordPhrases(fallbackScript || "", dur);
  }

  async function exportVideo(opts) {
    const wcAvailable = Boolean(!opts.forceMediaRecorder && root.KPRMp4Exporter && root.KPRMp4Exporter.isSupported());
    if (typeof MediaRecorder === "undefined" && !wcAvailable) {
      throw new Error("Tarayıcınız video kaydını (MediaRecorder/WebCodecs) desteklemiyor. Chrome veya Edge ile deneyin.");
    }
    const dur = Math.max(8, Math.min(20, Number(opts.durationSec) || 12));
    const fps = 30;
    const ownsAudioCtx = !opts.audioCtx;
    let sharedAudioCtx = opts.audioCtx || null;

    const [bgImg, logoImg, bgVideoEl] = await Promise.all([
      loadCorsImage(opts.bgUrl || ""),
      loadCorsImage(opts.logoUrl || ""),
      opts.bgVideoUrl ? loadVideoElement(opts.bgVideoUrl) : Promise.resolve(null)
    ]);

    const form = opts.form || {};
    const isNews = (form.template_type || "") === "son_dakika_bulten";
    const effTheme = resolveTheme(opts.theme || opts.style, isNews);
    const effCam = resolveCameraMode(opts.cameraMode);
    const sfxPreset = String(opts.sfxPreset || "soft").toLowerCase();
    const safeProfile = String(opts.safeProfile || "shorts").toLowerCase();
    const phrases = _timingsToPhrases(opts.wordTimings, opts.voiceScript, dur);

    const renderState = {
      form,
      durationSec: dur,
      theme: effTheme,
      cameraMode: effCam,
      safeProfile,
      showSubtitles: Boolean(opts.showSubtitles !== false),
      showSafeZone: false,
      phrases,
      bgImg,
      logoImg,
      bgVideoEl
    };

    const AC = root.AudioContext || root.webkitAudioContext;
    let voiceDecoded = null;
    let musicDecoded = null;

    async function _drawAsync(ctx, t) {
      if (bgVideoEl) {
        await seekVideoFrame(bgVideoEl, t);
      }
      drawFrame(ctx, renderState, t);
    }

    async function _recordOnce(preferWebmFallback) {
      const canvas = document.createElement("canvas");
      canvas.width = W;
      canvas.height = H;
      canvas.setAttribute("aria-hidden", "true");
      canvas.style.cssText = "position:fixed;left:-9999px;top:0;width:108px;height:192px;opacity:0.01;pointer-events:none;";
      document.body.appendChild(canvas);

      const ctx = canvas.getContext("2d");
      let videoStream = null;
      let combinedStream = null;
      let carrierOsc = null;
      let musicSrc = null;
      let voiceSrc = null;
      let musicGain = null;
      let sfxHandle = null;
      let recorder = null;
      let attemptCtx = sharedAudioCtx;
      if (attemptCtx && attemptCtx.state === "closed" && AC) {
        try { attemptCtx = new AC(); sharedAudioCtx = attemptCtx; } catch (_) { attemptCtx = null; }
      }

      try {
        videoStream = canvas.captureStream(fps);
        const vTracks = videoStream.getVideoTracks();
        const vTrack = vTracks[0] || null;
        combinedStream = videoStream;

        let comp = null;
        let dest = null;
        if (attemptCtx) {
          try {
            dest = attemptCtx.createMediaStreamDestination();
            comp = attemptCtx.createDynamicsCompressor();
            comp.threshold.value = -14;
            comp.knee.value = 18;
            comp.ratio.value = 3;
            comp.attack.value = 0.006;
            comp.release.value = 0.16;
            comp.connect(dest);

            carrierOsc = attemptCtx.createOscillator();
            carrierOsc.frequency.value = 440;
            const cGain = attemptCtx.createGain();
            cGain.gain.value = 0.00001;
            carrierOsc.connect(cGain);
            cGain.connect(comp);

            if (voiceDecoded) {
              const vGain = attemptCtx.createGain();
              vGain.gain.value = 1.05;
              voiceSrc = attemptCtx.createBufferSource();
              voiceSrc.buffer = voiceDecoded;
              voiceSrc.connect(vGain);
              vGain.connect(comp);
            }
            if (musicDecoded) {
              musicGain = attemptCtx.createGain();
              musicGain.gain.value = 0.001;
              musicSrc = attemptCtx.createBufferSource();
              musicSrc.buffer = musicDecoded;
              musicSrc.loop = true;
              musicSrc.connect(musicGain);
              musicGain.connect(comp);
            }
            combinedStream = new MediaStream([...vTracks, ...dest.stream.getAudioTracks()]);
          } catch (_) {
            combinedStream = videoStream;
          }
        }

        const fmt = pickBestRecorderMime(preferWebmFallback);
        const recOpts = fmt.mimeType
          ? { mimeType: fmt.mimeType, videoBitsPerSecond: 6000000, audioBitsPerSecond: 128000 }
          : { videoBitsPerSecond: 6000000 };
        recorder = new MediaRecorder(combinedStream, recOpts);
        const chunks = [];
        recorder.ondataavailable = (ev) => {
          if (ev.data && ev.data.size > 0) chunks.push(ev.data);
        };
        const stopPromise = new Promise((resolve, reject) => {
          recorder.onstop = () => {
            const actualMime = recorder.mimeType || fmt.mimeType || "video/webm";
            resolve({ blob: new Blob(chunks, { type: actualMime }), actualMime });
          };
          recorder.onerror = (e) => reject(e.error || new Error("Video kaydı sırasında hata oluştu."));
        });

        await _drawAsync(ctx, 0);
        if (vTrack && typeof vTrack.requestFrame === "function") {
          try { vTrack.requestFrame(); } catch (_) {}
        }
        recorder.start(250);

        if (attemptCtx && comp) {
          try {
            if (attemptCtx.state === "suspended") await attemptCtx.resume();
            const t0 = attemptCtx.currentTime + 0.02;
            if (carrierOsc) carrierOsc.start(t0);
            if (musicSrc && musicGain) {
              const baseVol = Math.max(0.05, Math.min(0.45, Number(opts.musicVolume) || 0.14));
              const duckVol = Math.max(0.025, baseVol * 0.34);
              const voiceDur = voiceDecoded ? (voiceDecoded.duration || 0) : 0;
              musicGain.gain.setValueAtTime(0.001, t0);
              musicGain.gain.linearRampToValueAtTime(baseVol, t0 + 0.40);
              if (voiceDur > 0.2) {
                musicGain.gain.linearRampToValueAtTime(duckVol, t0 + 0.46);
                const duckEnd = Math.min(dur - 1.0, 0.50 + voiceDur);
                musicGain.gain.setValueAtTime(duckVol, t0 + Math.max(0.6, duckEnd));
                musicGain.gain.linearRampToValueAtTime(baseVol, t0 + Math.min(dur - 0.3, duckEnd + 0.55));
              }
              musicGain.gain.setValueAtTime(baseVol, t0 + Math.max(1.2, dur - 1.2));
              musicGain.gain.linearRampToValueAtTime(0.001, t0 + dur);
              musicSrc.start(t0);
            }
            if (voiceSrc) voiceSrc.start(t0 + 0.40);
            if (sfxPreset !== "off") {
              sfxHandle = scheduleSfxTimeline(attemptCtx, comp, t0, dur, { preset: sfxPreset });
            }
          } catch (_) {}
        }

        const totalFrames = Math.round(dur * fps);
        const startTs = performance.now();
        let cancelled = false;

        await new Promise((resolve) => {
          let frameIdx = 1;
          const tick = async () => {
            if (opts.signal && opts.signal.aborted) {
              cancelled = true;
              resolve();
              return;
            }
            const elapsed = Math.min(dur, (performance.now() - startTs) / 1000);
            await _drawAsync(ctx, elapsed);
            if (vTrack && typeof vTrack.requestFrame === "function") {
              try { vTrack.requestFrame(); } catch (_) {}
            }
            if (typeof opts.onProgress === "function") {
              opts.onProgress(Math.min(100, Math.round((elapsed / dur) * 100)), elapsed, dur);
            }
            if (elapsed >= dur || frameIdx >= totalFrames + 2) {
              resolve();
              return;
            }
            frameIdx++;
            const targetMs = frameIdx * (1000 / fps);
            const waitMs = Math.max(4, Math.min(40, targetMs - (performance.now() - startTs)));
            setTimeout(tick, waitMs);
          };
          setTimeout(tick, 1000 / fps);
        });

        await new Promise((r) => setTimeout(r, 140));
        try { if (recorder.state === "recording") recorder.requestData(); } catch (_) {}
        try { if (recorder.state !== "inactive") recorder.stop(); } catch (_) {}

        const { blob, actualMime } = await stopPromise;
        const actualExt = _extFromMime(actualMime, fmt.ext);
        try { if (sfxHandle) sfxHandle.stop(); } catch (_) {}
        try { if (carrierOsc) carrierOsc.stop(); } catch (_) {}
        try { if (musicSrc) musicSrc.stop(); } catch (_) {}
        try { if (voiceSrc) voiceSrc.stop(); } catch (_) {}
        try { if (combinedStream) combinedStream.getTracks().forEach((tr) => tr.stop()); } catch (_) {}
        try { if (videoStream) videoStream.getTracks().forEach((tr) => tr.stop()); } catch (_) {}

        if (cancelled) return { cancelled: true, blob: null, actualMime, actualExt, probe: null };
        const probe = await probeVideoBlob(blob, dur);
        return { cancelled: false, blob, actualMime, actualExt, probe };
      } finally {
        try { if (sfxHandle) sfxHandle.stop(); } catch (_) {}
        try { if (carrierOsc) carrierOsc.stop(); } catch (_) {}
        try { if (musicSrc) musicSrc.stop(); } catch (_) {}
        try { if (voiceSrc) voiceSrc.stop(); } catch (_) {}
        try { if (combinedStream) combinedStream.getTracks().forEach((tr) => tr.stop()); } catch (_) {}
        try { if (videoStream) videoStream.getTracks().forEach((tr) => tr.stop()); } catch (_) {}
        try { canvas.remove(); } catch (_) {}
      }
    }

    try {
      if (wcAvailable) {
        try {
          const wcRes = await root.KPRMp4Exporter.encodeToMp4({
            width: W,
            height: H,
            fps,
            durationSec: dur,
            bitrate: 4800000,
            drawFrame: _drawAsync,
            voiceAudioUrl: opts.voiceAudioUrl,
            musicUrl: opts.musicUrl,
            musicVolume: Math.max(0.05, Math.min(0.45, Number(opts.musicVolume) || 0.14)),
            voiceDelaySec: 0.40,
            voiceGain: 1.05,
            onScheduleSfx: sfxPreset !== "off"
              ? (offCtx, dest, t0, d) => scheduleSfxTimeline(offCtx, dest, t0, d, { preset: sfxPreset })
              : null,
            signal: opts.signal,
            onProgress: opts.onProgress
          });
          if (wcRes.cancelled) return { cancelled: true, ext: "mp4", sizeBytes: 0 };
          const wcProbe = await probeVideoBlob(wcRes.blob, dur);
          if (wcRes.blob && wcRes.blob.size >= 40000 && wcProbe.ok) {
            if (typeof opts.onProgress === "function") opts.onProgress(100, dur, dur, "done");
            const safeSlug = String(opts.slug || "kpr-ilan").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 36) || "kpr-ilan";
            const prefix = safeProfile === "reels" ? "kpr-reels" : "kpr-shorts";
            const filename = `${prefix}-${safeSlug}-${effTheme}.mp4`;
            const blobUrl = URL.createObjectURL(wcRes.blob);
            if (opts.autoDownload !== false) {
              const a = document.createElement("a");
              a.href = blobUrl;
              a.download = filename;
              document.body.appendChild(a);
              a.click();
              a.remove();
              if (!opts.keepBlobUrl) {
                setTimeout(() => { try { URL.revokeObjectURL(blobUrl); } catch (_) {} }, 60000);
              }
            }
            return {
              cancelled: false,
              filename,
              ext: "mp4",
              mimeType: "video/mp4",
              engine: "webcodecs",
              videoCodec: wcRes.videoCodec,
              audioCodec: wcRes.audioCodec,
              fastStart: true,
              sizeBytes: wcRes.blob.size,
              durationSec: (wcProbe.duration && Number.isFinite(wcProbe.duration)) ? wcProbe.duration : dur,
              width: wcProbe.width || W,
              height: wcProbe.height || H,
              blob: wcRes.blob,
              blobUrl
            };
          }
          console.warn("WebCodecs MP4 doğrulaması başarısız, MediaRecorder yedeğine geçiliyor:", wcProbe);
        } catch (wcErr) {
          console.warn("WebCodecs MP4 başarısız, MediaRecorder yedeğine geçiliyor:", wcErr);
        }
        if (typeof MediaRecorder === "undefined") {
          throw new Error("Video kodlanamadı: WebCodecs başarısız ve MediaRecorder yok.");
        }
      }

      if (!sharedAudioCtx && AC) {
        try { sharedAudioCtx = new AC(); } catch (_) { sharedAudioCtx = null; }
      }
      [voiceDecoded, musicDecoded] = await Promise.all([
        sharedAudioCtx && opts.voiceAudioUrl ? _preloadAudioBuffer(sharedAudioCtx, opts.voiceAudioUrl) : Promise.resolve(null),
        sharedAudioCtx && opts.musicUrl ? _preloadAudioBuffer(sharedAudioCtx, opts.musicUrl) : Promise.resolve(null)
      ]);
      let attempt = await _recordOnce(false);
      if (attempt.cancelled) return { cancelled: true, ext: attempt.actualExt, sizeBytes: 0 };

      const needFallback = !attempt.blob || attempt.blob.size < 40000 || !attempt.probe || !attempt.probe.ok;
      if (needFallback) {
        const fb = await _recordOnce(true);
        if (fb.cancelled) return { cancelled: true, ext: fb.actualExt, sizeBytes: 0 };
        if (fb.blob && fb.blob.size > (attempt.blob ? attempt.blob.size : 0)) attempt = fb;
      }

      if (!attempt.blob || attempt.blob.size < 40000) {
        throw new Error("Oluşturulan video beklenenden küçük/bozuk çıktı. Chrome veya Edge masaüstünde yeniden deneyin.");
      }
      if (attempt.probe && attempt.probe.reason === "metadata" && (attempt.probe.width === 0 || attempt.probe.height === 0)) {
        throw new Error("Tarayıcı bu video kodlamasında görüntü katmanı oluşturamadı.");
      }
      if (attempt.probe && attempt.probe.reason === "truncated_duration") {
        throw new Error("Tarayıcı video kaydını beklenenden kısa kesti. Chrome/Edge güncel sürümüyle tekrar deneyin.");
      }

      const safeSlug = String(opts.slug || "kpr-ilan").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 36) || "kpr-ilan";
      const prefix = safeProfile === "reels" ? "kpr-reels" : "kpr-shorts";
      const filename = `${prefix}-${safeSlug}-${effTheme}.${attempt.actualExt}`;
      const blobUrl = URL.createObjectURL(attempt.blob);

      if (opts.autoDownload !== false) {
        const a = document.createElement("a");
        a.href = blobUrl;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        if (!opts.keepBlobUrl) {
          setTimeout(() => { try { URL.revokeObjectURL(blobUrl); } catch (_) {} }, 60000);
        }
      }

      return {
        cancelled: false,
        filename,
        ext: attempt.actualExt,
        mimeType: attempt.actualMime,
        sizeBytes: attempt.blob.size,
        durationSec: (attempt.probe && attempt.probe.duration && Number.isFinite(attempt.probe.duration)) ? attempt.probe.duration : dur,
        width: (attempt.probe && attempt.probe.width) ? attempt.probe.width : W,
        height: (attempt.probe && attempt.probe.height) ? attempt.probe.height : H,
        blob: attempt.blob,
        blobUrl
      };
    } finally {
      if (bgVideoEl) {
        try { bgVideoEl.pause(); bgVideoEl.removeAttribute("src"); bgVideoEl.load(); } catch (_) {}
      }
      if (sharedAudioCtx && (ownsAudioCtx || opts.closeAudioCtx !== false)) {
        try { if (sharedAudioCtx.state !== "closed") await sharedAudioCtx.close(); } catch (_) {}
      }
    }
  }

  root.KPRShortsCanvas = {
    THEMES,
    CAMERA_MODES,
    resolveTheme,
    resolveCameraMode,
    buildWordPhrases,
    buildSfxCues,
    scheduleSfxTimeline,
    previewSfxSample,
    loadCorsImage,
    loadVideoElement,
    seekVideoFrame,
    drawFrame,
    exportVideo,
    pickBestRecorderMime,
    probeVideoBlob
  };
})(window);
