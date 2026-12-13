from typing import Optional
import google.generativeai as genai
from app.core.config import settings
from app.core.logging_config import logger


class GeminiClient:
    """Lazy, resilient wrapper around the Google Gemini SDK."""

    def __init__(self) -> None:
        self._configured_key: Optional[str] = None
        self._model = None

    def is_available(self) -> bool:
        return settings.is_gemini_configured

    def _get_model(self):
        if not self.is_available():
            return None
        if self._model is None or self._configured_key != settings.GEMINI_API_KEY:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self._model = genai.GenerativeModel(settings.GEMINI_MODEL)
            self._configured_key = settings.GEMINI_API_KEY
        return self._model

    def generate(self, prompt: str) -> str:
        model = self._get_model()
        if model is None:
            raise RuntimeError("Gemini API key is not configured.")
        try:
            response = model.generate_content(prompt)
            text = getattr(response, "text", None)
            if not text or not text.strip():
                raise RuntimeError("Empty response received from Gemini API.")
            return text.strip()
        except Exception as exc:
            logger.warning("Gemini API call failed: %s", exc)
            raise


gemini_client = GeminiClient()
