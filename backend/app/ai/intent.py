import re
from typing import Tuple

GREETING_PATTERNS = {
    "hi", "hello", "hey", "hii", "helo", "hola", "namaste",
    "good morning", "good afternoon", "good evening", "howdy",
}

FAREWELL_PATTERNS = {
    "bye", "goodbye", "see you", "cya", "take care", "exit", "quit",
}

THANKS_PATTERNS = {
    "thanks", "thank you", "thx", "ty", "appreciate it", "helpful",
}

ESCALATION_KEYWORDS = [
    "human", "agent", "person", "representative", "support team",
    "escalate", "talk to someone", "speak to someone", "real person",
    "manager", "supervisor", "mentor contact",
]

NEGATIVE_WORDS = {
    "angry", "frustrated", "broken", "terrible", "worst", "useless",
    "hate", "stuck", "annoying", "awful", "horrible", "not working",
    "stupid", "pathetic",
}

POSITIVE_WORDS = {
    "thanks", "thank", "great", "awesome", "helpful", "good",
    "nice", "love", "perfect", "cool", "amazing", "works",
}


def detect_intent_and_sentiment(message: str) -> Tuple[str, float]:
    """
    Classify user intent and compute a lightweight sentiment score (-1.0 to +1.0).
    Returns (intent, sentiment_score).
    """
    text = message.strip().lower()
    clean_text = re.sub(r"[^\w\s]", "", text).strip()

    # Sentiment estimation
    words = set(clean_text.split())
    pos_hits = len(words & POSITIVE_WORDS)
    neg_hits = len(words & NEGATIVE_WORDS)
    if "not working" in text or "doesn't work" in text or "cant " in clean_text:
        neg_hits += 1
    sentiment = 0.0
    if pos_hits or neg_hits:
        sentiment = round((pos_hits - neg_hits) / max(pos_hits + neg_hits, 1), 2)

    # 1. Explicit escalation check
    if any(kw in text for kw in ESCALATION_KEYWORDS):
        return "ESCALATE", min(sentiment, -0.2) if sentiment == 0 else sentiment

    # 2. Pure greeting
    if clean_text in GREETING_PATTERNS or (
        len(clean_text.split()) <= 3
        and any(clean_text.startswith(g) for g in ("hi ", "hello ", "hey "))
        and "?" not in text
    ):
        return "GREETING", max(sentiment, 0.3)

    # 3. Thanks / Appreciation
    if clean_text in THANKS_PATTERNS or (
        len(clean_text.split()) <= 4 and any(t in clean_text for t in ("thank you", "thanks"))
    ):
        return "THANKS", max(sentiment, 0.5)

    # 4. Farewell
    if clean_text in FAREWELL_PATTERNS:
        return "FAREWELL", max(sentiment, 0.2)

    # 5. Very short / non-alphabetic unclear input
    alpha_chars = re.sub(r"[^a-zA-Z]", "", text)
    if len(alpha_chars) < 2:
        return "UNCLEAR", sentiment

    return "FAQ", sentiment
