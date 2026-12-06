"""
Kamu Personel Rehberi — Kariyer Robotu SaaS v2.1 Güvenlik, Shortlist & Entitlements Migrasyonu
==============================================================================================
İdempotent (tekrar çalıştırılabilir) Faz 1 PostgreSQL/Supabase sıkılaştırma migrasyonu:
1. site_feature_flags: career_robot.enabled = false korunur; anon/authenticated SELECT politikası
   YALNIZCA key = 'career_robot' satırıyla sınırlandırılır (social_studio vb. sızıntı KAPALI).
2. public.rpc_public_get_career_robot_flag(): Yalnızca sanitize edilmiş public alanları döner.
3. public.candidate_shortlist tablosu + katı RLS + 3 SECURITY DEFINER üye RPC'si:
   - rpc_member_shortlist_list(p_id_token, p_uid)
   - rpc_member_shortlist_upsert(p_id_token, p_uid, p_item)
   - rpc_member_shortlist_delete(p_id_token, p_uid, p_job_id)
4. Sertleştirilmiş RPC'ler:
   - _verify_firebase_token_claims: Supabase Third-Party Auth auth.jwt() öncelikli + geriye uyumlu
   - rpc_member_upsert_self: is_blocked reddi, sunucu tarafı consent_accepted_at, kısmi profile_json koruma
   - rpc_member_delete_self: candidate_shortlist satırlarını da KVKK kapsamında siler
   - rpc_member_consume_ai_quota: FOR UPDATE kilidi, is_blocked reddi, süresi dolan Pro/VIP için 15 kota sınırı,
     paywall_enabled = false iken sayaç artırmama
   - rpc_patron_set_flag: career_robot.checkout_url için https:// veya / doğrulaması
   - rpc_apply_payment_webhook: PUBLIC/anon/authenticated REVOKE, career_members UPSERT, plan_tier doğrulaması
5. Hassas tablolarda açık REVOKE ALL FROM anon, authenticated, PUBLIC + RLS.
"""

import os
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

OWNER_FIREBASE_UID = (os.getenv("PATRON_OWNER_FIREBASE_UID") or "LHvfFB1GqPQ9fDzhUeRycch4Q0G2").strip()
OWNER_EMAIL = (os.getenv("PATRON_OWNER_EMAIL") or "omerbedirhano@gmail.com").strip()

