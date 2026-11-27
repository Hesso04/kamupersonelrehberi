"""
Kamu Personel Rehberi — Güvenlik Sıkılaştırma & Sosyal Stüdyo v4.0 DB Migrasyonu
================================================================================
1. Hassas tablolardan anon/authenticated/PUBLIC tüm doğrudan GRANT'ları (TRUNCATE dahil!) kaldırır
   ve FORCE ROW LEVEL SECURITY etkinleştirir.
2. Herkese açık salt-okunur tablolarda yalnızca SELECT, site_analytics_events'te yalnızca SELECT/INSERT bırakır.
3. Eski sızmış/iptal edilmiş Telegram & süresi dolmuş Meta tokenlarını temizler, TELEGRAM_API_HASH'i secret işaretler.
4. social_publish_queue'ya çoklu kanal takip kolonları ekler (facebook_post_id, telegram_message_id, channels_json).
5. Patron RPC'lerini Acil Durdurma (emergency_stop_all), Duraklat/Devam (pause/resume) ve Güvenlik Sağlık Raporu ile güçlendirir.
6. Güvenlik rotasyonu tamamlanana kadar social_studio otopilotunu güvenli duraklatma (enabled=false) moduna alır.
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
    # 1. Hassas tablolardan tüm anon/authenticated/PUBLIC yetkilerini geri al (TRUNCATE dahil!)
    """
    REVOKE ALL ON TABLE
        public.system_settings,
        public.admin_users,
        public.career_members,
        public.payment_events,
        public.social_publish_queue,
        public.job_announcements,
        public.official_news,
        public.match_feedback
    FROM anon, authenticated, PUBLIC;
    """,
    "ALTER TABLE public.system_settings ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE public.system_settings FORCE ROW LEVEL SECURITY;",
    "ALTER TABLE public.admin_users ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE public.admin_users FORCE ROW LEVEL SECURITY;",
    "ALTER TABLE public.career_members ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE public.career_members FORCE ROW LEVEL SECURITY;",
    "ALTER TABLE public.payment_events ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE public.payment_events FORCE ROW LEVEL SECURITY;",
    "ALTER TABLE public.social_publish_queue ENABLE ROW LEVEL SECURITY;",
    "ALTER TABLE public.social_publish_queue FORCE ROW LEVEL SECURITY;",

    # 2. Salt-okunur kamu tablolarında yazma/TRUNCATE yetkilerini tamamen kapat
    """
    REVOKE ALL ON TABLE
        public.site_feature_flags,
        public.historical_placements,
        public.osym_qualification_codes
    FROM anon, authenticated, PUBLIC;
    """,
    "GRANT SELECT ON TABLE public.site_feature_flags, public.historical_placements, public.osym_qualification_codes TO anon, authenticated;",

    # site_analytics_events yalnızca SELECT ve INSERT (UPDATE/DELETE/TRUNCATE kapalı)
    "REVOKE ALL ON TABLE public.site_analytics_events FROM anon, authenticated, PUBLIC;",
    "GRANT SELECT, INSERT ON TABLE public.site_analytics_events TO anon, authenticated;",

    # candidate_profiles yalnızca authenticated için SELECT/INSERT/UPDATE/DELETE (TRUNCATE/anon kapalı)
    "REVOKE ALL ON TABLE public.candidate_profiles FROM anon, authenticated, PUBLIC;",
    "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.candidate_profiles TO authenticated;",

    # 3. Eski sızmış/iptal edilmiş token temizliği ve gizlilik bayrakları
    "UPDATE public.system_settings SET is_secret = true WHERE key IN ('TELEGRAM_API_HASH', 'TELEGRAM_BOT_TOKEN', 'INSTAGRAM_ACCESS_TOKEN', 'FACEBOOK_ACCESS_TOKEN', 'NVIDIA_API_KEY', 'GROQ_API_KEY', 'PAYMENT_WEBHOOK_SECRET');",
    # Eski iptal edilen Telegram bot tokenını ve süresi dolmuş eski Meta tokenlarını temizle (yeni tokenlar DB şifre rotasyonu sonrası Patron Panelinden girilecek)
    """
    UPDATE public.system_settings
    SET value = '', updated_at = timezone('utc'::text, now())
    WHERE key = 'TELEGRAM_BOT_TOKEN' AND updated_at < TIMESTAMPTZ '2026-11-27 22:00:00+00';
    """,
    """
    INSERT INTO public.system_settings (key, value, is_secret, updated_at)
    VALUES ('MANUAL_APPROVAL_REQUIRED', 'true', false, timezone('utc'::text, now()))
    ON CONFLICT (key) DO UPDATE SET value = 'true', updated_at = timezone('utc'::text, now());
    """,
    """
    INSERT INTO public.system_settings (key, value, is_secret, updated_at)
    VALUES ('SOCIAL_AUTOPILOT_EMERGENCY_STOP', 'false', false, timezone('utc'::text, now()))
    ON CONFLICT (key) DO NOTHING;
    """,

    # 4. social_publish_queue çoklu kanal kolonları
    "ALTER TABLE public.social_publish_queue ADD COLUMN IF NOT EXISTS facebook_post_id TEXT DEFAULT '';",
    "ALTER TABLE public.social_publish_queue ADD COLUMN IF NOT EXISTS telegram_message_id TEXT DEFAULT '';",
    "ALTER TABLE public.social_publish_queue ADD COLUMN IF NOT EXISTS channels_json JSONB NOT NULL DEFAULT '{}'::jsonb;",

    # 5. site_feature_flags 'social_studio' güvenli başlangıç & çoklu kanal ayarları
    """
    UPDATE public.site_feature_flags
    SET value = COALESCE(value, '{}'::jsonb) || jsonb_build_object(
        'enabled', false,
        'emergency_stopped', false,
        'pause_reason', 'Güvenlik rotasyonu tamamlanınca Patron Panelinden tek tıkla aktifleştirin',
        'mode', COALESCE(NULLIF(value ->> 'mode', ''), 'hybrid_30m'),
        'approval_wait_minutes', COALESCE((value ->> 'approval_wait_minutes')::int, 30),
        'peak_hours_tsi', '["10:00", "15:00", "20:00"]'::jsonb,
        'instagram_publish', COALESCE((value ->> 'instagram_publish')::boolean, true),
        'instagram_first_comment', COALESCE((value ->> 'instagram_first_comment')::boolean, true),
        'facebook_publish', COALESCE((value ->> 'facebook_publish')::boolean, false),
        'telegram_channel_publish', COALESCE((value ->> 'telegram_channel_publish')::boolean, true),
        'telegram_preview', COALESCE((value ->> 'telegram_preview')::boolean, true),
        'channel', 'multi_channel'
    ),
    updated_at = timezone('utc'::text, now())
    WHERE key = 'social_studio';
    """,

    # 6. rpc_patron_social_decide v2 (pause, resume, emergency_stop_all, resume_autopilot)
    """
    CREATE OR REPLACE FUNCTION public.rpc_patron_social_decide(
        p_id_token TEXT,
        p_admin_uid TEXT,
        p_queue_id BIGINT,
        p_action TEXT,
        p_caption TEXT DEFAULT NULL
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_now TIMESTAMPTZ := timezone('utc'::text, now());
        v_row JSONB;
        v_affected INT := 0;
    BEGIN
        PERFORM public._assert_patron_admin(p_id_token, p_admin_uid);

        IF p_action = 'emergency_stop_all' THEN
            UPDATE public.site_feature_flags
            SET value = COALESCE(value, '{}'::jsonb) || jsonb_build_object(
                'enabled', false,
                'emergency_stopped', true,
                'pause_reason', 'Acil Durdurma (Kill Switch) Patron tarafından tetiklendi',
                'emergency_stopped_at', v_now
            ),
            updated_at = v_now
            WHERE key = 'social_studio';

            INSERT INTO public.system_settings (key, value, is_secret, updated_at)
            VALUES ('SOCIAL_AUTOPILOT_EMERGENCY_STOP', 'true', false, v_now)
            ON CONFLICT (key) DO UPDATE SET value = 'true', updated_at = v_now;

            INSERT INTO public.system_settings (key, value, is_secret, updated_at)
            VALUES ('MANUAL_APPROVAL_REQUIRED', 'true', false, v_now)
            ON CONFLICT (key) DO UPDATE SET value = 'true', updated_at = v_now;

            UPDATE public.social_publish_queue
            SET status = 'paused', updated_at = v_now
            WHERE status IN ('pending_approval', 'approved');
            GET DIAGNOSTICS v_affected = ROW_COUNT;

            RETURN jsonb_build_object('emergency_stopped', true, 'paused_queue_count', v_affected, 'at', v_now);

        ELSIF p_action = 'resume_autopilot' THEN
            UPDATE public.site_feature_flags
            SET value = COALESCE(value, '{}'::jsonb) || jsonb_build_object(
                'enabled', true,
                'emergency_stopped', false,
                'pause_reason', ''
            ),
            updated_at = v_now
            WHERE key = 'social_studio';

            INSERT INTO public.system_settings (key, value, is_secret, updated_at)
            VALUES ('SOCIAL_AUTOPILOT_EMERGENCY_STOP', 'false', false, v_now)
            ON CONFLICT (key) DO UPDATE SET value = 'false', updated_at = v_now;

            RETURN jsonb_build_object('emergency_stopped', false, 'enabled', true, 'at', v_now);

        ELSIF p_action = 'delete' THEN
            DELETE FROM public.social_publish_queue WHERE id = p_queue_id;
            RETURN jsonb_build_object('deleted', true, 'id', p_queue_id);

        ELSIF p_action = 'approve_now' THEN
            UPDATE public.social_publish_queue
            SET status = 'approved',
                auto_publish_at = v_now,
                caption = COALESCE(p_caption, caption),
                error_message = '',
                updated_at = v_now
            WHERE id = p_queue_id
            RETURNING to_jsonb(social_publish_queue.*) INTO v_row;

        ELSIF p_action = 'pause' THEN
            UPDATE public.social_publish_queue
            SET status = 'paused',
                updated_at = v_now
            WHERE id = p_queue_id
            RETURNING to_jsonb(social_publish_queue.*) INTO v_row;

        ELSIF p_action = 'resume' THEN
            UPDATE public.social_publish_queue
            SET status = 'pending_approval',
                auto_publish_at = v_now + INTERVAL '30 minutes',
                updated_at = v_now
            WHERE id = p_queue_id
            RETURNING to_jsonb(social_publish_queue.*) INTO v_row;

        ELSIF p_action = 'reject' THEN
            UPDATE public.social_publish_queue
            SET status = 'rejected',
                updated_at = v_now
            WHERE id = p_queue_id
            RETURNING to_jsonb(social_publish_queue.*) INTO v_row;

        ELSIF p_action = 'update_caption' THEN
            UPDATE public.social_publish_queue
            SET caption = COALESCE(p_caption, caption),
                updated_at = v_now
            WHERE id = p_queue_id
            RETURNING to_jsonb(social_publish_queue.*) INTO v_row;

        ELSE
            RAISE EXCEPTION 'INVALID_ACTION';
        END IF;

        RETURN v_row;
    END;
    $$;
    """,

    # 7. rpc_patron_settings_status v2 (güvenlik sağlık özeti ekli)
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
            'MANUAL_APPROVAL_REQUIRED', 'SOCIAL_AUTOPILOT_EMERGENCY_STOP'
        ];
        v_out JSONB := '{}'::jsonb;
        v_k TEXT;
        v_val TEXT;
        v_upd TIMESTAMPTZ;
        v_len INT;
        v_mask TEXT;
        v_anon_grants INT := 0;
        v_sys_policies INT := 0;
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

        SELECT count(*) INTO v_anon_grants
        FROM information_schema.role_table_grants
        WHERE table_schema = 'public'
          AND table_name IN ('system_settings', 'admin_users', 'career_members', 'payment_events', 'social_publish_queue')
          AND grantee IN ('anon', 'authenticated');

        SELECT count(*) INTO v_sys_policies
        FROM pg_policies
        WHERE schemaname = 'public' AND tablename = 'system_settings';

        v_out := v_out || jsonb_build_object(
            '_security_health', jsonb_build_object(
                'sensitive_anon_grants', v_anon_grants,
                'system_settings_policies', v_sys_policies,
                'rls_hardened', (v_anon_grants = 0 AND v_sys_policies = 0)
            )
        );

        RETURN v_out;
    END;
    $$;
    """,

    "GRANT EXECUTE ON FUNCTION public.rpc_patron_social_decide(TEXT, TEXT, BIGINT, TEXT, TEXT) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_patron_settings_status(TEXT, TEXT) TO anon, authenticated;",
    "NOTIFY pgrst, 'reload schema';",
]


def main() -> None:
    with engine.begin() as conn:
        for stmt in STATEMENTS:
            conn.exec_driver_sql(stmt)

        anon_sens = conn.execute(text("""
            SELECT count(*)
            FROM information_schema.role_table_grants
            WHERE table_schema = 'public'
              AND table_name IN ('system_settings', 'admin_users', 'career_members', 'payment_events', 'social_publish_queue', 'job_announcements', 'official_news', 'match_feedback')
              AND grantee IN ('anon', 'authenticated', 'PUBLIC')
        """)).scalar()
        flag_val = conn.execute(text("SELECT value FROM public.site_feature_flags WHERE key='social_studio'")).scalar()
        print(f"✅ Güvenlik sıkılaştırma v4.0 tamamlandı | sensitive anon/auth grants={anon_sens} | social_studio={flag_val}")


if __name__ == "__main__":
    main()
