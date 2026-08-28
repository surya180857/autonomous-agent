"""
Unified LLM Provider Manager.

Supports two providers controlled by the ACTIVE_LLM_PROVIDER env var:
  - 'openrouter': Routes through https://openrouter.ai/api/v1 using rotating API keys.
                  Uses only verified free models (COUNCIL_MODEL_1-4).
  - 'omniroute':  Routes through the local OmniRoute proxy at http://localhost:20128/v1.
                  Uses only verified $0 community-endpoint models (OMNIROUTE_MODEL_1-4).

STRICT $0 COST POLICY:
  - Never falls back to a paid model.
  - If all free models in the active provider's chain fail, reports the failure clearly.
  - Never silently swaps to a paid provider.
"""
import logging
from app.config.settings import settings

logger = logging.getLogger(__name__)


class LLMProviderManager:
    """
    Central adapter that provides correct base_url, headers, and model chains
    based on the configured ACTIVE_LLM_PROVIDER.
    """

    def __init__(self):
        self._openrouter_keys = [
            settings.OPENROUTER_API_KEY,
            settings.OPENROUTER_API_KEY_2,
            settings.OPENROUTER_API_KEY_3,
            settings.OPENROUTER_API_KEY_4,
            settings.OPENROUTER_API_KEY_5,
        ]
        self._openrouter_keys = [k for k in self._openrouter_keys if k]
        self._or_key_index = 0

    @property
    def active_provider(self) -> str:
        return settings.ACTIVE_LLM_PROVIDER.lower().strip()

    @property
    def base_url(self) -> str:
        if self.active_provider == "omniroute":
            return f"{settings.OMNIROUTE_BASE_URL}/chat/completions"
        return f"{settings.OPENROUTER_BASE_URL}/chat/completions"

    def get_headers(self, caller: str = "") -> dict:
        """Returns the correct authorization headers for the active provider."""
        if self.active_provider == "omniroute":
            headers = {"Content-Type": "application/json"}
            if settings.OMNIROUTE_API_KEY:
                headers["Authorization"] = f"Bearer {settings.OMNIROUTE_API_KEY}"
            return headers
        else:
            # OpenRouter with key rotation
            if not self._openrouter_keys:
                logger.warning(f"[{caller}] No OpenRouter API keys configured!")
                return {"Content-Type": "application/json"}
            current_key = self._openrouter_keys[self._or_key_index % len(self._openrouter_keys)]
            return {
                "Authorization": f"Bearer {current_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://autonomous-agent.local",
                "X-Title": "AutonomousAgent"
            }

    def rotate_key(self):
        """Rotate to next OpenRouter API key on 429/402 errors (no-op for OmniRoute)."""
        if self.active_provider == "openrouter" and self._openrouter_keys:
            self._or_key_index = (self._or_key_index + 1) % len(self._openrouter_keys)
            logger.warning(f"OpenRouter key rotated → key index {self._or_key_index}")

    @property
    def free_model_chain(self) -> list[str]:
        """
        Returns the ordered list of verified $0 free models for the active provider.
        Never includes paid models.
        """
        if self.active_provider == "omniroute":
            chain = [
                settings.OMNIROUTE_MODEL_1,
                settings.OMNIROUTE_MODEL_2,
                settings.OMNIROUTE_MODEL_3,
                settings.OMNIROUTE_MODEL_4,
            ]
        else:
            chain = [
                settings.COUNCIL_MODEL_1,
                settings.COUNCIL_MODEL_2,
                settings.COUNCIL_MODEL_3,
                settings.COUNCIL_MODEL_4,
            ]
        # Filter out blanks/None
        return [m for m in chain if m]

    @property
    def key_count(self) -> int:
        """Returns number of available keys (always >= 1 for OmniRoute)."""
        if self.active_provider == "omniroute":
            return 1  # Local proxy, no key rotation needed
        return len(self._openrouter_keys)

    def log_provider_info(self):
        provider = self.active_provider.upper()
        models = ", ".join(self.free_model_chain)
        logger.info(f"[LLMProvider] Active: {provider} | Free Models: {models}")


# Singleton instance used across the application
llm_provider = LLMProviderManager()
