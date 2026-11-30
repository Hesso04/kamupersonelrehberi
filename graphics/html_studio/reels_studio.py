"""
Kamu Personel Rehberi — Telifsiz Sesli Instagram Reels Üretici (10–15 sn, 1080×1920)
====================================================================================
Mevcut statik Fotoğraf Feed (1080×1350) sistemine dokunmadan tamamen ekstra olarak çalışır:
  - %100 özgün, telifsiz haber/duyuru enstrümantal fon müzikleri (WAV/MP3)
  - 1080×1350 V1 Master kapağını 1080×1920 (9:16) Instagram Reels güvenli alanına oturtur
  - Yumuşak sinematik Ken Burns yakınlaşma + altta ince ilerleyen altın süre çizgisi
  - H.264 (yuv420p, 30fps, faststart) + AAC 128k (fade-in/fade-out) Meta Reels API uyumlu MP4
"""

import math
import shutil
import struct
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Optional

from PIL import Image, ImageEnhance, ImageFilter

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
AUDIO_DIR = ROOT_DIR / "graphics" / "assets" / "audio"


def _find_ffmpeg() -> Optional[str]:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _synthesize_broadcast_bed(out_path: Path, duration_sec: float = 16.0, mode: str = "prestige") -> Path:
    """
    %100 telifsiz, sıcak haber bülteni / kurumsal duyuru enstrümantal fon müziği üretir (44.1kHz stereo WAV).
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sr = 44100
    n_samples = int(sr * duration_sec)

    # Akor progresyonu (D-min9 / Bb-maj7 / G-min7 / A-sus4 — Bloomberg / BBC haber atmosferi)
    if mode == "breaking":
        chords = [
            (146.83, 220.00, 261.63, 329.63),  # Dm7
            (116.54, 174.61, 220.00, 293.66),  # Bbmaj7
            (130.81, 196.00, 261.63, 329.63),  # C
            (146.83, 220.00, 293.66, 349.23),  # Dm
        ]
        pulse_hz = 2.0  # 120 BPM yumuşak haber ritmi
    else:
        chords = [
            (130.81, 196.00, 246.94, 293.66),  # Cmaj9
            (110.00, 164.81, 220.00, 261.63),  # Am7
            (87.31, 174.61, 220.00, 261.63),   # Fmaj7
            (98.00, 196.00, 246.94, 293.66),   # G6
        ]
        pulse_hz = 1.5  # 90 BPM prestijli sakin akış

    chord_len = duration_sec / len(chords)
    frames = bytearray()
    two_pi = 2.0 * math.pi

    for i in range(n_samples):
        t = i / sr
        c_idx = min(len(chords) - 1, int(t / chord_len))
        c_local = t - c_idx * chord_len
        freqs = chords[c_idx]

        # Yumuşak akor geçiş zarfı
        c_env = 1.0
        if c_local < 0.18:
            c_env = c_local / 0.18
        elif c_local > chord_len - 0.18:
            c_env = max(0.25, (chord_len - c_local) / 0.18)

        # Sıcak pad katmanı (hafif stereo detune)
        pad_l = 0.0
        pad_r = 0.0
        for fi, f in enumerate(freqs):
            amp = 0.20 if fi == 0 else (0.14 if fi == 1 else 0.10)
            pad_l += amp * math.sin(two_pi * f * t)
            pad_r += amp * math.sin(two_pi * (f * 1.003) * t + 0.35)

        # Yumuşak ritmik kalp atışı / haber nabzı (derin bas)
        beat_phase = (t * pulse_hz) % 1.0
        pulse_env = math.exp(-beat_phase * 7.5)
        sub_f = freqs[0] * 0.5
        pulse = 0.22 * pulse_env * math.sin(two_pi * sub_f * t)

        # Her akor başında kristal haber tınısı (hafif üst harmonik çan)
        chime_env = math.exp(-c_local * 3.8)
        chime_f = freqs[-1] * 2.0
        chime = 0.09 * chime_env * math.sin(two_pi * chime_f * t)

        # Genel giriş/çıkış yumuşatma
        master = 0.72 * c_env
        if t < 0.7:
            master *= (t / 0.7)
        elif t > duration_sec - 1.2:
            master *= max(0.0, (duration_sec - t) / 1.2)

        val_l = max(-0.95, min(0.95, (pad_l + pulse + chime) * master))
        val_r = max(-0.95, min(0.95, (pad_r + pulse + chime * 0.85) * master))
        frames += struct.pack("<hh", int(val_l * 32767), int(val_r * 32767))

    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))
    return out_path


def resolve_audio_track(is_news: bool = False) -> Path:
    """
    Kullanıcı graphics/assets/audio/ içine özel telifsiz .mp3 eklediyse öncelik verir;
    yoksa dahili telifsiz haber/prestij WAV fon müziğini otomatik üretip döner.
    """
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    custom_mp3s = sorted(AUDIO_DIR.glob("*.mp3"))
    if custom_mp3s:
        return custom_mp3s[0]

    fname = "breaking_pulse_bed.wav" if is_news else "prestige_news_bed.wav"
    target = AUDIO_DIR / fname
    if not target.exists() or target.stat().st_size < 10000:
        _synthesize_broadcast_bed(target, duration_sec=16.0, mode="breaking" if is_news else "prestige")
    return target


def _prepare_reels_9x16_canvas(cover_path: Path, out_jpg: Path) -> Path:
    """
    1080×1350 V1 Master kapağını 1080×1920 (9:16) Instagram Reels güvenli alanına
    sinematik bulanık koyu arka planla kusursuz biçimde yerleştirir.
    """
    src = Image.open(cover_path).convert("RGB")

    # 1. Arka plan: aynı görselin koyulaştırılmış, sinematik bulanık 1080×1920 hali
    bg = src.resize((1080, 1920), Image.Resampling.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=36))
    bg = ImageEnhance.Brightness(bg).enhance(0.28)
    bg = ImageEnhance.Contrast(bg).enhance(1.12)

    # 2. Ön plan: 1080×1350 kapağı hafif güvenli payla (1020×1275) ortala (Reels üst/alt UI çakışması sıfır)
    fg_w, fg_h = 1020, 1275
    fg = src.resize((fg_w, fg_h), Image.Resampling.LANCZOS)
    x0 = (1080 - fg_w) // 2
    y0 = 260  # Instagram Reels üst çentik & alt açıklama/ikonlar için ideal altın oran güvenli alan

    # İnce altın dış çerçeve gölgesi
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
) -> Path:
    """
    Verilen 1080×1350 V1 Master görselinden 10–15 saniyelik telifsiz sesli,
    yumuşak yakınlaşmalı (Ken Burns) 1080×1920 Instagram Reels MP4 üretir.
    """
    ffmpeg_bin = _find_ffmpeg()
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg bulunamadı! Reels üretimi için ffmpeg kurulu olmalıdır.")

    dur = max(10, min(15, int(duration_sec or 12)))
    audio_path = resolve_audio_track(is_news=is_news)
    output_mp4_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="kpr_reels_") as td:
        base_frame = _prepare_reels_9x16_canvas(cover_image_path, Path(td) / "reels_frame.jpg")
        fps = 30
        total_frames = dur * fps
        fade_out_start = max(1.0, dur - 1.4)

        # Yumuşak Ken Burns zoom (1.00 -> 1.06) + altta ince ilerleyen altın süre çizgisi
        vf = (
            f"scale=2160:3840,"
            f"zoompan=z='1+0.06*(on/{total_frames})':d={total_frames}:"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps={fps},"
            f"drawbox=x=0:y=1912:w='1080*(t/{dur})':h=8:color=0xF5B82E@0.92:t=fill,"
            f"fade=t=in:st=0:d=0.45,format=yuv420p"
        )
        af = f"afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out_start:.2f}:d=1.4"

        cmd = [
            ffmpeg_bin,
            "-y",
            "-loop", "1",
            "-i", str(base_frame),
            "-i", str(audio_path),
            "-t", str(dur),
            "-vf", vf,
            "-af", af,
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "22",
            "-profile:v", "main",
            "-level", "4.0",
            "-pix_fmt", "yuv420p",
            "-r", str(fps),
            "-c:a", "aac",
            "-b:a", "128k",
            "-ar", "44100",
            "-ac", "2",
            "-shortest",
            "-movflags", "+faststart",
            str(output_mp4_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if proc.returncode != 0 or not output_mp4_path.exists():
            raise RuntimeError(f"ffmpeg Reels render hatası: {(proc.stderr or proc.stdout)[-300:]}")

    return output_mp4_path
