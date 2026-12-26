from __future__ import annotations

import hmac
import hashlib
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import PaymentOrder, Subscription, SubscriptionPlan, UsageLog, WebhookEvent


def current_period_ym() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


def get_active_subscription(db: Session, user_id: str) -> Subscription | None:
    now = datetime.now(timezone.utc)
    sub = (
        db.query(Subscription)
        .filter(Subscription.user_id == user_id, Subscription.status == "active")
        .order_by(Subscription.created_at.desc())
        .first()
    )
    if sub and sub.current_period_end:
        end = sub.current_period_end
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        if end < now:
            sub.status = "expired"
            db.commit()
            return None
    return sub


def get_effective_plan(db: Session, user_id: str) -> SubscriptionPlan:
    sub = get_active_subscription(db, user_id)
    code = sub.plan_code if sub else "free"
    plan = db.query(SubscriptionPlan).filter(SubscriptionPlan.code == code).first()
    if plan:
        return plan
    fallback = db.query(SubscriptionPlan).filter(SubscriptionPlan.code == "free").first()
    if not fallback:
        raise HTTPException(status_code=500, detail="Default subscription plans are not seeded.")
    return fallback


def get_usage_summary(db: Session, user_id: str) -> dict:
    plan = get_effective_plan(db, user_id)
    period = current_period_ym()
    limits: dict = plan.limits_json or {}
    rows = (
        db.query(UsageLog.feature_key, func.sum(UsageLog.units))
        .filter(UsageLog.user_id == user_id, UsageLog.period_ym == period)
        .group_by(UsageLog.feature_key)
        .all()
    )
    used_map = {k: int(v or 0) for k, v in rows}
    return {
        "plan_code": plan.code,
        "plan_name": plan.name,
        "period_ym": period,
        "limits": limits,
        "usage": {k: used_map.get(k, 0) for k in limits.keys()} | used_map,
    }


def check_and_consume_quota(
    db: Session,
    user_id: str,
    feature_key: str,
    provider_used: str = "mock",
    estimated_cost_usd: float = 0.0,
) -> None:
    plan = get_effective_plan(db, user_id)
    limit = (plan.limits_json or {}).get(feature_key)
    period = current_period_ym()
    if limit is not None and limit >= 0:
        used = (
            db.query(func.coalesce(func.sum(UsageLog.units), 0))
            .filter(
                UsageLog.user_id == user_id,
                UsageLog.feature_key == feature_key,
                UsageLog.period_ym == period,
            )
            .scalar()
        )
        if int(used) >= int(limit):
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail=(
                    f"Monthly quota reached for '{feature_key}' ({used}/{limit}) on the {plan.name} plan. "
                    "Upgrade to Pro for higher limits."
                ),
            )
    db.add(
        UsageLog(
            user_id=user_id,
            feature_key=feature_key,
            period_ym=period,
            units=1,
            provider_used=provider_used,
            estimated_cost_usd=estimated_cost_usd,
        )
    )
    db.commit()


