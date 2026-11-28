"""
Kamu Personel Rehberi — Küratörlü Tematik Stok Görsel Kütüphanesi Üreticisi
=============================================================================
11 ana tema için %100 doğrulanmış yerel kaynaklardan 1200x675 (16:9) WebP stok
fotoğrafları üretir ve website/data/stock_library_manifest.json ile
docs/data/stock_library_manifest.json oluşturur.
"""

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Any

from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

STOCK_LIB_DIR = ROOT_DIR / "website" / "assets" / "img" / "stock_library"
DOCS_STOCK_DIR = ROOT_DIR / "docs" / "assets" / "img" / "stock_library"

THEME_META = {
    "egitim": "Eğitim & MEB",
    "sinav_kpss": "KPSS & Sınavlar",
    "konut_toki": "TOKİ & Konut",
    "iklim_cevre": "İklim & Çevre",
    "belediye_sehir": "Yerel Yönetim & Belediye",
    "saglik": "Sağlık & Kamu",
    "bilisim": "Bilişim & Teknoloji",
    "adalet_mevzuat": "Mevzuat & Özlük",
    "emniyet_guvenlik": "Emniyet & Polis",
    "savunma_enerji": "Savunma & Enerji (Görselsiz Kurumsal Mod)",
    "kamu_resmi": "Resmi Gündem",
}

# Her tema için yalnızca %100 görsel olarak doğrulanmış yerel kaynaklar
THEME_SOURCES: Dict[str, List[tuple]] = {
    "adalet_mevzuat": [
        ("local", "graphics/assets/backgrounds/justice.jpg", "Adalet & Kamu İdaresi"),
        ("local", "website/assets/img/categories/sozlesmeli.webp", "Resmi Sözleşme ve Evrak"),
    ],
    "belediye_sehir": [
        ("local", "graphics/assets/backgrounds/municipality.jpg", "Belediye ve Şehir Yönetimi"),
    ],
    "bilisim": [
        ("local", "website/assets/img/categories/bilisim.webp", "Bilişim ve Dijital Sistemler"),
    ],
    "egitim": [
        ("local", "graphics/assets/backgrounds/education.jpg", "Üniversite ve Eğitim Kampüsü"),
    ],
    "sinav_kpss": [
        ("local", "website/assets/img/categories/atama.webp", "Sınav ve Kariyer Planlama"),
    ],
    "iklim_cevre": [
        ("local", "graphics/assets/backgrounds/water_forest.jpg", "Çevre, Peyzaj ve Kamu Yerleşkesi"),
    ],
    "kamu_resmi": [
        ("local", "graphics/assets/backgrounds/finance.jpg", "T.C. Resmi Kamu Kompleksi"),
    ],
    "konut_toki": [
        ("local", "graphics/assets/backgrounds/konut_clean.webp", "Modern Konut Yapıları"),
    ],
    "saglik": [
        ("local", "graphics/assets/backgrounds/health.jpg", "Sağlık Hizmetleri ve Şehir Hastanesi"),
    ],
    "emniyet_guvenlik": [
        ("local", "graphics/assets/backgrounds/security.jpg", "Emniyet Teşkilatı Hizmet Binası"),
    ],
    # Kasten boş: Jandarma, MSB, Sahil Güvenlik, Enerji, AFAD -> Görselsiz Kurumsal Mod
    "savunma_enerji": [],
}


def save_cropped_webp(im: Image.Image, out_path: Path, target_w: int = 1200, target_h: int = 675) -> None:
    im = im.convert("RGB")
    ratio = max(target_w / im.width, target_h / im.height)
    nw, nh = max(target_w, int(im.width * ratio)), max(target_h, int(im.height * ratio))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - target_w) // 2
    top = (nh - target_h) // 2
    im = im.crop((left, top, left + target_w, top + target_h))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, "WEBP", quality=84)


