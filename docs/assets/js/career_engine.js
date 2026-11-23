/* ==========================================================================
   KAMU ATAMA VE KARİYER REHBER ROBOTİ — İSTEMCİ EŞLEŞTİRME MOTORU (v1.0)
   modules/career_engine.py ile birebir aynı ÖSYM kural ve skorlama mantığı
   ========================================================================== */
(function (root) {
  "use strict";

  var GENERIC_EDU_CODE = { ortaogretim: "2001", onlisans: "3001", lisans: "4001" };
  var EDU_TO_SCORE_TYPE = { ortaogretim: "P94", onlisans: "P93", lisans: "P3" };
  var YDS_LEVEL_ORDER = { "": 0, D: 1, C: 2, B: 3, A: 4 };
  var EXAM_TRACK_REGISTRY = {
    KPSS_B: { label: "KPSS B Grubu (P3 / P93 / P94)", active: true, validity_days: 730, score_types: ["P3", "P93", "P94"] },
    EKPSS: { label: "Engelli Kamu Personeli Seçme Sınavı (EKPSS)", active: false, validity_days: 1460, score_types: ["EKPSS_L", "EKPSS_OL", "EKPSS_O"] },
    YDS_SPECIAL: { label: "YDS / YÖKDİL Özel Uzmanlık & Bilişim", active: true, validity_days: 1825, score_types: ["YDS", "YOKDIL"] },
    DUS_TUS: { label: "TUS / DUS Sağlık Uzmanlık Atamaları", active: false, validity_days: 730, score_types: ["TUS", "DUS"] }
  };

  function normalizeTr(text) {
    return String(text || "")
      .replace(/İ/g, "i").replace(/I/g, "i").replace(/ı/g, "i")
      .replace(/Ğ/g, "g").replace(/ğ/g, "g")
      .replace(/Ü/g, "u").replace(/ü/g, "u")
      .replace(/Ş/g, "s").replace(/ş/g, "s")
      .replace(/Ö/g, "o").replace(/ö/g, "o")
      .replace(/Ç/g, "c").replace(/ç/g, "c")
      .toLowerCase()
      .replace(/\s+/g, " ")
      .trim();
  }

  function ydsScoreToLevel(score) {
    var v = parseFloat(score || 0);
    if (!v || isNaN(v)) return "";
    if (v >= 90) return "A";
    if (v >= 80) return "B";
    if (v >= 70) return "C";
    if (v >= 60) return "D";
    return "";
  }

  function effectiveEducation(profile) {
    var edu = (profile.education_level || "lisans").toLowerCase();
    var grad = (profile.graduation_status || "mezun").toLowerCase();
    if (grad === "ogrenci") {
      if (edu === "lisans") {
        return {
          edu: "onlisans",
          note: "Lisans öğrencisi olduğunuz için henüz lisans kadrolarına başvuramazsınız; eşleştirme bir alt tamamlanan düzey üzerinden hesaplandı."
        };
      }
      if (edu === "onlisans") {
        return {
          edu: "ortaogretim",
          note: "Ön lisans öğrencisi olduğunuz için eşleştirme tamamlanan lise (Ortaöğretim / P94) düzeyi üzerinden yapıldı."
        };
      }
    }
    return { edu: edu, note: null };
  }

  function mapTextToOsymCodes(rawText, educationLevel, category, osymCodes) {
    var q = normalizeTr(rawText);
    var codes = osymCodes || [];
    var byId = {};
    codes.forEach(function (c) { byId[c.code] = c; });

    var matched = [];
    if (category === "mezuniyet" && GENERIC_EDU_CODE[educationLevel]) {
      matched.push(GENERIC_EDU_CODE[educationLevel]);
    }
    if (!q) return matched;

    var rawFourDigits = q.match(/\b\d{4}\b/g) || [];
    rawFourDigits.forEach(function (rc) {
      if (byId[rc] && (category === "all" || byId[rc].category === category)) {
        if (matched.indexOf(rc) === -1) matched.push(rc);
      }
    });

    codes.forEach(function (item) {
      if (category !== "all" && item.category !== category) return;
      if (category === "mezuniyet" && educationLevel && item.education_level !== "tum" && item.education_level !== educationLevel) return;
      var kws = item.keywords || [];
      for (var i = 0; i < kws.length; i++) {
        var nkw = normalizeTr(kws[i]);
        if (nkw.length < 2) continue;
        var hit = false;
        if (nkw.length <= 3) {
          var re = new RegExp("(^|\\b|\\s)" + nkw.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "($|\\b|\\s)");
          hit = re.test(q);
        } else {
          hit = q.indexOf(nkw) !== -1;
        }
        if (hit) {
          if (matched.indexOf(item.code) === -1) matched.push(item.code);
          break;
        }
      }
    });

    if (matched.indexOf("6551") !== -1 && matched.indexOf("6519") === -1) {
      matched.push("6519");
    }
    return matched;
  }

  function evaluateKpssValidity(examDateStr) {
    if (!examDateStr) {
      return { status: "none", is_valid: false, days_left: null, expires_on: null, label: "KPSS Sınav Tarihi Girilmedi" };
    }
    var m = String(examDateStr).trim().match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (!m) {
      return { status: "none", is_valid: false, days_left: null, expires_on: null, label: "Geçersiz Tarih Formatı" };
    }
    var parsed = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
    var expires = new Date(parsed.getTime() + 730 * 86400000);
    var now = new Date();
    var todayMid = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    var daysLeft = Math.round((expires.getTime() - todayMid.getTime()) / 86400000);
    var expIso = expires.getFullYear() + "-" + String(expires.getMonth() + 1).padStart(2, "0") + "-" + String(expires.getDate()).padStart(2, "0");
    var expTr = String(expires.getDate()).padStart(2, "0") + "." + String(expires.getMonth() + 1).padStart(2, "0") + "." + expires.getFullYear();

    if (daysLeft < 0) {
      return { status: "expired", is_valid: false, days_left: daysLeft, expires_on: expIso, label: "Süresi Dolmuş (" + Math.abs(daysLeft) + " gün önce bitti)" };
    }
    if (daysLeft <= 90) {
      return { status: "expiring_soon", is_valid: true, days_left: daysLeft, expires_on: expIso, label: "Yakında Doluyor (" + daysLeft + " gün kaldı — " + expTr + ")" };
    }
    return { status: "valid", is_valid: true, days_left: daysLeft, expires_on: expIso, label: "Geçerli (" + daysLeft + " gün kaldı — " + expTr + " son)" };
  }

  function computeAge(profile) {
    if (profile.age) {
      var a = parseInt(profile.age, 10);
      if (a >= 17 && a <= 65) return a;
    }
    if (profile.birth_year) {
      var by = parseInt(profile.birth_year, 10);
      var y = new Date().getFullYear();
      if (by >= 1950 && by <= y - 16) return y - by;
    }
    return null;
  }

  function evaluateRecord(opts) {
    var reasons = [];
    var blockers = [];
    var missingCerts = [];
    var missingDil = null;

    var recEdu = opts.recEdu || ["lisans"];
    var profileEdu = opts.profileEdu;
    if (recEdu.indexOf(profileEdu) === -1) {
      if (!(opts.isKpssFree && (profileEdu === "onlisans" || profileEdu === "lisans") && recEdu.indexOf("ortaogretim") !== -1)) {
        return { eligible: false, near_miss: false, score: 0, probability: "Uygun Değil", reasons: [], missing_certs: [] };
      }
    }

    var genericCode = GENERIC_EDU_CODE[profileEdu];
    var recDepts = opts.recDepts || [];
    var specificDepts = recDepts.filter(function (c) { return c !== "2001" && c !== "3001" && c !== "4001"; });
    var hasGeneric = !recDepts.length || recDepts.some(function (c) { return c === "2001" || c === "3001" || c === "4001"; });

    var deptMatch = false;
    if (specificDepts.length) {
      var common = specificDepts.filter(function (c) { return opts.userDepts.has(c); });
      if (common.length) {
        deptMatch = true;
        reasons.push("Bölümünüz " + common.join(",") + " nitelik koduyla birebir uyuşuyor");
      } else if (hasGeneric && opts.userDepts.has(genericCode)) {
        deptMatch = true;
        reasons.push("Genel mezuniyet (" + genericCode + ") ile başvuru hakkı mevcut");
      } else {
        return { eligible: false, near_miss: false, score: 0, probability: "Uygun Değil", reasons: [], missing_certs: [] };
      }
    } else {
      deptMatch = true;
      if (genericCode) reasons.push("Tüm " + profileEdu + " mezunları (" + genericCode + ") kapsamında uygun");
    }

    if (opts.maxAge && opts.userAge && opts.userAge > opts.maxAge) {
      return { eligible: false, near_miss: false, score: 0, probability: "Uygun Değil", reasons: [], missing_certs: [] };
    }

    var scoreDelta = null;
    if (opts.isKpssFree || opts.recScoreType === "KPSS_SIZ") {
      reasons.push("KPSS puanı gerektirmez (KPSS'siz / Kura / Doğrudan)");
    } else {
      if (opts.userScore !== null && !opts.kpssValid) {
        blockers.push("KPSS puanınızın 2 yıllık geçerlilik süresi dolmuş");
      }
      if (opts.recMinScore && opts.recMinScore > 0) {
        if (opts.userScore === null || !opts.kpssValid) {
          return { eligible: false, near_miss: false, score: 0, probability: "Uygun Değil", reasons: [], missing_certs: [] };
        }
        scoreDelta = Math.round((opts.userScore - opts.recMinScore) * 100) / 100;
        if (scoreDelta < -3.5) {
          return { eligible: false, near_miss: false, score: 0, probability: "Uygun Değil", reasons: [], missing_certs: [] };
        }
        if (scoreDelta >= 2.0) reasons.push("KPSS puanınız tabanın +" + scoreDelta.toFixed(2) + " puan üzerinde");
        else if (scoreDelta >= 0) reasons.push("KPSS puanınız sınırın üzerinde (+" + scoreDelta.toFixed(2) + ")");
        else reasons.push("KPSS puanınız tabana çok yakın (" + scoreDelta.toFixed(2) + " puan fark)");
      } else if (opts.userScore !== null && opts.kpssValid) {
        reasons.push("Geçerli " + opts.recScoreType + ": " + opts.userScore.toFixed(2) + " puan mevcut");
      }
    }

    (opts.recCerts || []).forEach(function (cc) {
      if (!opts.userCerts.has(cc)) missingCerts.push(cc);
    });
    if (opts.minYds && YDS_LEVEL_ORDER[opts.userYdsLevel] < YDS_LEVEL_ORDER[opts.minYds]) {
      missingDil = opts.minYds;
    }

    var score = 58;
    if (specificDepts.length && specificDepts.some(function (c) { return opts.userDepts.has(c); })) score += 14;
    if (opts.isKpssFree || opts.recScoreType === "KPSS_SIZ") {
      score = 72;
    } else if (scoreDelta !== null) {
      if (scoreDelta >= 4.0) score += 24;
      else if (scoreDelta >= 1.5) score += 16;
      else if (scoreDelta >= 0) score += 8;
      else if (scoreDelta >= -1.5) score -= 10;
      else score -= 22;
    } else if (opts.userScore !== null && opts.kpssValid) {
      if (opts.userScore >= 82) score += 22;
      else if (opts.userScore >= 72) score += 12;
      else if (opts.userScore < 62) score -= 12;
    }

    var cityNorm = normalizeTr(opts.city || "");
    var cityMatched = opts.prefCities.length > 0 && opts.prefCities.some(function (pc) { return cityNorm.indexOf(pc) !== -1; });
    if (cityMatched) {
      score += 8;
      reasons.push("Tercih ettiğiniz şehir (" + opts.city + ") ile uyumlu");
    } else if (cityNorm.indexOf("turkiye geneli") !== -1 && opts.prefCities.length > 0) {
      score += 3;
    }

    score = Math.max(15, Math.min(98, score));
    var totalMissing = missingCerts.length + (missingDil ? 1 : 0);

    if (totalMissing === 0 && blockers.length === 0) {
      var prob = score >= 75 ? "Yüksek" : (score >= 52 ? "Orta" : "Düşük");
      return {
        eligible: true, near_miss: false, score: score, score_delta: scoreDelta,
        probability: prob, reasons: reasons, missing_certs: [], missing_dil: null, city_matched: cityMatched
      };
    }

    if (totalMissing <= 2 && (scoreDelta === null || scoreDelta >= -0.5) && deptMatch) {
      return {
        eligible: false, near_miss: true, score: Math.max(60, score), score_delta: scoreDelta,
        probability: "Kıl Payı", reasons: reasons, missing_certs: missingCerts, missing_dil: missingDil, city_matched: cityMatched
      };
    }

    return { eligible: false, near_miss: false, score: 0, probability: "Uygun Değil", reasons: [], missing_certs: missingCerts };
  }

  function buildRoadmap(ctx) {
    var immediate = [];
    var medium = [];
    var longTerm = [];
    if (ctx.eduNote) immediate.push(ctx.eduNote);

    var tier = "";
    if (ctx.userScore === null || !ctx.validity.is_valid) {
      tier = "KPSS Puanı Yok / Süresi Dolmuş (KPSS'siz & Hazırlık Modu)";
      immediate.push("Öncelikle İŞKUR Sürekli İşçi / Noter Kurası (Sağlık Bakanlığı, OGM, MEB) ve belediye iştiraklerinin KPSS'siz alımlarına başvurun.");
      medium.push("Bir sonraki KPSS dönemi için haftalık deneme takvimine başlayarak P3/P93/P94 puanınızı 80+ bandına hedefleyin.");
    } else if (ctx.userScore >= 83) {
      tier = "Yüksek Puan Segmenti (" + ctx.scoreType + ": " + ctx.userScore.toFixed(2) + " — Doğrudan Merkezi & Uzmanlık)";
      immediate.push("ÖSYM 2026/2 ve 2027/1 merkezi atamalarında branş ve genel kadroları (" + (GENERIC_EDU_CODE[ctx.effEdu] || "") + ") ilk sıraya yazın; aktif 4/B ilanlarını paralel değerlendirin.");
      if (ctx.certImpact.some(function (c) { return c.code === "6225"; })) {
        immediate.push("Merkezi VHKİ ve Bilgisayar İşletmeni kadrolarını açmak için 6225 Bilgisayar Sertifikası edinin; mevcut puanınızla doğrudan yerleşebilirsiniz.");
      }
      medium.push("YDS puanınızı 70+ (C düzeyi) bandına çıkararak KİT, uzman yardımcılığı ve sözleşmeli bilişim kadrolarını hedefleyin.");
    } else if (ctx.userScore >= 70) {
      tier = "Sınırda / Rekabetçi Segment (" + ctx.scoreType + ": " + ctx.userScore.toFixed(2) + " — Açıktan 4/B & Belgeli Avantaj)";
      immediate.push("Merkezi tabanlar 82+ seyrettiği için puanınızı asıl değerlendireceğiniz Adalet Bakanlığı (İKM/Zabıt Katibi), KYK ve üniversite 4/B alımlarına odaklanın.");
      medium.push("Mülakatsız 4/B ilanlarında ek belge (6225, 6217, 6519) isteyen kadrolarda taban puanlar 68–76 bandına düşer; sertifika portföyünüzü güçlendirin.");
    } else {
      tier = "Destek & Açıktan / Kura Segmenti (" + ctx.scoreType + ": " + ctx.userScore.toFixed(2) + ")";
      immediate.push("Merkezi tercihler yerine taban puanı düşük seyreden 4/B Destek Personeli, Güvenlik (6217 ÖGG), Şoför/İtfaiye (6519/6551+SRC) ve KPSS'siz İŞKUR kura ilanlarına yoğunlaşın.");
      medium.push("Mevcut sertifikalı 4/B alımlarına başvururken bir yandan sıradaki KPSS dönemi için net artırımı planlayın.");
    }

    ctx.certImpact.slice(0, 2).forEach(function (ci) {
      immediate.push("Kıl Payı Fırsat Önceliği: " + ci.code + " (" + ci.title + ") belgesini (~" + ci.weeks + " hafta, " + ci.source + ") alarak doğrudan +" + ci.unlocked_count + " yeni kadro/fırsat açın.");
    });

    if (ctx.validity.status === "expiring_soon") {
      immediate.push("Acil Zamanlama Uyarısı: KPSS puanınızın geçerliliği " + ctx.validity.days_left + " gün içinde doluyor. Açılan tüm 4/B ve merkezi ilanlara gecikmeden başvurun.");
    }

    var highCnt = ctx.activeMatches.filter(function (m) { return m.probability === "Yüksek"; }).length;
    longTerm.push("Şu an " + ctx.activeMatches.length + " güncel ilana (" + highCnt + " Yüksek olasılık) ve " + ctx.histMatches.length + " geçmiş kadro referansına uygunsunuz.");

    var fallbacks = [];
    if (ctx.activeMatches.length < 5 || ctx.userScore === null || ctx.userScore < 70) {
      fallbacks.push({
        channel: "İŞKUR Sürekli İşçi & Noter Kurası",
        title: "KPSS Şartsız Sağlık Bakanlığı / OGM / MEB Kuraları",
        desc: "KPSS puanından bağımsız olarak ikamet ve kura şartıyla yılda 35.000+ sürekli işçi alımı yapılır."
      });
      fallbacks.push({
        channel: "4/B Sözleşmeli Destek & Güvenlik",
        title: "Üniversite ve KYK 4/B İlanları",
        desc: "6225 (Bilgisayar), 6217 (ÖGG) ve 6519/6555 (Ehliyet+SRC) belgeleriyle taban puanlar 60–72 bandına iner."
      });
      fallbacks.push({
        channel: "Hızlı Sertifika Kazanım Planı",
        title: "6225 Bilgisayar Sertifikası veya 6217 ÖGG Kimliği",
        desc: "4–5 haftada alabileceğiniz resmi belgelerle puanınız sınırda olsa bile özel nitelikli alımlarda avantaj elde edin."
      });
    }

    return {
      tier_title: tier,
      steps_30d: immediate,
      steps_90d: medium.length ? medium : ["Sektörel ÖSYM nitelik kodlarınıza uygun 4/B kurum ilanlarını haftalık takip edin."],
      steps_180d: longTerm,
      target_channels: ["ÖSYM Merkezi Tercih", "Kariyer Kapısı (4/B)", "Üniversite 4/B İlanları", "İŞKUR Kamu / Noter Kurası"],
      fallback_recommendations: fallbacks,
      exam_tracks: EXAM_TRACK_REGISTRY
    };
  }

  function evaluateAll(profile, activeJobs, historicalPlacements, osymCodes) {
    var codeById = {};
    (osymCodes || []).forEach(function (c) { codeById[c.code] = c; });

    var effObj = effectiveEducation(profile);
    var effEdu = effObj.edu;
    var scoreType = EDU_TO_SCORE_TYPE[effEdu] || "P3";
    var kpssScores = profile.kpss_scores || {};
    var rawScore = kpssScores[scoreType];
    var userScore = (rawScore !== undefined && rawScore !== null && rawScore !== "" && !isNaN(parseFloat(rawScore)))
      ? parseFloat(rawScore) : null;

    var validity = evaluateKpssValidity(profile.kpss_exam_date);
    var kpssValid = validity.is_valid || (userScore !== null && !profile.kpss_exam_date);

    var userDepts = new Set(profile.dept_osym_codes || []);
    if (!userDepts.size && profile.department_text) {
      mapTextToOsymCodes(profile.department_text, effEdu, "mezuniyet", osymCodes).forEach(function (c) { userDepts.add(c); });
    }
    if (GENERIC_EDU_CODE[effEdu]) userDepts.add(GENERIC_EDU_CODE[effEdu]);

    var userCerts = new Set(profile.cert_osym_codes || []);
    if (profile.certificates_text) {
      mapTextToOsymCodes(profile.certificates_text, null, "sertifika", osymCodes).forEach(function (c) { userCerts.add(c); });
    }
    if (userCerts.has("6551")) userCerts.add("6519");

    var userYdsLevel = ydsScoreToLevel(profile.yds_score);
    var userAge = computeAge(profile);
    var prefCities = (profile.preferred_cities || []).map(normalizeTr).filter(Boolean);
    var seenSet = new Set(profile.last_seen_job_ids || []);

    var activeMatches = [];
    var nearMisses = [];
    var histMatches = [];

    (activeJobs || []).forEach(function (job) {
      if (job.is_cancellation || job.status === "SÜRESİ DOLDU") return;
      var edus = job.inferred_education || ["lisans", "onlisans"];
      var res = evaluateRecord({
        recEdu: edus,
        recScoreType: job.inferred_score_type || "P3",
        recMinScore: job.inferred_min_kpss,
        recDepts: job.inferred_dept_codes || [],
        recCerts: job.inferred_cert_codes || [],
        minYds: null,
        maxAge: job.inferred_max_age,
        city: job.city || "Türkiye Geneli",
        isKpssFree: Boolean(job.inferred_is_kpss_free),
        profileEdu: effEdu,
        userScore: userScore,
        kpssValid: kpssValid,
        userDepts: userDepts,
        userCerts: userCerts,
        userYdsLevel: userYdsLevel,
        userAge: userAge,
        prefCities: prefCities
      });

      if (res.eligible) {
        var isNew = seenSet.size > 0 && !seenSet.has(job.id) && res.probability === "Yüksek";
        activeMatches.push(Object.assign({}, res, {
          source_kind: "active_job",
          id: job.id,
          institution: job.institution,
          title: job.title,
          city: job.city,
          quota_display: job.quota_display,
          end_date_str: job.end_date_str,
          source_url: job.source_url,
          is_kpss_free: Boolean(job.inferred_is_kpss_free),
          is_new: isNew
        }));
      } else if (res.near_miss) {
        nearMisses.push(Object.assign({}, res, {
          source_kind: "active_job",
          id: "job-" + job.id,
          institution: job.institution,
          title: job.title,
          city: job.city,
          quota_display: job.quota_display,
          period: "Güncel Aktif İlan",
          source_url: job.source_url
        }));
      }
    });

    (historicalPlacements || []).forEach(function (hp) {
      var res = evaluateRecord({
        recEdu: [hp.education_level],
        recScoreType: hp.score_type,
        recMinScore: hp.min_score,
        recDepts: hp.required_dept_codes || [],
        recCerts: hp.required_cert_codes || [],
        minYds: hp.min_yds_level,
        maxAge: hp.max_age,
        city: hp.city || "Türkiye Geneli",
        isKpssFree: hp.score_type === "KPSS_SIZ",
        profileEdu: effEdu,
        userScore: userScore,
        kpssValid: kpssValid,
        userDepts: userDepts,
        userCerts: userCerts,
        userYdsLevel: userYdsLevel,
        userAge: userAge,
        prefCities: prefCities
      });
      if (res.eligible) histMatches.push(Object.assign({}, hp, res, { source_kind: "historical" }));
      else if (res.near_miss) nearMisses.push(Object.assign({}, hp, res, { source_kind: "historical" }));
    });

    activeMatches.sort(function (a, b) { return b.score - a.score; });
    histMatches.sort(function (a, b) { return b.score - a.score || ((b.score_delta || 0) - (a.score_delta || 0)); });
    nearMisses.sort(function (a, b) {
      var ma = a.missing_certs.length + (a.missing_dil ? 1 : 0);
      var mb = b.missing_certs.length + (b.missing_dil ? 1 : 0);
      return ma - mb || (b.score - a.score);
    });

    var certCnt = {};
    nearMisses.forEach(function (nm) {
      (nm.missing_certs || []).forEach(function (cc) {
        certCnt[cc] = (certCnt[cc] || 0) + 1;
      });
    });

    var certImpact = Object.keys(certCnt).map(function (cc) {
      var info = codeById[cc] || {};
      return {
        code: cc,
        title: info.title || cc,
        unlocked_count: certCnt[cc],
        weeks: info.acquire_time_weeks || 4,
        source: info.acquire_source || "Yetkili Kurum"
      };
    }).sort(function (a, b) { return b.unlocked_count - a.unlocked_count; }).slice(0, 6);

    var roadmap = buildRoadmap({
      effEdu: effEdu,
      eduNote: effObj.note,
      scoreType: scoreType,
      userScore: userScore,
      validity: validity,
      activeMatches: activeMatches,
      histMatches: histMatches,
      nearMisses: nearMisses,
      certImpact: certImpact
    });

    return {
      effective_education: effEdu,
      education_note: effObj.note,
      score_type: scoreType,
      user_score: userScore,
      validity: validity,
      dept_osym_codes: Array.from(userDepts).sort(),
      cert_osym_codes: Array.from(userCerts).sort(),
      active_matches: activeMatches,
      new_high_matches: activeMatches.filter(function (m) { return m.is_new; }),
      historical_matches: histMatches,
      near_misses: nearMisses,
      cert_impact_summary: certImpact,
      roadmap: roadmap
    };
  }

  var api = {
    EXAM_TRACK_REGISTRY: EXAM_TRACK_REGISTRY,
    normalizeTr: normalizeTr,
    ydsScoreToLevel: ydsScoreToLevel,
    mapTextToOsymCodes: mapTextToOsymCodes,
    evaluateKpssValidity: evaluateKpssValidity,
    evaluateAll: evaluateAll
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  } else {
    root.KPRCareerEngine = api;
  }
})(typeof window !== "undefined" ? window : globalThis);
