-- Kamu Personel Rehberi — 2026-12-01 Sistem Düzeltmeleri & Reels Müzik Kütüphanesi Migrasyonu
-- 1) Kuyruktaki eski 28-29 Kasım test taslaklarını (#3, #4, #5) güvenli arşivle (mükerrer paylaşım koruması)
UPDATE public.social_publish_queue
SET status = 'rejected',
    error_message = 'Eski test taslağı — sistem denetiminde temizlendi',
    updated_at = NOW()
WHERE id IN (3, 4, 5)
  AND status = 'approved';

-- 2) Canlı derin-link (?ilan=ID) yedeği için güvenli SECURITY DEFINER RPC (anon doğrudan tablo yetkisi açmadan)
CREATE OR REPLACE FUNCTION public.rpc_public_get_job(p_id BIGINT)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'public'
AS $$
DECLARE
    v_row RECORD;
BEGIN
    SELECT id, title, institution, city, position,
           total_positions, kpss_requirement, education_level,
           application_start_date, application_end_date,
           source_name, source_url, official_doc_url
    INTO v_row
    FROM public.job_announcements
    WHERE id = p_id
    LIMIT 1;

    IF NOT FOUND THEN
        RETURN NULL;
    END IF;

    RETURN jsonb_build_object(
        'id', v_row.id,
        'title', v_row.title,
        'institution', v_row.institution,
        'category', 'Kamu Personel Alımı',
        'city', v_row.city,
        'position', v_row.position,
        'total_positions', v_row.total_positions,
        'kpss_requirement', v_row.kpss_requirement,
        'education_level', v_row.education_level,
        'application_start_date', CASE WHEN v_row.application_start_date IS NOT NULL THEN to_char(v_row.application_start_date, 'YYYY-MM-DD') ELSE '' END,
        'application_end_date', CASE WHEN v_row.application_end_date IS NOT NULL THEN to_char(v_row.application_end_date, 'YYYY-MM-DD') ELSE '' END,
        'source_name', v_row.source_name,
        'source_url', v_row.source_url,
        'official_doc_url', v_row.official_doc_url
    );
END;
$$;

REVOKE ALL ON FUNCTION public.rpc_public_get_job(BIGINT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.rpc_public_get_job(BIGINT) TO anon, authenticated, service_role;

-- 3) Reels Özel Müzik Kütüphanesi (Telifsiz veya Telifli parça yükleme / URL ekleme)
CREATE TABLE IF NOT EXISTS public.social_music_custom (
    id BIGSERIAL PRIMARY KEY,
    track_key TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    artist TEXT NOT NULL DEFAULT 'Özel Kütüphane',
    license_type TEXT NOT NULL DEFAULT 'royalty_free' CHECK (license_type IN ('royalty_free', 'licensed')),
    mood TEXT NOT NULL DEFAULT 'custom',
    duration_sec INT NOT NULL DEFAULT 15,
    audio_url TEXT NOT NULL DEFAULT '',
    audio_data_uri TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by TEXT DEFAULT ''
);

ALTER TABLE public.social_music_custom ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.social_music_custom FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION public.rpc_patron_music_list(p_id_token TEXT, p_admin_uid TEXT)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'public', 'extensions'
AS $$
DECLARE
    v_items JSONB;
BEGIN
    PERFORM public._assert_patron_admin(p_id_token, p_admin_uid);

    SELECT COALESCE(jsonb_agg(
        jsonb_build_object(
            'id', m.id,
            'track_key', m.track_key,
            'title', m.title,
            'artist', m.artist,
            'license_type', m.license_type,
            'mood', m.mood,
            'duration_sec', m.duration_sec,
            'audio_url', m.audio_url,
            'audio_data_uri', m.audio_data_uri,
            'created_at', m.created_at
        ) ORDER BY m.created_at DESC
    ), '[]'::jsonb)
    INTO v_items
    FROM public.social_music_custom m;

    RETURN v_items;
END;
$$;