def create_payment_order(db: Session, user_id: str, plan_code: str) -> PaymentOrder:
    settings = get_settings()
    plan = db.query(SubscriptionPlan).filter(SubscriptionPlan.code == plan_code, SubscriptionPlan.is_active.is_(True)).first()
    if not plan or plan.price_inr_paise <= 0:
        raise HTTPException(status_code=400, detail="Select a valid paid subscription plan.")

    invoice_ref = f"JM-{datetime.now(timezone.utc).strftime('%Y%m')}-{uuid.uuid4().hex[:8].upper()}"
    provider = settings.billing_mode

    if provider == "razorpay_test" and settings.razorpay_key_id and settings.razorpay_key_secret:
        import httpx

        with httpx.Client(timeout=15.0) as client:
            resp = client.post(
                "https://api.razorpay.com/v1/orders",
                auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
                json={
                    "amount": plan.price_inr_paise,
                    "currency": "INR",
                    "receipt": invoice_ref,
                    "notes": {"user_id": user_id, "plan_code": plan.code},
                },
            )
            resp.raise_for_status()
            rzp_order_id = resp.json()["id"]
    else:
        provider = "mock"
        rzp_order_id = f"order_mock_{uuid.uuid4().hex[:14]}"

    order = PaymentOrder(
        user_id=user_id,
        plan_code=plan.code,
        amount_inr_paise=plan.price_inr_paise,
        currency="INR",
        provider=provider,
        razorpay_order_id=rzp_order_id,
        invoice_ref=invoice_ref,
        status="created",
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def activate_subscription_for_order(db: Session, order: PaymentOrder) -> Subscription:
    plan = db.query(SubscriptionPlan).filter(SubscriptionPlan.code == order.plan_code).first()
    days = 365 if (plan and plan.interval == "year") else 30
    now = datetime.now(timezone.utc)

    # Mark existing active subs as replaced/expired cleanly
    prev_subs = (
        db.query(Subscription)
        .filter(Subscription.user_id == order.user_id, Subscription.status == "active")
        .all()
    )
    for prev in prev_subs:
        prev.status = "expired"

    sub = Subscription(
        user_id=order.user_id,
        plan_code=order.plan_code,
        status="active",
        current_period_start=now,
        current_period_end=now + timedelta(days=days),
        cancel_at_period_end=False,
        razorpay_order_id=order.razorpay_order_id,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub


def verify_order_payment(
    db: Session,
    *,
    user_id: str,
    razorpay_order_id: str,
    razorpay_payment_id: str,
    razorpay_signature: str,
) -> tuple[PaymentOrder, Subscription]:
    settings = get_settings()
    order = (
        db.query(PaymentOrder)
        .filter(PaymentOrder.razorpay_order_id == razorpay_order_id, PaymentOrder.user_id == user_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Payment order not found.")

    if order.status == "paid":
        existing_sub = get_active_subscription(db, user_id)
        if existing_sub:
            return order, existing_sub

    secret = settings.razorpay_key_secret if order.provider == "razorpay_test" else settings.jwt_secret_key
    msg = f"{razorpay_order_id}|{razorpay_payment_id}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()

    if not hmac.compare_digest(expected, razorpay_signature):
        order.status = "failed"
        order.failure_reason = "Invalid payment signature."
        db.commit()
        raise HTTPException(status_code=400, detail="Payment signature verification failed.")

    order.razorpay_payment_id = razorpay_payment_id
    order.signature_verified = True
    order.status = "paid"
    order.verified_at = datetime.now(timezone.utc)
    db.commit()

    sub = activate_subscription_for_order(db, order)
    return order, sub


def process_webhook_event(
    db: Session,
    *,
    event_id: str,
    event_type: str,
    payload: dict,
    signature_verified: bool,
) -> dict:
    if not signature_verified:
        raise HTTPException(status_code=400, detail="Invalid webhook signature.")

    dup = db.query(WebhookEvent).filter(WebhookEvent.event_id == event_id).first()
    if dup:
        return {"status": "ignored_duplicate", "event_id": event_id}

    db.add(
        WebhookEvent(
            provider="razorpay",
            event_id=event_id,
            event_type=event_type,
            signature_verified=True,
            payload_json=payload,
        )
    )
    db.flush()

    payment_entity = ((payload.get("payload") or {}).get("payment") or {}).get("entity") or {}
    order_id = payment_entity.get("order_id")
    payment_id = payment_entity.get("id")

    if order_id:
        order = db.query(PaymentOrder).filter(PaymentOrder.razorpay_order_id == order_id).first()
        if order:
            if event_type in ("payment.captured", "order.paid"):
                if order.status != "paid":
                    order.status = "paid"
                    order.razorpay_payment_id = payment_id or order.razorpay_payment_id
                    order.signature_verified = True
                    order.verified_at = datetime.now(timezone.utc)
                    activate_subscription_for_order(db, order)
            elif event_type == "payment.failed":
                order.status = "failed"
                order.failure_reason = str(payment_entity.get("error_description") or "Payment failed")[:250]

    db.commit()
    return {"status": "processed", "event_id": event_id, "event_type": event_type}
