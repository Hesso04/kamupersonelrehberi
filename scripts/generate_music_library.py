"""
Kamu Personel Rehberi — %100 Telifsiz Yayın Kalitesinde Reels Müzik Kütüphanesi Üreticisi
=========================================================================================
6 farklı atmosferde (haber bülteni, son dakika, modern editoryal, sinematik, resmi kurum,
sade konuşma fonu) sıcak harmonikli, düşük geçiren filtreli ve stereo yankılı MP3 fon
müzikleri üretir; website/assets/audio/library/ + docs/assets/audio/library/ ve
music_library_manifest.json dosyalarını senkronize eder.
"""

import json
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from scipy import signal

ROOT_DIR = Path(__file__).resolve().parent.parent
WEB_LIB_DIR = ROOT_DIR / "website" / "assets" / "audio" / "library"
DOCS_LIB_DIR = ROOT_DIR / "docs" / "assets" / "audio" / "library"
WEB_MANIFEST = ROOT_DIR / "website" / "data" / "music_library_manifest.json"
DOCS_MANIFEST = ROOT_DIR / "docs" / "data" / "music_library_manifest.json"

SR = 44100


def _find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def _lowpass(audio: np.ndarray, cutoff_hz: float, order: int = 3) -> np.ndarray:
    sos = signal.butter(order, cutoff_hz / (SR / 2.0), btype="low", output="sos")
    return signal.sosfilt(sos, audio)


def _highpass(audio: np.ndarray, cutoff_hz: float, order: int = 2) -> np.ndarray:
    sos = signal.butter(order, cutoff_hz / (SR / 2.0), btype="high", output="sos")
    return signal.sosfilt(sos, audio)


def _add_warm_reverb(left: np.ndarray, right: np.ndarray, wet: float = 0.24) -> Tuple[np.ndarray, np.ndarray]:
    out_l = left.copy()
    out_r = right.copy()
    taps = [(0.047, 0.38), (0.089, 0.28), (0.143, 0.20), (0.211, 0.13)]
    for idx, (sec, gain) in enumerate(taps):
        shift = int(sec * SR)
        if shift >= len(left):
            continue
        if idx % 2 == 0:
            out_l[shift:] += right[:-shift] * (gain * wet)
            out_r[shift:] += left[:-shift] * (gain * wet * 0.92)
        else:
            out_l[shift:] += left[:-shift] * (gain * wet * 0.9)
            out_r[shift:] += right[:-shift] * (gain * wet)
    return out_l, out_r


