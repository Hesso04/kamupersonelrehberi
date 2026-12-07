/* ==========================================================================
   KAMU PERSONEL REHBERİ — RFC 5545 (.ics) & GOOGLE TAKVİM MODÜLÜ (v3.0)
   Bağımsız UMD modülü: Tarayıcıda window.KPRCalendarExport, Node'da module.exports
   ========================================================================== */
(function (root, factory) {
  "use strict";
  var api = factory();
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.KPRCalendarExport = api;
  }
})(typeof window !== "undefined" ? window : (typeof globalThis !== "undefined" ? globalThis : this), function () {
  "use strict";

  var BASE_URL = "https://kamupersonelrehberiniz.me";
  var PRODID = "-//Kamu Personel Rehberi//Atama Robotu v3.0//TR";
  var DEFAULT_CAL_NAME = "Kamu Personel Rehberi — Başvuru Takvimi";
  var DEFAULT_FILENAME = "kamu-basvuru-takvimi.ics";
  var CRLF = "\r\n";

  function pad2(n) {
    return n < 10 ? "0" + n : String(n);
  }

  /**
   * Parses YYYY-MM-DD, ISO timestamps, DD.MM.YYYY, or Date into a validated { year, month, day } object.
   */
  function parseCalendarDate(input) {
    if (!input) return null;
    if (input instanceof Date) {
      if (isNaN(input.getTime())) return null;
      return {
        year: input.getUTCFullYear(),
        month: input.getUTCMonth() + 1,
        day: input.getUTCDate()
      };
    }

    var s = String(input).trim();
    if (!s) return null;

    var mIso = /^(\d{4})-(\d{2})-(\d{2})/.exec(s);
    if (mIso) {
      return validateYmd(Number(mIso[1]), Number(mIso[2]), Number(mIso[3]));
    }

    var mCompact = /^(\d{4})(\d{2})(\d{2})$/.exec(s);
    if (mCompact) {
      return validateYmd(Number(mCompact[1]), Number(mCompact[2]), Number(mCompact[3]));
    }

    var mTr = /^(\d{1,2})\.(\d{1,2})\.(\d{4})$/.exec(s);
    if (mTr) {
      return validateYmd(Number(mTr[3]), Number(mTr[2]), Number(mTr[1]));
    }

    return null;
  }

  function validateYmd(year, month, day) {
    if (!Number.isInteger(year) || !Number.isInteger(month) || !Number.isInteger(day)) return null;
    if (year < 1970 || year > 2100 || month < 1 || month > 12 || day < 1 || day > 31) return null;
    var dt = new Date(Date.UTC(year, month - 1, day));
    if (
      dt.getUTCFullYear() !== year ||
      dt.getUTCMonth() + 1 !== month ||
      dt.getUTCDate() !== day
    ) {
      return null;
    }
    return { year: year, month: month, day: day };
  }

  function formatIcsDate(ymd) {
    return String(ymd.year) + pad2(ymd.month) + pad2(ymd.day);
  }

  function formatIsoDate(ymd) {
    return String(ymd.year) + "-" + pad2(ymd.month) + "-" + pad2(ymd.day);
  }

  function formatTrDate(ymd) {
    return pad2(ymd.day) + "." + pad2(ymd.month) + "." + String(ymd.year);
  }

  function addDays(ymd, days) {
    var dt = new Date(Date.UTC(ymd.year, ymd.month - 1, ymd.day + (days || 0)));
    return {
      year: dt.getUTCFullYear(),
      month: dt.getUTCMonth() + 1,
      day: dt.getUTCDate()
    };
  }

  function compareYmd(a, b) {
    if (a.year !== b.year) return a.year - b.year;
    if (a.month !== b.month) return a.month - b.month;
    return a.day - b.day;
  }

  function todayUtcYmd() {
    var now = new Date();
    return {
      year: now.getUTCFullYear(),
      month: now.getUTCMonth() + 1,
      day: now.getUTCDate()
    };
  }

  function formatUtcTimestamp(dateObj) {
    var d = (dateObj instanceof Date && !isNaN(dateObj.getTime())) ? dateObj : new Date();
    return (
      String(d.getUTCFullYear()) +
      pad2(d.getUTCMonth() + 1) +
      pad2(d.getUTCDate()) +
      "T" +
      pad2(d.getUTCHours()) +
      pad2(d.getUTCMinutes()) +
      pad2(d.getUTCSeconds()) +
      "Z"
    );
  }

  /**
   * RFC 5545 Section 3.3.11 TEXT escaping.
   */
  function escapeIcsText(val) {
    return String(val === null || val === undefined ? "" : val)
      .replace(/\\/g, "\\\\")
      .replace(/\r\n|\r|\n/g, "\\n")
      .replace(/;/g, "\\;")
      .replace(/,/g, "\\,");
  }

  /**
   * Sanitizes URLs to prevent CRLF injection or javascript:/data: protocols.
   */
  function safeUrl(raw) {
    if (typeof raw !== "string") return "";
    var trimmed = raw.replace(/[\r\n\t\0]/g, "").trim();
    if (!trimmed) return "";
    if (/^https?:\/\//i.test(trimmed)) return trimmed;
    if (trimmed.charAt(0) === "/" && trimmed.charAt(1) !== "/") {
      return BASE_URL + trimmed;
    }
    return "";
  }

  /**
   * Deterministic FNV-1a 32-bit hex hash for fallback UIDs.
   */
  function hashText(str) {
    var h = 2166136261;
    var s = String(str || "");
    for (var i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return (h >>> 0).toString(16);
  }

  function sanitizeUidPart(val) {
    return String(val === null || val === undefined ? "" : val)
      .trim()
      .replace(/[^a-zA-Z0-9._-]+/g, "-")
      .replace(/^-+|-+$/g, "")
      .slice(0, 80);
  }

  /**
   * UTF-8 byte length of a single Unicode code point.
   */
  function utf8ByteLength(cp) {
    if (cp <= 0x7F) return 1;
    if (cp <= 0x7FF) return 2;
    if (cp <= 0xFFFF) return 3;
    return 4;
  }

  /**
   * RFC 5545 Section 3.1 line folding: <= 75 UTF-8 octets per line,
   * never splitting mid-codepoint or surrogate pair.
   */
  function foldIcsLine(line) {
    var str = String(line || "");
    var chunks = [];
    var current = "";
    var currentOctets = 0;
    var limit = 75;

    for (var i = 0; i < str.length; ) {
      var cp = str.codePointAt(i);
      var step = cp > 0xFFFF ? 2 : 1;
      var ch = str.slice(i, i + step);
      var bytes = utf8ByteLength(cp);

      if (currentOctets + bytes > limit && current.length > 0) {
        chunks.push(current);
        current = " " + ch;
        currentOctets = 1 + bytes;
      } else {
        current += ch;
        currentOctets += bytes;
      }
      i += step;
    }
    if (current.length > 0 || chunks.length === 0) {
      chunks.push(current);
    }
    return chunks.join(CRLF);
  }

  /**
   * Normalizes a job record, KPSS expiry status, or custom calendar item into a unified descriptor.
   */
  function normalizeItem(raw) {
    if (!raw || typeof raw !== "object") return null;

    // Support passing a kpssStatus object directly
    if (raw.expires_on && !raw.application_end_date && !raw.application_start_date && raw.kind !== "kpss_expiry" && !raw.summary && !raw.title) {
      raw = buildKpssExpiryEvent(raw);
      if (!raw) return null;
    }

    var startYmd = parseCalendarDate(raw.application_start_date || raw.start_date);
    var endYmd = parseCalendarDate(raw.application_end_date || raw.end_date);
    var explicitYmd = parseCalendarDate(raw.event_date || raw.date || raw.expires_on);
    var today = todayUtcYmd();

    var isKpssExpiry = raw.kind === "kpss_expiry" || (Boolean(raw.expires_on) && !startYmd && !endYmd);
    var isUpcoming = Boolean(
      raw.is_upcoming ||
      (raw.status && String(raw.status).toUpperCase().indexOf("YAKINDA") !== -1) ||
      (startYmd && !explicitYmd && compareYmd(startYmd, today) > 0)
    );

    var targetYmd = null;
    var dtEndYmd = null;
    var mode = "active";

    if (isKpssExpiry && explicitYmd) {
      targetYmd = explicitYmd;
      dtEndYmd = addDays(targetYmd, 1);
      mode = "kpss_expiry";
    } else if (explicitYmd) {
      targetYmd = explicitYmd;
      dtEndYmd = (endYmd && compareYmd(endYmd, targetYmd) > 0) ? addDays(endYmd, 1) : addDays(targetYmd, 1);
      mode = raw.kind || "custom";
    } else if (isUpcoming && startYmd) {
      targetYmd = startYmd;
      dtEndYmd = addDays(targetYmd, 1);
      mode = "upcoming";
    } else if (endYmd) {
      targetYmd = endYmd;
      dtEndYmd = addDays(targetYmd, 1);
      mode = "deadline";
    } else if (startYmd) {
      targetYmd = startYmd;
      dtEndYmd = addDays(targetYmd, 1);
      mode = "upcoming";
    } else {
      return null;
    }

    var institution = String(raw.institution || "").trim();
    var position = String(raw.position || "").trim();
    var baseTitle = String(raw.summary || raw.title || "").trim();
    if (!baseTitle) {
      baseTitle = [institution, position].filter(Boolean).join(" — ") || "Kamu İlanı Hatırlatması";
    }

    var summary = raw.summary ? String(raw.summary).trim() : "";
    if (!summary) {
      if (mode === "kpss_expiry") {
        summary = baseTitle;
      } else if (mode === "upcoming") {
        summary = "Başvuru Başlıyor: " + baseTitle;
      } else {
        summary = "Son Başvuru: " + baseTitle;
      }
    }

    var descParts = [];
    if (raw.description) {
      descParts.push(String(raw.description).trim());
    } else {
      if (institution) descParts.push("Kurum: " + institution);
      if (position && position !== institution) descParts.push("Kadro / Pozisyon: " + position);
      if (raw.quota_display) descParts.push("Kontenjan: " + raw.quota_display);
      if (raw.kpss_requirement) descParts.push("KPSS Şartı: " + raw.kpss_requirement);
      if (startYmd) descParts.push("Başvuru Başlangıç: " + formatTrDate(startYmd));
      if (endYmd) descParts.push("Son Başvuru Tarihi: " + formatTrDate(endYmd));
      if (mode === "upcoming") {
        descParts.push("Not: Başvurular henüz başlamadı. Başlangıç günü kılavuzu kontrol ediniz.");
      } else if (mode === "deadline") {
        descParts.push("Not: Başvuru işlemlerinizi son gün yoğunluğuna bırakmadan tamamlayınız.");
      }
    }

    var eventUrl = safeUrl(raw.url || raw.source_url || raw.pdf_url || (raw.slug ? "/ilan/" + raw.slug + "/" : "/kariyer-robotu/"));
    if (eventUrl && descParts.join("\n").indexOf(eventUrl) === -1) {
      descParts.push("Resmi Bağlantı: " + eventUrl);
    }

    var location = String(raw.location || raw.city || "Türkiye Geneli").trim();

    var rawId = raw.uid_part || raw.id;
    var uidPart = sanitizeUidPart(rawId);
    if (!uidPart) {
      uidPart = hashText(summary + "|" + formatIcsDate(targetYmd) + "|" + eventUrl);
    }

    return {
      uid: "kpr-" + uidPart + "@kamupersonelrehberiniz.me",
      mode: mode,
      startYmd: targetYmd,
      endYmd: dtEndYmd,
      summary: summary,
      description: descParts.join("\n"),
      location: location,
      url: eventUrl,
      dtstamp: raw.dtstamp ? parseDtstamp(raw.dtstamp) : formatUtcTimestamp(new Date())
    };
  }

  function parseDtstamp(val) {
    if (typeof val === "string" && /^\d{8}T\d{6}Z$/.test(val.trim())) {
      return val.trim();
    }
    var d = new Date(val);
    return formatUtcTimestamp(d);
  }

  /**
   * Builds a calendar item for KPSS 2-year validity expiry from a kpssStatus object or ISO date string.
   */
  function buildKpssExpiryEvent(kpssStatus) {
    if (!kpssStatus) return null;
    var statusObj = typeof kpssStatus === "string" ? { expires_on: kpssStatus } : kpssStatus;
    var expYmd = parseCalendarDate(statusObj.expires_on || statusObj.expiry_date || statusObj.date);
    if (!expYmd) return null;

    var examYmd = parseCalendarDate(statusObj.exam_date || statusObj.kpss_exam_date);
    var scoreType = statusObj.score_type ? String(statusObj.score_type).toUpperCase().trim() : "";
    var scoreVal = (statusObj.score !== null && statusObj.score !== undefined && statusObj.score !== "")
      ? String(statusObj.score)
      : "";
    var examLabel = statusObj.exam_label
      ? String(statusObj.exam_label).trim()
      : (examYmd ? String(examYmd.year) + " KPSS" : "KPSS");

    var summary = "KPSS Puan Geçerlilik Sonu (" + examLabel + (scoreType ? " " + scoreType : "") + ")";
    var lines = [
      examLabel + " puanınızın 2 yıllık resmi geçerlilik süresi " + formatTrDate(expYmd) + " tarihinde sona erecektir."
    ];
    if (examYmd) {
      lines.push("Sınav / Sonuç Tarihi: " + formatTrDate(examYmd));
    }
    if (scoreType || scoreVal) {
      lines.push("Kayıtlı Puan: " + [scoreType, scoreVal].filter(Boolean).join(" "));
    }
    lines.push("Bu tarihten önce açık merkezi (ÖSYM) ve 4/B sözleşmeli alımları değerlendirmeniz, yeni KPSS takvimini takip etmeniz önerilir.");

    var idSuffix = formatIcsDate(expYmd) + (scoreType ? "-" + scoreType.toLowerCase() : "");
    return {
      id: "kpss-expiry-" + idSuffix,
      kind: "kpss_expiry",
      date: formatIsoDate(expYmd),
      expires_on: formatIsoDate(expYmd),
      summary: summary,
      title: summary,
      description: lines.join("\n"),
      location: "ÖSYM / Türkiye Geneli",
      url: BASE_URL + "/kariyer-robotu/"
    };
  }

  /**
   * Builds a single RFC 5545 VEVENT block (folded to <= 75 UTF-8 octets, CRLF line endings).
   */
  function buildIcsEvent(item) {
    var norm = normalizeItem(item);
    if (!norm) return "";

    var alarm2dDesc = escapeIcsText("2 gün kaldı: " + norm.summary);
    var alarm6hDesc = escapeIcsText("Son 6 saat: " + norm.summary);

    var lines = [
      "BEGIN:VEVENT",
      "UID:" + norm.uid,
      "DTSTAMP:" + norm.dtstamp,
      "DTSTART;VALUE=DATE:" + formatIcsDate(norm.startYmd),
      "DTEND;VALUE=DATE:" + formatIcsDate(norm.endYmd),
      "SUMMARY:" + escapeIcsText(norm.summary),
      "DESCRIPTION:" + escapeIcsText(norm.description),
      "LOCATION:" + escapeIcsText(norm.location)
    ];

    if (norm.url) {
      lines.push("URL:" + norm.url);
    }

    lines.push(
      "BEGIN:VALARM",
      "ACTION:DISPLAY",
      "TRIGGER:-P2D",
      "DESCRIPTION:" + alarm2dDesc,
      "END:VALARM",
      "BEGIN:VALARM",
      "ACTION:DISPLAY",
      "TRIGGER:-PT6H",
      "DESCRIPTION:" + alarm6hDesc,
      "END:VALARM",
      "END:VEVENT"
    );

    return lines.map(foldIcsLine).join(CRLF);
  }

  /**
   * Builds a complete RFC 5545 VCALENDAR document for one or more items.
   */
  function buildIcsCalendar(items, calName) {
    var list = Array.isArray(items) ? items : (items ? [items] : []);
    var events = [];
    for (var i = 0; i < list.length; i++) {
      var ev = buildIcsEvent(list[i]);
      if (ev) events.push(ev);
    }

    var headerLines = [
      "BEGIN:VCALENDAR",
      "VERSION:2.0",
      "PRODID:" + PRODID,
      "CALSCALE:GREGORIAN",
      "METHOD:PUBLISH",
      "X-WR-CALNAME:" + escapeIcsText(calName || DEFAULT_CAL_NAME),
      "X-WR-TIMEZONE:Europe/Istanbul"
    ].map(foldIcsLine);

    var parts = headerLines.concat(events);
    parts.push("END:VCALENDAR");
    return parts.join(CRLF) + CRLF;
  }

  /**
   * Triggers a browser download of an .ics file and safely revokes the Blob URL after 4 seconds.
   */
  function downloadIcsFile(items, filename, calName) {
    if (typeof document === "undefined" || typeof Blob === "undefined" || typeof URL === "undefined" || typeof URL.createObjectURL !== "function") {
      return false;
    }
    var list = Array.isArray(items) ? items : (items ? [items] : []);
    var validEvents = [];
    for (var i = 0; i < list.length; i++) {
      if (normalizeItem(list[i])) validEvents.push(list[i]);
    }
    if (!validEvents.length) return false;

    var icsText = buildIcsCalendar(validEvents, calName);
    var safeName = String(filename || DEFAULT_FILENAME)
      .replace(/[^a-zA-Z0-9._-]+/g, "-")
      .replace(/^-+|-+$/g, "");
    if (!safeName) safeName = DEFAULT_FILENAME;
    if (!/\.ics$/i.test(safeName)) safeName += ".ics";

    var blob = new Blob([icsText], { type: "text/calendar;charset=utf-8" });
    var blobUrl = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = blobUrl;
    a.download = safeName;
    a.style.display = "none";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);

    setTimeout(function () {
      try { URL.revokeObjectURL(blobUrl); } catch (e) {}
    }, 4000);

    return true;
  }

  /**
   * Builds a clean Google Calendar TEMPLATE URL for an active job, upcoming job, or KPSS expiry event.
   */
  function buildGoogleCalendarUrl(item) {
    var norm = normalizeItem(item);
    if (!norm) return "";

    var datesParam = formatIcsDate(norm.startYmd) + "/" + formatIcsDate(norm.endYmd);
    var query = [
      "action=TEMPLATE",
      "text=" + encodeURIComponent(norm.summary),
      "dates=" + encodeURIComponent(datesParam),
      "details=" + encodeURIComponent(norm.description),
      "location=" + encodeURIComponent(norm.location),
      "ctz=Europe%2FIstanbul"
    ].join("&");

    return "https://calendar.google.com/calendar/render?" + query;
  }

  return {
    PRODID: PRODID,
    parseCalendarDate: parseCalendarDate,
    escapeIcsText: escapeIcsText,
    foldIcsLine: foldIcsLine,
    buildKpssExpiryEvent: buildKpssExpiryEvent,
    buildIcsEvent: buildIcsEvent,
    buildIcsCalendar: buildIcsCalendar,
    downloadIcsFile: downloadIcsFile,
    buildGoogleCalendarUrl: buildGoogleCalendarUrl
  };
});