def build_stock_library(force: bool = False) -> Dict[str, Any]:
    if force:
        if STOCK_LIB_DIR.exists():
            shutil.rmtree(STOCK_LIB_DIR)
        if DOCS_STOCK_DIR.exists():
            shutil.rmtree(DOCS_STOCK_DIR)

    STOCK_LIB_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_STOCK_DIR.mkdir(parents=True, exist_ok=True)

    # Eski/artık klasörleri temizle
    for base_dir in (STOCK_LIB_DIR, DOCS_STOCK_DIR):
        for child in list(base_dir.iterdir()):
            if child.is_dir() and child.name not in THEME_SOURCES:
                shutil.rmtree(child)
            elif child.is_file():
                child.unlink()

    manifest_themes: Dict[str, Any] = {}
    total_images = 0

    for theme_key, sources in THEME_SOURCES.items():
        theme_dir = STOCK_LIB_DIR / theme_key
        theme_dir.mkdir(parents=True, exist_ok=True)
        theme_items = []
        expected_names = set()

        idx = 1
        for src_type, src_val, label in sources:
            out_name = f"{theme_key}_{idx:02d}.webp"
            out_path = theme_dir / out_name
            rel_url = f"/assets/img/stock_library/{theme_key}/{out_name}"
            expected_names.add(out_name)

            if out_path.exists() and out_path.stat().st_size > 4000 and not force:
                size_kb = round(out_path.stat().st_size / 1024, 1)
                theme_items.append({
                    "file": out_name,
                    "url": rel_url,
                    "label": label,
                    "source": src_type,
                    "size_kb": size_kb,
                })
                total_images += 1
                idx += 1
                continue

            loaded_img = None
            if src_type == "local":
                local_file = ROOT_DIR / src_val
                if local_file.exists():
                    try:
                        loaded_img = Image.open(local_file)
                    except Exception as e:
                        print(f"  ⚠️ Yerel dosya okunamadı ({src_val}): {e}")
                else:
                    print(f"  ⚠️ Yerel dosya yok: {src_val}")

            if loaded_img is not None:
                save_cropped_webp(loaded_img, out_path)
                size_kb = round(out_path.stat().st_size / 1024, 1)
                theme_items.append({
                    "file": out_name,
                    "url": rel_url,
                    "label": label,
                    "source": src_type,
                    "size_kb": size_kb,
                })
                total_images += 1
                print(f"  ✅ [{theme_key}] {out_name} ({size_kb} KB) - {label}")
                idx += 1

        # Fazla/artık dosyaları temizle
        for existing_file in list(theme_dir.iterdir()):
            if existing_file.is_file() and existing_file.name not in expected_names:
                existing_file.unlink()

        manifest_themes[theme_key] = {
            "label": THEME_META.get(theme_key, theme_key),
            "count": len(theme_items),
            "images": theme_items,
        }

    # docs/ altına tam senkronize et
    if DOCS_STOCK_DIR.exists():
        shutil.rmtree(DOCS_STOCK_DIR)
    shutil.copytree(STOCK_LIB_DIR, DOCS_STOCK_DIR)

    manifest = {
        "total_themes": len(manifest_themes),
        "total_images": total_images,
        "resolution": "1200x675",
        "format": "WEBP",
        "themes": manifest_themes,
    }

    for mp in [
        ROOT_DIR / "website" / "data" / "stock_library_manifest.json",
        ROOT_DIR / "docs" / "data" / "stock_library_manifest.json",
    ]:
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"🖼️  Stok Görsel Kütüphanesi hazır: {len(manifest_themes)} tema, {total_images} WebP fotoğraf.")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Stok görsel kütüphanesini temiz ve doğrulanmış yerel kaynaklarla üretir.")
    parser.add_argument("--no-force", action="store_true", help="Mevcut dosyaların üzerine yazma")
    args = parser.parse_args()
    build_stock_library(force=not args.no_force)
