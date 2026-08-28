import logging
import httpx
from typing import List, Set
from app.config.settings import settings

logger = logging.getLogger(__name__)

async def get_live_free_models() -> Set[str]:
    """Fetches live OpenRouter catalog and returns a set of model IDs that are completely free."""
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get("https://openrouter.ai/api/v1/models", timeout=15.0)
            resp.raise_for_status()
            data = resp.json().get("data", [])
            
            free_models = set()
            for m in data:
                pricing = m.get("pricing", {})
                # Some models have '0' and some have '0.0', ensure we catch free models
                if pricing.get("prompt") in ["0", "0.0", 0, 0.0]:
                    free_models.add(m["id"])
            return free_models
    except Exception as e:
        logger.error(f"Failed to fetch live free models from OpenRouter: {e}")
        return set()

async def validate_council_models(configured: List[str]) -> List[str]:
    """Validates the configured council models against the live free catalog."""
    live_free = await get_live_free_models()
    
    if not live_free:
        # If the API call failed, fallback to configured models to avoid breaking the agent
        logger.warning("Could not fetch live models. Falling back to configured models.")
        return configured
        
    valid = [m for m in configured if m in live_free and m is not None]
    
    dropped = set([m for m in configured if m is not None]) - set(valid)
    if dropped:
        logger.warning(f"Dropping unavailable/non-free council models: {dropped}")
        
    if not valid:
        logger.error("CRITICAL: No live free council models remain! Agent will have degraded capabilities.")
    else:
        logger.info(f"Active Council Models: {valid}")
        
    return valid