def _synth_track(
    chords: List[Tuple[float, ...]],
    bpm: float,
    duration_sec: float = 18.0,
    style: str = "prestige",
    seed: int = 42,
) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    n = int(SR * duration_sec)
    t = np.arange(n, dtype=np.float64) / SR
    two_pi = 2.0 * np.pi

    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    chord_len = duration_sec / len(chords)
    beat_sec = 60.0 / bpm

    # 1. Warm harmonic pad + Rhodes-style electric piano overtones per chord
    for ci, freqs in enumerate(chords):
        i0 = int(ci * chord_len * SR)
        i1 = min(n, int((ci + 1) * chord_len * SR))
        tc = t[i0:i1] - (ci * chord_len)
        seg_len = i1 - i0
        if seg_len <= 0:
            continue

        # Smooth chord envelope
        fade_in = np.minimum(1.0, tc / 0.22)
        fade_out = np.minimum(1.0, np.maximum(0.0, (chord_len - tc) / 0.28))
        c_env = fade_in * (0.35 + 0.65 * fade_out)

        pad_l = np.zeros(seg_len, dtype=np.float64)
        pad_r = np.zeros(seg_len, dtype=np.float64)

        for fi, f in enumerate(freqs):
            w_amp = 0.22 if fi == 0 else (0.15 if fi == 1 else 0.10)
            # Fundamental + soft 2nd & 3rd warm harmonics
            lfo = 1.0 + 0.0022 * np.sin(two_pi * (0.35 + 0.1 * fi) * tc)
            tone_l = (
                np.sin(two_pi * f * tc * lfo)
                + 0.28 * np.sin(two_pi * (f * 2.0) * tc + 0.2)
                + 0.08 * np.sin(two_pi * (f * 3.0) * tc + 0.6)
            )
            tone_r = (
                np.sin(two_pi * (f * 1.0028) * tc + 0.4)
                + 0.25 * np.sin(two_pi * (f * 2.002) * tc + 0.9)
                + 0.07 * np.sin(two_pi * (f * 3.001) * tc + 1.1)
            )
            pad_l += w_amp * tone_l
            pad_r += w_amp * tone_r

            # Gentle Rhodes / marimba arpeggio pluck on chord onset & half-bar
            if style in ("editorial", "prestige", "trust", "breaking"):
                delay_s = fi * (beat_sec * (0.5 if style == "breaking" else 0.75))
                if delay_s < chord_len - 0.2:
                    tp = tc - delay_s
                    mask = tp >= 0
                    pluck_env = np.zeros_like(tc)
                    pluck_env[mask] = np.exp(-tp[mask] * (3.6 if style == "breaking" else 2.5)) * np.minimum(1.0, tp[mask] / 0.012)
                    p_freq = f * (2.0 if fi >= 1 else 1.0)
                    pluck = 0.11 * pluck_env * (
                        np.sin(two_pi * p_freq * np.maximum(0.0, tp))
                        + 0.35 * np.sin(two_pi * p_freq * 2.0 * np.maximum(0.0, tp)) * np.exp(-np.maximum(0.0, tp) * 8.0)
                    )
                    pan = 0.35 + 0.3 * ((fi % 2) == 0)
                    pad_l += pluck * pan
                    pad_r += pluck * (1.0 - pan)

        # Deep warm bass root
        bass_f = freqs[0] * 0.5
        bass_lfo = 0.85 + 0.15 * np.sin(two_pi * (1.0 / beat_sec) * tc)
        bass = 0.22 * bass_lfo * np.sin(two_pi * bass_f * tc)

        left[i0:i1] += (pad_l + bass) * c_env
        right[i0:i1] += (pad_r + bass) * c_env

    # 2. Rhythmic broadcast pulse / soft percussive bed
    num_beats = int(duration_sec / beat_sec)
    for b in range(num_beats):
        bt = b * beat_sec
        bi0 = int(bt * SR)
        if bi0 >= n:
            break
        # Soft sub-kick pulse on strong beats (skipped for focus_ambient)
        if style != "ambient" and (b % 2 == 0 or style == "breaking"):
            k_len = min(int(0.24 * SR), n - bi0)
            kt = np.arange(k_len, dtype=np.float64) / SR
            pitch_drop = 62.0 + 48.0 * np.exp(-kt * 28.0)
            phase = two_pi * np.cumsum(pitch_drop) / SR
            k_env = np.exp(-kt * (11.0 if style == "breaking" else 8.5))
            kick_gain = 0.20 if style == "breaking" else (0.14 if style in ("prestige", "editorial") else 0.10)
            kick = kick_gain * k_env * np.sin(phase)
            left[bi0:bi0 + k_len] += kick
            right[bi0:bi0 + k_len] += kick

        # Subtle airy tick / shaker on off-beats for news momentum
        if style in ("breaking", "editorial", "prestige"):
            off_bi0 = int((bt + beat_sec * 0.5) * SR)
            if off_bi0 < n:
                h_len = min(int(0.065 * SR), n - off_bi0)
                ht = np.arange(h_len, dtype=np.float64) / SR
                noise = rng.standard_normal(h_len)
                noise = _highpass(_lowpass(noise, 7200.0, order=2), 2600.0, order=2)
                h_env = np.exp(-ht * 45.0)
                h_gain = 0.045 if style == "breaking" else 0.025
                left[off_bi0:off_bi0 + h_len] += noise * h_env * h_gain * 0.9
                right[off_bi0:off_bi0 + h_len] += noise * h_env * h_gain * 1.1

    # 3. Tone-shaping EQ (warm cinematic rolloff so it never clashes with human voice!)
    lp_cut = 3200.0 if style in ("ambient", "cinematic") else (4200.0 if style in ("trust", "prestige") else 5000.0)
    left = _highpass(_lowpass(left, lp_cut, order=3), 42.0, order=2)
    right = _highpass(_lowpass(right, lp_cut, order=3), 42.0, order=2)

    # 4. Warm stereo reverb
    wet = 0.34 if style in ("cinematic", "ambient") else 0.24
    left, right = _add_warm_reverb(left, right, wet=wet)

    # 5. Master fade-in/out & gentle soft limiter
    master_env = np.ones(n, dtype=np.float64)
    fi_n = int(0.6 * SR)
    fo_n = int(1.2 * SR)
    master_env[:fi_n] = np.linspace(0.0, 1.0, fi_n)
    master_env[-fo_n:] = np.linspace(1.0, 0.0, fo_n)
    left *= master_env
    right *= master_env

    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
    norm_gain = 0.82 / peak
    left = np.tanh(left * norm_gain * 1.05) * 0.88
    right = np.tanh(right * norm_gain * 1.05) * 0.88
    return left, right


