"""
Kamu Personel Rehberi — Doğal Türkçe Sesli & Müzik Kütüphaneli Instagram Reels Stüdyosu (10–15 sn, 1080×1920)
=============================================================================================================
Mevcut statik Fotoğraf Feed (1080×1350) sistemine dokunmadan tamamen ekstra olarak çalışır:
  - 6 dahili %100 telifsiz MP3 fon müziği + Supabase social_music_custom (telifsiz veya telifli özel parçalar)
  - Doğal (robotik olmayan) Türkçe Neural AI Sesli Anlatım (Microsoft Azure Neural: Ahmet / Emel)
  - Başvuru başlangıç tarihine duyarlı akıllı spiker metni ("başladı" vs "14 Aralık tarihinde başlıyor")
  - Yayın kalitesinde FFmpeg sidechain audio ducking (spiker konuşurken fon müziği otomatik yumuşakça kısılır)
  - 1080×1350 V1 Master kapağını 1080×1920 (9:16) tertemiz Reels çerçevesine oturtur (Ken Burns + altın süre çizgisi)
  - H.264 (yuv420p, 30fps, faststart) + AAC 128k Meta Reels API uyumlu MP4
"""

import asyncio
import base64
import concurrent.futures
import json
import math
import re
import shutil
import struct
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
from PIL import Image, ImageEnhance, ImageFilter

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
AUDIO_DIR = ROOT_DIR / "graphics" / "assets" / "audio"
LIBRARY_DIR = ROOT_DIR / "website" / "assets" / "audio" / "library"
MUSIC_MANIFEST_PATH = ROOT_DIR / "website" / "data" / "music_library_manifest.json"

DEFAULT_VOICE = "tr-TR-AhmetNeural"
ALLOWED_VOICES = {
    "tr-TR-AhmetNeural": {"label": "Ahmet — Haber Spikeri (Erkek)", "rate": "+4%"},
    "tr-TR-EmelNeural": {"label": "Emel — Haber Spikeri (Kadın)", "rate": "+3%"},
}

_TR_LOWER_MAP = str.maketrans({"İ": "i", "I": "ı", "Ğ": "ğ", "Ü": "ü", "Ş": "ş", "Ö": "ö", "Ç": "ç"})
_TR_UPPER_MAP = str.maketrans({"i": "İ", "ı": "I", "ğ": "Ğ", "ü": "Ü", "ş": "Ş", "ö": "Ö", "ç": "Ç"})

_PRESERVE_ACRONYMS = {
    "KPSS", "ÖSYM", "AFAD", "SGK", "TOKİ", "MEB", "HSK", "MSB", "TCDD", "TÜBİTAK",
    "YKS", "ALES", "YDTS", "E-YDTS", "İŞKUR", "DSİ", "OGM", "BDDK", "SPK", "BTK",
    "RTÜK", "KVKK", "TÜİK", "TİKA", "YTB", "YÖK", "KGM", "DHMİ", "BOTAŞ", "EÜAŞ",
    "TEİAŞ", "TÜRASAŞ", "İBB", "ABB", "İSKİ", "EGO", "İETT", "PTT", "TRT", "TSK",
    "JGK", "PA", "POMEM", "PMYO", "DGS", "YDS", "EKPSS", "MEYS", "ÇSGB", "HMB",
}


def _tr_lower(s: str) -> str:
    return str(s or "").translate(_TR_LOWER_MAP).lower()


def _tr_upper(s: str) -> str:
    return str(s or "").translate(_TR_UPPER_MAP).upper()


def _tr_title_word(word: str) -> str:
    if not word:
        return ""
    clean_u = _tr_upper(re.sub(r"[^A-Za-zÇĞİÖŞÜçğıöşü0-9\-]", "", word))
    if clean_u in _PRESERVE_ACRONYMS:
        return word if clean_u == _tr_upper(word) else _tr_upper(word)
    low = _tr_lower(word)
    if low in ("ve", "ile", "için", "da", "de", "mi", "mı", "mu", "mü"):
        return low
    return _tr_upper(low[0]) + low[1:]


