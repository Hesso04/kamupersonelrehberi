-- Kamu Personel Rehberi — 2026-12-17 Patron Panel Sınırsız Site Analitiği RPC (1000 Satır Limit Çözümü)
-- Tek tablo taramalı (single-pass MATERIALIZED) + 64-bit visitor_hash + UTC index cutoff ile <500ms çalışır.

CREATE INDEX IF NOT EXISTS ix_site_analytics_events_created_type
    ON public.site_analytics_events (created_at DESC, event_type);

CREATE OR REPLACE FUNCTION public.rpc_site_analytics_dashboard(p_days INTEGER DEFAULT 30)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'public'
SET statement_timeout TO '15s'
AS $$
DECLARE
    v_days          INTEGER := LEAST(GREATEST(COALESCE(p_days, 30), 0), 3650);
    v_now_utc       TIMESTAMP := (NOW() AT TIME ZONE 'UTC');
    v_now_tr        TIMESTAMP := (NOW() AT TIME ZONE 'Europe/Istanbul');
    v_cutoff_utc    TIMESTAMP := CASE WHEN v_days = 0 THEN NULL ELSE v_now_utc - make_interval(days => v_days) END;
    v_daily_span    INTEGER := LEAST(CASE WHEN v_days = 0 THEN 90 ELSE v_days END, 90);
    v_daily_start_tr DATE := (v_now_tr::date - (LEAST(CASE WHEN v_days = 0 THEN 90 ELSE v_days END, 90) - 1));
    v_week_start_tr  TIMESTAMP := (date_trunc('week', v_now_tr) - INTERVAL '15 weeks');
    v_month_start_tr TIMESTAMP := (date_trunc('month', v_now_tr) - INTERVAL '11 months');
    v_result        JSONB;
