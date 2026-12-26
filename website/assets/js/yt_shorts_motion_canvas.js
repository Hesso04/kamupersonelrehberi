/* ==========================================================================
   KAMU PERSONEL REHBERİ — YOUTUBE SHORTS SOFT-PREMIUM MOTION STUDIO (v1.1)
   1080×1920 (9:16) Gerçek Shorts Güvenli Alanı [52..908, 190..1465]
   4 Soft-Premium Tema • 4 Bilgilendirici Sahne • Prosedürel Web Audio SFX
   + Standart FastStart H.264/AAC MP4 Export (WebCodecs + MediaRecorder yedek)
   ========================================================================== */
(function (root) {
  "use strict";

  const W = 1080;
  const H = 1920;

  // YouTube Shorts gerçek arayüz güvenli alanı (sağdaki aksiyon ikonları + alt abone/başlık alanı temiz)
  const SAFE_X = 52;
  const SAFE_W = 856; // 52..908 (sağda 172px boşluk)
  const SAFE_TOP = 190;
  const SAFE_BOTTOM = 1465; // altta 455px boşluk
  const SAFE_CX = SAFE_X + SAFE_W / 2; // 480

  const THEMES = {
    soft_pearl: {
      key: "soft_pearl",
      label: "🤍 İnci Beyazı & Safir (Soft Light)",
      isLight: true,
      bg: ["#FAFBFD", "#EDF2F8", "#E3ECF6"],
      orbs: [
        "rgba(147, 197, 253, 0.34)",
        "rgba(110, 231, 183, 0.28)",
        "rgba(253, 230, 138, 0.30)",
        "rgba(196, 181, 253, 0.22)"
      ],
      card: "rgba(255, 255, 255, 0.93)",
      cardActive: "rgba(255, 255, 255, 0.99)",
      cardBorder: "rgba(15, 23, 42, 0.08)",
      shadow: "rgba(15, 23, 42, 0.10)",
      ink: "#0F172A",
      inkSoft: "#475569",
      inkMuted: "#64748B",
      accent: "#1D4ED8",
      accentSoft: "rgba(29, 78, 216, 0.10)",
      accentText: "#FFFFFF",
      secondary: "#059669",
      secondarySoft: "rgba(5, 150, 105, 0.12)",
      pillBg: "rgba(255, 255, 255, 0.86)",
      subBg: "rgba(15, 23, 42, 0.88)",
      subInk: "#F8FAFC",
      subChipBg: "rgba(59, 130, 246, 0.36)",
      subChipInk: "#FFFFFF",
      progressTrack: "rgba(15, 23, 42, 0.12)",
      gridLine: "rgba(15, 23, 42, 0.025)",
      ctaGrad: ["#1D4ED8", "#2563EB"]
    },
    aurora_mist: {
      key: "aurora_mist",
      label: "🌌 Kuzey Işıkları Soft Cam",
      isLight: false,
      bg: ["#0E1525", "#141F36", "#0B1322"],
      orbs: [
        "rgba(45, 212, 191, 0.24)",
        "rgba(129, 140, 248, 0.24)",
        "rgba(251, 191, 36, 0.16)",
        "rgba(56, 189, 248, 0.18)"
      ],
      card: "rgba(255, 255, 255, 0.09)",
      cardActive: "rgba(255, 255, 255, 0.15)",
      cardBorder: "rgba(255, 255, 255, 0.18)",
      shadow: "rgba(2, 6, 23, 0.42)",
      ink: "#F8FAFC",
      inkSoft: "rgba(226, 232, 240, 0.88)",
      inkMuted: "rgba(148, 163, 184, 0.90)",
      accent: "#2DD4BF",
      accentSoft: "rgba(45, 212, 191, 0.18)",
      accentText: "#042F2E",
      secondary: "#818CF8",
      secondarySoft: "rgba(129, 140, 248, 0.20)",
      pillBg: "rgba(255, 255, 255, 0.12)",
      subBg: "rgba(15, 23, 42, 0.86)",
      subInk: "#F8FAFC",
      subChipBg: "rgba(45, 212, 191, 0.30)",
      subChipInk: "#FFFFFF",
      progressTrack: "rgba(255, 255, 255, 0.18)",
      gridLine: "rgba(255, 255, 255, 0.028)",
      ctaGrad: ["#2DD4BF", "#38BDF8"]
    },
    emerald_civic: {
      key: "emerald_civic",
      label: "🌿 Zümrüt & Şampanya (Kurumsal)",
      isLight: false,
      bg: ["#0A2925", "#114039", "#071E1B"],
      orbs: [
        "rgba(52, 211, 153, 0.22)",
        "rgba(230, 199, 139, 0.22)",
        "rgba(16, 185, 129, 0.16)",
        "rgba(250, 248, 242, 0.09)"
      ],
      card: "rgba(255, 255, 255, 0.09)",
      cardActive: "rgba(255, 255, 255, 0.14)",
      cardBorder: "rgba(230, 199, 139, 0.26)",
      shadow: "rgba(2, 18, 15, 0.44)",
      ink: "#FAF8F2",
      inkSoft: "rgba(236, 253, 245, 0.86)",
      inkMuted: "rgba(167, 243, 208, 0.72)",
      accent: "#E6C78B",
      accentSoft: "rgba(230, 199, 139, 0.18)",
      accentText: "#0A2925",
      secondary: "#34D399",
      secondarySoft: "rgba(52, 211, 153, 0.18)",
      pillBg: "rgba(255, 255, 255, 0.11)",
      subBg: "rgba(4, 20, 18, 0.90)",
      subInk: "#FAF8F2",
      subChipBg: "rgba(230, 199, 139, 0.28)",
      subChipInk: "#FAF8F2",
      progressTrack: "rgba(250, 248, 242, 0.18)",
      gridLine: "rgba(230, 199, 139, 0.032)",
      ctaGrad: ["#E6C78B", "#D4AE6A"]
    },
    warm_sand: {
      key: "warm_sand",
      label: "🌅 Sıcak Kum & Bordo (Haber Bülteni)",
      isLight: true,
      bg: ["#FAF7F2", "#F3EDE2", "#EFE8DC"],
      orbs: [
        "rgba(252, 165, 165, 0.28)",
        "rgba(253, 186, 116, 0.26)",
        "rgba(214, 211, 209, 0.34)",
        "rgba(248, 113, 113, 0.14)"
      ],
      card: "rgba(255, 253, 249, 0.94)",
      cardActive: "rgba(255, 255, 255, 0.99)",
      cardBorder: "rgba(28, 25, 23, 0.09)",
      shadow: "rgba(28, 25, 23, 0.09)",
      ink: "#1C1917",
      inkSoft: "#57534E",
      inkMuted: "#78716C",
      accent: "#B91C1C",
      accentSoft: "rgba(185, 28, 28, 0.10)",
      accentText: "#FFFFFF",
      secondary: "#D97706",
      secondarySoft: "rgba(217, 119, 6, 0.12)",
      pillBg: "rgba(255, 253, 249, 0.90)",
      subBg: "rgba(28, 25, 23, 0.90)",
      subInk: "#FAF7F2",
      subChipBg: "rgba(185, 28, 28, 0.45)",
      subChipInk: "#FFFFFF",
      progressTrack: "rgba(28, 25, 23, 0.12)",
      gridLine: "rgba(28, 25, 23, 0.025)",
      ctaGrad: ["#B91C1C", "#DC2626"]
    }
  };

  function resolveTheme(style, isNews) {
    const s = String(style || "auto").trim().toLowerCase();
    if (THEMES[s]) return s;
    return isNews ? "warm_sand" : "soft_pearl";
  }

  const clamp01 = (v) => Math.max(0, Math.min(1, v));
  const prog = (t, t0, t1) => clamp01((t - t0) / Math.max(0.001, t1 - t0));
  const easeOutQuint = (x) => 1 - Math.pow(1 - clamp01(x), 5);
  const easeInOutSine = (x) => -(Math.cos(Math.PI * clamp01(x)) - 1) / 2;
  const softSpring = (x) => {
    const t = clamp01(x);
    const c1 = 1.15;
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
          cur = words.slice(i).join(" ");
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
    const speechDur = Math.max(3.5, Math.min(durationSec * 0.78, words.length * 0.44));
    const weights = words.map((w) => Math.max(2, w.replace(/[^\wçğıöşüÇĞİÖŞÜ]/g, "").length) + (/[.!?]$/.test(w) ? 2.4 : 0));
    const totalW = weights.reduce((a, b) => a + b, 0) || 1;
    let cur = 0.40;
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
    const cards = rows.filter((r) => r && (r.label || r.value)).slice(0, 4).map((r) => ({
      label: String(r.label || "Bilgi").slice(0, 30),
      value: String(r.value || "Resmî Kılavuzda").slice(0, 46)
    }));
    if (cards.length) return cards;
    return [
      { label: "Durum", value: isNews ? "Resmî Duyuru Yayımlandı" : "Başvurular Aktif" },
      { label: "Kurum", value: String(form.institution_chip || form.headline || "Resmî Portal").slice(0, 38) },
      { label: "Kaynak", value: "Doğrulanmış Kamu Kılavuzu" }
    ];
  }

  function buildChecklist(form, isNews) {
    const rows = Array.isArray(form.rows) ? form.rows : [];
    const findVal = (rx, fallback) => {
      const hit = rows.find((r) => r && rx.test(String(r.label || "")));
      const v = hit ? String(hit.value || "").trim() : "";
      return v ? v.slice(0, 44) : fallback;
    };
    if (isNews) {
      return [
        {
          title: "Kurum & Kapsam",
          detail: String(form.institution_chip || form.headline || "İlgili kamu kurumu duyurusu").slice(0, 46)
        },
        {
          title: "Yayın & Kaynak Teyidi",
          detail: findVal(/tarih|doğrulama|kaynak/i, "Resmî duyuru kaynağından doğrulandı")
        },
        {
          title: "Resmî Metni İnceleyin",
          detail: "Açıklamadaki bağlantıdan tam detaya ulaşın"
        }
      ];
    }
    const eduVal = findVal(/öğrenim|mezuniyet/i, "İlgili öğrenim şartını kontrol edin");
    const kpssVal = findVal(/kpss/i, "Kılavuzdaki puan/tür şartına bakın");
    const dlVal = findVal(/son başvuru|tarih/i, "Başvuru takvimi kılavuzda belirtildi");
    return [
      {
        title: "Şartları Kontrol Edin",
        detail: `${kpssVal} • ${eduVal}`.slice(0, 50)
      },
      {
        title: "e-Devlet Belgelerini Hazırlayın",
        detail: "Mezuniyet, kimlik ve adli sicil çıktısı"
      },
      {
        title: "Son Tarihi Kaçırmayın",
        detail: dlVal
      }
    ];
  }

  // Soft arkaplan gradient önbelleği (kare başına maliyeti <1ms tutar)
  const _bgCache = new Map();
  function _getCachedBackdrop(themeKey) {
    if (_bgCache.has(themeKey)) return _bgCache.get(themeKey);
    const th = THEMES[themeKey] || THEMES.soft_pearl;
    const off = document.createElement("canvas");
    off.width = W;
    off.height = H;
    const gctx = off.getContext("2d");
    const grad = gctx.createLinearGradient(0, 0, W, H);
    grad.addColorStop(0, th.bg[0]);
    grad.addColorStop(0.52, th.bg[1]);
    grad.addColorStop(1, th.bg[2]);
    gctx.fillStyle = grad;
    gctx.fillRect(0, 0, W, H);

    // Çok hafif editoryal nokta/ızgara dokusu
    gctx.strokeStyle = th.gridLine;
    gctx.lineWidth = 1;
    for (let x = 72; x < W; x += 96) {
      gctx.beginPath();
      gctx.moveTo(x, 0);
      gctx.lineTo(x, H);
      gctx.stroke();
    }
    for (let y = 72; y < H; y += 96) {
      gctx.beginPath();
      gctx.moveTo(0, y);
      gctx.lineTo(W, y);
      gctx.stroke();
    }
    _bgCache.set(themeKey, off);
    return off;
  }

  function _drawSoftCard(ctx, x, y, w, h, r, fill, border, shadowCol, shadowBlur = 32, shadowOffsetY = 14) {
    ctx.save();
    ctx.shadowColor = shadowCol;
    ctx.shadowBlur = shadowBlur;
    ctx.shadowOffsetX = 0;
    ctx.shadowOffsetY = shadowOffsetY;
    roundRectPath(ctx, x, y, w, h, r);
    ctx.fillStyle = fill;
    ctx.fill();
    ctx.restore();

    if (border) {
      ctx.save();
      roundRectPath(ctx, x, y, w, h, r);
      ctx.strokeStyle = border;
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.restore();
    }
  }

  function _drawLogoBadge(ctx, cx, cy, r, logoImg, th, borderW = 5) {
    ctx.save();
    ctx.shadowColor = th.shadow;
    ctx.shadowBlur = 22;
    ctx.shadowOffsetY = 8;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.fillStyle = "#FFFFFF";
    ctx.fill();
    ctx.restore();

    ctx.save();
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.lineWidth = borderW;
    ctx.strokeStyle = th.accent;
    ctx.stroke();
    if (logoImg && logoImg.naturalWidth > 0) {
      ctx.beginPath();
      ctx.arc(cx, cy, Math.max(4, r - borderW - 1), 0, Math.PI * 2);
      ctx.clip();
      const sc = Math.min(((r - 4) * 1.52) / logoImg.naturalWidth, ((r - 4) * 1.52) / logoImg.naturalHeight);
      const lw = logoImg.naturalWidth * sc;
      const lh = logoImg.naturalHeight * sc;
      ctx.drawImage(logoImg, cx - lw / 2, cy - lh / 2, lw, lh);
    } else {
      ctx.fillStyle = th.accent;
      ctx.font = `900 ${Math.round(r * 0.62)}px 'Barlow Condensed','Plus Jakarta Sans',sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("KPR", cx, cy + 2);
    }
    ctx.restore();
  }

  function _drawRoundedPhoto(ctx, img, x, y, w, h, r, scale, shiftY, th) {
    ctx.save();
    ctx.shadowColor = th.shadow;
    ctx.shadowBlur = 38;
    ctx.shadowOffsetY = 16;
    roundRectPath(ctx, x, y, w, h, r);
    ctx.fillStyle = th.isLight ? "#DCE6F2" : "#1E293B";
    ctx.fill();
    ctx.restore();

    ctx.save();
    roundRectPath(ctx, x, y, w, h, r);
    ctx.clip();
    if (img && img.naturalWidth > 0) {
      const iw = img.naturalWidth;
      const ih = img.naturalHeight;
      const bs = Math.max(w / iw, h / ih) * scale;
      const dw = iw * bs;
      const dh = ih * bs;
      ctx.drawImage(img, x + (w - dw) / 2, y + (h - dh) / 2 + shiftY, dw, dh);
    } else {
      const pg = ctx.createLinearGradient(x, y, x + w, y + h);
      pg.addColorStop(0, th.accent);
      pg.addColorStop(1, th.secondary);
      ctx.fillStyle = pg;
      ctx.fillRect(x, y, w, h);
    }
    const overlay = ctx.createLinearGradient(0, y, 0, y + h);
    overlay.addColorStop(0, "rgba(15, 23, 42, 0.08)");
    overlay.addColorStop(0.55, "rgba(15, 23, 42, 0.14)");
    overlay.addColorStop(1, "rgba(15, 23, 42, 0.62)");
    ctx.fillStyle = overlay;
    ctx.fillRect(x, y, w, h);
    ctx.restore();

    ctx.save();
    roundRectPath(ctx, x, y, w, h, r);
    ctx.strokeStyle = th.isLight ? "rgba(255,255,255,0.85)" : "rgba(255,255,255,0.20)";
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.restore();
  }

  function _drawYouTubeUiGuide(ctx) {
    ctx.save();
    // Sağ aksiyon sütunu (Like, Dislike, Yorum, Paylaş, Remix)
    ctx.fillStyle = "rgba(239, 68, 68, 0.13)";
    ctx.fillRect(SAFE_X + SAFE_W + 6, 720, W - (SAFE_X + SAFE_W + 6), 760);
    // Alt kanal/abone/başlık alanı
    ctx.fillStyle = "rgba(239, 68, 68, 0.13)";
    ctx.fillRect(0, SAFE_BOTTOM + 6, W, H - (SAFE_BOTTOM + 6));
    // Üst arama/menü alanı
    ctx.fillStyle = "rgba(239, 68, 68, 0.09)";
    ctx.fillRect(0, 0, W, SAFE_TOP - 8);

    // Sağ ikon yer tutucuları
    const iconLabels = ["👍", "👎", "💬", "↗", "⋯"];
    iconLabels.forEach((emo, i) => {
      const cy = 910 + i * 116;
      const cx = W - 82;
      ctx.beginPath();
      ctx.arc(cx, cy, 34, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(15, 23, 42, 0.55)";
      ctx.fill();
      ctx.strokeStyle = "rgba(255,255,255,0.35)";
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.font = "28px sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillStyle = "#FFFFFF";
      ctx.fillText(emo, cx, cy + 1);
    });

    // Alt @handle + Abone Ol önizlemesi
    ctx.fillStyle = "rgba(15, 23, 42, 0.72)";
    roundRectPath(ctx, 48, SAFE_BOTTOM + 36, 740, 128, 22);
    ctx.fill();
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "700 24px 'Plus Jakarta Sans',sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText("@KamuPersonelRehberi", 76, SAFE_BOTTOM + 78);
    roundRectPath(ctx, 378, SAFE_BOTTOM + 58, 134, 40, 20);
    ctx.fillStyle = "#FFFFFF";
    ctx.fill();
    ctx.fillStyle = "#0F172A";
    ctx.font = "800 18px 'Plus Jakarta Sans',sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("Abone Ol", 445, SAFE_BOTTOM + 78);
    ctx.fillStyle = "rgba(255,255,255,0.78)";
    ctx.font = "600 21px 'Plus Jakarta Sans',sans-serif";
    ctx.textAlign = "left";
    ctx.fillText("Video başlığı & ses etiketi bu alanda görünür", 76, SAFE_BOTTOM + 128);

    // Kesikli güvenli alan sınırı
    ctx.strokeStyle = "rgba(239, 68, 68, 0.85)";
    ctx.lineWidth = 3;
    ctx.setLineDash([14, 10]);
    ctx.strokeRect(SAFE_X, SAFE_TOP, SAFE_W, SAFE_BOTTOM - SAFE_TOP);
    ctx.setLineDash([]);

    roundRectPath(ctx, SAFE_X, SAFE_TOP - 44, 520, 34, 10);
    ctx.fillStyle = "rgba(220, 38, 38, 0.90)";
    ctx.fill();
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "700 18px 'Plus Jakarta Sans',sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText("YT SHORTS GÜVENLİ ALAN (Dışa aktarmada gizlenir)", SAFE_X + 14, SAFE_TOP - 27);
    ctx.restore();
  }

  function drawFrame(ctx, state, tSec) {
    const dur = Math.max(10, Math.min(35, Number(state.durationSec) || 20));
    const t = Math.max(0, Math.min(dur, Number(tSec) || 0));
    const pAll = clamp01(t / dur);
    const form = state.form || {};
    const isNews = (form.template_type || "") === "son_dakika_bulten";
    const themeKey = resolveTheme(state.theme || state.style, isNews);
    const th = THEMES[themeKey] || THEMES.soft_pearl;

    // 4 Bilgilendirici Sahne Zaman Çizelgesi
    const s1End = dur * 0.23;
    const s2End = dur * 0.58;
    const s3End = dur * 0.82;

    // 1. Önbellekli soft arka plan + yumuşak hareketli pastel ışık küreleri
    ctx.drawImage(_getCachedBackdrop(themeKey), 0, 0);

    const orbSpecs = [
      { bx: 200, by: 360, r: 340, sx: 46, sy: 38, sp: 0.36 },
      { bx: 840, by: 620, r: 380, sx: 40, sy: 52, sp: 0.28 },
      { bx: 260, by: 1200, r: 350, sx: 50, sy: 32, sp: 0.32 },
      { bx: 780, by: 1520, r: 320, sx: 38, sy: 44, sp: 0.25 }
    ];
    orbSpecs.forEach((o, idx) => {
      const ox = o.bx + Math.sin(t * o.sp + idx * 1.6) * o.sx;
      const oy = o.by + Math.cos(t * o.sp * 0.85 + idx * 1.1) * o.sy;
      const og = ctx.createRadialGradient(ox, oy, 20, ox, oy, o.r);
      og.addColorStop(0, th.orbs[idx % th.orbs.length]);
      og.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = og;
      ctx.beginPath();
      ctx.arc(ox, oy, o.r, 0, Math.PI * 2);
      ctx.fill();
    });

    // Yumuşak sahne geçiş ışık perdesi (flash değil, kadife aura geçişi)
    [s1End, s2End, s3End].forEach((ts) => {
      const wp = prog(t, ts - 0.24, ts + 0.24);
      if (wp > 0 && wp < 1) {
        ctx.save();
        ctx.globalAlpha = Math.sin(wp * Math.PI) * 0.22;
        const gx = SAFE_X - 240 + (SAFE_W + 480) * easeInOutSine(wp);
        const wg = ctx.createLinearGradient(gx - 180, 0, gx + 180, 0);
        wg.addColorStop(0, "rgba(255,255,255,0)");
        wg.addColorStop(0.5, th.isLight ? "#FFFFFF" : th.accent);
        wg.addColorStop(1, "rgba(255,255,255,0)");
        ctx.fillStyle = wg;
        ctx.fillRect(0, 0, W, H);
        ctx.restore();
      }
    });

    // 2. Üst Güvenli Alan: 4 Segment İlerleme Çubuğu + Marka Hapı + Süre Rozeti
    const segGap = 10;
    const segW = (SAFE_W - segGap * 3) / 4;
    const segProgs = [
      prog(t, 0, s1End),
      prog(t, s1End, s2End),
      prog(t, s2End, s3End),
      prog(t, s3End, dur)
    ];
    segProgs.forEach((sp, i) => {
      const sx = SAFE_X + i * (segW + segGap);
      roundRectPath(ctx, sx, SAFE_TOP + 6, segW, 7, 4);
      ctx.fillStyle = th.progressTrack;
      ctx.fill();
      if (sp > 0) {
        roundRectPath(ctx, sx, SAFE_TOP + 6, Math.max(7, segW * sp), 7, 4);
        ctx.fillStyle = th.accent;
        ctx.fill();
      }
    });

    // Marka pill
    _drawSoftCard(ctx, SAFE_X, SAFE_TOP + 28, 388, 50, 25, th.pillBg, th.cardBorder, th.shadow, 14, 6);
    ctx.save();
    ctx.beginPath();
    ctx.arc(SAFE_X + 26, SAFE_TOP + 53, 7, 0, Math.PI * 2);
    ctx.fillStyle = th.accent;
    ctx.globalAlpha = 0.65 + 0.35 * Math.sin(t * 4.5);
    ctx.fill();
    ctx.globalAlpha = 1;
    ctx.fillStyle = th.ink;
    ctx.font = "800 20px 'Plus Jakarta Sans','Inter',sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText("KAMU PERSONEL REHBERİ", SAFE_X + 44, SAFE_TOP + 53);
    ctx.restore();

    // Süre özeti pill
    _drawSoftCard(ctx, SAFE_X + SAFE_W - 186, SAFE_TOP + 28, 186, 50, 25, th.accentSoft, th.cardBorder, "rgba(0,0,0,0)", 0, 0);
    ctx.save();
    ctx.fillStyle = th.accent;
    ctx.font = "800 20px 'Plus Jakarta Sans','Inter',sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(`⏱ ${Math.round(dur)} SN ÖZET`, SAFE_X + SAFE_W - 93, SAFE_TOP + 53);
    ctx.restore();

    const instChip = String(form.institution_chip || form.headline || "Kamu Kurumu").slice(0, 32);
    const headlineTxt = String(form.headline || instChip).toUpperCase();
    const subTxt = String(form.subheadline || (isNews ? "RESMÎ BÜLTEN ÖZETİ" : "RESMÎ PERSONEL ALIMI"));
    const badgeTop = String(form.top_badge || (isNews ? "SON DAKİKA" : "YENİ İLAN")).toUpperCase().slice(0, 20);
    const metaList = (Array.isArray(form.meta_items) && form.meta_items.length)
      ? form.meta_items.slice(0, 3)
      : [String(form.top_right_tag || (isNews ? "RESMÎ DUYURU" : "BAŞVURU REHBERİ")).slice(0, 22)];
    const cards = extractCards(form, isNews);
    const checks = buildChecklist(form, isNews);
    const ctaSite = isNews ? "kamupersonelrehberiniz.me/haberler" : "kamupersonelrehberiniz.me";

    // =========================================================================
    // SAHNE 1 (0 -> s1End): ANINDA KANCA (Frame 0 net & dolu, kararma yok!)
    // =========================================================================
    const s1Exit = easeOutQuint(prog(t, s1End - 0.36, s1End));
    const s1Op = 1 - s1Exit;
    if (s1Op > 0.01) {
      ctx.save();
      ctx.globalAlpha = s1Op;
      const s1LiftY = -28 * s1Exit;
      ctx.translate(0, s1LiftY);

      // Rounded Hero Photo Card
      const photoY = SAFE_TOP + 98;
      const photoH = 382;
      _drawRoundedPhoto(ctx, state.bgImg, SAFE_X, photoY, SAFE_W, photoH, 30, 1.03 + 0.07 * prog(t, 0, s1End), -12 * prog(t, 0, s1End), th);

      // Hero fotoğraf üst sol rozet (t=0'da görünür!)
      ctx.save();
      roundRectPath(ctx, SAFE_X + 26, photoY + 26, 268, 48, 24);
      ctx.fillStyle = th.accent;
      ctx.fill();
      ctx.fillStyle = th.accentText;
      ctx.font = "800 22px 'Plus Jakarta Sans','Inter',sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(badgeTop, SAFE_X + 160, photoY + 50);
      ctx.restore();

      // Fotoğraf alt sağ kurum etiketi
      ctx.save();
      ctx.fillStyle = "rgba(255,255,255,0.92)";
      ctx.font = "700 22px 'Plus Jakarta Sans','Inter',sans-serif";
      ctx.textAlign = "right";
      ctx.textBaseline = "bottom";
      ctx.fillText(instChip.slice(0, 26), SAFE_X + SAFE_W - 28, photoY + photoH - 22);
      ctx.restore();

      // Köşeden taşan yumuşak logo madalyonu
      const logoP = 0.85 + 0.15 * softSpring(prog(t, 0.0, 0.55));
      ctx.save();
      ctx.translate(SAFE_X + 94, photoY + photoH - 8);
      ctx.scale(logoP, logoP);
      _drawLogoBadge(ctx, 0, 0, 62, state.logoImg, th, 6);
      ctx.restore();

      // Başlık kartı / tipografi (t=0'da okunaklı, ince yukarı kayma)
      const headY = photoY + photoH + 74;
      const hIn = easeOutQuint(prog(t, 0, 0.48));
      ctx.save();
      ctx.translate(0, 14 * (1 - hIn));
      ctx.fillStyle = th.ink;
      ctx.font = "900 58px 'Barlow Condensed','Montserrat',sans-serif";
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      const hLines = wrapLines(ctx, headlineTxt, SAFE_W - 12, 2);
      let cy = headY;
      hLines.forEach((ln) => {
        ctx.fillText(ln, SAFE_X + 6, cy);
        cy += 64;
      });
      ctx.restore();

      const subIn = easeOutQuint(prog(t, 0.08, 0.62));
      ctx.save();
      ctx.globalAlpha = s1Op * (0.65 + 0.35 * subIn);
      ctx.fillStyle = th.accent;
      ctx.font = "800 34px 'Plus Jakarta Sans','Inter',sans-serif";
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      const sLines = wrapLines(ctx, subTxt, SAFE_W - 12, 2);
      sLines.forEach((ln) => {
        ctx.fillText(ln, SAFE_X + 6, cy + 8);
        cy += 44;
      });
      ctx.restore();

      // Akışkan aksan çizgisi
      const lineP = easeOutQuint(prog(t, 0.12, 0.95));
      roundRectPath(ctx, SAFE_X + 6, cy + 28, Math.max(48, 220 * lineP), 8, 4);
      ctx.fillStyle = th.secondary;
      ctx.fill();

      // 3 Meta Bilgi Hapı
      const pillY = cy + 62;
      const gap = 14;
      const pw = (SAFE_W - gap * (metaList.length - 1)) / metaList.length;
      metaList.forEach((m, i) => {
        const mp = softSpring(prog(t, 0.18 + i * 0.12, 0.68 + i * 0.12));
        const px = SAFE_X + i * (pw + gap);
        ctx.save();
        ctx.globalAlpha = s1Op * (0.4 + 0.6 * clamp01(mp));
        ctx.translate(0, 18 * (1 - clamp01(mp)));
        _drawSoftCard(ctx, px, pillY, pw, 74, 18, th.card, th.cardBorder, th.shadow, 18, 8);
        ctx.fillStyle = th.ink;
        ctx.font = "700 22px 'Plus Jakarta Sans','Inter',sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        const mt = wrapLines(ctx, String(m || "").trim(), pw - 22, 1)[0] || String(m || "");
        ctx.fillText(mt, px + pw / 2, pillY + 37);
        ctx.restore();
      });

      // Küçük merak kancası bandı (YouTube retention boost)
      const hookTipY = Math.min(1265, pillY + 104);
      const hp = easeOutQuint(prog(t, 0.35, 0.95));
      ctx.save();
      ctx.globalAlpha = s1Op * hp;
      _drawSoftCard(ctx, SAFE_X, hookTipY, SAFE_W, 64, 18, th.secondarySoft, th.cardBorder, "rgba(0,0,0,0)", 0, 0);
      ctx.fillStyle = th.ink;
      ctx.font = "700 23px 'Plus Jakarta Sans','Inter',sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(
        isNews ? "Detaylar & resmî madde özeti birkaç saniyede →" : "Kadro, şartlar & 3 adımlı başvuru özeti →",
        SAFE_CX,
        hookTipY + 32
      );
      ctx.restore();

      ctx.restore();
    }

    // =========================================================================
    // SAHNE 2 (s1End -> s2End): DETAYLI ŞARTLAR & KADRO AKIŞI
    // =========================================================================
    const s2In = easeOutQuint(prog(t, s1End - 0.14, s1End + 0.44));
    const s2Exit = easeOutQuint(prog(t, s2End - 0.36, s2End));
    const s2Op = s2In * (1 - s2Exit);
    if (s2Op > 0.01) {
      ctx.save();
      ctx.globalAlpha = s2Op;
      ctx.translate(0, 22 * (1 - s2In) - 24 * s2Exit);

      // Kompakt üst kurum kartı
      const hy = SAFE_TOP + 108;
      _drawSoftCard(ctx, SAFE_X, hy, SAFE_W, 128, 26, th.card, th.cardBorder, th.shadow, 28, 12);
      _drawLogoBadge(ctx, SAFE_X + 68, hy + 64, 40, state.logoImg, th, 4);

      ctx.fillStyle = th.accent;
      ctx.font = "800 20px 'Plus Jakarta Sans','Inter',sans-serif";
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      ctx.fillText(isNews ? "BÜLTEN ÖZETİ" : "BAŞVURU & KADRO DETAYLARI", SAFE_X + 128, hy + 28);
      ctx.fillStyle = th.ink;
      ctx.font = "900 35px 'Barlow Condensed','Montserrat',sans-serif";
      ctx.fillText(instChip.toUpperCase().slice(0, 28), SAFE_X + 128, hy + 60);

      // Aktif odak göstergesi
      const s2Span = Math.max(1.8, (s2End - s1End) - 0.85);
      const localT = Math.max(0, t - (s1End + 0.45));
      const focusFloat = (localT / s2Span) * cards.length;
      const focusIdx = Math.min(cards.length - 1, Math.floor(focusFloat));
      const cardLocalP = clamp01(focusFloat - focusIdx);

      // Sağ adım sayacı hapı
      roundRectPath(ctx, SAFE_X + SAFE_W - 118, hy + 42, 92, 44, 22);
      ctx.fillStyle = th.accentSoft;
      ctx.fill();
      ctx.fillStyle = th.accent;
      ctx.font = "800 22px 'Plus Jakarta Sans','Inter',sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(`${Math.max(1, focusIdx + 1)} / ${cards.length}`, SAFE_X + SAFE_W - 72, hy + 64);

      // Numaralı Cam Kartlar
      const cardStartY = hy + 162;
      const cardH = cards.length <= 3 ? 168 : 146;
      const cardGap = 20;
      cards.forEach((c, idx) => {
        const ct0 = s1End + 0.16 + idx * 0.22;
        const cp = softSpring(prog(t, ct0, ct0 + 0.56));
        const opC = clamp01(prog(t, ct0, ct0 + 0.30));
        if (opC <= 0.01) return;
        const isFocus = idx === focusIdx && t >= s1End + 0.45;
        const cy = cardStartY + idx * (cardH + cardGap) + 32 * (1 - cp);

        ctx.save();
        ctx.globalAlpha = s2Op * opC;
        if (isFocus) {
          ctx.translate(SAFE_CX, cy + cardH / 2);
          ctx.scale(1.018, 1.018);
          ctx.translate(-SAFE_CX, -(cy + cardH / 2));
        }
        _drawSoftCard(
          ctx,
          SAFE_X,
          cy,
          SAFE_W,
          cardH,
          24,
          isFocus ? th.cardActive : th.card,
          isFocus ? th.accent : th.cardBorder,
          th.shadow,
          isFocus ? 36 : 20,
          isFocus ? 14 : 8
        );

        // Numara dairesi
        ctx.beginPath();
        ctx.arc(SAFE_X + 64, cy + cardH / 2, 32, 0, Math.PI * 2);
        ctx.fillStyle = isFocus ? th.accent : th.accentSoft;
        ctx.fill();
        ctx.fillStyle = isFocus ? th.accentText : th.accent;
        ctx.font = "900 24px 'Plus Jakarta Sans','Inter',sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(String(idx + 1).padStart(2, "0"), SAFE_X + 64, cy + cardH / 2 + 1);

        // Kart metinleri
        ctx.textAlign = "left";
        ctx.textBaseline = "top";
        ctx.fillStyle = th.inkMuted;
        ctx.font = "700 21px 'Plus Jakarta Sans','Inter',sans-serif";
        ctx.fillText(c.label.toUpperCase(), SAFE_X + 122, cy + (cardH <= 150 ? 28 : 38));

        ctx.fillStyle = th.ink;
        ctx.font = "800 36px 'Barlow Condensed','Montserrat',sans-serif";
        const valLine = wrapLines(ctx, c.value, SAFE_W - 156, 1)[0] || c.value;
        ctx.fillText(valLine, SAFE_X + 122, cy + (cardH <= 150 ? 64 : 78));

        // Aktif kart alt okuma ilerleme çubuğu
        if (isFocus) {
          roundRectPath(ctx, SAFE_X + 26, cy + cardH - 12, (SAFE_W - 52) * Math.max(0.08, cardLocalP), 6, 3);
          ctx.fillStyle = th.accent;
          ctx.fill();
        }
        ctx.restore();
      });

      ctx.restore();
    }

    // =========================================================================
    // SAHNE 3 (s2End -> s3End): 3 ADIMLI KONTROL LİSTESİ (Canlı Checkmark Çizimi)
    // =========================================================================
    const s3In = easeOutQuint(prog(t, s2End - 0.14, s2End + 0.44));
    const s3Exit = easeOutQuint(prog(t, s3End - 0.36, s3End));
    const s3Op = s3In * (1 - s3Exit);
    if (s3Op > 0.01) {
      ctx.save();
      ctx.globalAlpha = s3Op;
      ctx.translate(0, 22 * (1 - s3In) - 24 * s3Exit);

      const topHY = SAFE_TOP + 114;
      roundRectPath(ctx, SAFE_X, topHY, 240, 42, 21);
      ctx.fillStyle = th.secondarySoft;
      ctx.fill();
      ctx.fillStyle = th.secondary;
      ctx.font = "800 20px 'Plus Jakarta Sans','Inter',sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(isNews ? "✓ HIZLI ÖZET" : "✓ BAŞVURU REHBERİ", SAFE_X + 120, topHY + 21);

      ctx.fillStyle = th.ink;
      ctx.font = "900 50px 'Barlow Condensed','Montserrat',sans-serif";
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      ctx.fillText(isNews ? "3 MADDEDE ÖNEMLİ DETAYLAR" : "BAŞVURMADAN ÖNCE 3 ADIM", SAFE_X, topHY + 62);

      const listY = topHY + 146;
      const itemH = 186;
      const itemGap = 24;
      const s3Span = Math.max(1.8, (s3End - s2End) - 0.7);
      checks.forEach((ck, i) => {
        const ct0 = s2End + 0.25 + i * (s3Span / 3.2);
        const cp = softSpring(prog(t, ct0, ct0 + 0.52));
        const checkDraw = easeOutQuint(prog(t, ct0 + 0.14, ct0 + 0.62));
        const opI = clamp01(prog(t, ct0, ct0 + 0.28));
        if (opI <= 0.01) return;
        const iy = listY + i * (itemH + itemGap) + 26 * (1 - cp);

        ctx.save();
        ctx.globalAlpha = s3Op * opI;
        _drawSoftCard(ctx, SAFE_X, iy, SAFE_W, itemH, 26, th.cardActive, th.cardBorder, th.shadow, 28, 12);

        // Sol dairesel checkmark + yumuşak halo
        const cx = SAFE_X + 68;
        const cy = iy + itemH / 2;
        if (checkDraw > 0.05 && checkDraw < 0.99) {
          ctx.beginPath();
          ctx.arc(cx, cy, 34 + 22 * checkDraw, 0, Math.PI * 2);
          ctx.strokeStyle = th.secondary;
          ctx.globalAlpha = s3Op * opI * (1 - checkDraw) * 0.45;
          ctx.lineWidth = 4;
          ctx.stroke();
          ctx.globalAlpha = s3Op * opI;
        }
        ctx.beginPath();
        ctx.arc(cx, cy, 34, 0, Math.PI * 2);
        ctx.fillStyle = checkDraw > 0.2 ? th.secondary : th.secondarySoft;
        ctx.fill();

        if (checkDraw > 0.02) {
          ctx.beginPath();
          ctx.strokeStyle = "#FFFFFF";
          ctx.lineWidth = 7;
          ctx.lineCap = "round";
          ctx.lineJoin = "round";
          const p1 = clamp01(checkDraw * 2);
          const p2 = clamp01((checkDraw - 0.5) * 2);
          ctx.moveTo(cx - 14, cy + 2);
          ctx.lineTo(cx - 14 + 10 * p1, cy + 2 + 10 * p1);
          if (p2 > 0) {
            ctx.lineTo(cx - 4 + 20 * p2, cy + 12 - 22 * p2);
          }
          ctx.stroke();
        }

        ctx.textAlign = "left";
        ctx.textBaseline = "top";
        ctx.fillStyle = th.ink;
        ctx.font = "800 31px 'Plus Jakarta Sans','Inter',sans-serif";
        ctx.fillText(wrapLines(ctx, ck.title, SAFE_W - 160, 1)[0] || ck.title, SAFE_X + 128, iy + 48);

        ctx.fillStyle = th.inkSoft;
        ctx.font = "600 24px 'Plus Jakarta Sans','Inter',sans-serif";
        ctx.fillText(wrapLines(ctx, ck.detail, SAFE_W - 160, 2)[0] || ck.detail, SAFE_X + 128, iy + 100);
        ctx.restore();
      });

      ctx.restore();
    }

    // =========================================================================
    // SAHNE 4 (s3End -> dur): SOFT CTA, ABONE OL ZİLİ & SEAMLESS LOOP KAPANIŞ
    // =========================================================================
    const s4In = easeOutQuint(prog(t, s3End - 0.14, s3End + 0.48));
    if (s4In > 0.01) {
      ctx.save();
      ctx.globalAlpha = s4In;
      const floatY = Math.sin((t - s3End) * 2.4) * 6 * s4In;

      // Yüzen modern web kartı
      const wy = SAFE_TOP + 132 + 44 * (1 - s4In) + floatY;
      const wh = 480;
      _drawSoftCard(ctx, SAFE_X, wy, SAFE_W, wh, 32, th.cardActive, th.cardBorder, th.shadow, 40, 18);

      // URL çubuğu
      roundRectPath(ctx, SAFE_X + 34, wy + 34, SAFE_W - 68, 58, 29);
      ctx.fillStyle = th.accentSoft;
      ctx.fill();
      ctx.fillStyle = th.accent;
      ctx.font = "700 23px 'Plus Jakarta Sans','Inter',sans-serif";
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText("🔒 " + ctaSite, SAFE_X + 62, wy + 63);

      // Kurum & doğrulanmış rozet
      _drawLogoBadge(ctx, SAFE_X + 86, wy + 188, 46, state.logoImg, th, 4);
      roundRectPath(ctx, SAFE_X + 154, wy + 148, 368, 40, 20);
      ctx.fillStyle = th.secondarySoft;
      ctx.fill();
      ctx.fillStyle = th.secondary;
      ctx.font = "800 19px 'Plus Jakarta Sans','Inter',sans-serif";
      ctx.textAlign = "left";
      ctx.fillText("✓ DOĞRULANMIŞ RESMÎ KILAVUZ", SAFE_X + 174, wy + 168);

      ctx.fillStyle = th.ink;
      ctx.font = "900 36px 'Barlow Condensed','Montserrat',sans-serif";
      ctx.textBaseline = "top";
      ctx.fillText(instChip.toUpperCase().slice(0, 27), SAFE_X + 154, wy + 202);

      // Web içi buton
      roundRectPath(ctx, SAFE_X + 34, wy + 346, SAFE_W - 68, 92, 22);
      const cg = ctx.createLinearGradient(SAFE_X + 34, wy + 346, SAFE_X + SAFE_W - 34, wy + 346);
      cg.addColorStop(0, th.ctaGrad[0]);
      cg.addColorStop(1, th.ctaGrad[1]);
      ctx.fillStyle = cg;
      ctx.fill();
      ctx.fillStyle = th.accentText;
      ctx.font = "800 28px 'Plus Jakarta Sans','Inter',sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("Tüm Şartlar & Resmî Başvuru →", SAFE_CX, wy + 392);

      // Tap ripple halkası
      const rp = ((t - s3End) * 0.95) % 1;
      ctx.save();
      ctx.globalAlpha = s4In * (1 - rp) * 0.55;
      ctx.beginPath();
      ctx.arc(SAFE_X + SAFE_W - 110, wy + 392, 18 + 34 * rp, 0, Math.PI * 2);
      ctx.strokeStyle = th.accentText;
      ctx.lineWidth = 3;
      ctx.stroke();
      ctx.restore();

      // Abone Ol çağrı kartı (sallanan zil animasyonu)
      const subY = wy + wh + 46;
      const bellP = prog(t, s3End + 0.35, s3End + 1.15);
      const bellAngle = bellP > 0 && bellP < 1 ? Math.sin(bellP * Math.PI * 6) * 0.24 * (1 - bellP) : 0;
      _drawSoftCard(ctx, SAFE_X, subY, SAFE_W, 114, 28, th.card, th.cardBorder, th.shadow, 26, 10);
      ctx.save();
      ctx.translate(SAFE_X + 68, subY + 57);
      ctx.rotate(bellAngle);
      ctx.font = "44px sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("🔔", 0, 2);
      ctx.restore();
      ctx.fillStyle = th.ink;
      ctx.font = "800 30px 'Plus Jakarta Sans','Inter',sans-serif";
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      ctx.fillText("Abone Ol • Yeni İlanı Kaçırma", SAFE_X + 124, subY + 26);
      ctx.fillStyle = th.inkMuted;
      ctx.font = "600 22px 'Plus Jakarta Sans','Inter',sans-serif";
      ctx.fillText("Her gün güncel kamu alımları & KPSS rehberleri", SAFE_X + 124, subY + 66);

      // Alt yönlendirme hapı (YouTube alt alanın güvenli üzerinde: y = 1230..1310)
      const pillBtnY = Math.min(1235, subY + 148);
      roundRectPath(ctx, SAFE_X + 24, pillBtnY, SAFE_W - 48, 72, 36);
      ctx.fillStyle = th.accentSoft;
      ctx.fill();
      ctx.strokeStyle = th.accent;
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.fillStyle = th.accent;
      ctx.font = "800 25px 'Plus Jakarta Sans','Inter',sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("📎 Resmî Link Açıklamada & Sabit Yorumda ↓", SAFE_CX, pillBtnY + 36);

      ctx.restore();
    }

    // =========================================================================
    // 3. SOFT FROSTED KARAOKE ALT YAZI (YouTube alt alanın üzerinde: y = 1352)
    // =========================================================================
    const phrases = state.showSubtitles !== false ? (state.phrases || []) : [];
    let activePhrase = null;
    for (let i = 0; i < phrases.length; i++) {
      if (t >= phrases[i].start - 0.06 && t <= phrases[i].end + 0.16) {
        activePhrase = phrases[i];
        break;
      }
    }
    if (activePhrase && t < s3End + 0.8) {
      ctx.save();
      ctx.font = "700 34px 'Plus Jakarta Sans','Inter',sans-serif";
      const gap = 12;
      const widths = activePhrase.words.map((w) => ctx.measureText(w.text).width);
      const totalW = widths.reduce((a, b) => a + b, 0) + Math.max(0, widths.length - 1) * gap;
      const boxW = Math.min(SAFE_W - 24, totalW + 58);
      const boxX = SAFE_CX - boxW / 2;
      const boxY = 1352;
      ctx.shadowColor = "rgba(15, 23, 42, 0.25)";
      ctx.shadowBlur = 22;
      ctx.shadowOffsetY = 8;
      roundRectPath(ctx, boxX, boxY, boxW, 84, 24);
      ctx.fillStyle = th.subBg;
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.shadowOffsetY = 0;

      let wx = boxX + (boxW - totalW) / 2;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      activePhrase.words.forEach((w, i) => {
        const isOn = t >= w.start - 0.04 && t <= w.end + 0.08;
        if (isOn) {
          roundRectPath(ctx, wx - 8, boxY + 17, widths[i] + 16, 50, 12);
          ctx.fillStyle = th.subChipBg;
          ctx.fill();
        }
        ctx.fillStyle = isOn ? th.subChipInk : th.subInk;
        ctx.fillText(w.text, wx, boxY + 43);
        wx += widths[i] + gap;
      });
      ctx.restore();
    }

    // 4. Çok ince alt kenar ilerleme şeridi (göz yormaz, döngü hissini destekler)
    ctx.fillStyle = th.progressTrack;
    ctx.fillRect(0, H - 8, W, 8);
    const barG = ctx.createLinearGradient(0, H - 8, W * pAll, H - 8);
    barG.addColorStop(0, th.accent);
    barG.addColorStop(1, th.secondary);
    ctx.fillStyle = barG;
    ctx.fillRect(0, H - 8, W * pAll, 8);

    // 5. Opsiyonel YouTube Shorts UI & Güvenli Alan Önizlemesi (Sadece Editörde!)
    if (state.showSafeZone) {
      _drawYouTubeUiGuide(ctx);
    }
  }

  /* ==========================================================================
     PROSEDÜREL STÜDYO SFX MOTORU (Web Audio API — Telifsiz, Canlı & Export Birebir)
     ========================================================================== */
  const _noiseBuffers = new WeakMap();
  function _getNoiseBuffer(audioCtx) {
    if (_noiseBuffers.has(audioCtx)) return _noiseBuffers.get(audioCtx);
    const len = Math.floor(audioCtx.sampleRate * 1.0);
    const buf = audioCtx.createBuffer(1, len, audioCtx.sampleRate);
    const data = buf.getChannelData(0);
    for (let i = 0; i < len; i++) {
      data[i] = Math.random() * 2 - 1;
    }
    _noiseBuffers.set(audioCtx, buf);
    return buf;
  }

  function _playSoftWhoosh(ctx, dest, t, dur, fStart, fEnd, gMul) {
    const src = ctx.createBufferSource();
    src.buffer = _getNoiseBuffer(ctx);
    const filter = ctx.createBiquadFilter();
    filter.type = "bandpass";
    filter.Q.value = 1.6;
    filter.frequency.setValueAtTime(fStart, t);
    filter.frequency.exponentialRampToValueAtTime(Math.max(120, fEnd), t + dur * 0.52);
    filter.frequency.exponentialRampToValueAtTime(Math.max(120, fStart * 0.85), t + dur);

    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(0.11 * gMul, t + dur * 0.35);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(filter);
    filter.connect(g);
    g.connect(dest);
    src.start(t);
    src.stop(t + dur + 0.03);
  }

  function _playTone(ctx, dest, t, dur, freqStart, freqEnd, type, peakGain) {
    const osc = ctx.createOscillator();
    osc.type = type;
    osc.frequency.setValueAtTime(freqStart, t);
    if (freqEnd !== freqStart) {
      osc.frequency.exponentialRampToValueAtTime(Math.max(20, freqEnd), t + dur);
    }
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(peakGain, t + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    osc.connect(g);
    g.connect(dest);
    osc.start(t);
    osc.stop(t + dur + 0.02);
  }

  function playHookSpark(ctx, dest, t, gMul = 1) {
    _playTone(ctx, dest, t, 0.34, 96, 48, "sine", 0.22 * gMul);
    [523.25, 659.25, 783.99, 1174.66].forEach((hz, i) => {
      _playTone(ctx, dest, t + i * 0.035, 0.42, hz, hz * 1.005, "sine", 0.055 * gMul);
    });
  }

  function playUiClick(ctx, dest, t, gMul = 1) {
    _playTone(ctx, dest, t, 0.045, 1180, 560, "triangle", 0.065 * gMul);
  }

  function playGlassPop(ctx, dest, t, idx, gMul = 1) {
    const scale = [440, 523.25, 587.33, 659.25];
    const hz = scale[idx % scale.length];
    _playTone(ctx, dest, t, 0.17, hz, hz * 1.04, "sine", 0.095 * gMul);
    _playTone(ctx, dest, t, 0.10, hz * 2, hz * 2.02, "sine", 0.028 * gMul);
  }

  function playChimeTick(ctx, dest, t, idx, gMul = 1) {
    const scale = [523.25, 659.25, 783.99];
    const hz = scale[idx % scale.length];
    _playTone(ctx, dest, t, 0.28, hz, hz, "sine", 0.105 * gMul);
    _playTone(ctx, dest, t + 0.018, 0.18, hz * 1.5, hz * 1.5, "sine", 0.040 * gMul);
  }

  function playCtaBell(ctx, dest, t, gMul = 1) {
    _playTone(ctx, dest, t, 0.30, 659.25, 659.25, "sine", 0.11 * gMul);
    _playTone(ctx, dest, t + 0.11, 0.42, 880.0, 880.0, "sine", 0.115 * gMul);
    _playTone(ctx, dest, t + 0.11, 0.28, 1760.0, 1760.0, "sine", 0.028 * gMul);
  }

  function buildSfxCues(durationSec, cardCount = 4, checkCount = 3) {
    const dur = Math.max(10, Math.min(35, Number(durationSec) || 20));
    const s1End = dur * 0.23;
    const s2End = dur * 0.58;
    const s3End = dur * 0.82;
    const cues = [
      { type: "hook", time: 0.02, idx: 0 },
      { type: "click", time: 0.26, idx: 0 },
      { type: "click", time: 0.38, idx: 1 },
      { type: "whoosh", time: Math.max(0.5, s1End - 0.18), idx: 0 }
    ];
    for (let i = 0; i < Math.min(4, cardCount); i++) {
      cues.push({ type: "pop", time: s1End + 0.16 + i * 0.22, idx: i });
    }
    cues.push({ type: "whoosh", time: s2End - 0.18, idx: 1 });
    const s3Span = Math.max(1.8, (s3End - s2End) - 0.7);
    for (let i = 0; i < Math.min(3, checkCount); i++) {
      cues.push({ type: "chime", time: s2End + 0.35 + i * (s3Span / 3.2), idx: i });
    }
    cues.push({ type: "whoosh", time: s3End - 0.18, idx: 2 });
    cues.push({ type: "bell", time: s3End + 0.36, idx: 0 });
    return cues;
  }

  function scheduleSfxTimeline(audioCtx, destNode, startTime, durationSec, opts = {}) {
    const preset = String(opts.preset || "soft").toLowerCase();
    if (!audioCtx || !destNode || preset === "off") {
      return { stop: () => {}, cues: [] };
    }
    const gMul = preset === "vivid" ? 1.35 : 0.85;
    const master = audioCtx.createGain();
    master.gain.value = 0.88;
    master.connect(destNode);

    const cues = buildSfxCues(durationSec, opts.cardCount || 4, opts.checkCount || 3);
    cues.forEach((c) => {
      const t = startTime + Math.max(0, c.time);
      try {
        if (c.type === "hook") playHookSpark(audioCtx, master, t, gMul);
        else if (c.type === "click") playUiClick(audioCtx, master, t, gMul);
        else if (c.type === "whoosh") _playSoftWhoosh(audioCtx, master, t, 0.42, 340, 1480, gMul);
        else if (c.type === "pop") playGlassPop(audioCtx, master, t, c.idx, gMul);
        else if (c.type === "chime") playChimeTick(audioCtx, master, t, c.idx, gMul);
        else if (c.type === "bell") playCtaBell(audioCtx, master, t, gMul);
      } catch (_) {}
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
      playHookSpark(ctx, comp, t0, gMul);
      _playSoftWhoosh(ctx, comp, t0 + 0.34, 0.36, 360, 1520, gMul);
      playGlassPop(ctx, comp, t0 + 0.62, 1, gMul);
      playChimeTick(ctx, comp, t0 + 0.84, 1, gMul);
      playCtaBell(ctx, comp, t0 + 1.08, gMul);
      setTimeout(() => { try { ctx.close(); } catch (_) {} }, 2200);
      return true;
    } catch (_) {
      return false;
    }
  }

  /* ==========================================================================
     HARDENED H.264/WebM MP4 EXPORT (Video + Ses + Müzik + Prosedürel SFX)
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
    } catch (err) {
      console.debug("Shorts export ses çözülemedi:", url, err);
      return null;
    }
  }

  async function exportVideo(opts) {
    const wcAvailable = Boolean(!opts.forceMediaRecorder && root.KPRMp4Exporter && root.KPRMp4Exporter.isSupported());
    if (typeof MediaRecorder === "undefined" && !wcAvailable) {
      throw new Error("Tarayıcınız video kaydını (MediaRecorder/WebCodecs) desteklemiyor. Chrome veya Edge ile deneyin.");
    }
    const dur = Math.max(12, Math.min(35, Number(opts.durationSec) || 20));
    const fps = 30;
    const ownsAudioCtx = !opts.audioCtx;
    let sharedAudioCtx = opts.audioCtx || null;

    const [bgImg, logoImg] = await Promise.all([
      loadCorsImage(opts.bgUrl || ""),
      loadCorsImage(opts.logoUrl || "")
    ]);

    const form = opts.form || {};
    const isNews = (form.template_type || "") === "son_dakika_bulten";
    const effTheme = resolveTheme(opts.theme || opts.style, isNews);
    const sfxPreset = String(opts.sfxPreset || "soft").toLowerCase();

    const phrases = Array.isArray(opts.wordTimings) && opts.wordTimings.length
      ? (function () {
          const out = [];
          let buf = [];
          let clen = 0;
          opts.wordTimings.forEach((w) => {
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
        })()
      : buildWordPhrases(opts.voiceScript || "", dur);

    const renderState = {
      form,
      durationSec: dur,
      theme: effTheme,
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
            combinedStream = new MediaStream([
              ...vTracks,
              ...dest.stream.getAudioTracks()
            ]);
          } catch (audioErr) {
            console.debug("Shorts export ses kanalı atlandı:", audioErr);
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
          recorder.onerror = (e) => reject(e.error || new Error("YouTube Shorts kaydı sırasında hata oluştu."));
        });

        drawFrame(ctx, renderState, 0);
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
              musicGain.gain.linearRampToValueAtTime(baseVol, t0 + 0.45);
              if (voiceDur > 0.2) {
                musicGain.gain.linearRampToValueAtTime(duckVol, t0 + 0.50);
                const duckEnd = Math.min(dur - 1.0, 0.55 + voiceDur);
                musicGain.gain.setValueAtTime(duckVol, t0 + Math.max(0.6, duckEnd));
                musicGain.gain.linearRampToValueAtTime(baseVol, t0 + Math.min(dur - 0.3, duckEnd + 0.55));
              }
              musicGain.gain.setValueAtTime(baseVol, t0 + Math.max(1.5, dur - 1.5));
              musicGain.gain.linearRampToValueAtTime(0.001, t0 + dur);
              musicSrc.start(t0);
            }
            if (voiceSrc) voiceSrc.start(t0 + 0.40);
            if (sfxPreset !== "off") {
              const cardCount = extractCards(form, isNews).length;
              sfxHandle = scheduleSfxTimeline(attemptCtx, comp, t0, dur, {
                preset: sfxPreset,
                cardCount,
                checkCount: 3
              });
            }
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

        await new Promise((r) => setTimeout(r, 140));
        try { if (recorder.state === "recording") recorder.requestData(); } catch (_) {}
        try { if (recorder.state !== "inactive") recorder.stop(); } catch (_) {}

        const { blob, actualMime } = await stopPromise;
        const actualExt = _extFromMime(actualMime, fmt.ext);

        try { if (sfxHandle) sfxHandle.stop(); } catch (_) {}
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
        try { if (sfxHandle) sfxHandle.stop(); } catch (_) {}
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
            musicVolume: Math.max(0.05, Math.min(0.45, Number(opts.musicVolume) || 0.14)),
            voiceDelaySec: 0.40,
            voiceGain: 1.05,
            onScheduleSfx: sfxPreset !== "off"
              ? (offCtx, dest, t0, d) => scheduleSfxTimeline(offCtx, dest, t0, d, { preset: sfxPreset, cardCount: extractCards(form, isNews).length, checkCount: 3 })
              : null,
            signal: opts.signal,
            onProgress: opts.onProgress
          });
          if (wcRes.cancelled) return { cancelled: true, ext: "mp4", sizeBytes: 0 };
          const wcProbe = await probeVideoBlob(wcRes.blob, dur);
          if (wcRes.blob && wcRes.blob.size >= 40000 && wcProbe.ok) {
            if (typeof opts.onProgress === "function") opts.onProgress(100, dur, dur, "done");
            const safeSlug = String(opts.slug || "kpr-ilan").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 36) || "kpr-ilan";
            const filename = `kpr-shorts-${safeSlug}-${effTheme}.mp4`;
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
        console.debug("Shorts primary codec doğrulamadan geçemedi, WebM yedeği deneniyor...", attempt.probe);
        const fb = await _recordOnce(true);
        if (fb.cancelled) return { cancelled: true, ext: fb.actualExt, sizeBytes: 0 };
        if (fb.blob && fb.blob.size > (attempt.blob ? attempt.blob.size : 0)) {
          attempt = fb;
        }
      }

      if (!attempt.blob || attempt.blob.size < 40000) {
        throw new Error("Oluşturulan YouTube Shorts videosu beklenenden küçük/bozuk çıktı. Chrome veya Edge masaüstünde yeniden deneyin.");
      }
      if (attempt.probe && attempt.probe.reason === "metadata" && (attempt.probe.width === 0 || attempt.probe.height === 0)) {
        throw new Error("Tarayıcı bu video kodlamasında görüntü katmanı oluşturamadı.");
      }
      if (attempt.probe && attempt.probe.reason === "truncated_duration") {
        throw new Error("Tarayıcı video kaydını beklenenden kısa kesti. Chrome/Edge güncel sürümüyle tekrar deneyin.");
      }

      const safeSlug = String(opts.slug || "kpr-ilan").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 36) || "kpr-ilan";
      const filename = `kpr-shorts-${safeSlug}-${effTheme}.${attempt.actualExt}`;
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

  root.KPRShortsCanvas = {
    THEMES,
    resolveTheme,
    buildWordPhrases,
    buildSfxCues,
    scheduleSfxTimeline,
    previewSfxSample,
    loadCorsImage,
    drawFrame,
    exportVideo,
    pickBestRecorderMime,
    probeVideoBlob
  };
})(window);
