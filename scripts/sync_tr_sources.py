"""
Kamu Personel Rehberi — Türkiye IP'li Kaynak Senkron Aracı (SBB & ÇSB)
=====================================================================
GitHub Actions sunucuları yurt dışı IP'den çalıştığı için `kamuilan.sbb.gov.tr`
(HTTP 403) ve `csb.gov.tr` (ConnectTimeout) kaynakları zaman zaman engellenebilir.

Bu hafif araç Türkiye IP'li bir bilgisayardan veya TR sunucudan tek komutla:
  1. Yalnızca SBB Kamu İlan ve Yerel Yönetimler & ÇSB kaynaklarını tarar
     (mevcut hijyen ve mükerrer kontrol kurallarını birebir kullanır).
  2. `scripts/export_website_data.py` ile JSON çıktıları günceller.
  3. İsteğe bağlı olarak SSG derlemesini (`scripts/ssg_builder.py`) çalıştırır.
  4. `modules/content_hygiene.py` ile referanssız yetim PDF'leri temizler.
  5. `--push` verilirse değişiklikleri güvenli rebase + push ile repoya gönderir.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

TR_ONLY_SOURCES = [
    "SBB Kamu İlan",
    "Yerel Yönetimler & ÇSB",
]


def _run_cmd(cmd: list[str], label: str) -> bool:
    print(f">>> Başlıyor: {label}")
    res = subprocess.run(cmd, cwd=str(ROOT_DIR), check=False)
    if res.returncode != 0:
        print(f"⚠️ {label} çıkış kodu {res.returncode} ile tamamlandı.")
        return False
    print(f"✅ Tamamlandı: {label}")
    return True


def _push_changes() -> bool:
    try:
        subprocess.run(
            ["git", "add", "website/", "docs/", "data/"],
            cwd=str(ROOT_DIR),
            check=True,
        )
        diff_res = subprocess.run(
            ["git", "diff", "--staged", "--quiet"],
            cwd=str(ROOT_DIR),
            check=False,
        )
        if diff_res.returncode == 0:
            print("ℹ️ Gönderilecek yeni değişiklik bulunamadı.")
            return True

        subprocess.run(
            ["git", "commit", "-m", "data(tr-sync): SBB ve CSB kaynaklari guncellendi [skip ci]"],
            cwd=str(ROOT_DIR),
            check=True,
        )
        for attempt in (1, 2, 3):
            pull_res = subprocess.run(
                ["git", "pull", "--rebase", "--autostash", "origin", "main"],
                cwd=str(ROOT_DIR),
                check=False,
            )
            push_res = subprocess.run(
                ["git", "push", "origin", "main"],
                cwd=str(ROOT_DIR),
                check=False,
            )
            if pull_res.returncode == 0 and push_res.returncode == 0:
                print("🚀 TR kaynak senkronizasyonu origin/main dalına gönderildi.")
                return True
            print(f"⚠️ Push/rebase denemesi {attempt} başarısız.")
        return False
    except Exception as exc:
        print(f"❌ Git push hatası: {exc}")
        return False


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Türkiye IP'sinden SBB ve ÇSB ilan kaynaklarını tarar ve site verisini günceller."
    )
    parser.add_argument(
        "--skip-ssg",
        action="store_true",
        help="Statik HTML SSG derlemesini atlar, yalnızca tarama + JSON ihracı + PDF temizliği yapar.",
    )
    parser.add_argument(
        "--push",
        action="store_true",
        help="Güncellenen website/, docs/ ve data/ dosyalarını commit edip origin/main dalına gönderir.",
    )
    args = parser.parse_args()

    from modules.content_hygiene import prune_orphan_documents
    from scrapers.manager import ScraperManager

    print(f"🇹🇷 TR Kaynak Senkronu başlatılıyor: {', '.join(TR_ONLY_SOURCES)}")
    mgr = ScraperManager(only_sources=TR_ONLY_SOURCES)
    summary = mgr.run_all(update_health_report=False)
    print(
        f"📊 Tarama Özeti: {summary['total_found']} bulundu | "
        f"{summary['new_added']} yeni eklendi | "
        f"{summary['duplicates']} mükerrer | "
        f"{len(summary['errors'])} uyarı"
    )
    for st in summary.get("source_stats", []):
        icon = "✅" if st["status"] == "ok" else "⚠️"
        print(f"   {icon} {st['source_name']}: bulundu={st['found']} yeni={st['added']} {st['error']}")

    py = sys.executable
    if not _run_cmd([py, "scripts/export_website_data.py"], "JSON Veri İhracı"):
        return 1

    if not args.skip_ssg:
        if not _run_cmd([py, "scripts/ssg_builder.py"], "SSG Statik Site Derleyici"):
            return 1

    pdf_res = prune_orphan_documents(root_dir=ROOT_DIR, dry_run=False, grace_hours=24.0)
    mb = pdf_res.get("removed_bytes", 0) / (1024 * 1024)
    print(
        f"🧹 Yetim PDF kontrolü: {pdf_res.get('removed_count', 0)} silindi ({mb:.1f} MB), "
        f"{pdf_res.get('kept', 0)} korundu, {pdf_res.get('skipped_grace', 0)} koruma penceresinde."
    )

    if args.push and not _push_changes():
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
