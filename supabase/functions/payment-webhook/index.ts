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

function timingSafeEqual(a: string, b: string): boolean {
  const bytesA = new TextEncoder().encode(a);
  const bytesB = new TextEncoder().encode(b);
  if (bytesA.length !== bytesB.length) return false;
  let diff = 0;
  for (let i = 0; i < bytesA.length; i++) {
    diff |= bytesA[i] ^ bytesB[i];
  }
  return diff === 0;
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

  if (!supabaseUrl || !serviceKey || !internalWebhookSecret) {
    return new Response(JSON.stringify({ ok: false, error: "Webhook server misconfigured" }), {
      status: 500,
      headers: { ...corsHeaders, "Content-Type": "application/json" },
    });
  }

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
      verified = timingSafeEqual(expected, String(payload.hash ?? "")) && String(payload.status) === "success";
    } else if (provider === "shopier" && shopierSecret) {
      const sig = (req.headers.get("x-shopier-signature") ?? String(payload.signature ?? "")).trim();
      const expHex = await hmacSha256Hex(shopierSecret, rawText);
      const expB64 = await hmacSha256Base64(shopierSecret, rawText);
      verified = timingSafeEqual(sig.toLowerCase(), expHex) || timingSafeEqual(sig, expB64);
    }

    if (!verified) {
      return new Response(JSON.stringify({ ok: false, error: "Invalid payment signature" }), {
        status: 403,
        headers: { ...corsHeaders, "Content-Type": "application/json" },
      });
    }

    const firebaseUid = String(payload.firebase_uid ?? payload.custom_uid ?? "").trim();
    const externalRef = String(payload.external_ref ?? payload.merchant_oid ?? payload.order_id ?? "").trim();
    if (!firebaseUid || !externalRef) {
      return new Response(JSON.stringify({ ok: false, error: "Missing firebase_uid or external_ref" }), {
        status: 400,
        headers: { ...corsHeaders, "Content-Type": "application/json" },
      });
    }

    let amountTry = 0;
    if (payload.amount_try !== undefined && payload.amount_try !== null && String(payload.amount_try).trim() !== "") {
      amountTry = Number(payload.amount_try);
    } else if (provider === "paytr" && payload.total_amount !== undefined && payload.total_amount !== null && String(payload.total_amount).trim() !== "") {
      amountTry = Number(payload.total_amount) / 100;
    }
    if (!Number.isFinite(amountTry) || amountTry < 0) {
      amountTry = 0;
    }

    const rawDuration = Number(payload.duration_days || 30);
    const durationDays = Number.isFinite(rawDuration) && rawDuration > 0 ? Math.floor(rawDuration) : 30;
    const rawTier = String(payload.plan_tier || "pro").trim().toLowerCase();
    const planTier = rawTier === "pro" || rawTier === "vip" ? rawTier : "pro";

    const client = createClient(supabaseUrl, serviceKey);
    const { data, error } = await client.rpc("rpc_apply_payment_webhook", {
      p_webhook_secret: internalWebhookSecret,
      p_provider: provider,
      p_external_ref: externalRef,
      p_firebase_uid: firebaseUid,
      p_plan_tier: planTier,
      p_duration_days: durationDays,
      p_amount_try: amountTry,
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
