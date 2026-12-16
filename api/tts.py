"""
Kamu Personel Rehberi — 7/24 Bulut Doğal Türkçe Neural TTS API (Vercel Python Serverless)
==========================================================================================
Endpointler:
  GET  /api/tts        -> Servis durumu & mevcut ses profilleri (JSON)
  GET  /api/tts/health -> Servis durumu & mevcut ses profilleri (JSON)
  POST /api/tts        -> { "text": "...", "voice": "tr-TR-EmelNeural", "format": "json|mp3" }
"""

from __future__ import annotations

import asyncio
import base64
import inspect
import json
import re
import ssl
from http.server import BaseHTTPRequestHandler
from typing import Any, Dict, List, Tuple

DEFAULT_VOICE = "tr-TR-EmelNeural"
ALLOWED_VOICES: Dict[str, Dict[str, str]] = {
    "tr-TR-EmelNeural": {"label": "Emel — Doğal Haber Spikeri (Kadın)", "rate": "+0%", "pitch": "-1Hz"},
    "tr-TR-AhmetNeural": {"label": "Ahmet — Tok Haber Spikeri (Erkek)", "rate": "+0%", "pitch": "-2Hz"},
    "en-US-AvaMultilingualNeural": {"label": "Ava HD — Doğal Türkçe Podcast (Kadın)", "rate": "+0%", "pitch": "+0Hz"},
    "en-US-AndrewMultilingualNeural": {"label": "Andrew HD — Doğal Türkçe Podcast (Erkek)", "rate": "+0%", "pitch": "-1Hz"},
}


def _synthesize_sync(text: str, voice_id: str, delay_offset: float = 0.45) -> Tuple[bytes, List[Dict[str, Any]], str]:
    import edge_tts

    primary = voice_id if voice_id in ALLOWED_VOICES else DEFAULT_VOICE
    backup = "tr-TR-EmelNeural" if primary != "tr-TR-EmelNeural" else "tr-TR-AhmetNeural"

    async def _run_once(v_id: str) -> Tuple[bytes, List[Dict[str, Any]]]:
        cfg = ALLOWED_VOICES.get(v_id, ALLOWED_VOICES[DEFAULT_VOICE])
        kwargs: Dict[str, Any] = {
            "voice": v_id,
            "rate": cfg.get("rate", "+0%"),
            "pitch": cfg.get("pitch", "+0Hz"),
        }
        try:
            params = inspect.signature(edge_tts.Communicate.__init__).parameters
        except Exception:
            params = {}

        if "boundary" in params:
            kwargs["boundary"] = "WordBoundary"

        connector = None
        if "connector" in params:
            try:
                import aiohttp
                connector = aiohttp.TCPConnector(ssl=ssl.create_default_context())
                kwargs["connector"] = connector
            except Exception:
                connector = None

        audio = bytearray()
        timings: List[Dict[str, Any]] = []
        try:
            comm = edge_tts.Communicate(text, **kwargs)
            async for chunk in comm.stream():
                ctype = chunk.get("type")
                if ctype == "audio":
                    audio.extend(chunk.get("data") or b"")
                elif ctype == "WordBoundary":
                    w_txt = str(chunk.get("text") or "").strip()
                    if w_txt:
                        st = (float(chunk.get("offset") or 0) / 10_000_000.0) + delay_offset
                        du = max(0.08, float(chunk.get("duration") or 0) / 10_000_000.0)
                        timings.append({"text": w_txt, "start": round(st, 3), "end": round(st + du, 3)})
        finally:
            if connector is not None:
                try:
                    await connector.close()
                except Exception:
                    pass
        return bytes(audio), timings

    last_err = ""
    for v_try in (primary, backup):
        try:
            audio_bytes, timings = asyncio.run(_run_once(v_try))
            if len(audio_bytes) > 1200:
                return audio_bytes, timings, v_try
        except Exception as exc:
            last_err = str(exc)
    raise RuntimeError(f"Neural TTS sentezleme hatası: {last_err[:180]}")


class handler(BaseHTTPRequestHandler):
    def _cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Cache-Control", "no-store")

    def _send_json(self, code: int, payload: Dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        return

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._cors_headers()
        self.end_headers()

    def do_GET(self) -> None:
        self._send_json(200, {
            "ok": True,
            "engine": "vercel-edge-tts",
            "default_voice": DEFAULT_VOICE,
            "voices": [
                {"id": k, "label": v.get("label", k), "rate": v.get("rate"), "pitch": v.get("pitch")}
                for k, v in ALLOWED_VOICES.items()
            ],
        })

    def do_POST(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0") or 0)
            raw = self.rfile.read(min(length, 32_768)) if length > 0 else b"{}"
            body = json.loads(raw.decode("utf-8") or "{}")
            text = re.sub(r"\s+", " ", str(body.get("text") or "")).strip()[:320]
            if not text:
                self._send_json(400, {"ok": False, "error": "text alanı boş olamaz"})
                return

            req_voice = str(body.get("voice") or DEFAULT_VOICE).strip()
            fmt = str(body.get("format") or "json").strip().lower()

            audio_bytes, timings, used_voice = _synthesize_sync(text, req_voice, delay_offset=0.45)

            # Edge-TTS 48kbps mono MP3 (~6000 byte/s); varsa WordBoundary sonuyla hizala
            est_dur = len(audio_bytes) / 6000.0
            if timings:
                est_dur = max(est_dur, float(timings[-1]["end"]) - 0.35)

            if fmt == "mp3":
                self.send_response(200)
                self._cors_headers()
                self.send_header("Content-Type", "audio/mpeg")
                self.send_header("Content-Length", str(len(audio_bytes)))
                self.end_headers()
                self.wfile.write(audio_bytes)
                return

            self._send_json(200, {
                "ok": True,
                "engine": "vercel-edge-tts",
                "voice": used_voice,
                "duration_sec": round(est_dur, 3),
                "word_timings": timings,
                "mime": "audio/mpeg",
                "audio_base64": base64.b64encode(audio_bytes).decode("ascii"),
            })
        except Exception as exc:
            self._send_json(500, {"ok": False, "error": str(exc)[:240]})
