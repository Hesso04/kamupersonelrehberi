"""
Kamu Personel Rehberi — Patron Operasyon & Sosyal Medya Birleştirme Migrasyonu (v3.0)
======================================================================================
1. public.system_settings katı RLS (0 doğrudan anon erişim)
2. Eski Streamlit otopilotunu kilitle: MANUAL_APPROVAL_REQUIRED = 'true'
3. site_feature_flags 'social_studio' ayarını güncelle (telegram_channel_publish + pik saatler)
4. 3 SECURITY DEFINER Patron RPC (public._assert_patron_admin doğrulamalı):
   - rpc_patron_settings_status  (gizli tokenları sadece maskeli özet olarak döner)
   - rpc_patron_settings_update  (Instagram/FB/Telegram/AI anahtarlarını güvenli kaydeder)
   - rpc_patron_add_manual_job   (Patron Panelinden doğrudan resmi ilan ekler)
"""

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
    "ALTER TABLE public.system_settings ENABLE ROW LEVEL SECURITY;",
    """
    DO $$
    DECLARE
        r RECORD;
    BEGIN
        FOR r IN SELECT policyname FROM pg_policies WHERE schemaname = 'public' AND tablename = 'system_settings'
        LOOP
            EXECUTE 'DROP POLICY IF EXISTS ' || quote_ident(r.policyname) || ' ON public.system_settings';
        END LOOP;
    END $$;
    """,

    """
    INSERT INTO public.system_settings (key, value, is_secret, updated_at)
    VALUES ('MANUAL_APPROVAL_REQUIRED', 'true', false, timezone('utc'::text, now()))
    ON CONFLICT (key) DO UPDATE SET value = 'true', updated_at = timezone('utc'::text, now());
    """,

    """
    UPDATE public.site_feature_flags
    SET value = COALESCE(value, '{}'::jsonb) || jsonb_build_object(
        'telegram_channel_publish', COALESCE((value ->> 'telegram_channel_publish')::boolean, true),
        'peak_hours_tsi', '["10:00", "15:00", "20:00"]'::jsonb
    ),
    updated_at = timezone('utc'::text, now())
    WHERE key = 'social_studio';
    """,

    """
    CREATE OR REPLACE FUNCTION public.rpc_patron_settings_status(
        p_id_token TEXT,
        p_admin_uid TEXT
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_secret_keys TEXT[] := ARRAY[
            'INSTAGRAM_ACCESS_TOKEN', 'FACEBOOK_ACCESS_TOKEN', 'TELEGRAM_BOT_TOKEN',
            'NVIDIA_API_KEY', 'GROQ_API_KEY'
        ];
        v_public_keys TEXT[] := ARRAY[
            'INSTAGRAM_ACCOUNT_ID', 'FACEBOOK_PAGE_ID', 'TELEGRAM_CHANNEL_ID',
            'TELEGRAM_ADMIN_CHAT_ID', 'WHATSAPP_CHANNEL_URL', 'NVIDIA_MODEL',
            'MANUAL_APPROVAL_REQUIRED'
        ];
        v_out JSONB := '{}'::jsonb;
        v_k TEXT;
        v_val TEXT;
        v_upd TIMESTAMPTZ;
        v_len INT;
        v_mask TEXT;
    BEGIN
        PERFORM public._assert_patron_admin(p_id_token, p_admin_uid);

        FOREACH v_k IN ARRAY v_secret_keys LOOP
            SELECT s.value, s.updated_at INTO v_val, v_upd
            FROM public.system_settings s WHERE s.key = v_k;

            v_len := COALESCE(length(trim(COALESCE(v_val, ''))), 0);
            IF v_len >= 10 THEN
                v_mask := left(trim(v_val), 4) || '...' || right(trim(v_val), 4);
            ELSIF v_len > 0 THEN
                v_mask := repeat('*', v_len);
            ELSE
                v_mask := '';
            END IF;

            v_out := v_out || jsonb_build_object(
                v_k, jsonb_build_object(
                    'is_secret', true,
                    'is_set', (v_len > 0),
                    'masked', v_mask,
                    'length', v_len,
                    'updated_at', v_upd
                )
            );
        END LOOP;

        FOREACH v_k IN ARRAY v_public_keys LOOP
            SELECT s.value, s.updated_at INTO v_val, v_upd
            FROM public.system_settings s WHERE s.key = v_k;

            v_out := v_out || jsonb_build_object(
                v_k, jsonb_build_object(
                    'is_secret', false,
                    'is_set', (COALESCE(length(trim(COALESCE(v_val, ''))), 0) > 0),
                    'value', COALESCE(v_val, ''),
                    'updated_at', v_upd
                )
            );
        END LOOP;

        RETURN v_out;
    END;
    $$;
    """,

    """
    CREATE OR REPLACE FUNCTION public.rpc_patron_settings_update(
        p_id_token TEXT,
        p_admin_uid TEXT,
        p_updates JSONB
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_secret_keys TEXT[] := ARRAY[
            'INSTAGRAM_ACCESS_TOKEN', 'FACEBOOK_ACCESS_TOKEN', 'TELEGRAM_BOT_TOKEN',
            'NVIDIA_API_KEY', 'GROQ_API_KEY'
        ];
        v_public_keys TEXT[] := ARRAY[
            'INSTAGRAM_ACCOUNT_ID', 'FACEBOOK_PAGE_ID', 'TELEGRAM_CHANNEL_ID',
            'TELEGRAM_ADMIN_CHAT_ID', 'WHATSAPP_CHANNEL_URL', 'NVIDIA_MODEL'
        ];
        v_k TEXT;
        v_val TEXT;
        v_updated INT := 0;
        v_now TIMESTAMPTZ := timezone('utc'::text, now());
    BEGIN
        PERFORM public._assert_patron_admin(p_id_token, p_admin_uid);

        FOREACH v_k IN ARRAY v_secret_keys LOOP
            IF p_updates ? v_k THEN
                v_val := trim(COALESCE(p_updates ->> v_k, ''));
                IF v_val <> '' THEN
                    INSERT INTO public.system_settings (key, value, is_secret, updated_at)
                    VALUES (v_k, v_val, true, v_now)
                    ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, is_secret = true, updated_at = v_now;
                    v_updated := v_updated + 1;
                END IF;
            END IF;
        END LOOP;

        FOREACH v_k IN ARRAY v_public_keys LOOP
            IF p_updates ? v_k THEN
                v_val := trim(COALESCE(p_updates ->> v_k, ''));
                INSERT INTO public.system_settings (key, value, is_secret, updated_at)
                VALUES (v_k, v_val, false, v_now)
                ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, is_secret = false, updated_at = v_now;
                v_updated := v_updated + 1;
            END IF;
        END LOOP;

        RETURN jsonb_build_object('updated_count', v_updated, 'updated_at', v_now);
    END;
    $$;
    """,

    """
    CREATE OR REPLACE FUNCTION public.rpc_patron_add_manual_job(
        p_id_token TEXT,
        p_admin_uid TEXT,
        p_job JSONB
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_now TIMESTAMPTZ := timezone('utc'::text, now());
        v_title TEXT := trim(COALESCE(p_job ->> 'title', ''));
        v_inst TEXT := trim(COALESCE(p_job ->> 'institution', ''));
        v_url TEXT := trim(COALESCE(p_job ->> 'source_url', ''));
        v_pos TEXT := trim(COALESCE(p_job ->> 'position', 'Personel Alımı'));
        v_city TEXT := trim(COALESCE(p_job ->> 'city', 'Türkiye Geneli'));
        v_edu TEXT := trim(COALESCE(p_job ->> 'education_level', 'Resmi Kılavuzda'));
        v_kpss TEXT := trim(COALESCE(p_job ->> 'kpss_requirement', 'Resmi İlanda'));
        v_quota INT := GREATEST(1, COALESCE(NULLIF(p_job ->> 'total_positions', '')::int, 1));
        v_end TIMESTAMPTZ;
        v_id BIGINT;
    BEGIN
        PERFORM public._assert_patron_admin(p_id_token, p_admin_uid);

        IF length(v_title) < 8 THEN
            RAISE EXCEPTION 'INVALID_JOB: Başlık en az 8 karakter olmalı';
        END IF;
        IF v_inst = '' THEN
            RAISE EXCEPTION 'INVALID_JOB: Kurum adı zorunlu';
        END IF;
        IF v_url !~* '^https?://' THEN
            RAISE EXCEPTION 'INVALID_JOB: Geçerli bir resmi URL (http/https) girilmeli';
        END IF;

        IF NULLIF(trim(COALESCE(p_job ->> 'application_end_date', '')), '') IS NOT NULL THEN
            v_end := (p_job ->> 'application_end_date')::timestamptz;
        ELSE
            v_end := v_now + INTERVAL '15 days';
        END IF;

        INSERT INTO public.job_announcements (
            title, institution, position, city, total_positions,
            kpss_requirement, education_level, application_end_date,
            source_name, source_url, is_verified, status, created_at, updated_at
        )
        VALUES (
            left(v_title, 340), left(v_inst, 240), left(v_pos, 290), left(v_city, 120), v_quota,
            left(v_kpss, 120), left(v_edu, 120), v_end,
            'Patron Resmi Giriş', v_url, true, 'APPROVED', v_now, v_now
        )
        RETURNING id INTO v_id;

        RETURN jsonb_build_object('id', v_id, 'title', v_title, 'institution', v_inst);
    END;
    $$;
    """,

    "GRANT EXECUTE ON FUNCTION public.rpc_patron_settings_status(TEXT, TEXT) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_patron_settings_update(TEXT, TEXT, JSONB) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_patron_add_manual_job(TEXT, TEXT, JSONB) TO anon, authenticated;",
    "NOTIFY pgrst, 'reload schema';",
]


def main() -> None:
    with engine.begin() as conn:
        for stmt in STATEMENTS:
            conn.exec_driver_sql(stmt)

        pol_cnt = conn.execute(text(
            "SELECT count(*) FROM pg_policies WHERE schemaname='public' AND tablename='system_settings'"
        )).scalar()
        man_mode = conn.execute(text(
            "SELECT value FROM public.system_settings WHERE key='MANUAL_APPROVAL_REQUIRED'"
        )).scalar()
        print(f"✅ system_settings RLS policies={pol_cnt} | MANUAL_APPROVAL_REQUIRED={man_mode}")


if __name__ == "__main__":
    main()
