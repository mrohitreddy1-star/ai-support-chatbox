import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import Settings, get_settings
from app.core.database import Base
from app.core.security import verify_password
from app.crud import crud_user
from app.main import bootstrap_admin
from app.models.user import User
from app.schemas.user import UserCreate


def _make_isolated_session(tmp_path):
    db_file = tmp_path / "sec_test.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    SessionTesting = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionTesting, engine


def test_no_admin_created_without_configured_credentials(tmp_path, monkeypatch):
    SessionTesting, engine = _make_isolated_session(tmp_path)
    monkeypatch.delenv("ADMIN_USERNAME", raising=False)
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    monkeypatch.delenv("ADMIN_EMAIL", raising=False)
    get_settings.cache_clear()

    cfg = Settings(_env_file=None)
    with SessionTesting() as db:
        result = bootstrap_admin(db, settings_obj=cfg)
        assert result is None
        assert db.query(User).count() == 0
    engine.dispose()


def test_partial_or_weak_admin_credentials_rejected(monkeypatch):
    monkeypatch.delenv("ADMIN_USERNAME", raising=False)
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)

    # Username without password
    with pytest.raises(ValidationError):
        Settings(_env_file=None, ADMIN_USERNAME="opsadmin", ADMIN_PASSWORD=None)

    # Password without username
    with pytest.raises(ValidationError):
        Settings(_env_file=None, ADMIN_USERNAME=None, ADMIN_PASSWORD="StrongPassword!123")

    # Password shorter than 12 characters
    with pytest.raises(ValidationError):
        Settings(_env_file=None, ADMIN_USERNAME="opsadmin", ADMIN_PASSWORD="shortpass")


def test_admin_creation_and_idempotent_preservation(tmp_path):
    SessionTesting, engine = _make_isolated_session(tmp_path)
    cfg1 = Settings(
        _env_file=None,
        APP_ENV="development",
        ADMIN_USERNAME="secadmin",
        ADMIN_PASSWORD="InitialStrongPassword!1",
        ADMIN_EMAIL="secadmin@example.com",
    )
    cfg2 = Settings(
        _env_file=None,
        APP_ENV="development",
        ADMIN_USERNAME="secadmin",
        ADMIN_PASSWORD="DifferentStrongPassword!2",
        ADMIN_EMAIL="changed@example.com",
    )

    with SessionTesting() as db:
        created = bootstrap_admin(db, settings_obj=cfg1)
        assert created is not None
        assert created.platform_id == "secadmin"
        assert created.is_admin is True
        assert created.email == "secadmin@example.com"
        assert verify_password("InitialStrongPassword!1", created.password_hash)
        original_hash = created.password_hash

        # Re-running bootstrap with different password/email must NOT overwrite existing admin
        second = bootstrap_admin(db, settings_obj=cfg2)
        assert second is not None
        assert second.id == created.id
        assert second.password_hash == original_hash
        assert second.email == "secadmin@example.com"
        assert second.is_admin is True
    engine.dispose()


def test_existing_non_admin_is_never_promoted(tmp_path):
    SessionTesting, engine = _make_isolated_session(tmp_path)
    cfg = Settings(
        _env_file=None,
        APP_ENV="development",
        ADMIN_USERNAME="regularuser",
        ADMIN_PASSWORD="StrongPassword!2026",
    )

    with SessionTesting() as db:
        crud_user.create_user(
            db,
            UserCreate(
                platform_id="regularuser",
                platform="web",
                name="Regular User",
                password="UserPass123456",
                is_admin=False,
            ),
        )
        with pytest.raises(RuntimeError, match="non-admin"):
            bootstrap_admin(db, settings_obj=cfg)

        user = crud_user.get_user_by_platform_id(db, platform_id="regularuser")
        assert user is not None
        assert user.is_admin is False
    engine.dispose()


def test_production_rejects_default_or_weak_jwt_secrets():
    # Default secret rejected in production
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            APP_ENV="production",
            SECRET_KEY="change-this-secret-key-in-production",
        )

    # Short secret (< 32 chars) rejected in production
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            APP_ENV="production",
            SECRET_KEY="too-short-secret",
        )

    # Strong 32+ char secret accepted in production
    prod_cfg = Settings(
        _env_file=None,
        APP_ENV="production",
        SECRET_KEY="a-very-strong-random-production-secret-key-32chars",
    )
    assert prod_cfg.APP_ENV == "production"


def test_dev_and_test_configs_work_without_admin(monkeypatch):
    monkeypatch.delenv("ADMIN_USERNAME", raising=False)
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)

    dev_cfg = Settings(_env_file=None, APP_ENV="development")
    assert dev_cfg.APP_ENV == "development"
    assert dev_cfg.POSTGRES_PASSWORD == ""
    assert dev_cfg.ADMIN_USERNAME is None

    test_cfg = Settings(_env_file=None, APP_ENV="test")
    assert test_cfg.APP_ENV == "test"
    assert test_cfg.ADMIN_USERNAME is None
