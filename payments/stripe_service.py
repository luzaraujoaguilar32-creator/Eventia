"""Operaciones de Stripe en modo sandbox / pruebas para Eventia."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import stripe
from backend.config import settings


def _is_real_stripe_configured() -> bool:
    secret = (settings.stripe_secret_key or "").strip()
    price_id = (settings.stripe_price_id_premium or "").strip()
    return (
        secret.startswith("sk_test_")
        and price_id.startswith("price_")
        and "tu_" not in secret.lower()
        and "tu_" not in price_id.lower()
    )


def create_checkout_session(user_id: str, customer_email: str) -> dict:
    """Crea una sesión de checkout de Stripe (sandbox real o simulada en modo pruebas)."""
    if _is_real_stripe_configured():
        stripe.api_key = settings.stripe_secret_key
        session = stripe.checkout.Session.create(
            mode="subscription",
            line_items=[{"price": settings.stripe_price_id_premium, "quantity": 1}],
            customer_email=customer_email,
            client_reference_id=user_id,
            success_url=f"{settings.frontend_url}/?payment=success",
            cancel_url=f"{settings.frontend_url}/?payment=cancel",
        )
        return {
            "id": session.id,
            "url": session.url,
            "mode": "stripe_sandbox",
            "status": session.status or "open",
        }

    session_id = f"cs_test_sandbox_{uuid4().hex[:16]}"
    return {
        "id": session_id,
        "url": f"{settings.frontend_url}/?payment=success&session_id={session_id}",
        "mode": "local_sandbox",
        "status": "open",
        "customer_email": customer_email,
        "client_reference_id": user_id,
        "created_at": datetime.now(timezone(timedelta(hours=-6))).isoformat(),
    }