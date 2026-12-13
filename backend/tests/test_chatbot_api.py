from unittest.mock import patch
from app.ai.llm_setup import gemini_client


def test_health_and_seeded_faqs(client):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
    assert data["faq_count"] >= 18
    assert data["ai_mode"] == "local_faq_fallback"


def test_faq_retrieval_and_categories(client):
    res = client.get("/api/v1/faq/")
    assert res.status_code == 200
    faqs = res.json()
    assert len(faqs) >= 18

    cats = client.get("/api/v1/faq/categories")
    assert cats.status_code == 200
    category_names = {c["category"] for c in cats.json()}
    assert "Account Support" in category_names
    assert "Login Problems" in category_names
    assert "Technical Issues" in category_names
    assert "Troubleshooting" in category_names


def test_chat_local_faq_fallback(client):
    res = client.post(
        "/api/v1/chat/webhook",
        json={
            "platform_id": "test-user-faq",
            "platform": "web",
            "message": "I forgot my password how do I reset it?",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["response_source"] == "faq"
    assert body["intent_detected"] == "FAQ"
    assert "Forgot Password" in body["bot_message"]["content"]
    assert body["confidence"] >= 0.18


def test_chat_unclear_query_fallback(client):
    res = client.post(
        "/api/v1/chat/webhook",
        json={
            "platform_id": "test-user-unclear",
            "platform": "web",
            "message": "xyzzyqwerty zzz",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["response_source"] == "fallback"
    assert body["intent_detected"] == "UNCLEAR"
    assert len(body["suggested_questions"]) > 0


def test_chat_greeting_and_escalation(client):
    hello = client.post(
        "/api/v1/chat/webhook",
        json={
            "platform_id": "test-user-greet",
            "platform": "web",
            "message": "Hello!",
        },
    )
    assert hello.status_code == 200
    assert hello.json()["intent_detected"] == "GREETING"
    assert hello.json()["response_source"] == "fallback"

    esc = client.post(
        "/api/v1/chat/webhook",
        json={
            "platform_id": "test-user-greet",
            "platform": "web",
            "session_id": hello.json()["session_id"],
            "message": "Please escalate to a human agent",
        },
    )
    assert esc.status_code == 200
    assert esc.json()["intent_detected"] == "ESCALATE"
    assert "escalation" in esc.json()["bot_message"]["content"].lower()


def test_chat_input_validation(client):
    blank = client.post(
        "/api/v1/chat/webhook",
        json={"platform_id": "u1", "platform": "web", "message": "   "},
    )
    assert blank.status_code == 422

    too_long = client.post(
        "/api/v1/chat/webhook",
        json={"platform_id": "u1", "platform": "web", "message": "a" * 2500},
    )
    assert too_long.status_code == 422


def test_conversation_history_and_clear_chat(client):
    create = client.post(
        "/api/v1/chat/sessions?platform_id=test-history-user&platform=web"
    )
    assert create.status_code == 200
    session_id = create.json()["id"]

    m1 = client.post(
        "/api/v1/chat/webhook",
        json={
            "platform_id": "test-history-user",
            "platform": "web",
            "session_id": session_id,
            "message": "How do I activate my internship portal account?",
        },
    )
    assert m1.status_code == 200

    hist = client.get(f"/api/v1/chat/sessions/{session_id}/messages")
    assert hist.status_code == 200
    assert len(hist.json()) == 2  # user + bot

    cleared = client.delete(f"/api/v1/chat/sessions/{session_id}/messages")
    assert cleared.status_code == 200

    hist_after = client.get(f"/api/v1/chat/sessions/{session_id}/messages")
    assert hist_after.status_code == 200
    assert len(hist_after.json()) == 0


def test_gemini_ai_mode_and_api_failure_fallback(client):
    # 1. When Gemini succeeds, response_source must be 'ai'
    with (
        patch.object(gemini_client, "is_available", return_value=True),
        patch.object(
            gemini_client,
            "generate",
            return_value="AI Answer: Click Forgot Password on the login screen.",
        ) as mock_gen,
    ):
        ok_res = client.post(
            "/api/v1/chat/webhook",
            json={
                "platform_id": "test-gemini-user",
                "platform": "web",
                "message": "How do I reset my password?",
            },
        )
        assert ok_res.status_code == 200
        assert ok_res.json()["response_source"] == "ai"
        assert "AI Answer:" in ok_res.json()["bot_message"]["content"]
        assert mock_gen.called

    # 2. When Gemini fails/throws, system falls back cleanly to local FAQ
    with (
        patch.object(gemini_client, "is_available", return_value=True),
        patch.object(
            gemini_client,
            "generate",
            side_effect=RuntimeError("429 Quota exceeded"),
        ),
    ):
        fb_res = client.post(
            "/api/v1/chat/webhook",
            json={
                "platform_id": "test-gemini-user",
                "platform": "web",
                "message": "My task upload failed on the portal",
            },
        )
        assert fb_res.status_code == 200
        assert fb_res.json()["response_source"] == "faq"
        assert "file size" in fb_res.json()["bot_message"]["content"].lower()


def test_admin_auth_and_faq_crud(client):
    # Unauthenticated POST must fail
    unauth = client.post(
        "/api/v1/faq/",
        json={
            "question": "Test unauth FAQ?",
            "answer": "Should fail.",
            "category": "General Enquiries",
        },
    )
    assert unauth.status_code == 401

    # Login as configured test admin
    login = client.post(
        "/api/v1/auth/admin-login",
        json={"username": "admin", "password": "TestAdminPass!2026"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    created = client.post(
        "/api/v1/faq/",
        headers=headers,
        json={
            "question": "How do I download my internship offer letter?",
            "answer": "[Demo Support Data] Offer letters are available in the Onboarding tab.",
            "category": "Account Support",
            "keywords": "offer letter download onboarding",
        },
    )
    assert created.status_code == 201
    faq_id = created.json()["id"]

    deleted = client.delete(f"/api/v1/faq/{faq_id}", headers=headers)
    assert deleted.status_code == 200


def test_telegram_webhook_and_feedback_and_analytics(client):
    tg = client.post(
        "/api/v1/telegram/webhook",
        json={
            "update_id": 1001,
            "message": {
                "message_id": 1,
                "from": {"id": 99901, "first_name": "Rohit"},
                "chat": {"id": 99901, "type": "private"},
                "text": "I forgot my password",
            },
        },
    )
    assert tg.status_code == 200
    tg_data = tg.json()
    assert tg_data["status"] == "ok"
    assert tg_data["response_source"] == "faq"

    fb = client.post(
        "/api/v1/chat/feedback",
        json={"session_id": tg_data["session_id"], "rating": 5, "comments": "Quick answer!"},
    )
    assert fb.status_code == 200
    assert fb.json()["rating"] == 5

    stats = client.get("/api/v1/analytics/stats")
    assert stats.status_code == 200
    s_data = stats.json()
    assert s_data["total_queries"] >= 1
    assert s_data["pending_escalations"] >= 1
    assert "telegram" in s_data["platform_breakdown"]
