/* ==========================================================================
   KAMU PERSONEL REHBERİ — PRO MOTION-GRAPHICS REELS CANVAS MOTORU (v3.1)
   1080×1920 (9:16) Tam Ekran Sinematik Feed Motion (Varsayılan) + 4 Yedek Şablon
   + Hibrit Video Klip / 2.5D Kamera + Karaoke Alt Yazı + FastStart MP4
   ========================================================================== */
(function (root) {
  "use strict";

  const W = 1080;
  const H = 1920;

  const STYLES = {
    cinematic_feed: { label: "🎥 Sinematik Feed Motion (Önerilen)", accent: "#F5B82E", gold: "#F5B82E", tint: "rgba(6, 8, 12, 0.72)" },
    kinetic_showcase: { label: "⚡ Kinetik İlan Vitrini", accent: "#F5B82E", gold: "#F5B82E", tint: "rgba(6, 9, 16, 0.74)" },
    breaking_news: { label: "🚨 Son Dakika Haber", accent: "#EF4444", gold: "#F5B82E", tint: "rgba(20, 7, 10, 0.74)" },
    minimal_editorial: { label: "🏛️ Minimalist Editoryal", accent: "#EAB308", gold: "#F5B82E", tint: "rgba(8, 10, 14, 0.78)" },
    data_spotlight: { label: "📊 Çoklu Kadro Akışı", accent: "#06B6D4", gold: "#F5B82E", tint: "rgba(5, 11, 20, 0.76)" }
  };

  function resolveStyle(style, isNews, templateType) {
    const s = String(style || "auto").trim().toLowerCase();
    if (STYLES[s]) return s;
    void isNews;
    void templateType;
    return "cinematic_feed";
  }

  const clamp01 = (v) => Math.max(0, Math.min(1, v));
  const prog = (t, t0, t1) => clamp01((t - t0) / Math.max(0.001, t1 - t0));
  const easeOutCubic = (x) => 1 - Math.pow(1 - clamp01(x), 3);
  const easeOutBack = (x) => {
    const t = clamp01(x);
    const c1 = 1.70158;
    const c3 = c1 + 1;
    return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
  };

  function roundRectPath(ctx, x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.arcTo(x + w, y, x + w, y + h, rad);
    ctx.arcTo(x + w, y + h, x, y + h, rad);
    ctx.arcTo(x, y + h, x, y, rad);
    ctx.arcTo(x, y, x + w, y, rad);
    ctx.closePath();
  }

  function wrapLines(ctx, text, maxWidth, maxLines) {
    const words = String(text || "").trim().split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    const lines = [];
    let cur = words[0];
    for (let i = 1; i < words.length; i++) {
      const test = cur + " " + words[i];
      if (ctx.measureText(test).width <= maxWidth) {
        cur = test;
      } else {
        lines.push(cur);
        cur = words[i];
        if (lines.length >= maxLines - 1) {
          const rest = words.slice(i).join(" ");
          cur = rest;
          break;
        }
      }
    }
    if (cur) lines.push(cur);
    return lines.slice(0, maxLines).map((ln) => {
      let s = ln;
      while (s.length > 4 && ctx.measureText(s).width > maxWidth) {
        s = s.slice(0, -2) + "…";
      }
      return s;
    });
  }

  function buildWordPhrases(scriptText, durationSec) {
    const words = String(scriptText || "").trim().split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    const speechDur = Math.max(3.0, Math.min(durationSec * 0.72, words.length * 0.42));
    const weights = words.map((w) => Math.max(2, w.replace(/[^\wçğıöşüÇĞİÖŞÜ]/g, "").length) + (/[.!?]$/.test(w) ? 2.4 : 0));
    const totalW = weights.reduce((a, b) => a + b, 0) || 1;
    let cur = 0.45;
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

  function loadCorsImage(src) {
    return new Promise((resolve) => {
      if (!src) { resolve(null); return; }
      const img = new Image();
      if (!src.startsWith("data:")) img.crossOrigin = "anonymous";
      img.onload = () => resolve(img);
      img.onerror = () => resolve(null);
      img.src = src;
    });
  }

  function extractCards(form, isNews) {
    const rows = Array.isArray(form.rows) ? form.rows : [];
    const cards = rows.filter((r) => r && (r.label || r.value)).slice(0, 5).map((r) => ({
      label: String(r.label || "Bilgi").slice(0, 32),
      value: String(r.value || "Resmî Kılavuzda").slice(0, 46),
      tag: String(r.tag || "").slice(0, 16)
    }));
    if (cards.length) return cards;
    return [
      { label: "Durum", value: isNews ? "Resmî Duyuru Yayımlandı" : "Başvurular Aktif", tag: "GÜNCEL" },
      { label: "Kaynak", value: String(form.institution_chip || form.headline || "Resmî Portal").slice(0, 42), tag: "" },
      { label: "Detaylar", value: "kamupersonelrehberiniz.me", tag: "KILAVUZ" }
    ];
  }

  function drawCoverImage(ctx, img, scale, shiftY, blurPx, brightness) {
    ctx.save();
    ctx.fillStyle = "#05070c";
    ctx.fillRect(0, 0, W, H);
    if (img && img.naturalWidth > 0) {
      const iw = img.naturalWidth;
      const ih = img.naturalHeight;
      const baseScale = Math.max(W / iw, H / ih) * scale;
      const dw = iw * baseScale;
      const dh = ih * baseScale;
      const dx = (W - dw) / 2;
      const dy = (H - dh) / 2 + shiftY;
      try {
        ctx.filter = `brightness(${brightness.toFixed(2)}) contrast(1.12) blur(${blurPx.toFixed(1)}px)`;
      } catch (_) {}
      ctx.drawImage(img, dx, dy, dw, dh);
      ctx.filter = "none";
    } else {
      const grd = ctx.createRadialGradient(W * 0.3, H * 0.2, 60, W * 0.5, H * 0.5, H * 0.78);
      grd.addColorStop(0, "#1b2845");
      grd.addColorStop(0.65, "#070b14");
      grd.addColorStop(1, "#04060b");
      ctx.fillStyle = grd;
      ctx.fillRect(0, 0, W, H);
    }
    ctx.restore();
  }

  function drawCinematicFeedFallback(ctx, state, tSec) {
    const dur = Math.max(4, Number(state.durationSec) || 14);
    const t = Math.max(0, Math.min(dur, Number(tSec) || 0));
    const pAll = clamp01(t / dur);
    const isCover = t <= 0.18;
    const form = state.form || {};
    const isNews = (form.template_type || "") === "son_dakika_bulten";
    const accent = isNews ? "#EF4444" : "#F5B82E";
    const gold = "#F5B82E";
    drawCoverImage(ctx, state.bgImg, isCover ? 1.03 : 1.03 + 0.11 * pAll, Math.sin(t * 0.5) * 18, 0, 1);
    const sc = ctx.createLinearGradient(0, 0, 0, H);
    sc.addColorStop(0, "rgba(6,8,12,0.86)");
    sc.addColorStop(0.28, "rgba(6,8,12,0.06)");
    sc.addColorStop(0.55, "rgba(6,8,12,0.82)");
    sc.addColorStop(1, "#06080C");
    ctx.fillStyle = sc;
    ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = "rgba(255,255,255,0.18)";
    ctx.lineWidth = 2;
    ctx.strokeRect(28, 58, W - 56, H - 116);
    ctx.fillStyle = gold;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = "800 22px 'Montserrat',sans-serif";
    ctx.fillText(String(form.top_badge || (isNews ? "SON DAKİKA" : "YENİ İLAN")).toUpperCase(), W / 2, 186);
    const l1 = String(form.line1 || form.headline || form.kurum_adi || "KAMU PERSONEL REHBERİ").toUpperCase().slice(0, 32);
    const l2 = String(form.line2 || form.subheadline || form.alt_baslik || "RESMİ PERSONEL ALIMI").toUpperCase().slice(0, 30);
    const l3 = String(form.line3 || "DETAYLAR AÇIKLAMADA").toUpperCase().slice(0, 30);
    ctx.font = "800 68px 'Barlow Condensed','Montserrat',sans-serif";
    ctx.fillStyle = "#FFFFFF";
    ctx.globalAlpha = isCover ? 1 : easeOutCubic(prog(t, 0.45, 0.95));
    ctx.fillText(l1, 502, 920);
    ctx.fillStyle = accent;
    ctx.globalAlpha = isCover ? 1 : easeOutCubic(prog(t, 1.05, 1.55));
    ctx.fillText(l2, 502, 1002);
    ctx.fillStyle = "#FFFFFF";
    ctx.globalAlpha = isCover ? 1 : easeOutCubic(prog(t, 1.65, 2.15));
    ctx.fillText(l3, 502, 1084);
    ctx.globalAlpha = 1;
    ctx.fillStyle = "rgba(255,255,255,0.88)";
    ctx.font = "700 18px 'Montserrat',sans-serif";
    ctx.fillText("KAMUPERSONELREHBERINIZ.ME", 502, 1554);
    ctx.fillStyle = gold;
    ctx.fillRect(56, 1606, 968 * (isCover ? 0.08 : pAll), 5);
  }

  function drawFrame(ctx, state, tSec) {
    const dur = Math.max(4, Number(state.durationSec) || 12);
    const t = Math.max(0, Math.min(dur, Number(tSec) || 0));
    const pAll = clamp01(t / dur);
    const form = state.form || {};
    const isNews = (form.template_type || "") === "son_dakika_bulten";
    const styleKey = resolveStyle(state.style, isNews, form.template_type || "");
    if (styleKey === "cinematic_feed") {
      if (root.KPRShortsCanvas && typeof root.KPRShortsCanvas.drawFrame === "function") {
        root.KPRShortsCanvas.drawFrame(ctx, Object.assign({}, state, {
          safeProfile: state.safeProfile || "reels",
          theme: state.theme || (isNews ? "breaking_crimson" : "gold_prestige"),
          cameraMode: state.cameraMode || "gimbal_orbit"
        }), t);
        return;
      }
      drawCinematicFeedFallback(ctx, state, t);
      return;
    }
    const theme = STYLES[styleKey] || STYLES.kinetic_showcase;
    const accent = theme.accent;
    const gold = theme.gold;

    const s1End = dur * 0.28;
    const s2End = dur * 0.77;

    // 1. Arka Plan & Sinematik Perde
    const inS2 = t >= s1End && t <= s2End;
    const bgScale = 1.03 + 0.08 * pAll;
    const bgBlur = inS2 ? 6 * easeOutCubic(prog(t, s1End, s1End + 0.45)) : 2;
    drawCoverImage(ctx, state.bgImg, bgScale, -18 * pAll, bgBlur, inS2 ? 0.25 : 0.36);

    const scrim = ctx.createLinearGradient(0, 0, 0, H);
    scrim.addColorStop(0, "rgba(5,7,12,0.72)");
    scrim.addColorStop(0.45, theme.tint);
    scrim.addColorStop(1, "rgba(4,6,11,0.96)");
    ctx.fillStyle = scrim;
    ctx.fillRect(0, 0, W, H);

    // 1b. Mimari Micro-Grid & Sinematik Vinyet
    ctx.save();
    ctx.strokeStyle = "rgba(255,255,255,0.032)";
    ctx.lineWidth = 1;
    for (let gx = 90; gx < W; gx += 90) {
      ctx.beginPath();
      ctx.moveTo(gx, 0);
      ctx.lineTo(gx, H);
      ctx.stroke();
    }
    for (let gy = 90; gy < H; gy += 90) {
      ctx.beginPath();
      ctx.moveTo(0, gy);
      ctx.lineTo(W, gy);
      ctx.stroke();
    }
    const vig = ctx.createRadialGradient(W / 2, H / 2, W * 0.25, W / 2, H / 2, H * 0.65);
    vig.addColorStop(0, "rgba(0,0,0,0)");
    vig.addColorStop(1, "rgba(2,4,9,0.68)");
    ctx.fillStyle = vig;
    ctx.fillRect(0, 0, W, H);

    // 1c. 5 Yüzen Bokeh Işık Küresi
    const orbs = [
      { x: 240, y: 460, r: 170, c: "rgba(245,184,46,0.14)" },
      { x: 860, y: 780, r: 210, c: "rgba(56,189,248,0.11)" },
      { x: 290, y: 1180, r: 160, c: "rgba(99,102,241,0.13)" },
      { x: 820, y: 340, r: 140, c: "rgba(16,185,129,0.10)" },
      { x: 540, y: 1440, r: 190, c: "rgba(245,184,46,0.09)" }
    ];
    orbs.forEach((o, idx) => {
      const ox = o.x + Math.sin(t * (0.45 + idx * 0.12) + idx * 1.4) * (28 + idx * 6);
      const oy = o.y + Math.cos(t * (0.38 + idx * 0.1) + idx * 1.1) * (24 + idx * 5);
      const og = ctx.createRadialGradient(ox, oy, 10, ox, oy, o.r);
      og.addColorStop(0, o.c);
      og.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = og;
      ctx.beginPath();
      ctx.arc(ox, oy, o.r, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.restore();

    // Altın ışık süpürmesi + Sahne geçiş flaş süpürmesi
    ctx.save();
    const sweepX = -460 + 2040 * ((t * 0.22) % 1);
    ctx.translate(sweepX, H * 0.5);
    ctx.rotate(0.3);
    const swGrad = ctx.createLinearGradient(-200, 0, 200, 0);
    swGrad.addColorStop(0, "rgba(245,184,46,0)");
    swGrad.addColorStop(0.5, "rgba(245,184,46,0.14)");
    swGrad.addColorStop(1, "rgba(245,184,46,0)");
    ctx.fillStyle = swGrad;
    ctx.fillRect(-200, -1400, 400, 2800);
    ctx.restore();

    const w1 = prog(t, s1End - 0.26, s1End + 0.22);
    const w2 = prog(t, s2End - 0.26, s2End + 0.22);
    const activeWipe = (w1 > 0 && w1 < 1) ? w1 : ((w2 > 0 && w2 < 1) ? w2 : 0);
    if (activeWipe > 0) {
      ctx.save();
      ctx.globalAlpha = Math.sin(activeWipe * Math.PI) * 0.9;
      ctx.translate(-650 + 2100 * easeOutCubic(activeWipe), H * 0.5);
      ctx.rotate(0.28);
      const wg = ctx.createLinearGradient(-260, 0, 260, 0);
      wg.addColorStop(0, "rgba(245,184,46,0)");
      wg.addColorStop(0.45, "rgba(245,184,46,0.28)");
      wg.addColorStop(0.55, "rgba(255,255,255,0.24)");
      wg.addColorStop(1, "rgba(245,184,46,0)");
      ctx.fillStyle = wg;
      ctx.fillRect(-260, -1400, 520, 2800);
      ctx.restore();
    }

    // 2. Kod Çizimli SVG-Benzeri Çerçeve, 4 Köşe HUD Parantezi & Radar Halkaları
    ctx.save();
    const frameDraw = easeOutCubic(prog(t, 0.05, 1.8));
    roundRectPath(ctx, 34, 34, 1012, 1852, 34);
    ctx.strokeStyle = accent;
    ctx.globalAlpha = styleKey === "minimal_editorial" ? 0.72 : 0.3;
    ctx.lineWidth = styleKey === "minimal_editorial" ? 3 : 2;
    ctx.setLineDash([5760]);
    ctx.lineDashOffset = 5760 * (1 - frameDraw);
    ctx.stroke();
    ctx.setLineDash([]);

    // 4 Köşe HUD Bracket
    const hudP = easeOutCubic(prog(t, 0.05, 0.75));
    if (hudP > 0.02) {
      const arm = 60 * hudP;
      ctx.strokeStyle = gold;
      ctx.globalAlpha = 0.85 * hudP;
      ctx.lineWidth = 4;
      ctx.lineCap = "round";
      [
        [54, 54 + arm, 54, 54, 54 + arm, 54],
        [W - 54 - arm, 54, W - 54, 54, W - 54, 54 + arm],
        [54, H - 54 - arm, 54, H - 54, 54 + arm, H - 54],
        [W - 54 - arm, H - 54, W - 54, H - 54, W - 54, H - 54 - arm]
      ].forEach(([x1, y1, x2, y2, x3, y3]) => {
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.lineTo(x3, y3);
        ctx.stroke();
      });
    }

    // Radar halkası
    const rDraw = easeOutCubic(prog(t, 0.1, 1.4));
    ctx.beginPath();
    ctx.arc(540, 640, 245, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * rDraw);
    ctx.strokeStyle = accent;
    ctx.globalAlpha = 0.22;
    ctx.lineWidth = 2;
    ctx.stroke();

    ctx.save();
    ctx.translate(540, 640);
    ctx.rotate((t * 14 * Math.PI) / 180);
    ctx.beginPath();
    ctx.arc(0, 0, 355, 0, Math.PI * 2);
    ctx.strokeStyle = gold;
    ctx.globalAlpha = 0.14;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([14, 14]);
    ctx.stroke();
    ctx.restore();
    ctx.restore();

    // 3. Üst 3 Segmentli İlerleme Çubuğu
    const segs = [prog(t, 0, s1End), prog(t, s1End, s2End), prog(t, s2End, dur)];
    const segW = (W - 112 - 24) / 3;
    segs.forEach((sp, idx) => {
      const sx = 56 + idx * (segW + 12);
      ctx.save();
      roundRectPath(ctx, sx, 52, segW, 6, 3);
      ctx.fillStyle = "rgba(255,255,255,0.18)";
      ctx.fill();
      if (sp > 0) {
        roundRectPath(ctx, sx, 52, Math.max(6, segW * sp), 6, 3);
        ctx.fillStyle = accent;
        ctx.fill();
      }
      ctx.restore();
    });

    // Son Dakika üst ticker bandı
    if (styleKey === "breaking_news") {
      ctx.save();
      const tkG = ctx.createLinearGradient(0, 82, W, 82);
      tkG.addColorStop(0, "#991B1B");
      tkG.addColorStop(0.5, "#DC2626");
      tkG.addColorStop(1, "#991B1B");
      ctx.fillStyle = tkG;
      ctx.fillRect(0, 82, W, 54);
      ctx.fillStyle = "rgba(245,184,46,0.8)";
      ctx.fillRect(0, 134, W, 2);
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "800 25px 'Barlow Condensed','Plus Jakarta Sans',sans-serif";
      ctx.textBaseline = "middle";
      const tkText = "🔴 SON DAKİKA  •  KAMU PERSONEL REHBERİ  •  RESMÎ BÜLTEN  •  KAMUPERSONELREHBERİNİZ.ME  •  ";
      const offset = -((t * 135) % 920);
      ctx.fillText(tkText + tkText, offset, 109);
      ctx.restore();
    }

    // Üst Marka Rozeti & Tarih
    const topY = styleKey === "breaking_news" ? 158 : 92;
    ctx.save();
    roundRectPath(ctx, 64, topY, 395, 52, 26);
    ctx.fillStyle = "rgba(9,13,22,0.74)";
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.16)";
    ctx.lineWidth = 1.5;
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(92, topY + 26, 7, 0, Math.PI * 2);
    ctx.fillStyle = accent;
    ctx.globalAlpha = 0.65 + 0.35 * Math.sin(t * 6.5);
    ctx.fill();
    ctx.globalAlpha = 1;

    ctx.fillStyle = "#F8FAFC";
    ctx.font = "800 23px 'Barlow Condensed','Plus Jakarta Sans',sans-serif";
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";
    ctx.fillText("KAMU PERSONEL REHBERİ", 112, topY + 27);

    const badgeTopTxt = String(form.top_badge || (isNews ? "SON DAKİKA" : "YENİ İLAN")).toUpperCase().slice(0, 22);
    roundRectPath(ctx, W - 310, topY, 246, 52, 26);
    ctx.fillStyle = "rgba(9,13,22,0.65)";
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.14)";
    ctx.stroke();
    ctx.fillStyle = "rgba(255,255,255,0.85)";
    ctx.font = "700 21px 'Plus Jakarta Sans',sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(badgeTopTxt, W - 187, topY + 27);
    ctx.restore();

    const line1 = String(form.headline || form.institution_chip || "KAMU PERSONEL REHBERİ").toUpperCase();
    const line2 = String(form.subheadline || "RESMÎ PERSONEL ALIMI").toUpperCase();
    const line3 = String(form.line3 || (isNews ? "DETAYLAR AÇIKLAMADA" : "RESMİ DUYURU YAYIMLANDI")).toUpperCase();
    const instChip = String(form.institution_chip || form.headline || "Kamu Kurumu").slice(0, 34);

    // 4. SAHNE 1 (0 -> s1End): Kanca, Nabız Halkalı Logo & Kinetik Maskeli Tipografi
    const s1In = easeOutCubic(prog(t, 0, 0.32));
    const s1ExitP = easeOutCubic(prog(t, s1End - 0.32, s1End));
    const s1Op = s1In * (1 - s1ExitP);
    if (s1Op > 0.01) {
      ctx.save();
      ctx.globalAlpha = s1Op;
      const s1Scale = 0.96 + 0.04 * s1In + 0.055 * s1ExitP;
      ctx.translate(W / 2, H / 2);
      ctx.scale(s1Scale, s1Scale);
      ctx.translate(-W / 2, -H / 2);

      // Kurum logosu çemberi + enerji nabzı
      const pLogo = easeOutBack(prog(t, 0.05, 0.65));
      const logoR = 96 * (0.45 + 0.55 * pLogo);
      const lp = (t * 0.85) % 1;
      ctx.save();
      ctx.translate(W / 2, 525);
      ctx.beginPath();
      ctx.arc(0, 0, logoR * (1.06 + 0.28 * lp), 0, Math.PI * 2);
      ctx.strokeStyle = gold;
      ctx.globalAlpha = s1Op * (1 - lp) * 0.52;
      ctx.lineWidth = 3;
      ctx.stroke();
      ctx.globalAlpha = s1Op;
      ctx.beginPath();
      ctx.arc(0, 0, logoR, 0, Math.PI * 2);
      ctx.fillStyle = state.logoImg ? "#FFFFFF" : "#1E293B";
      ctx.fill();
      ctx.lineWidth = 5;
      ctx.strokeStyle = accent;
      ctx.stroke();
      if (state.logoImg && state.logoImg.naturalWidth > 0) {
        ctx.save();
        ctx.beginPath();
        ctx.arc(0, 0, Math.max(4, logoR - 8), 0, Math.PI * 2);
        ctx.clip();
        const sImg = Math.min((logoR * 1.48) / state.logoImg.naturalWidth, (logoR * 1.48) / state.logoImg.naturalHeight);
        const lw = state.logoImg.naturalWidth * sImg;
        const lh = state.logoImg.naturalHeight * sImg;
        ctx.drawImage(state.logoImg, -lw / 2, -lh / 2, lw, lh);
        ctx.restore();
      } else {
        ctx.fillStyle = gold;
        ctx.font = "900 54px 'Barlow Condensed','Plus Jakarta Sans',sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText("KPR", 0, 4);
      }
      ctx.restore();

      // Üst vurgu hapı
      const pB = easeOutCubic(prog(t, 0.18, 0.58));
      ctx.save();
      ctx.globalAlpha = s1Op * pB;
      const bY = 664 + 30 * (1 - pB);
      roundRectPath(ctx, W / 2 - 200, bY, 400, 62, 31);
      ctx.fillStyle = accent;
      ctx.fill();
      ctx.fillStyle = styleKey === "breaking_news" ? "#FFFFFF" : "#090D16";
      ctx.font = "900 29px 'Barlow Condensed','Plus Jakarta Sans',sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(badgeTopTxt, W / 2, bY + 32);
      ctx.restore();

      // 3 Satırlı Kinetik Tipografi
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      let curY = 772;
      const heroSpecs = [
        { text: line1, font: "900 68px 'Barlow Condensed','Plus Jakarta Sans',sans-serif", color: "#FFFFFF", maxL: 2, lh: 76, t0: 0.38 },
        { text: line2, font: "900 78px 'Barlow Condensed','Plus Jakarta Sans',sans-serif", color: gold, maxL: 2, lh: 84, t0: 0.54 },
        { text: line3, font: "800 56px 'Barlow Condensed','Plus Jakarta Sans',sans-serif", color: "#F1F5F9", maxL: 1, lh: 66, t0: 0.72 }
      ];
      heroSpecs.forEach((sp) => {
        const pL = easeOutBack(prog(t, sp.t0, sp.t0 + 0.5));
        ctx.save();
        ctx.globalAlpha = s1Op * clamp01(prog(t, sp.t0, sp.t0 + 0.28));
        ctx.font = sp.font;
        ctx.fillStyle = sp.color;
        ctx.shadowColor = "rgba(0,0,0,0.72)";
        ctx.shadowBlur = 24;
        const lines = wrapLines(ctx, sp.text, 920, sp.maxL);
        lines.forEach((ln) => {
          ctx.fillText(ln, W / 2, curY + 40 * (1 - pL));
          curY += sp.lh;
        });
        curY += 10;
        ctx.restore();
      });

      // Çizilen Altın Ayırıcı
      const pDiv = easeOutCubic(prog(t, 0.9, 1.45));
      if (pDiv > 0.01) {
        const dw = 340 * pDiv;
        const dGrad = ctx.createLinearGradient(W / 2 - dw / 2, curY + 18, W / 2 + dw / 2, curY + 18);
        dGrad.addColorStop(0, "transparent");
        dGrad.addColorStop(0.5, accent);
        dGrad.addColorStop(1, "transparent");
        ctx.fillStyle = dGrad;
        ctx.fillRect(W / 2 - dw / 2, curY + 18, dw, 7);
      }

      // Meta haplar (KPSS / Tarih / Şehir)
      const metaList = (Array.isArray(form.meta_items) && form.meta_items.length)
        ? form.meta_items.slice(0, 3)
        : [String(form.top_right_tag || "RESMÎ DUYURU").slice(0, 22)];
      const pillW = Math.min(280, (920 - (metaList.length - 1) * 16) / metaList.length);
      const totalRowW = metaList.length * pillW + (metaList.length - 1) * 16;
      const startX = (W - totalRowW) / 2;
      const pillY = curY + 54;
      metaList.forEach((m, i) => {
        const pm = easeOutCubic(prog(t, 1.05 + i * 0.14, 1.48 + i * 0.14));
        ctx.save();
        ctx.globalAlpha = s1Op * pm;
        const px = startX + i * (pillW + 16);
        const py = pillY + 24 * (1 - pm);
        roundRectPath(ctx, px, py, pillW, 58, 14);
        ctx.fillStyle = "rgba(15,23,42,0.82)";
        ctx.fill();
        ctx.strokeStyle = "rgba(255,255,255,0.22)";
        ctx.lineWidth = 1.5;
        ctx.stroke();
        ctx.fillStyle = "#F8FAFC";
        ctx.font = "800 24px 'Barlow Condensed','Plus Jakarta Sans',sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(String(m || "").toUpperCase().slice(0, 20), px + pillW / 2, py + 30);
        ctx.restore();
      });

      ctx.restore();
    }

    // 5. SAHNE 2 (s1End -> s2End): Cam Detay Kartları & Aktif Odak Taraması
    const s2In = easeOutCubic(prog(t, s1End - 0.15, s1End + 0.35));
    const s2ExitP = easeOutCubic(prog(t, s2End - 0.35, s2End));
    const s2Op = s2In * (1 - s2ExitP);
    if (s2Op > 0.01) {
      ctx.save();
      ctx.globalAlpha = s2Op;
      const s2Scale = 0.95 + 0.05 * s2In + 0.05 * s2ExitP;
      ctx.translate(W / 2, H / 2);
      ctx.scale(s2Scale, s2Scale);
      ctx.translate(-W / 2, -H / 2);

      const ph = easeOutCubic(prog(t, s1End, s1End + 0.45));
      const hy = 236 - 26 * (1 - ph);
      roundRectPath(ctx, 68, hy, W - 136, 128, 24);
      ctx.fillStyle = "rgba(11,16,28,0.86)";
      ctx.fill();
      ctx.strokeStyle = "rgba(255,255,255,0.16)";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      // Mini logo
      ctx.save();
      ctx.translate(132, hy + 64);
      ctx.beginPath();
      ctx.arc(0, 0, 38, 0, Math.PI * 2);
      ctx.fillStyle = state.logoImg ? "#FFFFFF" : "#1E293B";
      ctx.fill();
      ctx.lineWidth = 3;
      ctx.strokeStyle = accent;
      ctx.stroke();
      if (state.logoImg && state.logoImg.naturalWidth > 0) {
        ctx.beginPath();
        ctx.arc(0, 0, 32, 0, Math.PI * 2);
        ctx.clip();
        const sImg = Math.min(54 / state.logoImg.naturalWidth, 54 / state.logoImg.naturalHeight);
        ctx.drawImage(state.logoImg, -(state.logoImg.naturalWidth * sImg) / 2, -(state.logoImg.naturalHeight * sImg) / 2, state.logoImg.naturalWidth * sImg, state.logoImg.naturalHeight * sImg);
      } else {
        ctx.fillStyle = gold;
        ctx.font = "900 32px 'Barlow Condensed',sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText("K", 0, 2);
      }
      ctx.restore();

      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      ctx.fillStyle = accent;
      ctx.font = "800 22px 'Plus Jakarta Sans',sans-serif";
      ctx.fillText(`${badgeTopTxt} • DETAYLAR`, 192, hy + 26);
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "900 38px 'Barlow Condensed','Plus Jakarta Sans',sans-serif";
      ctx.fillText(instChip.toUpperCase().slice(0, 30), 192, hy + 60);

      // Kartlar + sırayla aktif odak parlama vurgusu
      const cards = extractCards(form, isNews);
      const s2Span = Math.max(1.2, (s2End - s1End) - 0.9);
      const focusIdx = cards.length ? Math.min(cards.length - 1, Math.floor(((t - (s1End + 0.45)) / s2Span) * cards.length)) : -1;
      cards.forEach((c, idx) => {
        const t0 = s1End + 0.18 + idx * 0.24;
        const pc = easeOutBack(prog(t, t0, t0 + 0.5));
        const opC = clamp01(prog(t, t0, t0 + 0.26));
        if (opC <= 0.01) return;
        const dir = (styleKey === "data_spotlight" && idx % 2 === 1) ? 1 : -1;
        const sx = styleKey === "data_spotlight" ? dir * 70 * (1 - pc) : 0;
        const sy = styleKey === "data_spotlight" ? 0 : 40 * (1 - pc);
        const cy = 398 + idx * 144 + sy;
        const isFocus = idx === focusIdx && t >= s1End + 0.45;

        ctx.save();
        ctx.globalAlpha = s2Op * opC;
        if (isFocus) {
          ctx.translate(W / 2, cy + 62);
          ctx.scale(1.022, 1.022);
          ctx.translate(-W / 2, -(cy + 62));
        }
        roundRectPath(ctx, 68 + sx, cy, W - 136, 124, 22);
        ctx.fillStyle = isFocus ? "rgba(18,27,48,0.94)" : "rgba(13,19,34,0.88)";
        ctx.fill();
        ctx.strokeStyle = isFocus ? gold : "rgba(255,255,255,0.14)";
        ctx.lineWidth = isFocus ? 2.5 : 1.5;
        ctx.stroke();

        roundRectPath(ctx, 68 + sx, cy, 12, 124, 6);
        ctx.fillStyle = accent;
        ctx.fill();

        ctx.fillStyle = "rgba(203,213,225,0.88)";
        ctx.font = "700 22px 'Plus Jakarta Sans',sans-serif";
        ctx.textAlign = "left";
        ctx.textBaseline = "top";
        ctx.fillText(c.label.toUpperCase(), 106 + sx, cy + 22);

        ctx.fillStyle = "#FFFFFF";
        ctx.font = "800 36px 'Barlow Condensed','Plus Jakarta Sans',sans-serif";
        const valLine = wrapLines(ctx, c.value, W - 210, 1)[0] || c.value;
        ctx.fillText(valLine, 106 + sx, cy + 60);
        ctx.restore();
      });

      ctx.restore();
    }

    // 6. SAHNE 3 (s2End -> dur): Süzülen Telefon Maketi & CTA Tap-Ripple Halkası
    const s3Op = easeOutCubic(prog(t, s2End - 0.15, s2End + 0.42));
    if (s3Op > 0.01) {
      ctx.save();
      ctx.globalAlpha = s3Op;

      const pp = easeOutBack(prog(t, s2End, s2End + 0.65));
      const floatY = Math.sin((t - s2End) * 2.8) * 7 * clamp01(pp);
      const py = 410 + 90 * (1 - pp) + floatY;
      const pw = 760;
      const px = (W - pw) / 2;

      roundRectPath(ctx, px, py, pw, 540, 42);
      const pGrad = ctx.createLinearGradient(px, py, px + pw, py + 540);
      pGrad.addColorStop(0, "#131B2E");
      pGrad.addColorStop(1, "#090E1A");
      ctx.fillStyle = pGrad;
      ctx.fill();
      ctx.lineWidth = 3;
      ctx.strokeStyle = "rgba(245,184,46,0.6)";
      ctx.stroke();

      // URL çubuğu
      const ctaSite = isNews ? "kamupersonelrehberiniz.me/haberler" : "kamupersonelrehberiniz.me";
      roundRectPath(ctx, px + 34, py + 34, pw - 68, 62, 31);
      ctx.fillStyle = "rgba(255,255,255,0.08)";
      ctx.fill();
      ctx.fillStyle = "#34D399";
      ctx.font = "800 25px 'Plus Jakarta Sans',sans-serif";
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText("🔒 " + ctaSite, px + 62, py + 65);

      // İç ilan kartı
      roundRectPath(ctx, px + 34, py + 124, pw - 68, 372, 24);
      ctx.fillStyle = "rgba(255,255,255,0.06)";
      ctx.fill();
      ctx.strokeStyle = "rgba(255,255,255,0.14)";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      roundRectPath(ctx, px + 62, py + 154, 345, 44, 10);
      ctx.fillStyle = "rgba(16,185,129,0.2)";
      ctx.fill();
      ctx.fillStyle = "#34D399";
      ctx.font = "800 21px 'Plus Jakarta Sans',sans-serif";
      ctx.fillText("✓ DOĞRULANMIŞ KAMU DUYURUSU", px + 80, py + 176);

      ctx.fillStyle = "#FFFFFF";
      ctx.font = "900 38px 'Barlow Condensed','Plus Jakarta Sans',sans-serif";
      ctx.textBaseline = "top";
      ctx.fillText(instChip.toUpperCase().slice(0, 28), px + 62, py + 220);

      ctx.fillStyle = gold;
      ctx.font = "700 27px 'Plus Jakarta Sans',sans-serif";
      ctx.fillText(line2.slice(0, 34), px + 62, py + 276);

      roundRectPath(ctx, px + 62, py + 372, pw - 124, 84, 18);
      const bG = ctx.createLinearGradient(px + 62, py + 372, px + pw - 62, py + 372);
      bG.addColorStop(0, gold);
      bG.addColorStop(1, "#F59E0B");
      ctx.fillStyle = bG;
      ctx.fill();
      ctx.fillStyle = "#090D16";
      ctx.font = "900 30px 'Barlow Condensed','Plus Jakarta Sans',sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("BAŞVURU ŞARTLARI & KILAVUZ →", W / 2, py + 414);

      // Buton üzerinde tap-ripple dokunuş halkası
      const rp = ((t - s2End) * 1.15) % 1;
      const tapOp = Math.max(0, 1 - rp) * 0.72 * clamp01(pp);
      if (tapOp > 0.02) {
        ctx.save();
        ctx.globalAlpha = s3Op * tapOp;
        ctx.beginPath();
        ctx.arc(px + pw - 115, py + 414, 18 + 32 * rp, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(255,255,255,0.22)";
        ctx.fill();
        ctx.strokeStyle = "#FFFFFF";
        ctx.lineWidth = 3;
        ctx.stroke();
        ctx.restore();
      }

      // Kapanış Başlık & Yorum Hapı
      const pt = easeOutCubic(prog(t, s2End + 0.25, s2End + 0.72));
      ctx.globalAlpha = s3Op * pt;
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "900 54px 'Barlow Condensed','Plus Jakarta Sans',sans-serif";
      ctx.fillText("TÜM DETAYLAR SİTEMİZDE", W / 2, py + 602);
      ctx.fillStyle = gold;
      ctx.font = "700 30px 'Plus Jakarta Sans',sans-serif";
      ctx.fillText("👉 " + ctaSite, W / 2, py + 664);

      roundRectPath(ctx, W / 2 - 390, py + 712, 780, 68, 34);
      ctx.fillStyle = "rgba(245,184,46,0.16)";
      ctx.fill();
      ctx.strokeStyle = gold;
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.fillStyle = "#FEF08A";
      ctx.font = "800 28px 'Barlow Condensed','Plus Jakarta Sans',sans-serif";
      ctx.fillText("💬 YORUMA “KILAVUZ” YAZ • PROFİLDEKİ LİNKE TIKLA", W / 2, py + 746);

      ctx.restore();
    }

    // 7. Karaoke Kelime-Vurgulu Alt Yazı (IG Güvenli Alan: y = 1595)
    let isSpeaking = false;
    const phrases = state.showSubtitles ? (state.phrases || []) : [];
    let activePhrase = null;
    for (let i = 0; i < phrases.length; i++) {
      if (t >= phrases[i].start - 0.06 && t <= phrases[i].end + 0.18) {
        activePhrase = phrases[i];
        isSpeaking = true;
        break;
      }
    }
    if (activePhrase && t < s2End + 0.35) {
      ctx.save();
      ctx.font = "800 38px 'Barlow Condensed','Plus Jakarta Sans',sans-serif";
      const gap = 14;
      const widths = activePhrase.words.map((w) => ctx.measureText(w.text).width);
      const totalW = widths.reduce((a, b) => a + b, 0) + Math.max(0, widths.length - 1) * gap;
      const boxW = Math.min(890, totalW + 64);
      const boxX = (W - 74 - boxW) / 2 + 24;
      const boxY = 1555;
      roundRectPath(ctx, boxX, boxY, boxW, 88, 22);
      ctx.fillStyle = "rgba(7,10,18,0.88)";
      ctx.fill();
      ctx.strokeStyle = "rgba(245,184,46,0.48)";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      let wx = boxX + (boxW - totalW) / 2;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      activePhrase.words.forEach((w, i) => {
        const isOn = t >= w.start - 0.04 && t <= w.end + 0.08;
        if (isOn) {
          roundRectPath(ctx, wx - 8, boxY + 20, widths[i] + 16, 50, 12);
          ctx.fillStyle = "rgba(245,184,46,0.22)";
          ctx.fill();
          ctx.strokeStyle = "rgba(245,184,46,0.68)";
          ctx.lineWidth = 1.5;
          ctx.stroke();
        }
        ctx.fillStyle = isOn ? gold : "#F1F5F9";
        ctx.fillText(w.text, wx, boxY + 46);
        wx += widths[i] + gap;
      });
      ctx.restore();
    }

    // 8. 24 Çubuklu Merkezden Simetrik Ses Dalgası & Marka Alt Satırı
    ctx.save();
    const totalBars = 24;
    const halfB = totalBars / 2;
    for (let i = 0; i < totalBars; i++) {
      const env = 1.0 - 0.52 * (Math.abs(i - halfB + 0.5) / halfB);
      const bh = isSpeaking
        ? (10 + 32 * env * Math.abs(Math.sin(t * 11.2 + i * 0.58)) * (0.65 + 0.35 * Math.cos(t * 4.7 + i)))
        : (6 + 10 * env * Math.abs(Math.sin(t * 3.8 + i * 0.45)));
      roundRectPath(ctx, 68 + i * 11, 1744 - bh, 6, bh, 3);
      ctx.fillStyle = i % 2 === 0 ? gold : accent;
      ctx.globalAlpha = 0.9;
      ctx.fill();
    }
    ctx.globalAlpha = 0.76;
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "800 25px 'Barlow Condensed','Plus Jakarta Sans',sans-serif";
    ctx.textAlign = "right";
    ctx.textBaseline = "bottom";
    ctx.fillText("@kamupersonelrehberi", W - 68, 1744);
    ctx.restore();

    // 9. Alt Süre İlerleme Çubuğu
    ctx.fillStyle = "rgba(255,255,255,0.12)";
    ctx.fillRect(0, H - 10, W, 10);
    const pGrad = ctx.createLinearGradient(0, H - 10, W * pAll, H - 10);
    pGrad.addColorStop(0, accent);
    pGrad.addColorStop(1, gold);
    ctx.fillStyle = pGrad;
    ctx.fillRect(0, H - 10, W * pAll, 10);

    // 10. Opsiyonel Instagram Güvenli Alan Kılavuzu (sadece editör önizlemesinde, dışa aktarmada gizli)
    if (state.showSafeZone) {
      ctx.save();
      ctx.strokeStyle = "rgba(56, 189, 248, 0.78)";
      ctx.lineWidth = 3;
      ctx.setLineDash([14, 10]);
      ctx.strokeRect(42, 160, W - 180, H - 510);
      ctx.fillStyle = "rgba(56, 189, 248, 0.14)";
      ctx.fillRect(W - 138, 940, 138, 630);
      ctx.fillRect(0, H - 350, W, 350);
      ctx.setLineDash([]);
      ctx.fillStyle = "#38BDF8";
      ctx.font = "700 22px 'Plus Jakarta Sans',sans-serif";
      ctx.textAlign = "left";
      ctx.fillText("IG GÜVENLİ ALAN KILAVUZU (Dışa aktarmada gizlenir)", 56, 194);
      ctx.restore();
    }
  }

  function pickBestRecorderMime(preferWebmFallback = false) {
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
          { mimeType: "video/mp4;codecs=avc1.640028,opus", ext: "mp4" },
          { mimeType: "video/mp4;codecs=avc1.420028,opus", ext: "mp4" },
          { mimeType: "video/mp4;codecs=avc1,opus", ext: "mp4" },
          { mimeType: "video/webm;codecs=h264,opus", ext: "webm" },
          { mimeType: "video/webm;codecs=vp9,opus", ext: "webm" },
          { mimeType: "video/webm;codecs=vp8,opus", ext: "webm" },
          { mimeType: "video/mp4", ext: "mp4" },
          { mimeType: "video/webm", ext: "webm" }
        ];
    const isAndroid = typeof navigator !== "undefined" && /android/i.test(navigator.userAgent || "");
    for (const c of candidates) {
      if (!preferWebmFallback && isAndroid && c.ext === "mp4" && (/opus/i.test(c.mimeType) || c.mimeType === "video/mp4")) continue;
      try {
        if (MediaRecorder.isTypeSupported(c.mimeType)) return c;
      } catch (_) {}
    }
    return { mimeType: "", ext: "webm" };
  }

  function probeVideoBlob(blob, expectedDurationSec = 0) {
    return new Promise((resolve) => {
      if (!blob || blob.size === 0 || typeof document === "undefined") {
        resolve({ ok: false, duration: 0, width: 0, height: 0, reason: "empty" });
        return;
      }
      let tempUrl = "";
      let done = false;
      const v = document.createElement("video");
      v.muted = true;
      v.playsInline = true;
      v.preload = "metadata";
      const finish = (res) => {
        if (done) return;
        done = true;
        clearTimeout(timer);
        try { v.pause(); v.removeAttribute("src"); v.load(); } catch (_) {}
        if (tempUrl) {
          try { URL.revokeObjectURL(tempUrl); } catch (_) {}
        }
        resolve(res);
      };
      const timer = setTimeout(() => {
        finish({
          ok: blob.size >= 40000,
          duration: Number.isFinite(v.duration) ? v.duration : 0,
          width: v.videoWidth || 0,
          height: v.videoHeight || 0,
          reason: "timeout"
        });
      }, 3500);
      v.onloadedmetadata = () => {
        const w = v.videoWidth || 0;
        const h = v.videoHeight || 0;
        const d = Number.isFinite(v.duration) ? v.duration : 0;
        const minDur = expectedDurationSec > 0 ? expectedDurationSec * 0.80 : 0;
        const durOk = !(minDur > 0 && d > 0 && d < minDur);
        finish({ ok: w > 0 && h > 0 && blob.size >= 40000 && durOk, duration: d, width: w, height: h, reason: durOk ? "metadata" : "truncated_duration" });
      };
      v.onerror = () => {
        finish({ ok: false, duration: 0, width: 0, height: 0, reason: "decode_error" });
      };
      try {
        tempUrl = URL.createObjectURL(blob);
        v.src = tempUrl;
      } catch (_) {
        finish({ ok: false, duration: 0, width: 0, height: 0, reason: "url_error" });
      }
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
    } catch (err) {
      console.debug("Reels export ses çözülemedi:", url, err);
      return null;
    }
  }

  async function exportVideo(opts) {
    const formObj = opts.form || {};
    const isNewsItem = (formObj.template_type || "") === "son_dakika_bulten";
    const resolvedStyle = resolveStyle(opts.style, isNewsItem, formObj.template_type || "");
    if (resolvedStyle === "cinematic_feed" && root.KPRShortsCanvas && typeof root.KPRShortsCanvas.exportVideo === "function") {
      return root.KPRShortsCanvas.exportVideo(Object.assign({}, opts, {
        safeProfile: "reels",
        theme: opts.theme || (isNewsItem ? "breaking_crimson" : "gold_prestige"),
        cameraMode: opts.cameraMode || "gimbal_orbit",
        sfxPreset: opts.sfxPreset !== undefined ? opts.sfxPreset : "soft"
      }));
    }
    const wcAvailable = Boolean(!opts.forceMediaRecorder && root.KPRMp4Exporter && root.KPRMp4Exporter.isSupported());
    if (typeof MediaRecorder === "undefined" && !wcAvailable) {
      throw new Error("Tarayıcınız video kaydını (MediaRecorder/WebCodecs) desteklemiyor. Chrome veya Edge ile deneyin.");
    }
    const dur = Math.max(8, Math.min(18, Number(opts.durationSec) || 12));
    const fps = 30;
    const ownsAudioCtx = !opts.audioCtx;
    let sharedAudioCtx = opts.audioCtx || null;

    const [bgImg, logoImg] = await Promise.all([
      loadCorsImage(opts.bgUrl || ""),
      loadCorsImage(opts.logoUrl || "")
    ]);

    const phrases = Array.isArray(opts.wordTimings) && opts.wordTimings.length
      ? (function() {
          const out = [];
          let buf = [];
          let clen = 0;
          opts.wordTimings.forEach((w) => {
            const wt = String(w.text || "").trim();
            if (!wt) return;
            if (buf.length && (buf.length >= 4 || clen + wt.length > 28)) {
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
        })()
      : buildWordPhrases(opts.voiceScript || "", dur);

    const renderState = {
      form: opts.form || {},
      durationSec: dur,
      style: opts.style || "auto",
      showSubtitles: Boolean(opts.showSubtitles !== false),
      showSafeZone: false,
      phrases,
      bgImg,
      logoImg
    };

    const AC = root.AudioContext || root.webkitAudioContext;
    let voiceDecoded = null;
    let musicDecoded = null;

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
      let dest = null;
      let carrierOsc = null;
      let carrierGain = null;
      let musicSrc = null;
      let voiceSrc = null;
      let musicGain = null;
      let voiceGain = null;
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

        if (attemptCtx) {
          try {
            dest = attemptCtx.createMediaStreamDestination();
            // Sessiz taşıyıcı osilatör: sessiz modda bile muxer'a geçerli ses akışı sağlar
            carrierOsc = attemptCtx.createOscillator();
            carrierOsc.frequency.value = 440;
            carrierGain = attemptCtx.createGain();
            carrierGain.gain.value = 0.00001;
            carrierOsc.connect(carrierGain);
            carrierGain.connect(dest);

            if (voiceDecoded) {
              voiceGain = attemptCtx.createGain();
              voiceGain.gain.value = 1.0;
              voiceSrc = attemptCtx.createBufferSource();
              voiceSrc.buffer = voiceDecoded;
              voiceSrc.connect(voiceGain);
              voiceGain.connect(dest);
            }
            if (musicDecoded) {
              musicGain = attemptCtx.createGain();
              musicGain.gain.value = 0.001;
              musicSrc = attemptCtx.createBufferSource();
              musicSrc.buffer = musicDecoded;
              musicSrc.loop = true;
              musicSrc.connect(musicGain);
              musicGain.connect(dest);
            }
            combinedStream = new MediaStream([
              ...vTracks,
              ...dest.stream.getAudioTracks()
            ]);
          } catch (audioErr) {
            console.debug("Reels export ses kanalı atlandı:", audioErr);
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

        drawFrame(ctx, renderState, 0);
        if (vTrack && typeof vTrack.requestFrame === "function") {
          try { vTrack.requestFrame(); } catch (_) {}
        }
        recorder.start(250);

        if (attemptCtx) {
          try {
            if (attemptCtx.state === "suspended") await attemptCtx.resume();
            const t0 = attemptCtx.currentTime + 0.02;
            if (carrierOsc) carrierOsc.start(t0);
            if (musicSrc && musicGain) {
              const baseVol = Math.max(0.06, Math.min(0.55, Number(opts.musicVolume) || 0.2));
              const duckVol = Math.max(0.03, baseVol * 0.34);
              const voiceDur = voiceDecoded ? (voiceDecoded.duration || 0) : 0;
              musicGain.gain.setValueAtTime(0.001, t0);
              musicGain.gain.linearRampToValueAtTime(baseVol, t0 + 0.38);
              if (voiceDur > 0.2) {
                musicGain.gain.linearRampToValueAtTime(duckVol, t0 + 0.45);
                const duckEnd = Math.min(dur - 0.8, 0.5 + voiceDur);
                musicGain.gain.setValueAtTime(duckVol, t0 + Math.max(0.5, duckEnd));
                musicGain.gain.linearRampToValueAtTime(baseVol, t0 + Math.min(dur - 0.2, duckEnd + 0.45));
              }
              musicGain.gain.setValueAtTime(baseVol, t0 + Math.max(1.2, dur - 1.2));
              musicGain.gain.linearRampToValueAtTime(0.001, t0 + dur);
              musicSrc.start(t0);
            }
            if (voiceSrc) voiceSrc.start(t0 + 0.45);
          } catch (_) {}
        }

        const totalFrames = Math.round(dur * fps);
        const startTs = performance.now();
        let cancelled = false;

        await new Promise((resolve) => {
          let frameIdx = 1;
          const tick = () => {
            if (opts.signal && opts.signal.aborted) {
              cancelled = true;
              resolve();
              return;
            }
            const elapsed = Math.min(dur, (performance.now() - startTs) / 1000);
            drawFrame(ctx, renderState, elapsed);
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

        await new Promise((r) => setTimeout(r, 120));
        try { if (recorder.state === "recording") recorder.requestData(); } catch (_) {}
        try { if (recorder.state !== "inactive") recorder.stop(); } catch (_) {}

        // KRİTİK: Önce recorder.onstop ile blob tamamlansın, sonra ses/canvas kapatılsın!
        const { blob, actualMime } = await stopPromise;
        const actualExt = _extFromMime(actualMime, fmt.ext);

        try { if (carrierOsc) carrierOsc.stop(); } catch (_) {}
        try { if (musicSrc) musicSrc.stop(); } catch (_) {}
        try { if (voiceSrc) voiceSrc.stop(); } catch (_) {}
        try { if (combinedStream) combinedStream.getTracks().forEach((t) => t.stop()); } catch (_) {}
        try { if (videoStream) videoStream.getTracks().forEach((t) => t.stop()); } catch (_) {}

        if (cancelled) {
          return { cancelled: true, blob: null, actualMime, actualExt, probe: null };
        }
        const probe = await probeVideoBlob(blob, dur);
        return { cancelled: false, blob, actualMime, actualExt, probe };
      } finally {
        try { if (carrierOsc) carrierOsc.stop(); } catch (_) {}
        try { if (musicSrc) musicSrc.stop(); } catch (_) {}
        try { if (voiceSrc) voiceSrc.stop(); } catch (_) {}
        try { if (combinedStream) combinedStream.getTracks().forEach((t) => t.stop()); } catch (_) {}
        try { if (videoStream) videoStream.getTracks().forEach((t) => t.stop()); } catch (_) {}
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
            bitrate: 4500000,
            drawFrame: (ctx, t) => drawFrame(ctx, renderState, t),
            voiceAudioUrl: opts.voiceAudioUrl,
            musicUrl: opts.musicUrl,
            musicVolume: Math.max(0.06, Math.min(0.55, Number(opts.musicVolume) || 0.2)),
            voiceDelaySec: 0.45,
            voiceGain: 1.0,
            onScheduleSfx: null,
            signal: opts.signal,
            onProgress: opts.onProgress
          });
          if (wcRes.cancelled) return { cancelled: true, ext: "mp4", sizeBytes: 0 };
          const wcProbe = await probeVideoBlob(wcRes.blob, dur);
          if (wcRes.blob && wcRes.blob.size >= 40000 && wcProbe.ok) {
            if (typeof opts.onProgress === "function") opts.onProgress(100, dur, dur, "done");
            const safeSlug = String(opts.slug || "kpr-ilan").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 36) || "kpr-ilan";
            const filename = `kpr-reels-${safeSlug}-${resolveStyle(opts.style, (opts.form || {}).template_type === "son_dakika_bulten", (opts.form || {}).template_type || "")}.mp4`;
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
      if (attempt.cancelled) {
        return { cancelled: true, ext: attempt.actualExt, sizeBytes: 0 };
      }
      const needFallback = !attempt.blob || attempt.blob.size < 40000 || !attempt.probe || !attempt.probe.ok;
      if (needFallback) {
        console.debug("Reels primary codec doğrulamadan geçemedi, WebM yedeği deneniyor...", attempt.probe, attempt.blob && attempt.blob.size);
        const fb = await _recordOnce(true);
        if (fb.cancelled) {
          return { cancelled: true, ext: fb.actualExt, sizeBytes: 0 };
        }
        if (fb.blob && fb.blob.size > (attempt.blob ? attempt.blob.size : 0)) {
          attempt = fb;
        }
      }

      if (!attempt.blob || attempt.blob.size < 40000) {
        throw new Error("Oluşturulan video dosyası beklenenden küçük/bozuk çıktı. Chrome veya Edge masaüstünde yeniden deneyin.");
      }
      if (attempt.probe && attempt.probe.reason === "metadata" && (attempt.probe.width === 0 || attempt.probe.height === 0)) {
        throw new Error("Tarayıcı bu video kodlamasında görüntü katmanı oluşturamadı. Lütfen Chrome/Edge güncel sürümüyle tekrar deneyin.");
      }
      if (attempt.probe && attempt.probe.reason === "truncated_duration") {
        throw new Error("Tarayıcı video kaydını beklenenden kısa kesti. Chrome/Edge güncel sürümüyle tekrar deneyin.");
      }

      const safeSlug = String(opts.slug || "kpr-ilan").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 36) || "kpr-ilan";
      const effStyle = resolveStyle(opts.style, (opts.form || {}).template_type === "son_dakika_bulten", (opts.form || {}).template_type || "");
      const filename = `kpr-reels-${safeSlug}-${effStyle}.${attempt.actualExt}`;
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
      if (sharedAudioCtx && (ownsAudioCtx || opts.closeAudioCtx !== false)) {
        try {
          if (sharedAudioCtx.state !== "closed") await sharedAudioCtx.close();
        } catch (_) {}
      }
    }
  }

  root.KPRReelsCanvas = {
    STYLES,
    resolveStyle,
    buildWordPhrases,
    loadCorsImage,
    drawFrame,
    exportVideo,
    pickBestRecorderMime,
    probeVideoBlob
  };
})(window);
