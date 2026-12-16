"""
Kamu Personel Rehberi — Opsiyonel Yerel NVIDIA NIM & Doğal Türkçe TTS Köprüsü
================================================================================
1. http://127.0.0.1:8787/v1/chat/completions -> NVIDIA NIM AI Sohbet Köprüsü
2. http://127.0.0.1:8787/api/tts             -> Doğal Türkçe Neural TTS (edge-tts / Piper) + WordBoundary
3. http://127.0.0.1:8787/api/tts/health      -> Aktif TTS ses profilleri ve sağlık durumu
"""

import base64
import http.server
import json
import os
import sys
import tempfile
from pathlib import Path
import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


def load_nvidia_key() -> str:
    env_path = ROOT_DIR / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            if line.startswith("NVIDIA_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return os.getenv("NVIDIA_API_KEY", "").strip()


class BridgeHandler(http.server.BaseHTTPRequestHandler):
    def _cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def _send_json(self, code: int, payload: dict):
        self.send_response(code)
        self._cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(json.dumps(payload, ensure_ascii=False).encode("utf-8"))

    def log_message(self, format, *args):
        return

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors_headers()
        self.end_headers()

    def do_GET(self):
        path_only = (self.path or "").split("?", 1)[0]
        if path_only in ("/api/tts/health", "/health"):
            try:
                from graphics.html_studio.reels_studio import ALLOWED_VOICES, DEFAULT_VOICE
                self._send_json(200, {
                    "ok": True,
                    "default_voice": DEFAULT_VOICE,
                    "voices": [
                        {"id": k, "label": v.get("label", k), "rate": v.get("rate"), "pitch": v.get("pitch")}
                        for k, v in ALLOWED_VOICES.items()
                    ],
                })
            except Exception as e:
                self._send_json(500, {"ok": False, "error": str(e)})
            return
        self._send_json(404, {"error": "Bilinmeyen GET uç noktası"})

    def do_POST(self):
        path_only = (self.path or "").split("?", 1)[0]
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"

        if path_only == "/api/tts":
            try:
                body = json.loads(raw.decode("utf-8") or "{}")
                text = str(body.get("text") or "").strip()
                if not text:
                    self._send_json(400, {"error": "text alanı boş olamaz"})
                    return
                from graphics.html_studio.reels_studio import (
                    DEFAULT_VOICE,
                    _probe_audio_duration,
                    naturalize_turkish_for_tts,
                    synthesize_turkish_voiceover_with_timings,
                )
                voice = str(body.get("voice") or DEFAULT_VOICE).strip()
                norm_text = naturalize_turkish_for_tts(text) if body.get("normalize", True) else text
                with tempfile.TemporaryDirectory(prefix="kpr_tts_") as td:
                    out_mp3 = Path(td) / "tts.mp3"
                    mp3_path, timings = synthesize_turkish_voiceover_with_timings(
                        text_script=norm_text,
                        out_mp3_path=out_mp3,
                        voice=voice,
                    )
                    if not mp3_path or not mp3_path.is_file():
                        self._send_json(503, {"error": "Neural TTS ses üretemedi (edge-tts/piper erişilemedi)"})
                        return
                    audio_bytes = mp3_path.read_bytes()
                    dur_sec = _probe_audio_duration(mp3_path)
                print(f"[TTS OK] voice={voice} | bytes={len(audio_bytes)} | words={len(timings)} | dur={dur_sec:.2f}s")
                if body.get("format") == "mp3":
                    self.send_response(200)
                    self._cors_headers()
                    self.send_header("Content-Type", "audio/mpeg")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(len(audio_bytes)))
                    self.end_headers()
                    self.wfile.write(audio_bytes)
                    return
                self._send_json(200, {
                    "ok": True,
                    "voice": voice,
                    "normalized_text": norm_text,
                    "duration_sec": round(dur_sec, 3),
                    "word_timings": timings,
                    "mime": "audio/mpeg",
                    "audio_base64": base64.b64encode(audio_bytes).decode("ascii"),
                })
            except Exception as e:
                self._send_json(500, {"error": str(e)})
            return

        key = load_nvidia_key()
        if not key:
            self._send_json(400, {"error": ".env içinde NVIDIA_API_KEY bulunamadı"})
            return

        try:
            body = json.loads(raw.decode("utf-8"))
            if not body.get("model") or body["model"] == "default":
                body["model"] = "nvidia/nemotron-3-ultra-550b-a55b"
            body["chat_template_kwargs"] = {"enable_thinking": False}
            r = requests.post(
                "https://integrate.api.nvidia.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json=body,
                timeout=45,
            )
            self.send_response(r.status_code)
            self._cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(r.content)
        except Exception as e:
            self._send_json(500, {"error": str(e)})


if __name__ == "__main__":
    print("🚀 NVIDIA NIM + Doğal Türkçe TTS Yerel Köprüsü çalışıyor:")
    print("   • AI Sohbet : http://127.0.0.1:8787/v1/chat/completions")
    print("   • Neural TTS: http://127.0.0.1:8787/api/tts")
    http.server.ThreadingHTTPServer(("127.0.0.1", 8787), BridgeHandler).serve_forever()
