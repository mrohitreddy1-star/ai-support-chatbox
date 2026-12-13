import os
from contextlib import asynccontextmanager
from typing import Optional
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.ai.ingestion import ingest_directory
from app.ai.vector_store import vector_store
from app.api import api_router
from app.core.config import Settings, get_settings, settings
from app.core.database import Base, SessionLocal, engine
from app.core.logging_config import logger
from app.crud import crud_user
from app.data.seed_faqs import DEMO_FAQS
import app.models  # noqa: F401
from app.models.faq import FAQ
from app.models.user import User
from app.schemas.user import UserCreate


def bootstrap_admin(
    db: Session,
    settings_obj: Optional[Settings] = None,
) -> Optional[User]:
    """
    Safely bootstrap an initial administrator account only when both
    ADMIN_USERNAME and ADMIN_PASSWORD are explicitly configured.
    """
    cfg = settings_obj or get_settings()
    username = (cfg.ADMIN_USERNAME or "").strip()
    password = (cfg.ADMIN_PASSWORD or "").strip()
    email = (cfg.ADMIN_EMAIL or "").strip() or None

    if bool(username) != bool(password):
        raise ValueError(
            "Incomplete administrator bootstrap credentials: both ADMIN_USERNAME and "
            "ADMIN_PASSWORD must be set."
        )
    if not username:
        return None
    if len(password) < 12:
        raise ValueError("ADMIN_PASSWORD must be at least 12 characters long.")

    existing = crud_user.get_user_by_platform_id(db, platform_id=username)
    if existing:
        if not existing.is_admin:
            raise RuntimeError(
                f"Cannot bootstrap administrator '{username}': an existing non-admin "
                "user already uses that username."
            )
        return existing

    admin_user = crud_user.create_user(
        db,
        UserCreate(
            platform_id=username,
            platform="web",
            name="Support Admin",
            email=email,
            password=password,
            is_admin=True,
        ),
    )
    logger.info("Bootstrapped configured administrator account (username: %s).", username)
    return admin_user


def init_db() -> None:
    """Create database tables and seed initial demonstration FAQs and optional admin."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(FAQ).count() == 0:
            for item in DEMO_FAQS:
                db.add(FAQ(**item, is_demo=True))
            db.commit()
            logger.info("Seeded %d demonstration support FAQs.", len(DEMO_FAQS))

        bootstrap_admin(db)

        try:
            all_faqs = db.query(FAQ).all()
            if all_faqs:
                vector_store.sync_faqs(all_faqs)
            docs_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "knowledge_docs")
            ingest_directory(
                docs_dir,
                category="Support Guide",
                origin="bundled",
                skip_if_uploaded=True,
            )
        except Exception as exc:
            logger.warning("Vector store initialization warning: %s", exc)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    logger.info(
        "Started %s v%s (AI mode: %s)",
        settings.PROJECT_NAME,
        settings.VERSION,
        "gemini" if settings.is_gemini_configured else "local_faq_fallback",
    )
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/")
def root():
    return {
        "message": f"Welcome to {settings.PROJECT_NAME} API",
        "docs_url": "/docs",
        "health_url": "/health",
    }


@app.get("/health")
def health_check():
    db_ok = False
    faq_count = 0
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        faq_count = db.query(FAQ).count()
        db_ok = True
    except Exception as exc:
        logger.error("Health check DB error: %s", exc)
    finally:
        db.close()

    vector_chunks = 0
    try:
        vector_chunks = vector_store.count()
    except Exception:
        pass

    return {
        "status": "ok" if db_ok else "degraded",
        "database": "connected" if db_ok else "error",
        "ai_mode": "gemini" if settings.is_gemini_configured else "local_faq_fallback",
        "gemini_configured": settings.is_gemini_configured,
        "telegram_configured": bool(settings.TELEGRAM_BOT_TOKEN),
        "faq_count": faq_count,
        "vector_chunks": vector_chunks,
        "embedding_model": vector_store.EMBEDDING_MODEL_NAME,
    }
