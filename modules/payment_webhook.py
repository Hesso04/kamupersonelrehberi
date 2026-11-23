"""
Kamu Personel Rehberi — Ödeme Sağlayıcı Webhook İşleyici (Shopier & PayTR)
===========================================================================
Shopier (HMAC-SHA256) ve PayTR (merchant_key + merchant_salt HMAC-SHA256)
bildirimlerini kriptografik olarak doğrular ve idempotent biçimde üyenin
plan_tier / plan_expires_at / ai_chat_quota alanlarını yükseltir.
"""

import base64
import hashlib
import hmac
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from sqlalchemy import text
from core.database import engine, get_system_setting


def verify_shopier_signature(payload_str: str, incoming_signature: str, api_secret: str) -> bool:
    """Shopier webhook imza doğrulaması (HMAC-SHA256 hex veya base64)."""
    if not payload_str or not incoming_signature or not api_secret:
        return False
    digest = hmac.new(api_secret.encode("utf-8"), payload_str.encode("utf-8"), hashlib.sha256).digest()
    expected_hex = digest.hex()
    expected_b64 = base64.b64encode(digest).decode("utf-8")
    sig = incoming_signature.strip()
    return hmac.compare_digest(sig.lower(), expected_hex.lower()) or hmac.compare_digest(sig, expected_b64)


def verify_paytr_hash(
    merchant_oid: str,
    status: str,
    total_amount: str,
    merchant_salt: str,
    merchant_key: str,
    incoming_hash: str,
) -> bool:
    """PayTR Bildirim URL hash doğrulaması."""
    if not all([merchant_oid, status, total_amount, merchant_salt, merchant_key, incoming_hash]):
        return False
    hash_str = f"{merchant_oid}{merchant_salt}{status}{total_amount}"
    token = base64.b64encode(
        hmac.new(merchant_key.encode("utf-8"), hash_str.encode("utf-8"), hashlib.sha256).digest()
    ).decode("utf-8")
    return hmac.compare_digest(token, incoming_hash.strip())


def apply_verified_payment(
    *,
    provider: str,
    external_ref: str,
    firebase_uid: str,
    plan_tier: str = "pro",
    duration_days: int = 30,
    amount_try: float = 0.0,
    raw_payload: Optional[Dict[str, Any]] = None,
    webhook_secret: Optional[str] = None,
) -> Dict[str, Any]:
    """Doğrulanmış ödemeyi PostgreSQL rpc_apply_payment_webhook üzerinden atomik işler."""
    secret = webhook_secret or get_system_setting("PAYMENT_WEBHOOK_SECRET", "")
    if not secret:
        raise RuntimeError("PAYMENT_WEBHOOK_SECRET tanımlı değil.")
    if plan_tier not in ("free", "pro", "vip"):
        raise ValueError(f"Geçersiz plan_tier: {plan_tier}")

    with engine.begin() as conn:
        res = conn.execute(
            text("""
                SELECT public.rpc_apply_payment_webhook(
                    :secret, :provider, :ext_ref, :uid, :tier, :days, :amount, CAST(:raw AS jsonb)
                )
            """),
            {
                "secret": secret,
                "provider": provider,
                "ext_ref": external_ref,
                "uid": firebase_uid,
                "tier": plan_tier,
                "days": int(duration_days),
                "amount": float(amount_try),
                "raw": json.dumps(raw_payload or {}, ensure_ascii=False),
            },
        ).scalar()
    return res if isinstance(res, dict) else json.loads(res)