def naturalize_turkish_for_tts(text_in: str) -> str:
    """
    Büyük harfli kurum/başlık metinlerini ve kısaltmaları Neural TTS'in doğal, akıcı
    Türkçe diksiyonla okuyabileceği biçime dönüştürür.
    """
    s = re.sub(r"\s+", " ", str(text_in or "")).strip()
    if not s:
        return ""
    # Emoji ve süsleme sembollerini kaldır
    s = re.sub(r"[📢🚨📌🎓📊📍🗓👉💬🔗🕒🟢🟡🔴⚡✨🎬🎵🎙️•↓↗✓✕]", " ", s)
    # Kısaltmaları doğal telaffuza aç
    replacements = [
        (r"\bÜNV\.?\b", "Üniversitesi"),
        (r"\bÜNİ\.?\b", "Üniversitesi"),
        (r"\bBŞK\.?\b", "Başkanlığı"),
        (r"\bMD\.?\b", "Müdürlüğü"),
        (r"\bMÜD\.?\b", "Müdürlüğü"),
        (r"\bBAK\.?\b", "Bakanlığı"),
        (r"\bBEL\.?\b", "Belediyesi"),
        (r"\bGEN\.?\s*MÜD\.?\b", "Genel Müdürlüğü"),
        (r"\bT\.C\.?\s*", ""),
        (r"\b4/B\b", "4 B"),
        (r"\b4/D\b", "4 D"),
    ]
    for pat, rep in replacements:
        s = re.sub(pat, rep, s, flags=re.IGNORECASE)

    # Binlik ayraçlı sayıları (1.170 -> 1170) doğal okunacak forma getir
    s = re.sub(r"\b(\d{1,3})\.(\d{3})\b", r"\1\2", s)

    # Eğer metin çoğunlukla BÜYÜK HARF ise doğal Türkçe Title/Sentence Case yap
    letters = [ch for ch in s if ch.isalpha()]
    upper_ratio = (sum(1 for ch in letters if ch.isupper()) / max(1, len(letters)))
    if upper_ratio > 0.65:
        words = s.split(" ")
        s = " ".join(_tr_title_word(w) for w in words if w)

    s = re.sub(r"\s+", " ", s).strip(" -–—:,")
    return s


def build_reels_voiceover_script(
    title: str = "",
    subtitle: str = "",
    is_news: bool = False,
    is_upcoming: bool = False,
    start_short_tr: str = "",
    kpss_free: bool = False,
    custom_text: str = "",
) -> str:
    """
    İlan veya haber için 6–9 saniyelik, doğal haber spikeri tonunda Türkçe seslendirme metni üretir.
    Başvurusu henüz başlamamış ilanlarda asla 'başladı' demez; başlangıç tarihini doğru okur.
    """
    if custom_text and custom_text.strip():
        return re.sub(r"\s+", " ", custom_text.strip())[:240]

    clean_title = naturalize_turkish_for_tts(title)
    clean_sub = naturalize_turkish_for_tts(subtitle)

    if is_news:
        headline_read = clean_title or clean_sub or "Önemli kamu gündemi gelişmesi"
        headline_read = headline_read.rstrip(".!?")
        if len(headline_read) > 125:
            headline_read = headline_read[:122].rsplit(" ", 1)[0]
        return f"Son dakika! {headline_read}. Tüm detaylar açıklamada."

    # İlan modu: kurum + kontenjan/kadro
    inst = re.sub(r"\b(Rektörlüğü|Rektörlüğünden|Başkanlığından|Bakanlığından|Müdürlüğünden)$", "", clean_title, flags=re.IGNORECASE).strip()
    inst = inst or clean_title or "Kamu kurumu"

    # Alt başlıktaki tekrar eden "Başladı / Yakında / Başvuruları" sözcüklerini temizle
    sub_core = re.sub(
        r"\b(başvuruları\s+başladı|başladı|yakında|başlıyor|resmen\s+açıldı)\b!?",
        "",
        clean_sub,
        flags=re.IGNORECASE,
    ).strip(" -–—:,")
    if not sub_core or _tr_lower(sub_core) == _tr_lower(inst):
        sub_core = "personel alımı"
    elif "alım" not in _tr_lower(sub_core) and "ilan" not in _tr_lower(sub_core):
        sub_core = f"{sub_core} alımı"

    # Alt başlık kurum adıyla başlıyorsa tekrarı sil
    if _tr_lower(sub_core).startswith(_tr_lower(inst)):
        sub_core = sub_core[len(inst):].strip(" -–—:,") or "personel alımı"

    try:
        from graphics.html_studio.renderer import SHOW_QUOTA_IN_SOCIAL_CARDS
    except Exception:
        SHOW_QUOTA_IN_SOCIAL_CARDS = False

    if not SHOW_QUOTA_IN_SOCIAL_CARDS:
        sub_core = re.sub(r"^\d[\d\.]*\s*(?:kişilik|kişi|adet)\s*", "", sub_core, flags=re.IGNORECASE).strip(" -–—:,")
        sub_core = re.sub(r"^\d[\d\.]*\s+(?=personel|memur|işçi|kadro|sözleşmeli)", "", sub_core, flags=re.IGNORECASE).strip(" -–—:,")
        if not sub_core or _tr_lower(sub_core) in ("alım", "alımı"):
            sub_core = "personel alımı"

    kpss_note = "KPSS şartsız alım. " if kpss_free else ""

    if is_upcoming:
        st = naturalize_turkish_for_tts(start_short_tr)
        if st:
            return f"Dikkat! {inst}, {sub_core} başvuruları {st} tarihinde başlıyor. {kpss_note}Tüm başvuru şartları açıklamada."
        return f"Dikkat! {inst}, {sub_core} başvuru takvimi açıklandı. {kpss_note}Tüm detaylar açıklamada."

    return f"Dikkat! {inst}, {sub_core} başvuruları başladı. {kpss_note}Tüm detaylar açıklamada."