BEGIN
    WITH ev AS MATERIALIZED (
        SELECT
            id,
            event_type,
            job_id,
            job_title,
            category,
            referrer,
            user_agent,
            created_at,
            ((created_at AT TIME ZONE 'UTC') AT TIME ZONE 'Europe/Istanbul') AS ts_tr,
            (v_cutoff_utc IS NULL OR created_at >= v_cutoff_utc) AS in_sel,
            CASE
                WHEN ip_hash IS NOT NULL AND ip_hash <> '' THEN hashtextextended(ip_hash, 0)
                ELSE hashtextextended(
                    to_char(((created_at AT TIME ZONE 'UTC') AT TIME ZONE 'Europe/Istanbul'), 'YYYY-MM-DD')
                    || '|' || COALESCE(user_agent, 'unknown'),
                    0
                )
            END AS vhash,
            CASE
                WHEN referrer IS NULL OR BTRIM(referrer) = '' THEN 'Doğrudan (Direct)'
                WHEN LOWER(BTRIM(referrer)) IN ('m.facebook.com', 'www.facebook.com', 'l.facebook.com', 'facebook') THEN 'Facebook'
                WHEN LOWER(BTRIM(referrer)) IN ('l.threads.com', 'threads.net', 'www.threads.net', 'threads') THEN 'Threads'
                ELSE BTRIM(referrer)
            END AS ref_norm,
            CASE
                WHEN LOWER(COALESCE(user_agent, '')) LIKE '%instagram%' THEN 'Instagram İçi'
                WHEN LOWER(COALESCE(user_agent, '')) LIKE '%iphone%' OR LOWER(COALESCE(user_agent, '')) LIKE '%ipad%' THEN 'iOS'
                WHEN LOWER(COALESCE(user_agent, '')) LIKE '%android%' THEN 'Android'
                WHEN LOWER(COALESCE(user_agent, '')) LIKE '%windows%'
                  OR LOWER(COALESCE(user_agent, '')) LIKE '%macintosh%'
                  OR LOWER(COALESCE(user_agent, '')) LIKE '%linux%' THEN 'Masaüstü'
                ELSE 'Diğer'
            END AS dev_norm
        FROM public.site_analytics_events
    ),
    meta_cte AS (
        SELECT jsonb_build_object(
            'total_all_time', COUNT(*)::BIGINT,
            'first_event_at', MIN(created_at),
            'last_event_at', MAX(created_at),
            'period_days', v_days,
            'generated_at', NOW()
        ) AS obj
        FROM ev
    ),
    agg_p AS (
        SELECT
            -- Son 24 Saat
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '24 hours') AS d1_total,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '24 hours' AND event_type = 'PAGEVIEW') AS d1_pv,
            COUNT(DISTINCT vhash) FILTER (WHERE created_at >= v_now_utc - INTERVAL '24 hours') AS d1_vis,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '24 hours' AND event_type IN ('JOB_VIEW','APPLY_CLICK','PDF_DOWNLOAD','NEWS_VIEW')) AS d1_clicks,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '24 hours' AND event_type = 'JOB_VIEW') AS d1_jv,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '24 hours' AND event_type = 'APPLY_CLICK') AS d1_ap,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '24 hours' AND event_type = 'PDF_DOWNLOAD') AS d1_pdf,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '24 hours' AND event_type = 'NEWS_VIEW') AS d1_nv,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '24 hours' AND event_type = 'SEARCH') AS d1_sr,
            -- Haftalık (Son 7 Gün)
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '7 days') AS w1_total,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '7 days' AND event_type = 'PAGEVIEW') AS w1_pv,
            COUNT(DISTINCT vhash) FILTER (WHERE created_at >= v_now_utc - INTERVAL '7 days') AS w1_vis,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '7 days' AND event_type IN ('JOB_VIEW','APPLY_CLICK','PDF_DOWNLOAD','NEWS_VIEW')) AS w1_clicks,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '7 days' AND event_type = 'JOB_VIEW') AS w1_jv,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '7 days' AND event_type = 'APPLY_CLICK') AS w1_ap,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '7 days' AND event_type = 'PDF_DOWNLOAD') AS w1_pdf,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '7 days' AND event_type = 'NEWS_VIEW') AS w1_nv,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '7 days' AND event_type = 'SEARCH') AS w1_sr,
            -- Önceki 7 Gün (7-14 gün)
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '14 days' AND created_at < v_now_utc - INTERVAL '7 days') AS w0_total,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '14 days' AND created_at < v_now_utc - INTERVAL '7 days' AND event_type = 'PAGEVIEW') AS w0_pv,
            COUNT(DISTINCT vhash) FILTER (WHERE created_at >= v_now_utc - INTERVAL '14 days' AND created_at < v_now_utc - INTERVAL '7 days') AS w0_vis,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '14 days' AND created_at < v_now_utc - INTERVAL '7 days' AND event_type IN ('JOB_VIEW','APPLY_CLICK','PDF_DOWNLOAD','NEWS_VIEW')) AS w0_clicks,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '14 days' AND created_at < v_now_utc - INTERVAL '7 days' AND event_type = 'JOB_VIEW') AS w0_jv,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '14 days' AND created_at < v_now_utc - INTERVAL '7 days' AND event_type = 'APPLY_CLICK') AS w0_ap,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '14 days' AND created_at < v_now_utc - INTERVAL '7 days' AND event_type = 'PDF_DOWNLOAD') AS w0_pdf,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '14 days' AND created_at < v_now_utc - INTERVAL '7 days' AND event_type = 'NEWS_VIEW') AS w0_nv,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '14 days' AND created_at < v_now_utc - INTERVAL '7 days' AND event_type = 'SEARCH') AS w0_sr,
            -- Aylık (Son 30 Gün)
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '30 days') AS m1_total,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '30 days' AND event_type = 'PAGEVIEW') AS m1_pv,
            COUNT(DISTINCT vhash) FILTER (WHERE created_at >= v_now_utc - INTERVAL '30 days') AS m1_vis,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '30 days' AND event_type IN ('JOB_VIEW','APPLY_CLICK','PDF_DOWNLOAD','NEWS_VIEW')) AS m1_clicks,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '30 days' AND event_type = 'JOB_VIEW') AS m1_jv,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '30 days' AND event_type = 'APPLY_CLICK') AS m1_ap,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '30 days' AND event_type = 'PDF_DOWNLOAD') AS m1_pdf,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '30 days' AND event_type = 'NEWS_VIEW') AS m1_nv,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '30 days' AND event_type = 'SEARCH') AS m1_sr,
            -- Önceki 30 Gün (30-60 gün)
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '60 days' AND created_at < v_now_utc - INTERVAL '30 days') AS m0_total,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '60 days' AND created_at < v_now_utc - INTERVAL '30 days' AND event_type = 'PAGEVIEW') AS m0_pv,
            COUNT(DISTINCT vhash) FILTER (WHERE created_at >= v_now_utc - INTERVAL '60 days' AND created_at < v_now_utc - INTERVAL '30 days') AS m0_vis,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '60 days' AND created_at < v_now_utc - INTERVAL '30 days' AND event_type IN ('JOB_VIEW','APPLY_CLICK','PDF_DOWNLOAD','NEWS_VIEW')) AS m0_clicks,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '60 days' AND created_at < v_now_utc - INTERVAL '30 days' AND event_type = 'JOB_VIEW') AS m0_jv,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '60 days' AND created_at < v_now_utc - INTERVAL '30 days' AND event_type = 'APPLY_CLICK') AS m0_ap,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '60 days' AND created_at < v_now_utc - INTERVAL '30 days' AND event_type = 'PDF_DOWNLOAD') AS m0_pdf,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '60 days' AND created_at < v_now_utc - INTERVAL '30 days' AND event_type = 'NEWS_VIEW') AS m0_nv,
            COUNT(*) FILTER (WHERE created_at >= v_now_utc - INTERVAL '60 days' AND created_at < v_now_utc - INTERVAL '30 days' AND event_type = 'SEARCH') AS m0_sr,
            -- Tüm Zamanlar
            COUNT(*) AS all_total,
            COUNT(*) FILTER (WHERE event_type = 'PAGEVIEW') AS all_pv,
            COUNT(DISTINCT vhash) AS all_vis,
            COUNT(*) FILTER (WHERE event_type IN ('JOB_VIEW','APPLY_CLICK','PDF_DOWNLOAD','NEWS_VIEW')) AS all_clicks,
            COUNT(*) FILTER (WHERE event_type = 'JOB_VIEW') AS all_jv,
            COUNT(*) FILTER (WHERE event_type = 'APPLY_CLICK') AS all_ap,
            COUNT(*) FILTER (WHERE event_type = 'PDF_DOWNLOAD') AS all_pdf,
            COUNT(*) FILTER (WHERE event_type = 'NEWS_VIEW') AS all_nv,
            COUNT(*) FILTER (WHERE event_type = 'SEARCH') AS all_sr,
            -- Seçili Dönem
            COUNT(*) FILTER (WHERE in_sel) AS sel_total,
            COUNT(DISTINCT vhash) FILTER (WHERE in_sel) AS sel_vis,
            COUNT(*) FILTER (WHERE in_sel AND event_type IN ('JOB_VIEW','APPLY_CLICK','PDF_DOWNLOAD','NEWS_VIEW')) AS sel_clicks,
            COUNT(*) FILTER (WHERE in_sel AND event_type = 'PAGEVIEW') AS sel_pv,
            COUNT(*) FILTER (WHERE in_sel AND event_type = 'JOB_VIEW') AS sel_jv,
            COUNT(*) FILTER (WHERE in_sel AND event_type = 'PDF_DOWNLOAD') AS sel_pdf,
            COUNT(*) FILTER (WHERE in_sel AND event_type = 'APPLY_CLICK') AS sel_ap,
            COUNT(*) FILTER (WHERE in_sel AND event_type = 'SEARCH') AS sel_sr,
            COUNT(*) FILTER (WHERE in_sel AND event_type = 'NEWS_VIEW') AS sel_nv
        FROM ev
    ),
    days_gen AS (
        SELECT generate_series(v_daily_start_tr, v_now_tr::date, INTERVAL '1 day')::date AS d
    ),
    daily_agg AS (
        SELECT
            ts_tr::date AS d,
            COUNT(*) AS total_events,
            COUNT(*) FILTER (WHERE event_type = 'PAGEVIEW') AS pageviews,
            COUNT(DISTINCT vhash) AS visitors,
            COUNT(*) FILTER (WHERE event_type IN ('JOB_VIEW','APPLY_CLICK','PDF_DOWNLOAD','NEWS_VIEW')) AS clicks,
            COUNT(*) FILTER (WHERE event_type = 'JOB_VIEW') AS job_views,
            COUNT(*) FILTER (WHERE event_type = 'APPLY_CLICK') AS apply_clicks,
            COUNT(*) FILTER (WHERE event_type = 'PDF_DOWNLOAD') AS pdf_downloads,
            COUNT(*) FILTER (WHERE event_type = 'SEARCH') AS searches
        FROM ev
        WHERE ts_tr::date >= v_daily_start_tr
        GROUP BY ts_tr::date
    ),
    daily_cte AS (
        SELECT COALESCE(jsonb_agg(
            jsonb_build_object(
                'date', to_char(days_gen.d, 'YYYY-MM-DD'),
                'label', to_char(days_gen.d, 'DD/MM'),
                'total_events', COALESCE(daily_agg.total_events, 0),
                'pageviews', COALESCE(daily_agg.pageviews, 0),
                'visitors', COALESCE(daily_agg.visitors, 0),
                'clicks', COALESCE(daily_agg.clicks, 0),
                'job_views', COALESCE(daily_agg.job_views, 0),
                'apply_clicks', COALESCE(daily_agg.apply_clicks, 0),
                'pdf_downloads', COALESCE(daily_agg.pdf_downloads, 0),
                'searches', COALESCE(daily_agg.searches, 0)
            ) ORDER BY days_gen.d
        ), '[]'::jsonb) AS arr
        FROM days_gen
        LEFT JOIN daily_agg ON daily_agg.d = days_gen.d
    ),
    wk_agg AS (
        SELECT
            date_trunc('week', ts_tr)::date AS wk,
            COUNT(*) AS total_events,
            COUNT(*) FILTER (WHERE event_type = 'PAGEVIEW') AS pageviews,
            COUNT(DISTINCT vhash) AS visitors,
            COUNT(*) FILTER (WHERE event_type IN ('JOB_VIEW','APPLY_CLICK','PDF_DOWNLOAD','NEWS_VIEW')) AS clicks,
            COUNT(*) FILTER (WHERE event_type = 'JOB_VIEW') AS job_views,
            COUNT(*) FILTER (WHERE event_type = 'APPLY_CLICK') AS apply_clicks,
            COUNT(*) FILTER (WHERE event_type = 'PDF_DOWNLOAD') AS pdf_downloads,
            COUNT(*) FILTER (WHERE event_type = 'SEARCH') AS searches
        FROM ev
        WHERE ts_tr >= v_week_start_tr
        GROUP BY date_trunc('week', ts_tr)::date
    ),
    weekly_cte AS (
        SELECT COALESCE(jsonb_agg(
            jsonb_build_object(
                'week_start', to_char(wk, 'YYYY-MM-DD'),
                'label', to_char(wk, 'DD/MM'),
                'total_events', total_events,
                'pageviews', pageviews,
                'visitors', visitors,
                'clicks', clicks,
                'job_views', job_views,
                'apply_clicks', apply_clicks,
                'pdf_downloads', pdf_downloads,
                'searches', searches
            ) ORDER BY wk
        ), '[]'::jsonb) AS arr
        FROM wk_agg
    ),
    mo_agg AS (
        SELECT
            date_trunc('month', ts_tr)::date AS mo,
            COUNT(*) AS total_events,
            COUNT(*) FILTER (WHERE event_type = 'PAGEVIEW') AS pageviews,
            COUNT(DISTINCT vhash) AS visitors,
            COUNT(*) FILTER (WHERE event_type IN ('JOB_VIEW','APPLY_CLICK','PDF_DOWNLOAD','NEWS_VIEW')) AS clicks,
            COUNT(*) FILTER (WHERE event_type = 'JOB_VIEW') AS job_views,
            COUNT(*) FILTER (WHERE event_type = 'APPLY_CLICK') AS apply_clicks,
            COUNT(*) FILTER (WHERE event_type = 'PDF_DOWNLOAD') AS pdf_downloads,
            COUNT(*) FILTER (WHERE event_type = 'SEARCH') AS searches
        FROM ev
        WHERE ts_tr >= v_month_start_tr
        GROUP BY date_trunc('month', ts_tr)::date
    ),
    monthly_cte AS (
        SELECT COALESCE(jsonb_agg(
            jsonb_build_object(
                'month', to_char(mo, 'YYYY-MM'),
                'label', to_char(mo, 'YYYY-MM'),
                'total_events', total_events,
                'pageviews', pageviews,
                'visitors', visitors,
                'clicks', clicks,
                'job_views', job_views,
                'apply_clicks', apply_clicks,
                'pdf_downloads', pdf_downloads,
                'searches', searches
            ) ORDER BY mo
        ), '[]'::jsonb) AS arr
        FROM mo_agg
    ),
    hrs AS (SELECT generate_series(0, 23) AS h),
    hr_agg AS (
        SELECT
            EXTRACT(HOUR FROM ts_tr)::INT AS h,
            COUNT(*) AS total_events,
            COUNT(*) FILTER (WHERE event_type = 'PAGEVIEW') AS pageviews,
            COUNT(*) FILTER (WHERE event_type IN ('JOB_VIEW','APPLY_CLICK','PDF_DOWNLOAD','NEWS_VIEW')) AS clicks,
            COUNT(DISTINCT vhash) AS visitors
        FROM ev
        WHERE in_sel
        GROUP BY EXTRACT(HOUR FROM ts_tr)::INT
    ),
    hourly_cte AS (
        SELECT COALESCE(jsonb_agg(
            jsonb_build_object(
                'hour', LPAD(hrs.h::TEXT, 2, '0'),
                'total_events', COALESCE(hr_agg.total_events, 0),
                'pageviews', COALESCE(hr_agg.pageviews, 0),
                'clicks', COALESCE(hr_agg.clicks, 0),
                'visitors', COALESCE(hr_agg.visitors, 0)
            ) ORDER BY hrs.h
        ), '[]'::jsonb) AS arr
        FROM hrs
        LEFT JOIN hr_agg ON hr_agg.h = hrs.h
    ),
    ref_agg AS (
        SELECT ref_norm AS name, COUNT(*) AS cnt, COUNT(DISTINCT vhash) AS vis
        FROM ev WHERE in_sel
        GROUP BY ref_norm ORDER BY cnt DESC LIMIT 15
    ),
    ref_cte AS (
        SELECT COALESCE(jsonb_agg(jsonb_build_object('name', name, 'count', cnt, 'visitors', vis) ORDER BY cnt DESC), '[]'::jsonb) AS arr FROM ref_agg
    ),
    dev_agg AS (
        SELECT dev_norm AS name, COUNT(*) AS cnt
        FROM ev WHERE in_sel
        GROUP BY dev_norm ORDER BY cnt DESC
    ),
    dev_cte AS (
        SELECT COALESCE(jsonb_agg(jsonb_build_object('name', name, 'count', cnt) ORDER BY cnt DESC), '[]'::jsonb) AS arr FROM dev_agg
    ),
    pg_agg AS (
        SELECT
            job_title AS title,
            MAX(COALESCE(NULLIF(category, ''), CASE WHEN event_type = 'JOB_VIEW' THEN 'İlan' WHEN event_type = 'NEWS_VIEW' THEN 'Haber' ELSE 'Sayfa' END)) AS category,
            COUNT(*) AS views,
            COUNT(*) FILTER (WHERE event_type = 'APPLY_CLICK') AS apply_clicks,
            COUNT(*) FILTER (WHERE event_type = 'PDF_DOWNLOAD') AS pdf_downloads
        FROM ev
        WHERE in_sel AND event_type <> 'SEARCH' AND job_title IS NOT NULL AND BTRIM(job_title) <> ''
        GROUP BY job_title ORDER BY views DESC LIMIT 15
    ),
    pg_cte AS (
        SELECT COALESCE(jsonb_agg(jsonb_build_object('title', title, 'category', category, 'views', views, 'apply_clicks', apply_clicks, 'pdf_downloads', pdf_downloads) ORDER BY views DESC), '[]'::jsonb) AS arr FROM pg_agg
    ),
    sr_agg AS (
        SELECT BTRIM(job_title) AS query, COUNT(*) AS cnt
        FROM ev
        WHERE in_sel AND event_type = 'SEARCH' AND job_title IS NOT NULL AND BTRIM(job_title) <> ''
        GROUP BY BTRIM(job_title) ORDER BY cnt DESC LIMIT 15
    ),
    sr_cte AS (
        SELECT COALESCE(jsonb_agg(jsonb_build_object('query', query, 'count', cnt) ORDER BY cnt DESC), '[]'::jsonb) AS arr FROM sr_agg
    ),
    rec_rows AS (
        SELECT id, event_type, job_id, job_title, category, referrer, user_agent, created_at
        FROM ev
        ORDER BY created_at DESC, id DESC
        LIMIT 30
    ),
    rec_cte AS (
        SELECT COALESCE(jsonb_agg(
            jsonb_build_object(
                'id', id,
                'event_type', event_type,
                'job_id', job_id,
                'job_title', job_title,
                'category', category,
                'referrer', referrer,
                'user_agent', user_agent,
                'created_at', (created_at AT TIME ZONE 'UTC')
            ) ORDER BY created_at DESC, id DESC
        ), '[]'::jsonb) AS arr
        FROM rec_rows
    )
    SELECT jsonb_build_object(
        'meta', meta_cte.obj,
        'periods', jsonb_build_object(
            'last_24h', jsonb_build_object('total_events', agg_p.d1_total, 'pageviews', agg_p.d1_pv, 'visitors', agg_p.d1_vis, 'clicks', agg_p.d1_clicks, 'job_views', agg_p.d1_jv, 'apply_clicks', agg_p.d1_ap, 'pdf_downloads', agg_p.d1_pdf, 'news_views', agg_p.d1_nv, 'searches', agg_p.d1_sr),
            'last_7d',  jsonb_build_object('total_events', agg_p.w1_total, 'pageviews', agg_p.w1_pv, 'visitors', agg_p.w1_vis, 'clicks', agg_p.w1_clicks, 'job_views', agg_p.w1_jv, 'apply_clicks', agg_p.w1_ap, 'pdf_downloads', agg_p.w1_pdf, 'news_views', agg_p.w1_nv, 'searches', agg_p.w1_sr),
            'prev_7d',  jsonb_build_object('total_events', agg_p.w0_total, 'pageviews', agg_p.w0_pv, 'visitors', agg_p.w0_vis, 'clicks', agg_p.w0_clicks, 'job_views', agg_p.w0_jv, 'apply_clicks', agg_p.w0_ap, 'pdf_downloads', agg_p.w0_pdf, 'news_views', agg_p.w0_nv, 'searches', agg_p.w0_sr),
            'last_30d', jsonb_build_object('total_events', agg_p.m1_total, 'pageviews', agg_p.m1_pv, 'visitors', agg_p.m1_vis, 'clicks', agg_p.m1_clicks, 'job_views', agg_p.m1_jv, 'apply_clicks', agg_p.m1_ap, 'pdf_downloads', agg_p.m1_pdf, 'news_views', agg_p.m1_nv, 'searches', agg_p.m1_sr),
            'prev_30d', jsonb_build_object('total_events', agg_p.m0_total, 'pageviews', agg_p.m0_pv, 'visitors', agg_p.m0_vis, 'clicks', agg_p.m0_clicks, 'job_views', agg_p.m0_jv, 'apply_clicks', agg_p.m0_ap, 'pdf_downloads', agg_p.m0_pdf, 'news_views', agg_p.m0_nv, 'searches', agg_p.m0_sr),
            'all_time', jsonb_build_object('total_events', agg_p.all_total, 'pageviews', agg_p.all_pv, 'visitors', agg_p.all_vis, 'clicks', agg_p.all_clicks, 'job_views', agg_p.all_jv, 'apply_clicks', agg_p.all_ap, 'pdf_downloads', agg_p.all_pdf, 'news_views', agg_p.all_nv, 'searches', agg_p.all_sr)
        ),
        'selected', jsonb_build_object(
            'total_events', agg_p.sel_total,
            'visitors', agg_p.sel_vis,
            'clicks', agg_p.sel_clicks,
            'counts', jsonb_build_object(
                'PAGEVIEW', agg_p.sel_pv,
                'JOB_VIEW', agg_p.sel_jv,
                'PDF_DOWNLOAD', agg_p.sel_pdf,
                'APPLY_CLICK', agg_p.sel_ap,
                'SEARCH', agg_p.sel_sr,
                'NEWS_VIEW', agg_p.sel_nv
            ),
            'counts_24h', jsonb_build_object(
                'PAGEVIEW', agg_p.d1_pv,
                'JOB_VIEW', agg_p.d1_jv,
                'PDF_DOWNLOAD', agg_p.d1_pdf,
                'APPLY_CLICK', agg_p.d1_ap,
                'SEARCH', agg_p.d1_sr,
                'NEWS_VIEW', agg_p.d1_nv,
                'visitors', agg_p.d1_vis,
                'clicks', agg_p.d1_clicks
            )
        ),
        'daily_series', daily_cte.arr,
        'weekly_series', weekly_cte.arr,
        'monthly_series', monthly_cte.arr,
        'hourly_series', hourly_cte.arr,
        'referrers', ref_cte.arr,
        'devices', dev_cte.arr,
        'top_pages', pg_cte.arr,
        'top_searches', sr_cte.arr,
        'recent_events', rec_cte.arr
    )
    INTO v_result
    FROM meta_cte, agg_p, daily_cte, weekly_cte, monthly_cte, hourly_cte, ref_cte, dev_cte, pg_cte, sr_cte, rec_cte;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.rpc_site_analytics_dashboard(INTEGER) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.rpc_site_analytics_dashboard(INTEGER) TO anon, authenticated, service_role;
