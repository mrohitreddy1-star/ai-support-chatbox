from collections import Counter
import math
import re
from typing import Any, Dict, List
from sqlalchemy.orm import Session
from app.models.faq import FAQ

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does",
    "for", "from", "how", "i", "if", "in", "is", "it", "me", "my", "of",
    "on", "or", "our", "please", "should", "so", "that", "the", "their",
    "there", "this", "to", "us", "was", "we", "what", "when", "where",
    "which", "who", "why", "will", "with", "you", "your",
}

SYNONYMS = {
    "signin": "login",
    "sign": "login",
    "log": "login",
    "pass": "password",
    "pwd": "password",
    "passcode": "password",
    "recover": "reset",
    "forgot": "reset",
    "cert": "certificate",
    "certificates": "certificate",
    "certification": "certificate",
    "bot": "chatbot",
    "mic": "microphone",
    "audio": "voice",
    "speech": "voice",
    "crash": "error",
    "bug": "error",
    "issue": "problem",
    "issues": "problem",
    "problems": "problem",
    "failed": "fail",
    "failing": "fail",
    "account": "profile",
    "human": "agent",
    "mentor": "agent",
    "support": "help",
}


def tokenize(text: str) -> List[str]:
    """Normalize, tokenize, apply lightweight stemming/synonyms, and strip stopwords."""
    if not text:
        return []
    raw_tokens = re.findall(r"[a-z0-9]+", text.lower())
    tokens: List[str] = []
    for tok in raw_tokens:
        if len(tok) <= 1 or tok in STOPWORDS:
            continue
        # Lightweight plural/ing stripping
        if len(tok) > 4 and tok.endswith("ies"):
            tok = tok[:-3] + "y"
        elif len(tok) > 4 and tok.endswith("ing"):
            tok = tok[:-3]
        elif len(tok) > 3 and tok.endswith("s") and not tok.endswith("ss"):
            tok = tok[:-1]
        tok = SYNONYMS.get(tok, tok)
        if tok not in STOPWORDS:
            tokens.append(tok)
    return tokens


def search_faqs_with_scores(
    db: Session, query: str, top_k: int = 3
) -> List[Dict[str, Any]]:
    """
    Search the FAQ table using TF-IDF cosine similarity + keyword overlap.
    Returns a list of dicts sorted by descending relevance score (0.0 to 1.0).
    """
    faqs = db.query(FAQ).all()
    if not faqs:
        return []

    query_tokens = tokenize(query)
    if not query_tokens:
        return []

    # Build weighted token lists per FAQ
    doc_tokens_list: List[List[str]] = []
    doc_question_sets: List[set[str]] = []
    for faq in faqs:
        q_toks = tokenize(faq.question)
        k_toks = tokenize(faq.keywords or "")
        c_toks = tokenize(faq.category)
        a_toks = tokenize(faq.answer)
        # Weight question and keywords higher than long answer prose
        combined = q_toks * 3 + k_toks * 2 + c_toks * 2 + a_toks
        doc_tokens_list.append(combined)
        doc_question_sets.append(set(q_toks) | set(k_toks))

    num_docs = len(faqs)
    df: Counter[str] = Counter()
    for toks in doc_tokens_list:
        df.update(set(toks))

    def tfidf_vector(toks: List[str]) -> Dict[str, float]:
        tf = Counter(toks)
        total = max(len(toks), 1)
        vec: Dict[str, float] = {}
        for term, count in tf.items():
            idf = math.log((num_docs + 1) / (df.get(term, 0) + 1)) + 1.0
            vec[term] = (count / total) * idf
        return vec

    q_vec = tfidf_vector(query_tokens)
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0
    q_set = set(query_tokens)

    scored: List[Dict[str, Any]] = []
    for idx, faq in enumerate(faqs):
        d_vec = tfidf_vector(doc_tokens_list[idx])
        d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0
        dot = sum(q_vec[t] * d_vec.get(t, 0.0) for t in q_vec)
        cosine = dot / (q_norm * d_norm)

        # Direct keyword overlap with question/keywords boosts exact support hits
        overlap = len(q_set & doc_question_sets[idx]) / max(len(q_set), 1)
        combined_score = min(1.0, round(0.65 * cosine + 0.35 * overlap, 4))

        scored.append(
            {
                "faq": faq,
                "score": combined_score,
            }
        )

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:top_k]
