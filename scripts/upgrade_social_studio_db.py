"""
Kamu Personel Rehberi — Sosyal Medya Stüdyosu v2.0 Veritabanı & RPC Migrasyonu
=============================================================================
1. public.social_publish_queue tablosu (katı RLS: doğrudan anon erişim kapalı)
2. site_feature_flags içinde key='social_studio' varsayılan hibrit 30 dk ayarları
3. public._assert_patron_admin doğrulamalı 4 adet SECURITY DEFINER RPC:
   - rpc_patron_social_list
   - rpc_patron_social_enqueue
   - rpc_patron_social_decide
   - rpc_patron_social_config_set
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
    """
    CREATE TABLE IF NOT EXISTS public.social_publish_queue (
        id BIGSERIAL PRIMARY KEY,
        source_type TEXT NOT NULL DEFAULT 'job',
        source_id TEXT DEFAULT '',
        template_type TEXT NOT NULL DEFAULT 'kurumsal_ilan',
        institution_slug TEXT DEFAULT 'tc_genel',
        title TEXT NOT NULL,
        subtitle TEXT DEFAULT '',
        payload_json JSONB NOT NULL DEFAULT '{}'::jsonb,
        caption TEXT DEFAULT '',
        image_url TEXT DEFAULT '',
        algo_score INT NOT NULL DEFAULT 85,
        status TEXT NOT NULL DEFAULT 'pending_approval',
        auto_publish_at TIMESTAMPTZ NULL,
        published_at TIMESTAMPTZ NULL,
        instagram_media_id TEXT DEFAULT '',
        error_message TEXT DEFAULT '',
        created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_social_queue_status ON public.social_publish_queue(status, auto_publish_at);",
    "CREATE INDEX IF NOT EXISTS idx_social_queue_source ON public.social_publish_queue(source_type, source_id);",
    "ALTER TABLE public.social_publish_queue ENABLE ROW LEVEL SECURITY;",
    'DROP POLICY IF EXISTS "No direct anon access social_publish_queue" ON public.social_publish_queue;',

    """
    INSERT INTO public.site_feature_flags (key, value, updated_at)
    VALUES (
        'social_studio',
        '{"enabled": true, "mode": "hybrid_30m", "approval_wait_minutes": 30, "peak_hours_tsi": ["10:00", "14:30", "19:30"], "telegram_preview": true, "channel": "instagram_feed"}'::jsonb,
        timezone('utc'::text, now())
    )
    ON CONFLICT (key) DO NOTHING;
    """,

    """
    CREATE OR REPLACE FUNCTION public.rpc_patron_social_list(
        p_id_token TEXT,
        p_admin_uid TEXT,
        p_limit INT DEFAULT 30
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_rows JSONB;
        v_cfg JSONB;
    BEGIN
        PERFORM public._assert_patron_admin(p_id_token, p_admin_uid);

        SELECT COALESCE(jsonb_agg(to_jsonb(q) ORDER BY q.created_at DESC), '[]'::jsonb)
        INTO v_rows
        FROM (
            SELECT * FROM public.social_publish_queue
            ORDER BY created_at DESC
            LIMIT GREATEST(1, LEAST(COALESCE(p_limit, 30), 100))
        ) q;

        SELECT value INTO v_cfg
        FROM public.site_feature_flags
        WHERE key = 'social_studio';

        RETURN jsonb_build_object(
            'queue', COALESCE(v_rows, '[]'::jsonb),
            'config', COALESCE(v_cfg, '{}'::jsonb)
        );
    END;
    $$;
    """,

    """
    CREATE OR REPLACE FUNCTION public.rpc_patron_social_enqueue(
        p_id_token TEXT,
        p_admin_uid TEXT,
        p_item JSONB
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_now TIMESTAMPTZ := timezone('utc'::text, now());
        v_wait INT := COALESCE((p_item ->> 'wait_minutes')::int, 30);
        v_status TEXT := COALESCE(NULLIF(p_item ->> 'status', ''), 'pending_approval');
        v_auto_at TIMESTAMPTZ;
        v_row JSONB;
    BEGIN
        PERFORM public._assert_patron_admin(p_id_token, p_admin_uid);

        IF v_status = 'approved' THEN
            v_auto_at := v_now;
        ELSE
            v_auto_at := v_now + make_interval(mins => GREATEST(1, LEAST(v_wait, 1440)));
        END IF;

        INSERT INTO public.social_publish_queue (
            source_type, source_id, template_type, institution_slug,
            title, subtitle, payload_json, caption, image_url,
            algo_score, status, auto_publish_at, created_at, updated_at
        )
        VALUES (
            COALESCE(p_item ->> 'source_type', 'job'),
            COALESCE(p_item ->> 'source_id', ''),
            COALESCE(p_item ->> 'template_type', 'kurumsal_ilan'),
            COALESCE(p_item ->> 'institution_slug', 'tc_genel'),
            COALESCE(NULLIF(p_item ->> 'title', ''), 'Kamu Personel Duyurusu'),
            COALESCE(p_item ->> 'subtitle', ''),
            COALESCE(p_item -> 'payload_json', '{}'::jsonb),
            COALESCE(p_item ->> 'caption', ''),
            COALESCE(p_item ->> 'image_url', ''),
            COALESCE((p_item ->> 'algo_score')::int, 85),
            v_status,
            v_auto_at,
            v_now,
            v_now
        )
        RETURNING to_jsonb(social_publish_queue.*) INTO v_row;

        RETURN v_row;
    END;
    $$;
    """,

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
    BEGIN
        PERFORM public._assert_patron_admin(p_id_token, p_admin_uid);

        IF p_action = 'delete' THEN
            DELETE FROM public.social_publish_queue WHERE id = p_queue_id;
            RETURN jsonb_build_object('deleted', true, 'id', p_queue_id);
        ELSIF p_action = 'approve_now' THEN
            UPDATE public.social_publish_queue
            SET status = 'approved',
                auto_publish_at = v_now,
                caption = COALESCE(p_caption, caption),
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

    """
    CREATE OR REPLACE FUNCTION public.rpc_patron_social_config_set(
        p_id_token TEXT,
        p_admin_uid TEXT,
        p_config JSONB
    )
    RETURNS JSONB
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public, extensions
    AS $$
    DECLARE
        v_now TIMESTAMPTZ := timezone('utc'::text, now());
    BEGIN
        PERFORM public._assert_patron_admin(p_id_token, p_admin_uid);

        INSERT INTO public.site_feature_flags (key, value, updated_at)
        VALUES ('social_studio', p_config, v_now)
        ON CONFLICT (key) DO UPDATE SET
            value = EXCLUDED.value,
            updated_at = v_now;

        RETURN p_config;
    END;
    $$;
    """,

    "GRANT EXECUTE ON FUNCTION public.rpc_patron_social_list(TEXT, TEXT, INT) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_patron_social_enqueue(TEXT, TEXT, JSONB) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_patron_social_decide(TEXT, TEXT, BIGINT, TEXT, TEXT) TO anon, authenticated;",
    "GRANT EXECUTE ON FUNCTION public.rpc_patron_social_config_set(TEXT, TEXT, JSONB) TO anon, authenticated;",
    "NOTIFY pgrst, 'reload schema';",
]


def main() -> None:
    with engine.begin() as conn:
        for stmt in STATEMENTS:
            conn.exec_driver_sql(stmt)

        pol_cnt = conn.execute(text(
            "SELECT count(*) FROM pg_policies WHERE schemaname='public' AND tablename='social_publish_queue'"
        )).scalar()
        flag_val = conn.execute(text(
            "SELECT value FROM public.site_feature_flags WHERE key='social_studio'"
        )).scalar()
        print(f"✅ social_publish_queue oluşturuldu | direct anon policies={pol_cnt} | social_studio={flag_val}")


if __name__ == "__main__":
    main()
