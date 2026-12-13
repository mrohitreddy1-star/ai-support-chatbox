import os
import shutil
import sys
import pytest
from fastapi.testclient import TestClient

# Ensure backend root is importable
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

# Use an isolated SQLite DB and ChromaDB dir for tests before importing app
TEST_DB_PATH = os.path.join(BACKEND_DIR, "test_chatbot.db")
TEST_CHROMA_DIR = os.path.join(BACKEND_DIR, "test_chroma_db")
if os.path.exists(TEST_DB_PATH):
    os.remove(TEST_DB_PATH)
if os.path.exists(TEST_CHROMA_DIR):
    shutil.rmtree(TEST_CHROMA_DIR, ignore_errors=True)

os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["CHROMA_PERSIST_DIR"] = TEST_CHROMA_DIR
os.environ["SECRET_KEY"] = "test-only-jwt-secret-key-at-least-32-chars-long"
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD"] = "TestAdminPass!2026"
os.environ["ADMIN_EMAIL"] = "admin-test@example.com"
os.environ["GEMINI_API_KEY"] = ""
os.environ["TELEGRAM_BOT_TOKEN"] = ""

from app.core.config import get_settings

get_settings.cache_clear()

from app.main import app, init_db  # noqa: E402
from app.ai.vector_store import vector_store  # noqa: E402
from app.db.redis import redis_manager  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    init_db()
    yield
    vector_store.reset_connection()
    if os.path.exists(TEST_DB_PATH):
        try:
            os.remove(TEST_DB_PATH)
        except OSError:
            pass
    if os.path.exists(TEST_CHROMA_DIR):
        shutil.rmtree(TEST_CHROMA_DIR, ignore_errors=True)


@pytest.fixture()
def client():
    redis_manager._rate_windows.clear()
    with TestClient(app) as test_client:
        yield test_client
