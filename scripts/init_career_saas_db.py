"""
Kamu Personel Rehberi — Kariyer Robotu SaaS Supabase / PostgreSQL Migrasyonu
=============================================================================
1. candidate_profiles        (Kullanıcı profilleri — katı auth.uid() RLS)
2. osym_qualification_codes  (ÖSYM nitelik kodları sözlüğü — public read)
3. historical_placements     (Geçmiş merkezi/4B/İŞKUR atama taban puanları — public read)

Ayrıca modules/career_knowledge_base.py verilerini PostgreSQL'e ve JSON dosyalarına eşitler.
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
from modules.career_knowledge_base import (
    HISTORICAL_PLACEMENTS,
    OSYM_CODES,
    export_knowledge_json,
)


DDL_STATEMENTS = [
    # 1. Aday Profilleri Tablosu (Kullanıcı Başına 1 Kalıcı Profil)
    """
    CREATE TABLE IF NOT EXISTS public.candidate_profiles (
        user_id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
        full_name TEXT DEFAULT '',
        education_level TEXT NOT NULL DEFAULT 'lisans',
        graduation_status TEXT NOT NULL DEFAULT 'mezun',
        department_text TEXT DEFAULT '',
        dept_osym_codes JSONB NOT NULL DEFAULT '[]'::jsonb,
        kpss_scores JSONB NOT NULL DEFAULT '{}'::jsonb,
        kpss_exam_date DATE NULL,
        yds_score NUMERIC(5,2) NULL,
        certificates_text TEXT DEFAULT '',
        cert_osym_codes JSONB NOT NULL DEFAULT '[]'::jsonb,
        birth_year INT NULL,
        gender TEXT DEFAULT 'belirtilmedi',
        military_status TEXT DEFAULT 'muaf',
        preferred_cities JSONB NOT NULL DEFAULT '[]'::jsonb,
        preferred_institutions JSONB NOT NULL DEFAULT '[]'::jsonb,
        open_to_4b BOOLEAN NOT NULL DEFAULT true,
        open_to_iskur BOOLEAN NOT NULL DEFAULT true,
        onboarding_completed BOOLEAN NOT NULL DEFAULT false,
        onboarding_step INT NOT NULL DEFAULT 0,
        last_seen_job_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
        cached_strategy JSONB NOT NULL DEFAULT '{}'::jsonb,
        created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
    );
    """,
    """
    CREATE OR REPLACE FUNCTION public.touch_candidate_profile_updated_at()
    RETURNS TRIGGER AS $$
    BEGIN
        NEW.updated_at = timezone('utc'::text, now());
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """,
    """
    DROP TRIGGER IF EXISTS trg_candidate_profiles_updated ON public.candidate_profiles;
    CREATE TRIGGER trg_candidate_profiles_updated
        BEFORE UPDATE ON public.candidate_profiles
        FOR EACH ROW
        EXECUTE FUNCTION public.touch_candidate_profile_updated_at();
    """,
    # 2. ÖSYM Nitelik Kodları Sözlük Tablosu
    """
    CREATE TABLE IF NOT EXISTS public.osym_qualification_codes (
        code TEXT PRIMARY KEY,
        category TEXT NOT NULL,
        education_level TEXT NOT NULL,
        title TEXT NOT NULL,
        keywords JSONB NOT NULL DEFAULT '[]'::jsonb,
        description TEXT DEFAULT '',
        acquire_time_weeks INT DEFAULT 0,
        acquire_source TEXT DEFAULT '',
        updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
    );
    """,
    # 3. Geçmiş Atama Hafızası Tablosu
    """
    CREATE TABLE IF NOT EXISTS public.historical_placements (
        id TEXT PRIMARY KEY,
        period TEXT NOT NULL,
        placement_type TEXT NOT NULL,
        institution TEXT NOT NULL,
        title TEXT NOT NULL,
        city TEXT NOT NULL DEFAULT 'Türkiye Geneli',
        education_level TEXT NOT NULL,
        score_type TEXT NOT NULL,
        min_score NUMERIC(6,3) DEFAULT 0,
        max_score NUMERIC(6,3) DEFAULT 0,
        quota INT DEFAULT 1,
        required_dept_codes JSONB NOT NULL DEFAULT '[]'::jsonb,
        required_cert_codes JSONB NOT NULL DEFAULT '[]'::jsonb,
        min_yds_level TEXT NULL,
        max_age INT NULL,
        notes TEXT DEFAULT '',
        updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_hist_edu ON public.historical_placements(education_level);",
    "CREATE INDEX IF NOT EXISTS idx_hist_score ON public.historical_placements(score_type);",
    "CREATE INDEX IF NOT EXISTS idx_hist_type ON public.historical_placements(placement_type);",
    # 4. RLS Politikaları
    "ALTER TABLE public.candidate_profiles ENABLE ROW LEVEL SECURITY;",
    'DROP POLICY IF EXISTS "Users select own career profile" ON public.candidate_profiles;',
    'CREATE POLICY "Users select own career profile" ON public.candidate_profiles FOR SELECT TO authenticated USING (auth.uid() = user_id);',
    'DROP POLICY IF EXISTS "Users insert own career profile" ON public.candidate_profiles;',
    'CREATE POLICY "Users insert own career profile" ON public.candidate_profiles FOR INSERT TO authenticated WITH CHECK (auth.uid() = user_id);',
    'DROP POLICY IF EXISTS "Users update own career profile" ON public.candidate_profiles;',
    'CREATE POLICY "Users update own career profile" ON public.candidate_profiles FOR UPDATE TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);',
    'DROP POLICY IF EXISTS "Users delete own career profile" ON public.candidate_profiles;',
    'CREATE POLICY "Users delete own career profile" ON public.candidate_profiles FOR DELETE TO authenticated USING (auth.uid() = user_id);',
    "ALTER TABLE public.osym_qualification_codes ENABLE ROW LEVEL SECURITY;",
    'DROP POLICY IF EXISTS "Public read osym codes" ON public.osym_qualification_codes;',
    'CREATE POLICY "Public read osym codes" ON public.osym_qualification_codes FOR SELECT TO anon, authenticated USING (true);',
    "ALTER TABLE public.historical_placements ENABLE ROW LEVEL SECURITY;",
    'DROP POLICY IF EXISTS "Public read historical placements" ON public.historical_placements;',
    'CREATE POLICY "Public read historical placements" ON public.historical_placements FOR SELECT TO anon, authenticated USING (true);',
]


