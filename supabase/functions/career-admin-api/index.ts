// Supabase Edge Function: RS256 Firebase JWT + Google JWKS Doğrulamalı Yönetici API Şablonu
// Deploy: supabase functions deploy career-admin-api --no-verify-jwt
import { serve } from "https://deno.land/std@0.177.0/http/server.ts";
import { createClient } from "https://esm.sh/@supabase/supabase-js@2";
import { createRemoteJWKSet, jwtVerify } from "https://esm.sh/jose@5";

const FIREBASE_PROJECT = "kamurehberiniz";
const JWKS = createRemoteJWKSet(
  new URL("https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com")
);

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type, x-firebase-token",
};

serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: corsHeaders });
  try {
    const token = req.headers.get("x-firebase-token") ?? "";
    const { payload } = await jwtVerify(token, JWKS, {
      issuer: `https://securetoken.google.com/${FIREBASE_PROJECT}`,
      audience: FIREBASE_PROJECT,
    });
    if (!payload.sub || payload.email_verified !== true) {
      throw new Error("Unverified Firebase user");
    }

    const client = createClient(
      Deno.env.get("SUPABASE_URL") ?? "",
      Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? ""
    );

    const { data: adminRow } = await client
      .from("admin_users")
      .select("firebase_uid, role")
      .eq("firebase_uid", String(payload.sub))
      .maybeSingle();

    if (!adminRow) {
      return new Response(JSON.stringify({ ok: false, error: "Forbidden" }), {
        status: 403,
        headers: { ...corsHeaders, "Content-Type": "application/json" },
      });
    }

    const body = await req.json();
    const rpcName = typeof body?.rpc === "string" ? body.rpc.trim() : "";
    if (!/^rpc_patron_[a-z0-9_]+$/.test(rpcName)) {
      return new Response(JSON.stringify({ ok: false, error: "RPC not allowed" }), {
        status: 403,
        headers: { ...corsHeaders, "Content-Type": "application/json" },
      });
    }

    const safeParams = body?.params && typeof body.params === "object" && !Array.isArray(body.params)
      ? body.params
      : {};
    const { data, error } = await client.rpc(rpcName, {
      ...safeParams,
      p_id_token: token,
      p_admin_uid: String(payload.sub),
    });
    if (error) throw error;

    return new Response(JSON.stringify({ ok: true, data }), {
      status: 200,
      headers: { ...corsHeaders, "Content-Type": "application/json" },
    });
  } catch (err) {
    return new Response(JSON.stringify({ ok: false, error: String(err) }), {
      status: 401,
      headers: { ...corsHeaders, "Content-Type": "application/json" },
    });
  }
});
