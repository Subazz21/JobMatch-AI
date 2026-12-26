from __future__ import annotations

import hashlib
import hmac
import json

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, log_audit
from app.core.config import get_settings
from app.core.security import verify_hmac_sha256
from app.db.models import PaymentOrder, Profile, SubscriptionPlan
from app.db.session import get_db
from app.services.billing.service import (
    create_payment_order,
    get_active_subscription,
    get_usage_summary,
    process_webhook_event,
    verify_order_payment,
)

router = APIRouter(prefix="/billing", tags=["Subscriptions & Billing (Test Mode)"])


class CreateOrderRequest(BaseModel):
    plan_code: str = Field(pattern="^(pro_monthly|pro_annual)$")


class VerifyPaymentRequest(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


class MockSignRequest(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str


@router.get("/plans")
def list_plans(db: Session = Depends(get_db)):
    plans = db.query(SubscriptionPlan).filter(SubscriptionPlan.is_active.is_(True)).all()
    order_map = {"free": 0, "pro_monthly": 1, "pro_annual": 2}
    plans.sort(key=lambda p: order_map.get(p.code, 99))
    settings = get_settings()
    return {
        "billing_mode": settings.billing_mode,
        "test_mode_only": True,
        "plans": [
            {
                "code": p.code,
                "name": p.name,
                "description": p.description,
                "price_inr_paise": p.price_inr_paise,
                "price_inr": p.price_inr_paise // 100,
                "interval": p.interval,
                "limits": p.limits_json or {},
                "features": p.features_json or [],
            }
            for p in plans
        ],
    }


@router.get("/me")
def my_billing(user: Profile = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = get_active_subscription(db, user.id)
    orders = (
        db.query(PaymentOrder)
        .filter(PaymentOrder.user_id == user.id)
        .order_by(PaymentOrder.created_at.desc())
        .limit(20)
        .all()
    )
    return {
        "summary": get_usage_summary(db, user.id),
        "subscription": (
            {
                "id": sub.id,
                "plan_code": sub.plan_code,
                "status": sub.status,
                "current_period_start": sub.current_period_start.isoformat(),
                "current_period_end": sub.current_period_end.isoformat() if sub.current_period_end else None,
                "cancel_at_period_end": sub.cancel_at_period_end,
            }
            if sub
            else None
        ),
        "payments": [
            {
                "id": o.id,
                "invoice_ref": o.invoice_ref,
                "plan_code": o.plan_code,
                "amount_inr_paise": o.amount_inr_paise,
                "currency": o.currency,
                "provider": o.provider,
                "razorpay_order_id": o.razorpay_order_id,
                "razorpay_payment_id": o.razorpay_payment_id,
                "status": o.status,
                "signature_verified": o.signature_verified,
                "failure_reason": o.failure_reason,
                "created_at": o.created_at.isoformat(),
            }
            for o in orders
        ],
    }


@router.post("/orders")
def create_order(
    payload: CreateOrderRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    order = create_payment_order(db, user.id, payload.plan_code)
    return {
        "order": {
            "id": order.id,
            "razorpay_order_id": order.razorpay_order_id,
            "invoice_ref": order.invoice_ref,
            "amount_inr_paise": order.amount_inr_paise,
            "currency": order.currency,
            "provider": order.provider,
            "status": order.status,
        },
        "razorpay_key_id": settings.razorpay_key_id if order.provider == "razorpay_test" else None,
        "test_mode_notice": "Simulated/Test-mode checkout only. No real money is charged.",
    }


@router.post("/mock-sign")
def sign_mock_order(
    payload: MockSignRequest,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Helper available ONLY in BILLING_MODE=mock to complete test checkouts without Razorpay keys."""
    settings = get_settings()
    if settings.billing_mode != "mock":
        raise HTTPException(status_code=403, detail="Mock signing is disabled outside mock billing mode.")
    order = (
        db.query(PaymentOrder)
        .filter(PaymentOrder.razorpay_order_id == payload.razorpay_order_id, PaymentOrder.user_id == user.id)
        .first()
    )
    if not order or order.provider != "mock":
        raise HTTPException(status_code=404, detail="Mock order not found.")
    sig = hmac.new(
        settings.jwt_secret_key.encode("utf-8"),
        f"{payload.razorpay_order_id}|{payload.razorpay_payment_id}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return {"razorpay_signature": sig}


@router.post("/verify")
def verify_payment(
    payload: VerifyPaymentRequest,
    request: Request,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order, sub = verify_order_payment(
        db,
        user_id=user.id,
        razorpay_order_id=payload.razorpay_order_id,
        razorpay_payment_id=payload.razorpay_payment_id,
        razorpay_signature=payload.razorpay_signature,
    )
    log_audit(
        db,
        actor_user_id=user.id,
        action="billing.payment_verified",
        resource_type="payment_order",
        resource_id=order.id,
        request=request,
        meta={"plan_code": order.plan_code, "provider": order.provider},
    )
    return {
        "verified": True,
        "order_status": order.status,
        "invoice_ref": order.invoice_ref,
        "subscription": {
            "id": sub.id,
            "plan_code": sub.plan_code,
            "status": sub.status,
            "current_period_end": sub.current_period_end.isoformat() if sub.current_period_end else None,
        },
    }


@router.post("/cancel")
def cancel_subscription(
    request: Request,
    user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sub = get_active_subscription(db, user.id)
    if not sub:
        raise HTTPException(status_code=404, detail="No active paid subscription to cancel.")
    sub.cancel_at_period_end = True
    sub.status = "cancelled"
    db.commit()
    log_audit(db, actor_user_id=user.id, action="billing.subscription_cancelled", resource_type="subscription", resource_id=sub.id, request=request)
    return {"status": "cancelled", "subscription_id": sub.id}


@router.post("/webhook/razorpay")
async def razorpay_webhook(request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    raw_body = await request.body()
    signature = request.headers.get("X-Razorpay-Signature", "")
    event_id = request.headers.get("X-Razorpay-Event-Id") or hashlib.sha256(raw_body).hexdigest()[:32]

    secret = settings.razorpay_webhook_secret or (settings.jwt_secret_key if settings.billing_mode == "mock" else "")
    verified = verify_hmac_sha256(raw_body, signature, secret)

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON webhook body.")

    event_type = str(payload.get("event") or "unknown")
    return process_webhook_event(
        db,
        event_id=event_id,
        event_type=event_type,
        payload=payload,
        signature_verified=verified,
    )
