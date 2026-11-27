# 🏛 Kamu Personel Rehberi — Otonom Kamu Alımları & Sosyal Medya Stüdyosu (v3.5)

> **Canlı Portal:** `https://kamupersonelrehberiniz.me/`  
> **Yönetici Konsolu (Patron Paneli):** `https://kamupersonelrehberiniz.me/patron/`  
> **Misyon:** Bilgi kirliliğini ve tık tuzağı ilanları bitirmek; 8 resmi kamu kaynağından doğrulanmış personel alımlarını, resmi haberleri ve 1080×1350 Ultra-HD sosyal medya yayınlarını tamamen otonom ve sıfır-sunucu (serverless) mimariyle sunmak.

---

## ⚙️ Mimari (Streamlit'siz, %100 Bulut & Statik)

- **Web Portal & Patron Paneli:** GitHub Pages (`docs/` ← `website/` paritesi), sıfır sunucu maliyeti, anında açılış.
- **Veritabanı & Güvenlik:** Supabase PostgreSQL + `FORCE ROW LEVEL SECURITY` + `0` anon/auth direct grant on sensitive tables + Firebase Admin JWT doğrulamalı `SECURITY DEFINER` RPC'ler.
- **8 Resmi İlan Kaynağı (`scrapers/manager.py`):**
  1. SBB Kamu İlan Portalı (`kamuilan.sbb.gov.tr`)
  2. T.C. Resmi Gazete (`resmigazete.gov.tr`)
  3. Basın İlan Kurumu (`ilan.gov.tr`)
  4. Cumhurbaşkanlığı Kariyer Kapısı (`isealimkariyerkapisi.cbiko.gov.tr`)
  5. İŞKUR Kamu İşçi Alımları (`esube.iskur.gov.tr`)
  6. ÇŞİDB Yerel Yönetimler (`yerelyonetimler.csb.gov.tr`)
  7. Bakanlık & MSB Personel Portalları (`scrapers/ministry_portals.py`)
  8. ÖSYM Merkezi Atama & KPSS Duyuruları (`osym.gov.tr`)
- **Çok Kanallı Sosyal Medya Stüdyosu (`modules/social_studio_agent.py`):**
  - 3 Ultra-HD 1080×1350 HTML/CSS şablon + Playwright Chromium render + 44 Kurum Logosu kütüphanesi (`graphics/institution_logos.py`).
  - Eş zamanlı **Instagram Feed (+ İlk Yorum) + Facebook Sayfası + Telegram Kanalı (URL butonlu)** yayını.
  - Başsız **Instagram `KILAVUZ`/`LİNK` Yorum-DM Yanıtlayıcı** (`modules/instagram_growth.py`).
  - Tek tıkla **🛑 Acil Durdurma (Kill Switch)**, Hibrit 30 Dk veya Tam Manuel Onay politikası.

---

## 🤖 GitHub Actions Otonom Zamanlama

| İş Akışı | Zamanlama (TSİ) | Görev |
|---|---|---|
| `.github/workflows/auto_sync_jobs.yml` | `09:17`, `14:17`, `19:17` + Patron'dan anlık (`jobs_only`, `news_only`, `full_sync`, `hygiene_only`) | 8 kaynak ilan + haber tarama, içerik hijyeni, JSON ihracı, AI editör, SSG derleme |
| `.github/workflows/social_studio_autopilot.yml` | Hazırlık `09:30 / 14:30 / 19:30` • Yayın `10:00 / 15:00 / 20:00` + Patron'dan anlık (`prepare`, `publish`, `comments`) | 1080×1350 HD görsel üretimi, 30 dk hibrit onay, çoklu kanal yayını ve IG yorum-DM yanıtı |

---

## 🧪 Yerel Doğrulama

```bash
pip install -r requirements.txt
python scripts/test_career_robot.py
```
