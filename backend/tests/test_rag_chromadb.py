import math
from unittest.mock import patch
import pytest
from app.ai.ingestion import chunk_text, extract_text_from_bytes, ingest_document_bytes
from app.ai.llm_setup import gemini_client
from app.ai.vector_store import ChromaVectorStore


def _build_minimal_pdf_bytes(text: str) -> bytes:
    """Create a valid minimal single-page PDF containing the given ASCII text."""
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream_data = f"BT\n/F1 12 Tf\n72 720 Td\n({escaped}) Tj\nET\n".encode("latin-1")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n"
        ),
        (
            f"4 0 obj\n<< /Length {len(stream_data)} >>\nstream\n".encode("latin-1")
            + stream_data
            + b"endstream\nendobj\n"
        ),
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

    pdf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("latin-1")
    )
    return bytes(pdf)


def _cosine_sim(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


def test_text_extraction_and_chunking_config():
    long_text = " ".join([f"Sentence {i} about internship portal support." for i in range(40)])
    extracted = extract_text_from_bytes("notes.txt", long_text.encode("utf-8"))
    assert "Sentence 0" in extracted

    chunks = chunk_text(extracted, chunk_size=200, chunk_overlap=40)
    assert len(chunks) > 2
    assert all(len(c) <= 200 for c in chunks)

    with pytest.raises(ValueError):
        chunk_text(extracted, chunk_size=100, chunk_overlap=100)

    with pytest.raises(ValueError):
        extract_text_from_bytes("archive.zip", b"123")


def test_pdf_extraction_and_ingestion(tmp_path):
    pdf_bytes = _build_minimal_pdf_bytes(
        "Cloud Counselage Hackathon Policy: Teams submit demos every Friday."
    )
    extracted = extract_text_from_bytes("policy.pdf", pdf_bytes)
    assert "Hackathon Policy" in extracted

    store = ChromaVectorStore(persist_dir=str(tmp_path / "chroma_pdf"), collection_name="pdf_test")
    info = ingest_document_bytes(
        filename="policy.pdf",
        content_bytes=pdf_bytes,
        category="Policy",
        store=store,
    )
    assert info["file_type"] == "pdf"
    assert info["chunks_ingested"] >= 1
    assert store.count() == info["chunks_ingested"]


def test_embedding_dimensions_consistency(tmp_path):
    store = ChromaVectorStore(persist_dir=str(tmp_path / "chroma_emb"), collection_name="emb_test")
    texts = [
        "How do I reset my portal password?",
        "I forgot my login password and need to recover it.",
        "The weather forecast predicts heavy rain tomorrow.",
    ]
    vectors = store.embed_texts(texts)
    assert len(vectors) == 3
    assert all(len(v) == store.EMBEDDING_DIMENSION == 384 for v in vectors)

    sim_related = _cosine_sim(vectors[0], vectors[1])
    sim_unrelated = _cosine_sim(vectors[0], vectors[2])
    assert sim_related > sim_unrelated


def test_chromadb_persistence_across_restart(tmp_path):
    persist_dir = str(tmp_path / "chroma_persist")
    collection = "persist_collection"

    store1 = ChromaVectorStore(persist_dir=persist_dir, collection_name=collection)
    ingest_document_bytes(
        filename="mentorship_schedule.md",
        content_bytes=(
            b"# Mentorship Schedule\n"
            b"Live mentor office hours run every Wednesday at 6 PM IST on Zoom."
        ),
        category="Mentorship",
        store=store1,
    )
    assert store1.count() >= 1

    # Simulate application restart by dropping client/collection handles and re-opening
    store1.reset_connection()
    store2 = ChromaVectorStore(persist_dir=persist_dir, collection_name=collection)
    assert store2.count() >= 1
    hits = store2.query("When are mentor office hours held?", top_k=2)
    assert len(hits) >= 1
    assert "Wednesday" in hits[0]["content"]
    assert hits[0]["metadata"]["source"] == "mentorship_schedule.md"


def test_document_ingest_rag_context_and_end_to_end_chat(client):
    # 1. Unauthenticated ingest must fail
    unauth = client.post(
        "/api/v1/documents/ingest",
        files={"file": ("test.txt", b"Sample content", "text/plain")},
    )
    assert unauth.status_code == 401

    # 2. Admin login
    login = client.post(
        "/api/v1/auth/admin-login",
        json={"username": "admin", "password": "TestAdminPass!2026"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # 3. Ingest a unique Markdown document
    unique_doc = (
        b"# Cloud Counselage Badge Rules\n\n"
        b"Gold Completion Badges are awarded to interns who score at least 90 percent "
        b"across all four capstone milestones and submit their final GitHub repository."
    )
    ing = client.post(
        "/api/v1/documents/ingest",
        headers=headers,
        data={"category": "Badges", "chunk_size": "300", "chunk_overlap": "50"},
        files={"file": ("badge_rules.md", unique_doc, "text/markdown")},
    )
    assert ing.status_code == 201
    ing_data = ing.json()
    assert ing_data["status"] == "ingested"
    assert ing_data["chunks_ingested"] >= 1
    assert ing_data["embedding_dimension"] == 384

    # 4. Verify document listing requires admin auth and includes ingested doc
    unauth_list = client.get("/api/v1/documents/")
    assert unauth_list.status_code == 401

    listing = client.get("/api/v1/documents/", headers=headers)
    assert listing.status_code == 200
    source_names = {s["source"] for s in listing.json()["sources"]}
    assert "badge_rules.md" in source_names

    # 5. Local RAG retrieval (without Gemini key) returns grounded chunk + source
    local_res = client.post(
        "/api/v1/chat/webhook",
        json={
            "platform_id": "rag-local-user",
            "platform": "web",
            "message": "What score is required for Gold Completion Badges?",
        },
    )
    assert local_res.status_code == 200
    local_body = local_res.json()
    assert local_body["response_source"] == "rag"
    assert "90 percent" in local_body["bot_message"]["content"]
    assert any(s["source"] == "badge_rules.md" for s in local_body["sources"])

    # 6. Mocked Gemini verifies retrieved ChromaDB context reaches the LLM prompt
    captured_prompts: list[str] = []

    def fake_generate(prompt: str) -> str:
        captured_prompts.append(prompt)
        return "You need at least 90 percent across all four capstone milestones (Source: badge_rules.md)."

    with (
        patch.object(gemini_client, "is_available", return_value=True),
        patch.object(gemini_client, "generate", side_effect=fake_generate),
    ):
        ai_res = client.post(
            "/api/v1/chat/webhook",
            json={
                "platform_id": "rag-gemini-user",
                "platform": "web",
                "message": "How do interns earn Gold Completion Badges?",
            },
        )
        assert ai_res.status_code == 200
        ai_body = ai_res.json()
        assert ai_body["response_source"] == "ai"
        assert any(s["source"] == "badge_rules.md" for s in ai_body["sources"])
        assert len(captured_prompts) == 1
        assert "badge_rules.md" in captured_prompts[0]
        assert "90 percent" in captured_prompts[0]

    # 7. Delete ingested document cleanly
    deleted = client.delete("/api/v1/documents/badge_rules.md", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["chunks_deleted"] >= 1


def test_malformed_and_empty_uploads_return_400(client):
    login = client.post(
        "/api/v1/auth/admin-login",
        json={"username": "admin", "password": "TestAdminPass!2026"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Corrupted PDF must return 400 (not 500)
    bad_pdf = client.post(
        "/api/v1/documents/ingest",
        headers=headers,
        files={"file": ("corrupt.pdf", b"%PDF-1.4\nnot-valid-pdf-stream", "application/pdf")},
    )
    assert bad_pdf.status_code == 400
    assert "pdf" in bad_pdf.json()["detail"].lower()

    # Empty file must return 400
    empty_txt = client.post(
        "/api/v1/documents/ingest",
        headers=headers,
        files={"file": ("empty.txt", b"   ", "text/plain")},
    )
    assert empty_txt.status_code == 400


def test_protect_faq_vectors_from_document_deletion(client):
    from app.ai.vector_store import vector_store

    login = client.post(
        "/api/v1/auth/admin-login",
        json={"username": "admin", "password": "TestAdminPass!2026"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Attempting to delete reserved faq_database must be rejected
    res = client.delete("/api/v1/documents/faq_database", headers=headers)
    assert res.status_code == 400

    # FAQ vectors must still exist in ChromaDB
    sources_before = {s["source"]: s["chunk_count"] for s in vector_store.list_sources()}
    assert sources_before.get("faq_database", 0) >= 18

    # Upload and delete a normal document; FAQ vectors remain untouched
    client.post(
        "/api/v1/documents/ingest",
        headers=headers,
        files={"file": ("temp_guide.txt", b"Temporary internship guide content.", "text/plain")},
    )
    del_doc = client.delete("/api/v1/documents/temp_guide.txt", headers=headers)
    assert del_doc.status_code == 200

    sources_after = {s["source"]: s["chunk_count"] for s in vector_store.list_sources()}
    assert sources_after.get("faq_database", 0) == sources_before.get("faq_database", 0)


def test_faq_vector_sync_failure_and_reconciliation(client):
    from app.ai.vector_store import vector_store

    login = client.post(
        "/api/v1/auth/admin-login",
        json={"username": "admin", "password": "TestAdminPass!2026"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # 1. Create FAQ with simulated ChromaDB failure -> SQL succeeds, header marks failed
    with patch.object(vector_store, "sync_faqs", side_effect=RuntimeError("Chroma unavailable")):
        created = client.post(
            "/api/v1/faq/",
            headers=headers,
            json={
                "question": "How do I request a mentor change?",
                "answer": "[Demo Support Data] Submit a mentor change ticket in Settings.",
                "category": "General Enquiries",
                "keywords": "mentor change switch",
            },
        )
        assert created.status_code == 201
        assert created.headers.get("X-Vector-Sync-Status") == "failed"
        faq_id = created.json()["id"]

    # 2. Reconcile restores missing vector in ChromaDB
    rec = client.post("/api/v1/faq/reconcile", headers=headers)
    assert rec.status_code == 200
    assert rec.json()["status"] == "reconciled"
    hits = vector_store.query("request a mentor change", top_k=3)
    assert any(h["metadata"].get("faq_id") == faq_id for h in hits)

    # 3. Update FAQ replaces its vector
    updated = client.put(
        f"/api/v1/faq/{faq_id}",
        headers=headers,
        json={"answer": "[Demo Support Data] Email support@example.com for mentor reassignment."},
    )
    assert updated.status_code == 200
    assert updated.headers.get("X-Vector-Sync-Status") == "synced"
    hits_after_update = vector_store.query("mentor reassignment", top_k=3)
    assert any("reassignment" in h["content"] for h in hits_after_update)

    # 4. Delete FAQ removes its vector
    deleted = client.delete(f"/api/v1/faq/{faq_id}", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["vector_sync"] == "synced"


def test_local_fallback_ranking_and_unrelated_query(client):
    login = client.post(
        "/api/v1/auth/admin-login",
        json={"username": "admin", "password": "TestAdminPass!2026"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Upload document with strong semantic content that also mentions "internship" (weak FAQ overlap)
    doc_bytes = (
        b"# Internship Stipend Reimbursement Policy\n\n"
        b"Travel and cloud hardware reimbursements for internship finalists are processed "
        b"on the 15th of each month after submitting original PDF receipts."
    )
    ing = client.post(
        "/api/v1/documents/ingest",
        headers=headers,
        files={"file": ("stipend_reimbursement.md", doc_bytes, "text/markdown")},
    )
    assert ing.status_code == 201

    # Strong semantic document match should not be hidden by a weak FAQ lexical overlap
    rag_res = client.post(
        "/api/v1/chat/webhook",
        json={
            "platform_id": "ranking-test-user",
            "platform": "web",
            "message": "When are cloud hardware reimbursement receipts processed for internship finalists?",
        },
    )
    assert rag_res.status_code == 200
    rag_body = rag_res.json()
    assert rag_body["response_source"] == "rag"
    assert "15th of each month" in rag_body["bot_message"]["content"]
    assert any(s["source"] == "stipend_reimbursement.md" for s in rag_body["sources"])

    # Irrelevant query returns fallback with empty sources
    unrelated = client.post(
        "/api/v1/chat/webhook",
        json={
            "platform_id": "ranking-test-user",
            "platform": "web",
            "message": "quantum bananas orbiting jupiter",
        },
    )
    assert unrelated.status_code == 200
    assert unrelated.json()["response_source"] == "fallback"
    assert unrelated.json()["sources"] == []

    client.delete("/api/v1/documents/stipend_reimbursement.md", headers=headers)


def test_startup_bundled_ingestion_does_not_overwrite_uploaded_doc(tmp_path):
    from app.ai.ingestion import ingest_directory
    from app.ai.vector_store import ChromaVectorStore

    docs_dir = tmp_path / "knowledge_docs"
    docs_dir.mkdir()
    (docs_dir / "guide.md").write_text("BUNDLED VERSION CONTENT", encoding="utf-8")

    store = ChromaVectorStore(persist_dir=str(tmp_path / "chroma"), collection_name="collision_test")
    ingest_document_bytes(
        filename="guide.md",
        content_bytes=b"USER UPLOADED CUSTOM VERSION CONTENT",
        origin="uploaded",
        store=store,
    )

    ingest_directory(str(docs_dir), origin="bundled", skip_if_uploaded=True, store=store)
    hits = store.query("CUSTOM VERSION CONTENT", top_k=1)
    assert len(hits) == 1
    assert "USER UPLOADED CUSTOM VERSION CONTENT" in hits[0]["content"]
    assert hits[0]["metadata"]["origin"] == "uploaded"
