from typing import Any, Dict, List
from sqlalchemy.orm import Session
from app.ai.intent import detect_intent_and_sentiment
from app.ai.knowledge_base import search_faqs_with_scores
from app.ai.llm_setup import gemini_client
from app.ai.prompts import build_rag_prompt
from app.ai.vector_store import vector_store
from app.core.config import settings
from app.core.logging_config import logger
from app.crud import crud_chat
from app.models.faq import FAQ

# Score thresholds are intentionally separated by retriever scale:
# - TF-IDF score (0.0-1.0) combines weighted lexical cosine + keyword overlap.
# - ChromaDB score (0.0-1.0) is 1.0 - cosine_distance over all-MiniLM-L6-v2 vectors.
FAQ_MATCH_THRESHOLD = 0.18
FAQ_STRONG_THRESHOLD = 0.45
VECTOR_STRONG_THRESHOLD = 0.45


def _default_suggestions(db: Session, limit: int = 3) -> List[str]:
    faqs = db.query(FAQ).order_by(FAQ.id.asc()).limit(limit).all()
    return [f.question for f in faqs]


def _retrieve_context(
    db: Session,
    user_message: str,
) -> Dict[str, Any]:
    """
    Retrieve relevant context from ChromaDB (primary semantic vector search)
    and SQL TF-IDF (complementary / fallback retriever).
    """
    vector_hits: List[Dict[str, Any]] = []
    try:
        raw_hits = vector_store.query(user_message, top_k=settings.RAG_TOP_K)
        vector_hits = [
            hit for hit in raw_hits if hit["score"] >= settings.RAG_MIN_SIMILARITY
        ]
    except Exception as exc:
        logger.warning("ChromaDB query failed; falling back to TF-IDF: %s", exc)

    tfidf_matches = search_faqs_with_scores(db, user_message, top_k=3)

    context_blocks: List[str] = []
    sources: List[Dict[str, Any]] = []
    seen_keys: set[str] = set()

    for hit in vector_hits:
        meta = hit.get("metadata") or {}
        src_name = str(meta.get("source", "knowledge_base"))
        chunk_idx = meta.get("chunk_index")
        key = f"{src_name}:{meta.get('faq_id', chunk_idx)}"
        seen_keys.add(key)

        context_blocks.append(
            f"[Source: {src_name} | Category: {meta.get('category', 'General')} | Relevance: {hit['score']:.2f}]\n"
            f"{hit['content']}"
        )
        sources.append(
            {
                "source": src_name,
                "source_type": meta.get("source_type", "document"),
                "category": meta.get("category", "General"),
                "score": hit["score"],
                "chunk_index": chunk_idx,
                "faq_id": meta.get("faq_id"),
                "question": meta.get("question"),
                "snippet": hit["content"][:220],
            }
        )

    for m in tfidf_matches:
        if m["score"] < 0.1:
            continue
        faq = m["faq"]
        key = f"faq_database:{faq.id}"
        if key in seen_keys:
            continue
        seen_keys.add(key)
        context_blocks.append(
            f"[Source: faq_database | Category: {faq.category} | Relevance: {m['score']:.2f}]\n"
            f"Q: {faq.question}\nA: {faq.answer}"
        )
        sources.append(
            {
                "source": "faq_database",
                "source_type": "faq",
                "category": faq.category,
                "score": m["score"],
                "chunk_index": None,
                "faq_id": faq.id,
                "question": faq.question,
                "snippet": faq.answer[:220],
            }
        )

    return {
        "vector_hits": vector_hits,
        "tfidf_matches": tfidf_matches,
        "context_text": "\n\n".join(context_blocks),
        "sources": sources,
    }


