"""Webhook y confirmación de pagos en modo sandbox para Eventia."""

import json
from datetime import datetime, timezone
from fastapi import APIRouter, Request, HTTPException, Depends
from pydantic import BaseModel
import stripe

from backend.config import settings
from backend.database import mongo_db
from backend.auth.security import get_current_user
from backend.services.authorization import ensure_owner_or_staff
from database.postgres.db import SessionLocal, Subscription

router = APIRouter(prefix="/payments", tags=["Pagos"])


class SandboxConfirmRequest(BaseModel):
    session_id: str
    user_id: str
    plan_code: str = "premium_monthly"


def _record_subscription_in_sql(
    user_id: str,
    plan_code: str = "premium_monthly",
    session_id: str | None = None,
) -> None:
    """Actualiza o crea el registro de suscripción en la base relacional si es posible."""
    try:
        uid_int = int(str(user_id))
    except (ValueError, TypeError):
        return

    db = SessionLocal()
    try:
        sub = db.query(Subscription).filter(Subscription.user_id == uid_int).first()
        if sub:
            sub.plan = plan_code
            sub.status = "active"
            if session_id:
                sub.stripe_subscription_id = session_id
        else:
            sub = Subscription(
                user_id=uid_int,
                plan=plan_code,
                status="active",
                stripe_customer_id=f"cus_sandbox_{uid_int}",
                stripe_subscription_id=session_id or f"sub_sandbox_{uid_int}",
            )
            db.add(sub)
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()


def _record_subscription_in_mongo(
    user_id: str,
    plan_code: str = "premium_monthly",
    session_id: str | None = None,
    event_type: str = "sandbox.payment.confirmed",
) -> None:
    now_iso = datetime.now(timezone.utc).isoformat()
    mongo_db["subscriptions"].update_one(
        {"user_id": str(user_id)},
        {
            "$set": {
                "user_id": str(user_id),
                "plan_code": plan_code,
                "status": "active",
                "last_session_id": session_id,
                "last_event": event_type,
                "updated_at": now_iso,
            },
            "$setOnInsert": {
                "created_at": now_iso,
            },
        },
        upsert=True,
    )
    mongo_db["payments"].insert_one({
        "user_id": str(user_id),
        "session_id": session_id,
        "plan_code": plan_code,
        "status": "paid",
        "mode": "sandbox",
        "event_type": event_type,
        "created_at": now_iso,
    })
    _record_subscription_in_sql(
        user_id=user_id,
        plan_code=plan_code,
        session_id=session_id,
    )


@router.post("/sandbox/confirm")
def confirm_sandbox_payment(
    payload: SandboxConfirmRequest,
    current_user: dict = Depends(get_current_user),
):
    """Confirma un pago en modo sandbox y registra la suscripción activa."""
    ensure_owner_or_staff(current_user, str(payload.user_id))
    _record_subscription_in_mongo(
        user_id=payload.user_id,
        plan_code=payload.plan_code,
        session_id=payload.session_id,
        event_type="sandbox.payment.confirmed",
    )
    return {
        "status": "paid",
        "mode": "sandbox",
        "session_id": payload.session_id,
        "user_id": payload.user_id,
        "plan_code": payload.plan_code,
        "subscription_status": "active",
    }


@router.post("/stripe/webhook")
async def stripe_webhook(request: Request):
    """Recibe eventos de webhook de Stripe (o eventos de prueba) y registra el estado."""
    raw_body = await request.body()
    signature = request.headers.get("stripe-signature")

    webhook_secret = (settings.stripe_webhook_secret or "").strip()
    if webhook_secret and signature and "tu_" not in webhook_secret.lower():
        stripe.api_key = settings.stripe_secret_key
        try:
            event = stripe.Webhook.construct_event(raw_body, signature, webhook_secret)
        except Exception as exc:
            raise HTTPException(status_code=400, detail="Webhook no válido.") from exc
    else:
        try:
            event = json.loads(raw_body.decode("utf-8") or "{}")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Payload JSON no válido.") from exc
        if "type" not in event:
            event["type"] = "checkout.session.completed"

    event_type = event.get("type", "unknown")
    data_obj = event.get("data", {}).get("object", {}) if isinstance(event.get("data"), dict) else {}
    client_ref = data_obj.get("client_reference_id")
    session_id = data_obj.get("id")

    if event_type in (
        "checkout.session.completed",
        "customer.subscription.created",
        "customer.subscription.updated",
    ):
        if client_ref:
            _record_subscription_in_mongo(
                user_id=str(client_ref),
                session_id=session_id,
                event_type=event_type,
            )

    return {"received": True, "event_type": event_type}