"""
GitHub Actions & Yerel Ortam için Şifresiz Güvenli Veritabanı Ön Kontrol Betiği.
Asla parola/gizli veri yazdırmaz; sadece host/user/parola uzunluğu/SHA256 ön-eki ve
bağlantı durumunu doğrular.
"""
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from sqlalchemy import text
from core.database import engine, get_safe_db_diagnostics


def main() -> int:
    diag = get_safe_db_diagnostics()
    print(f"🔎 [DB ÖN KONTROL — ŞİFRESİZ]: {diag}", flush=True)
    try:
        with engine.connect() as conn:
            cnt = conn.execute(text("SELECT count(*) FROM job_announcements")).scalar()
        print(f"✅ Supabase DB bağlantısı başarılı ({cnt} ilan)", flush=True)
        return 0
    except Exception as exc:
        print(f"❌ Supabase DB bağlantı hatası: {exc}", flush=True)
        print(
            "👉 Beklenen güvenli profil: user=postgres.lxffirosgbrfptnbjvdg, "
            "pw_len=17, pw_sha8=e7c85779, has_brackets=False, has_whitespace=False",
            flush=True,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
