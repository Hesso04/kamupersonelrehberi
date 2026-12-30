"""
Reels Motion-Graphics Engine v2.0 — Birim ve Gerçek Uçtan Uca (Playwright + FFmpeg) Testleri.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from unittest import mock  # noqa: E402
from graphics.html_studio.reels_motion_engine import (  # noqa: E402
    REELS_STYLES,
    build_proportional_word_timings,
    build_reels_motion_html,
    render_motion_reels_mp4,
    resolve_reels_style,
)
from graphics.html_studio.reels_studio import (  # noqa: E2E
    ALLOWED_VOICES,
    DEFAULT_VOICE,
    _find_ffmpeg,
    _find_ffprobe,
    build_reels_voiceover_script,
    naturalize_turkish_for_tts,
    resolve_audio_track,
)


SAMPLE_PAYLOAD = {
    "template_type": "ilan_vitrini",
    "institution_title": "SAĞLIK BAKANLIĞI",
    "subtitle": "Sözleşmeli Sağlık Personeli Alımı",
    "top_badge": "RESMİ İLAN",
    "eyebrow": "KAMU PERSONEL REHBERİ",
    "date_text": "17 Aralık 2026",
    "deadline_text": "31 Aralık 2026",
    "kpss_text": "KPSS P3 / P93 / P94",
    "education_text": "Lisans / Ön Lisans / Ortaöğretim",
    "city_text": "81 İl Geneli",
    "cta_site": "kamupersonelrehberiniz.me",
    "cards": [
        {"label": "BAŞVURU TARİHİ", "value": "17 – 31 Aralık 2026", "sub": "e-Devlet / Kariyer Kapısı"},
        {"label": "KPSS & PUAN", "value": "KPSS P3 / P93 / P94", "sub": "Taban puan şartı kılavuzda"},
        {"label": "ÖĞRENİM DÜZEYİ", "value": "Lisans, Ön Lisans, Lise", "sub": "Mezuniyet belgesi şartı"},
        {"label": "BAŞVURU KANALI", "value": "isealimkariyerkapisi.cbiko.gov.tr", "sub": "Çevrim içi başvuru"},
    ],
}


def test_turkish_tts_normalization_and_truncation_guard() -> None:
    assert DEFAULT_VOICE in ALLOWED_VOICES and len(ALLOWED_VOICES) >= 4
    # 1) Tarih aralıkları, kısaltmalar, yüzde, KPSS P-kodları, Roma rakamı ve URL/hashtag temizliği
    raw_sample = (
        "T.C. ANKARA ÜNV. REKTÖRLÜĞÜ (2026/4 Sayılı İlan) 4/B VE 657/4-B ÖĞR. GÖR. "
        "17-31 Aralık %100 KPSS P3/P93/P94 14.12.2026 II. DÖNEM ... #KPSS https://example.com"
    )
    norm = naturalize_turkish_for_tts(raw_sample)
    assert "Ankara Üniversitesi" in norm, norm
    assert "4 B" in norm and "657 sayılı kanun 4 B" in norm, norm
    assert "Öğretim Görevlisi" in norm, norm
    assert "17 ile 31 Aralık arası" in norm, norm
    assert "yüzde 100" in norm, norm
    assert "P 3, P 93 ve P 94" in norm, norm
    assert "14 Aralık 2026" in norm, norm
    assert "İkinci Dönem" in norm, norm
    assert "https://" not in norm and "#KPSS" not in norm and "..." not in norm, norm

    # 2) Kesilmiş kart başlıkları yerine raw_title/raw_subtitle kullanımı + viral kanca & takip kapanışı
    script = build_reels_voiceover_script(
        title="İSTANBUL MEDENİYET ÜNİVERSİTESİ REKTÖRLÜĞÜ S...",
        subtitle="1 KİŞİLİK SÖZLEŞMELİ BÜRO PERS...",
        raw_title="İSTANBUL MEDENİYET ÜNİVERSİTESİ REKTÖRLÜĞÜ",
        raw_subtitle="Sözleşmeli Büro Personeli ve Destek Personeli",
        is_upcoming=False,
        platform="reels",
    )
    assert "..." not in script
    assert "Üniversitesi" in script
    assert "pers..." not in script.lower()
    assert not script.startswith("Dikkat."), f"Eski robotik açılış kalmamalı: {script}"
    assert "takip etmeyi unutma" in script.lower(), f"Reels takip kapanışı eksik: {script}"
    assert "açıklamada" in script.lower(), script

    # 2b) YouTube Shorts kapanışında abone olma çağrısı + hook_variant farklılaşması
    shorts_script = build_reels_voiceover_script(
        raw_title="SAĞLIK BAKANLIĞI",
        raw_subtitle="Sözleşmeli Hemşire Alımı",
        platform="shorts",
    )
    assert "abone olmayı unutma" in shorts_script.lower(), f"Shorts abone kapanışı eksik: {shorts_script}"
    kpss_free_v0 = build_reels_voiceover_script(
        raw_title="ANKARA BÜYÜKŞEHİR BELEDİYESİ",
        raw_subtitle="İşçi Alımı",
        kpss_free=True,
        platform="reels",
        hook_variant=0,
    )
    kpss_free_v1 = build_reels_voiceover_script(
        raw_title="ANKARA BÜYÜKŞEHİR BELEDİYESİ",
        raw_subtitle="İşçi Alımı",
        kpss_free=True,
        platform="reels",
        hook_variant=1,
    )
    assert "kpss" in kpss_free_v0.lower(), kpss_free_v0
    assert kpss_free_v0 != kpss_free_v1, "hook_variant farklı kanca/kapanış üretmeli"

    # 3) Uzun haber başlığında kelime/bağlaç ortasından kesilmemeli + takip kapanışı
    news_script = build_reels_voiceover_script(
        title="SAĞLIK BAKANLIĞI TARAFINDAN 2026 YILI SÖZLEŞMELİ PERSONEL ATAMALARINA İLİŞKİN YENİ KILAVUZ VE",
        is_news=True,
        platform="reels",
    )
    assert "ve. Tüm detaylar" not in news_script and "ve. Gelişmenin" not in news_script, news_script
    assert "takip etmeyi unutma" in news_script.lower(), news_script
    print("[PASS] 8 adımlı Türkçe TTS normalizasyonu + viral kanca/takip kapanışı + kesilme önleme doğrulandı")


def test_style_resolution_and_word_timings() -> None:
    assert "cinematic_feed" in REELS_STYLES and len(REELS_STYLES) >= 5
    assert resolve_reels_style("auto", is_news=False) == "cinematic_feed"
    assert resolve_reels_style("auto", is_news=True) == "cinematic_feed"
    assert resolve_reels_style("", is_news=False, template_type="coklu_kadro") == "cinematic_feed"
    assert resolve_reels_style("kinetic_showcase", is_news=False) == "kinetic_showcase"
    assert resolve_reels_style("breaking_news", is_news=True) == "breaking_news"
    assert resolve_reels_style("data_spotlight", is_news=False) == "data_spotlight"
    assert resolve_reels_style("minimal_editorial", is_news=True) == "minimal_editorial"

    from graphics.html_studio import renderer as v1_renderer

    deduped = v1_renderer._extract_meta_items(
        "kurumsal_ilan",
        {"meta_items": ["RESMÎ KILAVUZDA", "RESMİ KILAVUZDA", "MALATYA"]},
    )
    assert len(deduped) == 3
    assert len({x.replace("Î", "İ").lower() for x in deduped}) == 3, f"Tekrarlı meta kaldı: {deduped}"

    deduped_rows = v1_renderer._extract_meta_items(
        "kurumsal_ilan",
        {
            "rows": [
                {"label": "KPSS Şartı", "value": "Resmi Kılavuzda"},
                {"label": "Son Başvuru", "value": "Resmî Kılavuzda"},
                {"label": "Görev Yeri", "value": "Malatya"},
            ]
        },
    )
    assert len(deduped_rows) == 3
    assert len({x.replace("Î", "İ").lower() for x in deduped_rows}) == 3, f"Satır meta tekrarı kaldı: {deduped_rows}"
    assert "MALATYA" in deduped_rows

    timings = build_proportional_word_timings(
        "Dikkat! Sağlık Bakanlığı sözleşmeli personel alımı başvuruları başladı.",
        speech_duration_sec=5.0,
        start_offset=0.45,
    )
    assert len(timings) == 8
    assert timings[0]["start"] == 0.45
    assert timings[-1]["end"] > 5.3
    for i in range(1, len(timings)):
        assert timings[i]["start"] >= timings[i - 1]["start"]
    print("[PASS] resolve_reels_style + meta dedupe + build_proportional_word_timings")


def test_html_generation_all_four_styles() -> None:
    timings = build_proportional_word_timings(
        "Dikkat! Sağlık Bakanlığı sözleşmeli personel alımı başvuruları başladı.",
        speech_duration_sec=4.0,
    )
    for style_key in REELS_STYLES:
        html_doc = build_reels_motion_html(
            SAMPLE_PAYLOAD,
            duration_sec=10.0,
            is_news=(style_key == "breaking_news"),
            reels_style=style_key,
            word_timings=timings,
            show_subtitles=True,
        )
        assert "window.__setReelsTime" in html_doc, f"{style_key}: missing __setReelsTime"
        assert "1080px" in html_doc and "1920px" in html_doc, f"{style_key}: missing 1080x1920 viewport"
        assert "@font-face" in html_doc, f"{style_key}: missing embedded font"
        assert 'id="subtitle-pill"' in html_doc, f"{style_key}: missing subtitle pill"
        assert 'id="svg-frame-rect"' in html_doc, f"{style_key}: missing SVG frame rect"
        assert not re.search(r'<script[^>]+src=["\']https?://', html_doc, flags=re.IGNORECASE), (
            f"{style_key}: unexpected external CDN script!"
        )
        assert not re.search(r'<link[^>]+href=["\']https?://', html_doc, flags=re.IGNORECASE), (
            f"{style_key}: unexpected external CDN stylesheet!"
        )

    reels_html = build_reels_motion_html(
        SAMPLE_PAYLOAD,
        duration_sec=14.0,
        is_news=False,
        reels_style="cinematic_feed",
        word_timings=timings,
        show_subtitles=True,
        platform_profile="reels",
    )
    assert 'height="1804"' in reels_html and 'id="follow-pill"' in reels_html
    assert "YENİ ALIMLAR İÇİN TAKİP ET" in reels_html
    shorts_html = build_reels_motion_html(
        SAMPLE_PAYLOAD,
        duration_sec=12.0,
        is_news=False,
        reels_style="cinematic_feed",
        word_timings=timings,
        show_subtitles=True,
        platform_profile="shorts",
    )
    assert 'height="1360"' in shorts_html and "ABONE OL" in shorts_html
    print(f"[PASS] build_reels_motion_html ({len(REELS_STYLES)} stil + reels/shorts profilleri doğrulandı, harici CDN sıfır)")


def test_playwright_no_js_errors_and_e2e_mp4_render() -> None:
    ffmpeg_bin = _find_ffmpeg()
    assert ffmpeg_bin, "ffmpeg bulunamadı — E2E Reels testi çalıştırılamıyor!"
    ffprobe_bin = _find_ffprobe()

    from playwright.sync_api import sync_playwright

    timings = build_proportional_word_timings(
        "Dikkat! Sağlık Bakanlığı sözleşmeli personel alımı başvuruları başladı.",
        speech_duration_sec=3.0,
    )

    # 1. Tüm 4 stilin Chromium içinde sıfır JS hatasıyla çalıştığını doğrula
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for style_key in REELS_STYLES:
            page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            page_errors = []
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            html_doc = build_reels_motion_html(
                SAMPLE_PAYLOAD,
                duration_sec=6.0,
                is_news=(style_key == "breaking_news"),
                reels_style=style_key,
                word_timings=timings,
                show_subtitles=True,
            )
            page.set_content(html_doc, wait_until="load")
            for t in (0.0, 1.2, 3.0, 5.2):
                page.evaluate("window.__setReelsTime", t)
            assert not page_errors, f"{style_key} JS pageerror: {page_errors}"
            page.close()
        browser.close()
    print("[PASS] Chromium runtime check (4 stil x 4 zaman noktası, 0 pageerror)")

    # 2. Gerçek 4 saniyelik 1080×1920 MP4 üret ve ffprobe ile doğrula
    with tempfile.TemporaryDirectory(prefix="kpr_reels_e2e_") as td:
        tmp_dir = Path(td)
        audio_path = resolve_audio_track(is_news=False, music_id="auto", temp_dir=tmp_dir)
        assert audio_path.is_file(), f"Ses dosyası bulunamadı: {audio_path}"

        out_mp4 = tmp_dir / "test_motion_reels.mp4"
        # Broadcast Warmth EQ + Sidechain Ducking zincirini test etmek için sentetik 2.5s konuşma MP3 üret
        test_vo_mp3 = tmp_dir / "test_voiceover.mp3"
        vo_gen = subprocess.run(
            [
                ffmpeg_bin, "-y", "-nostats", "-loglevel", "error",
                "-f", "lavfi", "-i", "sine=frequency=210:duration=2.5",
                "-c:a", "libmp3lame", "-b:a", "96k", str(test_vo_mp3),
            ],
            capture_output=True,
            timeout=20,
        )
        assert vo_gen.returncode == 0 and test_vo_mp3.is_file()

        res = render_motion_reels_mp4(
            payload=SAMPLE_PAYLOAD,
            output_mp4_path=out_mp4,
            audio_path=audio_path,
            voice_mp3_path=test_vo_mp3,
            word_timings=timings,
            duration_sec=4,
            is_news=False,
            reels_style="kinetic_showcase",
            show_subtitles=True,
            ffmpeg_bin=ffmpeg_bin,
            fps=30,
        )
        assert out_mp4.is_file(), "Çıktı MP4 oluşturulamadı!"
        size_bytes = out_mp4.stat().st_size
        assert size_bytes > 20_000, f"MP4 boyutu beklenenden küçük: {size_bytes} byte"
        assert res["total_frames"] == 120
        assert res["engine_mode"] == "motion_v2"
        assert res["voiceover_used"] is True, "Broadcast Warmth EQ voiceover miksajı aktif olmalı"

        if ffprobe_bin:
            probe = subprocess.run(
                [
                    ffprobe_bin, "-v", "error", "-print_format", "json",
                    "-show_streams", "-show_format", str(out_mp4),
                ],
                capture_output=True,
                text=True,
                check=True,
                timeout=20,
            )
            info = json.loads(probe.stdout)
            v_streams = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
            a_streams = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
            assert len(v_streams) == 1, f"Video stream bekleniyor: {v_streams}"
            assert len(a_streams) == 1, f"Audio stream bekleniyor: {a_streams}"
            vs = v_streams[0]
            aus = a_streams[0]
            assert vs.get("codec_name") == "h264", f"H.264 bekleniyor, gelen: {vs.get('codec_name')}"
            assert int(vs.get("width", 0)) == 1080 and int(vs.get("height", 0)) == 1920, (
                f"1080x1920 bekleniyor, gelen: {vs.get('width')}x{vs.get('height')}"
            )
            assert vs.get("pix_fmt") == "yuv420p", f"yuv420p bekleniyor, gelen: {vs.get('pix_fmt')}"
            assert aus.get("codec_name") == "aac", f"AAC bekleniyor, gelen: {aus.get('codec_name')}"
            dur_val = float(info.get("format", {}).get("duration", 0))
            assert 3.5 <= dur_val <= 4.5, f"~4s süre bekleniyor, gelen: {dur_val}"
            print(
                f"[PASS] E2E MP4 ffprobe: {vs['width']}x{vs['height']} {vs['codec_name']}/{vs['pix_fmt']} "
                f"+ {aus['codec_name']} | {dur_val:.2f}s | {size_bytes / 1024:.1f} KB"
            )
        else:
            print(f"[PASS] E2E MP4 oluşturuldu (ffprobe yok): {size_bytes / 1024:.1f} KB")


def test_frontend_reels_canvas_renderer() -> None:
    """Frontend website/assets/js/reels_motion_canvas.js modülünü gerçek Chromium Canvas üzerinde doğrular."""
    canvas_js_path = ROOT_DIR / "website" / "assets" / "js" / "reels_motion_canvas.js"
    assert canvas_js_path.is_file(), "reels_motion_canvas.js bulunamadı!"
    canvas_js = canvas_js_path.read_text(encoding="utf-8")

    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920})
        page_errors = []
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.set_content(
            '<!DOCTYPE html><html><body style="margin:0;background:#000">'
            '<canvas id="c" width="1080" height="1920"></canvas></body></html>',
            wait_until="load",
        )
        page.add_script_tag(content=canvas_js)

        result = page.evaluate(
            """(styles) => {
                const api = window.KPRReelsCanvas;
                if (!api || typeof api.drawFrame !== 'function' || typeof api.exportVideo !== 'function') {
                    throw new Error('KPRReelsCanvas API eksik!');
                }
                const canvas = document.getElementById('c');
                const ctx = canvas.getContext('2d');
                const phrases = api.buildWordPhrases(
                    'Dikkat! Sağlık Bakanlığı sözleşmeli personel alımı başvuruları başladı.',
                    6.0
                );
                if (!Array.isArray(phrases) || phrases.length === 0) {
                    throw new Error('buildWordPhrases boş döndü!');
                }
                const baseForm = {
                    template_type: 'ilan_vitrini',
                    kurum_adi: 'SAĞLIK BAKANLIĞI',
                    alt_baslik: 'Sözleşmeli Sağlık Personeli Alımı',
                    ust_rozet: 'RESMİ İLAN',
                    tarih: '17 Aralık 2026',
                    son_basvuru: '31 Aralık 2026',
                    kpss: 'KPSS P3 / P93',
                    egitim: 'Lisans / Ön Lisans',
                    sehir: '81 İl Geneli',
                    cards: [
                        { label: 'BAŞVURU', value: '17 - 31 Aralık 2026', sub: 'Kariyer Kapısı' },
                        { label: 'KPSS', value: 'P3 / P93', sub: 'Kılavuzda' },
                        { label: 'ÖĞRENİM', value: 'Lisans / Ön Lisans', sub: 'Mezuniyet' }
                    ]
                };
                const checks = [];
                for (const st of styles) {
                    const form = Object.assign({}, baseForm, {
                        template_type: st === 'breaking_news' ? 'son_dakika_bulten' : (st === 'data_spotlight' ? 'coklu_kadro' : 'ilan_vitrini')
                    });
                    const state = {
                        form,
                        style: st,
                        durationSec: 12,
                        showSubtitles: true,
                        showSafeZone: true,
                        phrases
                    };
                    for (const t of [0.8, 5.2, 10.6]) {
                        api.drawFrame(ctx, state, t);
                        const px = ctx.getImageData(540, 960, 1, 1).data;
                        const corner = ctx.getImageData(120, 320, 1, 1).data;
                        const energy = px[0] + px[1] + px[2] + corner[0] + corner[1] + corner[2];
                        checks.push({ style: st, t, alpha: px[3], energy });
                    }
                }
                return { stylesCount: Object.keys(api.STYLES || {}).length, phrasesCount: phrases.length, checks };
            }""",
            list(REELS_STYLES.keys()),
        )
        assert not page_errors, f"Frontend KPRReelsCanvas pageerror: {page_errors}"
        assert result["stylesCount"] == 5, f"5 stil bekleniyor: {result}"
        for chk in result["checks"]:
            assert chk["alpha"] == 255 and chk["energy"] > 10, f"Boş/şeffaf canvas karesi: {chk}"

        shorts_js = (ROOT_DIR / "website" / "assets" / "js" / "yt_shorts_motion_canvas.js").read_text(encoding="utf-8")
        page.add_script_tag(content=shorts_js)
        shorts_res = page.evaluate(
            """() => {
                const api = window.KPRShortsCanvas;
                if (!api || typeof api.drawFrame !== 'function' || typeof api.exportVideo !== 'function') {
                    throw new Error('KPRShortsCanvas API eksik!');
                }
                const themes = Object.keys(api.THEMES || {});
                const legacy = ['soft_pearl', 'aurora_mist', 'emerald_civic', 'warm_sand'];
                for (const l of legacy) {
                    if (themes.includes(l)) throw new Error('Eski tema kaldırılmamış: ' + l);
                }
                if (api.resolveTheme('soft_pearl', false) !== 'gold_prestige') {
                    throw new Error('Eski tema fallback hatalı!');
                }
                if (api.resolveTheme('warm_sand', true) !== 'breaking_crimson') {
                    throw new Error('Eski haber tema fallback hatalı!');
                }
                const canvas = document.getElementById('c');
                const ctx = canvas.getContext('2d');
                const phrases = api.buildWordPhrases('Dikkat! Malatya Turgut Özal Üniversitesi sözleşmeli personel alımı başladı.', 12.0);
                const checks = [];
                for (const th of themes) {
                    const state = {
                        form: {
                            template_type: th === 'breaking_crimson' ? 'son_dakika_bulten' : 'kurumsal_ilan',
                            headline: 'MALATYA TURGUT ÖZAL ÜNİVERSİTESİ',
                            subheadline: 'SÖZLEŞMELİ PERSONEL',
                            line3: 'RESMİ DUYURU YAYIMLANDI',
                            meta_items: ['RESMÎ KILAVUZDA', 'RESMİ KILAVUZDA', 'MALATYA'],
                            top_badge: th === 'breaking_crimson' ? 'SON DAKİKA' : 'YENİ İLAN'
                        },
                        theme: th,
                        cameraMode: 'gimbal_orbit',
                        durationSec: 12,
                        showSubtitles: true,
                        showSafeZone: false,
                        phrases
                    };
                    for (const t of [0.05, 2.0, 5.4, 10.8]) {
                        api.drawFrame(ctx, state, t);
                        const px = ctx.getImageData(480, 960, 1, 1).data;
                        const corner = ctx.getImageData(120, 190, 1, 1).data;
                        const energy = px[0] + px[1] + px[2] + corner[0] + corner[1] + corner[2];
                        checks.push({ theme: th, t, alpha: px[3], energy });
                    }
                }
                // Tam ekran Instagram Reels profili + 4:5 grid kılavuzu + kapanış Follow Pill kontrolü
                const reelsState = {
                    form: {
                        template_type: 'kurumsal_ilan',
                        headline: 'SAĞLIK BAKANLIĞI',
                        subheadline: 'SÖZLEŞMELİ PERSONEL',
                        line3: 'BAŞVURULARI BAŞLADI',
                        meta_items: ['KPSS / KILAVUZ', 'GÜNCEL DUYURU', '81 İL'],
                        top_badge: 'YENİ İLAN'
                    },
                    safeProfile: 'reels',
                    theme: 'gold_prestige',
                    cameraMode: 'gimbal_orbit',
                    durationSec: 14,
                    showSubtitles: true,
                    showSafeZone: true,
                    phrases
                };
                for (const t of [0.05, 2.4, 5.5, 12.6]) {
                    api.drawFrame(ctx, reelsState, t);
                    const pMid = ctx.getImageData(502, 1446, 1, 1).data;
                    const pBot = ctx.getImageData(540, 1800, 1, 1).data;
                    checks.push({ theme: 'ig_reels_full', t, alpha: pMid[3], energy: pMid[0] + pMid[1] + pMid[2] + pBot[0] + pBot[1] + pBot[2] });
                }
                return { themes, checksCount: checks.length, checks };
            }"""
        )
        assert not page_errors, f"Frontend KPRShortsCanvas pageerror: {page_errors}"
        assert len(shorts_res["themes"]) == 3, shorts_res["themes"]
        for chk in shorts_res["checks"]:
            assert chk["alpha"] == 255 and chk["energy"] > 10, f"Boş/şeffaf Shorts/Reels karesi: {chk}"
        browser.close()
    print(f"[PASS] Frontend KPRReelsCanvas (5 stil) + KPRShortsCanvas (3 tema + IG Reels tam ekran = {shorts_res['checksCount']} kare) doğrulandı")


def test_meta_reels_resumable_and_supabase_storage() -> None:
    """
    1) Meta Native Resumable Upload (rupload.facebook.com) 2 aşamalı protokolünü doğrular.
    2) SUPABASE_SECRET_KEY varsa canlı Supabase Storage (reels-media bucket) yükleme + temizlemeyi doğrular.
    """
    from publishers.meta_helper import MetaHelper

    with tempfile.TemporaryDirectory(prefix="kpr_rupload_") as td:
        fake_mp4 = Path(td) / "clip.mp4"
        fake_mp4.write_bytes(b"\x00\x00\x00\x18ftypmp42" + (b"\x11" * 2048))

        calls = []

        def _fake_post(url, data=None, headers=None, json=None, files=None, timeout=None):
            body_len = len(data.read()) if hasattr(data, "read") else 0
            calls.append((url, data if isinstance(data, dict) else None, headers or {}, body_len))
            resp = mock.MagicMock()
            resp.status_code = 200
            if "rupload.facebook.com" in url:
                resp.json.return_value = {"success": True}
                resp.text = '{"success": true}'
            else:
                resp.json.return_value = {
                    "id": "17900000000123",
                    "uri": "https://rupload.facebook.com/ig-api-upload/v19.0/17900000000123",
                }
                resp.text = '{"id": "17900000000123"}'
            return resp

        with mock.patch("publishers.meta_helper.requests.post", side_effect=_fake_post):
            cid, host = MetaHelper.create_and_upload_ig_reels_resumable(
                ig_account_id="178414000000",
                ig_token="EAAB_TEST_TOK",
                video_path=fake_mp4,
                caption="Test Reels Caption",
                share_to_feed=True,
                thumb_offset=0,
            )

        assert cid == "17900000000123" and "rupload" in host, (cid, host)
        assert len(calls) == 2
        init_url, init_data, _, _ = calls[0]
        up_url, _, up_hdrs, up_len = calls[1]
        assert "/178414000000/media" in init_url
        assert init_data["media_type"] == "REELS" and init_data["upload_type"] == "resumable"
        assert init_data["thumb_offset"] == "0", f"Frame-0 kapak offset eksik: {init_data}"
        assert "rupload.facebook.com/ig-api-upload/" in up_url
        assert up_hdrs.get("Authorization") == "OAuth EAAB_TEST_TOK"
        assert up_hdrs.get("offset") == "0"
        assert up_hdrs.get("file_size") == str(fake_mp4.stat().st_size)
        assert up_len == fake_mp4.stat().st_size
        print("[PASS] MetaHelper.create_and_upload_ig_reels_resumable (2-phase protocol OK)")

        # Canlı Supabase Storage bucket smoke test (.env varsa)
        try:
            from dotenv import load_dotenv
            load_dotenv(ROOT_DIR / ".env")
        except Exception:
            pass
        import os
        if os.getenv("SUPABASE_SECRET_KEY"):
            pub_url, s_host, obj_name = MetaHelper.upload_via_supabase_storage(fake_mp4)
            try:
                assert pub_url and "/storage/v1/object/public/reels-media/" in pub_url, (pub_url, s_host)
                assert s_host == "Supabase Storage CDN"
                assert obj_name
                print(f"[PASS] Canlı Supabase Storage CDN MP4 yükleme + doğrulama: {pub_url}")
            finally:
                if obj_name:
                    MetaHelper.delete_from_supabase_storage(obj_name)


if __name__ == "__main__":
    test_turkish_tts_normalization_and_truncation_guard()
    test_meta_reels_resumable_and_supabase_storage()
    test_style_resolution_and_word_timings()
    test_html_generation_all_four_styles()
    test_playwright_no_js_errors_and_e2e_mp4_render()
    test_frontend_reels_canvas_renderer()
    print("\nALL REELS MOTION ENGINE TESTS PASSED!")