MIGRATION_STATEMENTS = [
    "CREATE EXTENSION IF NOT EXISTS pgcrypto;",

    # 1. site_feature_flags: career_robot.enabled değerini BOZMADAN (false korunur) şemayı garanti et
    """
    INSERT INTO public.site_feature_flags (key, value, updated_at)
    VALUES (
        'career_robot',
        jsonb_build_object(
            'enabled', false,
            'allow_guest', true,
            'require_email_verification', false,
            'paywall_enabled', false,
            'checkout_url', '',
            'maintenance_message', 'Kamu Atama ve Kariyer Rehber Robotu şu anda geliştirme ve test aşamasındadır. Tamamlandığında burada aktif edilecektir.'
        ),
        timezone('utc'::text, now())
    )
    ON CONFLICT (key) DO UPDATE SET
        value = jsonb_build_object(
            'enabled', COALESCE((site_feature_flags.value ->> 'enabled')::boolean, false),
            'allow_guest', COALESCE((site_feature_flags.value ->> 'allow_guest')::boolean, true),
            'require_email_verification', COALESCE((site_feature_flags.value ->> 'require_email_verification')::boolean, false),
            'paywall_enabled', COALESCE((site_feature_flags.value ->> 'paywall_enabled')::boolean, false),
            'checkout_url', COALESCE(site_feature_flags.value ->> 'checkout_url', ''),
            'maintenance_message', COALESCE(
                NULLIF(site_feature_flags.value ->> 'maintenance_message', ''),
                'Kamu Atama ve Kariyer Rehber Robotu şu anda geliştirme ve test aşamasındadır. Tamamlandığında burada aktif edilecektir.'
            )
        );
    """,

    # 2. site_feature_flags sıkı RLS: anon/authenticated YALNIZCA key = 'career_robot' okuyabilir!
    "ALTER TABLE public.site_feature_flags ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE public.site_feature_flags NO FORCE ROW LEVEL SECURITY;",
    """
    DO $$
    DECLARE
        r RECORD;
    BEGIN
        FOR r IN
            SELECT policyname
            FROM pg_policies
            WHERE schemaname = 'public' AND tablename = 'site_feature_flags'
        LOOP
            EXECUTE 'DROP POLICY IF EXISTS ' || quote_ident(r.policyname) || ' ON public.site_feature_flags';
        END LOOP;
    END $$;
    """,
    "REVOKE ALL ON TABLE public.site_feature_flags FROM anon, authenticated, PUBLIC;",
    "GRANT SELECT ON TABLE public.site_feature_flags TO anon, authenticated;",
    """
    CREATE POLICY "Public read career_robot flag only"
        ON public.site_feature_flags
        FOR SELECT
        TO anon, authenticated
        USING (key = 'career_robot');
    """,

    # 3. Public sanitized RPC: public.rpc_public_get_career_robot_flag()
    """
    CREATE OR REPLACE FUNCTION public.rpc_public_get_career_robot_flag()
    RETURNS JSONB
    LANGUAGE plpgsql
    STABLE
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_val JSONB;
        v_upd TIMESTAMPTZ;
        v_checkout TEXT;
    BEGIN
        SELECT value, updated_at INTO v_val, v_upd
        FROM public.site_feature_flags
        WHERE key = 'career_robot';

        v_val := COALESCE(v_val, '{}'::jsonb);
        v_checkout := trim(COALESCE(v_val ->> 'checkout_url', ''));
        IF v_checkout <> '' AND NOT (
            v_checkout ~* '^https://'
            OR (left(v_checkout, 1) = '/' AND left(v_checkout, 2) <> '//')
        ) THEN
            v_checkout := '';
        END IF;

        RETURN jsonb_build_object(
            'enabled', COALESCE((v_val ->> 'enabled')::boolean, false),
            'allow_guest', COALESCE((v_val ->> 'allow_guest')::boolean, true),
            'require_email_verification', COALESCE((v_val ->> 'require_email_verification')::boolean, false),
            'paywall_enabled', COALESCE((v_val ->> 'paywall_enabled')::boolean, false),
            'checkout_url', v_checkout,
            'maintenance_message', COALESCE(
                NULLIF(v_val ->> 'maintenance_message', ''),
                'Kamu Atama ve Kariyer Rehber Robotu şu anda geliştirme ve test aşamasındadır. Tamamlandığında burada aktif edilecektir.'
            ),
            'updated_at', v_upd
        );
    END;
    $$;
    """,

    # 4. public.candidate_shortlist tablosu + katı RLS + REVOKE ALL
    """
    CREATE TABLE IF NOT EXISTS public.candidate_shortlist (
        id BIGSERIAL PRIMARY KEY,
        firebase_uid TEXT NOT NULL,
        job_id TEXT NOT NULL,
        job_title TEXT NOT NULL DEFAULT '',
        institution TEXT NOT NULL DEFAULT '',
        deadline_date DATE NULL,
        status TEXT NOT NULL DEFAULT 'saved' CHECK (status IN ('saved', 'applied', 'interview', 'archived')),
        notes TEXT NOT NULL DEFAULT '',
        checklist_json JSONB NOT NULL DEFAULT '{}'::jsonb,
        created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
        UNIQUE (firebase_uid, job_id)
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_candidate_shortlist_uid_updated ON public.candidate_shortlist(firebase_uid, updated_at DESC);",
    "CREATE INDEX IF NOT EXISTS idx_candidate_shortlist_uid_status ON public.candidate_shortlist(firebase_uid, status);",
    "ALTER TABLE public.candidate_shortlist ENABLE ROW LEVEL SECURITY;",
    """
    DO $$
    DECLARE
        r RECORD;
    BEGIN
        FOR r IN
            SELECT policyname
            FROM pg_policies
            WHERE schemaname = 'public' AND tablename = 'candidate_shortlist'
        LOOP
            EXECUTE 'DROP POLICY IF EXISTS ' || quote_ident(r.policyname) || ' ON public.candidate_shortlist';
        END LOOP;
    END $$;
    """,

    # 5. Hassas tablolarda açık REVOKE ALL FROM anon, authenticated, PUBLIC + RLS
    """
    REVOKE ALL ON TABLE
        public.career_members,
        public.payment_events,
        public.match_feedback,
        public.admin_users,
        public.candidate_shortlist
    FROM anon, authenticated, PUBLIC;
    """,
    "ALTER TABLE public.career_members ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE public.payment_events ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE public.match_feedback ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE public.admin_users ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE public.candidate_shortlist ENABLE ROW LEVEL SECURITY;",

    # 6. Helper: _verify_firebase_token_claims (auth.jwt() öncelikli + güvenli geriye uyumluluk)
    """
    CREATE OR REPLACE FUNCTION public._verify_firebase_token_claims(
        p_id_token TEXT,
        p_expected_uid TEXT
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_jwt JSONB;
        v_jwt_sub TEXT;
        v_parts TEXT[];
        v_b64 TEXT;
        v_claims JSONB;
        v_exp BIGINT;
        v_iat BIGINT;
        v_now_epoch BIGINT := extract(epoch from now())::bigint;
    BEGIN
        IF NULLIF(trim(COALESCE(p_expected_uid, '')), '') IS NULL THEN
            RAISE EXCEPTION 'UNAUTHORIZED_TOKEN: Missing expected UID';
        END IF;

        -- Supabase Firebase Third-Party Auth aktifse doğrulanmış auth.jwt() önceliklidir
        BEGIN
            v_jwt := auth.jwt();
            v_jwt_sub := NULLIF(trim(COALESCE(v_jwt ->> 'sub', '')), '');
            IF v_jwt_sub IS NOT NULL THEN
                IF v_jwt_sub <> p_expected_uid THEN
                    RAISE EXCEPTION 'UNAUTHORIZED_TOKEN: Verified JWT UID mismatch';
                END IF;
                RETURN v_jwt;
            END IF;
        EXCEPTION
            WHEN SQLSTATE 'P0001' THEN
                RAISE;
            WHEN OTHERS THEN
                v_jwt_sub := NULL;
        END;

        -- Dashboard Third-Party Auth etkinleştirilene kadar güvenli geriye uyumlu Firebase ID token kontrolü
        IF p_id_token IS NULL OR length(trim(p_id_token)) < 20 THEN
            RAISE EXCEPTION 'UNAUTHORIZED_TOKEN: Missing Firebase ID token';
        END IF;

        v_parts := string_to_array(trim(p_id_token), '.');
        IF array_length(v_parts, 1) IS DISTINCT FROM 3 THEN
            RAISE EXCEPTION 'UNAUTHORIZED_TOKEN: Invalid JWT structure';
        END IF;
        IF length(trim(COALESCE(v_parts[3], ''))) < 20 THEN
            RAISE EXCEPTION 'UNAUTHORIZED_TOKEN: Invalid JWT signature segment';
        END IF;

        BEGIN
            v_b64 := replace(replace(v_parts[2], '-', '+'), '_', '/');
            v_b64 := v_b64 || repeat('=', mod(4 - mod(length(v_b64), 4), 4));
            v_claims := convert_from(decode(v_b64, 'base64'), 'UTF8')::jsonb;
        EXCEPTION WHEN OTHERS THEN
            RAISE EXCEPTION 'UNAUTHORIZED_TOKEN: Malformed JWT payload';
        END;

        IF COALESCE(v_claims ->> 'aud', '') <> 'kamurehberiniz' THEN
            RAISE EXCEPTION 'UNAUTHORIZED_TOKEN: Invalid audience';
        END IF;
        IF COALESCE(v_claims ->> 'iss', '') <> 'https://securetoken.google.com/kamurehberiniz' THEN
            RAISE EXCEPTION 'UNAUTHORIZED_TOKEN: Invalid issuer';
        END IF;
        IF COALESCE(v_claims ->> 'sub', '') = '' OR (v_claims ->> 'sub') <> p_expected_uid THEN
            RAISE EXCEPTION 'UNAUTHORIZED_TOKEN: UID mismatch';
        END IF;

        v_exp := COALESCE((v_claims ->> 'exp')::bigint, 0);
        IF v_exp <= v_now_epoch THEN
            RAISE EXCEPTION 'UNAUTHORIZED_TOKEN: Token expired';
        END IF;

        v_iat := COALESCE((v_claims ->> 'iat')::bigint, 0);
        IF v_iat > (v_now_epoch + 300) THEN
            RAISE EXCEPTION 'UNAUTHORIZED_TOKEN: Token issued in the future';
        END IF;

        RETURN v_claims;
    END;
    $$;
    """,

    # 7. Shortlist RPC 1: rpc_member_shortlist_list
    """
    CREATE OR REPLACE FUNCTION public.rpc_member_shortlist_list(
        p_id_token TEXT,
        p_uid TEXT
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_blocked BOOLEAN := false;
        v_rows JSONB;
    BEGIN
        PERFORM public._verify_firebase_token_claims(p_id_token, p_uid);

        SELECT COALESCE(is_blocked, false) INTO v_blocked
        FROM public.career_members
        WHERE firebase_uid = p_uid;

        IF COALESCE(v_blocked, false) THEN
            RAISE EXCEPTION 'ACCOUNT_BLOCKED';
        END IF;

        SELECT COALESCE(jsonb_agg(to_jsonb(s) ORDER BY s.updated_at DESC), '[]'::jsonb)
        INTO v_rows
        FROM (
            SELECT *
            FROM public.candidate_shortlist
            WHERE firebase_uid = p_uid
            ORDER BY updated_at DESC
            LIMIT 500
        ) s;

        RETURN COALESCE(v_rows, '[]'::jsonb);
    END;
    $$;
    """,

    # 8. Shortlist RPC 2: rpc_member_shortlist_upsert
    """
    CREATE OR REPLACE FUNCTION public.rpc_member_shortlist_upsert(
        p_id_token TEXT,
        p_uid TEXT,
        p_item JSONB
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_blocked BOOLEAN := false;
        v_now TIMESTAMPTZ := timezone('utc'::text, now());
        v_job_id TEXT;
        v_status TEXT;
        v_deadline_raw TEXT;
        v_deadline DATE := NULL;
        v_checklist JSONB := '{}'::jsonb;
        v_row JSONB;
    BEGIN
        PERFORM public._verify_firebase_token_claims(p_id_token, p_uid);

        SELECT COALESCE(is_blocked, false) INTO v_blocked
        FROM public.career_members
        WHERE firebase_uid = p_uid;

        IF COALESCE(v_blocked, false) THEN
            RAISE EXCEPTION 'ACCOUNT_BLOCKED';
        END IF;

        IF p_item IS NULL OR jsonb_typeof(p_item) <> 'object' THEN
            RAISE EXCEPTION 'INVALID_ITEM: Payload must be a JSON object';
        END IF;

        v_job_id := left(trim(COALESCE(p_item ->> 'job_id', '')), 120);
        IF v_job_id = '' THEN
            RAISE EXCEPTION 'INVALID_JOB_ID: job_id is required';
        END IF;

        v_status := lower(COALESCE(NULLIF(trim(p_item ->> 'status'), ''), 'saved'));
        IF v_status NOT IN ('saved', 'applied', 'interview', 'archived') THEN
            RAISE EXCEPTION 'INVALID_STATUS: Allowed values are saved, applied, interview, archived';
        END IF;

        v_deadline_raw := left(trim(COALESCE(p_item ->> 'deadline_date', '')), 10);
        IF v_deadline_raw ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN
            BEGIN
                v_deadline := v_deadline_raw::date;
            EXCEPTION WHEN OTHERS THEN
                v_deadline := NULL;
            END;
        END IF;

        IF p_item ? 'checklist_json' AND jsonb_typeof(p_item -> 'checklist_json') = 'object' THEN
            v_checklist := p_item -> 'checklist_json';
        END IF;

        INSERT INTO public.candidate_shortlist (
            firebase_uid,
            job_id,
            job_title,
            institution,
            deadline_date,
            status,
            notes,
            checklist_json,
            created_at,
            updated_at
        )
        VALUES (
            p_uid,
            v_job_id,
            left(COALESCE(p_item ->> 'job_title', ''), 300),
            left(COALESCE(p_item ->> 'institution', ''), 200),
            v_deadline,
            v_status,
            left(COALESCE(p_item ->> 'notes', ''), 4000),
            v_checklist,
            v_now,
            v_now
        )
        ON CONFLICT (firebase_uid, job_id) DO UPDATE SET
            job_title = CASE
                WHEN p_item ? 'job_title' THEN left(COALESCE(p_item ->> 'job_title', ''), 300)
                ELSE candidate_shortlist.job_title
            END,
            institution = CASE
                WHEN p_item ? 'institution' THEN left(COALESCE(p_item ->> 'institution', ''), 200)
                ELSE candidate_shortlist.institution
            END,
            deadline_date = CASE
                WHEN p_item ? 'deadline_date' THEN v_deadline
                ELSE candidate_shortlist.deadline_date
            END,
            status = CASE
                WHEN p_item ? 'status' THEN v_status
                ELSE candidate_shortlist.status
            END,
            notes = CASE
                WHEN p_item ? 'notes' THEN left(COALESCE(p_item ->> 'notes', ''), 4000)
                ELSE candidate_shortlist.notes
            END,
            checklist_json = CASE
                WHEN p_item ? 'checklist_json' AND jsonb_typeof(p_item -> 'checklist_json') = 'object'
                    THEN COALESCE(candidate_shortlist.checklist_json, '{}'::jsonb) || (p_item -> 'checklist_json')
                ELSE candidate_shortlist.checklist_json
            END,
            updated_at = v_now
        RETURNING to_jsonb(candidate_shortlist.*) INTO v_row;

        RETURN v_row;
    END;
    $$;
    """,

    # 9. Shortlist RPC 3: rpc_member_shortlist_delete
    """
    CREATE OR REPLACE FUNCTION public.rpc_member_shortlist_delete(
        p_id_token TEXT,
        p_uid TEXT,
        p_job_id TEXT
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_blocked BOOLEAN := false;
        v_job_id TEXT := left(trim(COALESCE(p_job_id, '')), 120);
        v_deleted INT := 0;
    BEGIN
        PERFORM public._verify_firebase_token_claims(p_id_token, p_uid);

        SELECT COALESCE(is_blocked, false) INTO v_blocked
        FROM public.career_members
        WHERE firebase_uid = p_uid;

        IF COALESCE(v_blocked, false) THEN
            RAISE EXCEPTION 'ACCOUNT_BLOCKED';
        END IF;

        DELETE FROM public.candidate_shortlist
        WHERE firebase_uid = p_uid AND job_id = v_job_id;
        GET DIAGNOSTICS v_deleted = ROW_COUNT;

        RETURN jsonb_build_object(
            'ok', true,
            'deleted', (v_deleted > 0),
            'job_id', v_job_id
        );
    END;
    $$;
    """,

    # 10. Sertleştirilmiş rpc_member_upsert_self (is_blocked reddi, sunucu tarafı consent_accepted_at, kısmi profile_json koruma)
    """
    CREATE OR REPLACE FUNCTION public.rpc_member_upsert_self(
        p_firebase_uid TEXT,
        p_id_token TEXT,
        p_payload JSONB
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_claims JSONB;
        v_existing RECORD;
        v_now TIMESTAMPTZ := timezone('utc'::text, now());
        v_email TEXT;
        v_verified BOOLEAN;
        v_ref_code TEXT;
        v_row JSONB;
        v_consent TIMESTAMPTZ := NULL;
        v_payload JSONB := COALESCE(p_payload, '{}'::jsonb);
        v_profile_patch JSONB := '{}'::jsonb;
        v_yds NUMERIC := NULL;
    BEGIN
        v_claims := public._verify_firebase_token_claims(p_id_token, p_firebase_uid);

        SELECT * INTO v_existing
        FROM public.career_members
        WHERE firebase_uid = p_firebase_uid;

        IF FOUND AND COALESCE(v_existing.is_blocked, false) THEN
            RAISE EXCEPTION 'ACCOUNT_BLOCKED';
        END IF;

        v_email := COALESCE(NULLIF(v_claims ->> 'email', ''), NULLIF(v_payload ->> 'email', ''), '');
        v_verified := COALESCE((v_claims ->> 'email_verified')::boolean, (v_payload ->> 'email_verified')::boolean, false);
        v_ref_code := 'KPR-' || upper(encode(extensions.gen_random_bytes(3), 'hex'));

        -- Sunucu tarafı KVKK onay damgası: istemci zaman damgasına güvenilmez, her zaman sunucu now() yazılır
        IF COALESCE((v_payload ->> 'consent_accepted')::boolean, false) IS TRUE
           OR NULLIF(trim(COALESCE(v_payload ->> 'consent_accepted_at', '')), '') IS NOT NULL THEN
            v_consent := v_now;
        END IF;

        IF v_payload ? 'profile_json' AND jsonb_typeof(v_payload -> 'profile_json') = 'object' THEN
            v_profile_patch := v_payload -> 'profile_json';
        END IF;

        IF NULLIF(trim(COALESCE(v_payload ->> 'yds_score', '')), '') IS NOT NULL THEN
            BEGIN
                v_yds := (v_payload ->> 'yds_score')::numeric;
            EXCEPTION WHEN OTHERS THEN
                v_yds := NULL;
            END;
        END IF;

        INSERT INTO public.career_members (
            firebase_uid, email, full_name, photo_url, auth_provider, email_verified,
            education_level, graduation_status, department_text, dept_osym_codes,
            kpss_scores, kpss_exam_date, yds_score, cert_osym_codes, onboarding_completed,
            profile_json, consent_accepted_at, consent_version, telegram_chat_id,
            notification_preferences, referral_code, referred_by, exam_profiles,
            last_login_at, updated_at
        )
        VALUES (
            p_firebase_uid,
            v_email,
            COALESCE(v_payload ->> 'full_name', v_claims ->> 'name', ''),
            COALESCE(v_payload ->> 'photo_url', v_claims ->> 'picture', ''),
            COALESCE(v_payload ->> 'auth_provider', 'password'),
            v_verified,
            COALESCE(NULLIF(v_payload ->> 'education_level', ''), 'lisans'),
            COALESCE(NULLIF(v_payload ->> 'graduation_status', ''), 'mezun'),
            COALESCE(v_payload ->> 'department_text', ''),
            COALESCE(v_payload -> 'dept_osym_codes', '[]'::jsonb),
            COALESCE(v_payload -> 'kpss_scores', '{}'::jsonb),
            COALESCE(v_payload ->> 'kpss_exam_date', ''),
            v_yds,
            COALESCE(v_payload -> 'cert_osym_codes', '[]'::jsonb),
            COALESCE((v_payload ->> 'onboarding_completed')::boolean, false),
            v_profile_patch,
            v_consent,
            COALESCE(NULLIF(v_payload ->> 'consent_version', ''), 'v1.0'),
            COALESCE(v_payload ->> 'telegram_chat_id', ''),
            COALESCE(v_payload -> 'notification_preferences', '{"instant_high_match":true,"weekly_digest":true,"kpss_expiry_reminder":true}'::jsonb),
            v_ref_code,
            COALESCE(v_payload ->> 'referred_by', ''),
            COALESCE(v_payload -> 'exam_profiles', '{}'::jsonb),
            v_now,
            v_now
        )
        ON CONFLICT (firebase_uid) DO UPDATE SET
            email = COALESCE(NULLIF(EXCLUDED.email, ''), career_members.email),
            full_name = COALESCE(NULLIF(EXCLUDED.full_name, ''), career_members.full_name),
            photo_url = COALESCE(NULLIF(EXCLUDED.photo_url, ''), career_members.photo_url),
            auth_provider = COALESCE(NULLIF(EXCLUDED.auth_provider, ''), career_members.auth_provider),
            email_verified = EXCLUDED.email_verified,
            education_level = CASE WHEN v_payload ? 'education_level' THEN EXCLUDED.education_level ELSE career_members.education_level END,
            graduation_status = CASE WHEN v_payload ? 'graduation_status' THEN EXCLUDED.graduation_status ELSE career_members.graduation_status END,
            department_text = CASE WHEN v_payload ? 'department_text' THEN EXCLUDED.department_text ELSE career_members.department_text END,
            dept_osym_codes = CASE WHEN v_payload ? 'dept_osym_codes' THEN EXCLUDED.dept_osym_codes ELSE career_members.dept_osym_codes END,
            kpss_scores = CASE WHEN v_payload ? 'kpss_scores' THEN EXCLUDED.kpss_scores ELSE career_members.kpss_scores END,
            kpss_exam_date = CASE WHEN v_payload ? 'kpss_exam_date' THEN EXCLUDED.kpss_exam_date ELSE career_members.kpss_exam_date END,
            yds_score = CASE WHEN v_payload ? 'yds_score' THEN EXCLUDED.yds_score ELSE career_members.yds_score END,
            cert_osym_codes = CASE WHEN v_payload ? 'cert_osym_codes' THEN EXCLUDED.cert_osym_codes ELSE career_members.cert_osym_codes END,
            onboarding_completed = CASE WHEN v_payload ? 'onboarding_completed' THEN EXCLUDED.onboarding_completed ELSE career_members.onboarding_completed END,
            -- Kısmi güncellemelerde mevcut profile_json anahtarlarını koruyarak birleştir
            profile_json = CASE
                WHEN v_payload ? 'profile_json' AND jsonb_typeof(v_payload -> 'profile_json') = 'object'
                    THEN COALESCE(career_members.profile_json, '{}'::jsonb) || v_profile_patch
                ELSE career_members.profile_json
            END,
            consent_accepted_at = COALESCE(career_members.consent_accepted_at, EXCLUDED.consent_accepted_at),
            consent_version = COALESCE(NULLIF(EXCLUDED.consent_version, ''), career_members.consent_version),
            telegram_chat_id = CASE WHEN v_payload ? 'telegram_chat_id' THEN COALESCE(v_payload ->> 'telegram_chat_id', '') ELSE career_members.telegram_chat_id END,
            notification_preferences = CASE WHEN v_payload ? 'notification_preferences' THEN COALESCE(v_payload -> 'notification_preferences', career_members.notification_preferences) ELSE career_members.notification_preferences END,
            referred_by = CASE WHEN COALESCE(career_members.referred_by, '') = '' THEN EXCLUDED.referred_by ELSE career_members.referred_by END,
            exam_profiles = CASE WHEN v_payload ? 'exam_profiles' THEN COALESCE(v_payload -> 'exam_profiles', career_members.exam_profiles) ELSE career_members.exam_profiles END,
            last_login_at = v_now,
            updated_at = v_now
            -- GÜVENLİK: is_blocked, block_reason, plan_tier, plan_started_at, plan_expires_at,
            -- payment_provider_ref, ai_chat_quota ve ai_chat_used burada KESİNLİKLE güncellenmez!
        RETURNING to_jsonb(career_members.*) INTO v_row;

        RETURN v_row;
    END;
    $$;
    """,

    # 11. KVKK silme RPC'si: candidate_shortlist satırlarını da temizle
    """
    CREATE OR REPLACE FUNCTION public.rpc_member_delete_self(
        p_firebase_uid TEXT,
        p_id_token TEXT
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_claims JSONB;
    BEGIN
        v_claims := public._verify_firebase_token_claims(p_id_token, p_firebase_uid);
        UPDATE public.match_feedback SET reporter_uid = 'deleted_user' WHERE reporter_uid = p_firebase_uid;
        DELETE FROM public.candidate_shortlist WHERE firebase_uid = p_firebase_uid;
        DELETE FROM public.career_members WHERE firebase_uid = p_firebase_uid;
        RETURN jsonb_build_object('deleted', true, 'firebase_uid', p_firebase_uid);
    END;
    $$;
    """,

    # 12. Sertleştirilmiş rpc_member_consume_ai_quota (FOR UPDATE, is_blocked, free kota clamp 15, paywall=false sayaç sabit)
    """
    CREATE OR REPLACE FUNCTION public.rpc_member_consume_ai_quota(
        p_firebase_uid TEXT,
        p_id_token TEXT
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_claims JSONB;
        v_rec RECORD;
        v_now TIMESTAMPTZ := timezone('utc'::text, now());
        v_tier TEXT;
        v_paywall BOOLEAN := false;
        v_effective_quota INT := 15;
    BEGIN
        v_claims := public._verify_firebase_token_claims(p_id_token, p_firebase_uid);

        SELECT COALESCE((value ->> 'paywall_enabled')::boolean, false) INTO v_paywall
        FROM public.site_feature_flags
        WHERE key = 'career_robot';
        v_paywall := COALESCE(v_paywall, false);

        SELECT * INTO v_rec
        FROM public.career_members
        WHERE firebase_uid = p_firebase_uid
        FOR UPDATE;

        IF NOT FOUND THEN
            RETURN jsonb_build_object(
                'allowed', true,
                'plan_tier', 'free',
                'used', 0,
                'quota', 15,
                'remaining', 15,
                'paywall_enabled', v_paywall
            );
        END IF;

        IF COALESCE(v_rec.is_blocked, false) THEN
            RAISE EXCEPTION 'ACCOUNT_BLOCKED';
        END IF;

        IF v_rec.last_quota_reset < (v_now - interval '30 days') THEN
            UPDATE public.career_members
            SET ai_chat_used = 0, last_quota_reset = v_now, updated_at = v_now
            WHERE firebase_uid = p_firebase_uid
            RETURNING * INTO v_rec;
        END IF;

        v_tier := lower(COALESCE(NULLIF(trim(v_rec.plan_tier), ''), 'free'));
        IF v_tier <> 'free' AND v_rec.plan_expires_at IS NOT NULL AND v_rec.plan_expires_at < v_now THEN
            v_tier := 'free';
        END IF;

        IF v_tier = 'free' THEN
            v_effective_quota := LEAST(COALESCE(v_rec.ai_chat_quota, 15), 15);
        ELSIF v_tier = 'vip' THEN
            v_effective_quota := GREATEST(COALESCE(v_rec.ai_chat_quota, 9999), 9999);
        ELSE
            v_effective_quota := COALESCE(v_rec.ai_chat_quota, 500);
        END IF;

        -- paywall_enabled = false iken ai_chat_used sayacı ARTIRILMAZ!
        IF NOT v_paywall THEN
            RETURN jsonb_build_object(
                'allowed', true,
                'plan_tier', v_tier,
                'used', v_rec.ai_chat_used,
                'quota', v_effective_quota,
                'remaining', GREATEST(0, v_effective_quota - v_rec.ai_chat_used),
                'paywall_enabled', false
            );
        END IF;

        IF v_tier <> 'vip' AND v_rec.ai_chat_used >= v_effective_quota THEN
            RETURN jsonb_build_object(
                'allowed', false,
                'plan_tier', v_tier,
                'used', v_rec.ai_chat_used,
                'quota', v_effective_quota,
                'remaining', 0,
                'paywall_enabled', true
            );
        END IF;

        UPDATE public.career_members
        SET ai_chat_used = ai_chat_used + 1, updated_at = v_now
        WHERE firebase_uid = p_firebase_uid
        RETURNING * INTO v_rec;

        RETURN jsonb_build_object(
            'allowed', true,
            'plan_tier', v_tier,
            'used', v_rec.ai_chat_used,
            'quota', v_effective_quota,
            'remaining', GREATEST(0, v_effective_quota - v_rec.ai_chat_used),
            'paywall_enabled', true
        );
    END;
    $$;
    """,

    # 13. Sertleştirilmiş rpc_patron_set_flag (career_robot.checkout_url https:// veya / doğrulaması)
    """
    CREATE OR REPLACE FUNCTION public.rpc_patron_set_flag(
        p_id_token TEXT,
        p_admin_uid TEXT,
        p_key TEXT,
        p_value JSONB
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_claims JSONB;
        v_now TIMESTAMPTZ := timezone('utc'::text, now());
        v_checkout TEXT;
    BEGIN
        v_claims := public._assert_patron_admin(p_id_token, p_admin_uid);

        IF p_key = 'career_robot' AND p_value IS NOT NULL AND p_value ? 'checkout_url' THEN
            v_checkout := trim(COALESCE(p_value ->> 'checkout_url', ''));
            IF v_checkout <> '' AND NOT (
                v_checkout ~* '^https://'
                OR (left(v_checkout, 1) = '/' AND left(v_checkout, 2) <> '//')
            ) THEN
                RAISE EXCEPTION 'INVALID_CHECKOUT_URL: checkout_url must be empty, start with https:// or /';
            END IF;
        END IF;

        INSERT INTO public.site_feature_flags (key, value, updated_at)
        VALUES (p_key, p_value, v_now)
        ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, updated_at = v_now;

        RETURN jsonb_build_object('ok', true, 'key', p_key, 'value', p_value);
    END;
    $$;
    """,

    # 14. Sertleştirilmiş rpc_apply_payment_webhook (UPSERT career_members + plan_tier kontrolü + PUBLIC/anon/auth REVOKE)
    """
    CREATE OR REPLACE FUNCTION public.rpc_apply_payment_webhook(
        p_webhook_secret TEXT,
        p_provider TEXT,
        p_external_ref TEXT,
        p_firebase_uid TEXT,
        p_plan_tier TEXT,
        p_duration_days INT DEFAULT 30,
        p_amount_try NUMERIC DEFAULT 0,
        p_raw_payload JSONB DEFAULT '{}'::jsonb
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_expected TEXT;
        v_now TIMESTAMPTZ := timezone('utc'::text, now());
        v_expires TIMESTAMPTZ;
        v_quota INT;
        v_inserted BIGINT;
        v_tier TEXT;
        v_uid TEXT;
        v_ref_code TEXT;
    BEGIN
        SELECT value INTO v_expected FROM public.system_settings WHERE key = 'PAYMENT_WEBHOOK_SECRET';
        IF COALESCE(v_expected, '') = '' OR p_webhook_secret IS DISTINCT FROM v_expected THEN
            RAISE EXCEPTION 'FORBIDDEN_WEBHOOK: Invalid payment webhook secret';
        END IF;

        v_uid := trim(COALESCE(p_firebase_uid, ''));
        IF v_uid = '' THEN
            RAISE EXCEPTION 'INVALID_FIREBASE_UID: firebase_uid is required';
        END IF;

        v_tier := lower(trim(COALESCE(p_plan_tier, '')));
        IF v_tier NOT IN ('free', 'pro', 'vip') THEN
            RAISE EXCEPTION 'INVALID_PLAN_TIER: plan_tier must be one of free, pro, vip';
        END IF;

        INSERT INTO public.payment_events (provider, external_ref, firebase_uid, plan_tier, amount_try, duration_days, raw_payload)
        VALUES (
            left(trim(COALESCE(p_provider, 'unknown')), 60),
            left(trim(COALESCE(p_external_ref, '')), 180),
            v_uid,
            v_tier,
            COALESCE(p_amount_try, 0),
            GREATEST(1, COALESCE(p_duration_days, 30)),
            COALESCE(p_raw_payload, '{}'::jsonb)
        )
        ON CONFLICT (external_ref) DO NOTHING
        RETURNING id INTO v_inserted;

        IF v_inserted IS NULL THEN
            RETURN jsonb_build_object('ok', true, 'idempotent_skip', true, 'external_ref', p_external_ref);
        END IF;

        v_expires := v_now + (GREATEST(1, COALESCE(p_duration_days, 30)) || ' days')::interval;
        v_quota := CASE WHEN v_tier = 'vip' THEN 9999 WHEN v_tier = 'pro' THEN 500 ELSE 15 END;
        v_ref_code := 'KPR-' || upper(encode(extensions.gen_random_bytes(3), 'hex'));

        -- Ödeme yapan kullanıcı henüz profilini upsert etmemiş olsa bile kaydı oluştur/güncelle
        INSERT INTO public.career_members (
            firebase_uid,
            email,
            plan_tier,
            plan_started_at,
            plan_expires_at,
            payment_provider_ref,
            ai_chat_quota,
            referral_code,
            last_login_at,
            updated_at
        )
        VALUES (
            v_uid,
            COALESCE(p_raw_payload ->> 'email', ''),
            v_tier,
            v_now,
            v_expires,
            left(trim(COALESCE(p_provider, 'unknown')), 60) || ':' || left(trim(COALESCE(p_external_ref, '')), 180),
            v_quota,
            v_ref_code,
            v_now,
            v_now
        )
        ON CONFLICT (firebase_uid) DO UPDATE SET
            plan_tier = EXCLUDED.plan_tier,
            plan_started_at = EXCLUDED.plan_started_at,
            plan_expires_at = EXCLUDED.plan_expires_at,
            payment_provider_ref = EXCLUDED.payment_provider_ref,
            ai_chat_quota = EXCLUDED.ai_chat_quota,
            updated_at = v_now;

        RETURN jsonb_build_object(
            'ok', true,
            'event_id', v_inserted,
            'firebase_uid', v_uid,
            'plan_tier', v_tier,
            'plan_expires_at', v_expires
        );
    END;
    $$;
    """,

    # 15. Fonksiyon EXECUTE yetkileri
    "REVOKE ALL ON FUNCTION public._verify_firebase_token_claims(TEXT, TEXT) FROM PUBLIC, anon, authenticated;",
    "REVOKE ALL ON FUNCTION public._assert_patron_admin(TEXT, TEXT) FROM PUBLIC, anon, authenticated;",
    "REVOKE ALL ON FUNCTION public.rpc_public_get_career_robot_flag() FROM PUBLIC;",
    "GRANT EXECUTE ON FUNCTION public.rpc_public_get_career_robot_flag() TO anon, authenticated;",
    "REVOKE ALL ON FUNCTION public.rpc_member_shortlist_list(TEXT, TEXT) FROM PUBLIC;",
    "GRANT EXECUTE ON FUNCTION public.rpc_member_shortlist_list(TEXT, TEXT) TO anon, authenticated;",
    "REVOKE ALL ON FUNCTION public.rpc_member_shortlist_upsert(TEXT, TEXT, JSONB) FROM PUBLIC;",
    "GRANT EXECUTE ON FUNCTION public.rpc_member_shortlist_upsert(TEXT, TEXT, JSONB) TO anon, authenticated;",
    "REVOKE ALL ON FUNCTION public.rpc_member_shortlist_delete(TEXT, TEXT, TEXT) FROM PUBLIC;",
    "GRANT EXECUTE ON FUNCTION public.rpc_member_shortlist_delete(TEXT, TEXT, TEXT) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_member_upsert_self(TEXT, TEXT, JSONB) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_member_delete_self(TEXT, TEXT) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_member_consume_ai_quota(TEXT, TEXT) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_patron_set_flag(TEXT, TEXT, TEXT, JSONB) TO anon, authenticated;",
    # Ödeme webhook RPC'si yalnızca sunucu (postgres / service_role) tarafından çağrılabilir!
    "REVOKE ALL ON FUNCTION public.rpc_apply_payment_webhook(TEXT, TEXT, TEXT, TEXT, TEXT, INT, NUMERIC, JSONB) FROM PUBLIC, anon, authenticated;",
    """
    DO $$
    BEGIN
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'service_role') THEN
            GRANT EXECUTE ON FUNCTION public.rpc_apply_payment_webhook(TEXT, TEXT, TEXT, TEXT, TEXT, INT, NUMERIC, JSONB) TO service_role;
        END IF;
    END $$;
    """,
]


def main() -> None:
    print("🔄 Kariyer Robotu SaaS v2.1 Faz 1 güvenlik, shortlist & entitlements migrasyonu başlatılıyor...")
    with engine.begin() as conn:
        for stmt in MIGRATION_STATEMENTS:
            conn.exec_driver_sql(stmt)

        # Mevcut owner yönetici kaydını güvenli şekilde koru/güncelle
        if OWNER_FIREBASE_UID and OWNER_EMAIL:
            conn.execute(
                text("""
                    INSERT INTO public.admin_users (firebase_uid, email, role)
                    VALUES (:uid, :email, 'owner')
                    ON CONFLICT (firebase_uid) DO UPDATE SET email = EXCLUDED.email, role = 'owner';
                """),
                {"uid": OWNER_FIREBASE_UID, "email": OWNER_EMAIL},
            )

        conn.execute(text("NOTIFY pgrst, 'reload schema';"))

        flag_val = conn.execute(text("SELECT public.rpc_public_get_career_robot_flag()")).scalar()
        shortlist_exists = conn.execute(
            text("SELECT to_regclass('public.candidate_shortlist') IS NOT NULL")
        ).scalar()
        sens_grants = conn.execute(text("""
            SELECT count(*)
            FROM information_schema.role_table_grants
            WHERE table_schema = 'public'
              AND table_name IN ('career_members', 'payment_events', 'match_feedback', 'admin_users', 'candidate_shortlist')
              AND grantee IN ('anon', 'authenticated', 'PUBLIC')
        """)).scalar()
        flag_policies = conn.execute(text("""
            SELECT policyname, qual
            FROM pg_policies
            WHERE schemaname = 'public' AND tablename = 'site_feature_flags'
        """)).fetchall()
        webhook_anon = conn.execute(text("""
            SELECT has_function_privilege(
                'anon',
                'public.rpc_apply_payment_webhook(text,text,text,text,text,integer,numeric,jsonb)',
                'EXECUTE'
            )
        """)).scalar()

        print(
            f"✅ v2.1 Migrasyon tamamlandı! career_robot={flag_val} | "
            f"shortlist_ready={shortlist_exists} | sensitive_table_grants={sens_grants} | "
            f"webhook_anon_exec={webhook_anon} | flag_policies={len(flag_policies)}"
        )


if __name__ == "__main__":
    main()