CREATE OR REPLACE FUNCTION public.rpc_patron_music_add(p_id_token TEXT, p_admin_uid TEXT, p_item JSONB)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'public', 'extensions'
AS $$
DECLARE
    v_title TEXT;
    v_artist TEXT;
    v_license TEXT;
    v_mood TEXT;
    v_dur INT;
    v_url TEXT;
    v_data TEXT;
    v_key TEXT;
    v_new_id BIGINT;
BEGIN
    PERFORM public._assert_patron_admin(p_id_token, p_admin_uid);

    v_title := left(trim(COALESCE(p_item->>'title', '')), 90);
    v_artist := left(trim(COALESCE(p_item->>'artist', 'Özel Kütüphane')), 60);
    v_license := CASE WHEN (p_item->>'license_type') = 'licensed' THEN 'licensed' ELSE 'royalty_free' END;
    v_mood := left(trim(COALESCE(p_item->>'mood', 'custom')), 40);
    v_dur := GREATEST(5, LEAST(180, COALESCE((p_item->>'duration_sec')::INT, 15)));
    v_url := trim(COALESCE(p_item->>'audio_url', ''));
    v_data := trim(COALESCE(p_item->>'audio_data_uri', ''));

    IF length(v_title) < 2 THEN
        RAISE EXCEPTION 'Parça adı en az 2 karakter olmalıdır.';
    END IF;
    IF v_url = '' AND v_data = '' THEN
        RAISE EXCEPTION 'Ses dosyası veya doğrudan ses bağlantısı (URL) gereklidir.';
    END IF;
    IF length(v_data) > 4200000 THEN
        RAISE EXCEPTION 'Ses dosyası çok büyük (en fazla ~3 MB MP3/M4A yükleyin).';
    END IF;
    IF v_url <> '' AND v_url !~ '^https?://' THEN
        RAISE EXCEPTION 'Ses URL yalnızca http:// veya https:// ile başlamalıdır.';
    END IF;
    IF v_data <> '' AND v_data !~ '^data:audio/[a-zA-Z0-9.+_-]+;base64,' THEN
        RAISE EXCEPTION 'Geçersiz ses data URI formatı.';
    END IF;

    v_key := 'custom_' || to_char(NOW(), 'YYYYMMDDHH24MISS') || '_' || substr(md5(random()::text), 1, 6);

    INSERT INTO public.social_music_custom (
        track_key, title, artist, license_type, mood, duration_sec, audio_url, audio_data_uri, created_by
    ) VALUES (
        v_key, v_title, v_artist, v_license, v_mood, v_dur, v_url, v_data, COALESCE(p_admin_uid, '')
    ) RETURNING id INTO v_new_id;

    RETURN jsonb_build_object(
        'ok', true,
        'id', v_new_id,
        'track_key', v_key,
        'title', v_title,
        'license_type', v_license
    );
END;
$$;

CREATE OR REPLACE FUNCTION public.rpc_patron_music_delete(p_id_token TEXT, p_admin_uid TEXT, p_music_id BIGINT)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'public', 'extensions'
AS $$
DECLARE
    v_del INT;
BEGIN
    PERFORM public._assert_patron_admin(p_id_token, p_admin_uid);
    DELETE FROM public.social_music_custom WHERE id = p_music_id;
    GET DIAGNOSTICS v_del = ROW_COUNT;
    RETURN jsonb_build_object('ok', v_del > 0, 'deleted', v_del);
END;
$$;

REVOKE ALL ON FUNCTION public.rpc_patron_music_list(TEXT, TEXT) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.rpc_patron_music_add(TEXT, TEXT, JSONB) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.rpc_patron_music_delete(TEXT, TEXT, BIGINT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.rpc_patron_music_list(TEXT, TEXT) TO anon, authenticated, service_role;
GRANT EXECUTE ON FUNCTION public.rpc_patron_music_add(TEXT, TEXT, JSONB) TO anon, authenticated, service_role;
GRANT EXECUTE ON FUNCTION public.rpc_patron_music_delete(TEXT, TEXT, BIGINT) TO anon, authenticated, service_role;