def process_chat_message(
    db: Session,
    user_message: str,
    session_id: int,
    chat_history: str = "",
) -> Dict[str, Any]:
    """
    Unified Intent + ChromaDB Vector RAG + TF-IDF Fallback + Gemini pipeline.
    """
    intent, sentiment = detect_intent_and_sentiment(user_message)
    retrieval = _retrieve_context(db, user_message)
    vector_hits = retrieval["vector_hits"]
    matches = retrieval["tfidf_matches"]
    rag_context = retrieval["context_text"]
    sources = retrieval["sources"]

    top_match = matches[0] if matches else None
    top_score = float(top_match["score"]) if top_match else 0.0
    top_faq: FAQ | None = top_match["faq"] if top_match else None

    suggestions = [m["faq"].question for m in matches if m["score"] >= 0.1]
    if not suggestions:
        suggestions = _default_suggestions(db, limit=3)

    # 1. Explicit human escalation
    if intent == "ESCALATE":
        crud_chat.create_escalation(
            db,
            session_id=session_id,
            reason=f"User requested human escalation: {user_message[:300]}",
        )
        logger.info("Session %s escalated to human support queue.", session_id)
        return {
            "response": (
                "I've logged an escalation request for your conversation so a human support "
                "mentor can review your case. While you wait, please share any error screenshots "
                "or your registered email (without passwords) if relevant."
            ),
            "response_source": "fallback",
            "intent": "ESCALATE",
            "confidence": 1.0,
            "sentiment_score": sentiment,
            "matched_faq_id": None,
            "matched_faq_question": None,
            "suggested_questions": suggestions[:2],
            "sources": [],
        }

    # 2. Conversational greeting / thanks / farewell
    if intent == "GREETING":
        return {
            "response": (
                "Hello! Welcome to the Cloud Counselage AI Support Assistant. "
                "I can help with Account Support, Login Problems, Technical Issues, "
                "Internship Program Info, and Troubleshooting. What can I help you with today?"
            ),
            "response_source": "fallback",
            "intent": "GREETING",
            "confidence": 1.0,
            "sentiment_score": sentiment,
            "matched_faq_id": None,
            "matched_faq_question": None,
            "suggested_questions": _default_suggestions(db, limit=3),
            "sources": [],
        }

    if intent == "THANKS":
        return {
            "response": (
                "You're welcome! Let me know if you have any other questions about your "
                "account, login, or internship tasks."
            ),
            "response_source": "fallback",
            "intent": "THANKS",
            "confidence": 1.0,
            "sentiment_score": sentiment,
            "matched_faq_id": None,
            "matched_faq_question": None,
            "suggested_questions": [],
            "sources": [],
        }

    if intent == "FAREWELL":
        return {
            "response": (
                "Goodbye! Feel free to return anytime if you need more support with your internship."
            ),
            "response_source": "fallback",
            "intent": "FAREWELL",
            "confidence": 1.0,
            "sentiment_score": sentiment,
            "matched_faq_id": None,
            "matched_faq_question": None,
            "suggested_questions": [],
            "sources": [],
        }

    # 3. Handle clearly nonsensical / too-short input before calling LLM
    if intent == "UNCLEAR":
        return {
            "response": (
                "I didn't quite catch that. Could you describe your question in a few words? "
                "For example, you can ask about password resets, account activation, task uploads, "
                "or certificates."
            ),
            "response_source": "fallback",
            "intent": "UNCLEAR",
            "confidence": 0.2,
            "sentiment_score": sentiment,
            "matched_faq_id": None,
            "matched_faq_question": None,
            "suggested_questions": _default_suggestions(db, limit=3),
            "sources": [],
        }

    # 4. Try Generative AI (Gemini RAG) when valid credentials are configured
    best_score = max(
        [top_score] + [float(h["score"]) for h in vector_hits]
    )

    if gemini_client.is_available():
        try:
            prompt = build_rag_prompt(
                user_message=user_message,
                faq_context=rag_context,
                chat_history=chat_history,
            )
            ai_text = gemini_client.generate(prompt)
            logger.info(
                "Session %s answered via Gemini RAG (best_score=%.2f, sources=%d).",
                session_id,
                best_score,
                len(sources),
            )
            return {
                "response": ai_text,
                "response_source": "ai",
                "intent": intent,
                "confidence": round(max(best_score, 0.75), 2),
                "sentiment_score": sentiment,
                "matched_faq_id": top_faq.id if top_faq and top_score >= FAQ_MATCH_THRESHOLD else None,
                "matched_faq_question": top_faq.question if top_faq and top_score >= FAQ_MATCH_THRESHOLD else None,
                "suggested_questions": [m["faq"].question for m in matches[1:3]] if matches else [],
                "sources": sources,
            }
        except Exception as exc:
            logger.warning(
                "Gemini failed for session %s (%s). Falling back to local retrieval.",
                session_id,
                exc,
            )

    # 5. Local Retrieval Fallback (TF-IDF FAQ match vs. ChromaDB semantic hit)
    # Strategy: Do not compare raw TF-IDF and ChromaDB scores as calibrated probabilities.
    # Instead, let a strong semantic document hit (>= VECTOR_STRONG_THRESHOLD) take precedence
    # over a weak/moderate TF-IDF FAQ hit (< FAQ_STRONG_THRESHOLD).
    top_vector = vector_hits[0] if vector_hits else None
    top_vector_meta = (top_vector.get("metadata") or {}) if top_vector else {}
    is_strong_doc_hit = bool(
        top_vector
        and top_vector_meta.get("source_type") != "faq"
        and float(top_vector["score"]) >= VECTOR_STRONG_THRESHOLD
    )

    if is_strong_doc_hit and top_score < FAQ_STRONG_THRESHOLD:
        src_label = top_vector_meta.get("source", "Knowledge Document")
        doc_sources = [s for s in sources if s.get("source_type") != "faq"]
        return {
            "response": f"[Source: {src_label}]\n{top_vector['content']}",
            "response_source": "rag",
            "intent": "FAQ",
            "confidence": round(float(top_vector["score"]), 2),
            "sentiment_score": sentiment,
            "matched_faq_id": None,
            "matched_faq_question": None,
            "suggested_questions": suggestions[:2],
            "sources": doc_sources or sources[:1],
        }

    # Prefer FAQ match when strong or when no strong document hit exists
    if top_faq and top_score >= FAQ_MATCH_THRESHOLD:
        logger.info(
            "Session %s answered via Local FAQ match (faq_id=%s, score=%.2f).",
            session_id,
            top_faq.id,
            top_score,
        )
        faq_sources = [
            s
            for s in sources
            if s.get("faq_id") == top_faq.id or float(s.get("score", 0)) >= settings.RAG_MIN_SIMILARITY
        ]
        return {
            "response": top_faq.answer,
            "response_source": "faq",
            "intent": "FAQ",
            "confidence": round(top_score, 2),
            "sentiment_score": sentiment,
            "matched_faq_id": top_faq.id,
            "matched_faq_question": top_faq.question,
            "suggested_questions": [m["faq"].question for m in matches[1:3]],
            "sources": faq_sources,
        }

    # Otherwise check ChromaDB semantic hit (uploaded documents or semantic FAQ match)
    if top_vector and float(top_vector["score"]) >= settings.RAG_MIN_SIMILARITY:
        if top_vector_meta.get("source_type") == "faq" and top_vector_meta.get("faq_id"):
            faq_obj = db.query(FAQ).filter(FAQ.id == int(top_vector_meta["faq_id"])).first()
            if faq_obj:
                return {
                    "response": faq_obj.answer,
                    "response_source": "faq",
                    "intent": "FAQ",
                    "confidence": round(float(top_vector["score"]), 2),
                    "sentiment_score": sentiment,
                    "matched_faq_id": faq_obj.id,
                    "matched_faq_question": faq_obj.question,
                    "suggested_questions": [m["faq"].question for m in matches[:2]],
                    "sources": sources,
                }

        src_label = top_vector_meta.get("source", "Knowledge Document")
        return {
            "response": f"[Source: {src_label}]\n{top_vector['content']}",
            "response_source": "rag",
            "intent": "FAQ",
            "confidence": round(float(top_vector["score"]), 2),
            "sentiment_score": sentiment,
            "matched_faq_id": None,
            "matched_faq_question": None,
            "suggested_questions": suggestions[:2],
            "sources": sources,
        }

    # 6. Unclear / No strong match fallback
    logger.info(
        "Session %s fell back to clarifying response (top_score=%.2f).",
        session_id,
        top_score,
    )
    return {
        "response": (
            "I couldn't find an exact match for that in our knowledge base "
            "(and external Gemini AI is currently unconfigured or offline). "
            "Could you rephrase your question around Account Support, Login Problems, "
            "Technical Issues, or Program Info — or type 'escalate to human' to log a support request?"
        ),
        "response_source": "fallback",
        "intent": "UNCLEAR",
        "confidence": round(top_score, 2),
        "sentiment_score": sentiment,
        "matched_faq_id": None,
        "matched_faq_question": None,
        "suggested_questions": _default_suggestions(db, limit=3),
        "sources": [],
    }
