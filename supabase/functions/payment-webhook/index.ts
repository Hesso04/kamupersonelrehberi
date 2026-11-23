// Supabase Edge Function: Shopier / PayTR Ödeme Webhook İşleyicisi
// Deploy: supabase functions deploy payment-webhook --no-verify-jwt
import { serve } from "https://deno.land/std@0.177.0/http/server.ts";
import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type, x-shopier-signature",
};

async function hmacSha256Hex(secret: string, message: string): Promise<string> {
  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(message));
  return Array.from(new Uint8Array(sig)).map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function hmacSha256Base64(secret: string, message: string): Promise<string> {
  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(message));
  return btoa(String.fromCharCode(...new Uint8Array(sig)));
}

serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: corsHeaders });
  if (req.method !== "POST") return new Response("Method Not Allowed", { status: 405, headers: corsHeaders });

  const supabaseUrl = Deno.env.get("SUPABASE_URL") ?? "";
  const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "";
  const internalWebhookSecret = Deno.env.get("PAYMENT_WEBHOOK_SECRET") ?? "";
  const shopierSecret = Deno.env.get("SHOPIER_API_SECRET") ?? "";
  const paytrKey = Deno.env.get("PAYTR_MERCHANT_KEY") ?? "";
  const paytrSalt = Deno.env.get("PAYTR_MERCHANT_SALT") ?? "";

  try {
    const rawText = await req.text();
    const contentType = req.headers.get("content-type") ?? "";
    const payload = contentType.includes("application/json")
      ? JSON.parse(rawText)
      : Object.fromEntries(new URLSearchParams(rawText).entries());

    const provider = String(payload.provider || (payload.merchant_oid ? "paytr" : "shopier")).toLowerCase();
    let verified = false;

    if (provider === "paytr" && paytrKey && paytrSalt) {
      const hashStr = `${payload.merchant_oid}${paytrSalt}${payload.status}${payload.total_amount}`;
      const expected = await hmacSha256Base64(paytrKey, hashStr);
      verified = expected === String(payload.hash ?? "") && String(payload.status) === "success";
    } else if (provider === "shopier" && shopierSecret) {
      const sig = req.headers.get("x-shopier-signature") ?? String(payload.signature ?? "");
      const expHex = await hmacSha256Hex(shopierSecret, rawText);
      const expB64 = await hmacSha256Base64(shopierSecret, rawText);
      verified = sig.toLowerCase() === expHex || sig === expB64;
    }

    if (!verified) {
      return new Response(JSON.stringify({ ok: false, error: "Invalid payment signature" }), {
        status: 403,
        headers: { ...corsHeaders, "Content-Type": "application/json" },
      });
    }

    const client = createClient(supabaseUrl, serviceKey);
    const { data, error } = await client.rpc("rpc_apply_payment_webhook", {
      p_webhook_secret: internalWebhookSecret,
      p_provider: provider,
      p_external_ref: String(payload.external_ref || payload.merchant_oid || payload.order_id),
      p_firebase_uid: String(payload.firebase_uid || payload.custom_uid),
      p_plan_tier: String(payload.plan_tier || "pro"),
      p_duration_days: Number(payload.duration_days || 30),
      p_amount_try: Number(payload.amount_try || 0),
      p_raw_payload: payload,
    });

    if (error) throw error;
    return new Response(provider === "paytr" ? "OK" : JSON.stringify(data), {
      status: 200,
      headers: { ...corsHeaders, "Content-Type": provider === "paytr" ? "text/plain" : "application/json" },
    });
  } catch (err) {
    return new Response(JSON.stringify({ ok: false, error: String(err) }), {
      status: 400,
      headers: { ...corsHeaders, "Content-Type": "application/json" },
    });
  }
});
