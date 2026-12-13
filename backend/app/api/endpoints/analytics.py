from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.models.analytics import Escalation
from app.models.chat import ChatSession, Feedback, Message
from app.models.faq import FAQ
from app.models.user import User

router = APIRouter()


@router.get("/stats")
def get_analytics_stats(db: Session = Depends(get_db)):
    total_users = db.query(func.count(User.id)).scalar() or 0
    total_sessions = db.query(func.count(ChatSession.id)).scalar() or 0
    total_user_messages = (
        db.query(func.count(Message.id))
        .filter(Message.sender_type == "user")
        .scalar()
        or 0
    )
    total_bot_messages = (
        db.query(func.count(Message.id))
        .filter(Message.sender_type == "bot")
        .scalar()
        or 0
    )
    total_faqs = db.query(func.count(FAQ.id)).scalar() or 0
    pending_escalations = (
        db.query(func.count(Escalation.id))
        .filter(Escalation.status == "pending")
        .scalar()
        or 0
    )
    avg_rating = db.query(func.avg(Feedback.rating)).scalar()

    source_rows = (
        db.query(Message.response_source, func.count(Message.id))
        .filter(Message.sender_type == "bot")
        .group_by(Message.response_source)
        .all()
    )
    source_breakdown = {src or "unknown": count for src, count in source_rows}

    intent_rows = (
        db.query(Message.intent_detected, func.count(Message.id))
        .filter(Message.sender_type == "bot", Message.intent_detected.isnot(None))
        .group_by(Message.intent_detected)
        .all()
    )
    intent_breakdown = {intent: count for intent, count in intent_rows}

    platform_rows = (
        db.query(ChatSession.platform, func.count(ChatSession.id))
        .group_by(ChatSession.platform)
        .all()
    )
    platform_breakdown = {plat: count for plat, count in platform_rows}

    recent_escalations = (
        db.query(Escalation)
        .order_by(Escalation.id.desc())
        .limit(10)
        .all()
    )

    automated_count = (
        source_breakdown.get("ai", 0) + source_breakdown.get("faq", 0)
    )
    deflection_rate = (
        round((automated_count / total_bot_messages) * 100, 1)
        if total_bot_messages > 0
        else 0.0
    )

    return {
        "total_queries": total_user_messages,
        "total_bot_responses": total_bot_messages,
        "total_sessions": total_sessions,
        "active_users": total_users,
        "total_faqs": total_faqs,
        "pending_escalations": pending_escalations,
        "deflection_rate": deflection_rate,
        "avg_rating": round(float(avg_rating), 2) if avg_rating is not None else None,
        "ai_mode": "gemini" if settings.is_gemini_configured else "local_faq_fallback",
        "source_breakdown": source_breakdown,
        "intent_breakdown": intent_breakdown,
        "platform_breakdown": platform_breakdown,
        "recent_escalations": [
            {
                "id": esc.id,
                "session_id": esc.session_id,
                "reason": esc.reason,
                "status": esc.status,
                "created_at": esc.created_at,
            }
            for esc in recent_escalations
        ],
    }