def init_career_saas_db() -> None:
    print("🔄 Kariyer Robotu SaaS tabloları ve RLS politikaları kuruluyor...")
    with engine.begin() as conn:
        for stmt in DDL_STATEMENTS:
            conn.execute(text(stmt))

        # ÖSYM kodlarını upsert et
        upsert_code_sql = text("""
            INSERT INTO public.osym_qualification_codes
                (code, category, education_level, title, keywords, description, acquire_time_weeks, acquire_source)
            VALUES
                (:code, :category, :education_level, :title, CAST(:keywords AS jsonb), :description, :acquire_time_weeks, :acquire_source)
            ON CONFLICT (code) DO UPDATE SET
                category = EXCLUDED.category,
                education_level = EXCLUDED.education_level,
                title = EXCLUDED.title,
                keywords = EXCLUDED.keywords,
                description = EXCLUDED.description,
                acquire_time_weeks = EXCLUDED.acquire_time_weeks,
                acquire_source = EXCLUDED.acquire_source,
                updated_at = timezone('utc'::text, now());
        """)
        for item in OSYM_CODES:
            conn.execute(
                upsert_code_sql,
                {
                    "code": item["code"],
                    "category": item["category"],
                    "education_level": item["education_level"],
                    "title": item["title"],
                    "keywords": json.dumps(item["keywords"], ensure_ascii=False),
                    "description": item["description"],
                    "acquire_time_weeks": item["acquire_time_weeks"],
                    "acquire_source": item["acquire_source"],
                },
            )

        # Geçmiş atama hafızasını upsert et
        upsert_hist_sql = text("""
            INSERT INTO public.historical_placements
                (id, period, placement_type, institution, title, city, education_level, score_type,
                 min_score, max_score, quota, required_dept_codes, required_cert_codes, min_yds_level, max_age, notes)
            VALUES
                (:id, :period, :placement_type, :institution, :title, :city, :education_level, :score_type,
                 :min_score, :max_score, :quota, CAST(:required_dept_codes AS jsonb), CAST(:required_cert_codes AS jsonb), :min_yds_level, :max_age, :notes)
            ON CONFLICT (id) DO UPDATE SET
                period = EXCLUDED.period,
                placement_type = EXCLUDED.placement_type,
                institution = EXCLUDED.institution,
                title = EXCLUDED.title,
                city = EXCLUDED.city,
                education_level = EXCLUDED.education_level,
                score_type = EXCLUDED.score_type,
                min_score = EXCLUDED.min_score,
                max_score = EXCLUDED.max_score,
                quota = EXCLUDED.quota,
                required_dept_codes = EXCLUDED.required_dept_codes,
                required_cert_codes = EXCLUDED.required_cert_codes,
                min_yds_level = EXCLUDED.min_yds_level,
                max_age = EXCLUDED.max_age,
                notes = EXCLUDED.notes,
                updated_at = timezone('utc'::text, now());
        """)
        for hp in HISTORICAL_PLACEMENTS:
            conn.execute(
                upsert_hist_sql,
                {
                    "id": hp["id"],
                    "period": hp["period"],
                    "placement_type": hp["placement_type"],
                    "institution": hp["institution"],
                    "title": hp["title"],
                    "city": hp["city"],
                    "education_level": hp["education_level"],
                    "score_type": hp["score_type"],
                    "min_score": hp["min_score"],
                    "max_score": hp["max_score"],
                    "quota": hp["quota"],
                    "required_dept_codes": json.dumps(hp["required_dept_codes"], ensure_ascii=False),
                    "required_cert_codes": json.dumps(hp["required_cert_codes"], ensure_ascii=False),
                    "min_yds_level": hp["min_yds_level"],
                    "max_age": hp["max_age"],
                    "notes": hp["notes"],
                },
            )

        c1 = conn.execute(text("SELECT count(*) FROM public.osym_qualification_codes")).scalar()
        c2 = conn.execute(text("SELECT count(*) FROM public.historical_placements")).scalar()
        print(f"✅ PostgreSQL doğrulandı: {c1} ÖSYM kodu, {c2} geçmiş atama, candidate_profiles + RLS hazır.")

    export_knowledge_json()


if __name__ == "__main__":
    init_career_saas_db()
