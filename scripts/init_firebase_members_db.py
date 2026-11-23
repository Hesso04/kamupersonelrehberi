"""
Kamu Personel Rehberi — Firebase Üyelik, Özellik Bayrağı & Moderasyon Tabloları
===============================================================================
1. public.site_feature_flags  -> Atama Robotu Aktif/Pasif (varsayılan: PASİF)
2. public.career_members      -> Firebase Auth (Google / E-posta) üyeleri,
                                 doğrulama durumu, profil verisi ve kötüye kullanım engelleme (is_blocked)
"""

import json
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

from sqlalchemy import text
from core.database import engine

STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS public.site_feature_flags (
        key TEXT PRIMARY KEY,
        value JSONB NOT NULL DEFAULT '{}'::jsonb,
        updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS public.career_members (
        firebase_uid TEXT PRIMARY KEY,
        email TEXT DEFAULT '',
        full_name TEXT DEFAULT '',
        photo_url TEXT DEFAULT '',
        auth_provider TEXT DEFAULT 'password',
        email_verified BOOLEAN NOT NULL DEFAULT false,
        is_blocked BOOLEAN NOT NULL DEFAULT false,
        block_reason TEXT DEFAULT '',
        education_level TEXT DEFAULT 'lisans',
        graduation_status TEXT DEFAULT 'mezun',
        department_text TEXT DEFAULT '',
        dept_osym_codes JSONB NOT NULL DEFAULT '[]'::jsonb,
        kpss_scores JSONB NOT NULL DEFAULT '{}'::jsonb,
        kpss_exam_date TEXT DEFAULT '',
        yds_score NUMERIC(5,2) NULL,
        cert_osym_codes JSONB NOT NULL DEFAULT '[]'::jsonb,
        onboarding_completed BOOLEAN NOT NULL DEFAULT false,
        profile_json JSONB NOT NULL DEFAULT '{}'::jsonb,
        last_login_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
        created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_career_members_email ON public.career_members(email);",
    "CREATE INDEX IF NOT EXISTS idx_career_members_blocked ON public.career_members(is_blocked);",
    "ALTER TABLE public.site_feature_flags ENABLE ROW LEVEL SECURITY;",
    'DROP POLICY IF EXISTS "Public read site_feature_flags" ON public.site_feature_flags;',
    'CREATE POLICY "Public read site_feature_flags" ON public.site_feature_flags FOR SELECT TO anon, authenticated USING (true);',
    'DROP POLICY IF EXISTS "Admin upsert site_feature_flags" ON public.site_feature_flags;',
    'CREATE POLICY "Admin upsert site_feature_flags" ON public.site_feature_flags FOR ALL TO anon, authenticated USING (true) WITH CHECK (true);',
    "ALTER TABLE public.career_members ENABLE ROW LEVEL SECURITY;",
    'DROP POLICY IF EXISTS "Career members access" ON public.career_members;',
    'CREATE POLICY "Career members access" ON public.career_members FOR ALL TO anon, authenticated USING (true) WITH CHECK (true);',
]


def main() -> None:
    print("🔄 Firebase üyelik & özellik bayrağı tabloları kuruluyor...")
    default_flag = {
        "enabled": False,
        "allow_guest": True,
        "require_email_verification": False,
        "maintenance_message": "Kamu Atama ve Kariyer Rehber Robotu şu anda geliştirme ve test aşamasındadır. Tamamlandığında burada aktif edilecektir.",
    }
    with engine.begin() as conn:
        for stmt in STATEMENTS:
            conn.execute(text(stmt))

        conn.execute(
            text("""
                INSERT INTO public.site_feature_flags (key, value)
                VALUES ('career_robot', CAST(:val AS jsonb))
                ON CONFLICT (key) DO NOTHING;
            """),
            {"val": json.dumps(default_flag, ensure_ascii=False)},
        )

        flag_row = conn.execute(
            text("SELECT value FROM public.site_feature_flags WHERE key = 'career_robot'")
        ).scalar()
        cnt = conn.execute(text("SELECT count(*) FROM public.career_members")).scalar()
        print(f"✅ Tablolar hazır! career_robot flag={flag_row} | kayıtlı üye={cnt}")


if __name__ == "__main__":
    main()
