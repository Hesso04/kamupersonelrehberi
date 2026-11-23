"""
Kamu Personel Rehberi — Kariyer Robotu SaaS v2.0 Güvenlik, KVKK, Abonelik & RPC Migrasyonu
===========================================================================================
1. public.admin_users: Firebase Auth tabanlı yönetici izin listesi (sabit parola hash'i yok)
2. public.career_members: KVKK onay zaman damgası, abonelik (plan_tier), kota, bildirim, davet & çoklu sınav sütunları
3. public.payment_events: Shopier/PayTR idempotent webhook işlem günlüğü
4. public.match_feedback: Adayların eşleşme hata geri bildirimleri
5. Katı RLS: Doğrudan anon tablo okuma/yazma/silme KAPALI; yalnız SECURITY DEFINER RPC katmanı açık
6. PostgreSQL SECURITY DEFINER RPC'ler (Firebase ID Token claim + admin_users doğrulamalı)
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

OWNER_FIREBASE_UID = "LHvfFB1GqPQ9fDzhUeRycch4Q0G2"
OWNER_EMAIL = "omerbedirhano@gmail.com"

MIGRATION_STATEMENTS = [
    "CREATE EXTENSION IF NOT EXISTS pgcrypto;",

    # 1. Admin İzin Listesi Tablosu
    """
    CREATE TABLE IF NOT EXISTS public.admin_users (
        firebase_uid TEXT PRIMARY KEY,
        email TEXT UNIQUE NOT NULL,
        role TEXT NOT NULL DEFAULT 'owner',
        created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
    );
    """,
    "ALTER TABLE public.admin_users ENABLE ROW LEVEL SECURITY;",
    'DROP POLICY IF EXISTS "No direct access admin_users" ON public.admin_users;',

    # 2. career_members Genişletme
    "ALTER TABLE public.career_members ADD COLUMN IF NOT EXISTS consent_accepted_at TIMESTAMPTZ NULL;",
    "ALTER TABLE public.career_members ADD COLUMN IF NOT EXISTS consent_version TEXT DEFAULT 'v1.0';",
    "ALTER TABLE public.career_members ADD COLUMN IF NOT EXISTS plan_tier TEXT NOT NULL DEFAULT 'free';",
    "ALTER TABLE public.career_members ADD COLUMN IF NOT EXISTS plan_started_at TIMESTAMPTZ NULL;",
    "ALTER TABLE public.career_members ADD COLUMN IF NOT EXISTS plan_expires_at TIMESTAMPTZ NULL;",
    "ALTER TABLE public.career_members ADD COLUMN IF NOT EXISTS payment_provider_ref TEXT DEFAULT '';",
    "ALTER TABLE public.career_members ADD COLUMN IF NOT EXISTS ai_chat_quota INT NOT NULL DEFAULT 15;",
    "ALTER TABLE public.career_members ADD COLUMN IF NOT EXISTS ai_chat_used INT NOT NULL DEFAULT 0;",
    "ALTER TABLE public.career_members ADD COLUMN IF NOT EXISTS last_quota_reset TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now());",
    "ALTER TABLE public.career_members ADD COLUMN IF NOT EXISTS telegram_chat_id TEXT DEFAULT '';",
    """ALTER TABLE public.career_members ADD COLUMN IF NOT EXISTS notification_preferences JSONB NOT NULL DEFAULT '{"instant_high_match":true,"weekly_digest":true,"kpss_expiry_reminder":true}'::jsonb;""",
    "ALTER TABLE public.career_members ADD COLUMN IF NOT EXISTS referral_code TEXT;",
    "ALTER TABLE public.career_members ADD COLUMN IF NOT EXISTS referred_by TEXT DEFAULT '';",
    "ALTER TABLE public.career_members ADD COLUMN IF NOT EXISTS exam_profiles JSONB NOT NULL DEFAULT '{}'::jsonb;",
    """
    UPDATE public.career_members
    SET referral_code = 'KPR-' || upper(encode(extensions.gen_random_bytes(3), 'hex'))
    WHERE referral_code IS NULL OR referral_code = '';
    """,
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_career_members_referral ON public.career_members(referral_code);",
    "CREATE INDEX IF NOT EXISTS idx_career_members_plan ON public.career_members(plan_tier);",

    # 3. payment_events & match_feedback Tabloları
    """
    CREATE TABLE IF NOT EXISTS public.payment_events (
        id BIGSERIAL PRIMARY KEY,
        provider TEXT NOT NULL,
        external_ref TEXT UNIQUE NOT NULL,
        firebase_uid TEXT NOT NULL,
        plan_tier TEXT NOT NULL,
        amount_try NUMERIC(10,2) DEFAULT 0,
        duration_days INT DEFAULT 30,
        status TEXT NOT NULL DEFAULT 'paid',
        raw_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
        created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_payment_events_uid ON public.payment_events(firebase_uid);",
    "ALTER TABLE public.payment_events ENABLE ROW LEVEL SECURITY;",

    """
    CREATE TABLE IF NOT EXISTS public.match_feedback (
        id BIGSERIAL PRIMARY KEY,
        job_id TEXT NOT NULL,
        job_title TEXT DEFAULT '',
        reporter_uid TEXT DEFAULT 'guest',
        reason TEXT NOT NULL,
        note TEXT DEFAULT '',
        status TEXT NOT NULL DEFAULT 'open',
        admin_note TEXT DEFAULT '',
        created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_match_feedback_status ON public.match_feedback(status);",
    "ALTER TABLE public.match_feedback ENABLE ROW LEVEL SECURITY;",

    # 4. Katı RLS: Doğrudan anon erişimi KAPAT!
    'DROP POLICY IF EXISTS "Career members access" ON public.career_members;',
    'DROP POLICY IF EXISTS "Admin upsert site_feature_flags" ON public.site_feature_flags;',
    'DROP POLICY IF EXISTS "Public read site_feature_flags" ON public.site_feature_flags;',
    'CREATE POLICY "Public read site_feature_flags" ON public.site_feature_flags FOR SELECT TO anon, authenticated USING (true);',

    # 5. site_feature_flags içindeki career_robot kaydına paywall_enabled & checkout_url ekle (enabled değerini BOZMADAN!)
    """
    UPDATE public.site_feature_flags
    SET value = jsonb_build_object(
        'enabled', COALESCE((value->>'enabled')::boolean, false),
        'allow_guest', COALESCE((value->>'allow_guest')::boolean, true),
        'require_email_verification', COALESCE((value->>'require_email_verification')::boolean, false),
        'paywall_enabled', COALESCE((value->>'paywall_enabled')::boolean, false),
        'checkout_url', COALESCE(value->>'checkout_url', ''),
        'maintenance_message', COALESCE(value->>'maintenance_message', 'Kamu Atama ve Kariyer Rehber Robotu şu anda geliştirme ve test aşamasındadır. Tamamlandığında burada aktif edilecektir.')
    ),
    updated_at = timezone('utc'::text, now())
    WHERE key = 'career_robot';
    """,

    # 6. Helper: Firebase ID Token Claim Doğrulayıcı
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
        v_jwt_sub TEXT;
        v_parts TEXT[];
        v_b64 TEXT;
        v_claims JSONB;
        v_exp BIGINT;
    BEGIN
        -- Supabase Third-Party Auth aktifse auth.jwt() doğrudan kullanılabilir
        BEGIN
            v_jwt_sub := NULLIF(auth.jwt() ->> 'sub', '');
            IF v_jwt_sub IS NOT NULL AND v_jwt_sub = p_expected_uid THEN
                RETURN auth.jwt();
            END IF;
        EXCEPTION WHEN OTHERS THEN
            v_jwt_sub := NULL;
        END;

        IF p_id_token IS NULL OR length(trim(p_id_token)) < 20 THEN
            RAISE EXCEPTION 'UNAUTHORIZED_TOKEN: Missing Firebase ID token';
        END IF;

        v_parts := string_to_array(trim(p_id_token), '.');
        IF array_length(v_parts, 1) IS DISTINCT FROM 3 THEN
            RAISE EXCEPTION 'UNAUTHORIZED_TOKEN: Invalid JWT structure';
        END IF;

        v_b64 := replace(replace(v_parts[2], '-', '+'), '_', '/');
        v_b64 := v_b64 || repeat('=', mod(4 - mod(length(v_b64), 4), 4));
        v_claims := convert_from(decode(v_b64, 'base64'), 'UTF8')::jsonb;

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
        IF v_exp <= extract(epoch from now())::bigint THEN
            RAISE EXCEPTION 'UNAUTHORIZED_TOKEN: Token expired';
        END IF;

        RETURN v_claims;
    END;
    $$;
    """,

    # 7. Helper: Firebase Yönetici Doğrulayıcı (public.admin_users + email_verified)
    """
    CREATE OR REPLACE FUNCTION public._assert_patron_admin(
        p_id_token TEXT,
        p_admin_uid TEXT
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_claims JSONB;
        v_email TEXT;
        v_is_admin BOOLEAN;
    BEGIN
        v_claims := public._verify_firebase_token_claims(p_id_token, p_admin_uid);
        v_email := lower(COALESCE(v_claims ->> 'email', ''));

        IF COALESCE((v_claims ->> 'email_verified')::boolean, false) IS NOT TRUE THEN
            RAISE EXCEPTION 'FORBIDDEN_ADMIN: Admin email must be verified';
        END IF;

        SELECT EXISTS (
            SELECT 1 FROM public.admin_users
            WHERE firebase_uid = p_admin_uid
               OR (v_email <> '' AND lower(email) = v_email)
        ) INTO v_is_admin;

        IF NOT v_is_admin THEN
            RAISE EXCEPTION 'FORBIDDEN_ADMIN: Account is not authorized as administrator';
        END IF;

        RETURN v_claims;
    END;
    $$;
    """,

    # 8. ÜYE RPC: Kendi profilini güvenli oku
    """
    CREATE OR REPLACE FUNCTION public.rpc_member_get_self(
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
        v_row JSONB;
    BEGIN
        v_claims := public._verify_firebase_token_claims(p_id_token, p_firebase_uid);
        SELECT to_jsonb(m) INTO v_row
        FROM public.career_members m
        WHERE m.firebase_uid = p_firebase_uid;

        RETURN v_row;
    END;
    $$;
    """,

    # 9. ÜYE RPC: Kendi profilini güvenli kaydet (Yetki alanlarını asla değiştirmez!)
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
        v_now TIMESTAMPTZ := timezone('utc'::text, now());
        v_email TEXT;
        v_verified BOOLEAN;
        v_ref_code TEXT;
        v_row JSONB;
        v_consent TIMESTAMPTZ;
    BEGIN
        v_claims := public._verify_firebase_token_claims(p_id_token, p_firebase_uid);
        v_email := COALESCE(NULLIF(v_claims ->> 'email', ''), NULLIF(p_payload ->> 'email', ''), '');
        v_verified := COALESCE((v_claims ->> 'email_verified')::boolean, (p_payload ->> 'email_verified')::boolean, false);
        v_ref_code := 'KPR-' || upper(encode(extensions.gen_random_bytes(3), 'hex'));

        IF NULLIF(p_payload ->> 'consent_accepted_at', '') IS NOT NULL THEN
            v_consent := (p_payload ->> 'consent_accepted_at')::timestamptz;
        ELSE
            v_consent := NULL;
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
            COALESCE(p_payload ->> 'full_name', v_claims ->> 'name', ''),
            COALESCE(p_payload ->> 'photo_url', v_claims ->> 'picture', ''),
            COALESCE(p_payload ->> 'auth_provider', 'password'),
            v_verified,
            COALESCE(p_payload ->> 'education_level', 'lisans'),
            COALESCE(p_payload ->> 'graduation_status', 'mezun'),
            COALESCE(p_payload ->> 'department_text', ''),
            COALESCE(p_payload -> 'dept_osym_codes', '[]'::jsonb),
            COALESCE(p_payload -> 'kpss_scores', '{}'::jsonb),
            COALESCE(p_payload ->> 'kpss_exam_date', ''),
            CASE WHEN NULLIF(p_payload ->> 'yds_score', '') IS NOT NULL THEN (p_payload ->> 'yds_score')::numeric ELSE NULL END,
            COALESCE(p_payload -> 'cert_osym_codes', '[]'::jsonb),
            COALESCE((p_payload ->> 'onboarding_completed')::boolean, false),
            COALESCE(p_payload -> 'profile_json', '{}'::jsonb),
            v_consent,
            COALESCE(p_payload ->> 'consent_version', 'v1.0'),
            COALESCE(p_payload ->> 'telegram_chat_id', ''),
            COALESCE(p_payload -> 'notification_preferences', '{"instant_high_match":true,"weekly_digest":true,"kpss_expiry_reminder":true}'::jsonb),
            v_ref_code,
            COALESCE(p_payload ->> 'referred_by', ''),
            COALESCE(p_payload -> 'exam_profiles', '{}'::jsonb),
            v_now,
            v_now
        )
        ON CONFLICT (firebase_uid) DO UPDATE SET
            email = EXCLUDED.email,
            full_name = COALESCE(NULLIF(EXCLUDED.full_name, ''), career_members.full_name),
            photo_url = COALESCE(NULLIF(EXCLUDED.photo_url, ''), career_members.photo_url),
            auth_provider = COALESCE(NULLIF(EXCLUDED.auth_provider, ''), career_members.auth_provider),
            email_verified = EXCLUDED.email_verified,
            education_level = EXCLUDED.education_level,
            graduation_status = EXCLUDED.graduation_status,
            department_text = EXCLUDED.department_text,
            dept_osym_codes = EXCLUDED.dept_osym_codes,
            kpss_scores = EXCLUDED.kpss_scores,
            kpss_exam_date = EXCLUDED.kpss_exam_date,
            yds_score = EXCLUDED.yds_score,
            cert_osym_codes = EXCLUDED.cert_osym_codes,
            onboarding_completed = EXCLUDED.onboarding_completed,
            profile_json = EXCLUDED.profile_json,
            consent_accepted_at = COALESCE(career_members.consent_accepted_at, EXCLUDED.consent_accepted_at),
            consent_version = COALESCE(NULLIF(EXCLUDED.consent_version, ''), career_members.consent_version),
            telegram_chat_id = COALESCE(p_payload ->> 'telegram_chat_id', career_members.telegram_chat_id),
            notification_preferences = COALESCE(p_payload -> 'notification_preferences', career_members.notification_preferences),
            referred_by = CASE WHEN COALESCE(career_members.referred_by, '') = '' THEN EXCLUDED.referred_by ELSE career_members.referred_by END,
            exam_profiles = COALESCE(p_payload -> 'exam_profiles', career_members.exam_profiles),
            last_login_at = v_now,
            updated_at = v_now
            -- GÜVENLİK: is_blocked, block_reason, plan_tier, plan_started_at, plan_expires_at,
            -- payment_provider_ref, ai_chat_quota ve ai_chat_used burada KESİNLİKLE güncellenmez!
        RETURNING to_jsonb(career_members.*) INTO v_row;

        RETURN v_row;
    END;
    $$;
    """,

    # 10. ÜYE RPC: KVKK Kalıcı Hesap & Veri Silme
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
        DELETE FROM public.career_members WHERE firebase_uid = p_firebase_uid;
        RETURN jsonb_build_object('deleted', true, 'firebase_uid', p_firebase_uid);
    END;
    $$;
    """,

    # 11. ÜYE RPC: AI Danışman Kota Kontrol & Tüketim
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
    BEGIN
        v_claims := public._verify_firebase_token_claims(p_id_token, p_firebase_uid);
        SELECT COALESCE((value ->> 'paywall_enabled')::boolean, false) INTO v_paywall
        FROM public.site_feature_flags WHERE key = 'career_robot';

        SELECT * INTO v_rec FROM public.career_members WHERE firebase_uid = p_firebase_uid;
        IF NOT FOUND THEN
            RETURN jsonb_build_object('allowed', true, 'remaining', 15, 'plan_tier', 'free');
        END IF;

        IF v_rec.is_blocked THEN
            RAISE EXCEPTION 'ACCOUNT_BLOCKED';
        END IF;

        IF v_rec.last_quota_reset < (v_now - interval '30 days') THEN
            UPDATE public.career_members
            SET ai_chat_used = 0, last_quota_reset = v_now
            WHERE firebase_uid = p_firebase_uid
            RETURNING * INTO v_rec;
        END IF;

        v_tier := v_rec.plan_tier;
        IF v_tier <> 'free' AND v_rec.plan_expires_at IS NOT NULL AND v_rec.plan_expires_at < v_now THEN
            v_tier := 'free';
        END IF;

        IF v_paywall AND v_tier = 'free' AND v_rec.ai_chat_used >= v_rec.ai_chat_quota THEN
            RETURN jsonb_build_object(
                'allowed', false,
                'plan_tier', v_tier,
                'used', v_rec.ai_chat_used,
                'quota', v_rec.ai_chat_quota,
                'remaining', 0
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
            'quota', v_rec.ai_chat_quota,
            'remaining', GREATEST(0, v_rec.ai_chat_quota - v_rec.ai_chat_used)
        );
    END;
    $$;
    """,

    # 12. ÜYE / MİSAFİR RPC: Eşleşme Hata Geri Bildirimi
    """
    CREATE OR REPLACE FUNCTION public.rpc_submit_match_feedback(
        p_job_id TEXT,
        p_job_title TEXT,
        p_reason TEXT,
        p_note TEXT DEFAULT '',
        p_firebase_uid TEXT DEFAULT NULL,
        p_id_token TEXT DEFAULT NULL
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_uid TEXT := 'guest';
        v_claims JSONB;
        v_id BIGINT;
    BEGIN
        IF NULLIF(trim(COALESCE(p_firebase_uid, '')), '') IS NOT NULL AND NULLIF(trim(COALESCE(p_id_token, '')), '') IS NOT NULL THEN
            v_claims := public._verify_firebase_token_claims(p_id_token, p_firebase_uid);
            v_uid := p_firebase_uid;
        END IF;

        INSERT INTO public.match_feedback (job_id, job_title, reporter_uid, reason, note)
        VALUES (
            left(COALESCE(p_job_id, ''), 80),
            left(COALESCE(p_job_title, ''), 240),
            v_uid,
            left(COALESCE(p_reason, 'Diğer'), 120),
            left(COALESCE(p_note, ''), 600)
        )
        RETURNING id INTO v_id;

        RETURN jsonb_build_object('ok', true, 'id', v_id);
    END;
    $$;
    """,

    # 13. PATRON RPC'LERİ (Firebase Admin ID Token + admin_users zorunlu)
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
    BEGIN
        v_claims := public._assert_patron_admin(p_id_token, p_admin_uid);

        INSERT INTO public.site_feature_flags (key, value, updated_at)
        VALUES (p_key, p_value, v_now)
        ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, updated_at = v_now;

        RETURN jsonb_build_object('ok', true, 'key', p_key, 'value', p_value);
    END;
    $$;
    """,

    """
    CREATE OR REPLACE FUNCTION public.rpc_patron_list_members(
        p_id_token TEXT,
        p_admin_uid TEXT
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_claims JSONB;
        v_rows JSONB;
    BEGIN
        v_claims := public._assert_patron_admin(p_id_token, p_admin_uid);
        SELECT COALESCE(jsonb_agg(to_jsonb(m) ORDER BY m.last_login_at DESC), '[]'::jsonb)
        INTO v_rows
        FROM (SELECT * FROM public.career_members ORDER BY last_login_at DESC LIMIT 500) m;
        RETURN v_rows;
    END;
    $$;
    """,

    """
    CREATE OR REPLACE FUNCTION public.rpc_patron_update_member(
        p_id_token TEXT,
        p_admin_uid TEXT,
        p_target_uid TEXT,
        p_updates JSONB
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_claims JSONB;
        v_now TIMESTAMPTZ := timezone('utc'::text, now());
        v_row JSONB;
    BEGIN
        v_claims := public._assert_patron_admin(p_id_token, p_admin_uid);

        UPDATE public.career_members SET
            is_blocked = CASE WHEN p_updates ? 'is_blocked' THEN (p_updates ->> 'is_blocked')::boolean ELSE is_blocked END,
            block_reason = CASE WHEN p_updates ? 'block_reason' THEN COALESCE(p_updates ->> 'block_reason', '') ELSE block_reason END,
            plan_tier = CASE WHEN p_updates ? 'plan_tier' THEN COALESCE(p_updates ->> 'plan_tier', 'free') ELSE plan_tier END,
            plan_started_at = CASE WHEN p_updates ? 'plan_tier' AND (p_updates ->> 'plan_tier') <> 'free' THEN COALESCE(plan_started_at, v_now) ELSE plan_started_at END,
            plan_expires_at = CASE
                WHEN p_updates ? 'plan_expires_at' AND NULLIF(p_updates ->> 'plan_expires_at', '') IS NOT NULL THEN (p_updates ->> 'plan_expires_at')::timestamptz
                WHEN p_updates ? 'plan_expires_at' AND NULLIF(p_updates ->> 'plan_expires_at', '') IS NULL THEN NULL
                ELSE plan_expires_at
            END,
            ai_chat_quota = CASE WHEN p_updates ? 'ai_chat_quota' THEN COALESCE((p_updates ->> 'ai_chat_quota')::int, ai_chat_quota) ELSE ai_chat_quota END,
            updated_at = v_now
        WHERE firebase_uid = p_target_uid
        RETURNING to_jsonb(career_members.*) INTO v_row;

        IF v_row IS NULL THEN
            RAISE EXCEPTION 'NOT_FOUND: Member not found';
        END IF;
        RETURN v_row;
    END;
    $$;
    """,

    """
    CREATE OR REPLACE FUNCTION public.rpc_patron_delete_member(
        p_id_token TEXT,
        p_admin_uid TEXT,
        p_target_uid TEXT
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_claims JSONB;
    BEGIN
        v_claims := public._assert_patron_admin(p_id_token, p_admin_uid);
        DELETE FROM public.career_members WHERE firebase_uid = p_target_uid;
        RETURN jsonb_build_object('ok', true, 'deleted_uid', p_target_uid);
    END;
    $$;
    """,

    """
    CREATE OR REPLACE FUNCTION public.rpc_patron_list_feedback(
        p_id_token TEXT,
        p_admin_uid TEXT
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_claims JSONB;
        v_rows JSONB;
    BEGIN
        v_claims := public._assert_patron_admin(p_id_token, p_admin_uid);
        SELECT COALESCE(jsonb_agg(to_jsonb(f) ORDER BY f.created_at DESC), '[]'::jsonb)
        INTO v_rows
        FROM (SELECT * FROM public.match_feedback ORDER BY created_at DESC LIMIT 200) f;
        RETURN v_rows;
    END;
    $$;
    """,

    """
    CREATE OR REPLACE FUNCTION public.rpc_patron_resolve_feedback(
        p_id_token TEXT,
        p_admin_uid TEXT,
        p_feedback_id BIGINT,
        p_status TEXT,
        p_admin_note TEXT DEFAULT ''
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_claims JSONB;
        v_row JSONB;
    BEGIN
        v_claims := public._assert_patron_admin(p_id_token, p_admin_uid);
        UPDATE public.match_feedback
        SET status = COALESCE(NULLIF(p_status, ''), 'resolved'),
            admin_note = COALESCE(p_admin_note, '')
        WHERE id = p_feedback_id
        RETURNING to_jsonb(match_feedback.*) INTO v_row;
        RETURN COALESCE(v_row, jsonb_build_object('ok', false));
    END;
    $$;
    """,

    # 14. Ödeme Sağlayıcı Webhook RPC (Idempotent + Secret Doğrulamalı)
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
    BEGIN
        SELECT value INTO v_expected FROM public.system_settings WHERE key = 'PAYMENT_WEBHOOK_SECRET';
        IF COALESCE(v_expected, '') = '' OR p_webhook_secret IS DISTINCT FROM v_expected THEN
            RAISE EXCEPTION 'FORBIDDEN_WEBHOOK: Invalid payment webhook secret';
        END IF;

        INSERT INTO public.payment_events (provider, external_ref, firebase_uid, plan_tier, amount_try, duration_days, raw_payload)
        VALUES (p_provider, p_external_ref, p_firebase_uid, p_plan_tier, p_amount_try, COALESCE(p_duration_days, 30), COALESCE(p_raw_payload, '{}'::jsonb))
        ON CONFLICT (external_ref) DO NOTHING
        RETURNING id INTO v_inserted;

        IF v_inserted IS NULL THEN
            RETURN jsonb_build_object('ok', true, 'idempotent_skip', true, 'external_ref', p_external_ref);
        END IF;

        v_expires := v_now + (GREATEST(1, COALESCE(p_duration_days, 30)) || ' days')::interval;
        v_quota := CASE WHEN p_plan_tier = 'vip' THEN 9999 WHEN p_plan_tier = 'pro' THEN 500 ELSE 15 END;

        UPDATE public.career_members SET
            plan_tier = p_plan_tier,
            plan_started_at = v_now,
            plan_expires_at = v_expires,
            payment_provider_ref = p_provider || ':' || p_external_ref,
            ai_chat_quota = v_quota,
            updated_at = v_now
        WHERE firebase_uid = p_firebase_uid;

        RETURN jsonb_build_object(
            'ok', true,
            'event_id', v_inserted,
            'firebase_uid', p_firebase_uid,
            'plan_tier', p_plan_tier,
            'plan_expires_at', v_expires
        );
    END;
    $$;
    """,

    # 15. Yetkiler (RPC'lere EXECUTE izni + direct tablolardan anon yazma/okuma tamamen iptal)
    "REVOKE ALL ON FUNCTION public._verify_firebase_token_claims(TEXT, TEXT) FROM PUBLIC;",
    "REVOKE ALL ON FUNCTION public._assert_patron_admin(TEXT, TEXT) FROM PUBLIC;",
    "GRANT EXECUTE ON FUNCTION public.rpc_member_get_self(TEXT, TEXT) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_member_upsert_self(TEXT, TEXT, JSONB) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_member_delete_self(TEXT, TEXT) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_member_consume_ai_quota(TEXT, TEXT) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_submit_match_feedback(TEXT, TEXT, TEXT, TEXT, TEXT, TEXT) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_patron_set_flag(TEXT, TEXT, TEXT, JSONB) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_patron_list_members(TEXT, TEXT) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_patron_update_member(TEXT, TEXT, TEXT, JSONB) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_patron_delete_member(TEXT, TEXT, TEXT) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_patron_list_feedback(TEXT, TEXT) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_patron_resolve_feedback(TEXT, TEXT, BIGINT, TEXT, TEXT) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_apply_payment_webhook(TEXT, TEXT, TEXT, TEXT, TEXT, INT, NUMERIC, JSONB) TO anon, authenticated;",
]


def main() -> None:
    print("🔄 Kariyer Robotu SaaS v2.0 güvenlik, KVKK, abonelik ve RPC migrasyonu başlatılıyor...")
    with engine.begin() as conn:
        for stmt in MIGRATION_STATEMENTS:
            conn.exec_driver_sql(stmt)

        # Sahip yönetici hesabını public.admin_users tablosuna seed et
        conn.execute(
            text("""
                INSERT INTO public.admin_users (firebase_uid, email, role)
                VALUES (:uid, :email, 'owner')
                ON CONFLICT (firebase_uid) DO UPDATE SET email = EXCLUDED.email, role = 'owner';
            """),
            {"uid": OWNER_FIREBASE_UID, "email": OWNER_EMAIL},
        )

        # Ödeme webhook secret yoksa kriptografik rastgele üretip system_settings'e ekle
        conn.execute(
            text("""
                INSERT INTO public.system_settings (key, value, description, is_secret)
                VALUES (
                    'PAYMENT_WEBHOOK_SECRET',
                    encode(extensions.gen_random_bytes(24), 'hex'),
                    'Shopier/PayTR ödeme webhook doğrulama gizli anahtarı',
                    true
                )
                ON CONFLICT (key) DO NOTHING;
            """)
        )

        conn.execute(text("NOTIFY pgrst, 'reload schema';"))

        flag_val = conn.execute(
            text("SELECT value FROM public.site_feature_flags WHERE key = 'career_robot'")
        ).scalar()
        admin_cnt = conn.execute(text("SELECT count(*) FROM public.admin_users")).scalar()
        pol_cnt = conn.execute(
            text("SELECT count(*) FROM pg_policies WHERE schemaname = 'public' AND tablename = 'career_members'")
        ).scalar()
        print(f"✅ Migrasyon tamamlandı! career_robot={flag_val} | admin_users={admin_cnt} | direct career_members policies={pol_cnt}")


if __name__ == "__main__":
    main()
