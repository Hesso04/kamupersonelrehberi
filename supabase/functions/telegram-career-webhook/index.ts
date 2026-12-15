// Supabase Edge Function: @Atamabildirim_bot Anlık Telegram Webhook İşleyicisi
// Deploy: supabase functions deploy telegram-career-webhook --no-verify-jwt
// Gerekli Edge Secrets:
//   - CAREER_TELEGRAM_BOT_TOKEN
//   - TELEGRAM_CAREER_WEBHOOK_SECRET (Telegram setWebhook secret_token ile eşleşen gizli anahtar)
//   - SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
// Not: setWebhook yalnızca bu fonksiyon deploy edildikten sonra çağrılmalıdır;
//      deploy edilene kadar scripts/notify_career_matches.py --sync-links (getUpdates) çalışır.
import { serve } from "https://deno.land/std@0.177.0/http/server.ts";
import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const ROBOT_URL = "https://kamupersonelrehberiniz.me/kariyer-robotu/";

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type, x-telegram-bot-api-secret-token",
};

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

function escapeHtml(raw: string): string {
  return String(raw || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function jsonObj(val: unknown): Record<string, unknown> {
  if (val && typeof val === "object" && !Array.isArray(val)) {
    return val as Record<string, unknown>;
  }
  return {};
}

async function sendTelegramReply(botToken: string, chatId: string, htmlText: string): Promise<void> {
  if (!botToken || !chatId) return;
  try {
    await fetch(`https://api.telegram.org/bot${botToken}/sendMessage`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        chat_id: chatId,
        text: htmlText.slice(0, 4090),
        parse_mode: "HTML",
        disable_web_page_preview: true,
        reply_markup: {
          inline_keyboard: [[{ text: "🚀 Kariyer Robotu Panelini Aç", url: ROBOT_URL }]],
        },
      }),
    });
  } catch {
    // Sessizce yut; token veya gizli veri loglanmaz
  }
}

serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: corsHeaders });
  if (req.method !== "POST") return new Response("Method Not Allowed", { status: 405, headers: corsHeaders });

  const supabaseUrl = Deno.env.get("SUPABASE_URL") ?? "";
  const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "";
  const botToken = Deno.env.get("CAREER_TELEGRAM_BOT_TOKEN") ?? "";
  const webhookSecret = Deno.env.get("TELEGRAM_CAREER_WEBHOOK_SECRET") ?? "";

  if (!supabaseUrl || !serviceKey || !botToken || !webhookSecret) {
    return new Response(JSON.stringify({ ok: false, error: "Webhook server misconfigured" }), {
      status: 500,
      headers: { ...corsHeaders, "Content-Type": "application/json" },
    });
  }

  const incomingSecret = req.headers.get("x-telegram-bot-api-secret-token") ?? "";
  if (!incomingSecret || !timingSafeEqual(incomingSecret, webhookSecret)) {
    return new Response(JSON.stringify({ ok: false, error: "Unauthorized" }), {
      status: 401,
      headers: { ...corsHeaders, "Content-Type": "application/json" },
    });
  }

  try {
    const update = await req.json();
    const msg = update?.message;
    if (!msg || msg?.chat?.type !== "private" || msg?.chat?.id === undefined || msg?.chat?.id === null) {
      return new Response(JSON.stringify({ ok: true, ignored: true }), {
        status: 200,
        headers: { ...corsHeaders, "Content-Type": "application/json" },
      });
    }

    const chatId = String(msg.chat.id).trim();
    if (!/^-?\d+$/.test(chatId)) {
      return new Response(JSON.stringify({ ok: true, ignored: true }), {
        status: 200,
        headers: { ...corsHeaders, "Content-Type": "application/json" },
      });
    }

    const textMsg = String(msg.text ?? "").trim();
    if (!textMsg) {
      return new Response(JSON.stringify({ ok: true, ignored: true }), {
        status: 200,
        headers: { ...corsHeaders, "Content-Type": "application/json" },
      });
    }

    const supabase = createClient(supabaseUrl, serviceKey, { auth: { persistSession: false } });
    const linkMatch = textMsg.match(/^\/start(?:@\w+)?\s+link_([A-Za-z0-9_-]{4,32})$/i);

    if (linkMatch) {
      const refCode = linkMatch[1];
      const { data: member } = await supabase
        .from("career_members")
        .select("firebase_uid, full_name, notification_preferences, profile_json, is_blocked")
        .ilike("referral_code", refCode)
        .eq("is_blocked", false)
        .limit(1)
        .maybeSingle();

      if (member?.firebase_uid) {
        const np = jsonObj(member.notification_preferences);
        const pj = jsonObj(member.profile_json);
        const pjNc = jsonObj(pj.notification_channels);
        const updatedNp = { ...np, telegram_enabled: true, telegram_chat_id: chatId };
        const updatedPj = {
          ...pj,
          notification_channels: { ...pjNc, telegram_enabled: true, telegram_chat_id: chatId },
        };

        await supabase
          .from("career_members")
          .update({
            telegram_chat_id: chatId,
            notification_preferences: updatedNp,
            profile_json: updatedPj,
            updated_at: new Date().toISOString(),
          })
          .eq("firebase_uid", member.firebase_uid);

        const safeName = escapeHtml(String(member.full_name || "Aday"));
        await sendTelegramReply(
          botToken,
          chatId,
          `✅ <b>Hesap Bağlandı (${safeName})</b>\n\n` +
            `Telegram Chat ID (<code>${escapeHtml(chatId)}</code>) Atama Robotu profilinize bağlandı ve anlık bildirimler açıldı.\n\n` +
            "• Yeni PDF-doğrulanmış uyumlu ilanlar ve son 3 gün uyarıları buradan iletilecek.\n" +
            "• Bildirimleri istediğiniz zaman /dur yazarak duraklatabilirsiniz.",
        );
      } else {
        await sendTelegramReply(
          botToken,
          chatId,
          "⚠️ <b>Davet / Bağlantı Kodu Eşleşmedi</b>\n\n" +
            `Chat ID numaranız: <code>${escapeHtml(chatId)}</code>\n\n` +
            "Üye girişinizden emin olduktan sonra Atama Robotu → Profil Ayarları ekranına bu Chat ID'yi yapıştırabilir veya 'Otomatik Bağla' bağlantısına yeniden tıklayabilirsiniz.",
        );
      }
    } else if (/^\/(?:start|id)(?:@\w+)?(?:\s+.*)?$/i.test(textMsg)) {
      await sendTelegramReply(
        botToken,
        chatId,
        "🤖 <b>Kamu Personel Rehberi — Atama Bildirim Botu</b>\n\n" +
          `Telegram Chat ID numaranız:\n<code>${escapeHtml(chatId)}</code>\n\n` +
          "<b>Nasıl Bağlanır?</b>\n" +
          "1. Atama Robotu'nda <i>Profil Ayarları → Bildirim Kanalları</i> alanına bu kodu yapıştırın (veya giriş yaptıktan sonra <b>Otomatik Bağla</b> butonuna tıklayın).\n" +
          "2. Durumu görmek için /durum, bildirimleri durdurmak için /dur yazabilirsiniz.",
      );
    } else if (/^\/durum(?:@\w+)?(?:\s|$)/i.test(textMsg)) {
      const { data: member } = await supabase
        .from("career_members")
        .select("firebase_uid, full_name, notification_preferences, profile_json")
        .eq("telegram_chat_id", chatId)
        .eq("is_blocked", false)
        .limit(1)
        .maybeSingle();

      if (member?.firebase_uid) {
        const np = jsonObj(member.notification_preferences);
        const pj = jsonObj(member.profile_json);
        const pjNc = jsonObj(pj.notification_channels);
        const enabledFlag = (pjNc.telegram_enabled ?? np.telegram_enabled ?? true) !== false;
        const statusText = enabledFlag ? "🟢 Aktif" : "⏸️ Duraklatıldı";
        const safeName = escapeHtml(String(member.full_name || "Üye"));
        await sendTelegramReply(
          botToken,
          chatId,
          "📋 <b>Atama Robotu Bildirim Durumu</b>\n\n" +
            `• Üye: <b>${safeName}</b>\n` +
            `• Chat ID: <code>${escapeHtml(chatId)}</code>\n` +
            `• Durum: ${statusText}\n\n` +
            "Bildirimleri durdurmak için /dur yazabilirsiniz.",
        );
      } else {
        await sendTelegramReply(
          botToken,
          chatId,
          "ℹ️ <b>Henüz Bağlı Hesap Bulunamadı</b>\n\n" +
            `Chat ID numaranız: <code>${escapeHtml(chatId)}</code>\n` +
            "Atama Robotu Profil Ayarlarından hesabınızı bağlayabilirsiniz.",
        );
      }
    } else if (/^\/(?:dur|stop)(?:@\w+)?(?:\s|$)/i.test(textMsg)) {
      const { data: members } = await supabase
        .from("career_members")
        .select("firebase_uid, notification_preferences, profile_json")
        .eq("telegram_chat_id", chatId);

      let affected = 0;
      for (const m of members ?? []) {
        const np = jsonObj(m.notification_preferences);
        const pj = jsonObj(m.profile_json);
        const pjNc = jsonObj(pj.notification_channels);
        await supabase
          .from("career_members")
          .update({
            notification_preferences: { ...np, telegram_enabled: false },
            profile_json: {
              ...pj,
              notification_channels: { ...pjNc, telegram_enabled: false },
            },
            updated_at: new Date().toISOString(),
          })
          .eq("firebase_uid", m.firebase_uid);
        affected += 1;
      }

      await sendTelegramReply(
        botToken,
        chatId,
        "⏸️ <b>Telegram Atama Bildirimleri Duraklatıldı</b>\n\n" +
          (affected > 0
            ? "Profiliniz için Telegram anlık uyarıları kapatıldı. Profil Ayarlarından istediğiniz zaman tekrar açabilirsiniz."
            : "Bu Chat ID ile eşleşen aktif bir bildirim kaydı bulunamadı."),
      );
    }

    return new Response(JSON.stringify({ ok: true }), {
      status: 200,
      headers: { ...corsHeaders, "Content-Type": "application/json" },
    });
  } catch {
    return new Response(JSON.stringify({ ok: false, error: "Invalid update payload" }), {
      status: 400,
      headers: { ...corsHeaders, "Content-Type": "application/json" },
    });
  }
});
