/* ==========================================================================
   KAMU PERSONEL REHBERİ — PATRON PANELİ SOSYAL MEDYA STÜDYOSU v4.2
   4 Alt Sekme • Mobil-Öncelikli • Saf 9:16 Video Reels Önizleme
   Telifsiz/Telifli Müzik Kütüphanesi • Doğal Türkçe AI Spiker & Ducking
   ========================================================================== */
(function (root) {
  "use strict";

  const GH_REPO = "Hesso04/kamupersonelrehberi";
  // Garantili kontenjan kaynağı bağlanana kadar sosyal kartlarda hatalı "1 Kişi / 1 Personel" gösterimini kapatır
  const SHOW_QUOTA_IN_SOCIAL_CARDS = false;

  function _categoryFallbackLabel(cat) {
    const c = String(cat || "").toLocaleLowerCase("tr-TR");
    if (c.includes("sözleşmeli")) return "Sözleşmeli Personel Alımı";
    if (c.includes("memur")) return "Kadrolu Memur Alımı";
    if (c.includes("belediye")) return "Belediye Personel Alımı";
    if (c.includes("işçi")) return "Sürekli İşçi Alımı";
    if (c.includes("akademik")) return "Akademik Kadro İlanı";
    if (c.includes("bilişim")) return "Bilişim Personeli Alımı";
    if (c.includes("askeri") || c.includes("emniyet")) return "Askeri / Emniyet Alımı";
    return "Resmî Personel Alımı";
  }

  function _wordSafeTrunc(str, maxLen) {
    const s = String(str || "").replace(/\s+/g, " ").trim();
    if (!maxLen || s.length <= maxLen) return s;
    const cut = s.slice(0, maxLen);
    const sp = cut.lastIndexOf(" ");
    if (sp >= Math.floor(maxLen * 0.45)) return cut.slice(0, sp).replace(/[\s\-–—:,;]+$/, "");
    return cut.replace(/[\s\-–—:,;]+$/, "");
  }

  function _smartInstHeadline(inst, maxLen = 28) {
    let s = String(inst || "KAMU KURUMU").replace(/\s+/g, " ").trim().toLocaleUpperCase("tr-TR");
    if (s.length > maxLen) {
      s = s.replace(/^T\.?\s*C\.?\s+/, "").trim();
    }
    if (s.length > maxLen) {
      s = s.replace(/\s+REKTÖRLÜĞÜ(?:NDEN)?$/, "").trim();
    }
    if (s.length > maxLen) {
      s = s.replace(/\s+BELEDİYE\s+BAŞKANLIĞI(?:NDAN)?$/, " BELEDİYESİ").trim();
    }
    if (s.length > maxLen) {
      s = s.replace(/\s+GENEL\s+MÜDÜRLÜĞÜ(?:NDEN)?$/, " GM").trim();
    }
    if (s.length > maxLen) {
      s = s.replace(/\s+(?:BAŞKANLIĞI|BAKANLIĞI|MÜDÜRLÜĞÜ)(?:NDAN|NDEN)?$/, (m) => (m.includes("BAKANLIĞ") ? " BAK." : "")).trim();
    }
    return _wordSafeTrunc(s, maxLen) || "KAMU KURUMU";
  }

  function _cleanSocialPosLabel(pos, inst, cat) {
    let s = String(pos || "").replace(/\s+/g, " ").trim();
    const instS = String(inst || "").replace(/\s+/g, " ").trim();
    const instLow = instS.toLocaleLowerCase("tr-TR");
    const catLow = String(cat || "").toLocaleLowerCase("tr-TR");
    const bareInflectedRx = /(?:rektörlüğünden|rektörlüğü['’]?nden|başkanlığından|başkanlığı['’]?ndan|bakanlığından|bakanlığı['’]?ndan|müdürlüğünden|müdürlüğü['’]?nden|valiliğinden|kaymakamlığından|komutanlığından)$/i;
    const isBareInstOnly = (txt) => {
      if (!txt) return true;
      if (bareInflectedRx.test(txt)) return true;
      const base = instLow.replace(/\s+(?:rektörlüğü|başkanlığı|bakanlığı|müdürlüğü|valiliği|kaymakamlığı|komutanlığı)$/i, "");
      if (base.length >= 6 && txt.toLocaleLowerCase("tr-TR").startsWith(base) && txt.length <= instS.length + 8) return true;
      return false;
    };
    const fallback = () => {
      if ((instLow.includes("üniversite") || instLow.includes("rektörlü")) && !catLow.includes("sözleşmeli") && !catLow.includes("işçi")) {
        return "Akademik / Personel Alımı";
      }
      return _categoryFallbackLabel(cat);
    };
    if (instS && s.toLocaleLowerCase("tr-TR").startsWith(instLow)) {
      s = s.slice(instS.length);
    } else if (instLow) {
      const stem = instLow.replace(/(?:ği|ğu|ğı|gü)$/i, "");
      if (stem.length >= 8 && s.toLocaleLowerCase("tr-TR").startsWith(stem)) {
        s = s.slice(stem.length);
      }
    }
    s = s.replace(/^['’]?(?:nden|ndan|ğünden|ğından|den|dan|ten|tan|nin|nın|nün|nun|yi|yı|yu|yü|ye|ya)\b[\s\-–—:,.]*/i, "");
    s = s.replace(/^[\s\-–—:,]+/, "");
    if (!SHOW_QUOTA_IN_SOCIAL_CARDS) {
      s = s.replace(/\b\d[\d.]*\s*(?:kişilik|kişi|adet)\b/gi, "");
      s = s.replace(/\b\d[\d.]*(?=\s+(?:sözleşmeli|kadrolu|personel|memur|işçi|mühendis|uzman|müfettiş|hemşire|büro|destek|koruma)\b)/gi, "");
      s = s.replace(/^\d[\d.]*(?!\/|\s*(?:KİT|KHK|SAYILI))\s*[\-–—:]?\s*/i, "");
      s = s.replace(/\(\s*[\-–—,]?\s*\)/g, "");
      s = s.replace(/\s+/g, " ").replace(/^[\s\-–—:,.]+|[\s\-–—:,.]+$/g, "");
    }
    const low = s.toLocaleLowerCase("tr-TR");
    const badTokens = new Set(["nden", "ndan", "den", "dan", "ten", "tan", "alım", "alımı", "alım ilanı", "ilan", "ilanı", "personel", "personel alım", "alacak", "duyurusu"]);
    if (!s || s.length < 4 || badTokens.has(low) || isBareInstOnly(s)) {
      return fallback();
    }
    return s;
  }
  const TR_MONTHS = {
    ocak: 0, subat: 1, "şubat": 1, mart: 2, nisan: 3, mayis: 4, "mayıs": 4,
    haziran: 5, temmuz: 6, agustos: 7, "ağustos": 7, eylul: 8, "eylül": 8,
    ekim: 9, kasim: 10, "kasım": 10, aralik: 11, "aralık": 11
  };
  const TR_MONTHS_LIST = [
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"
  ];
  const TR_MONTH_LOC_UPPER = [
    "OCAK'TA", "ŞUBAT'TA", "MART'TA", "NİSAN'DA", "MAYIS'TA", "HAZİRAN'DA",
    "TEMMUZ'DA", "AĞUSTOS'TA", "EYLÜL'DE", "EKİM'DE", "KASIM'DA", "ARALIK'TA"
  ];

  const SS = {
    initialized: false,
    socialSubTab: "studio",
    previewMode: "feed",
    reelsPlaying: false,
    reelsMuted: false,
    reelsDuration: 14,
    reelsElapsed: 0,
    reelsStyle: "auto",
    reelsCameraMode: "gimbal_orbit",
    reelsSfxPreset: "soft",
    reelsSubtitles: true,
    reelsSafeZone: false,
    shortsDuration: 12,
    shortsTheme: "auto",
    shortsCameraMode: "gimbal_orbit",
    shortsSfxPreset: "soft",
    shortsSubtitles: true,
    shortsSafeZone: true,
    activeBgVideoUrl: "",
    activeBgVideoEl: null,
    activeBgVideoLabel: "",
    activeBgVideoBlob: null,
    _savedVideoClips: [],
    _videoClipsLoaded: false,
    _bgVideoManual: false,
    _autoClipTheme: "",
    _shortsSfxStop: null,
    _lastExport: null,
    ytKit: {
      title: "",
      description: "",
      tags: "",
      pinned: "",
      hashtags: "",
      manual: {}
    },
    reelsExporting: false,
    reelsExportAbort: null,
    _reelsRenderState: null,
    reelsRafId: null,
    reelsStartTs: 0,
    reelsAudioEl: null,
    reelsVoiceAudioEl: null,
    reelsVoiceTimer: null,
    _ttsCache: {},
    reelsMusicId: "auto",
    reelsMusicVolume: 0.16,
    reelsVoiceEnabled: true,
    reelsVoiceId: "tr-TR-EmelNeural",
    reelsVoiceText: "",
    reelsVoiceManual: false,
    voiceHookVariant: 0,
    baseMusicTracks: [],
    customMusicTracks: [],
    musicCatalog: [],
    _customMusicLoaded: false,
    _musicPendingDataUri: "",
    _musicPreviewEl: null,
    audioCtx: null,
    audioMasterGain: null,
    audioNodes: [],
    audioLoopTimer: null,
    _lastStageWidth: 0,
    _previewResizeBound: false,
    _previewRO: null,
    studioEditMode: true,
    activeEditField: null,
    _stageClickBound: false,
    _suggestedHistoryIds: [],
    _pickedFromUrl: false,
    _userTouchedStudio: false,
    _autoPickedFreshOnQueue: false,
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
      instagram_reels_publish: false,
      youtube_shorts_publish: false,
      reels_duration_seconds: 14,
      reels_style: "auto",
      reels_subtitles: true,
      reels_music_id: "auto",
      reels_music_volume: 0.16,
      reels_voice_enabled: true,
      reels_voice_id: "tr-TR-EmelNeural",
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
      top_badge: "YENİ İLAN",
      top_right_tag: "RESMİ PERSONEL ALIMI",
      institution_chip: "T.C. Resmi Kamu Kurumu",
      headline: "T.C. RESMİ KAMU İLANI",
      subheadline: "GÜNCEL PERSONEL ALIMI",
      raw_institution: "",
      raw_headline: "",
      raw_position: "",
      line1_manual: "",
      line2_manual: "",
      line3: "",
      line3_manual: false,
      date_text: "",
      meta_manual: [null, null, null],
      cue_prefix: "",
      cue_highlight: "",
      source_text: "",
      headline_scale: 1.0,
      bg_pos_y: 20,
      scrim_strength: 1.0,
      show_watermark: true,
      is_upcoming: false,
      application_start_date: "",
      start_date_str: "",
      start_short_tr: "",
      line3_upcoming: "",
      cta_text: "Tüm başvuru şartları ve resmi kılavuz bağlantısı açıklamada ↓",
      photo_url: "",
      rows: [
        { label: SHOW_QUOTA_IN_SOCIAL_CARDS ? "Kontenjan" : "Kadro / Pozisyon", value: "Resmi Kılavuzda" },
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

  function _todayIstanbulISO() {
    try {
      const parts = new Intl.DateTimeFormat("en-CA", {
        timeZone: "Europe/Istanbul",
        year: "numeric",
        month: "2-digit",
        day: "2-digit"
      }).formatToParts(new Date());
      const map = {};
      parts.forEach((p) => { map[p.type] = p.value; });
      if (map.year && map.month && map.day) return `${map.year}-${map.month}-${map.day}`;
    } catch (_) {}
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  }

  function _resolveJobStartStateClient(j) {
    const todayIso = _todayIstanbulISO();
    let startIso = String(j?.application_start_date || "").trim().slice(0, 10);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(startIso)) startIso = "";

    const interval = String(j?.date_interval || "").trim();
    if (interval && interval.includes("-")) {
      const first = interval.split("-", 1)[0].trim();
      const md = first.match(/(\d{1,2})\.(\d{1,2})\.(\d{4})/);
      if (md) {
        const cand = `${md[3]}-${String(md[2]).padStart(2, "0")}-${String(md[1]).padStart(2, "0")}`;
        if (!startIso || cand > startIso) startIso = cand;
      } else {
        const mt = first.match(/(\d{1,2})\s+([A-Za-zÇĞİÖŞÜçğıöşü]+)(?:\s+(\d{4}))?/);
        if (mt) {
          const mIdx = TR_MONTHS[trLower(mt[2])];
          if (mIdx !== undefined) {
            const yr = mt[3] || todayIso.slice(0, 4);
            const cand = `${yr}-${String(mIdx + 1).padStart(2, "0")}-${String(mt[1]).padStart(2, "0")}`;
            if (!startIso || cand > startIso) startIso = cand;
          }
        }
      }
    }

    const isUpcoming = Boolean(
      (startIso && startIso > todayIso) ||
      j?.is_upcoming === true ||
      trUpper(j?.status || "") === "YAKINDA BAŞLIYOR"
    );

    let startShortTr = "";
    let startFullTr = "";
    let line3Upcoming = "BAŞVURULARI YAKINDA";
    let metaUpcoming = "BAŞVURU YAKINDA";
    if (startIso) {
      const [yy, mm, dd] = startIso.split("-").map((x) => parseInt(x, 10));
      if (!isNaN(dd) && mm >= 1 && mm <= 12) {
        const mName = TR_MONTHS_LIST[mm - 1];
        const mLoc = TR_MONTH_LOC_UPPER[mm - 1];
        startShortTr = `${dd} ${mName}`;
        startFullTr = `${String(dd).padStart(2, "0")} ${mName} ${yy}`;
        line3Upcoming = `${dd} ${mLoc} BAŞLIYOR`;
        metaUpcoming = `BAŞL: ${dd} ${trUpper(mName)}`;
      }
    }
    return { isUpcoming, startIso, startShortTr, startFullTr, line3Upcoming, metaUpcoming };
  }

  const _TTS_ACRONYMS = new Set([
    "KPSS", "ÖSYM", "AFAD", "SGK", "TOKİ", "MEB", "HSK", "MSB", "TCDD", "TÜBİTAK",
    "YKS", "ALES", "YDTS", "E-YDTS", "İŞKUR", "DSİ", "OGM", "BDDK", "SPK", "BTK",
    "RTÜK", "KVKK", "TÜİK", "TİKA", "YTB", "YÖK", "KGM", "DHMİ", "BOTAŞ", "EÜAŞ",
    "TEİAŞ", "TÜRASAŞ", "İBB", "ABB", "İSKİ", "EGO", "İETT", "PTT", "TRT", "TSK",
    "KHK", "MYO", "İİBF", "TBMM", "AİLE", "TÜRKŞEKER", "MKE", "TİGEM", "TMO",
    "ÇAYKUR", "BİK", "TÜSEB", "TİTCK", "YÖKAK", "ÖİB", "EPDK", "DGS", "YDS", "EKPSS"
  ]);

  const _TR_MONTHS_MAP = {
    "01": "Ocak", "02": "Şubat", "03": "Mart", "04": "Nisan",
    "05": "Mayıs", "06": "Haziran", "07": "Temmuz", "08": "Ağustos",
    "09": "Eylül", "10": "Ekim", "11": "Kasım", "12": "Aralık"
  };

  const _DANGLING_TAIL_WORDS = new Set([
    "ve", "ile", "için", "veya", "ya", "da", "de", "kadar",
    "üzere", "gibi", "olan", "olarak", "bir", "bu", "şu", "o"
  ]);

  function _trimTurkishSentenceSafe(text, maxChars = 160) {
    let s = String(text || "").trim().replace(/(?:\.\.\.|…)+\s*$/, "");
    s = s.replace(/\s+/g, " ").replace(/^[\s\-–—:;/,]+|[\s\-–—:;/,]+$/g, "");
    if (!s) return "";
    if (s.length > maxChars) {
      const cand = s.slice(0, maxChars);
      const sentEnd = Math.max(cand.lastIndexOf("."), cand.lastIndexOf("!"), cand.lastIndexOf("?"));
      if (sentEnd >= Math.floor(maxChars * 0.45)) {
        s = cand.slice(0, sentEnd + 1).trim();
      } else {
        const commaEnd = Math.max(cand.lastIndexOf(","), cand.lastIndexOf(";"));
        if (commaEnd >= Math.floor(maxChars * 0.55)) {
          s = cand.slice(0, commaEnd).trim();
        } else {
          const sp = cand.lastIndexOf(" ");
          s = (sp > 12 ? cand.slice(0, sp) : cand).trim();
        }
      }
    }
    const words = s.split(" ").filter(Boolean);
    while (words.length > 2 && _DANGLING_TAIL_WORDS.has(trLower(words[words.length - 1].replace(/[.,!?:;]+$/, "")))) {
      words.pop();
    }
    return words.join(" ").replace(/^[\s\-–—:;/,]+|[\s\-–—:;/,]+$/g, "");
  }

  function _naturalizeTurkishForTtsClient(textIn) {
    let s = String(textIn || "").replace(/\s+/g, " ").trim();
    if (!s) return "";
    s = s
      .replace(/https?:\/\/\S+|www\.\S+/gi, " ")
      .replace(/(?:^|\s)[#@][\wçğıöşüÇĞİÖŞÜ-]+/g, " ")
      .replace(/[📢🚨📌🎓📊📍🗓👉💬🔗🕒🟢🟡🔴⚡✨🎬🎵🎙️•↓↗✓✕]/g, " ")
      .replace(/(?:\.\.\.|…)+/g, " ")
      .replace(/\bkamupersonelrehberiniz\.me(?:\/\S*)?/gi, "kamu personel rehberiniz nokta me")
      .replace(/\(\s*(?:ilan\s*no|sayı|ek|20\d{2}\/\d+)[^)]{0,60}\)/gi, " ")
      .replace(/\(\s*\)/g, " ");

    // Tarihler, Roma rakamları & binlik sayı ayırıcı (Title Case öncesi)
    s = s
      .replace(/\b(II|III|IV|V)\.\s+(?=[A-Za-zÇĞİÖŞÜçğıöşü]{2,})/g, (_, r) => ({ II: "ikinci ", III: "üçüncü ", IV: "dördüncü ", V: "beşinci " }[r.toUpperCase()] || r + " "))
      .replace(/\b(\d{1,3})\.(\d{3})\b/g, "$1$2")
      .replace(/\b(0?[1-9]|[12]\d|3[01])[./](0?[1-9]|1[0-2])[./](20\d{2})\b/g, (_, d, m, y) => `${parseInt(d, 10)} ${_TR_MONTHS_MAP[m.padStart(2, "0")] || m} ${y}`)
      .replace(/\b(20\d{2})[-/](0?[1-9]|1[0-2])[-/](0?[1-9]|[12]\d|3[01])\b/g, (_, y, m, d) => `${parseInt(d, 10)} ${_TR_MONTHS_MAP[m.padStart(2, "0")] || m} ${y}`);

    const letters = s.match(/[A-Za-zÇĞİÖŞÜçğıöşü]/g) || [];
    const upperCnt = letters.filter((c) => c === trUpper(c) && c !== trLower(c)).length;
    if (letters.length && upperCnt / letters.length > 0.62) {
      s = s
        .split(" ")
        .filter(Boolean)
        .map((w) => {
          const cleanU = trUpper(w.replace(/[^A-Za-zÇĞİÖŞÜçğıöşü0-9\-]/g, ""));
          if (_TTS_ACRONYMS.has(cleanU)) return trUpper(w);
          const low = trLower(w);
          if (["ve", "ile", "için", "da", "de"].includes(low)) return low;
          return trUpper(low.slice(0, 1)) + low.slice(1);
        })
        .join(" ");
    }

    s = s
      .replace(/\b(\d{1,2})\s*[-–—]\s*(\d{1,2})\s+(Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık)\b/gi, "$1 ile $2 $3 arası")
      .replace(/\b657\s*\/\s*4\s*[-]?\s*B\b/gi, "657 sayılı kanun 4 B")
      .replace(/\b4\s*\/\s*B\b/gi, "4 B")
      .replace(/\b4\s*\/\s*D\b/gi, "4 D")
      .replace(/\b(?:P\d{1,3}\s*\/\s*)+P\d{1,3}\b/gi, (m) => {
        const ps = m.split("/").map((x) => x.trim()).filter(Boolean).map((x) => /^P\d/i.test(x) ? `P ${x.slice(1)}` : x);
        return ps.length > 1 ? `${ps.slice(0, -1).join(", ")} ve ${ps[ps.length - 1]}` : (ps[0] || "");
      })
      .replace(/%\s*(\d+(?:[.,]\d+)?)/g, "yüzde $1")
      .replace(/\bÖğr\.?\s*Gör\b\.?/gi, "Öğretim Görevlisi")
      .replace(/\bArş\.?\s*Gör\b\.?/gi, "Araştırma Görevlisi")
      .replace(/\bDoç\.\s*Dr\b\.?/gi, "Doçent Doktor")
      .replace(/\bProf\.\s*Dr\b\.?/gi, "Profesör Doktor")
      .replace(/\bDr\b\.?(?=\s+[A-Za-zÇĞİÖŞÜçğıöşü])/gi, "Doktor")
      .replace(/\bGen\.?\s*Müd\b\.?/gi, "Genel Müdürlüğü")
      .replace(/\bMüh\b\.?/gi, "Mühendis")
      .replace(/\bUzm\b\.?/gi, "Uzman")
      .replace(/\bYrd\b\.?/gi, "Yardımcısı")
      .replace(/\bÜnv\b\.?/gi, "Üniversitesi")
      .replace(/\bÜni\b\.?/gi, "Üniversitesi")
      .replace(/\bBşk\b\.?/gi, "Başkanlığı")
      .replace(/\bMd\b\.?/gi, "Müdürlüğü")
      .replace(/\bMüd\b\.?/gi, "Müdürlüğü")
      .replace(/\bBak\b\.?/gi, "Bakanlığı")
      .replace(/\bBel\b\.?/gi, "Belediyesi")
      .replace(/\bA\.Ş\b\.?/gi, "Anonim Şirketi")
      .replace(/\bvb\b\.?/gi, "ve benzeri")
      .replace(/\bT\.C\.?\s*/gi, "")
      .replace(/\b(20\d{2})\/(\d{1,2})\b/g, "$1 taksim $2");

    return s.replace(/\s+/g, " ").replace(/^[\s\-–—:,;/]+|[\s\-–—:,;/]+$/g, "");
  }

  const _VOICEOVER_HOOKS = {
    job_kpss_free: [
      "KPSS puanı aranmayan yeni kamu alımını duydun mu?",
      "KPSS şartı olmadan kamu fırsatı arıyorsan bu ilanı sakın kaçırma!",
      "KPSS şartsız yeni kamu alımı yayımlandı, hemen dinle!"
    ],
    job_upcoming: [
      "Başvurular başlamadan takvimine not al, yeni alım duyuruldu!",
      "Yeni kamu alım takvimi az önce belli oldu, kaçırmadan kaydet!",
      "Bu alım duyurusunu önceden bil, başvurular yakında açılıyor!"
    ],
    job_health: [
      "Sağlıkçılar ekran başına, beklenen yeni alım duyurusu geldi!",
      "Sağlık alanında yeni kamu alımını duydun mu?",
      "Yeni sağlık personeli alımı açıklandı, ekranı kaydırmadan dinle!"
    ],
    job_university: [
      "Devlet üniversitesinden yeni personel alımını duydun mu?",
      "Yeni üniversite alım duyurusu yayımlandı, detayları kaçırma!",
      "Üniversite kadroları için yeni alım açıldı, haberin var mı?"
    ],
    job_municipality: [
      "Belediye kadroları için yeni alım duyurusunu duydun mu?",
      "Yeni belediye personeli alımı açıklandı, bu fırsatı kaçırma!",
      "Belediyeden yeni alım ilanı geldi, hemen dinle!"
    ],
    job_security_justice: [
      "Beklenen resmî alım duyurusu geldi, haberin var mı?",
      "Kamu kadroları için önemli yeni alım açıklandı, sakın kaçırma!",
      "Bu resmî alım duyurusunu duydun mu? Detaylar netleşti!"
    ],
    job_ministry: [
      "Bakanlıktan yeni kamu alım duyurusunu duydun mu?",
      "Yeni devlet kadrosu duyurusu yayımlandı, haberin var mı?",
      "Kurumdan yeni personel alımı geldi, ekranı kaydırmadan dinle!"
    ],
    job_general: [
      "Yeni kamu alım duyurusunu duydun mu?",
      "Kamu personeli olmak isteyenler, bu yeni ilanı sakın kaçırmayın!",
      "Bugün yayımlanan bu resmî alım ilanından haberin var mı?",
      "Yeni memur ve personel alımı açıklandı, hemen dinle!"
    ],
    news_salary: [
      "Kamu çalışanlarını ilgilendiren bu son dakika gelişmesini duydun mu?",
      "Memur ve kamu personelini yakından ilgilendiren yeni haber geldi!",
      "Kamu gündemindeki bu önemli maaş ve özlük gelişmesini kaçırma!"
    ],
    news_kpss: [
      "KPSS ve atama bekleyenler, bu son dakika duyurusunu duydun mu?",
      "Atama gündeminde önemli gelişme var, ekranı kaydırmadan dinle!",
      "KPSS adaylarının beklediği yeni duyuru geldi, haberin var mı?"
    ],
    news_general: [
      "Kamu gündemindeki bu son dakika gelişmesini duydun mu?",
      "Kamu çalışanlarını ilgilendiren önemli yeni duyuru geldi!",
      "Son dakika kamu haberini duydun mu? Hemen dinle!"
    ]
  };

  const _VOICEOVER_OUTROS = {
    reels: {
      job: [
        "Tüm başvuru şartları açıklamada. Yeni alım haberleri için bizi takip etmeyi unutmayın!",
        "Detaylar ve resmî kılavuz açıklamada. Güncel kamu alım haberleri için bizi takip etmeyi unutmayın!",
        "Başvuru linki ve şartlar açıklamada. Videoyu kaydet ve yeni alım haberleri için bizi takip etmeyi unutma!"
      ],
      news: [
        "Tüm detaylar açıklamada. Güncel kamu ve alım haberleri için bizi takip etmeyi unutmayın!",
        "Gelişmenin ayrıntıları açıklamada. Son dakika kamu haberleri için bizi takip etmeyi unutmayın!"
      ]
    },
    shorts: {
      job: [
        "Tüm başvuru şartları açıklamada. Yeni alım haberleri için kanalımıza abone olmayı unutmayın!",
        "Detaylar ve resmî kılavuz açıklamada. Güncel kamu alımları için kanalımıza abone olmayı unutmayın!"
      ],
      news: [
        "Tüm detaylar açıklamada. Güncel kamu ve alım haberleri için kanalımıza abone olmayı unutmayın!",
        "Gelişmenin ayrıntıları açıklamada. Son dakika kamu haberleri için kanalımıza abone olmayı unutmayın!"
      ]
    }
  };

  function _stableHash32(text) {
    let h = 2166136261;
    const s = String(text || "");
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h >>> 0;
  }

  function _detectVoiceoverCategory(title, subtitle, isNews, isUpcoming, kpssFree) {
    const hay = trLower(`${title || ""} ${subtitle || ""}`);
    if (isNews) {
      if (/maaş|zam|ikramiye|promosyon|enflasyon|taban aylık|emekli|özlük|ek ödeme|tediye/.test(hay)) return "news_salary";
      if (/kpss|ösym|tercih|atama|yerleştirme|sınav|taban puan|kılavuz/.test(hay)) return "news_kpss";
      return "news_general";
    }
    if (kpssFree || /kpss\s*(?:şartsız|aranmıyor)|sınavsız/.test(hay)) return "job_kpss_free";
    if (isUpcoming) return "job_upcoming";
    if (/sağlık|hastane|hemşire|ebe|doktor|tabip|tıbbi|eczacı|diş|paramedik/.test(hay)) return "job_health";
    if (/üniversite|rektörlük|yök|akademik|öğretim/.test(hay)) return "job_university";
    if (/belediye|zabıta|itfaiye|büyükşehir|iski|aski|iett|ego/.test(hay)) return "job_municipality";
    if (/emniyet|polis|jandarma|sahil güvenlik|milli savunma|adalet|infaz|gardiyan|türk silahlı/.test(hay)) return "job_security_justice";
    if (/bakanlı|genel müdürlü|başkanlı|kurumu|valili|kaymakamlı|sgk|işkur|tübitak|tarım|orman|milli eğitim/.test(hay)) return "job_ministry";
    return "job_general";
  }

  function _buildClientVoiceoverScript(formObj = SS.form, platformOverride = null, variantOffset = null) {
    const isNews = (formObj?.template_type || "kurumsal_ilan") === "son_dakika_bulten";
    const effTitle = (isNews ? (formObj?.raw_headline || formObj?.headline) : (formObj?.raw_institution || formObj?.headline)) || "";
    const effSub = (isNews ? (formObj?.subheadline) : (formObj?.raw_position || formObj?.subheadline)) || "";
    const cleanTitle = _naturalizeTurkishForTtsClient(effTitle);
    const cleanSub = _naturalizeTurkishForTtsClient(effSub);

    const plat = (platformOverride || (SS.previewMode === "shorts" ? "shorts" : "reels")) === "shorts" ? "shorts" : "reels";
    const metaJoined = Array.isArray(formObj?.meta_items) ? formObj.meta_items.join(" ") : "";
    const kpssFree = Boolean(formObj?.inferred_is_kpss_free) || /kpss\s*(?:şartsız|aranmıyor)/i.test(`${effSub} ${metaJoined} ${formObj?.kpss_text || ""}`);
    const isUpcoming = Boolean(formObj?.is_upcoming);

    const category = _detectVoiceoverCategory(cleanTitle, cleanSub, isNews, isUpcoming, kpssFree);
    const hooks = _VOICEOVER_HOOKS[category] || _VOICEOVER_HOOKS.job_general;
    const outros = _VOICEOVER_OUTROS[plat][isNews ? "news" : "job"];
    const vOff = variantOffset !== null && variantOffset !== undefined ? Number(variantOffset) || 0 : (Number(SS.voiceHookVariant) || 0);
    const seedVal = (_stableHash32(`${cleanTitle}|${cleanSub}`) + vOff) >>> 0;
    const hook = hooks[seedVal % hooks.length];
    const outro = outros[seedVal % outros.length];

    if (isNews) {
      const head = _trimTurkishSentenceSafe((cleanTitle || cleanSub || "Önemli kamu gündemi gelişmesi").replace(/[.!?]+$/, ""), 110);
      return `${hook} ${head}. ${outro}`;
    }

    let inst = cleanTitle.replace(/\b(Rektörlüğü|Rektörlüğünden|Başkanlığından|Bakanlığından|Müdürlüğünden)$/i, "").trim();
    inst = inst || cleanTitle || "Kamu kurumu";
    let subCore = cleanSub
      .replace(/\b(başvuruları\s+başladı|başladı|yakında|başlıyor|resmen\s+açıldı)\b!?/gi, "")
      .replace(/^[\s\-–—:,]+|[\s\-–—:,]+$/g, "");
    if (!subCore || trLower(subCore) === trLower(inst)) subCore = "personel alımı";
    else if (!/alım|ilan/i.test(subCore)) subCore = `${subCore} alımı`;
    if (trLower(subCore).startsWith(trLower(inst))) {
      const escInst = inst.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      subCore = subCore.replace(new RegExp("^" + escInst + "[\\s\\-–—:,]*", "i"), "").trim() || "personel alımı";
    }
    subCore = _trimTurkishSentenceSafe(subCore, 88) || "personel alımı";
    const kpssNote = (kpssFree && category !== "job_kpss_free") ? "KPSS şartı aranmıyor. " : "";

    if (isUpcoming) {
      const st = _naturalizeTurkishForTtsClient(formObj?.start_short_tr || formObj?.start_date_str || "");
      if (st) {
        return `${hook} ${inst}, ${subCore} başvuruları ${st} tarihinde başlıyor. ${kpssNote}${outro}`;
      }
      return `${hook} ${inst}, ${subCore} başvuru takvimi açıklandı. ${kpssNote}${outro}`;
    }
    return `${hook} ${inst}, ${subCore} başvuruları başladı. ${kpssNote}${outro}`;
  }

  /* =====================================================================
     REELS MÜZİK KÜTÜPHANESİ (6 TELİFSİZ + ÖZEL TELİFSİZ/TELİFLİ YÜKLEME)
     ===================================================================== */
  function _rebuildMusicCatalog() {
    const builtins = (SS.baseMusicTracks || []).map((t) => ({
      id: t.id,
      title: t.title,
      artist: t.artist || "KPR Stüdyo",
      license_type: t.license_type || "royalty_free",
      license_label: t.license_label || "Telifsiz",
      mood: t.mood || "",
      url: t.url || `/assets/audio/library/${t.id}.mp3`,
      builtin: true
    }));
    const customs = (SS.customMusicTracks || []).map((m) => ({
      id: m.track_key,
      dbId: m.id,
      title: m.title,
      artist: m.artist || "Özel Kütüphane",
      license_type: m.license_type || "royalty_free",
      license_label: m.license_type === "licensed" ? "Telifli" : "Telifsiz",
      mood: m.mood || "Özel",
      url: m.audio_data_uri || m.audio_url || "",
      builtin: false
    }));
    SS.musicCatalog = [...builtins, ...customs];
    renderMusicSelectors();
  }

  function renderMusicSelectors() {
    const sel = document.getElementById("ss-reels-music-sel");
    if (sel) {
      const builtins = SS.musicCatalog.filter((x) => x.builtin);
      const customs = SS.musicCatalog.filter((x) => !x.builtin);
      let html = '<option value="auto">✨ Otomatik (İlan: Prestij / Haber: Nabız)</option>';
      if (builtins.length) {
        html += '<optgroup label="🟢 Dahili Telifsiz Kütüphane (6 Parça)">';
        builtins.forEach((t) => {
          html += `<option value="${escHtml(t.id)}">🟢 ${escHtml(t.title)} — ${escHtml(t.mood)}</option>`;
        });
        html += "</optgroup>";
      }
      if (customs.length) {
        html += '<optgroup label="🎵 Özel Kütüphanem (Telifsiz / Telifli)">';
        customs.forEach((t) => {
          const icon = t.license_type === "licensed" ? "🟡 [Telifli]" : "🟢 [Telifsiz]";
          html += `<option value="${escHtml(t.id)}">${icon} ${escHtml(t.title)}</option>`;
        });
        html += "</optgroup>";
      }
      sel.innerHTML = html;
      sel.value = SS.reelsMusicId || "auto";
      if (!sel.value) sel.value = "auto";
    }

    const listEl = document.getElementById("ss-custom-music-list");
    if (listEl) {
      const customs = SS.musicCatalog.filter((x) => !x.builtin);
      if (!customs.length) {
        listEl.innerHTML = '<div style="font-size:11px;color:var(--text-3);">Henüz özel müzik eklenmedi. Yukarıdan telifsiz veya telifli kendi parçanızı ekleyebilirsiniz.</div>';
      } else {
        listEl.innerHTML = customs
          .map((t) => {
            const badge = t.license_type === "licensed"
              ? '<span class="badge badge-warn" style="font-size:10px;padding:1px 6px;">Telifli</span>'
              : '<span class="badge badge-ok" style="font-size:10px;padding:1px 6px;">Telifsiz</span>';
            return (
              `<div style="display:flex;align-items:center;justify-content:space-between;gap:8px;padding:6px 8px;border:1px solid var(--border);border-radius:7px;background:var(--surface-2);">` +
                `<div style="display:flex;align-items:center;gap:6px;min-width:0;">${badge}<span style="font-size:11.5px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${escHtml(t.title)}</span></div>` +
                `<div style="display:flex;gap:4px;flex-shrink:0;">` +
                  `<button type="button" class="btn-outline btn-sm" style="font-size:10.5px;padding:2px 7px;" onclick="window.KPRSocialStudio?.previewCustomMusicTrack('${escHtml(t.id)}')">▶ Dinle</button>` +
                  `<button type="button" class="btn-outline btn-sm" style="font-size:10.5px;padding:2px 7px;color:#FCA5A5;" onclick="window.KPRSocialStudio?.deleteCustomMusic(${Number(t.dbId)})">Sil</button>` +
                `</div>` +
              `</div>`
            );
          })
          .join("");
      }
    }
  }

  async function loadCustomMusic() {
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) return;
    try {
      const items = await root.KPRFirebase.patronCallRpc("rpc_patron_music_list");
      SS.customMusicTracks = Array.isArray(items) ? items : [];
      _rebuildMusicCatalog();
    } catch (e) {
      console.debug("loadCustomMusic:", e);
    }
  }

  function toggleMusicUploadPanel(forceState) {
    const p = document.getElementById("ss-music-upload-panel");
    if (!p) return;
    const next = typeof forceState === "boolean" ? forceState : p.style.display === "none";
    p.style.display = next ? "block" : "none";
    if (next) renderMusicSelectors();
  }

  function onMusicFileSelected(inp) {
    const file = inp?.files?.[0];
    const st = document.getElementById("ss-mup-status");
    SS._musicPendingDataUri = "";
    if (!file) return;
    if (file.size > 3 * 1024 * 1024) {
      if (st) st.textContent = "⚠️ Dosya 3 MB sınırını aşıyor. Lütfen 15–30 sn kırpılmış bir MP3/M4A seçin veya URL girin.";
      inp.value = "";
      return;
    }
    const titleInp = document.getElementById("ss-mup-title");
    if (titleInp && !titleInp.value.trim()) {
      titleInp.value = file.name.replace(/\.[^.]+$/, "").slice(0, 60);
    }
    const reader = new FileReader();
    reader.onload = () => {
      SS._musicPendingDataUri = String(reader.result || "");
      if (st) st.textContent = `✓ Hazır: ${file.name} (${(file.size / 1024).toFixed(0)} KB) — Kaydet'e basın.`;
    };
    reader.onerror = () => {
      if (st) st.textContent = "❌ Dosya okunamadı.";
    };
    reader.readAsDataURL(file);
  }

  async function saveCustomMusicTrack() {
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) {
      toast("Müzik eklemek için Yönetici Google oturumunuzu bağlayın.");
      return;
    }
    const title = (document.getElementById("ss-mup-title")?.value || "").trim();
    const license = document.getElementById("ss-mup-license")?.value || "royalty_free";
    const url = (document.getElementById("ss-mup-url")?.value || "").trim();
    const dataUri = SS._musicPendingDataUri || "";
    const st = document.getElementById("ss-mup-status");
    if (title.length < 2) {
      toast("Lütfen parça adını yazın.");
      return;
    }
    if (!dataUri && !url) {
      toast("Ses dosyası seçin veya doğrudan MP3 URL girin.");
      return;
    }
    const btn = document.getElementById("ss-mup-save-btn");
    if (btn) btn.disabled = true;
    if (st) st.textContent = "Kütüphaneye kaydediliyor...";
    try {
      const res = await root.KPRFirebase.patronCallRpc("rpc_patron_music_add", {
        p_item: {
          title,
          artist: license === "licensed" ? "Özel (Telifli)" : "Özel (Telifsiz)",
          license_type: license,
          mood: "custom",
          duration_sec: 15,
          audio_url: url,
          audio_data_uri: dataUri
        }
      });
      SS._musicPendingDataUri = "";
      ["ss-mup-title", "ss-mup-url", "ss-mup-file"].forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.value = "";
      });
      await loadCustomMusic();
      if (res?.track_key) {
        SS.reelsMusicId = res.track_key;
        const sel = document.getElementById("ss-reels-music-sel");
        if (sel) sel.value = res.track_key;
      }
      if (st) st.textContent = "✅ Parça kütüphaneye eklendi ve seçildi!";
      toast(`🎵 "${title}" müzik kütüphanesine eklendi ✓`);
    } catch (e) {
      if (st) st.textContent = "❌ Kayıt hatası: " + e.message;
      toast("Müzik kayıt hatası: " + e.message);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  async function deleteCustomMusic(dbId) {
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) return;
    if (!confirm("Bu özel müzik parçasını kütüphaneden silmek istiyor musunuz?")) return;
    try {
      await root.KPRFirebase.patronCallRpc("rpc_patron_music_delete", { p_music_id: Number(dbId) });
      await loadCustomMusic();
      toast("Özel müzik silindi ✓");
    } catch (e) {
      toast("Silme hatası: " + e.message);
    }
  }

  function previewCustomMusicTrack(trackId) {
    const tr = SS.musicCatalog.find((x) => x.id === trackId);
    if (!tr || !tr.url) return;
    if (SS._musicPreviewEl) {
      try { SS._musicPreviewEl.pause(); } catch (_) {}
      SS._musicPreviewEl = null;
    }
    const a = new Audio(tr.url);
    a.volume = Math.max(0.1, Math.min(0.6, Number(SS.reelsMusicVolume) || 0.2));
    SS._musicPreviewEl = a;
    a.play().catch(() => toast("Tarayıcı ses oynatmayı engelledi."));
    setTimeout(() => {
      if (SS._musicPreviewEl === a) {
        try { a.pause(); } catch (_) {}
      }
    }, 8000);
    toast(`♪ Önizleme çalıyor: ${tr.title}`);
  }

  function _resolveActiveMusicUrl(isNews) {
    const id = SS.reelsMusicId || "auto";
    if (id !== "auto") {
      const hit = SS.musicCatalog.find((x) => x.id === id);
      if (hit && hit.url) return hit.url;
    }
    const defId = isNews ? "breaking_pulse" : "prestige_news";
    const defHit = SS.musicCatalog.find((x) => x.id === defId);
    return defHit?.url || `/assets/audio/library/${defId}.mp3`;
  }

  function _syncReelsAudioPanelInputs() {
    const mSel = document.getElementById("ss-reels-music-sel");
    if (mSel) mSel.value = SS.reelsMusicId || "auto";
    const vInp = document.getElementById("ss-reels-vol-inp");
    const vPct = Math.round(Math.max(4, Math.min(45, (Number(SS.reelsMusicVolume) || 0.16) * 100)));
    if (vInp) vInp.value = String(vPct);
    const vLbl = document.getElementById("ss-reels-vol-lbl");
    if (vLbl) {
      const tag = vPct <= 14 ? "Çok Kısık" : (vPct <= 22 ? "Kısık Fon" : "Orta");
      vLbl.textContent = `%${vPct} (${tag})`;
    }
    const voChk = document.getElementById("ss-reels-vo-enabled");
    if (voChk) voChk.checked = Boolean(SS.reelsVoiceEnabled);
    const voSel = document.getElementById("ss-reels-vo-voice");
    if (voSel) voSel.value = SS.reelsVoiceId || "tr-TR-EmelNeural";
    const bridgeInp = document.getElementById("ss-tts-bridge-url");
    if (bridgeInp) {
      try {
        let savedB = localStorage.getItem("kpr_tts_bridge_url");
        if (!savedB || /^https?:\/\/(127\.0\.0\.1|localhost):8787/i.test(savedB)) {
          savedB = DEFAULT_CLOUD_TTS_URL;
          localStorage.setItem("kpr_tts_bridge_url", savedB);
        }
        bridgeInp.value = savedB;
      } catch (_) {}
    }
    const voTxt = document.getElementById("ss-reels-vo-text");
    if (voTxt && !SS.reelsVoiceManual) {
      SS.reelsVoiceText = _buildClientVoiceoverScript(SS.form);
      voTxt.value = SS.reelsVoiceText;
    } else if (voTxt && voTxt.value !== SS.reelsVoiceText) {
      voTxt.value = SS.reelsVoiceText || "";
    }
    const stSel = document.getElementById("ss-reels-style-sel");
    if (stSel) stSel.value = SS.reelsStyle || "auto";
    const rCamSel = document.getElementById("ss-reels-cam-sel");
    if (rCamSel) rCamSel.value = SS.reelsCameraMode || "gimbal_orbit";
    const rSfxSel = document.getElementById("ss-reels-sfx-sel");
    if (rSfxSel) rSfxSel.value = SS.reelsSfxPreset || "soft";
    const subChk = document.getElementById("ss-reels-subtitles-chk");
    if (subChk) subChk.checked = Boolean(SS.reelsSubtitles !== false);
    const szChk = document.getElementById("ss-reels-safezone-chk");
    if (szChk) szChk.checked = Boolean(SS.reelsSafeZone);

    const legacyShortsThemes = ["soft_pearl", "aurora_mist", "emerald_civic", "warm_sand"];
    if (legacyShortsThemes.includes(String(SS.shortsTheme || ""))) SS.shortsTheme = "auto";
    const shThSel = document.getElementById("ss-shorts-theme-sel");
    if (shThSel) shThSel.value = SS.shortsTheme || "auto";
    const shCamSel = document.getElementById("ss-shorts-cam-sel");
    if (shCamSel) shCamSel.value = SS.shortsCameraMode || "gimbal_orbit";
    const shSfxSel = document.getElementById("ss-shorts-sfx-sel");
    if (shSfxSel) shSfxSel.value = SS.shortsSfxPreset || "soft";
    const shSubChk = document.getElementById("ss-shorts-subtitles-chk");
    if (shSubChk) shSubChk.checked = Boolean(SS.shortsSubtitles !== false);
    const shSzChk = document.getElementById("ss-shorts-safezone-chk");
    if (shSzChk) shSzChk.checked = Boolean(SS.shortsSafeZone !== false);
    _updateBgVideoBadgeAndList();
  }

  function onReelsStyleChange() {
    const stSel = document.getElementById("ss-reels-style-sel");
    if (stSel) SS.reelsStyle = stSel.value || "auto";
    const rCamSel = document.getElementById("ss-reels-cam-sel");
    if (rCamSel) SS.reelsCameraMode = rCamSel.value || "gimbal_orbit";
    const rSfxSel = document.getElementById("ss-reels-sfx-sel");
    if (rSfxSel) SS.reelsSfxPreset = rSfxSel.value || "soft";
    const subChk = document.getElementById("ss-reels-subtitles-chk");
    if (subChk) SS.reelsSubtitles = Boolean(subChk.checked);
    const szChk = document.getElementById("ss-reels-safezone-chk");
    if (szChk) SS.reelsSafeZone = Boolean(szChk.checked);
    SS.config.reels_style = SS.reelsStyle;
    SS.config.reels_camera_mode = SS.reelsCameraMode;
    SS.config.reels_subtitles = SS.reelsSubtitles;
    _saveReelsPrefsToLocal();
    if (SS.previewMode === "reels" && SS._reelsRenderState) {
      SS._reelsRenderState.style = SS.reelsStyle;
      SS._reelsRenderState.cameraMode = SS.reelsCameraMode;
      SS._reelsRenderState.showSubtitles = SS.reelsSubtitles;
      SS._reelsRenderState.showSafeZone = SS.reelsSafeZone;
      _paintReelsCanvasAt(SS.reelsElapsed);
    } else if (SS.previewMode === "reels") {
      renderLivePreview();
    }
  }

  function onShortsStyleChange() {
    const thSel = document.getElementById("ss-shorts-theme-sel");
    if (thSel) SS.shortsTheme = thSel.value || "auto";
    const camSel = document.getElementById("ss-shorts-cam-sel");
    if (camSel) SS.shortsCameraMode = camSel.value || "gimbal_orbit";
    const sfxSel = document.getElementById("ss-shorts-sfx-sel");
    if (sfxSel) SS.shortsSfxPreset = sfxSel.value || "soft";
    const subChk = document.getElementById("ss-shorts-subtitles-chk");
    if (subChk) SS.shortsSubtitles = Boolean(subChk.checked);
    const szChk = document.getElementById("ss-shorts-safezone-chk");
    if (szChk) SS.shortsSafeZone = Boolean(szChk.checked);
    _saveShortsPrefsToLocal();
    if (SS.previewMode === "shorts" && SS._reelsRenderState) {
      SS._reelsRenderState.theme = SS.shortsTheme;
      SS._reelsRenderState.cameraMode = SS.shortsCameraMode;
      SS._reelsRenderState.showSubtitles = SS.shortsSubtitles;
      SS._reelsRenderState.showSafeZone = SS.shortsSafeZone;
      _paintReelsCanvasAt(SS.reelsElapsed);
    } else if (SS.previewMode === "shorts") {
      renderLivePreview();
    }
  }

  /* ---- Hibrit Arka Plan Video Klibi (IndexedDB: kpr_video_clips_v1) ---- */
  function _openVideoClipDb() {
    return new Promise((resolve, reject) => {
      if (typeof indexedDB === "undefined") { reject(new Error("IndexedDB desteklenmiyor")); return; }
      const req = indexedDB.open("kpr_video_clips_v1", 1);
      req.onupgradeneeded = (ev) => {
        const db = ev.target.result;
        if (!db.objectStoreNames.contains("clips")) {
          db.createObjectStore("clips", { keyPath: "themeKey" });
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error || new Error("IndexedDB açılamadı"));
    });
  }

  async function _idbSaveVideoClip(themeKey, label, blob) {
    const db = await _openVideoClipDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction("clips", "readwrite");
      tx.objectStore("clips").put({ themeKey, label, blob, savedAt: Date.now(), sizeKb: Math.round((blob.size || 0) / 102.4) / 10 });
      tx.oncomplete = () => { db.close(); resolve(true); };
      tx.onerror = () => { db.close(); reject(tx.error || new Error("Klip kaydedilemedi")); };
    });
  }

  async function _idbListVideoClips() {
    const db = await _openVideoClipDb();
    return new Promise((resolve) => {
      const tx = db.transaction("clips", "readonly");
      const req = tx.objectStore("clips").getAll();
      req.onsuccess = () => { db.close(); resolve(Array.isArray(req.result) ? req.result : []); };
      req.onerror = () => { db.close(); resolve([]); };
    });
  }

  async function _idbDeleteVideoClip(themeKey) {
    const db = await _openVideoClipDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction("clips", "readwrite");
      tx.objectStore("clips").delete(themeKey);
      tx.oncomplete = () => { db.close(); resolve(true); };
      tx.onerror = () => { db.close(); reject(tx.error || new Error("Klip silinemedi")); };
    });
  }

  function _attachActiveVideoBlob(blob, label) {
    if (SS.activeBgVideoUrl) {
      try { URL.revokeObjectURL(SS.activeBgVideoUrl); } catch (_) {}
    }
    if (SS.activeBgVideoEl) {
      try { SS.activeBgVideoEl.pause(); SS.activeBgVideoEl.removeAttribute("src"); SS.activeBgVideoEl.load(); } catch (_) {}
      SS.activeBgVideoEl = null;
    }
    if (!blob) {
      SS.activeBgVideoUrl = "";
      SS.activeBgVideoLabel = "";
      SS.activeBgVideoBlob = null;
      if (SS._reelsRenderState) SS._reelsRenderState.bgVideoEl = null;
      _updateBgVideoBadgeAndList();
      _paintReelsCanvasAt(SS.reelsElapsed);
      return;
    }
    const url = URL.createObjectURL(blob);
    const v = document.createElement("video");
    v.muted = true;
    v.loop = true;
    v.playsInline = true;
    v.preload = "auto";
    v.onloadeddata = () => {
      if (SS.activeBgVideoUrl !== url) return;
      SS.activeBgVideoEl = v;
      if (SS._reelsRenderState) SS._reelsRenderState.bgVideoEl = v;
      _paintReelsCanvasAt(SS.reelsElapsed);
    };
    v.src = url;
    SS.activeBgVideoUrl = url;
    SS.activeBgVideoLabel = label || "video_clip.mp4";
    SS.activeBgVideoBlob = blob;
    _updateBgVideoBadgeAndList();
  }

  function _updateBgVideoBadgeAndList() {
    const badge = document.getElementById("ss-bg-video-badge");
    if (badge) {
      if (SS.activeBgVideoUrl && SS.activeBgVideoLabel) {
        badge.textContent = `🎞️ Video Klip Aktif: ${SS.activeBgVideoLabel}`;
        badge.style.color = "#34D399";
      } else {
        badge.textContent = "📷 Fotoğraf 2.5D Kamera Modu";
        badge.style.color = "#F5B82E";
      }
    }
    const listEl = document.getElementById("ss-bg-video-list");
    if (!listEl) return;
    if (!SS._videoClipsLoaded) {
      SS._videoClipsLoaded = true;
      _idbListVideoClips().then((rows) => {
        SS._savedVideoClips = rows;
        _updateBgVideoBadgeAndList();
      }).catch(() => {});
      return;
    }
    const rows = SS._savedVideoClips || [];
    if (!rows.length) {
      listEl.innerHTML = '<span>Henüz temaya kayıtlı video klibi yok.</span>';
      return;
    }
    listEl.innerHTML = rows.map((r) => {
      const tk = escHtml(r.themeKey || "genel");
      const lbl = escHtml((r.label || tk).slice(0, 22));
      return (
        `<span style="display:inline-flex;align-items:center;gap:4px;padding:2px 7px;border-radius:99px;background:rgba(255,255,255,0.08);border:1px solid var(--border);">` +
          `<button type="button" style="background:none;border:none;color:var(--text);font-size:10.5px;cursor:pointer;padding:0;" onclick="window.KPRSocialStudio?.selectSavedVideoClip('${tk}')">🎞️ ${tk} (${lbl})</button>` +
          `<button type="button" title="Sil" style="background:none;border:none;color:#FCA5A5;font-size:10.5px;cursor:pointer;padding:0 2px;" onclick="window.KPRSocialStudio?.deleteSavedVideoClip('${tk}')">✕</button>` +
        `</span>`
      );
    }).join("");
  }

  function onBgVideoFileSelected(inputEl) {
    const file = inputEl && inputEl.files && inputEl.files[0];
    if (!file) return;
    if (!/^video\/(mp4|webm)/i.test(file.type || "") && !/\.(mp4|webm)$/i.test(file.name || "")) {
      toast("Lütfen MP4 veya WebM formatında kısa dikey video seçin.");
      return;
    }
    if (file.size > 25 * 1024 * 1024) {
      toast("Video klibi 25 MB'dan küçük olmalıdır (4–15 sn önerilir).");
      return;
    }
    SS._bgVideoManual = true;
    SS._autoClipTheme = "";
    _attachActiveVideoBlob(file, file.name);
    toast(`🎞️ "${file.name}" bu gönderi için bağlandı. İsterseniz "Temaya Kaydet"e basın.`);
  }

  async function saveBgVideoToTheme() {
    if (!SS.activeBgVideoBlob) {
      toast("Önce bir MP4/WebM video klibi seçin.");
      return;
    }
    const themeKey = String(SS.form.photo_theme || (SS.form.template_type === "son_dakika_bulten" ? "sinav_kpss" : "kamu_resmi")).trim() || "kamu_resmi";
    try {
      await _idbSaveVideoClip(themeKey, SS.activeBgVideoLabel || `${themeKey}.mp4`, SS.activeBgVideoBlob);
      SS._savedVideoClips = await _idbListVideoClips();
      SS._bgVideoManual = false;
      SS._autoClipTheme = themeKey;
      _updateBgVideoBadgeAndList();
      toast(`💾 Klip "${themeKey}" temasına kaydedildi ✓`);
    } catch (err) {
      toast("Klip kaydedilemedi: " + (err && err.message ? err.message : String(err)));
    }
  }

  function clearBgVideoClip() {
    const inp = document.getElementById("ss-bg-video-file");
    if (inp) inp.value = "";
    SS._bgVideoManual = true;
    SS._autoClipTheme = "";
    _attachActiveVideoBlob(null, "");
    toast("📷 Fotoğraf 2.5D sinematik kamera moduna dönüldü.");
  }

  function selectSavedVideoClip(themeKey) {
    const hit = (SS._savedVideoClips || []).find((r) => r.themeKey === themeKey);
    if (!hit || !hit.blob) return;
    SS._bgVideoManual = true;
    SS._autoClipTheme = themeKey;
    _attachActiveVideoBlob(hit.blob, hit.label || `${themeKey}.mp4`);
    toast(`🎞️ "${themeKey}" tema klibi aktif edildi.`);
  }

  async function deleteSavedVideoClip(themeKey) {
    try {
      await _idbDeleteVideoClip(themeKey);
      SS._savedVideoClips = await _idbListVideoClips();
      if (SS._autoClipTheme === themeKey) {
        SS._autoClipTheme = "";
        SS._bgVideoManual = false;
        _attachActiveVideoBlob(null, "");
      }
      _updateBgVideoBadgeAndList();
      toast(`"${themeKey}" tema klibi silindi.`);
    } catch (_) {}
  }

  function _syncAutoThemeVideoClip(themeKey) {
    if (SS._bgVideoManual) return;
    const key = String(themeKey || (SS.form.template_type === "son_dakika_bulten" ? "sinav_kpss" : "kamu_resmi")).trim() || "kamu_resmi";
    if (!SS._videoClipsLoaded) {
      SS._videoClipsLoaded = true;
      _idbListVideoClips().then((rows) => {
        SS._savedVideoClips = rows;
        _updateBgVideoBadgeAndList();
        if (!SS._bgVideoManual) _syncAutoThemeVideoClip(key);
      }).catch(() => {});
      return;
    }
    const hit = (SS._savedVideoClips || []).find((r) => r.themeKey === key && r.blob);
    if (hit) {
      if (SS._autoClipTheme !== key || !SS.activeBgVideoUrl) {
        SS._autoClipTheme = key;
        _attachActiveVideoBlob(hit.blob, hit.label || `${key}.mp4`);
      }
    } else if (SS._autoClipTheme) {
      SS._autoClipTheme = "";
      _attachActiveVideoBlob(null, "");
    }
  }

  function testShortsSfx(targetMode = null) {
    if (!root.KPRShortsCanvas || typeof root.KPRShortsCanvas.previewSfxSample !== "function") {
      toast("SFX motoru henüz yüklenmedi.");
      return;
    }
    const isReels = targetMode === "reels" || (!targetMode && SS.previewMode === "reels");
    const preset = isReels ? (SS.reelsSfxPreset || "soft") : (SS.shortsSfxPreset || "soft");
    if (preset === "off") {
      toast("Ses efektleri kapalı ('Kapalı'). Önce Yumuşak veya Canlı seçin.");
      return;
    }
    const ok = root.KPRShortsCanvas.previewSfxSample(preset);
    const label = isReels ? "Instagram Reels" : "YouTube Shorts";
    toast(ok ? `🔔 ${label} efekt paketi (${preset === "vivid" ? "Canlı" : "Yumuşak"}) çalınıyor` : "Ses efekti çalınamadı.");
  }

  function onReelsAudioSettingChange() {
    const mSel = document.getElementById("ss-reels-music-sel");
    if (mSel) SS.reelsMusicId = mSel.value || "auto";
    const vInp = document.getElementById("ss-reels-vol-inp");
    if (vInp) SS.reelsMusicVolume = Math.max(0.04, Math.min(0.45, (parseInt(vInp.value, 10) || 16) / 100));
    const voChk = document.getElementById("ss-reels-vo-enabled");
    if (voChk) SS.reelsVoiceEnabled = Boolean(voChk.checked);
    const voSel = document.getElementById("ss-reels-vo-voice");
    if (voSel) SS.reelsVoiceId = voSel.value || "tr-TR-EmelNeural";

    SS.config.reels_music_id = SS.reelsMusicId;
    SS.config.reels_music_volume = SS.reelsMusicVolume;
    SS.config.reels_voice_enabled = SS.reelsVoiceEnabled;
    SS.config.reels_voice_id = SS.reelsVoiceId;

    if (SS.reelsAudioEl && !SS.reelsMuted) {
      SS.reelsAudioEl.volume = SS.reelsMusicVolume;
    }
    _syncReelsAudioPanelInputs();
  }

  function onReelsVoiceTextInput(val) {
    SS.reelsVoiceManual = true;
    SS.reelsVoiceText = String(val || "");
    if (SS._reelsRenderState && root.KPRReelsCanvas && typeof root.KPRReelsCanvas.buildWordPhrases === "function") {
      const dur = Math.max(10, Math.min(18, Number(SS.reelsDuration) || 14));
      SS._reelsRenderState.phrases = root.KPRReelsCanvas.buildWordPhrases(SS.reelsVoiceText, dur);
      _paintReelsCanvasAt(SS.reelsElapsed || 0);
    }
  }

  function cycleReelsVoiceHook() {
    SS.voiceHookVariant = ((Number(SS.voiceHookVariant) || 0) + 1) % 12;
    SS.reelsVoiceManual = false;
    SS.reelsVoiceText = _buildClientVoiceoverScript(SS.form);
    const voTxt = document.getElementById("ss-reels-vo-text");
    if (voTxt) voTxt.value = SS.reelsVoiceText;
    if (SS._reelsRenderState && root.KPRReelsCanvas && typeof root.KPRReelsCanvas.buildWordPhrases === "function") {
      const dur = _activeVideoDuration();
      SS._reelsRenderState.phrases = root.KPRReelsCanvas.buildWordPhrases(SS.reelsVoiceText, dur);
      _paintReelsCanvasAt(SS.reelsElapsed || 0);
    }
    toast("🎲 Yeni viral kanca üretildi ✓");
  }

  function resetReelsVoiceScript() {
    SS.voiceHookVariant = 0;
    SS.reelsVoiceManual = false;
    SS.reelsVoiceText = _buildClientVoiceoverScript(SS.form);
    const voTxt = document.getElementById("ss-reels-vo-text");
    if (voTxt) voTxt.value = SS.reelsVoiceText;
    if (SS._reelsRenderState && root.KPRReelsCanvas && typeof root.KPRReelsCanvas.buildWordPhrases === "function") {
      const dur = _activeVideoDuration();
      SS._reelsRenderState.phrases = root.KPRReelsCanvas.buildWordPhrases(SS.reelsVoiceText, dur);
      _paintReelsCanvasAt(SS.reelsElapsed || 0);
    }
    toast("Doğal spiker metni güncel başlık ve tarihe göre yenilendi ✓");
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
      if (!SS._customStockLoaded) {
        SS._customStockLoaded = true;
        loadCustomStock();
      }
      if (!SS._customMusicLoaded) {
        SS._customMusicLoaded = true;
        loadCustomMusic();
      }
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

  function updateSubTabBadges() {
    const qEl = document.getElementById("ss-sub-badge-queue");
    const pEl = document.getElementById("ss-sub-badge-pool");
    if (qEl) {
      const activeQ = SS.queue.filter((q) => q.status === "pending_approval" || q.status === "approved").length;
      qEl.textContent = String(activeQ || SS.queue.length || 0);
    }
    if (pEl) {
      pEl.textContent = String(SS.jobs.length || 0);
    }
  }

  function setSocialSubTab(key) {
    const valid = ["studio", "pool", "ops", "vault"];
    const target = valid.includes(key) ? key : "studio";
    if (target !== "studio") stopReelsPreview();
    SS.socialSubTab = target;
    document.querySelectorAll("[data-ss-sub]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-ss-sub") === target);
    });
    document.querySelectorAll("[data-ss-subpane]").forEach((pane) => {
      pane.classList.toggle("active", pane.getAttribute("data-ss-subpane") === target);
    });
    if (target === "studio") {
      requestAnimationFrame(() => renderLivePreview());
    } else if (target === "ops") {
      fetchStudioRuns();
    }
  }

  async function init() {
    _loadReelsPrefsFromLocal();
    _loadShortsPrefsFromLocal();
    updateSocialAuthBar();
    _bindExplorerEvents();
    _bindPreviewResize();
    _checkTtsBridgeHealth();
    if (SS.initialized) {
      renderPublishReadiness();
      requestAnimationFrame(() => renderLivePreview());
      await loadQueue();
      await loadCustomStock();
      await loadCustomMusic();
      await fetchStudioRuns();
      return;
    }
    try {
      const ts = Date.now();
      const [logoR, stockR, musicR, jobR, newsR, rawNewsR, shR, nshR] = await Promise.all([
        fetch("/data/institution_logos.json?t=" + ts).catch(() => null),
        fetch("/data/stock_library_manifest.json?t=" + ts).catch(() => null),
        fetch("/data/music_library_manifest.json?t=" + ts).catch(() => null),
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
        SS.baseStockManifest = await stockR.json();
        _rebuildStockCatalog();
      }
      if (musicR && musicR.ok) {
        const md = await musicR.json();
        SS.baseMusicTracks = Array.isArray(md.tracks) ? md.tracks : [];
        _rebuildMusicCatalog();
      }
      if (jobR && jobR.ok) {
        const jd = await jobR.json();
        const todayIso = _todayIstanbulISO();
        SS.jobs = (jd.jobs || [])
          .filter((j) => {
            if (j.is_cancellation || j.status === "SÜRESİ DOLDU") return false;
            const endIso = String(j.application_end_date || "").slice(0, 10);
            if (endIso && /^\d{4}-\d{2}-\d{2}$/.test(endIso) && endIso < todayIso) return false;
            return true;
          })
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
      // Telegram "Panelde Aç & Yayınla" derin bağlantısı (?pick=job:1751 veya ?pick=news:slug)
      let pickedFromUrl = false;
      try {
        const pickParam = new URLSearchParams(window.location.search).get("pick") || "";
        if (pickParam && pickParam.includes(":")) {
          const [pTyp, ...pRest] = pickParam.split(":");
          const pId = pRest.join(":");
          if (pTyp === "job") {
            const jf = SS.jobs.find((j) => String(j.id) === pId);
            if (jf) {
              applyJobToStudio(jf);
              const candSel = document.getElementById("ss-candidate-sel");
              if (candSel) candSel.value = "job:" + jf.id;
              pickedFromUrl = true;
              toast("🤖 Telegram önerisi stüdyoya yüklendi — tek tıkla yayınlayabilirsiniz ✓");
            }
          } else if (pTyp === "news") {
            const nf = SS.news.find((n) => String(n.slug || n.id) === pId);
            if (nf) {
              applyNewsToStudio(nf, false);
              const candSel = document.getElementById("ss-candidate-sel");
              if (candSel) candSel.value = "news:" + (nf.slug || nf.id);
              pickedFromUrl = true;
              toast("🤖 Telegram haber önerisi stüdyoya yüklendi ✓");
            }
          }
        }
      } catch (_) {}

      SS._pickedFromUrl = pickedFromUrl;
      if (!pickedFromUrl && SS.jobs.length) {
        applyJobToStudio(SS.jobs[0]);
        const candSel = document.getElementById("ss-candidate-sel");
        if (candSel) candSel.value = "job:" + SS.jobs[0].id;
      } else if (!pickedFromUrl) {
        syncFormToInputs();
        renderLivePreview();
      }
      renderLogosShowcase();
      renderKpiStrip();
      renderPublishReadiness();
      updateSubTabBadges();
      populateExplorerSourceFilter();
      renderExplorer();
      renderHealthTables();
      await loadQueue();
      await loadCustomStock();
      await fetchStudioRuns();
      requestAnimationFrame(() => renderLivePreview());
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

  function matchStockThemeClient(institution, title, position, category, itemType = "job") {
    const themes = (SS.stockManifest && SS.stockManifest.themes) || {};
    const defKey = (SS.stockManifest && SS.stockManifest.default_theme) || "kamu_resmi";
    const instL = trLower(institution || "");
    const titleL = trLower(title || "");
    const posL = trLower(position || "");
    const catL = trLower(category || "");

    let bestKey = "";
    let bestScore = 0;

    Object.entries(themes).forEach(([tKey, tObj]) => {
      const imgs = tObj.images || [];
      if (!imgs.length) return;
      const kws = tObj.keywords || [];
      const prio = Number(tObj.priority || 50);
      let score = 0;
      for (const kw of kws) {
        const kwL = trLower(kw).trim();
        if (!kwL) continue;
        let hit = false;
        if (instL.includes(kwL)) { score += 36 + kwL.length; hit = true; }
        if (titleL.includes(kwL)) { score += 24 + kwL.length; hit = true; }
        if (posL.includes(kwL)) { score += 18 + kwL.length; hit = true; }
        if (catL.includes(kwL)) { score += 12; hit = true; }
        if (hit) score += Math.floor(prio / 10);
      }
      if (score > bestScore) {
        bestScore = score;
        bestKey = tKey;
      }
    });

    if (!bestKey) {
      if (itemType === "news" && themes.sinav_kpss?.images?.length) bestKey = "sinav_kpss";
      else if (themes[defKey]?.images?.length) bestKey = defKey;
      else bestKey = Object.keys(themes).find((k) => (themes[k].images || []).length) || "";
    }
    const chosen = themes[bestKey];
    const url = chosen && chosen.images && chosen.images[0] ? chosen.images[0].url : "";
    return {
      theme: bestKey,
      url,
      label: chosen ? (chosen.label || bestKey) : "T.C. Bakanlık & Resmi Kurum"
    };
  }

  function _rebuildStockCatalog() {
    const base = SS.baseStockManifest ? JSON.parse(JSON.stringify(SS.baseStockManifest)) : { themes: {}, default_theme: "kamu_resmi" };
    const themes = base.themes || (base.themes = {});
    const customs = Array.isArray(SS.customStock) ? SS.customStock : [];

    customs.forEach((c) => {
      const tKey = c.theme_key || "kamu_resmi";
      if (!themes[tKey]) {
        themes[tKey] = {
          label: c.theme_label || tKey,
          priority: 88,
          keywords: Array.isArray(c.keywords) ? c.keywords.slice() : [],
          count: 0,
          images: []
        };
      } else if (Array.isArray(c.keywords)) {
        const ex = new Set((themes[tKey].keywords || []).map((k) => trLower(k)));
        c.keywords.forEach((kw) => {
          if (kw && !ex.has(trLower(kw))) {
            themes[tKey].keywords = themes[tKey].keywords || [];
            themes[tKey].keywords.push(kw);
            ex.add(trLower(kw));
          }
        });
      }
      themes[tKey].images = themes[tKey].images || [];
      themes[tKey].images.push({
        file: `custom_${c.id}.webp`,
        url: `custom:${c.id}`,
        previewSrc: c.image_data_uri,
        label: c.label || "Özel Görsel",
        source: "custom_db",
        customId: c.id,
        size_kb: Number(c.size_kb || 0)
      });
      themes[tKey].count = themes[tKey].images.length;
    });

    SS.stockManifest = base;
    const flat = [];
    Object.entries(themes).forEach(([tKey, tVal]) => {
      (tVal.images || []).forEach((img) => {
        flat.push({
          theme: tKey,
          themeLabel: tVal.label || tKey,
          url: img.url,
          previewSrc: img.previewSrc || img.url,
          label: img.label || img.file,
          customId: img.customId || null
        });
      });
    });
    SS.stockList = flat;

    const stockSel = document.getElementById("ss-photo-sel");
    if (stockSel) {
      const prev = stockSel.value;
      stockSel.innerHTML =
        '<option value="">✨ Otomatik Anahtar Kelime Eşleştirme (Önerilen)</option>' +
        SS.stockList
          .map((s) => `<option value="${escHtml(s.url)}">${s.customId ? "⭐ " : ""}${escHtml(s.themeLabel)} — ${escHtml(s.label)}</option>`)
          .join("");
      if (prev) stockSel.value = prev;
    }

    const upThemeSel = document.getElementById("ss-up-theme-sel");
    if (upThemeSel) {
      const curT = upThemeSel.value;
      upThemeSel.innerHTML =
        Object.entries(themes)
          .map(([k, v]) => `<option value="${escHtml(k)}">${escHtml(v.label || k)}</option>`)
          .join("") +
        '<option value="__NEW__">+ Yeni Tema Oluştur...</option>';
      if (curT) upThemeSel.value = curT;
    }

    renderStockGallery();
  }

  function resolveStockPreviewSrc(photoUrl) {
    const u = String(photoUrl || "").trim();
    if (!u) return "/assets/img/stock_library/kamu_resmi/kamu_resmi_01.webp";
    if (u.startsWith("data:image/")) return u;
    const item = SS.stockList.find((x) => x.url === u);
    if (item && item.previewSrc) return item.previewSrc;
    return safeUrl(u) || "/assets/img/stock_library/kamu_resmi/kamu_resmi_01.webp";
  }

  async function loadCustomStock() {
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) return;
    try {
      const res = await root.KPRFirebase.patronCallRpc("rpc_patron_stock_list", {});
      SS.customStock = Array.isArray(res?.items) ? res.items : [];
      _rebuildStockCatalog();
    } catch (e) {
      console.warn("Custom stock load skipped:", e.message);
    }
  }

  function toggleStockUploadPanel(forceState) {
    const p = document.getElementById("ss-stock-upload-panel");
    if (!p) return;
    const show = typeof forceState === "boolean" ? forceState : (p.style.display === "none");
    p.style.display = show ? "block" : "none";
    if (show && SS.form.photo_theme) {
      const sel = document.getElementById("ss-up-theme-sel");
      if (sel && Array.from(sel.options).some((o) => o.value === SS.form.photo_theme)) {
        sel.value = SS.form.photo_theme;
      }
    }
  }

  function onUploadThemeChange(val) {
    const wrap = document.getElementById("ss-up-new-theme-wrap");
    if (wrap) wrap.style.display = val === "__NEW__" ? "block" : "none";
  }

  function onStockFileSelected(inputEl) {
    const file = inputEl && inputEl.files && inputEl.files[0];
    const st = document.getElementById("ss-up-status");
    if (!file) { SS.pendingUpload = null; return; }
    if (!file.type || !file.type.startsWith("image/")) {
      if (st) st.textContent = "❌ Lütfen geçerli bir görsel dosyası (JPG/PNG/WEBP) seçin.";
      SS.pendingUpload = null;
      return;
    }
    if (st) st.textContent = "⏳ 1080×1350 WEBP formatına optimize ediliyor...";
    const reader = new FileReader();
    reader.onload = () => {
      const img = new Image();
      img.onload = () => {
        const c = document.createElement("canvas");
        c.width = 1080;
        c.height = 1350;
        const ctx = c.getContext("2d");
        const scale = Math.max(1080 / img.width, 1350 / img.height);
        const sw = 1080 / scale;
        const sh = 1350 / scale;
        const sx = Math.max(0, (img.width - sw) / 2);
        const sy = Math.max(0, (img.height - sh) * 0.35);
        ctx.drawImage(img, sx, sy, sw, sh, 0, 0, 1080, 1350);

        let q = 0.86;
        let dataUri = c.toDataURL("image/webp", q);
        if (!dataUri.startsWith("data:image/webp")) dataUri = c.toDataURL("image/jpeg", 0.85);
        while (dataUri.length > 680000 && q > 0.52) {
          q -= 0.08;
          dataUri = c.toDataURL("image/webp", q);
        }
        const kb = Math.round((dataUri.length * 0.75) / 1024 * 10) / 10;
        SS.pendingUpload = { dataUri, sizeKb: kb, fileName: file.name };
        const lblInp = document.getElementById("ss-up-label");
        if (lblInp && !lblInp.value.trim()) {
          lblInp.value = file.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ").slice(0, 40);
        }
        if (st) st.textContent = `✅ Hazır: 1080×1350 optimize edildi (~${kb} KB). Kaydet'e basabilirsiniz.`;
      };
      img.onerror = () => {
        if (st) st.textContent = "❌ Görsel okunamadı.";
        SS.pendingUpload = null;
      };
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  }

  async function saveCustomStockImage() {
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) {
      toast("Görsel eklemek için yönetici Google oturumunuzu bağlayın.");
      return;
    }
    if (!SS.pendingUpload || !SS.pendingUpload.dataUri) {
      toast("Önce bir görsel dosyası seçin.");
      return;
    }
    const selVal = document.getElementById("ss-up-theme-sel")?.value || "kamu_resmi";
    let themeKey = selVal;
    let themeLabel = "";
    if (selVal === "__NEW__") {
      themeLabel = (document.getElementById("ss-up-new-theme")?.value || "").trim();
      if (!themeLabel) { toast("Lütfen yeni tema adını girin."); return; }
      themeKey = trLower(themeLabel).replace(/ç/g,"c").replace(/ğ/g,"g").replace(/ı/g,"i").replace(/ö/g,"o").replace(/ş/g,"s").replace(/ü/g,"u").replace(/[^a-z0-9]+/g,"_").replace(/^_+|_+$/g,"") || "ozel_tema";
    } else {
      themeLabel = (SS.stockManifest?.themes?.[themeKey]?.label) || themeKey;
    }
    const label = (document.getElementById("ss-up-label")?.value || "").trim() || themeLabel;
    const kwRaw = (document.getElementById("ss-up-keywords")?.value || "").trim();
    const keywords = kwRaw ? kwRaw.split(",").map((x) => x.trim()).filter(Boolean) : [];

    const btn = document.getElementById("ss-up-save-btn");
    const st = document.getElementById("ss-up-status");
    if (btn) btn.disabled = true;
    if (st) st.textContent = "☁️ Kütüphaneye kaydediliyor...";
    try {
      const saved = await root.KPRFirebase.patronCallRpc("rpc_patron_stock_add", {
        p_item: {
          theme_key: themeKey,
          theme_label: themeLabel,
          label,
          keywords,
          image_data_uri: SS.pendingUpload.dataUri,
          size_kb: SS.pendingUpload.sizeKb
        }
      });
      SS.customStock = [saved, ...(SS.customStock || [])];
      _rebuildStockCatalog();
      SS.pendingUpload = null;
      const fi = document.getElementById("ss-up-file"); if (fi) fi.value = "";
      const li = document.getElementById("ss-up-label"); if (li) li.value = "";
      const ki = document.getElementById("ss-up-keywords"); if (ki) ki.value = "";
      const ni = document.getElementById("ss-up-new-theme"); if (ni) ni.value = "";
      toggleStockUploadPanel(false);
      pickStockPhoto(`custom:${saved.id}`, saved.theme_key);
      toast(`✅ "${label}" kütüphaneye eklendi ve seçildi!`);
    } catch (e) {
      if (st) st.textContent = "❌ Kayıt hatası: " + e.message;
      toast("Görsel kayıt hatası: " + e.message);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  async function deleteCustomStock(stockId, ev) {
    if (ev) { ev.stopPropagation(); ev.preventDefault(); }
    if (!root.KPRFirebase || !root.KPRFirebase.getCurrentUser()) return;
    if (!confirm("Bu özel stok görselini kütüphaneden kalıcı olarak silmek istiyor musunuz?")) return;
    try {
      await root.KPRFirebase.patronCallRpc("rpc_patron_stock_delete", { p_stock_id: Number(stockId) });
      SS.customStock = (SS.customStock || []).filter((x) => Number(x.id) !== Number(stockId));
      if (SS.form.photo_url === `custom:${stockId}`) {
        SS.form.photo_manual = false;
      }
      _rebuildStockCatalog();
      if (!SS.form.photo_manual) resetStockPhotoAuto();
      toast("Özel stok görseli silindi ✓");
    } catch (e) {
      toast("Silme hatası: " + e.message);
    }
  }

  function renderStockGallery() {
    const gal = document.getElementById("ss-stock-gallery");
    const badge = document.getElementById("ss-stock-match-badge");
    const activeUrl = String(SS.form.photo_url || "").trim();
    if (badge) {
      const matchedItem = SS.stockList.find((x) => x.url === activeUrl);
      const lbl = matchedItem ? `${matchedItem.themeLabel}${matchedItem.customId ? " • " + matchedItem.label : ""}` : (SS.form.photo_theme || "Varsayılan Bakanlık");
      badge.textContent = SS.form.photo_manual
        ? `🎨 Manuel Seçim: ${lbl}`
        : `✨ Otomatik Anahtar Kelime Eşleşmesi: ${lbl}`;
    }
    if (!gal) return;
    if (!SS.stockList.length) {
      gal.innerHTML = '<div style="font-size:11px;color:var(--text-3);">Stok kütüphanesi yükleniyor...</div>';
      return;
    }
    gal.innerHTML = SS.stockList
      .map((s) => {
        const isSel = s.url === activeUrl;
        const border = isSel ? "2px solid #f5b82e;box-shadow:0 0 0 2px rgba(245,184,46,0.35);" : "1px solid rgba(255,255,255,0.14);";
        const delBtn = s.customId
          ? `<span title="Özel görseli sil" onclick="window.KPRSocialStudio?.deleteCustomStock(${Number(s.customId)}, event)" style="position:absolute;top:3px;right:3px;width:16px;height:16px;border-radius:50%;background:rgba(220,38,38,0.92);color:#fff;font-size:11px;font-weight:900;display:flex;align-items:center;justify-content:center;line-height:1;z-index:3;">×</span>` +
            `<span style="position:absolute;top:3px;left:3px;padding:1px 4px;border-radius:3px;background:rgba(245,184,46,0.92);color:#090b10;font-size:8px;font-weight:800;z-index:2;">ÖZEL</span>`
          : "";
        return (
          `<button type="button" title="${escHtml(s.themeLabel)} — ${escHtml(s.label)}" ` +
          `onclick="window.KPRSocialStudio?.pickStockPhoto('${escHtml(s.url)}','${escHtml(s.theme)}')" ` +
          `style="position:relative;aspect-ratio:4/5;border-radius:7px;overflow:hidden;padding:0;cursor:pointer;background:#0a0e16;${border}">` +
            delBtn +
            `<img src="${escHtml(s.previewSrc || s.url)}" alt="${escHtml(s.label)}" loading="lazy" style="width:100%;height:100%;object-fit:cover;display:block;">` +
            `<span style="position:absolute;left:0;right:0;bottom:0;padding:3px 4px;font-size:9px;font-weight:700;line-height:1.15;color:#fff;background:linear-gradient(180deg,transparent,rgba(5,7,11,0.92));text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${escHtml(s.customId ? s.label : s.themeLabel.split("&")[0].trim())}</span>` +
          `</button>`
        );
      })
      .join("");
  }

  function pickStockPhoto(url, theme) {
    SS.form.photo_url = url || "";
    SS.form.photo_theme = theme || "";
    SS.form.photo_manual = true;
    const sel = document.getElementById("ss-photo-sel");
    if (sel) sel.value = SS.form.photo_url;
    renderStockGallery();
    renderLivePreview();
    toast("Arka plan görseli güncellendi ✓");
  }

  function onPhotoSelectChange() {
    const sel = document.getElementById("ss-photo-sel");
    const url = sel ? sel.value : "";
    const item = SS.stockList.find((x) => x.url === url);
    if (!url) {
      resetStockPhotoAuto();
      return;
    }
    SS.form.photo_url = url;
    SS.form.photo_theme = item ? item.theme : "";
    SS.form.photo_manual = true;
    renderStockGallery();
    renderLivePreview();
  }

  function resetStockPhotoAuto() {
    const m = matchStockThemeClient(
      SS.form.institution_chip || SS.form.headline,
      SS.form.headline,
      SS.form.subheadline,
      "",
      SS.form.template_type === "son_dakika_bulten" ? "news" : "job"
    );
    SS.form.photo_url = m.url;
    SS.form.photo_theme = m.theme;
    SS.form.photo_manual = false;
    const sel = document.getElementById("ss-photo-sel");
    if (sel) sel.value = m.url;
    renderStockGallery();
    renderLivePreview();
    toast(`Otomatik eşleşmeye dönüldü: ${m.label} ✓`);
  }

  const _ACTIVE_QUEUE_BLOCK_STATUSES = new Set(["published", "approved", "pending_approval", "paused"]);
  const _QUEUE_STATUS_PRIO = { published: 4, approved: 3, pending_approval: 2, paused: 1 };

  function _normDedupKey(s) {
    return trLower(String(s || "")).replace(/[^a-z0-9çğıöşü]+/g, "").slice(0, 40);
  }

  function _getQueueBlockInfo() {
    const jobStatusMap = new Map();
    const newsStatusMap = new Map();
    const blockedJobIds = new Set();
    const blockedJobFingerprints = new Set();
    const blockedNewsKeys = new Set();

    const setHigher = (map, key, q) => {
      if (!key) return;
      const prev = map.get(key);
      const pNew = _QUEUE_STATUS_PRIO[q.status] || 0;
      const pOld = prev ? (_QUEUE_STATUS_PRIO[prev.status] || 0) : -1;
      if (pNew >= pOld) map.set(key, { status: q.status, id: q.id });
    };

    (SS.queue || []).forEach((q) => {
      if (!q || !_ACTIVE_QUEUE_BLOCK_STATUSES.has(q.status)) return;
      const st = String(q.source_type || "").trim().toLowerCase();
      const sid = String(q.source_id || "").trim();
      if (st === "job") {
        if (sid) {
          blockedJobIds.add(sid);
          setHigher(jobStatusMap, sid, q);
        }
        const tKey = _normDedupKey(q.title || q.payload_json?.line1 || "");
        const sKey = _normDedupKey(q.subtitle || q.payload_json?.line2 || "").slice(0, 32);
        if (tKey.length >= 8 && sKey.length >= 4) {
          blockedJobFingerprints.add(`${tKey}|${sKey}`);
        }
      } else if (st === "news" || st === "editorial" || st === "raw_news") {
        if (sid) {
          blockedNewsKeys.add(sid);
          setHigher(newsStatusMap, sid, q);
        }
      }
    });

    return { jobStatusMap, newsStatusMap, blockedJobIds, blockedJobFingerprints, blockedNewsKeys };
  }

  function _isJobBlockedByQueue(j, blockInfo) {
    if (!j || !blockInfo) return { blocked: false, info: null };
    const idStr = String(j.id ?? "");
    if (idStr && blockInfo.blockedJobIds.has(idStr)) {
      return { blocked: true, info: blockInfo.jobStatusMap.get(idStr) || null };
    }
    const instKey = _normDedupKey(j.institution || "");
    const qn = Number(j.total_positions) || 0;
    const subCand = qn > 0 ? `${qn} personel alımı` : String(j.position || j.title || "");
    const subKey = _normDedupKey(subCand).slice(0, 32);
    if (instKey.length >= 8 && subKey.length >= 4 && blockInfo.blockedJobFingerprints.has(`${instKey}|${subKey}`)) {
      return { blocked: true, info: { status: "published", id: 0 } };
    }
    return { blocked: false, info: null };
  }

  function _getJobAgeDays(j, todayIso) {
    const raw = String(j?.created_at || j?.sort_timestamp || "").trim();
    if (!raw) return 30;
    try {
      const dStr = raw.slice(0, 10);
      if (/^\d{4}-\d{2}-\d{2}$/.test(dStr)) {
        const diff = Math.round((new Date(todayIso + "T00:00:00Z") - new Date(dStr + "T00:00:00Z")) / 86400000);
        return Math.max(0, diff);
      }
    } catch (_) {}
    return 30;
  }

  function _rankFreshUnsharedJobs(blockInfo) {
    const todayIso = _todayIstanbulISO();
    const eligible = (SS.jobs || []).filter((j) => {
      if (!j || j.is_cancellation || j.status === "SÜRESİ DOLDU") return false;
      const endIso = String(j.application_end_date || "").slice(0, 10);
      if (endIso && /^\d{4}-\d{2}-\d{2}$/.test(endIso) && endIso < todayIso) return false;
      if (_isJobBlockedByQueue(j, blockInfo).blocked) return false;
      return true;
    });

    return eligible.slice().sort((a, b) => {
      const score = (j) => {
        const age = _getJobAgeDays(j, todayIso);
        const freshBonus = age <= 3 ? 4000 : (age <= 7 ? 2500 : (age <= 14 ? 1000 : 0));
        const quota = Math.min(Number(j.total_positions) || 0, 1500);
        const kpssBonus = j.inferred_is_kpss_free ? 300 : 0;
        return freshBonus + quota + kpssBonus;
      };
      const diff = score(b) - score(a);
      if (diff !== 0) return diff;
      const cmp = _compareNewestFirst(a, b, "job");
      if (cmp !== 0) return cmp;
      return (Number(b.id) || 0) - (Number(a.id) || 0);
    });
  }

  function populateSelectors() {
    const candSel = document.getElementById("ss-candidate-sel");
    if (candSel) {
      const prevVal = candSel.value;
      const blockInfo = _getQueueBlockInfo();
      let opts = '<option value="">— Canlı İlan veya Haber Seçin —</option>';
      const seenJobs = new Set();
      SS.jobs.forEach((j) => {
        const key = String(j.id);
        if (!key || seenJobs.has(key) || seenJobs.size >= 80) return;
        seenJobs.add(key);
        const tag = _shortDateTag(j, "job");
        const q = SHOW_QUOTA_IN_SOCIAL_CARDS ? (Number(j.total_positions) || 0) : 0;
        const qTxt = q > 0 ? ` (${q.toLocaleString("tr-TR")} Kişi)` : "";
        const stInfo = blockInfo.jobStatusMap.get(key);
        const stPrefix = stInfo
          ? (stInfo.status === "published" ? "✅ [YAYINDA] " : "⏳ [KUYRUKTA] ")
          : "";
        opts += `<option value="job:${escHtml(key)}">${stPrefix}[${escHtml(tag)}] ${escHtml(trUpper(j.institution || "").slice(0, 42))}${escHtml(qTxt)}</option>`;
      });
      const seenNews = new Set();
      SS.news.forEach((n) => {
        const key = String(n.slug || n.id);
        if (!key || seenNews.has(key) || seenNews.size >= 30) return;
        seenNews.add(key);
        const tag = _shortDateTag(n, "editorial");
        const stInfo = blockInfo.newsStatusMap.get(key) || (n.id ? blockInfo.newsStatusMap.get(String(n.id)) : null);
        const stPrefix = stInfo
          ? (stInfo.status === "published" ? "✅ [YAYINDA] " : "⏳ [KUYRUKTA] ")
          : "";
        opts += `<option value="news:${escHtml(key)}">${stPrefix}[${escHtml(tag)}] [HABER] ${escHtml((n.headline || "").slice(0, 46))}</option>`;
      });
      candSel.innerHTML = opts;
      if (prevVal) candSel.value = prevVal;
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
        '<option value="">✨ Otomatik Anahtar Kelime Eşleştirme (Önerilen)</option>' +
        SS.stockList
          .map((s) => `<option value="${escHtml(s.url)}">${escHtml(s.themeLabel)}</option>`)
          .join("");
    }
    _rebuildStockCatalog();
  }

  function _defaultStudioOverrides() {
    return {
      line1_manual: "",
      line2_manual: "",
      line3_manual: false,
      date_text: "",
      meta_manual: [null, null, null],
      cue_prefix: "",
      cue_highlight: "",
      source_text: "",
      headline_scale: 1.0,
      bg_pos_y: 20,
      scrim_strength: 1.0,
      show_watermark: true
    };
  }

  /* =====================================================================
     STÜDYO VERİ HAZIRLAMA (TEK KAYNAK YARDIMCILARI)
     ===================================================================== */
  function _buildStudioDataFromJob(j) {
    const brand = resolveBrandClient(j.institution, j.title);
    const startSt = _resolveJobStartStateClient(j);
    const pos = String(j.position || j.title || "");
    const parts = pos.split(/[,/;]+|\bve\b/i).map((x) => x.trim()).filter((x) => x.length >= 3);
    const isMulti = parts.length >= 3;
    const quota = SHOW_QUOTA_IN_SOCIAL_CARDS ? (Number(j.total_positions) || 0) : 0;
    const quotaFmt = quota > 0 ? quota.toLocaleString("tr-TR") : "";
    const cleanPosLabel = _cleanSocialPosLabel(pos, j.institution, j.category);
    const quotaStr = SHOW_QUOTA_IN_SOCIAL_CARDS
      ? (j.quota_display || (quota > 0 ? `${quotaFmt} Personel Alımı` : _categoryFallbackLabel(j.category)))
      : _categoryFallbackLabel(j.category);

    const rawKpss = String(j.kpss_requirement || "").trim();
    const fmtScoreType = (st) => {
      const up = String(st || "").trim().toUpperCase();
      if (!up) return "";
      if (up === "KPSS_A") return "KPSS-A";
      if (up === "KPSS_B") return "KPSS-B";
      if (up === "OZEL") return "Özel Sınav";
      if (/^(KPSS|EKPSS|ALES|YDS)/.test(up)) return up.replace(/_/g, "-");
      return `KPSS ${up.replace(/_/g, "-")}`;
    };
    const kpss = (rawKpss && !/belirtil/i.test(rawKpss))
      ? rawKpss.replace(/KPSS\s+KPSS[_\-\s]*/gi, "KPSS-").replace(/\bKPSS_([AB])\b/gi, "KPSS-$1")
      : (j.inferred_is_kpss_free ? "KPSS Şartsız" : (j.inferred_min_kpss ? `${fmtScoreType(j.inferred_score_type) || "KPSS"} (En Az ${j.inferred_min_kpss})`.replace(/\s+/g, " ").trim() : "Resmi Kılavuzda"));
    const rawEdu = String(j.education_level || "").trim();
    const eduMap = { ilkogretim: "İlköğretim", ortaogretim: "Lise / Ortaöğretim", onlisans: "Ön Lisans", lisans: "Lisans", yukseklisans: "Yüksek Lisans", doktora: "Doktora" };
    const eduInf = Array.isArray(j.inferred_education) ? j.inferred_education.map((x) => eduMap[String(x).toLowerCase()] || "").filter(Boolean) : [];
    const edu = (rawEdu && !/belirtil/i.test(rawEdu)) ? rawEdu : (eduInf.length ? eduInf.join(", ") : "Resmi Kılavuzda");
    const dl = j.end_date_str || "Resmi Kılavuzda";
    const city = j.city || "Türkiye Geneli";
    const hasVerifiedDate = Boolean(j.date_verified || (j.application_end_date && /^\d{4}-\d{2}-\d{2}$/.test(String(j.application_end_date).slice(0, 10))));
    const appMethod = String(j.application_method || "").trim();
    const examDateStr = String(j.exam_date_str || "").trim();

    const rows = isMulti
      ? parts.slice(0, 5).map((p, idx) => ({
          label: _cleanSocialPosLabel(p, "", j.category).slice(0, 34),
          value: (SHOW_QUOTA_IN_SOCIAL_CARDS && idx === 0 && quota > 0) ? `${quotaFmt} Toplam` : (SHOW_QUOTA_IN_SOCIAL_CARDS ? "Kadrolu / 4B" : "Resmî Kadro")
        }))
      : [
          (SHOW_QUOTA_IN_SOCIAL_CARDS && quota > 0)
            ? { label: "Kontenjan", value: `${quotaFmt} Kişi (${quotaStr})`.slice(0, 38) }
            : { label: "Kadro / Pozisyon", value: cleanPosLabel.slice(0, 38) },
          { label: "KPSS Şartı", value: String(kpss).slice(0, 40) },
          startSt.isUpcoming && startSt.startFullTr
            ? { label: "Başvuru Tarihleri", value: ((hasVerifiedDate && dl && dl !== "Resmi Kılavuzda") ? `${startSt.startFullTr} - ${dl}` : startSt.startFullTr).slice(0, 38) }
            : { label: "Son Başvuru", value: String(dl).slice(0, 32) },
          { label: "Öğrenim Düzeyi", value: String(edu).slice(0, 38) },
          { label: "Görev Yeri", value: String(city).slice(0, 34) }
        ];

    const link = j.id ? `https://kamupersonelrehberiniz.me/?ilan=${j.id}` : "https://kamupersonelrehberiniz.me/";
    const dmLine = SS.config.instagram_dm_cta
      ? `💬 Yoruma KILAVUZ yazarak da ilana hızlıca ulaşabilirsiniz.\n`
      : ``;
    const startCaptionLine = startSt.isUpcoming && startSt.startFullTr
      ? `🕒 Başvuru Başlangıcı: ${startSt.startFullTr} (Henüz başlamadı)\n`
      : ``;
    const methodCaptionLine = appMethod ? `🖥️ Başvuru Şekli: ${appMethod}\n` : ``;
    const examCaptionLine = examDateStr ? `📝 Sınav Tarihi: ${examDateStr}\n` : ``;
    const capPos = (SHOW_QUOTA_IN_SOCIAL_CARDS ? pos : cleanPosLabel).slice(0, 110);
    const caption =
      `📢 ${j.institution} — ${quotaStr}\n\n` +
      `📌 Kadro / Pozisyon: ${capPos}\n` +
      `🎓 Öğrenim: ${edu}\n` +
      `📊 KPSS Şartı: ${kpss}\n` +
      `📍 Şehir: ${city}\n` +
      startCaptionLine +
      (dl === "Resmi Kılavuzda" ? `🗓 Başvuru Takvimi: Resmi Kılavuzda\n` : `🗓 Son Başvuru: ${dl}\n`) +
      methodCaptionLine +
      examCaptionLine + `\n` +
      `👉 Resmi kılavuz ve başvuru bağlantısı: ${link}\n` +
      `${dmLine}\n` +
      `#KamuPersoneli #MemurAlımı #KPSS #Yeniİlan #İşİlanları #${(brand?.abbr || "KAMU").replace(/\W+/g, "")}`;

    const autoBg = matchStockThemeClient(j.institution, j.title, pos, j.category, "job");
    const coreSub = trUpper((SHOW_QUOTA_IN_SOCIAL_CARDS && quota > 0) ? `${quotaFmt} PERSONEL ALIMI` : cleanPosLabel).slice(0, 50);
    const line3Text = startSt.isUpcoming
      ? startSt.line3Upcoming
      : (hasVerifiedDate ? "BAŞVURULARI BAŞLADI" : "RESMİ DUYURU YAYIMLANDI");
    return Object.assign(_defaultStudioOverrides(), {
      source_type: "job",
      source_id: String(j.id || ""),
      template_type: isMulti ? "coklu_kadro" : "kurumsal_ilan",
      institution_slug: brand ? brand.slug : "tc_genel",
      top_badge: startSt.isUpcoming ? "YAKLAŞAN İLAN" : (isMulti ? "ÇOKLU ALIM" : "YENİ İLAN"),
      top_right_tag: startSt.isUpcoming ? "BAŞVURU TAKVİMİ AÇIKLANDI" : (hasVerifiedDate ? (isMulti ? "ÇOKLU KADRO DUYURUSU" : "RESMİ PERSONEL ALIMI") : "RESMİ KILAVUZDA DETAYLAR"),
      institution_chip: brand ? brand.short_name : (j.institution || "T.C. Kamu Kurumu"),
      headline: trUpper(j.institution || "KAMU KURUMU").slice(0, 48),
      subheadline: startSt.isUpcoming ? `${coreSub} YAKINDA`.slice(0, 56) : coreSub,
      raw_institution: String(j.institution || ""),
      raw_headline: String(j.title || j.institution || ""),
      raw_position: String(cleanPosLabel || pos || ""),
      line3: line3Text,
      date_verified: hasVerifiedDate,
      application_end_date: String(j.application_end_date || "").trim().slice(0, 10),
      is_upcoming: startSt.isUpcoming,
      application_start_date: startSt.startIso,
      start_date_str: startSt.startFullTr,
      start_short_tr: startSt.startShortTr,
      line3_upcoming: startSt.line3Upcoming,
      meta_upcoming: startSt.metaUpcoming,
      cta_text: "Tüm başvuru şartları ve resmi kılavuz bağlantısı açıklamada ↓",
      photo_url: autoBg.url,
      photo_theme: autoBg.theme,
      photo_manual: false,
      rows,
      caption
    });
  }

  function _isPrivateCompetitorSource(val) {
    return /(?:memurlar\.net|memurlernet|isinolsa|kamupersoneli\.net|kamuajans|mymemur|kpsscafe|kamubulteni|haberler\.com|mynet\.com|kariyer\.net|eleman\.net)/i.test(String(val || ""));
  }

  function _buildStudioDataFromNews(n, isRaw = false) {
    const rawHeadline = String(isRaw ? (n.title || n.headline || "") : (n.headline || n.title || "")).replace(/^[\p{Emoji_Presentation}\p{Extended_Pictographic}\s]+/u, "").trim();
    const headlineTxt = rawHeadline || "KAMU GÜNDEMİ";
    const rawInst = String(n.institution || "Kamu Gündemi");
    const inst = _isPrivateCompetitorSource(rawInst) ? "Kamu Gündemi" : rawInst;
    const brand = resolveBrandClient(inst, headlineTxt);
    const excerptTxt = String(isRaw ? (n.summary || n.content || "") : (n.excerpt || n.meta_description || ""))
      .replace(/memurlar\.net[^:]*:\s*/gi, "")
      .trim();
    const pubDate = n.publish_date_formatted || _formatDateDisplay(n, isRaw ? "raw_news" : "editorial");
    const slugPart = !isRaw ? String(n.slug || "").trim() : "";
    const rawSrcClean = String(n.source_name || "Resmi Kaynak").replace(/\s*[—–-]\s*.*$/, "").trim() || "Resmi Kaynak";
    const srcClean = _isPrivateCompetitorSource(rawSrcClean) ? "Kamu Personel Rehberi" : rawSrcClean;
    const rawSafeUrl = safeUrl(n.source_url);
    const publicSrcUrl = (rawSafeUrl && !_isPrivateCompetitorSource(rawSafeUrl)) ? rawSafeUrl : "";
    const newsUrl = slugPart
      ? `https://kamupersonelrehberiniz.me/haber/${slugPart}/`
      : (publicSrcUrl || "https://kamupersonelrehberiniz.me/haberler/");
    const autoBg = matchStockThemeClient(inst, headlineTxt, "", n.category_label || "", "news");

    return Object.assign(_defaultStudioOverrides(), {
      source_type: isRaw ? "raw_news" : "news",
      source_id: String(isRaw ? (n.id || "") : (n.slug || n.id || "")),
      portal_link: newsUrl,
      template_type: "son_dakika_bulten",
      institution_slug: brand ? brand.slug : "tc_genel",
      top_badge: "SON DAKİKA",
      top_right_tag: trUpper(n.category_label || "RESMİ BÜLTEN"),
      institution_chip: brand ? brand.short_name : inst,
      headline: trUpper(headlineTxt).slice(0, 62),
      subheadline: trUpper(excerptTxt || inst || "RESMİ DUYURU ÖZETİ").slice(0, 58),
      raw_institution: String(inst || ""),
      raw_headline: String(headlineTxt || ""),
      raw_position: String(excerptTxt || ""),
      cta_text: "Resmi duyuru metni ve tüm detaylar açıklamada ↓",
      photo_url: autoBg.url,
      photo_theme: autoBg.theme,
      photo_manual: false,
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
    });
  }

  function startCustomPost() {
    Object.assign(SS.form, _defaultStudioOverrides());
    SS.form.source_type = "custom";
    SS.form.source_id = "";
    SS.form.template_type = "son_dakika_bulten";
    SS.form.institution_slug = "tc_genel";
    SS.form.top_badge = "ÖNEMLİ DUYURU";
    SS.form.top_right_tag = "KAMU PERSONEL REHBERİ";
    SS.form.institution_chip = "Resmi Bilgilendirme";
    SS.form.headline = "ÖNEMLİ KAMU DUYURUSU";
    SS.form.subheadline = "DETAYLAR VE BAŞVURU TAKVİMİ AÇIKLANDI";
    SS.form.line3 = "";
    SS.form.is_upcoming = false;
    SS.form.cta_text = "Resmi duyuru metni ve tüm detaylar açıklamada ↓";
    SS.form.photo_url = "";
    SS.reelsVoiceManual = false;
    SS._userTouchedStudio = true;
    closeInlineEditor(true);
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
    refreshYouTubeKit(false);
    toast("Sıfırdan özel duyuru taslağı açıldı ✓");
  }

  function applyJobToStudio(j) {
    if (!j) return;
    SS.form = _buildStudioDataFromJob(j);
    SS.reelsVoiceManual = false;
    SS.ytKit.manual = {};
    closeInlineEditor(true);
    syncFormToInputs();
    _syncReelsAudioPanelInputs();
    refreshYouTubeKit(true);
    renderLivePreview();
  }

  function applyNewsToStudio(n, isRaw = false) {
    if (!n) return;
    SS.form = _buildStudioDataFromNews(n, isRaw);
    SS.reelsVoiceManual = false;
    SS.ytKit.manual = {};
    closeInlineEditor(true);
    syncFormToInputs();
    _syncReelsAudioPanelInputs();
    refreshYouTubeKit(true);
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
    renderStockGallery();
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
            `<div class="ss-row-edit-line">` +
            `<input type="text" class="input" style="padding:5px 8px;font-size:12px;" value="${escHtml(r.label)}" oninput="window.KPRSocialStudio.updateRow(${idx},'label',this.value)" placeholder="Etiket / Kadro">` +
            `<input type="text" class="input" style="padding:5px 8px;font-size:12px;" value="${escHtml(r.value)}" oninput="window.KPRSocialStudio.updateRow(${idx},'value',this.value)" placeholder="Değer / Kontenjan">` +
            `</div>`
        )
        .join("");
    }
    _syncStudioVisualInputs();
  }

  function onCandidateChange(val) {
    if (!val) return;
    SS._userTouchedStudio = true;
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
    if (!SS.jobs.length) {
      toast("İlan listesi henüz yüklenmedi.");
      return;
    }
    SS._userTouchedStudio = true;
    const blockInfo = _getQueueBlockInfo();
    const ranked = _rankFreshUnsharedJobs(blockInfo);
    if (!ranked.length) {
      toast("ℹ️ Paylaşılmamış veya onay kuyruğunda olmayan güncel ilan kalmadı — tüm aktif ilanlar yayında veya kuyrukta.");
      return;
    }
    const pool = ranked.slice(0, Math.min(18, ranked.length));
    const currId = SS.form.source_type === "job" ? String(SS.form.source_id || "") : "";
    let freshPool = pool.filter((j) => !SS._suggestedHistoryIds.includes(String(j.id)) && String(j.id) !== currId);
    if (!freshPool.length) {
      SS._suggestedHistoryIds = [];
      freshPool = pool.filter((j) => String(j.id) !== currId);
      if (!freshPool.length) freshPool = pool;
    }
    const pick = freshPool[0];
    SS._suggestedHistoryIds.push(String(pick.id));
    if (SS._suggestedHistoryIds.length > 40) SS._suggestedHistoryIds.shift();

    const candSel = document.getElementById("ss-candidate-sel");
    if (candSel) candSel.value = "job:" + pick.id;
    applyJobToStudio(pick);
    const instShort = String(pick.institution || "Yeni İlan").slice(0, 34);
    toast(`✨ Paylaşılmamış güncel ilan: ${instShort} (${ranked.length} taze aday) ✓`);
  }

  function selectTemplate(tpl) {
    SS._userTouchedStudio = true;
    SS.form.template_type = tpl;
    if (tpl === "son_dakika_bulten") {
      SS.form.top_badge = "SON DAKİKA";
      SS.form.top_right_tag = "RESMİ BÜLTEN";
    } else if (tpl === "coklu_kadro") {
      SS.form.top_badge = "ÇOKLU ALIM";
      SS.form.top_right_tag = "ÇOKLU KADRO DUYURUSU";
    } else {
      SS.form.top_badge = "YENİ İLAN";
      SS.form.top_right_tag = "RESMİ PERSONEL ALIMI";
    }
    syncFormToInputs();
    renderLivePreview();
  }

  function onFieldInput() {
    SS._userTouchedStudio = true;
    const g = (id) => document.getElementById(id)?.value ?? "";
    const prevHead = SS.form.headline;
    const prevSub = SS.form.subheadline;
    const prevCta = SS.form.cta_text;
    SS.form.template_type = g("ss-tpl-sel") || "kurumsal_ilan";
    SS.form.institution_slug = g("ss-logo-sel") || "tc_genel";
    SS.form.top_badge = g("ss-badge-inp");
    SS.form.headline = g("ss-headline-inp");
    SS.form.subheadline = g("ss-sub-inp");
    SS.form.cta_text = g("ss-cta-inp");
    SS.form.caption = g("ss-caption-inp");
    if (SS.form.headline !== prevHead) SS.form.line1_manual = "";
    if (SS.form.subheadline !== prevSub) SS.form.line2_manual = "";
    if (SS.form.cta_text !== prevCta) {
      SS.form.cue_prefix = "";
      SS.form.cue_highlight = "";
    }
    const brand = SS.logos.find((l) => l.slug === SS.form.institution_slug);
    if (brand) SS.form.institution_chip = brand.short_name;
    _syncReelsAudioPanelInputs();
    if (!SS.form.photo_manual) {
      const m = matchStockThemeClient(
        SS.form.institution_chip || SS.form.headline,
        SS.form.headline,
        SS.form.subheadline,
        "",
        SS.form.template_type === "son_dakika_bulten" ? "news" : "job"
      );
      if (m.url && m.url !== SS.form.photo_url) {
        SS.form.photo_url = m.url;
        SS.form.photo_theme = m.theme;
        const ps = document.getElementById("ss-photo-sel");
        if (ps) ps.value = m.url;
        renderStockGallery();
      }
    }
    renderLivePreview();
    refreshYouTubeKit(false);
  }

  function updateRow(idx, key, val) {
    if (SS.form.rows[idx]) {
      SS.form.rows[idx][key] = val;
      renderLivePreview();
      refreshYouTubeKit(false);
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
     V1 MASTER (ALTIN ÇERÇEVE & ÇİZGİSEL MİMARİ) CANLI ÖNİZLEME & HD EXPORT
     ===================================================================== */
  const KPR_WATERMARK_SVG =
    '<svg viewBox="0 0 220 220" xmlns="http://www.w3.org/2000/svg" fill="none">' +
    '<circle cx="110" cy="110" r="102" stroke="#ffffff" stroke-width="2.2" stroke-opacity="0.72"/>' +
    '<circle cx="110" cy="110" r="93" stroke="#ffffff" stroke-width="0.9" stroke-opacity="0.35" stroke-dasharray="4 6"/>' +
    '<path d="M62 46 H92 V90 L134 46 H170 L120 100 L174 166 H138 L100 118 L92 126 V114 L62 126 Z" fill="#ffffff"/>' +
    '<path d="M46 140 L118 104 L80 158 L74 144 Z" fill="#ffffff" fill-opacity="0.88"/>' +
    "</svg>";

  function _todayTrStamp() {
    const months = ["OCAK","ŞUBAT","MART","NİSAN","MAYIS","HAZİRAN","TEMMUZ","AĞUSTOS","EYLÜL","EKİM","KASIM","ARALIK"];
    const d = new Date();
    return `${d.getDate()} ${months[d.getMonth()]} ${d.getFullYear()}`;
  }

  function _splitV1Headline(formObj) {
    const tpl = formObj.template_type || "kurumsal_ilan";
    const head = trUpper(String(formObj.headline || "KAMU KURUMU").replace(/\s+/g, " ").trim());
    const sub = trUpper(String(formObj.subheadline || "").replace(/\s+/g, " ").trim());
    let autoLines;
    if (tpl === "son_dakika_bulten") {
      const words = head.split(" ").filter(Boolean);
      const lines = [];
      let cur = "";
      for (const w of words) {
        const cand = cur ? `${cur} ${w}` : w;
        if (cand.length <= 22 || !cur) { cur = cand; }
        else { lines.push(cur); cur = w; if (lines.length === 2) break; }
      }
      if (cur) lines.push(cur);
      const joined = lines.join(" ");
      const endsAction = /(BAŞLADI|AÇILDI|YAYIMLANDI|AÇIKLANDI|NETLEŞTİ|DUYURULDU|ERTELENDİ|TAMAMLANDI|PLANLANIYOR)$/.test(joined);
      if (lines.length === 2 && endsAction) autoLines = [_wordSafeTrunc(lines[0], 28), _wordSafeTrunc(lines[1], 28), ""];
      else {
        while (lines.length < 3) lines.push(lines.length === 1 ? "RESMİ DUYURU" : "DETAYLAR AÇIKLAMADA");
        autoLines = [_wordSafeTrunc(lines[0], 28), _wordSafeTrunc(lines[1], 28), _wordSafeTrunc(lines[2], 28)];
      }
    } else {
      const smartHead = _smartInstHeadline(head, 28);
      const cleanSubRaw = sub.replace(/^['’]?(?:NDEN|NDAN|DEN|DAN|TEN|TAN)\b[\s\-–—:,.]*/i, "").trim();
      const safeSub = cleanSubRaw.length >= 4 ? cleanSubRaw : "PERSONEL ALIMI";
      const isUpcoming = Boolean(formObj.is_upcoming) || /YAKLAŞAN/.test(trUpper(formObj.top_badge || ""));
      const hasVerifiedDate = Boolean(formObj.date_verified || (formObj.application_end_date && /^\d{4}-\d{2}-\d{2}$/.test(String(formObj.application_end_date).slice(0, 10))));
      const neutralTail = hasVerifiedDate ? "BAŞVURULARI BAŞLADI" : "RESMİ DUYURU YAYIMLANDI";
      const upcomingTail = trUpper(formObj.line3_upcoming || "BAŞVURULARI YAKINDA");
      const m = safeSub.match(/^(.+?)\s+(BAŞLADI!?|BAŞLIYOR!?|YAKINDA!?|AÇILDI!?|YAYIMLANDI!?|YAPILACAK!?|AÇIKLANDI!?)$/);
      if (m) {
        const endW = m[2].replace(/!$/, "");
        let tail = neutralTail;
        if (isUpcoming || endW === "BAŞLIYOR" || endW === "YAKINDA") tail = upcomingTail;
        else if (!endW.includes("BAŞLA")) tail = `RESMEN ${endW}`;
        autoLines = [smartHead, _wordSafeTrunc(m[1].trim(), 26) || "PERSONEL ALIMI", tail];
      } else {
        const explicitL3 = trUpper(String(formObj.line3 || "").trim());
        const fallbackTail = explicitL3 || (isUpcoming ? upcomingTail : neutralTail);
        autoLines = [smartHead, _wordSafeTrunc(safeSub, 26) || "PERSONEL ALIMI", fallbackTail];
      }
    }
    const l1 = formObj.line1_manual ? trUpper(String(formObj.line1_manual).trim()).slice(0, 34) : autoLines[0];
    const l2 = formObj.line2_manual ? trUpper(String(formObj.line2_manual).trim()).slice(0, 32) : autoLines[1];
    const l3 = formObj.line3_manual ? trUpper(String(formObj.line3 || "").trim()).slice(0, 32) : autoLines[2];
    return [l1, l2, l3];
  }

  function _dedupeV1MetaItems(items, fallbacks) {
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

  function _extractV1MetaItems(formObj) {
    const tpl = formObj.template_type || "kurumsal_ilan";
    const rows = formObj.rows || [];
    const map = {};
    rows.forEach((r) => { map[trLower(r.label || "")] = String(r.value || "").trim(); });
    let base;
    let fallbacks;
    if (tpl === "son_dakika_bulten") {
      const cat = map["kategori"] || "RESMİ BÜLTEN";
      const dt = map["yayın tarihi"] || _todayTrStamp();
      fallbacks = ["RESMİ BÜLTEN", _todayTrStamp(), "KILAVUZ YAYINDA"];
      base = _dedupeV1MetaItems([trUpper(cat).slice(0, 22), trUpper(dt).slice(0, 22), "KILAVUZ YAYINDA"], fallbacks);
    } else {
      fallbacks = ["KPSS / KILAVUZ", "GÜNCEL DUYURU", "TÜRKİYE GENELİ"];
      let kpss = map["kpss şartı"] || "KPSS / KILAVUZ";
      if (/aranmıyor|şartsız/i.test(kpss)) kpss = "KPSS ŞARTSIZ";
      else {
        const kpssClean = kpss.replace(/\bP\d{1,3}\b/gi, "").replace(/\b20\d{2}\b/g, "");
        const mp = kpssClean.match(/\b([5-9]\d)\b/);
        kpss = mp ? `KPSS ${mp[1]}+` : ((kpss.length > 18 || /k[ıiî]lavuz/i.test(kpss)) ? "KPSS / KILAVUZ" : kpss);
      }
      let dl = "";
      if (formObj.is_upcoming) {
        dl = formObj.meta_upcoming || (formObj.start_short_tr ? `BAŞL: ${trUpper(formObj.start_short_tr)}` : "BAŞVURU YAKINDA");
      } else {
        dl = map["son başvuru"] || "GÜNCEL DUYURU";
        if (/k[ıiî]lavuz/i.test(dl)) dl = "GÜNCEL DUYURU";
        else if (!/güncel/i.test(dl)) dl = `SON: ${dl}`;
      }
      let city = map["görev yeri"] || "TÜRKİYE GENELİ";
      if (/81 il|belirtil|k[ıiî]lavuz/i.test(city)) city = "TÜRKİYE GENELİ";
      base = _dedupeV1MetaItems([trUpper(kpss).slice(0, 20), trUpper(dl).slice(0, 24), trUpper(city).slice(0, 20)], fallbacks);
    }
    if (Array.isArray(formObj.meta_manual)) {
      for (let i = 0; i < 3; i++) {
        const ov = formObj.meta_manual[i];
        if (ov !== null && ov !== undefined && String(ov).trim() !== "") {
          base[i] = trUpper(String(ov).trim()).slice(0, 28);
        }
      }
    }
    return base;
  }

  function _resolveV1RenderModel(formObj) {
    const tpl = formObj.template_type || "kurumsal_ilan";
    const isNews = tpl === "son_dakika_bulten";
    const bgUrl = resolveStockPreviewSrc(formObj.photo_url);
    const [l1, l2, l3] = _splitV1Headline(formObj);
    const maxLen = Math.max(l1.length, l2.length, l3.length);
    const baseHSize = maxLen <= 20 ? 92 : (maxLen <= 24 ? 82 : (maxLen <= 28 ? 72 : 64));
    const headlineScale = Math.max(0.75, Math.min(1.25, Number(formObj.headline_scale) || 1.0));
    const hSize = Math.round(baseHSize * headlineScale);
    const bgPosY = Math.max(0, Math.min(80, Number.isFinite(Number(formObj.bg_pos_y)) ? Number(formObj.bg_pos_y) : 20));
    const scrimStrength = Math.max(0.70, Math.min(1.25, Number(formObj.scrim_strength) || 1.0));
    const showWatermark = formObj.show_watermark !== false;
    const metaItems = _extractV1MetaItems(formObj);
    const statusTxt = trUpper(formObj.top_badge || (isNews ? "SON DAKİKA" : (tpl === "coklu_kadro" ? "ÇOKLU ALIM" : "YENİ İLAN"))).replace("YENİ İLAN GELDİ", "YENİ İLAN").slice(0, 22);
    const eyebrowTxt = trUpper(formObj.top_right_tag || (isNews ? "ÖSYM & KAMU GÜNDEMİ" : (tpl === "coklu_kadro" ? "ÇOKLU KADRO DUYURUSU" : "RESMİ PERSONEL ALIMI"))).slice(0, 36);
    const dateStamp = trUpper(String(formObj.date_text || "").trim() || `${_todayTrStamp()} • ${isNews ? "BÜLTEN" : "RESMİ"}`).slice(0, 36);
    const sourceTxt = (String(formObj.source_text || "").trim() || `Kaynak: ${String(formObj.institution_chip || "T.C. Resmi Kaynak").slice(0, 26)}`).slice(0, 36);
    const defaultCuePrefix = isNews ? "Resmi duyuru metni ve tüm detaylar" : "Tüm başvuru şartları ve resmi kılavuz bağlantısı";
    const cuePrefix = (String(formObj.cue_prefix || "").trim() || defaultCuePrefix).slice(0, 66);
    const cueHighlight = (String(formObj.cue_highlight || "").trim() || "açıklamada ↓").slice(0, 26);
    const sAlpha = (a) => Math.min(1, Math.max(0, Number((a * scrimStrength).toFixed(3))));
    return {
      tpl, isNews, bgUrl, l1, l2, l3, hSize, headlineScale, bgPosY, scrimStrength, sAlpha,
      showWatermark, metaItems, statusTxt, eyebrowTxt, dateStamp, sourceTxt, cuePrefix, cueHighlight
    };
  }

  /* =====================================================================
     CANLI GÖRSEL STÜDYO (TIKLA-DÜZENLE & MANUEL İNCE AYAR MOTORU)
     ===================================================================== */
  const STUDIO_EDIT_FIELDS = {
    top_badge: { label: "Üst Canlı Rozet", presets: ["YENİ İLAN", "YAKLAŞAN İLAN", "SON DAKİKA", "ÇOKLU ALIM", "KPSS ŞARTSIZ", "ACİL DUYURU"], maxLen: 22 },
    date_text: { label: "Üst Tarih Damgası", presets: [], maxLen: 36 },
    eyebrow_text: { label: "Üst Altın Etiket", presets: ["RESMİ PERSONEL ALIMI", "BAŞVURU TAKVİMİ AÇIKLANDI", "ÇOKLU KADRO DUYURUSU", "ÖSYM & KAMU GÜNDEMİ", "RESMİ BÜLTEN"], maxLen: 36 },
    line1: { label: "1. Satır — Kurum / Başlık", presets: [], maxLen: 34 },
    line2: { label: "2. Satır — Altın Vurgu", presets: ["PERSONEL ALIMI", "MEMUR ALIMI", "SÖZLEŞMELİ PERSONEL", "İŞÇİ ALIMI"], maxLen: 32 },
    line3: { label: "3. Satır — Durum / Aksiyon", presets: ["BAŞVURULARI BAŞLADI", "BAŞVURULARI YAKINDA", "RESMEN YAYIMLANDI", "DETAYLAR AÇIKLAMADA", "__EMPTY__"], maxLen: 32 },
    meta0: { label: "Alt Şerit 1 — KPSS / Kategori", presets: ["KPSS ŞARTSIZ", "KPSS 60+", "KPSS 70+", "KPSS / KILAVUZ"], maxLen: 24 },
    meta1: { label: "Alt Şerit 2 — Tarih / Son Başvuru", presets: ["GÜNCEL İLAN", "BAŞVURU YAKINDA", "SON GÜN YAKLAŞIYOR"], maxLen: 28 },
    meta2: { label: "Alt Şerit 3 — Şehir / Kapsam", presets: ["TÜRKİYE GENELİ", "ANKARA", "İSTANBUL", "81 İL", "KILAVUZ YAYINDA"], maxLen: 24 },
    cue_prefix: { label: "Alt Yönlendirme Metni", presets: ["Tüm başvuru şartları ve resmi kılavuz bağlantısı", "Resmi duyuru metni ve tüm detaylar", "Başvuru ekranı ve kadro dağılımı"], maxLen: 64 },
    cue_highlight: { label: "Alt Altın Vurgu", presets: ["açıklamada ↓", "hikayemizde ↓", "profil linkinde ↓", "web sitemizde ↓"], maxLen: 24 },
    source_text: { label: "Sağ Alt Kaynak Yazısı", presets: ["Kaynak: T.C. Resmi Kaynak", "Kaynak: Resmi Gazete", "Kaynak: Kariyer Kapısı", "Kaynak: ÖSYM"], maxLen: 34 }
  };

  function _getStudioFieldValue(key) {
    const m = _resolveV1RenderModel(SS.form);
    switch (key) {
      case "top_badge": return m.statusTxt;
      case "date_text": return m.dateStamp;
      case "eyebrow_text": return m.eyebrowTxt;
      case "line1": return m.l1;
      case "line2": return m.l2;
      case "line3": return m.l3;
      case "meta0": return m.metaItems[0] || "";
      case "meta1": return m.metaItems[1] || "";
      case "meta2": return m.metaItems[2] || "";
      case "cue_prefix": return m.cuePrefix;
      case "cue_highlight": return m.cueHighlight;
      case "source_text": return m.sourceTxt;
      default: return "";
    }
  }

  function _syncStudioVisualInputs() {
    const hScalePct = Math.round(Math.max(0.75, Math.min(1.25, Number(SS.form.headline_scale) || 1.0)) * 100);
    const bgY = Math.round(Math.max(0, Math.min(80, Number.isFinite(Number(SS.form.bg_pos_y)) ? Number(SS.form.bg_pos_y) : 20)));
    const scrimPct = Math.round(Math.max(0.70, Math.min(1.25, Number(SS.form.scrim_strength) || 1.0)) * 100);
    const wm = SS.form.show_watermark !== false;

    const hs = document.getElementById("ss-vtool-hscale");
    const hsLbl = document.getElementById("ss-vtool-hscale-lbl");
    if (hs) hs.value = String(hScalePct);
    if (hsLbl) hsLbl.textContent = `%${hScalePct}`;

    const by = document.getElementById("ss-vtool-bgy");
    const byLbl = document.getElementById("ss-vtool-bgy-lbl");
    if (by) by.value = String(bgY);
    if (byLbl) byLbl.textContent = `%${bgY}`;

    const sc = document.getElementById("ss-vtool-scrim");
    const scLbl = document.getElementById("ss-vtool-scrim-lbl");
    if (sc) sc.value = String(scrimPct);
    if (scLbl) scLbl.textContent = `%${scrimPct}`;

    const wmEl = document.getElementById("ss-vtool-wm");
    if (wmEl) wmEl.checked = wm;

    const tBtn = document.getElementById("ss-studio-edit-toggle");
    if (tBtn) {
      tBtn.classList.toggle("off", !SS.studioEditMode);
      tBtn.textContent = SS.studioEditMode ? "✏️ Tıkla-Düzenle: AÇIK" : "✏️ Tıkla-Düzenle: KAPALI";
    }
    document.querySelectorAll("[data-ss-qf]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-ss-qf") === SS.activeEditField);
    });
  }

  function toggleStudioEditMode() {
    SS.studioEditMode = !SS.studioEditMode;
    if (!SS.studioEditMode) closeInlineEditor(true);
    _syncStudioVisualInputs();
    renderLivePreview();
  }

  function openInlineEditor(fieldKey) {
    const meta = STUDIO_EDIT_FIELDS[fieldKey];
    if (!meta) return;
    if (SS.previewMode !== "feed") setPreviewMode("feed");
    if (!SS.studioEditMode) SS.studioEditMode = true;
    SS.activeEditField = fieldKey;

    const box = document.getElementById("ss-inline-editor");
    const lbl = document.getElementById("ss-inline-field-lbl");
    const inp = document.getElementById("ss-inline-edit-inp");
    const presetsEl = document.getElementById("ss-inline-presets");
    if (lbl) lbl.textContent = `✏️ ${meta.label}`;
    if (inp) {
      inp.maxLength = meta.maxLen || 60;
      inp.value = _getStudioFieldValue(fieldKey);
    }
    if (presetsEl) {
      let presetList = meta.presets.slice();
      if (fieldKey === "date_text") {
        presetList = [`${_todayTrStamp()} • RESMİ`, `${_todayTrStamp()} • BÜLTEN`, `${_todayTrStamp()} • SON DAKİKA`];
      } else if (fieldKey === "line3" && SS.form.line3_upcoming) {
        presetList = [SS.form.line3_upcoming, ...presetList];
      }
      presetsEl.innerHTML = presetList
        .map((p) => {
          const isEmp = p === "__EMPTY__";
          const labelTxt = isEmp ? "Boş Bırak (2 Satır)" : p;
          const argVal = isEmp ? "" : p;
          return `<button type="button" class="ss-preset-chip" data-ss-preset="${escHtml(argVal)}">${escHtml(labelTxt)}</button>`;
        })
        .join("");
      presetsEl.querySelectorAll("[data-ss-preset]").forEach((btn) => {
        btn.addEventListener("click", () => applyInlinePreset(btn.getAttribute("data-ss-preset") ?? ""));
      });
    }
    if (box) box.classList.add("open");
    _syncStudioVisualInputs();
    renderLivePreview();
    if (inp) {
      inp.focus();
      try { inp.setSelectionRange(inp.value.length, inp.value.length); } catch (_) {}
    }
  }

  function onInlineEditInput(val) {
    const key = SS.activeEditField;
    if (!key) return;
    SS._userTouchedStudio = true;
    const raw = String(val ?? "");
    const setInp = (id, v) => { const el = document.getElementById(id); if (el) el.value = v; };
    switch (key) {
      case "top_badge":
        SS.form.top_badge = raw;
        setInp("ss-badge-inp", raw);
        break;
      case "date_text":
        SS.form.date_text = raw;
        break;
      case "eyebrow_text":
        SS.form.top_right_tag = raw;
        break;
      case "line1":
        SS.form.line1_manual = raw;
        if (SS.form.template_type !== "son_dakika_bulten") {
          SS.form.headline = raw;
          setInp("ss-headline-inp", raw);
        }
        break;
      case "line2":
        SS.form.line2_manual = raw;
        if (SS.form.template_type !== "son_dakika_bulten") {
          SS.form.subheadline = raw;
          setInp("ss-sub-inp", raw);
        }
        break;
      case "line3":
        SS.form.line3 = raw;
        SS.form.line3_manual = true;
        break;
      case "meta0":
      case "meta1":
      case "meta2": {
        const idx = Number(key.slice(-1));
        if (!Array.isArray(SS.form.meta_manual)) SS.form.meta_manual = [null, null, null];
        SS.form.meta_manual[idx] = raw;
        break;
      }
      case "cue_prefix":
        SS.form.cue_prefix = raw;
        break;
      case "cue_highlight":
        SS.form.cue_highlight = raw;
        break;
      case "source_text":
        SS.form.source_text = raw;
        break;
      default:
        break;
    }
    _syncReelsAudioPanelInputs();
    renderLivePreview();
  }

  function applyInlinePreset(val) {
    const inp = document.getElementById("ss-inline-edit-inp");
    if (inp) inp.value = val;
    onInlineEditInput(val);
    if (inp) inp.focus();
  }

  function resetInlineField() {
    const key = SS.activeEditField;
    if (!key) return;
    switch (key) {
      case "date_text": SS.form.date_text = ""; break;
      case "line1": SS.form.line1_manual = ""; break;
      case "line2": SS.form.line2_manual = ""; break;
      case "line3": SS.form.line3_manual = false; SS.form.line3 = SS.form.is_upcoming ? (SS.form.line3_upcoming || "BAŞVURULARI YAKINDA") : ((SS.form.date_verified || SS.form.application_end_date) ? "BAŞVURULARI BAŞLADI" : "RESMİ DUYURU YAYIMLANDI"); break;
      case "meta0":
      case "meta1":
      case "meta2": {
        const idx = Number(key.slice(-1));
        if (!Array.isArray(SS.form.meta_manual)) SS.form.meta_manual = [null, null, null];
        SS.form.meta_manual[idx] = null;
        break;
      }
      case "cue_prefix": SS.form.cue_prefix = ""; break;
      case "cue_highlight": SS.form.cue_highlight = ""; break;
      case "source_text": SS.form.source_text = ""; break;
      case "top_badge":
        SS.form.top_badge = SS.form.template_type === "son_dakika_bulten" ? "SON DAKİKA" : (SS.form.is_upcoming ? "YAKLAŞAN İLAN" : "YENİ İLAN");
        break;
      case "eyebrow_text":
        SS.form.top_right_tag = SS.form.template_type === "son_dakika_bulten" ? "RESMİ BÜLTEN" : "RESMİ PERSONEL ALIMI";
        break;
      default: break;
    }
    syncFormToInputs();
    const inp = document.getElementById("ss-inline-edit-inp");
    if (inp) inp.value = _getStudioFieldValue(key);
    renderLivePreview();
    toast("Alan varsayılan değerine döndürüldü ✓");
  }

  function closeInlineEditor(silent = false) {
    SS.activeEditField = null;
    const box = document.getElementById("ss-inline-editor");
    if (box) box.classList.remove("open");
    _syncStudioVisualInputs();
    if (!silent) renderLivePreview();
  }

  function onStudioVisualChange() {
    SS._userTouchedStudio = true;
    const hs = Number(document.getElementById("ss-vtool-hscale")?.value || 100);
    const by = Number(document.getElementById("ss-vtool-bgy")?.value ?? 20);
    const sc = Number(document.getElementById("ss-vtool-scrim")?.value || 100);
    const wm = Boolean(document.getElementById("ss-vtool-wm")?.checked);
    SS.form.headline_scale = Math.max(0.75, Math.min(1.25, hs / 100));
    SS.form.bg_pos_y = Math.max(0, Math.min(80, by));
    SS.form.scrim_strength = Math.max(0.70, Math.min(1.25, sc / 100));
    SS.form.show_watermark = wm;
    _syncStudioVisualInputs();
    renderLivePreview();
  }

  function resetStudioVisuals() {
    Object.assign(SS.form, _defaultStudioOverrides());
    closeInlineEditor(true);
    syncFormToInputs();
    renderLivePreview();
    toast("Tüm manuel görsel ve metin ince ayarları sıfırlandı ✓");
  }

  function _bindStageDirectEdit() {
    if (SS._stageClickBound) return;
    const stage = document.getElementById("ss-live-preview-stage");
    if (!stage) return;
    SS._stageClickBound = true;
    stage.addEventListener("click", (ev) => {
      if (SS.previewMode !== "feed" || !SS.studioEditMode) return;
      const target = ev.target && ev.target.closest ? ev.target.closest("[data-ss-edit]") : null;
      if (!target) return;
      ev.preventDefault();
      ev.stopPropagation();
      const key = target.getAttribute("data-ss-edit");
      if (key) openInlineEditor(key);
    });
  }

  function _formatMmSs(sec) {
    const s = Math.max(0, Math.floor(Number(sec) || 0));
    const mm = String(Math.floor(s / 60)).padStart(2, "0");
    const ss = String(s % 60).padStart(2, "0");
    return `${mm}:${ss}`;
  }

  function _isVideoMode(mode = SS.previewMode) {
    return mode === "reels" || mode === "shorts";
  }

  function _activeVideoDuration(mode = SS.previewMode) {
    if (mode === "shorts") {
      return Math.max(10, Math.min(18, Number(SS.shortsDuration) || 12));
    }
    return Math.max(10, Math.min(18, Number(SS.reelsDuration) || 14));
  }

  function _updateReelsTimerUI(elapsed) {
    const el = document.getElementById("ss-reels-timer");
    if (!el) return;
    const dur = _activeVideoDuration();
    el.textContent = `${_formatMmSs(Math.min(elapsed, dur))} / ${_formatMmSs(dur)}`;
  }

  function _syncReelsTransportUI() {
    const isShorts = SS.previewMode === "shorts";
    const isReels = SS.previewMode === "reels";
    const isVideo = isReels || isShorts;

    const bar = document.getElementById("ss-reels-transport");
    if (bar) {
      bar.classList.toggle("visible", isVideo);
      bar.classList.toggle("ss-shorts-bar", isShorts);
    }
    const audioPanel = document.getElementById("ss-reels-audio-panel");
    if (audioPanel) audioPanel.style.display = isVideo ? "block" : "none";
    const igSection = document.getElementById("ss-ig-reels-style-section");
    if (igSection) igSection.style.display = isReels ? "block" : "none";
    const shSection = document.getElementById("ss-shorts-style-section");
    if (shSection) shSection.style.display = isShorts ? "block" : "none";
    const ytKitEl = document.getElementById("ss-yt-shorts-kit");
    if (ytKitEl) ytKitEl.classList.toggle("visible", isShorts);

    const dlReelsBtn = document.getElementById("ss-btn-dl-reels");
    if (dlReelsBtn) dlReelsBtn.style.display = isReels ? "inline-flex" : "none";
    const dlShortsBtn = document.getElementById("ss-btn-dl-shorts");
    if (dlShortsBtn) dlShortsBtn.style.display = isShorts ? "inline-flex" : "none";
    const dlJpgBtn = document.getElementById("ss-btn-dl-jpg");
    if (dlJpgBtn) dlJpgBtn.style.display = isVideo ? "none" : "inline-flex";

    const editToggle = document.getElementById("ss-studio-edit-toggle");
    if (editToggle) editToggle.style.display = isVideo ? "none" : "inline-flex";
    const editHint = document.getElementById("ss-edit-hint-bar");
    if (editHint) editHint.style.display = (!isVideo && SS.studioEditMode) ? "flex" : "none";
    const vTools = document.getElementById("ss-studio-visual-tools");
    if (vTools) vTools.style.display = isVideo ? "none" : "block";
    const stage = document.getElementById("ss-live-preview-stage");
    if (stage) stage.classList.toggle("ss-edit-mode", !isVideo && SS.studioEditMode);

    const rDurGrp = document.getElementById("ss-reels-dur-group");
    if (rDurGrp) rDurGrp.style.display = isReels ? "inline-flex" : "none";
    const sDurGrp = document.getElementById("ss-shorts-dur-group");
    if (sDurGrp) sDurGrp.style.display = isShorts ? "inline-flex" : "none";
    const rSceneBtns = document.getElementById("ss-reels-scene-btns");
    if (rSceneBtns) rSceneBtns.style.display = isReels ? "flex" : "none";
    const sSceneBtns = document.getElementById("ss-shorts-scene-btns");
    if (sSceneBtns) sSceneBtns.style.display = isShorts ? "flex" : "none";

    const expBtn = document.getElementById("ss-reels-export-btn");
    if (expBtn) {
      expBtn.textContent = isShorts ? "📥 YT Shorts İndir" : "📥 Reels İndir";
      expBtn.style.background = isShorts ? "#EF4444" : "#F5B82E";
      expBtn.style.color = isShorts ? "#FFFFFF" : "#090D16";
    }
    const scr = document.getElementById("ss-reels-scrubber");
    if (scr) scr.style.accentColor = isShorts ? "#EF4444" : "#F5B82E";
    const tmr = document.getElementById("ss-reels-timer");
    if (tmr) tmr.style.color = isShorts ? "#FCA5A5" : "#F5B82E";
    const rbBtn = document.getElementById("ss-btn-rebuild-reels");
    if (rbBtn) {
      rbBtn.textContent = isShorts
        ? "💾 Değişiklikleri Kaydet & Shorts'u Yeniden Oluştur"
        : "💾 Değişiklikleri Kaydet & Reels'i Yeniden Oluştur";
      rbBtn.style.background = isShorts ? "#EF4444" : "#F5B82E";
      rbBtn.style.color = isShorts ? "#FFFFFF" : "#090D16";
    }

    if (isVideo) {
      closeInlineEditor(true);
      renderMusicSelectors();
      _syncReelsAudioPanelInputs();
      if (isShorts) refreshYouTubeKit(false);
    } else {
      _syncStudioVisualInputs();
    }

    const playBtn = document.getElementById("ss-reels-play-btn");
    if (playBtn) {
      playBtn.textContent = SS.reelsPlaying
        ? "⏹ Durdur"
        : (isShorts ? "▶ Shorts Oynat (Ses + SFX)" : "▶ Reels Oynat (Sesli)");
    }
    const muteBtn = document.getElementById("ss-reels-mute-btn");
    if (muteBtn) {
      muteBtn.textContent = SS.reelsMuted ? "🔇" : "🔊";
      muteBtn.title = SS.reelsMuted ? "Sesi Aç" : "Sesi Kapat";
    }
    const rDur = _activeVideoDuration("reels");
    document.querySelectorAll("[data-ss-rdur]").forEach((btn) => {
      btn.classList.toggle("active", Number(btn.getAttribute("data-ss-rdur")) === rDur);
    });
    const sDur = _activeVideoDuration("shorts");
    document.querySelectorAll("[data-ss-sdur]").forEach((btn) => {
      btn.classList.toggle("active", Number(btn.getAttribute("data-ss-sdur")) === sDur);
    });
    _updateReelsTimerUI(SS.reelsElapsed);
  }

  /* =====================================================================
     GERÇEK MP3 MÜZİK KÜTÜPHANESİ + OTOMATİK DUCKING + SESLİ ANLATIM ÖNİZLEME
     ===================================================================== */
  function _saveReelsPrefsToLocal() {
    try {
      localStorage.setItem("kpr_reels_studio_prefs", JSON.stringify({
        reelsStyle: SS.reelsStyle || "auto",
        reelsCameraMode: SS.reelsCameraMode || "gimbal_orbit",
        reelsSfxPreset: SS.reelsSfxPreset || "soft",
        reelsSubtitles: Boolean(SS.reelsSubtitles !== false),
        reelsSafeZone: Boolean(SS.reelsSafeZone),
        reelsDuration: Math.max(10, Math.min(18, Number(SS.reelsDuration) || 14)),
        reelsMusicId: SS.reelsMusicId || "auto",
        reelsMusicVolume: Math.max(0.04, Math.min(0.45, Number(SS.reelsMusicVolume) || 0.16)),
        reelsVoiceEnabled: Boolean(SS.reelsVoiceEnabled),
        reelsVoiceId: SS.reelsVoiceId || "tr-TR-EmelNeural"
      }));
    } catch (_) {}
  }

  function _saveShortsPrefsToLocal() {
    try {
      localStorage.setItem("kpr_shorts_studio_prefs", JSON.stringify({
        shortsDuration: Math.max(10, Math.min(18, Number(SS.shortsDuration) || 12)),
        shortsTheme: SS.shortsTheme || "auto",
        shortsCameraMode: SS.shortsCameraMode || "gimbal_orbit",
        shortsSfxPreset: SS.shortsSfxPreset || "soft",
        shortsSubtitles: Boolean(SS.shortsSubtitles !== false),
        shortsSafeZone: Boolean(SS.shortsSafeZone !== false)
      }));
    } catch (_) {}
  }

  function _loadShortsPrefsFromLocal() {
    try {
      const raw = localStorage.getItem("kpr_shorts_studio_prefs");
      if (!raw) return;
      const p = JSON.parse(raw);
      if (p && typeof p === "object") {
        if (p.shortsDuration) SS.shortsDuration = Math.max(10, Math.min(18, Number(p.shortsDuration) || 12));
        if (p.shortsTheme) {
          const legacy = ["soft_pearl", "aurora_mist", "emerald_civic", "warm_sand"];
          SS.shortsTheme = legacy.includes(String(p.shortsTheme)) ? "auto" : p.shortsTheme;
        }
        if (p.shortsCameraMode) SS.shortsCameraMode = p.shortsCameraMode;
        if (p.shortsSfxPreset) SS.shortsSfxPreset = p.shortsSfxPreset;
        if (p.shortsSubtitles !== undefined) SS.shortsSubtitles = Boolean(p.shortsSubtitles);
        if (p.shortsSafeZone !== undefined) SS.shortsSafeZone = Boolean(p.shortsSafeZone);
      }
    } catch (_) {}
  }

  function _loadReelsPrefsFromLocal() {
    try {
      const raw = localStorage.getItem("kpr_reels_studio_prefs");
      if (!raw) return;
      const p = JSON.parse(raw);
      if (p && typeof p === "object") {
        if (p.reelsStyle) SS.reelsStyle = p.reelsStyle;
        if (p.reelsCameraMode) SS.reelsCameraMode = p.reelsCameraMode;
        if (p.reelsSfxPreset) SS.reelsSfxPreset = p.reelsSfxPreset;
        if (p.reelsSubtitles !== undefined) SS.reelsSubtitles = Boolean(p.reelsSubtitles);
        if (p.reelsSafeZone !== undefined) SS.reelsSafeZone = Boolean(p.reelsSafeZone);
        if (p.reelsDuration) SS.reelsDuration = Math.max(10, Math.min(18, Number(p.reelsDuration) || 14));
        if (p.reelsMusicId) SS.reelsMusicId = p.reelsMusicId;
        if (p.reelsMusicVolume !== undefined) SS.reelsMusicVolume = Math.max(0.04, Math.min(0.45, Number(p.reelsMusicVolume) || 0.16));
        if (p.reelsVoiceEnabled !== undefined) SS.reelsVoiceEnabled = Boolean(p.reelsVoiceEnabled);
        if (p.reelsVoiceId) SS.reelsVoiceId = p.reelsVoiceId;
      }
    } catch (_) {}
  }

  const DEFAULT_CLOUD_TTS_URL = "https://kamupersonelrehberi.vercel.app/api/tts";

  function _getTtsBridgeUrl() {
    const inp = document.getElementById("ss-tts-bridge-url");
    let v = inp ? String(inp.value || "").trim() : "";
    if (!v) {
      try { v = String(localStorage.getItem("kpr_tts_bridge_url") || "").trim(); } catch (_) {}
    }
    if (!v || /^https?:\/\/(127\.0\.0\.1|localhost):8787/i.test(v)) {
      v = DEFAULT_CLOUD_TTS_URL;
      if (inp) inp.value = v;
      try { localStorage.setItem("kpr_tts_bridge_url", v); } catch (_) {}
    }
    return v;
  }

  function onTtsBridgeUrlChange(val) {
    try { localStorage.setItem("kpr_tts_bridge_url", String(val || "").trim()); } catch (_) {}
    _checkTtsBridgeHealth();
  }

  function _setTtsBridgeBadge(txt, isOk = false) {
    const el = document.getElementById("ss-tts-bridge-badge");
    if (!el) return;
    el.textContent = txt;
    el.className = isOk ? "badge badge-ok" : "badge";
  }

  async function _checkTtsBridgeHealth() {
    const url = _getTtsBridgeUrl();
    if (!url || !/^https?:\/\//i.test(url)) return false;
    const healthUrl = url.replace(/\/api\/tts\/?$/, "/api/tts/health");
    try {
      const ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
      const tmr = ctrl ? setTimeout(() => { try { ctrl.abort(); } catch (_) {} }, 4500) : null;
      const r = await fetch(healthUrl, { signal: ctrl ? ctrl.signal : undefined });
      if (tmr) clearTimeout(tmr);
      if (r.ok) {
        const d = await r.json();
        if (d && d.ok) {
          _setTtsBridgeBadge("🎙️ 7/24 Bulut Neural AI Spiker Aktif ✓", true);
          return true;
        }
      }
    } catch (_) {}
    _setTtsBridgeBadge("⚠️ Bulut TTS Yanıt Vermiyor (Tarayıcı Sesi Yedeği)", false);
    return false;
  }

  async function _fetchBridgeNeuralTts(text, voiceId, forceFresh = false) {
    const clean = String(text || "").trim();
    if (!clean) return null;
    const voice = voiceId || SS.reelsVoiceId || "tr-TR-EmelNeural";
    const cacheKey = `${voice}::${clean}`;
    if (!forceFresh && SS._ttsCache && SS._ttsCache[cacheKey]) {
      return SS._ttsCache[cacheKey];
    }
    const url = _getTtsBridgeUrl();
    if (!url || !/^https?:\/\//i.test(url)) return null;
    const ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
    const timer = ctrl ? setTimeout(() => { try { ctrl.abort(); } catch (_) {} }, 7500) : null;
    try {
      const resp = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: clean, voice, normalize: false }),
        signal: ctrl ? ctrl.signal : undefined
      });
      if (!resp.ok) throw new Error("HTTP " + resp.status);
      const data = await resp.json();
      if (!data || !data.audio_base64) throw new Error("Boş TTS yanıtı");
      const binStr = atob(data.audio_base64);
      const bytes = new Uint8Array(binStr.length);
      for (let i = 0; i < binStr.length; i++) bytes[i] = binStr.charCodeAt(i);
      const blob = new Blob([bytes], { type: data.mime || "audio/mpeg" });
      const blobUrl = URL.createObjectURL(blob);
      const entry = {
        blobUrl,
        wordTimings: Array.isArray(data.word_timings) ? data.word_timings : [],
        durationSec: Number(data.duration_sec) || 0,
        voice
      };
      if (!SS._ttsCache) SS._ttsCache = {};
      SS._ttsCache[cacheKey] = entry;
      _setTtsBridgeBadge(`🎙️ 7/24 Bulut Neural (${voice.split("-")[2] || voice}) ✓`, true);
      return entry;
    } catch (_) {
      _setTtsBridgeBadge("⚠️ Bulut TTS Yanıt Vermiyor (Tarayıcı Sesi Yedeği)", false);
      return null;
    } finally {
      if (timer) clearTimeout(timer);
    }
  }

  async function testReelsVoice() {
    const voText = (SS.reelsVoiceText || _buildClientVoiceoverScript(SS.form) || "").trim();
    if (!voText) { toast("Seslendirilecek metin boş."); return; }
    _stopReelsAudio();
    const res = await _fetchBridgeNeuralTts(voText, SS.reelsVoiceId);
    if (res && res.blobUrl) {
      try {
        const va = new Audio(res.blobUrl);
        SS.reelsVoiceAudioEl = va;
        await va.play();
        toast("🔊 7/24 Bulut Doğal Neural Türkçe spiker sesi çalınıyor ✓");
        return;
      } catch (_) {}
    }
    _setTtsBridgeBadge("⚠️ Bulut TTS Yanıt Vermiyor (Tarayıcı Sesi Yedeği)", false);
    if ("speechSynthesis" in root) {
      try {
        root.speechSynthesis.cancel();
        const utt = new SpeechSynthesisUtterance(voText);
        utt.lang = "tr-TR";
        utt.rate = 0.98;
        utt.pitch = 1.0;
        const bestV = _pickBestTurkishBrowserVoice(SS.reelsVoiceId);
        if (bestV) utt.voice = bestV;
        root.speechSynthesis.speak(utt);
        toast("🔊 Tarayıcı önizleme sesi çalınıyor (yayınlarda Neural AI kullanılır)");
      } catch (_) {}
    }
  }

  function _pickBestTurkishBrowserVoice(preferredVoiceId) {
    if (!("speechSynthesis" in root)) return null;
    const voices = root.speechSynthesis.getVoices() || [];
    const trVoices = voices.filter((v) => /^tr(-|_|$)/i.test(v.lang || ""));
    if (!trVoices.length) return null;
    const wantFemale = String(preferredVoiceId || "").toLowerCase().includes("emel") || String(preferredVoiceId || "").toLowerCase().includes("ava");
    const wantMale = !wantFemale;
    const scoreVoice = (v) => {
      const n = String(v.name || "").toLowerCase();
      let s = 0;
      if (n.includes("natural") || n.includes("online") || n.includes("neural")) s += 50;
      if (n.includes("google")) s += 30;
      if (wantFemale && (n.includes("emel") || n.includes("yelda") || n.includes("female"))) s += 25;
      if (wantMale && (n.includes("ahmet") || n.includes("tolga") || n.includes("male"))) s += 25;
      return s;
    };
    return trVoices.slice().sort((a, b) => scoreVoice(b) - scoreVoice(a))[0];
  }

  function _stopReelsAudio() {
    if (SS._shortsSfxStop) {
      try { SS._shortsSfxStop(); } catch (_) {}
      SS._shortsSfxStop = null;
    }
    if (SS.reelsVoiceTimer) {
      clearTimeout(SS.reelsVoiceTimer);
      SS.reelsVoiceTimer = null;
    }
    if (SS.reelsVoiceAudioEl) {
      try {
        SS.reelsVoiceAudioEl.pause();
        SS.reelsVoiceAudioEl.currentTime = 0;
      } catch (_) {}
      SS.reelsVoiceAudioEl = null;
    }
    if ("speechSynthesis" in root) {
      try { root.speechSynthesis.cancel(); } catch (_) {}
    }
    if (SS.reelsAudioEl) {
      try {
        SS.reelsAudioEl.pause();
        SS.reelsAudioEl.currentTime = 0;
      } catch (_) {}
      SS.reelsAudioEl = null;
    }
    if (SS.audioLoopTimer) {
      clearInterval(SS.audioLoopTimer);
      SS.audioLoopTimer = null;
    }
    if (SS.audioMasterGain && SS.audioCtx) {
      try {
        const now = SS.audioCtx.currentTime;
        SS.audioMasterGain.gain.cancelScheduledValues(now);
        SS.audioMasterGain.gain.setValueAtTime(Math.max(0.0001, SS.audioMasterGain.gain.value || 0.0001), now);
        SS.audioMasterGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.08);
      } catch (_) {}
    }
    const nodes = SS.audioNodes || [];
    SS.audioNodes = [];
    setTimeout(() => {
      nodes.forEach((n) => {
        try { if (typeof n.stop === "function") n.stop(); } catch (_) {}
        try { if (typeof n.disconnect === "function") n.disconnect(); } catch (_) {}
      });
    }, 100);
  }

  function _applyWordTimingsToState(wordTimings) {
    if (!SS._reelsRenderState || !Array.isArray(wordTimings) || !wordTimings.length) return;
    const out = [];
    let buf = [], clen = 0;
    wordTimings.forEach((w) => {
      const wt = String(w.text || "").trim();
      if (!wt) return;
      if (buf.length && (buf.length >= 4 || clen + wt.length > 28)) {
        out.push({ start: buf[0].start, end: buf[buf.length - 1].end, words: buf });
        buf = []; clen = 0;
      }
      buf.push({ text: wt, start: Number(w.start) || 0, end: Number(w.end) || 0 });
      clen += wt.length + 1;
      if (/[.!?]$/.test(wt) && buf.length >= 2) {
        out.push({ start: buf[0].start, end: buf[buf.length - 1].end, words: buf });
        buf = []; clen = 0;
      }
    });
    if (buf.length) out.push({ start: buf[0].start, end: buf[buf.length - 1].end, words: buf });
    if (out.length) SS._reelsRenderState.phrases = out;
  }

  function _startReelsAudio(isNews, durationSec, preloadedBridge = null) {
    _stopReelsAudio();
    const isShorts = SS.previewMode === "shorts";
    const baseVol = Math.max(0.04, Math.min(0.45, Number(SS.reelsMusicVolume) || 0.16));
    const musicUrl = _resolveActiveMusicUrl(isNews);

    // 1) Gerçek MP3 müzik parçasını kısık arka plan sesinde başlat
    try {
      const a = new Audio(musicUrl);
      a.loop = true;
      a.volume = SS.reelsMuted ? 0 : baseVol;
      SS.reelsAudioEl = a;
      a.play().catch((err) => console.debug("MP3 önizleme çalınamadı:", err));
    } catch (e) {
      console.debug("Audio init:", e);
    }

    // 1b) YouTube Shorts ve Instagram Reels modunda canlı prosedürel Web Audio SFX zaman çizelgesi
    const sfxPreset = isShorts ? (SS.shortsSfxPreset || "soft") : (SS.reelsSfxPreset || "soft");
    if ((isShorts || SS.previewMode === "reels") && !SS.reelsMuted && sfxPreset !== "off" && root.KPRShortsCanvas && typeof root.KPRShortsCanvas.scheduleSfxTimeline === "function") {
      try {
        const AC = root.AudioContext || root.webkitAudioContext;
        if (AC) {
          const sfxCtx = new AC();
          if (sfxCtx.state === "suspended") sfxCtx.resume().catch(() => {});
          const cardCount = Math.min(4, Math.max(1, (Array.isArray(SS.form.rows) ? SS.form.rows.filter((r) => r && (r.label || r.value)).length : 3)));
          const handle = root.KPRShortsCanvas.scheduleSfxTimeline(
            sfxCtx,
            sfxCtx.destination,
            sfxCtx.currentTime + 0.03,
            durationSec,
            { preset: sfxPreset, cardCount, checkCount: 3 }
          );
          SS._shortsSfxStop = () => {
            try { handle.stop(); } catch (_) {}
            try { if (sfxCtx.state !== "closed") sfxCtx.close(); } catch (_) {}
          };
        }
      } catch (sfxErr) {
        console.debug("Video canlı SFX başlatılamadı:", sfxErr);
      }
    }

    // 2) Doğal Türkçe sesli anlatım önizlemesi (kilitli zaman senkronlu Neural Köprü, yoksa tarayıcı yedeği) + ducking
    const voText = (SS.reelsVoiceText || _buildClientVoiceoverScript(SS.form) || "").trim();
    if (SS.reelsVoiceEnabled && !SS.reelsMuted && voText) {
      if (preloadedBridge && preloadedBridge.blobUrl) {
        _applyWordTimingsToState(preloadedBridge.wordTimings);
        SS.reelsVoiceTimer = setTimeout(() => {
          if (!SS.reelsPlaying || SS.reelsMuted) return;
          try {
            const va = new Audio(preloadedBridge.blobUrl);
            SS.reelsVoiceAudioEl = va;
            if (SS.reelsAudioEl && !SS.reelsMuted) SS.reelsAudioEl.volume = Math.max(0.03, baseVol * 0.34);
            va.onended = () => {
              if (SS.reelsAudioEl && !SS.reelsMuted) SS.reelsAudioEl.volume = baseVol;
            };
            va.play().catch(() => {});
          } catch (_) {}
        }, 420);
        return;
      }

      if ("speechSynthesis" in root) {
        _setTtsBridgeBadge("⚠️ Bulut TTS Yanıt Vermiyor (Tarayıcı Sesi Yedeği)", false);
        SS.reelsVoiceTimer = setTimeout(() => {
          if (!SS.reelsPlaying || SS.reelsMuted) return;
          try {
            root.speechSynthesis.cancel();
            const utt = new SpeechSynthesisUtterance(voText);
            utt.lang = "tr-TR";
            utt.rate = 0.98;
            utt.pitch = 1.0;
            const bestV = _pickBestTurkishBrowserVoice(SS.reelsVoiceId);
            if (bestV) utt.voice = bestV;
            utt.onstart = () => {
              if (SS.reelsAudioEl && !SS.reelsMuted) {
                SS.reelsAudioEl.volume = Math.max(0.03, baseVol * 0.42);
              }
            };
            utt.onend = () => {
              if (SS.reelsAudioEl && !SS.reelsMuted) {
                SS.reelsAudioEl.volume = baseVol;
              }
            };
            utt.onerror = () => {
              if (SS.reelsAudioEl && !SS.reelsMuted) {
                SS.reelsAudioEl.volume = baseVol;
              }
            };
            root.speechSynthesis.speak(utt);
          } catch (_) {}
        }, 420);
      }
    }
  }

  function _paintReelsCanvasAt(elapsedSec) {
    const cv = document.getElementById("ss-reels-canvas");
    if (!cv || !SS._reelsRenderState) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;
    const isShorts = SS.previewMode === "shorts";
    const dur = _activeVideoDuration();
    SS._reelsRenderState.durationSec = dur;
    SS._reelsRenderState.bgVideoEl = SS.activeBgVideoEl || null;
    if (isShorts && root.KPRShortsCanvas) {
      SS._reelsRenderState.theme = SS.shortsTheme || "auto";
      SS._reelsRenderState.cameraMode = SS.shortsCameraMode || "gimbal_orbit";
      SS._reelsRenderState.safeProfile = "shorts";
      SS._reelsRenderState.showSubtitles = Boolean(SS.shortsSubtitles !== false);
      SS._reelsRenderState.showSafeZone = Boolean(SS.shortsSafeZone !== false);
      root.KPRShortsCanvas.drawFrame(ctx, SS._reelsRenderState, elapsedSec);
    } else if (root.KPRReelsCanvas) {
      SS._reelsRenderState.style = SS.reelsStyle || "auto";
      SS._reelsRenderState.cameraMode = SS.reelsCameraMode || "gimbal_orbit";
      SS._reelsRenderState.safeProfile = "reels";
      SS._reelsRenderState.showSubtitles = Boolean(SS.reelsSubtitles !== false);
      SS._reelsRenderState.showSafeZone = Boolean(SS.reelsSafeZone);
      root.KPRReelsCanvas.drawFrame(ctx, SS._reelsRenderState, elapsedSec);
    }
    const scr = document.getElementById("ss-reels-scrubber");
    if (scr) scr.value = String(Math.round(Math.max(0, Math.min(1, elapsedSec / dur)) * 1000));
    _updateReelsTimerUI(elapsedSec);
  }

  function scrubReelsPreview(sliderVal) {
    if (SS.reelsPlaying) stopReelsPreview();
    const dur = _activeVideoDuration();
    const ratio = Math.max(0, Math.min(1, (parseFloat(sliderVal) || 0) / 1000));
    SS.reelsElapsed = ratio * dur;
    if (SS.activeBgVideoEl && Number.isFinite(SS.activeBgVideoEl.duration) && SS.activeBgVideoEl.duration > 0) {
      try { SS.activeBgVideoEl.currentTime = SS.reelsElapsed % SS.activeBgVideoEl.duration; } catch (_) {}
    }
    const overlay = document.getElementById("ss-reels-play-overlay");
    if (overlay) overlay.style.opacity = SS.reelsElapsed > 0.05 ? "0" : "1";
    _paintReelsCanvasAt(SS.reelsElapsed);
  }

  function jumpReelsScene(sceneIdx) {
    if (!_isVideoMode()) setPreviewMode("reels");
    if (SS.reelsPlaying) stopReelsPreview();
    const dur = _activeVideoDuration();
    const targets = [0.05, Math.min(2.2, dur * 0.25), Math.min(5.2, dur * 0.52), Math.max(dur * 0.72, dur - 1.5)];
    const t = targets[Math.max(0, Math.min(targets.length - 1, Number(sceneIdx) || 0))];
    SS.reelsElapsed = t;
    if (SS.activeBgVideoEl && Number.isFinite(SS.activeBgVideoEl.duration) && SS.activeBgVideoEl.duration > 0) {
      try { SS.activeBgVideoEl.currentTime = t % SS.activeBgVideoEl.duration; } catch (_) {}
    }
    const overlay = document.getElementById("ss-reels-play-overlay");
    if (overlay) overlay.style.opacity = "0";
    _paintReelsCanvasAt(t);
  }

  function _resolveActiveLogoUrl() {
    const slug = String(SS.form.institution_slug || "").trim();
    const found = (SS.logos || []).find((x) => x && x.slug === slug);
    if (found && found.url) return found.url;
    return "/assets/img/kpr_brand_logo.png";
  }

  function clearExportReadyBox() {
    const box = document.getElementById("ss-export-ready-box");
    const vid = document.getElementById("ss-export-ready-video");
    const dl = document.getElementById("ss-export-ready-dl");
    if (box) box.classList.remove("visible");
    if (vid) {
      try { vid.pause(); vid.removeAttribute("src"); vid.load(); } catch (_) {}
    }
    if (dl) dl.href = "#";
    if (SS._lastExport && SS._lastExport.blobUrl) {
      try { URL.revokeObjectURL(SS._lastExport.blobUrl); } catch (_) {}
    }
    SS._lastExport = null;
  }

  function _showExportReadyBox(result) {
    if (!result || !result.blobUrl) return;
    if (SS._lastExport && SS._lastExport.blobUrl && SS._lastExport.blobUrl !== result.blobUrl) {
      try { URL.revokeObjectURL(SS._lastExport.blobUrl); } catch (_) {}
    }
    SS._lastExport = result;
    const box = document.getElementById("ss-export-ready-box");
    const metaEl = document.getElementById("ss-export-ready-meta");
    const vid = document.getElementById("ss-export-ready-video");
    const dl = document.getElementById("ss-export-ready-dl");
    const shareBtn = document.getElementById("ss-export-ready-share");
    const mb = (result.sizeBytes / (1024 * 1024)).toFixed(2);
    const fmtTag = String(result.ext || "mp4").toUpperCase();
    const dimTag = `${result.width || 1080}×${result.height || 1920}`;
    const durNum = Number(result.durationSec) || 0;
    const durTag = durNum >= 10 ? `${durNum.toFixed(1)} sn` : `${Math.round(durNum)} sn`;
    if (metaEl) {
      if (result.engine === "webcodecs") {
        const audioLbl = /^mp4a/i.test(result.audioCodec || "")
          ? "AAC"
          : (/opus/i.test(result.audioCodec || "") ? "Opus" : "Sessiz");
        metaEl.textContent = `✅ Hazır: ${dimTag} • MP4 (H.264+${audioLbl} • FastStart) • ${durTag} • ${mb} MB`;
      } else {
        metaEl.textContent = `✅ Hazır: ${dimTag} • ${fmtTag} • ${durTag} • ${mb} MB`;
      }
    }
    if (vid) {
      vid.src = result.blobUrl;
      vid.load();
    }
    if (dl) {
      dl.href = result.blobUrl;
      dl.download = result.filename || `kpr-video.${result.ext || "mp4"}`;
    }
    if (shareBtn) {
      let canShareFile = false;
      try {
        if (navigator.canShare && result.blob) {
          const cleanMime = String(result.mimeType || "video/mp4").split(";")[0].trim() || "video/mp4";
          const f = new File([result.blob], result.filename || "kpr-video.mp4", { type: cleanMime });
          canShareFile = navigator.canShare({ files: [f] });
        }
      } catch (_) {}
      shareBtn.style.display = canShareFile ? "inline-flex" : "none";
    }
    if (box) box.classList.add("visible");
  }

  async function shareExportedVideo() {
    if (!SS._lastExport || !SS._lastExport.blob) {
      toast("Paylaşılacak hazır video bulunamadı.");
      return;
    }
    try {
      const cleanMime = String(SS._lastExport.mimeType || "video/mp4").split(";")[0].trim() || "video/mp4";
      const f = new File(
        [SS._lastExport.blob],
        SS._lastExport.filename || "kpr-shorts.mp4",
        { type: cleanMime }
      );
      if (navigator.share && (!navigator.canShare || navigator.canShare({ files: [f] }))) {
        await navigator.share({
          files: [f],
          title: (SS.ytKit && SS.ytKit.title) || SS.form.headline || "Kamu Personel Rehberi",
          text: (SS.ytKit && SS.ytKit.title) || ""
        });
      } else {
        toast("Bu cihazda doğrudan paylaşım desteklenmiyor; 'Videoyu Kaydet' butonunu kullanın.");
      }
    } catch (err) {
      if (err && err.name !== "AbortError") {
        toast("Paylaşım iptal edildi veya desteklenmiyor.");
      }
    }
  }

  async function downloadReelsVideo(forceMode = null) {
    // KRİTİK: Kullanıcı tıklaması anında (await öncesi!) AudioContext oluştur ve resume et (mobil/Safari için)
    let exportAudioCtx = null;
    try {
      const AC = root.AudioContext || root.webkitAudioContext;
      if (AC) {
        exportAudioCtx = new AC();
        if (exportAudioCtx.state === "suspended") {
          exportAudioCtx.resume().catch(() => {});
        }
      }
    } catch (_) { exportAudioCtx = null; }

    const targetMode = (forceMode === "shorts" || forceMode === "reels")
      ? forceMode
      : (SS.previewMode === "shorts" ? "shorts" : "reels");
    const isShorts = targetMode === "shorts";
    const engine = isShorts ? root.KPRShortsCanvas : root.KPRReelsCanvas;

    if (!engine || typeof engine.exportVideo !== "function") {
      try { if (exportAudioCtx && exportAudioCtx.state !== "closed") await exportAudioCtx.close(); } catch (_) {}
      toast(isShorts ? "YouTube Shorts motoru yüklenemedi. Sayfayı yenileyin." : "Reels dışa aktarma motoru yüklenemedi. Sayfayı yenileyin.");
      return;
    }
    if (SS.reelsExporting) {
      try { if (exportAudioCtx && exportAudioCtx.state !== "closed") await exportAudioCtx.close(); } catch (_) {}
      toast("Video dışa aktarımı zaten devam ediyor...");
      return;
    }
    if (SS.previewMode !== targetMode) setPreviewMode(targetMode);
    if (SS.reelsPlaying) stopReelsPreview();

    const dur = _activeVideoDuration(targetMode);
    const isNews = (SS.form.template_type || "kurumsal_ilan") === "son_dakika_bulten";
    const bgUrl = resolveStockPreviewSrc(SS.form.photo_url);
    const logoUrl = _resolveActiveLogoUrl();
    const musicUrl = SS.reelsMuted ? "" : _resolveActiveMusicUrl(isNews);
    const voText = (SS.reelsVoiceText || _buildClientVoiceoverScript(SS.form) || "").trim();
    const m = _resolveV1RenderModel(SS.form);
    const exportForm = Object.assign({}, SS.form, {
      meta_items: m.metaItems,
      top_badge: SS.form.top_badge,
      headline: SS.form.headline,
      subheadline: SS.form.subheadline,
      line3: SS.form.line3
    });

    SS.reelsExporting = true;
    const controller = new AbortController();
    SS.reelsExportAbort = controller;

    const bar = document.getElementById("ss-reels-export-bar");
    const lbl = document.getElementById("ss-reels-export-lbl");
    const pctEl = document.getElementById("ss-reels-export-pct");
    const fill = document.getElementById("ss-reels-export-fill");
    const btn1 = document.getElementById("ss-reels-export-btn");
    const btn2 = document.getElementById("ss-btn-dl-reels");
    const btn3 = document.getElementById("ss-btn-dl-shorts");
    if (bar) bar.style.display = "flex";
    if (btn1) btn1.disabled = true;
    if (btn2) btn2.disabled = true;
    if (btn3) btn3.disabled = true;
    if (lbl) lbl.textContent = isShorts
      ? `▶️ 1080×1920 YouTube Shorts işleniyor (${dur} sn)...`
      : `🎬 1080×1920 Reels işleniyor (${dur} sn)...`;
    if (pctEl) pctEl.textContent = "%0";
    if (fill) {
      fill.style.width = "0%";
      fill.style.background = isShorts ? "#EF4444" : "#F5B82E";
    }

    try {
      let voiceAudioUrl = "";
      let wordTimings = null;
      if (SS.reelsVoiceEnabled && !SS.reelsMuted && voText) {
        if (lbl) lbl.textContent = "🎙️ Doğal Türkçe spiker sesi hazırlanıyor...";
        const vRes = await _fetchBridgeNeuralTts(voText, SS.reelsVoiceId);
        if (vRes && vRes.blobUrl) {
          voiceAudioUrl = vRes.blobUrl;
          wordTimings = vRes.wordTimings || null;
        }
      }
      const commonOpts = {
        form: exportForm,
        durationSec: dur,
        showSubtitles: isShorts ? Boolean(SS.shortsSubtitles !== false) : Boolean(SS.reelsSubtitles !== false),
        bgUrl,
        logoUrl,
        musicUrl,
        musicVolume: SS.reelsMusicVolume || (isShorts ? 0.14 : 0.16),
        voiceScript: voText,
        voiceAudioUrl,
        wordTimings,
        slug: SS.form.institution_slug || SS.form.headline || "ilan",
        audioCtx: exportAudioCtx,
        closeAudioCtx: true,
        keepBlobUrl: true,
        signal: controller.signal,
        onProgress: (pct, elapsed, total, phase) => {
          if (pctEl) pctEl.textContent = `%${pct}`;
          if (fill) fill.style.width = `${pct}%`;
          if (lbl) {
            if (phase === "audio") {
              lbl.textContent = "🔊 Ses, müzik ve efektler miksleniyor...";
            } else if (phase === "mux") {
              lbl.textContent = "📦 Standart FastStart MP4 paketleniyor...";
            } else {
              lbl.textContent = isShorts
                ? `▶️ YT Shorts H.264 kodlanıyor (${elapsed.toFixed(1)}s / ${total}s)...`
                : `🎬 Reels H.264 kodlanıyor (${elapsed.toFixed(1)}s / ${total}s)...`;
            }
          }
        }
      };
      commonOpts.cameraMode = isShorts ? (SS.shortsCameraMode || "gimbal_orbit") : (SS.reelsCameraMode || "gimbal_orbit");
      commonOpts.bgVideoUrl = SS.activeBgVideoUrl || "";
      commonOpts.safeProfile = isShorts ? "shorts" : "reels";
      if (isShorts) {
        commonOpts.theme = SS.shortsTheme || "auto";
        commonOpts.sfxPreset = SS.reelsMuted ? "off" : (SS.shortsSfxPreset || "soft");
      } else {
        commonOpts.style = SS.reelsStyle || "auto";
        commonOpts.sfxPreset = SS.reelsMuted ? "off" : (SS.reelsSfxPreset || "soft");
      }

      const result = await engine.exportVideo(commonOpts);
      if (result && result.cancelled) {
        toast("Video dışa aktarımı iptal edildi.");
      } else if (result && result.filename) {
        _showExportReadyBox(result);
        const mb = (result.sizeBytes / (1024 * 1024)).toFixed(2);
        toast(`${isShorts ? "▶️ YT Shorts" : "🎬 Reels"} hazır: ${result.filename} (${mb} MB) ✓`);
      }
    } catch (err) {
      toast("❌ Video indirme hatası: " + (err && err.message ? err.message : String(err)));
    } finally {
      if (exportAudioCtx && exportAudioCtx.state !== "closed") {
        try { await exportAudioCtx.close(); } catch (_) {}
      }
      SS.reelsExporting = false;
      SS.reelsExportAbort = null;
      if (bar) bar.style.display = "none";
      if (btn1) btn1.disabled = false;
      if (btn2) btn2.disabled = false;
      if (btn3) btn3.disabled = false;
    }
  }

  function cancelReelsExport() {
    if (SS.reelsExportAbort) {
      try { SS.reelsExportAbort.abort(); } catch (_) {}
    }
  }

  function stopReelsPreview() {
    if (SS.reelsRafId) {
      cancelAnimationFrame(SS.reelsRafId);
      SS.reelsRafId = null;
    }
    if (SS.activeBgVideoEl) {
      try { SS.activeBgVideoEl.pause(); SS.activeBgVideoEl.currentTime = 0; } catch (_) {}
    }
    _stopReelsAudio();
    SS.reelsPlaying = false;
    SS.reelsElapsed = 0;
    _syncReelsTransportUI();

    const overlay = document.getElementById("ss-reels-play-overlay");
    if (overlay) overlay.style.opacity = "1";
    _paintReelsCanvasAt(0);
  }

  async function startReelsPreview(preloadedBridge = null) {
    if (!_isVideoMode()) {
      setPreviewMode("reels");
    }
    stopReelsPreview();
    const dur = _activeVideoDuration();
    const isNews = (SS.form.template_type || "kurumsal_ilan") === "son_dakika_bulten";
    const voText = (SS.reelsVoiceText || _buildClientVoiceoverScript(SS.form) || "").trim();

    let bridgeData = preloadedBridge;
    if (!bridgeData && SS.reelsVoiceEnabled && !SS.reelsMuted && voText) {
      bridgeData = await _fetchBridgeNeuralTts(voText, SS.reelsVoiceId, false);
    }

    SS.reelsPlaying = true;
    SS.reelsElapsed = 0;
    SS.reelsStartTs = performance.now();
    _syncReelsTransportUI();

    const overlay = document.getElementById("ss-reels-play-overlay");
    if (overlay) overlay.style.opacity = "0";

    if (SS.activeBgVideoEl) {
      try {
        SS.activeBgVideoEl.currentTime = 0;
        SS.activeBgVideoEl.play().catch(() => {});
      } catch (_) {}
    }

    _startReelsAudio(isNews, dur, bridgeData);

    const tick = (nowTs) => {
      if (!SS.reelsPlaying) return;
      const elapsedSec = Math.max(0, (nowTs - SS.reelsStartTs) / 1000);
      const progress = Math.min(1, elapsedSec / dur);
      SS.reelsElapsed = elapsedSec;
      _paintReelsCanvasAt(elapsedSec);

      if (progress >= 1) {
        stopReelsPreview();
        return;
      }
      SS.reelsRafId = requestAnimationFrame(tick);
    };
    SS.reelsRafId = requestAnimationFrame(tick);
  }

  async function saveAndRebuildReels() {
    const keepMode = _isVideoMode() ? SS.previewMode : "reels";
    stopReelsPreview();
    SS._userTouchedStudio = true;
    const g = (id) => document.getElementById(id)?.value ?? "";
    const statusEl = document.getElementById("ss-reels-rebuild-status");
    const btnMain = document.getElementById("ss-btn-rebuild-reels");
    const btnQuick = document.getElementById("ss-reels-refresh-btn");

    // 1. Tüm form ve Reels/Shorts ayarlarını DOM'dan taze oku
    SS.form.template_type = g("ss-tpl-sel") || SS.form.template_type || "kurumsal_ilan";
    SS.form.institution_slug = g("ss-logo-sel") || SS.form.institution_slug || "tc_genel";
    SS.form.top_badge = g("ss-badge-inp") || SS.form.top_badge;
    SS.form.headline = g("ss-headline-inp") || SS.form.headline;
    SS.form.subheadline = g("ss-sub-inp") || SS.form.subheadline;
    SS.form.cta_text = g("ss-cta-inp") || SS.form.cta_text;
    SS.form.caption = g("ss-caption-inp") || SS.form.caption;
    const brand = (SS.logos || []).find((l) => l.slug === SS.form.institution_slug);
    if (brand) SS.form.institution_chip = brand.short_name;

    const stSel = document.getElementById("ss-reels-style-sel");
    if (stSel) SS.reelsStyle = stSel.value || "auto";
    const rCamSel = document.getElementById("ss-reels-cam-sel");
    if (rCamSel) SS.reelsCameraMode = rCamSel.value || "gimbal_orbit";
    const rSfxSel = document.getElementById("ss-reels-sfx-sel");
    if (rSfxSel) SS.reelsSfxPreset = rSfxSel.value || "soft";
    const subChk = document.getElementById("ss-reels-subtitles-chk");
    if (subChk) SS.reelsSubtitles = Boolean(subChk.checked);
    const szChk = document.getElementById("ss-reels-safezone-chk");
    if (szChk) SS.reelsSafeZone = Boolean(szChk.checked);
    const shThSel = document.getElementById("ss-shorts-theme-sel");
    if (shThSel) SS.shortsTheme = shThSel.value || "auto";
    const shCamSel = document.getElementById("ss-shorts-cam-sel");
    if (shCamSel) SS.shortsCameraMode = shCamSel.value || "gimbal_orbit";
    const shSfxSel = document.getElementById("ss-shorts-sfx-sel");
    if (shSfxSel) SS.shortsSfxPreset = shSfxSel.value || "soft";
    const shSubChk = document.getElementById("ss-shorts-subtitles-chk");
    if (shSubChk) SS.shortsSubtitles = Boolean(shSubChk.checked);
    const shSzChk = document.getElementById("ss-shorts-safezone-chk");
    if (shSzChk) SS.shortsSafeZone = Boolean(shSzChk.checked);

    const mSel = document.getElementById("ss-reels-music-sel");
    if (mSel) SS.reelsMusicId = mSel.value || "auto";
    const vInp = document.getElementById("ss-reels-vol-inp");
    if (vInp) SS.reelsMusicVolume = Math.max(0.04, Math.min(0.45, (parseInt(vInp.value, 10) || 16) / 100));
    const voChk = document.getElementById("ss-reels-vo-enabled");
    if (voChk) SS.reelsVoiceEnabled = Boolean(voChk.checked);
    const voSel = document.getElementById("ss-reels-vo-voice");
    if (voSel) SS.reelsVoiceId = voSel.value || "tr-TR-EmelNeural";
    const voTxt = document.getElementById("ss-reels-vo-text");
    if (voTxt && !SS.reelsVoiceManual) {
      SS.reelsVoiceText = _buildClientVoiceoverScript(SS.form);
      voTxt.value = SS.reelsVoiceText;
    } else if (voTxt) {
      SS.reelsVoiceText = String(voTxt.value || "").trim();
    }

    SS.config.reels_style = SS.reelsStyle;
    SS.config.reels_camera_mode = SS.reelsCameraMode;
    SS.config.reels_subtitles = SS.reelsSubtitles;
    SS.config.reels_duration_seconds = SS.reelsDuration;
    SS.config.reels_music_id = SS.reelsMusicId;
    SS.config.reels_music_volume = SS.reelsMusicVolume;
    SS.config.reels_voice_enabled = SS.reelsVoiceEnabled;
    SS.config.reels_voice_id = SS.reelsVoiceId;

    // 2. Yerel tarayıcıya & varsa Supabase'e kaydet
    _saveReelsPrefsToLocal();
    _saveShortsPrefsToLocal();
    if (root.KPRFirebase && root.KPRFirebase.getCurrentUser()) {
      root.KPRFirebase.patronCallRpc("rpc_patron_social_config_set", { p_config: SS.config }).catch(() => {});
    }

    if (btnMain) btnMain.disabled = true;
    if (btnQuick) btnQuick.disabled = true;
    if (statusEl) statusEl.textContent = "🎙️ Değişiklikler işleniyor ve video yeniden oluşturuluyor...";

    let bridgeData = null;
    try {
      const voText = (SS.reelsVoiceText || _buildClientVoiceoverScript(SS.form) || "").trim();
      if (SS.reelsVoiceEnabled && voText) {
        bridgeData = await _fetchBridgeNeuralTts(voText, SS.reelsVoiceId, true);
      }

      if (SS.previewMode !== keepMode) {
        setPreviewMode(keepMode);
      } else {
        renderLivePreview();
      }
      if (keepMode === "shorts") refreshYouTubeKit(false);
      if (bridgeData && bridgeData.wordTimings) {
        _applyWordTimingsToState(bridgeData.wordTimings);
      }

      const vName = (SS.reelsVoiceId || "Emel").split("-")[2] || SS.reelsVoiceId;
      if (statusEl) {
        statusEl.textContent = bridgeData
          ? `✓ Kaydedildi • ${vName} (${(bridgeData.durationSec || 0).toFixed(1)}s, ${(bridgeData.wordTimings || []).length} kelime) ile güncellendi`
          : (SS.reelsVoiceEnabled
              ? "✓ Ayarlar kaydedildi • Köprü kapalı olduğu için tarayıcı sesi kullanıldı"
              : "✓ Ayarlar kaydedildi • Müzik + efekt ile güncellendi");
      }
      toast("💾 Değişiklikler kaydedildi & video yeniden oluşturuldu ✓");
      await startReelsPreview(bridgeData);
    } finally {
      if (btnMain) btnMain.disabled = false;
      if (btnQuick) btnQuick.disabled = false;
    }
  }

  function toggleReelsPreviewPlay() {
    if (SS.reelsPlaying) stopReelsPreview();
    else startReelsPreview();
  }

  function setReelsPreviewDuration(sec) {
    const isShorts = SS.previewMode === "shorts";
    const wasPlaying = SS.reelsPlaying;
    if (wasPlaying) stopReelsPreview();
    if (isShorts) {
      const val = Math.max(10, Math.min(18, parseInt(sec, 10) || 12));
      SS.shortsDuration = val;
      _saveShortsPrefsToLocal();
      _syncReelsTransportUI();
      _paintReelsCanvasAt(Math.min(SS.reelsElapsed, val));
      if (wasPlaying) startReelsPreview();
      return;
    }
    const val = Math.max(10, Math.min(18, parseInt(sec, 10) || 14));
    SS.reelsDuration = val;
    SS.config.reels_duration_seconds = val;
    const cfgSel = document.getElementById("ss-cfg-reels-dur");
    if (cfgSel && String(cfgSel.value) !== String(val)) cfgSel.value = String(val);
    _syncReelsTransportUI();
    renderPublishReadiness();
    renderAutopilotBanner();
    const durTag = document.getElementById("ss-reels-stage-dur");
    if (durTag) durTag.textContent = `${val} SN`;
    if (wasPlaying) startReelsPreview();
  }

  function toggleReelsMute() {
    SS.reelsMuted = !SS.reelsMuted;
    if (SS.reelsAudioEl) {
      SS.reelsAudioEl.volume = SS.reelsMuted ? 0 : Math.max(0.04, Math.min(0.45, Number(SS.reelsMusicVolume) || 0.16));
    }
    if (SS.reelsMuted && SS._shortsSfxStop) {
      try { SS._shortsSfxStop(); } catch (_) {}
      SS._shortsSfxStop = null;
    }
    if (SS.reelsMuted && SS.reelsVoiceAudioEl) {
      try { SS.reelsVoiceAudioEl.pause(); } catch (_) {}
    }
    if (SS.reelsMuted && ("speechSynthesis" in root)) {
      try { root.speechSynthesis.cancel(); } catch (_) {}
    }
    _syncReelsTransportUI();
  }

  function setPreviewMode(mode) {
    const next = mode === "shorts" ? "shorts" : (mode === "reels" ? "reels" : "feed");
    stopReelsPreview();
    SS.previewMode = next;
    document.querySelectorAll("[data-ss-pmode]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-ss-pmode") === next);
    });
    const titleEl = document.getElementById("ss-preview-card-title");
    const subEl = document.getElementById("ss-preview-card-sub");
    if (next === "shorts") {
      if (titleEl) titleEl.textContent = "YouTube Shorts Sinematik Feed (1080×1920)";
      if (subEl) subEl.textContent = "V1 Master 9:16 • Frame-0 kapak • YT güvenli alan • Prosedürel SFX + AI spiker";
    } else if (next === "reels") {
      if (titleEl) titleEl.textContent = "Instagram Reels Tam Ekran Sinematik (1080×1920)";
      if (subEl) subEl.textContent = "Tam ekran V1 Feed • Frame-0 kapak • 4:5 profil grid uyumlu • Viral kanca + takip kapanışı";
    } else {
      if (titleEl) titleEl.textContent = "Canlı 4:5 (1080×1350) Önizleme";
      if (subEl) subEl.textContent = "Birebir Instagram / Facebook / Telegram çıktısı";
    }
    if (!SS.reelsVoiceManual && (next === "reels" || next === "shorts")) {
      SS.reelsVoiceText = _buildClientVoiceoverScript(SS.form, next);
      const voTxt = document.getElementById("ss-reels-vo-text");
      if (voTxt) voTxt.value = SS.reelsVoiceText;
    }
    _syncReelsTransportUI();
    renderLivePreview();
  }

  /* =====================================================================
     YAYIN HAZIRLIĞI & HIZLI KANAL ÇİPLERİ
     ===================================================================== */
  function renderPublishReadiness() {
    const box = document.getElementById("ss-readiness-chips");
    if (!box) return;
    const dur = Math.max(10, Math.min(18, Number(SS.config.reels_duration_seconds || SS.reelsDuration) || 14));
    const igOn = SS.config.instagram_publish !== false;
    const reelsOn = Boolean(SS.config.instagram_reels_publish);
    const ytOn = Boolean(SS.config.youtube_shorts_publish);
    const fbOn = Boolean(SS.config.facebook_publish);
    const thOn = Boolean(SS.config.threads_publish);
    const tgOn = SS.config.telegram_channel_publish !== false;

    box.innerHTML =
      `<span class="ss-ch-chip ${igOn ? "on" : ""}">${igOn ? "✓" : "○"} IG Feed</span>` +
      `<button type="button" class="ss-ch-chip clickable ${reelsOn ? "reels-on" : ""}" title="Instagram Reels yayınını aç/kapat" onclick="window.KPRSocialStudio?.quickToggleReelsChannel()">🎬 REELS ${dur}s ${reelsOn ? "✓" : "(Kapalı • Aç)"}</button>` +
      `<button type="button" class="ss-ch-chip clickable ${ytOn ? "reels-on" : ""}" title="YouTube Shorts yayınını aç/kapat" onclick="window.KPRSocialStudio?.quickToggleYouTubeChannel()">▶️ YT Shorts ${dur}s ${ytOn ? "✓" : "(Kapalı • Aç)"}</button>` +
      `<span class="ss-ch-chip ${fbOn ? "on" : ""}">${fbOn ? "✓" : "○"} FB</span>` +
      `<span class="ss-ch-chip ${thOn ? "on" : ""}">${thOn ? "✓" : "○"} Threads</span>` +
      `<span class="ss-ch-chip ${tgOn ? "on" : ""}">${tgOn ? "✓" : "○"} TG</span>`;
  }

  async function quickToggleReelsChannel() {
    const nextVal = !Boolean(SS.config.instagram_reels_publish);
    SS.config.instagram_reels_publish = nextVal;
    SS.config.reels_duration_seconds = Math.max(10, Math.min(18, Number(SS.reelsDuration) || 14));
    const chk = document.getElementById("ss-cfg-ig-reels");
    if (chk) chk.checked = nextVal;
    const sel = document.getElementById("ss-cfg-reels-dur");
    if (sel) sel.value = String(SS.config.reels_duration_seconds);
    renderPublishReadiness();
    renderAutopilotBanner();

    if (root.KPRFirebase && root.KPRFirebase.getCurrentUser()) {
      try {
        await root.KPRFirebase.patronCallRpc("rpc_patron_social_config_set", { p_config: SS.config });
        toast(nextVal ? `🎬 Instagram Reels (${SS.config.reels_duration_seconds}s) aktif edildi ✓` : "Instagram Reels kapatıldı ✓");
      } catch (e) {
        toast("Reels ayarı kaydedilemedi: " + e.message);
      }
    } else {
      toast(nextVal ? "🎬 Reels önizleme için işaretlendi (Kaydetmek için Google oturumu bağlayın)" : "Reels kapatıldı");
    }
  }

  async function quickToggleYouTubeChannel() {
    const nextVal = !Boolean(SS.config.youtube_shorts_publish);
    SS.config.youtube_shorts_publish = nextVal;
    SS.config.reels_duration_seconds = Math.max(10, Math.min(18, Number(SS.reelsDuration) || 14));
    const chk = document.getElementById("ss-cfg-yt-shorts");
    if (chk) chk.checked = nextVal;
    renderPublishReadiness();
    renderAutopilotBanner();

    if (root.KPRFirebase && root.KPRFirebase.getCurrentUser()) {
      try {
        await root.KPRFirebase.patronCallRpc("rpc_patron_social_config_set", { p_config: SS.config });
        toast(nextVal ? `▶️ YouTube Shorts (${SS.config.reels_duration_seconds}s) aktif edildi ✓` : "YouTube Shorts kapatıldı ✓");
      } catch (e) {
        toast("YouTube Shorts ayarı kaydedilemedi: " + e.message);
      }
    } else {
      toast(nextVal ? "▶️ YouTube Shorts önizleme için işaretlendi (Kaydetmek için Google oturumu bağlayın)" : "YouTube Shorts kapatıldı");
    }
  }

  /* =====================================================================
     V1 MASTER 1080x1350 + 9:16 REELS CANLI ÖNİZLEME & RESIZEOBSERVER
     ===================================================================== */
  function _buildV1MasterInnerHtml(formObj, interactive = false) {
    const m = _resolveV1RenderModel(formObj);
    const ea = (key) => {
      if (!interactive) return "";
      const act = SS.activeEditField === key ? ' class="ss-edit-active"' : "";
      return `${act} data-ss-edit="${key}" title="Düzenlemek için tıklayın"`;
    };

    const metaHtml = m.metaItems
      .map((item, idx) => `<span${ea(`meta${idx}`)} style="display:inline-block;">${escHtml(item)}</span>`)
      .join('<span style="width:1px;height:14px;background:rgba(245,184,46,0.65);display:inline-block;"></span>');

    const line3Html = m.l3
      ? `<br><span${ea("line3")} style="display:inline-block;">${escHtml(m.l3)}</span>`
      : "";

    const scrimBg =
      `linear-gradient(180deg,` +
      `rgba(6,8,12,${m.sAlpha(0.72)}) 0%,` +
      `rgba(6,8,12,${m.sAlpha(0.22)}) 18%,` +
      `rgba(6,8,12,${m.sAlpha(0.02)}) 40%,` +
      `rgba(6,8,12,${m.sAlpha(0.34)}) 55%,` +
      `rgba(6,8,12,${m.sAlpha(0.88)}) 72%,` +
      `rgba(6,8,12,${m.sAlpha(0.98)}) 87%,` +
      `#06080c 100%)`;

    const wmOpacity = m.showWatermark ? "0.11" : "0";

    return (
      `<img src="${escHtml(m.bgUrl)}" alt="" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:center ${m.bgPosY}%;filter:contrast(1.06) saturate(1.04);pointer-events:none;">` +
      `<div style="position:absolute;inset:0;background:${scrimBg};pointer-events:none;"></div>` +
      `<div style="position:absolute;inset:28px;border:1px solid rgba(255,255,255,0.16);pointer-events:none;"></div>` +
      `<div style="position:absolute;top:34px;left:56px;right:56px;height:1px;background:linear-gradient(90deg,transparent,rgba(245,184,46,0.28) 20%,rgba(245,184,46,0.28) 80%,transparent);pointer-events:none;"></div>` +
      `<div style="position:absolute;top:27px;left:27px;width:22px;height:22px;border-top:2px solid #F5B82E;border-left:2px solid #F5B82E;pointer-events:none;"></div>` +
      `<div style="position:absolute;top:27px;right:27px;width:22px;height:22px;border-top:2px solid #F5B82E;border-right:2px solid #F5B82E;pointer-events:none;"></div>` +
      `<div style="position:absolute;bottom:27px;left:27px;width:22px;height:22px;border-bottom:2px solid #F5B82E;border-left:2px solid #F5B82E;pointer-events:none;"></div>` +
      `<div style="position:absolute;bottom:27px;right:27px;width:22px;height:22px;border-bottom:2px solid #F5B82E;border-right:2px solid #F5B82E;pointer-events:none;"></div>` +
      `<div style="position:absolute;top:50%;left:28px;width:12px;height:1px;background:rgba(245,184,46,0.55);pointer-events:none;"></div>` +
      `<div style="position:absolute;top:50%;right:28px;width:12px;height:1px;background:rgba(245,184,46,0.55);pointer-events:none;"></div>` +
      `<div style="position:absolute;top:28px;left:50%;width:1px;height:11px;background:rgba(245,184,46,0.65);pointer-events:none;"></div>` +
      `<div style="position:absolute;right:56px;top:152px;width:102px;height:102px;opacity:${wmOpacity};pointer-events:none;">${KPR_WATERMARK_SVG}</div>` +

      `<div style="position:absolute;top:52px;left:56px;right:56px;display:flex;align-items:center;justify-content:space-between;padding-bottom:18px;border-bottom:1px solid rgba(255,255,255,0.14);z-index:4;">` +
        `<div style="position:absolute;left:0;bottom:-1px;width:72px;height:2px;background:#F5B82E;pointer-events:none;"></div>` +
        `<div style="position:absolute;right:0;bottom:-1px;width:72px;height:2px;background:#F5B82E;pointer-events:none;"></div>` +
        `<div style="display:flex;align-items:center;gap:14px;">` +
          `<img src="/assets/img/kpr_brand_logo.png" alt="KPR" style="width:54px;height:54px;border-radius:50%;object-fit:cover;border:1.5px solid rgba(255,255,255,0.3);">` +
          `<div>` +
            `<div style="display:flex;align-items:center;gap:8px;"><span style="font-family:'Montserrat',sans-serif;font-weight:900;font-size:21px;letter-spacing:0.045em;color:#fff;">KAMU PERSONEL</span><span style="background:#c81e1e;color:#fff;font-family:'Montserrat',sans-serif;font-weight:800;font-size:14px;letter-spacing:0.1em;padding:4px 9px;border-radius:2px;">REHBERİ</span></div>` +
            `<div style="font-size:10.5px;font-weight:700;letter-spacing:0.26em;color:rgba(255,255,255,0.74);margin-top:6px;">GÜNCEL • DOĞRU • HIZLI</div>` +
          `</div>` +
        `</div>` +
        `<div style="text-align:right;">` +
          `<div${ea("top_badge")} style="display:inline-flex;align-items:center;gap:10px;font-family:'Montserrat',sans-serif;font-weight:800;font-size:18px;letter-spacing:0.14em;color:#F5B82E;"><span style="width:11px;height:11px;border-radius:50%;background:#ef4444;box-shadow:0 0 0 4px rgba(239,68,68,0.28);"></span>${escHtml(m.statusTxt)}</div>` +
          `<div style="margin-top:5px;"><span${ea("date_text")} style="display:inline-block;font-size:11px;font-weight:600;letter-spacing:0.2em;color:rgba(255,255,255,0.62);">${escHtml(m.dateStamp)}</span></div>` +
        `</div>` +
      `</div>` +

      `<div style="position:absolute;left:66px;right:66px;bottom:112px;text-align:center;z-index:4;">` +
        `<div style="display:inline-flex;align-items:center;gap:14px;margin-bottom:18px;font-family:'Montserrat',sans-serif;font-weight:700;font-size:14px;letter-spacing:0.28em;color:rgba(255,255,255,0.88);">` +
          `<span style="display:inline-flex;align-items:center;gap:6px;pointer-events:none;"><span style="width:52px;height:1px;background:linear-gradient(90deg,transparent,#F5B82E);"></span><span style="width:5px;height:5px;background:#F5B82E;transform:rotate(45deg);"></span></span>` +
          `<span${ea("eyebrow_text")} style="display:inline-block;">${escHtml(m.eyebrowTxt)}</span>` +
          `<span style="display:inline-flex;align-items:center;gap:6px;pointer-events:none;"><span style="width:5px;height:5px;background:#F5B82E;transform:rotate(45deg);"></span><span style="width:52px;height:1px;background:linear-gradient(90deg,#F5B82E,transparent);"></span></span>` +
        `</div>` +
        `<div style="font-family:'Barlow Condensed','Montserrat',sans-serif;font-weight:800;font-size:${m.hSize}px;line-height:1.01;letter-spacing:0.015em;color:#fff;text-shadow:0 8px 30px rgba(0,0,0,0.68);">` +
          `<span${ea("line1")} style="display:inline-block;">${escHtml(m.l1)}</span><br>` +
          `<span${ea("line2")} style="display:inline-block;color:#F5B82E;">${escHtml(m.l2)}</span>` +
          line3Html +
        `</div>` +
        `<div style="display:flex;align-items:center;justify-content:center;gap:14px;margin:28px auto 22px;width:560px;pointer-events:none;">` +
          `<div style="flex:1;height:1px;background:linear-gradient(90deg,transparent,rgba(245,184,46,0.82));"></div>` +
          `<div style="width:1px;height:10px;background:rgba(255,255,255,0.35);"></div>` +
          `<div style="width:8px;height:8px;border:1.5px solid #F5B82E;transform:rotate(45deg);"></div>` +
          `<div style="width:1px;height:10px;background:rgba(255,255,255,0.35);"></div>` +
          `<div style="flex:1;height:1px;background:linear-gradient(90deg,rgba(245,184,46,0.82),transparent);"></div>` +
        `</div>` +
        `<div style="display:inline-flex;align-items:center;justify-content:center;gap:18px;font-family:'Montserrat',sans-serif;font-weight:700;font-size:15.5px;letter-spacing:0.13em;color:rgba(255,255,255,0.92);">${metaHtml}</div>` +
        `<div style="margin-top:16px;font-size:16px;font-weight:500;letter-spacing:0.04em;color:rgba(255,255,255,0.64);"><span${ea("cue_prefix")} style="display:inline-block;">${escHtml(m.cuePrefix)}</span> <strong${ea("cue_highlight")} style="color:#F5B82E;font-weight:700;display:inline-block;">${escHtml(m.cueHighlight)}</strong></div>` +
      `</div>` +

      `<div style="position:absolute;bottom:48px;left:56px;right:56px;display:grid;grid-template-columns:1fr auto 1fr;align-items:center;padding-top:15px;border-top:1px solid rgba(255,255,255,0.14);z-index:4;">` +
        `<div style="position:absolute;left:50%;top:-1px;transform:translateX(-50%);width:120px;height:2px;background:#F5B82E;pointer-events:none;"></div>` +
        `<div style="font-size:14px;font-weight:600;color:rgba(255,255,255,0.62);">@kamupersonelrehberi</div>` +
        `<div style="padding:0 24px;border-left:1px solid rgba(255,255,255,0.16);border-right:1px solid rgba(255,255,255,0.16);font-family:'Montserrat',sans-serif;font-size:15px;font-weight:800;letter-spacing:0.14em;color:#fff;">KAMUPERSONELREHBERINIZ.ME</div>` +
        `<div style="text-align:right;"><span${ea("source_text")} style="display:inline-block;font-size:13px;font-weight:600;color:rgba(255,255,255,0.56);">${escHtml(m.sourceTxt)}</span></div>` +
      `</div>`
    );
  }

  function _computeStageGeometry(container) {
    const availW = container ? container.clientWidth : 0;
    const safeW = availW > 0 ? availW : 320;
    if (_isVideoMode()) {
      const targetW = Math.min(safeW, 340);
      const scale = targetW / 1080;
      return {
        mode: SS.previewMode,
        availW: safeW,
        targetW: Math.round(1080 * scale),
        targetH: Math.round(1920 * scale),
        scale
      };
    }
    const targetW = Math.min(safeW, 420);
    const scale = targetW / 1080;
    return {
      mode: "feed",
      availW: safeW,
      targetW: Math.round(1080 * scale),
      targetH: Math.round(1350 * scale),
      scale
    };
  }

  function _applyLiveScaleOnly() {
    const container = document.getElementById("ss-live-preview-stage");
    if (!container || !container.clientWidth) return;
    const geom = _computeStageGeometry(container);
    SS._lastStageWidth = container.clientWidth;
    container.style.height = geom.targetH + "px";
    const box = container.querySelector("[data-ss-scale-box]");
    const canvas = container.querySelector("[data-ss-scale-canvas]");
    if (box) {
      box.style.width = geom.targetW + "px";
      box.style.height = geom.targetH + "px";
    }
    if (canvas) {
      canvas.style.transform = `scale(${geom.scale})`;
    }
  }

  function _bindPreviewResize() {
    if (SS._previewResizeBound) return;
    SS._previewResizeBound = true;
    let timer = null;
    const onResize = () => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        const container = document.getElementById("ss-live-preview-stage");
        if (!container || !container.clientWidth) return;
        if (Math.abs(container.clientWidth - (SS._lastStageWidth || 0)) < 2) return;
        if (SS.reelsPlaying) _applyLiveScaleOnly();
        else renderLivePreview();
      }, 90);
    };
    root.addEventListener("resize", onResize);
    if (typeof ResizeObserver === "function") {
      const container = document.getElementById("ss-live-preview-stage");
      if (container) {
        SS._previewRO = new ResizeObserver(onResize);
        SS._previewRO.observe(container);
      }
    }
  }

  function renderLivePreview() {
    const container = document.getElementById("ss-live-preview-stage");
    if (!container) return;
    _bindStageDirectEdit();
    if (SS.reelsPlaying) stopReelsPreview();

    const bgUrl = resolveStockPreviewSrc(SS.form.photo_url);
    const isInteractive = SS.previewMode === "feed" && SS.studioEditMode;
    const v1Inner = _buildV1MasterInnerHtml(SS.form, isInteractive);
    const geom = _computeStageGeometry(container);
    SS._lastStageWidth = container.clientWidth || geom.availW;
    container.style.height = geom.targetH + "px";

    if (_isVideoMode()) {
      const isShorts = SS.previewMode === "shorts";
      const playAccent = isShorts ? "#EF4444" : "#F5B82E";
      const playBorder = isShorts ? "rgba(239,68,68,0.9)" : "rgba(245,184,46,0.9)";
      container.innerHTML =
        `<div data-ss-scale-box="1" style="position:relative;width:${geom.targetW}px;height:${geom.targetH}px;margin:0 auto;overflow:hidden;border-radius:12px;cursor:pointer;" onclick="window.KPRSocialStudio?.toggleReelsPreviewPlay()">` +
          `<div data-ss-scale-canvas="1" style="position:relative;width:1080px;height:1920px;transform:scale(${geom.scale});transform-origin:top left;background:#05070b;overflow:hidden;">` +
            `<canvas id="ss-reels-canvas" width="1080" height="1920" style="display:block;width:1080px;height:1920px;"></canvas>` +
            `<div id="ss-reels-play-overlay" style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;transition:opacity 180ms;pointer-events:none;">` +
              `<div style="width:124px;height:124px;border-radius:50%;background:rgba(9,9,11,0.62);border:2.5px solid ${playBorder};display:flex;align-items:center;justify-content:center;box-shadow:0 14px 42px rgba(0,0,0,0.65);">` +
                `<svg width="48" height="48" viewBox="0 0 24 24" fill="${playAccent}"><polygon points="6,4 20,12 6,20"/></svg>` +
              `</div>` +
            `</div>` +
          `</div>` +
        `</div>`;

      const dur = _activeVideoDuration();
      const voText = (SS.reelsVoiceText || _buildClientVoiceoverScript(SS.form) || "").trim();
      const m = _resolveV1RenderModel(SS.form);
      const previewForm = Object.assign({}, SS.form, { meta_items: m.metaItems });
      const logoUrl = _resolveActiveLogoUrl();
      const renderToken = Date.now() + Math.random();
      SS._reelsRenderToken = renderToken;

      const engine = isShorts ? root.KPRShortsCanvas : root.KPRReelsCanvas;
      const defaultT = 0.05;
      _syncAutoThemeVideoClip(SS.form.photo_theme);
      SS._reelsRenderState = {
        form: previewForm,
        durationSec: dur,
        style: SS.reelsStyle || "auto",
        theme: SS.shortsTheme || "auto",
        cameraMode: isShorts ? (SS.shortsCameraMode || "gimbal_orbit") : (SS.reelsCameraMode || "gimbal_orbit"),
        safeProfile: isShorts ? "shorts" : "reels",
        showSubtitles: isShorts ? Boolean(SS.shortsSubtitles !== false) : Boolean(SS.reelsSubtitles !== false),
        showSafeZone: isShorts ? Boolean(SS.shortsSafeZone !== false) : Boolean(SS.reelsSafeZone),
        phrases: engine ? engine.buildWordPhrases(voText, dur) : [],
        bgImg: null,
        logoImg: null,
        bgVideoEl: SS.activeBgVideoEl || null
      };
      _paintReelsCanvasAt(SS.reelsElapsed || defaultT);

      if (engine) {
        Promise.all([
          engine.loadCorsImage(bgUrl),
          engine.loadCorsImage(logoUrl)
        ]).then(([bImg, lImg]) => {
          if (SS._reelsRenderToken !== renderToken || !SS._reelsRenderState) return;
          SS._reelsRenderState.bgImg = bImg;
          SS._reelsRenderState.logoImg = lImg;
          _paintReelsCanvasAt(SS.reelsElapsed || defaultT);
        });
      }
    } else {
      container.innerHTML =
        `<div data-ss-scale-box="1" style="position:relative;width:${geom.targetW}px;height:${geom.targetH}px;margin:0 auto;overflow:hidden;border-radius:10px;">` +
          `<div data-ss-scale-canvas="1" style="position:relative;width:1080px;height:1350px;transform:scale(${geom.scale});transform-origin:top left;background:#06080c;color:#fff;font-family:'Plus Jakarta Sans','Inter',sans-serif;overflow:hidden;border-radius:18px;">` +
            v1Inner +
          `</div>` +
        `</div>`;
    }

    _syncReelsTransportUI();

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
      tipsEl.textContent = algo.tips.length ? ("İpucu: " + algo.tips.join(" • ")) : "Mükemmel! V1 Master vitrin dengesi hazır.";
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

  function _drawImageCover(ctx, img, x, y, w, h, posYFrac = 0.2) {
    const iw = img.naturalWidth || img.width || w;
    const ih = img.naturalHeight || img.height || h;
    const scale = Math.max(w / iw, h / ih);
    const sw = w / scale;
    const sh = h / scale;
    const sx = Math.max(0, (iw - sw) / 2);
    const clampedY = Math.max(0, Math.min(1, Number.isFinite(posYFrac) ? posYFrac : 0.2));
    const sy = Math.max(0, (ih - sh) * clampedY);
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
    toast("1080×1350 V1 Master HD görsel hazırlanıyor...");
    if (document.fonts && document.fonts.ready) {
      try { await document.fonts.ready; } catch (_) {}
    }
    const canvas = document.createElement("canvas");
    canvas.width = 1080;
    canvas.height = 1350;
    const ctx = canvas.getContext("2d");
    const m = _resolveV1RenderModel(SS.form);
    const wmUri = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(KPR_WATERMARK_SVG);

    const [bgImg, brandImg, wmImg] = await Promise.all([
      _loadImage(m.bgUrl),
      _loadImage("/assets/img/kpr_brand_logo.png"),
      m.showWatermark ? _loadImage(wmUri) : Promise.resolve(null)
    ]);

    ctx.fillStyle = "#06080c";
    ctx.fillRect(0, 0, 1080, 1350);
    if (bgImg) {
      _drawImageCover(ctx, bgImg, 0, 0, 1080, 1350, m.bgPosY / 100);
    }

    const scrim = ctx.createLinearGradient(0, 0, 0, 1350);
    scrim.addColorStop(0.00, `rgba(6,8,12,${m.sAlpha(0.72)})`);
    scrim.addColorStop(0.18, `rgba(6,8,12,${m.sAlpha(0.22)})`);
    scrim.addColorStop(0.40, `rgba(6,8,12,${m.sAlpha(0.02)})`);
    scrim.addColorStop(0.55, `rgba(6,8,12,${m.sAlpha(0.36)})`);
    scrim.addColorStop(0.72, `rgba(6,8,12,${m.sAlpha(0.90)})`);
    scrim.addColorStop(0.87, `rgba(6,8,12,${m.sAlpha(0.98)})`);
    scrim.addColorStop(1.00, "#06080c");
    ctx.fillStyle = scrim;
    ctx.fillRect(0, 0, 1080, 1350);

    // Mimari ince çerçeve + 4 altın L-köşebent + kayıt çentikleri
    ctx.strokeStyle = "rgba(255,255,255,0.16)";
    ctx.lineWidth = 1;
    ctx.strokeRect(28.5, 28.5, 1023, 1293);

    ctx.strokeStyle = "#F5B82E";
    ctx.lineWidth = 2;
    const drawCorner = (x, y, dx, dy) => {
      ctx.beginPath();
      ctx.moveTo(x + dx * 22, y); ctx.lineTo(x, y); ctx.lineTo(x, y + dy * 22);
      ctx.stroke();
    };
    drawCorner(28, 28, 1, 1);
    drawCorner(1052, 28, -1, 1);
    drawCorner(28, 1322, 1, -1);
    drawCorner(1052, 1322, -1, -1);

    ctx.strokeStyle = "rgba(245,184,46,0.58)";
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(28, 675); ctx.lineTo(40, 675); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(1040, 675); ctx.lineTo(1052, 675); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(540, 28); ctx.lineTo(540, 39); ctx.stroke();

    if (m.showWatermark && wmImg) {
      ctx.save();
      ctx.globalAlpha = 0.11;
      ctx.drawImage(wmImg, 922, 152, 102, 102);
      ctx.restore();
    }

    // Üst Masthead çizgisi + çift altın uç
    ctx.strokeStyle = "rgba(255,255,255,0.14)";
    ctx.beginPath(); ctx.moveTo(56, 124); ctx.lineTo(1024, 124); ctx.stroke();
    ctx.fillStyle = "#F5B82E";
    ctx.fillRect(56, 123, 72, 2);
    ctx.fillRect(952, 123, 72, 2);

    if (brandImg) {
      ctx.save();
      ctx.beginPath(); ctx.arc(83, 79, 27, 0, Math.PI * 2); ctx.clip();
      ctx.drawImage(brandImg, 56, 52, 54, 54);
      ctx.restore();
      ctx.strokeStyle = "rgba(255,255,255,0.3)";
      ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.arc(83, 79, 27, 0, Math.PI * 2); ctx.stroke();
    }
    ctx.textAlign = "left";
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "900 21px Montserrat, Inter, Arial, sans-serif";
    ctx.fillText("KAMU PERSONEL", 124, 78);
    const kpW = ctx.measureText("KAMU PERSONEL").width;
    ctx.fillStyle = "#C81E1E";
    ctx.fillRect(124 + kpW + 10, 58, 92, 24);
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "800 14px Montserrat, Inter, Arial, sans-serif";
    ctx.fillText("REHBERİ", 124 + kpW + 19, 75);
    ctx.fillStyle = "rgba(255,255,255,0.74)";
    ctx.font = "700 10.5px Montserrat, Inter, Arial, sans-serif";
    ctx.fillText("GÜNCEL  •  DOĞRU  •  HIZLI", 124, 98);

    ctx.textAlign = "right";
    ctx.fillStyle = "#F5B82E";
    ctx.font = "800 18px Montserrat, Inter, Arial, sans-serif";
    ctx.fillText(m.statusTxt, 1024, 77);
    const stW = ctx.measureText(m.statusTxt).width;
    ctx.fillStyle = "#EF4444";
    ctx.beginPath(); ctx.arc(1024 - stW - 16, 71, 5.5, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "rgba(255,255,255,0.62)";
    ctx.font = "600 11px Montserrat, Inter, Arial, sans-serif";
    ctx.fillText(m.dateStamp, 1024, 97);

    // Saf V1 Barlow Condensed 800 Vitrin Başlığı (2 veya 3 satır + headline_scale birebir)
    const baseBottom = 1130;
    const lineH = Math.round(m.hSize * 1.03);
    const hasL3 = Boolean(m.l3);
    const yBottomLine = baseBottom - 62;
    const y3 = yBottomLine;
    const y2 = hasL3 ? (y3 - lineH) : yBottomLine;
    const y1 = y2 - lineH;

    ctx.textAlign = "center";
    ctx.fillStyle = "rgba(255,255,255,0.88)";
    ctx.font = "700 14px Montserrat, Inter, Arial, sans-serif";
    ctx.fillText(m.eyebrowTxt, 540, y1 - m.hSize + 4);
    const ebW = ctx.measureText(m.eyebrowTxt).width;
    ctx.strokeStyle = "#F5B82E";
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(540 - ebW / 2 - 70, y1 - m.hSize - 1); ctx.lineTo(540 - ebW / 2 - 18, y1 - m.hSize - 1); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(540 + ebW / 2 + 18, y1 - m.hSize - 1); ctx.lineTo(540 + ebW / 2 + 70, y1 - m.hSize - 1); ctx.stroke();

    ctx.shadowColor = "rgba(0,0,0,0.68)";
    ctx.shadowBlur = 24;
    ctx.shadowOffsetY = 6;
    ctx.font = `800 ${m.hSize}px "Barlow Condensed", Montserrat, Arial, sans-serif`;
    ctx.fillStyle = "#FFFFFF";
    ctx.fillText(m.l1, 540, y1, 950);
    ctx.fillStyle = "#F5B82E";
    ctx.fillText(m.l2, 540, y2, 950);
    if (hasL3) {
      ctx.fillStyle = "#FFFFFF";
      ctx.fillText(m.l3, 540, y3, 950);
    }
    ctx.shadowBlur = 0;
    ctx.shadowOffsetY = 0;

    // Elmaslı ayırıcı
    const divY = yBottomLine + 34;
    ctx.strokeStyle = "rgba(245,184,46,0.75)";
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(260, divY); ctx.lineTo(516, divY); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(564, divY); ctx.lineTo(820, divY); ctx.stroke();
    ctx.save();
    ctx.translate(540, divY);
    ctx.rotate(Math.PI / 4);
    ctx.strokeStyle = "#F5B82E";
    ctx.lineWidth = 1.5;
    ctx.strokeRect(-4, -4, 8, 8);
    ctx.restore();

    ctx.fillStyle = "rgba(255,255,255,0.92)";
    ctx.font = "700 15.5px Montserrat, Inter, Arial, sans-serif";
    ctx.fillText(m.metaItems.join("   |   "), 540, divY + 38, 940);

    // Alt yönlendirme + altın vurgu (yan yana ortalı)
    ctx.font = "500 16px Inter, Arial, sans-serif";
    const preW = ctx.measureText(m.cuePrefix + " ").width;
    ctx.font = "700 16px Inter, Arial, sans-serif";
    const hiW = ctx.measureText(m.cueHighlight).width;
    const startX = 540 - (preW + hiW) / 2;
    ctx.textAlign = "left";
    ctx.fillStyle = "rgba(255,255,255,0.64)";
    ctx.font = "500 16px Inter, Arial, sans-serif";
    ctx.fillText(m.cuePrefix + " ", startX, divY + 72);
    ctx.fillStyle = "#F5B82E";
    ctx.font = "700 16px Inter, Arial, sans-serif";
    ctx.fillText(m.cueHighlight, startX + preW, divY + 72);

    ctx.strokeStyle = "rgba(255,255,255,0.14)";
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(56, 1266); ctx.lineTo(1024, 1266); ctx.stroke();
    ctx.fillStyle = "#F5B82E";
    ctx.fillRect(480, 1265, 120, 2);

    ctx.textAlign = "left";
    ctx.fillStyle = "rgba(255,255,255,0.62)";
    ctx.font = "600 14px Inter, Arial, sans-serif";
    ctx.fillText("@kamupersonelrehberi", 56, 1296);

    ctx.textAlign = "center";
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "800 15px Montserrat, Inter, Arial, sans-serif";
    ctx.fillText("KAMUPERSONELREHBERINIZ.ME", 540, 1296);

    ctx.textAlign = "right";
    ctx.fillStyle = "rgba(255,255,255,0.56)";
    ctx.font = "600 13px Inter, Arial, sans-serif";
    ctx.fillText(m.sourceTxt, 1024, 1296);

    const a = document.createElement("a");
    a.download = `kpr-v1-master-1080x1350-${Date.now()}.jpg`;
    a.href = canvas.toDataURL("image/jpeg", 0.94);
    a.click();
    toast("1080×1350 V1 Master HD görsel indirildi ✓");
  }

  function _copyTextSafe(text, okMsg) {
    const val = String(text || "");
    if (!val.trim()) {
      toast("Kopyalanacak metin boş.");
      return Promise.resolve(false);
    }
    const fallbackCopy = () => {
      try {
        const ta = document.createElement("textarea");
        ta.value = val;
        ta.setAttribute("readonly", "readonly");
        ta.style.cssText = "position:fixed;left:-9999px;top:0;opacity:0;";
        document.body.appendChild(ta);
        ta.select();
        ta.setSelectionRange(0, val.length);
        const ok = document.execCommand("copy");
        ta.remove();
        if (ok) toast(okMsg || "Kopyalandı ✓");
        else toast("Otomatik kopyalama engellendi; metni seçip kopyalayın.");
        return ok;
      } catch (_) {
        toast("Kopyalama başarısız oldu; metni elle seçip kopyalayın.");
        return false;
      }
    };
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      return navigator.clipboard.writeText(val).then(() => {
        toast(okMsg || "Kopyalandı ✓");
        return true;
      }).catch(() => fallbackCopy());
    }
    return Promise.resolve(fallbackCopy());
  }

  function copyCaption() {
    return _copyTextSafe(SS.form.caption || "", "Açıklama kopyalandı ✓");
  }

  /* =====================================================================
     YOUTUBE SHORTS HAZIR KOPYALA-YAPIŞTIR YAYIN PAKETİ (SEO + CTR + ETİKET)
     ===================================================================== */
  function _resolvePortalLinkForForm(formObj = SS.form) {
    if (formObj.portal_link && /^https?:\/\//i.test(formObj.portal_link)) {
      return formObj.portal_link;
    }
    const sid = String(formObj.source_id || "").trim();
    const st = String(formObj.source_type || "job").toLowerCase();
    if (st === "job" && sid && /^\d+$/.test(sid)) {
      return `https://kamupersonelrehberiniz.me/?ilan=${sid}`;
    }
    if ((st === "news" || st === "editorial") && sid) {
      return `https://kamupersonelrehberiniz.me/haber/${encodeURIComponent(sid)}/`;
    }
    return "https://kamupersonelrehberiniz.me/";
  }

  function _cleanYtText(s) {
    return String(s || "").replace(/[<>]/g, "").replace(/\s+/g, " ").trim();
  }

  function _buildYouTubeShortsKit(formObj = SS.form) {
    const isNews = (formObj.template_type || "") === "son_dakika_bulten";
    const link = _resolvePortalLinkForForm(formObj);
    const instRaw = _cleanYtText(formObj.raw_institution || formObj.institution_chip || formObj.headline || "Kamu Kurumu");
    const subRaw = _cleanYtText(formObj.subheadline || (isNews ? "Resmî Duyuru" : "Personel Alımı"));
    const rows = Array.isArray(formObj.rows) ? formObj.rows.filter((r) => r && (r.label || r.value)) : [];

    // 1. Başlık (<= 100 karakter, #Shorts tek kez ve sonda)
    let baseTitle = isNews
      ? _cleanYtText(formObj.raw_headline || formObj.headline || instRaw)
      : _cleanYtText(`${instRaw} — ${subRaw}`);
    baseTitle = baseTitle.replace(/\s*#shorts\b/gi, "").replace(/[|•\-–—]+$/, "").trim();
    const titleSuffix = " #Shorts";
    const maxHead = 100 - titleSuffix.length;
    if (baseTitle.length > maxHead) {
      let cut = baseTitle.slice(0, maxHead - 1).trim();
      if (cut.lastIndexOf(" ") > 24) cut = cut.slice(0, cut.lastIndexOf(" "));
      baseTitle = cut.replace(/[\s\-–—:,;.]+$/, "") + "…";
    }
    const title = `${baseTitle}${titleSuffix}`;

    // 2. Hashtagler (Shorts için temiz 5 etiket)
    const instTag = instRaw
      .replace(/T\.?\s*C\.?\s*/gi, "")
      .replace(/[^a-zA-ZçğıöşüÇĞİÖŞÜ0-9]+/g, "")
      .slice(0, 24);
    const hashList = isNews
      ? ["#Shorts", "#KamuHaberleri", "#KPSS", "#Memur", "#KamuPersonelRehberi"]
      : ["#Shorts", "#KamuPersonelAlımı", "#KPSS", "#MemurAlımı", instTag ? `#${instTag}` : "#KamuPersonelRehberi"];
    const uniqueHashes = [];
    const seenH = new Set();
    hashList.forEach((h) => {
      const k = h.toLocaleLowerCase("tr-TR");
      if (h.length > 2 && !seenH.has(k)) {
        seenH.add(k);
        uniqueHashes.push(h);
      }
    });
    const hashtags = uniqueHashes.slice(0, 5).join(" ");

    // 3. SEO Uyumlu Açıklama
    const bulletLines = rows.slice(0, 5).map((r) => `• ${_cleanYtText(r.label)}: ${_cleanYtText(r.value)}`);
    const descParts = [
      isNews ? `🚨 ${baseTitle}` : `📢 ${instRaw} — ${subRaw}`,
      "",
      bulletLines.length ? bulletLines.join("\n") : (isNews ? "Resmî kaynaklardan doğrulanmış kamu gündemi özeti." : "Başvuru şartları ve resmî kılavuz detayları aşağıda yer almaktadır."),
      "",
      `🌐 Resmî Kılavuz ve Detaylar:\n${link}`,
      "",
      "🔔 Her gün güncel kamu personeli, memur, işçi alımları ve KPSS rehberleri için kanalımıza abone olmayı unutmayın!",
      "",
      hashtags
    ];
    const description = descParts.join("\n").replace(/[<>]/g, "").slice(0, 4800).trim();

    // 4. Etiketler (Tags — virgüllü, <= 460 karakter)
    const cityRow = rows.find((r) => /şehir|yer|il/i.test(String(r.label || "")));
    const baseTags = isNews
      ? [
          "Shorts", "Kamu Haberleri", "KPSS", "Memur", "Kamu Personel Rehberi",
          "Son Dakika", "Memur Haberleri", "Resmi Gazete", "Atama", "Kamu Duyurusu"
        ]
      : [
          "Shorts", "Kamu Personel Alımı", "Memur Alımı", "KPSS", "Kamu Personel Rehberi",
          "Yeni İlan", "Sözleşmeli Personel", "İş İlanları", "KPSS 2026", "KPSS 2027", "Resmi Gazete"
        ];
    if (instRaw && instRaw.length <= 36) baseTags.push(instRaw);
    if (cityRow && cityRow.value && !/türkiye/i.test(cityRow.value)) {
      baseTags.push(`${_cleanYtText(cityRow.value).slice(0, 22)} İş İlanları`);
    }
    const tagsOut = [];
    const seenT = new Set();
    let tagLen = 0;
    for (const rawT of baseTags) {
      const cleanT = _cleanYtText(rawT).replace(/#/g, "").slice(0, 40).trim();
      if (!cleanT) continue;
      const k = cleanT.toLocaleLowerCase("tr-TR");
      if (seenT.has(k)) continue;
      const addLen = cleanT.length + (tagsOut.length ? 2 : 0);
      if (tagLen + addLen > 460) break;
      seenT.add(k);
      tagsOut.push(cleanT);
      tagLen += addLen;
    }
    const tags = tagsOut.join(", ");

    // 5. Sabitlenecek İlk Yorum
    const pinned = isNews
      ? `📌 Bu düzenleme hakkında siz ne düşünüyorsunuz? Yorumlarda paylaşın!\n\n👉 Resmî duyuru metni ve tüm detaylar:\n${link}`
      : `📌 Hangi il ve kadrodan ilan bekliyorsunuz? Yorumlara yazın, yeni alımlarda hemen bildirelim!\n\n👉 Resmî başvuru kılavuzu ve şartlar:\n${link}`;

    return { title, description, tags, pinned, hashtags };
  }

  function computeYouTubeShortsScore() {
    let score = 40;
    const tips = [];
    const title = String(SS.ytKit.title || "");
    const desc = String(SS.ytKit.description || "");
    const tags = String(SS.ytKit.tags || "");
    const dur = _activeVideoDuration("shorts");

    if (title.length >= 25 && title.length <= 100 && /#shorts/i.test(title)) score += 20;
    else tips.push("Başlığı 25-100 karakter arasında tutup #Shorts ekleyin");

    if (desc.includes("kamupersonelrehberiniz.me")) score += 15;
    else tips.push("Açıklamaya site bağlantısını ekleyin");

    if (tags.split(",").filter((x) => x.trim()).length >= 6 && tags.length <= 500) score += 15;
    else tips.push("En az 6 alakalı etiket girin (<=500 kar)");

    if (dur >= 15 && dur <= 30) score += 5;
    if ((SS.shortsSfxPreset || "soft") !== "off") score += 5;
    else tips.push("İzleyici tutma için Yumuşak SFX açın");

    return { score: Math.min(100, score), tips };
  }

  function _syncYouTubeKitUI() {
    const setVal = (id, v) => {
      const el = document.getElementById(id);
      if (el && el.value !== String(v || "")) el.value = String(v || "");
    };
    setVal("ss-yt-title-inp", SS.ytKit.title);
    setVal("ss-yt-desc-inp", SS.ytKit.description);
    setVal("ss-yt-tags-inp", SS.ytKit.tags);
    setVal("ss-yt-pin-inp", SS.ytKit.pinned);
    setVal("ss-yt-hash-inp", SS.ytKit.hashtags);

    const tCnt = document.getElementById("ss-yt-title-cnt");
    if (tCnt) {
      const n = String(SS.ytKit.title || "").length;
      tCnt.textContent = `${n}/100`;
      tCnt.classList.toggle("over", n > 100);
    }
    const dCnt = document.getElementById("ss-yt-desc-cnt");
    if (dCnt) {
      const n = String(SS.ytKit.description || "").length;
      dCnt.textContent = `${n}/5000`;
      dCnt.classList.toggle("over", n > 5000);
    }
    const gCnt = document.getElementById("ss-yt-tags-cnt");
    if (gCnt) {
      const n = String(SS.ytKit.tags || "").length;
      gCnt.textContent = `${n}/500`;
      gCnt.classList.toggle("over", n > 500);
    }

    const sc = computeYouTubeShortsScore();
    const scEl = document.getElementById("ss-yt-kit-score");
    if (scEl) {
      scEl.textContent = `Shorts Skor: ${sc.score}/100`;
      scEl.className = sc.score >= 85 ? "badge badge-ok" : "badge";
    }
    const tipsEl = document.getElementById("ss-yt-kit-tips");
    if (tipsEl) {
      tipsEl.textContent = sc.tips.length
        ? "💡 İpucu: " + sc.tips.join(" • ")
        : "✅ Algoritma uyumlu: Başlık, SEO açıklaması, etiketler ve SFX hazır!";
    }
  }

  function refreshYouTubeKit(force = false) {
    if (force) SS.ytKit.manual = {};
    const built = _buildYouTubeShortsKit(SS.form);
    ["title", "description", "tags", "pinned", "hashtags"].forEach((k) => {
      if (force || !SS.ytKit.manual[k]) {
        SS.ytKit[k] = built[k];
      }
    });
    _syncYouTubeKitUI();
    if (force) toast("📋 YouTube Shorts yayın paketi güncellendi ✓");
  }

  function onYouTubeKitInput(field, val) {
    if (!["title", "description", "tags", "pinned", "hashtags"].includes(field)) return;
    SS.ytKit.manual[field] = true;
    SS.ytKit[field] = String(val || "");
    _syncYouTubeKitUI();
  }

  function copyYouTubeField(field) {
    const map = {
      title: ["title", "YouTube Başlık kopyalandı ✓"],
      description: ["description", "YouTube Açıklama kopyalandı ✓"],
      tags: ["tags", "YouTube Etiketler (Tags) kopyalandı ✓"],
      pinned: ["pinned", "Sabitlenecek ilk yorum kopyalandı ✓"],
      hashtags: ["hashtags", "Hashtagler kopyalandı ✓"]
    };
    const entry = map[field];
    if (!entry) return;
    return _copyTextSafe(SS.ytKit[entry[0]] || "", entry[1]);
  }

  function copyAllYouTubeKit() {
    const bundle =
      `=== YOUTUBE SHORTS BAŞLIK ===\n${SS.ytKit.title || ""}\n\n` +
      `=== AÇIKLAMA ===\n${SS.ytKit.description || ""}\n\n` +
      `=== ETİKETLER (TAGS) ===\n${SS.ytKit.tags || ""}\n\n` +
      `=== SABİTLENECEK İLK YORUM ===\n${SS.ytKit.pinned || ""}\n\n` +
      `=== HASHTAGLER ===\n${SS.ytKit.hashtags || ""}`;
    return _copyTextSafe(bundle, "📦 Tüm YouTube Shorts paketi kopyalandı ✓");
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
    const mappedType = _normalizeEnqueueSourceType(formObj.source_type);
    const sidStr = String(formObj.source_id || "").trim();
    if (sidStr && ["job", "news", "editorial", "raw_news"].includes(mappedType)) {
      const blockInfo = _getQueueBlockInfo();
      const dupMatch = mappedType === "job"
        ? blockInfo.jobStatusMap.get(sidStr)
        : blockInfo.newsStatusMap.get(sidStr);
      if (dupMatch) {
        const stLabel = dupMatch.status === "published"
          ? "YAYINLANMIŞ (Yayında)"
          : (dupMatch.status === "approved" ? "ONAYLI KUYRUKTA" : (dupMatch.status === "paused" ? "DURAKLATILMIŞ" : "ONAY KUYRUĞUNDA"));
        if (!confirm(`⚠️ DİKKAT: Bu içerik zaten #${dupMatch.id} numaralı kayıt ile "${stLabel}" durumunda!\n\nAynı içeriği tekrar kuyruğa eklemek istediğinizden emin misiniz?`)) {
          return false;
        }
      }
    }
    const algo = computeClientAlgoScore(formObj);
    const waitMin = Number(SS.config.approval_wait_minutes) || 30;
    const m = _resolveV1RenderModel(formObj);
    const payloadJson = {
      top_badge: m.statusTxt,
      top_right_tag: m.eyebrowTxt,
      eyebrow_text: m.eyebrowTxt,
      date_text: m.dateStamp,
      institution_chip: formObj.institution_chip,
      line1: m.l1,
      line2: m.l2,
      line3: m.l3,
      raw_institution: formObj.raw_institution || "",
      raw_headline: formObj.raw_headline || "",
      raw_position: formObj.raw_position || "",
      line3_manual: Boolean(formObj.line3_manual),
      is_upcoming: Boolean(formObj.is_upcoming),
      application_start_date: formObj.application_start_date || "",
      start_date_str: formObj.start_date_str || "",
      line3_upcoming: formObj.line3_upcoming || "",
      meta_items: m.metaItems,
      cue_prefix: m.cuePrefix,
      cue_highlight: m.cueHighlight,
      source_text: m.sourceTxt,
      headline_scale: m.headlineScale,
      bg_pos_y: m.bgPosY,
      scrim_strength: m.scrimStrength,
      show_watermark: m.showWatermark,
      rows: formObj.rows,
      cta_text: formObj.cta_text,
      photo_url: formObj.photo_url || "",
      photo_theme: formObj.photo_theme || "",
      reels_duration_seconds: Math.max(10, Math.min(18, Number(SS.reelsDuration) || 14)),
      reels_style: SS.reelsStyle || "auto",
      reels_camera_mode: SS.reelsCameraMode || SS.shortsCameraMode || "gimbal_orbit",
      reels_subtitles: Boolean(SS.reelsSubtitles !== false),
      reels_music_id: SS.reelsMusicId || "auto",
      reels_music_volume: Math.max(0.04, Math.min(0.45, Number(SS.reelsMusicVolume) || 0.16)),
      reels_voice_enabled: Boolean(SS.reelsVoiceEnabled),
      reels_voice_id: SS.reelsVoiceId || "tr-TR-EmelNeural",
      reels_voice_text: (SS.reelsVoiceText || _buildClientVoiceoverScript(formObj) || "").trim()
    };
    if (formObj.portal_link) payloadJson.portal_link = formObj.portal_link;
    await root.KPRFirebase.patronCallRpc("rpc_patron_social_enqueue", {
      p_item: {
        source_type: mappedType,
        source_id: sidStr,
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
      const res = await root.KPRFirebase.patronCallRpc("rpc_patron_social_list", { p_limit: 200 });
      SS.queue = (res && res.queue) || [];
      if (res && res.config && Object.keys(res.config).length) {
        SS.config = Object.assign({}, SS.config, res.config);
      }
      populateSelectors();
      if (!SS._autoPickedFreshOnQueue && !SS._pickedFromUrl && !SS._userTouchedStudio && SS.jobs.length) {
        SS._autoPickedFreshOnQueue = true;
        const blockInfo = _getQueueBlockInfo();
        const currBlocked = SS.form.source_type === "job" && SS.form.source_id && blockInfo.blockedJobIds.has(String(SS.form.source_id));
        if (currBlocked) {
          const fresh = _rankFreshUnsharedJobs(blockInfo);
          if (fresh.length) {
            applyJobToStudio(fresh[0]);
            const candSel = document.getElementById("ss-candidate-sel");
            if (candSel) candSel.value = "job:" + fresh[0].id;
          }
        }
      }
      renderConfigUI();
      renderAutopilotBanner();
      renderQueueTable();
      renderKpiStrip();
      updateSubTabBadges();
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
          const q = SHOW_QUOTA_IN_SOCIAL_CARDS ? (Number(item.total_positions) || 0) : 0;
          col3Html = q > 0
            ? `<span class="badge badge-ok">${q.toLocaleString("tr-TR")} Kişi</span>`
            : `<span class="badge">${escHtml((item.category || "Kamu İlanı").slice(0, 26))}</span>`;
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
    setSocialSubTab("studio");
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
    requestAnimationFrame(() => {
      renderLivePreview();
      const edSec = document.getElementById("ss-studio-editor-section");
      if (edSec) edSec.scrollIntoView({ behavior: "smooth", block: "start" });
    });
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
    const stPill = document.getElementById("ss-studio-ap-pill");
    const stDesc = document.getElementById("ss-studio-ap-desc");
    const opsBadge = document.getElementById("ss-sub-badge-ops");
    if (!card || !badge) return;

    const isKill = Boolean(SS.config.emergency_stopped);
    const isOn = Boolean(SS.config.enabled) && !isKill;

    if (isKill) {
      card.style.borderColor = "rgba(239,68,68,0.6)";
      badge.className = "badge badge-err";
      badge.textContent = "🔴 ACİL DURDURMA (KILL SWITCH) AKTİF";
      if (sbBadge) sbBadge.textContent = "KİLİTLİ";
      if (opsBadge) opsBadge.textContent = "KİLİTLİ";
      const dTxt = SS.config.pause_reason || "Tüm otomatik yayınlar ve kuyruk kalemleri acil durum kilidiyle durduruldu.";
      if (desc) desc.textContent = dTxt;
      if (stPill) { stPill.className = "badge badge-err"; stPill.textContent = "🔴 ACİL KİLİT AKTİF"; }
      if (stDesc) stDesc.textContent = dTxt;
      if (stopBtn) stopBtn.style.display = "none";
      if (startBtn) startBtn.style.display = "inline-flex";
    } else if (!isOn) {
      card.style.borderColor = "rgba(234,179,8,0.45)";
      badge.className = "badge badge-warn";
      badge.textContent = "🟡 OTOPİLOT DURAKLATILDI";
      if (sbBadge) sbBadge.textContent = "DURAK";
      if (opsBadge) opsBadge.textContent = "DURAK";
      const dTxt = SS.config.pause_reason || "Otomatik paylaşımlar duraklatıldı. Hazır olduğunuzda tek tıkla başlatabilirsiniz.";
      if (desc) desc.textContent = dTxt;
      if (stPill) { stPill.className = "badge badge-warn"; stPill.textContent = "🟡 OTOPİLOT DURAKLATILDI"; }
      if (stDesc) stDesc.textContent = "Manuel tasarım & önizleme modu aktif — kuyruktan tek tıkla yayınlayabilirsiniz.";
      if (stopBtn) stopBtn.style.display = "inline-flex";
      if (startBtn) startBtn.style.display = "inline-flex";
    } else {
      card.style.borderColor = "rgba(34,197,94,0.4)";
      badge.className = "badge badge-ok";
      badge.textContent = "🟢 OTOPİLOT CANLI AKTİF";
      if (sbBadge) sbBadge.textContent = "AKTİF";
      if (opsBadge) opsBadge.textContent = "CANLI";
      const chList = [];
      if (SS.config.instagram_publish !== false) chList.push("Instagram");
      if (SS.config.instagram_reels_publish) chList.push(`Reels (${SS.config.reels_duration_seconds || 14}s)`);
      if (SS.config.youtube_shorts_publish) chList.push(`YouTube Shorts (${SS.config.reels_duration_seconds || 14}s)`);
      if (SS.config.facebook_publish) chList.push("Facebook");
      if (SS.config.threads_publish) chList.push("Threads");
      if (SS.config.telegram_channel_publish !== false) chList.push("Telegram");
      const modeLbl = SS.config.mode === "manual_only" ? "Tam Manuel Onay" : `Hibrit ${SS.config.approval_wait_minutes || 30} Dk Onay`;
      const dTxt = `Aktif kanallar: ${chList.join(" + ") || "Yok"} • Mod: ${modeLbl} • Pik Saatler (TSİ): 10:00, 15:00, 20:00`;
      if (desc) desc.textContent = dTxt;
      if (stPill) { stPill.className = "badge badge-ok"; stPill.textContent = "🟢 OTOPİLOT CANLI"; }
      if (stDesc) stDesc.textContent = `${chList.join(" + ") || "Kanal seçilmedi"} • ${modeLbl}`;
      if (stopBtn) stopBtn.style.display = "inline-flex";
      if (startBtn) startBtn.style.display = "none";
    }
    renderPublishReadiness();
  }

  function renderConfigUI() {
    const setChk = (id, v) => { const el = document.getElementById(id); if (el) el.checked = Boolean(v); };
    const setVal = (id, v) => { const el = document.getElementById(id); if (el) el.value = String(v); };
    const durVal = Math.max(10, Math.min(18, Number(SS.config.reels_duration_seconds) || 14));
    SS.reelsDuration = durVal;
    if (SS.config.reels_music_id) SS.reelsMusicId = SS.config.reels_music_id;
    if (SS.config.reels_style) SS.reelsStyle = SS.config.reels_style;
    if (SS.config.reels_subtitles !== undefined) SS.reelsSubtitles = Boolean(SS.config.reels_subtitles);
    if (SS.config.reels_music_volume !== undefined) {
      SS.reelsMusicVolume = Math.max(0.04, Math.min(0.45, Number(SS.config.reels_music_volume) || 0.16));
    }
    if (SS.config.reels_voice_enabled !== undefined) SS.reelsVoiceEnabled = Boolean(SS.config.reels_voice_enabled);
    if (SS.config.reels_voice_id) SS.reelsVoiceId = SS.config.reels_voice_id;
    setChk("ss-cfg-enabled", SS.config.enabled && !SS.config.emergency_stopped);
    setVal("ss-cfg-mode", SS.config.mode || "hybrid_30m");
    setVal("ss-cfg-wait", SS.config.approval_wait_minutes || 30);
    setChk("ss-cfg-ig", SS.config.instagram_publish !== false);
    setChk("ss-cfg-ig-comment", SS.config.instagram_first_comment !== false);
    setChk("ss-cfg-ig-dm-cta", Boolean(SS.config.instagram_dm_cta));
    setChk("ss-cfg-ig-reels", Boolean(SS.config.instagram_reels_publish));
    setChk("ss-cfg-yt-shorts", Boolean(SS.config.youtube_shorts_publish));
    setVal("ss-cfg-reels-dur", durVal);
    setChk("ss-cfg-fb", Boolean(SS.config.facebook_publish));
    setChk("ss-cfg-threads", Boolean(SS.config.threads_publish));
    setChk("ss-cfg-tg-channel", SS.config.telegram_channel_publish !== false);
    setChk("ss-cfg-tg", SS.config.telegram_preview !== false);
    _syncReelsTransportUI();
    renderPublishReadiness();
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
      instagram_reels_publish: Boolean(document.getElementById("ss-cfg-ig-reels")?.checked),
      youtube_shorts_publish: Boolean(document.getElementById("ss-cfg-yt-shorts")?.checked),
      reels_duration_seconds: Math.max(10, Math.min(18, parseInt(document.getElementById("ss-cfg-reels-dur")?.value || "14", 10) || 14)),
      reels_style: SS.reelsStyle || "auto",
      reels_camera_mode: SS.reelsCameraMode || SS.shortsCameraMode || "gimbal_orbit",
      reels_subtitles: Boolean(SS.reelsSubtitles !== false),
      reels_music_id: SS.reelsMusicId || "auto",
      reels_music_volume: Math.max(0.04, Math.min(0.45, Number(SS.reelsMusicVolume) || 0.16)),
      reels_voice_enabled: Boolean(SS.reelsVoiceEnabled),
      reels_voice_id: SS.reelsVoiceId || "tr-TR-EmelNeural",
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
    if (ch.instagram_reels?.ok) parts.push('<span class="badge badge-ok" style="font-size:10px;padding:1px 6px;">REELS ✓</span>');
    else if (ch.instagram_reels && ch.instagram_reels.ok === false) parts.push('<span class="badge badge-err" style="font-size:10px;padding:1px 6px;">REELS ✕</span>');
    if (ch.youtube_shorts?.ok) {
      const ytUrl = ch.youtube_shorts.url ? escHtml(ch.youtube_shorts.url) : "";
      parts.push(ytUrl ? `<a href="${ytUrl}" target="_blank" rel="noopener noreferrer" class="badge badge-ok" style="font-size:10px;padding:1px 6px;text-decoration:none;">YT ✓</a>` : '<span class="badge badge-ok" style="font-size:10px;padding:1px 6px;">YT ✓</span>');
    } else if (ch.youtube_shorts && ch.youtube_shorts.ok === false) {
      parts.push('<span class="badge badge-err" style="font-size:10px;padding:1px 6px;">YT ✕</span>');
    }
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
              `<button class="btn-outline btn-sm" onclick="window.KPRSocialStudio.previewQueueItem(${qIdNum})">👁️ Önizle</button> ` +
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

  function previewQueueItem(queueId) {
    const q = SS.queue.find((x) => Number(x.id) === Number(queueId));
    if (!q) {
      toast("Kuyruk kaydı bulunamadı.");
      return;
    }
    const p = (q.payload_json && typeof q.payload_json === "object") ? q.payload_json : {};
    const tpl = q.template_type || "kurumsal_ilan";
    const isNews = tpl === "son_dakika_bulten";
    const instSlug = q.institution_slug || "tc_genel";
    const brand = SS.logos.find((l) => l.slug === instSlug);

    let photoUrl = p.photo_url || "";
    let photoTheme = p.photo_theme || "";
    if (!photoUrl) {
      const m = matchStockThemeClient(
        p.institution_chip || q.title || "",
        q.title || "",
        q.subtitle || "",
        "",
        isNews ? "news" : "job"
      );
      photoUrl = m.url || "";
      photoTheme = m.theme || "";
    }

    const restoredMeta = Array.isArray(p.meta_items) && p.meta_items.length
      ? [p.meta_items[0] || null, p.meta_items[1] || null, p.meta_items[2] || null]
      : [null, null, null];

    SS.form = Object.assign(_defaultStudioOverrides(), {
      source_type: q.source_type || "custom",
      source_id: String(q.source_id || ""),
      portal_link: p.portal_link || "",
      template_type: tpl,
      institution_slug: instSlug,
      top_badge: p.top_badge || (isNews ? "SON DAKİKA" : "YENİ İLAN"),
      top_right_tag: p.top_right_tag || p.eyebrow_text || (isNews ? "RESMİ BÜLTEN" : "RESMİ PERSONEL ALIMI"),
      date_text: p.date_text || "",
      institution_chip: p.institution_chip || (brand ? brand.short_name : "T.C. Resmi Kaynak"),
      headline: q.title || p.line1 || "T.C. RESMİ KAMU İLANI",
      subheadline: q.subtitle || p.line2 || "PERSONEL ALIMI",
      line1_manual: p.line1 || "",
      line2_manual: p.line2 || "",
      line3: p.line3 !== undefined ? String(p.line3) : "",
      line3_manual: Boolean(p.line3_manual) || (p.line3 !== undefined),
      meta_manual: restoredMeta,
      cue_prefix: p.cue_prefix || "",
      cue_highlight: p.cue_highlight || "",
      source_text: p.source_text || "",
      headline_scale: Number(p.headline_scale) || 1.0,
      bg_pos_y: Number.isFinite(Number(p.bg_pos_y)) ? Number(p.bg_pos_y) : 20,
      scrim_strength: Number(p.scrim_strength) || 1.0,
      show_watermark: p.show_watermark !== false,
      is_upcoming: Boolean(p.is_upcoming),
      application_start_date: p.application_start_date || "",
      start_date_str: p.start_date_str || "",
      line3_upcoming: p.line3_upcoming || "",
      cta_text: p.cta_text || "Tüm başvuru şartları ve resmi kılavuz bağlantısı açıklamada ↓",
      photo_url: photoUrl,
      photo_theme: photoTheme,
      photo_manual: Boolean(p.photo_url),
      rows: Array.isArray(p.rows) && p.rows.length
        ? p.rows.map((r) => ({ label: String(r.label || ""), value: String(r.value || "") }))
        : SS.form.rows,
      caption: q.caption || ""
    });
    SS._userTouchedStudio = true;
    closeInlineEditor(true);

    if (p.reels_music_id) SS.reelsMusicId = p.reels_music_id;
    if (p.reels_style) SS.reelsStyle = p.reels_style;
    if (p.reels_camera_mode) {
      SS.reelsCameraMode = p.reels_camera_mode;
      SS.shortsCameraMode = p.reels_camera_mode;
    }
    SS._bgVideoManual = false;
    if (p.reels_subtitles !== undefined) SS.reelsSubtitles = Boolean(p.reels_subtitles);
    if (p.reels_music_volume !== undefined) SS.reelsMusicVolume = Number(p.reels_music_volume) || 0.16;
    if (p.reels_voice_enabled !== undefined) SS.reelsVoiceEnabled = Boolean(p.reels_voice_enabled);
    if (p.reels_voice_id) SS.reelsVoiceId = p.reels_voice_id;
    if (p.reels_voice_text) {
      SS.reelsVoiceText = p.reels_voice_text;
      SS.reelsVoiceManual = true;
    } else {
      SS.reelsVoiceManual = false;
    }
    _syncReelsAudioPanelInputs();

    setSocialSubTab("studio");
    syncFormToInputs();
    requestAnimationFrame(() => {
      renderLivePreview();
      const previewCard = document.getElementById("ss-preview-card") || document.getElementById("ss-live-preview-stage");
      if (previewCard) previewCard.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    toast(`👁️ #${queueId} önizlemeye yüklendi — Feed (4:5) ve Reels (9:16) olarak inceleyebilirsiniz ✓`);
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

  function _handleGitHubDispatchError(status, rawTxt, contextLabel) {
    if (status === 401) {
      const msg = "🔑 GitHub Token süresi dolmuş veya geçersiz (HTTP 401)! Sistem & Ayarlar → GitHub Token Kasası'ndan yeni token bağlayın.";
      _setOpsStatus(msg, true);
      toast(msg);
      const stEl = document.getElementById("gh-token-status");
      if (stEl) {
        stEl.style.color = "var(--err)";
        stEl.textContent = "⚠️ Token süresi dolmuş (HTTP 401) — lütfen yeni token yapıştırıp kaydedin.";
      }
      if (typeof root.switchTabById === "function") {
        root.switchTabById("tab-system");
        setTimeout(() => document.getElementById("gh-token-inp")?.focus(), 150);
      }
      return;
    }
    if (status === 403) {
      const msg = "🔒 Yetki hatası (HTTP 403): GitHub Token'da 'Actions: Read and write' (Classic için 'workflow') izni eksik!";
      _setOpsStatus(msg, true);
      toast(msg);
      if (typeof root.switchTabById === "function") root.switchTabById("tab-system");
      return;
    }
    const errMsg = `HTTP ${status} ${String(rawTxt || "").slice(0, 90)}`;
    _setOpsStatus(`❌ ${contextLabel} hatası: ${errMsg}`, true);
    toast(`GitHub dispatch hatası: ${errMsg}`);
  }

  async function dispatchAutoSync(mode, label) {
    const tok = (localStorage.getItem("kpr_gh_token") || "").replace(/\s+/g, "").trim();
    if (!tok) {
      _setOpsStatus("⚠️ Bulut tetikleme için önce Sistem & Ayarlar sekmesinden GitHub PAT bağlayın.", true);
      toast("Önce Sistem & Ayarlar sekmesinden GitHub Token bağlayın.");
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
        _handleGitHubDispatchError(r.status, txt, label || mode);
      }
    } catch (e) {
      _setOpsStatus("❌ Tetikleme hatası: " + e.message, true);
      toast("GitHub dispatch hatası: " + e.message);
    }
  }

  async function triggerCloudStudio(action, force = true, queueId = "") {
    const tok = (localStorage.getItem("kpr_gh_token") || "").replace(/\s+/g, "").trim();
    if (!tok) {
      _setOpsStatus("⚠️ Bulut tetikleme için önce Sistem & Ayarlar sekmesinden GitHub PAT bağlayın.", true);
      toast("Önce Sistem & Ayarlar sekmesinden GitHub Token bağlayın.");
      if (typeof root.switchTabById === "function") root.switchTabById("tab-system");
      return;
    }
    try {
      const inputs = { action, force: force ? "true" : "false" };
      if (action === "prepare" && SS.form.source_id) {
        const stNorm = _normalizeEnqueueSourceType(SS.form.source_type);
        if (["auto", "job", "news", "raw_news"].includes(stNorm)) {
          inputs.source_type = stNorm;
          inputs.source_id = SS.form.source_id;
        }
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
        _handleGitHubDispatchError(r.status, txt, `Sosyal Stüdyo (${action})`);
      }
    } catch (e) {
      _setOpsStatus("❌ Sosyal Stüdyo dispatch hatası: " + e.message, true);
      toast("GitHub dispatch hatası: " + e.message);
    }
  }

  async function fetchStudioRuns() {
    const tbody = document.getElementById("ss-gh-runs-tbody");
    if (!tbody) return;
    const tok = (localStorage.getItem("kpr_gh_token") || "").replace(/\s+/g, "").trim();
    const hdr = { Accept: "application/vnd.github+json" };
    if (tok) hdr.Authorization = "Bearer " + tok;
    try {
      let r = await fetch(`https://api.github.com/repos/${GH_REPO}/actions/runs?per_page=6`, {
        headers: hdr
      });
      if (r.status === 401 && tok) {
        _setOpsStatus("🔑 Kayıtlı GitHub Token süresi dolmuş (HTTP 401)! Sistem & Ayarlar sekmesinden yenileyin.", true);
        delete hdr.Authorization;
        r = await fetch(`https://api.github.com/repos/${GH_REPO}/actions/runs?per_page=6`, {
          headers: hdr
        });
      }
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
    setSocialSubTab,
    setPreviewMode,
    toggleStudioEditMode,
    openInlineEditor,
    onInlineEditInput,
    applyInlinePreset,
    resetInlineField,
    closeInlineEditor,
    onStudioVisualChange,
    resetStudioVisuals,
    toggleReelsPreviewPlay,
    stopReelsPreview,
    setReelsPreviewDuration,
    toggleReelsMute,
    scrubReelsPreview,
    jumpReelsScene,
    onReelsStyleChange,
    onShortsStyleChange,
    onBgVideoFileSelected,
    saveBgVideoToTheme,
    clearBgVideoClip,
    selectSavedVideoClip,
    deleteSavedVideoClip,
    testShortsSfx,
    downloadReelsVideo,
    cancelReelsExport,
    shareExportedVideo,
    clearExportReadyBox,
    refreshYouTubeKit,
    onYouTubeKitInput,
    copyYouTubeField,
    copyAllYouTubeKit,
    quickToggleReelsChannel,
    quickToggleYouTubeChannel,
    onReelsAudioSettingChange,
    onReelsVoiceTextInput,
    cycleReelsVoiceHook,
    resetReelsVoiceScript,
    testReelsVoice,
    onTtsBridgeUrlChange,
    saveAndRebuildReels,
    toggleMusicUploadPanel,
    onMusicFileSelected,
    saveCustomMusicTrack,
    deleteCustomMusic,
    previewCustomMusicTrack,
    loadCustomMusic,
    previewQueueItem,
    renderLivePreview,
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
    pickStockPhoto,
    onPhotoSelectChange,
    resetStockPhotoAuto,
    toggleStockUploadPanel,
    onUploadThemeChange,
    onStockFileSelected,
    saveCustomStockImage,
    deleteCustomStock,
    loadCustomStock,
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