def _find_ffmpeg() -> Optional[str]:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _find_ffprobe() -> Optional[str]:
    exe = shutil.which("ffprobe")
    if exe:
        return exe
    ff = _find_ffmpeg()
    if ff:
        cand = Path(ff).with_name("ffprobe" + Path(ff).suffix)
        if cand.exists():
            return str(cand)
    return None


def _probe_audio_duration(audio_path: Path) -> float:
    ffprobe = _find_ffprobe()
    if ffprobe and audio_path.exists():
        try:
            proc = subprocess.run(
                [
                    ffprobe, "-v", "error", "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path),
                ],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return max(0.0, float(proc.stdout.strip()))
        except Exception:
            pass
    # Yedek kaba tahmin (~12 KB/s 96k mp3)
    try:
        return max(1.0, audio_path.stat().st_size / 12000.0)
    except Exception:
        return 6.0


def synthesize_turkish_voiceover_with_timings(
    text_script: str,
    out_mp3_path: Path,
    voice: str = DEFAULT_VOICE,
    delay_offset_sec: float = 0.45,
) -> Tuple[Optional[Path], List[Dict[str, Any]]]:
    """
    Microsoft Azure Neural Türkçe ses motoru (edge-tts) ile MP3 seslendirme VE
    milisaniye hassasiyetinde WordBoundary kelime zaman damgalarını birlikte üretir.
    """
    clean_text = re.sub(r"\s+", " ", str(text_script or "")).strip()
    if not clean_text:
        return None, []

    voice_id = voice if voice in ALLOWED_VOICES else DEFAULT_VOICE
    rate = ALLOWED_VOICES[voice_id]["rate"]
    out_mp3_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        import edge_tts
    except Exception as e:
        print(f"⚠️ edge-tts modülü bulunamadı, seslendirme atlanıyor: {e}")
        return None, []

    async def _run_stream() -> List[Dict[str, Any]]:
        comm = edge_tts.Communicate(clean_text, voice=voice_id, rate=rate)
        audio_chunks = bytearray()
        timings: List[Dict[str, Any]] = []
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                audio_chunks.extend(chunk.get("data") or b"")
            elif ctype == "WordBoundary":
                w_txt = str(chunk.get("text") or "").strip()
                if w_txt:
                    st = (float(chunk.get("offset") or 0) / 10_000_000.0) + delay_offset_sec
                    du = max(0.08, float(chunk.get("duration") or 0) / 10_000_000.0)
                    timings.append({"text": w_txt, "start": round(st, 3), "end": round(st + du, 3)})
        if audio_chunks:
            out_mp3_path.write_bytes(bytes(audio_chunks))
        return timings

    def _run_sync() -> List[Dict[str, Any]]:
        try:
            asyncio.get_running_loop()
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                return pool.submit(lambda: asyncio.run(_run_stream())).result(timeout=45)
        except RuntimeError:
            return asyncio.run(_run_stream())

    for attempt in range(2):
        try:
            wb_timings = _run_sync()
            if out_mp3_path.exists() and out_mp3_path.stat().st_size > 1500:
                if not wb_timings:
                    from graphics.html_studio.reels_motion_engine import build_proportional_word_timings
                    est_dur = _probe_audio_duration(out_mp3_path)
                    wb_timings = build_proportional_word_timings(clean_text, est_dur, start_offset=delay_offset_sec)
                return out_mp3_path, wb_timings
        except Exception as e:
            print(f"⚠️ Neural TTS stream deneme {attempt + 1} başarısız ({voice_id}): {str(e)[:120]}")
    return None, []


def synthesize_turkish_voiceover(
    text_script: str,
    out_mp3_path: Path,
    voice: str = DEFAULT_VOICE,
) -> Optional[Path]:
    """
    Microsoft Azure Neural Türkçe ses motoru (edge-tts) ile robotik olmayan,
    doğal haber spikeri seslendirmesi (MP3) üretir.
    """
    mp3_path, _ = synthesize_turkish_voiceover_with_timings(
        text_script=text_script,
        out_mp3_path=out_mp3_path,
        voice=voice,
    )
    return mp3_path


def _synthesize_fallback_wav(out_path: Path, duration_sec: float = 16.0, mode: str = "prestige") -> Path:
    """Acil durum yedek telifsiz WAV fon müziği (kütüphane MP3'leri bulunamazsa)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sr = 44100
    n_samples = int(sr * duration_sec)
    chords = (
        [(146.83, 220.00, 261.63, 329.63), (116.54, 174.61, 220.00, 293.66), (130.81, 196.00, 261.63, 329.63), (146.83, 220.00, 293.66, 349.23)]
        if mode == "breaking"
        else [(130.81, 196.00, 246.94, 293.66), (110.00, 164.81, 220.00, 261.63), (87.31, 174.61, 220.00, 261.63), (98.00, 196.00, 246.94, 293.66)]
    )
    chord_len = duration_sec / len(chords)
    frames = bytearray()
    two_pi = 2.0 * math.pi
    for i in range(n_samples):
        t = i / sr
        c_idx = min(len(chords) - 1, int(t / chord_len))
        freqs = chords[c_idx]
        pad = sum((0.18 if fi == 0 else 0.11) * math.sin(two_pi * f * t) for fi, f in enumerate(freqs))
        master = 0.65
        if t < 0.6:
            master *= t / 0.6
        elif t > duration_sec - 1.2:
            master *= max(0.0, (duration_sec - t) / 1.2)
        val = max(-0.9, min(0.9, pad * master))
        frames += struct.pack("<hh", int(val * 32767), int(val * 32767))
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))
    return out_path


def _decode_custom_music_to_file(
    temp_dir: Path,
    audio_data_uri: str = "",
    audio_url: str = "",
) -> Optional[Path]:
    """Kullanıcının kütüphaneye eklediği data URI veya URL ses dosyasını geçici dosyaya açar."""
    if audio_data_uri and audio_data_uri.startswith("data:audio/"):
        try:
            header, b64 = audio_data_uri.split(",", 1)
            ext = "mp3"
            if "wav" in header:
                ext = "wav"
            elif "ogg" in header:
                ext = "ogg"
            elif "mp4" in header or "m4a" in header or "aac" in header:
                ext = "m4a"
            elif "webm" in header:
                ext = "webm"
            raw = base64.b64decode(b64)
            if len(raw) > 500:
                out = temp_dir / f"custom_track.{ext}"
                out.write_bytes(raw)
                return out
        except Exception as e:
            print(f"⚠️ Özel müzik data URI çözülemedi: {e}")

    if audio_url and audio_url.startswith(("http://", "https://")):
        try:
            r = requests.get(audio_url, timeout=20, stream=True)
            if r.status_code == 200:
                chunks: List[bytes] = []
                total = 0
                for chunk in r.iter_content(chunk_size=65536):
                    total += len(chunk)
                    if total > 10 * 1024 * 1024:
                        raise RuntimeError("Müzik dosyası 10 MB sınırını aştı")
                    chunks.append(chunk)
                raw = b"".join(chunks)
                if len(raw) > 500:
                    ext = "mp3"
                    low_u = audio_url.lower().split("?")[0]
                    for cand in (".wav", ".m4a", ".ogg", ".aac", ".webm"):
                        if low_u.endswith(cand):
                            ext = cand.lstrip(".")
                            break
                    out = temp_dir / f"custom_track.{ext}"
                    out.write_bytes(raw)
                    return out
        except Exception as e:
            print(f"⚠️ Özel müzik URL indirilemedi: {e}")
    return None


def _lookup_custom_music_from_db(track_key: str) -> Tuple[str, str]:
    """Supabase public.social_music_custom tablosundan track_key ile özel parçayı çeker."""
    try:
        from sqlalchemy import text
        from core.database import engine

        with engine.connect() as conn:
            row = conn.execute(
                text(
                    "SELECT audio_url, audio_data_uri FROM public.social_music_custom "
                    "WHERE track_key = :k LIMIT 1"
                ),
                {"k": track_key},
            ).fetchone()
            if row:
                return str(row[0] or ""), str(row[1] or "")
    except Exception as e:
        print(f"⚠️ Özel müzik DB sorgusu başarısız ({track_key}): {e}")
    return "", ""


def resolve_audio_track(
    is_news: bool = False,
    music_id: str = "auto",
    temp_dir: Optional[Path] = None,
    custom_music_url: str = "",
    custom_music_data_uri: str = "",
) -> Path:
    """
    Seçilen müzik kimliğine (dahili 6 telifsiz MP3 veya kullanıcının eklediği özel
    telifsiz/telifli parça) göre kesin ses dosyasını döner.
    """
    td = temp_dir or Path(tempfile.gettempdir())
    mid = str(music_id or "auto").strip()

    # 1. Payload ile doğrudan gelen özel ses dosyası/URL
    if custom_music_data_uri or custom_music_url:
        custom_path = _decode_custom_music_to_file(td, custom_music_data_uri, custom_music_url)
        if custom_path:
            return custom_path

    # 2. Supabase custom track_key (custom_...)
    if mid.startswith("custom_"):
        db_url, db_data = _lookup_custom_music_from_db(mid)
        custom_path = _decode_custom_music_to_file(td, db_data, db_url)
        if custom_path:
            return custom_path

    # 3. Dahili 6 telifsiz MP3 kütüphanesi (website/assets/audio/library/)
    if mid in ("", "auto"):
        mid = "breaking_pulse" if is_news else "prestige_news"

    safe_mid = re.sub(r"[^a-zA-Z0-9_\-]", "", mid)
    if safe_mid:
        cand_mp3 = LIBRARY_DIR / f"{safe_mid}.mp3"
        if cand_mp3.exists() and cand_mp3.stat().st_size > 4000:
            return cand_mp3

    # Varsayılan kütüphane MP3 yedeği
    default_mp3 = LIBRARY_DIR / ("breaking_pulse.mp3" if is_news else "prestige_news.mp3")
    if default_mp3.exists() and default_mp3.stat().st_size > 4000:
        return default_mp3

    # 4. Son çare yerel WAV sentez
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    fname = "breaking_pulse_bed.wav" if is_news else "prestige_news_bed.wav"
    target = AUDIO_DIR / fname
    if not target.exists() or target.stat().st_size < 10000:
        _synthesize_fallback_wav(target, duration_sec=16.0, mode="breaking" if is_news else "prestige")
    return target


def _prepare_reels_9x16_canvas(cover_path: Path, out_jpg: Path) -> Path:
    """
    1080×1350 V1 Master kapağını 1080×1920 (9:16) tertemiz Reels çerçevesine
    sinematik bulanık koyu arka plan ve ince altın çerçeveyle yerleştirir.
    """
    src = Image.open(cover_path).convert("RGB")

    # 1. Arka plan: aynı görselin koyulaştırılmış, sinematik bulanık 1080×1920 hali
    bg = src.resize((1080, 1920), Image.Resampling.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=36))
    bg = ImageEnhance.Brightness(bg).enhance(0.28)
    bg = ImageEnhance.Contrast(bg).enhance(1.12)

    # 2. Ön plan: 1080×1350 kapağı hafif güvenli payla (1020×1275) ortala
    fg_w, fg_h = 1020, 1275
    fg = src.resize((fg_w, fg_h), Image.Resampling.LANCZOS)
    x0 = (1080 - fg_w) // 2
    y0 = 260

    border_pad = 3
    frame_box = Image.new("RGB", (fg_w + border_pad * 2, fg_h + border_pad * 2), (245, 184, 46))
    bg.paste(frame_box, (x0 - border_pad, y0 - border_pad))
    bg.paste(fg, (x0, y0))

    bg.save(out_jpg, "JPEG", quality=94)
    return out_jpg


def render_reels_video(
    cover_image_path: Path,
    output_mp4_path: Path,
    duration_sec: int = 12,
    is_news: bool = False,
    music_id: str = "auto",
    music_volume: float = 0.16,
    custom_music_url: str = "",
    custom_music_data_uri: str = "",
    voiceover_enabled: bool = True,
    voiceover_text: str = "",
    voiceover_voice: str = DEFAULT_VOICE,
    payload: Optional[Dict[str, Any]] = None,
    reels_style: str = "auto",
    show_subtitles: bool = True,
    engine_mode: str = "motion",
) -> Dict[str, Any]:
    """
    1080×1920 Instagram Reels MP4 üretir.
    - engine_mode="motion" (varsayılan, payload verildiğinde): Playwright + HTML/CSS/SVG
      3 sahneli kod-çizimli motion-graphics + WordBoundary karaoke alt yazı + FFmpeg pipe.
    - Playwright kullanılamazsa veya engine_mode="classic" ise güvenli biçimde Pillow + FFmpeg
      Ken Burns motoruna geri düşer.
    """
    ffmpeg_bin = _find_ffmpeg()
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg bulunamadı! Reels üretimi için ffmpeg kurulu olmalıdır.")

    dur = max(10, min(15, int(duration_sec or 12)))
    vol = max(0.04, min(0.55, float(music_volume if music_volume is not None else 0.16)))
    output_mp4_path.parent.mkdir(parents=True, exist_ok=True)

    voice_used = False
    voice_dur = 0.0
    word_timings: List[Dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="kpr_reels_") as td_str:
        td = Path(td_str)
        audio_path = resolve_audio_track(
            is_news=is_news,
            music_id=music_id,
            temp_dir=td,
            custom_music_url=custom_music_url,
            custom_music_data_uri=custom_music_data_uri,
        )

        voice_mp3: Optional[Path] = None
        if voiceover_enabled and voiceover_text and voiceover_text.strip():
            voice_mp3, word_timings = synthesize_turkish_voiceover_with_timings(
                text_script=voiceover_text,
                out_mp3_path=td / "voiceover.mp3",
                voice=voiceover_voice,
            )
            if voice_mp3 and voice_mp3.exists():
                voice_used = True
                voice_dur = _probe_audio_duration(voice_mp3)
                needed = int(math.ceil(voice_dur + 2.0))
                if needed > dur:
                    dur = min(15, needed)

        if engine_mode != "classic" and isinstance(payload, dict) and payload:
            try:
                from graphics.html_studio.reels_motion_engine import (
                    build_proportional_word_timings,
                    render_motion_reels_mp4,
                )
                eff_timings = word_timings
                if not eff_timings and voiceover_text and show_subtitles:
                    eff_timings = build_proportional_word_timings(voiceover_text, max(4.5, dur - 3.5), start_offset=0.45)
                motion_meta = render_motion_reels_mp4(
                    payload=payload,
                    output_mp4_path=output_mp4_path,
                    audio_path=audio_path,
                    voice_mp3_path=voice_mp3 if voice_used else None,
                    word_timings=eff_timings,
                    duration_sec=dur,
                    is_news=is_news,
                    reels_style=reels_style,
                    show_subtitles=show_subtitles,
                    music_volume=vol,
                    cover_image_path=cover_image_path,
                    ffmpeg_bin=ffmpeg_bin,
                    fps=30,
                )
                return {
                    "path": output_mp4_path,
                    "duration_sec": motion_meta["duration_sec"],
                    "engine_mode": motion_meta["engine_mode"],
                    "reels_style": motion_meta["reels_style"],
                    "music_track": audio_path.name,
                    "music_volume": vol,
                    "voiceover_used": voice_used,
                    "voiceover_voice": voiceover_voice if voice_used else "",
                    "voiceover_duration_sec": round(voice_dur, 2),
                }
            except Exception as motion_err:
                print(f"⚠️ Motion Reels v2 geri düşüşü (classic Ken Burns kullanılıyor): {str(motion_err)[:220]}")

        base_frame = _prepare_reels_9x16_canvas(cover_image_path, td / "reels_frame.jpg")
        fps = 30
        total_frames = dur * fps
        fade_out_start = max(1.0, dur - 1.4)

        vf = (
            f"scale=2160:3840,"
            f"zoompan=z='1+0.06*(on/{total_frames})':d={total_frames}:"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps={fps},"
            f"drawbox=x=0:y=1912:w='1080*(t/{dur})':h=8:color=0xF5B82E@0.92:t=fill,"
            f"fade=t=in:st=0:d=0.45,format=yuv420p"
        )

        if voice_used and voice_mp3 is not None:
            # Broadcast Audio Ducking: Kısık fon müziği spiker konuşurken sidechain ile yumuşakça daha da kısılır
            filter_complex = (
                f"[2:a]aformat=sample_rates=44100:channel_layouts=stereo,"
                f"highpass=f=85,adelay=450|450,loudnorm=I=-14:TP=-1.5:LRA=7,asplit=2[vo_mix][vo_sc];"
                f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo,"
                f"volume={vol:.3f},afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_start:.2f}:d=1.4[bg_base];"
                f"[bg_base][vo_sc]sidechaincompress=threshold=0.025:ratio=6:attack=40:release=380:makeup=1[bg_ducked];"
                f"[bg_ducked][vo_mix]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                f"alimiter=limit=0.95[aout]"
            )
            cmd = [
                ffmpeg_bin, "-y",
                "-loop", "1", "-i", str(base_frame),
                "-stream_loop", "-1", "-i", str(audio_path),
                "-i", str(voice_mp3),
                "-t", str(dur),
                "-vf", vf,
                "-filter_complex", filter_complex,
                "-map", "0:v", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                "-profile:v", "main", "-level", "4.0", "-pix_fmt", "yuv420p", "-r", str(fps),
                "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
                "-movflags", "+faststart",
                str(output_mp4_path),
            ]
        else:
            af = (
                f"aformat=sample_rates=44100:channel_layouts=stereo,"
                f"volume={max(vol, 0.35):.3f},"
                f"afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out_start:.2f}:d=1.4"
            )
            cmd = [
                ffmpeg_bin, "-y",
                "-loop", "1", "-i", str(base_frame),
                "-stream_loop", "-1", "-i", str(audio_path),
                "-t", str(dur),
                "-vf", vf,
                "-af", af,
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                "-profile:v", "main", "-level", "4.0", "-pix_fmt", "yuv420p", "-r", str(fps),
                "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
                "-movflags", "+faststart",
                str(output_mp4_path),
            ]

        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if proc.returncode != 0 or not output_mp4_path.exists():
            raise RuntimeError(f"ffmpeg Reels render hatası: {(proc.stderr or proc.stdout)[-320:]}")

    return {
        "path": output_mp4_path,
        "duration_sec": dur,
        "engine_mode": "classic",
        "reels_style": "classic",
        "music_track": audio_path.name,
        "music_volume": vol,
        "voiceover_used": voice_used,
        "voiceover_voice": voiceover_voice if voice_used else "",
        "voiceover_duration_sec": round(voice_dur, 2),
    }
