import logging
from typing import Optional
from openai import AsyncOpenAI
from app.core.config import settings

logger = logging.getLogger(__name__)


class OpenAIClientManager:
    """Manager for OpenAI client lifecycle and operations."""

    def __init__(self, api_key: Optional[str] = None):
        self._api_key = api_key or settings.OPENAI_API_KEY
        self._client: Optional[AsyncOpenAI] = None

    @property
    def is_configured(self) -> bool:
        return bool(self._api_key and self._api_key.strip())

    def get_client(self) -> AsyncOpenAI:
        if not self.is_configured:
            logger.warning("OpenAI API Key is not configured. Requests will fail if invoked.")
        if self._client is None:
            self._client = AsyncOpenAI(api_key=self._api_key or "sk-dummy-key")
        return self._client


openai_manager = OpenAIClientManager()