def _export_mp3(left: np.ndarray, right: np.ndarray, out_mp3: Path, ffmpeg_bin: str) -> None:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    interleaved = np.empty((left.size + right.size,), dtype=np.int16)
    interleaved[0::2] = np.clip(left * 32767.0, -32767, 32767).astype(np.int16)
    interleaved[1::2] = np.clip(right * 32767.0, -32767, 32767).astype(np.int16)

    with tempfile.TemporaryDirectory(prefix="kpr_music_") as td:
        tmp_wav = Path(td) / "track.wav"
        with wave.open(str(tmp_wav), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(interleaved.tobytes())

        proc = subprocess.run(
            [
                ffmpeg_bin, "-y", "-i", str(tmp_wav),
                "-c:a", "libmp3lame", "-b:a", "128k", "-ar", "44100", "-ac", "2",
                str(out_mp3),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if proc.returncode != 0 or not out_mp3.exists():
            raise RuntimeError(f"MP3 kodlama hatası ({out_mp3.name}): {proc.stderr[-250:]}")


TRACK_SPECS = [
    {
        "id": "prestige_news",
        "title": "Prestij Haber Bülteni",
        "artist": "KPR Stüdyo",
        "license_type": "royalty_free",
        "license_label": "Telifsiz",
        "mood": "Kurumsal & Resmi İlan",
        "bpm": 92,
        "duration_sec": 18,
        "default_for": "job",
        "style": "prestige",
        "seed": 101,
        "chords": [
            (130.81, 196.00, 246.94, 293.66),  # Cmaj9
            (110.00, 164.81, 220.00, 261.63),  # Am7
            (87.31, 174.61, 220.00, 261.63),   # Fmaj7
            (98.00, 196.00, 246.94, 293.66),   # G6
        ],
    },
    {
        "id": "breaking_pulse",
        "title": "Son Dakika Nabız",
        "artist": "KPR Stüdyo",
        "license_type": "royalty_free",
        "license_label": "Telifsiz",
        "mood": "Son Dakika & Gündem",
        "bpm": 118,
        "duration_sec": 18,
        "default_for": "news",
        "style": "breaking",
        "seed": 202,
        "chords": [
            (146.83, 220.00, 261.63, 329.63),  # Dm9
            (116.54, 174.61, 220.00, 293.66),  # Bbmaj7
            (130.81, 196.00, 261.63, 329.63),  # Cadd9
            (146.83, 220.00, 293.66, 349.23),  # Dm
        ],
    },
    {
        "id": "modern_editorial",
        "title": "Modern Editoryal",
        "artist": "KPR Stüdyo",
        "license_type": "royalty_free",
        "license_label": "Telifsiz",
        "mood": "Minimal Elektrik Piyano",
        "bpm": 100,
        "duration_sec": 18,
        "default_for": "any",
        "style": "editorial",
        "seed": 303,
        "chords": [
            (164.81, 246.94, 293.66, 369.99),  # Em9
            (130.81, 196.00, 246.94, 329.63),  # Cmaj7
            (146.83, 220.00, 293.66, 369.99),  # D6
            (123.47, 185.00, 246.94, 293.66),  # Bm7
        ],
    },
    {
        "id": "cinematic_horizon",
        "title": "Sinematik Ufuk",
        "artist": "KPR Stüdyo",
        "license_type": "royalty_free",
        "license_label": "Telifsiz",
        "mood": "Derin Atmosferik Yükseliş",
        "bpm": 84,
        "duration_sec": 18,
        "default_for": "any",
        "style": "cinematic",
        "seed": 404,
        "chords": [
            (110.00, 164.81, 220.00, 261.63),  # Am
            (130.81, 196.00, 261.63, 329.63),  # C
            (98.00, 146.83, 196.00, 246.94),   # G
            (146.83, 220.00, 261.63, 329.63),  # Dm7
        ],
    },
    {
        "id": "civic_trust",
        "title": "Resmi Kurum & Güven",
        "artist": "KPR Stüdyo",
        "license_type": "royalty_free",
        "license_label": "Telifsiz",
        "mood": "Ciddi Belgesel & Kurum",
        "bpm": 88,
        "duration_sec": 18,
        "default_for": "any",
        "style": "trust",
        "seed": 505,
        "chords": [
            (146.83, 220.00, 293.66, 369.99),  # Dmaj7
            (123.47, 185.00, 246.94, 293.66),  # Bm7
            (98.00, 146.83, 196.00, 246.94),   # Gmaj7
            (110.00, 164.81, 220.00, 277.18),  # A6
        ],
    },
    {
        "id": "focus_ambient",
        "title": "Sade Konuşma Fonu",
        "artist": "KPR Stüdyo",
        "license_type": "royalty_free",
        "license_label": "Telifsiz",
        "mood": "Ultra-Yumuşak Spiker Fonu",
        "bpm": 78,
        "duration_sec": 18,
        "default_for": "any",
        "style": "ambient",
        "seed": 606,
        "chords": [
            (130.81, 196.00, 246.94, 329.63),  # Cmaj7
            (110.00, 164.81, 196.00, 246.94),  # Am9
            (87.31, 130.81, 174.61, 220.00),   # Fmaj7
            (98.00, 146.83, 196.00, 246.94),   # G6
        ],
    },
]


def main() -> None:
    ffmpeg_bin = _find_ffmpeg()
    WEB_LIB_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_LIB_DIR.mkdir(parents=True, exist_ok=True)

    manifest_tracks: List[Dict[str, object]] = []
    for spec in TRACK_SPECS:
        tid = spec["id"]
        left, right = _synth_track(
            chords=spec["chords"],
            bpm=float(spec["bpm"]),
            duration_sec=float(spec["duration_sec"]),
            style=str(spec["style"]),
            seed=int(spec["seed"]),
        )
        out_web = WEB_LIB_DIR / f"{tid}.mp3"
        _export_mp3(left, right, out_web, ffmpeg_bin)
        shutil.copy2(out_web, DOCS_LIB_DIR / f"{tid}.mp3")
        kb = round(out_web.stat().st_size / 1024, 1)
        print(f"🎵 Üretildi: {out_web.name} ({kb} KB)")

        manifest_tracks.append({
            "id": tid,
            "title": spec["title"],
            "artist": spec["artist"],
            "license_type": spec["license_type"],
            "license_label": spec["license_label"],
            "mood": spec["mood"],
            "bpm": spec["bpm"],
            "duration_sec": spec["duration_sec"],
            "default_for": spec["default_for"],
            "url": f"/assets/audio/library/{tid}.mp3",
            "builtin": True,
        })

    manifest = {
        "version": "1.0",
        "generated_by": "generate_music_library.py",
        "default_music_volume": 0.16,
        "tracks": manifest_tracks,
    }
    raw_json = json.dumps(manifest, ensure_ascii=False, indent=2)
    WEB_MANIFEST.write_text(raw_json, encoding="utf-8")
    DOCS_MANIFEST.write_text(raw_json, encoding="utf-8")
    print(f"✅ Müzik kütüphanesi manifesti yazıldı ({len(manifest_tracks)} telifsiz parça).")


if __name__ == "__main__":
    main()
