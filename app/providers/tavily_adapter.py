import logging
from typing import Optional, List
from tavily import AsyncTavilyClient
from app.config.settings import settings

logger = logging.getLogger(__name__)

class TavilyAdapter:
    def __init__(self):
        # Collect all available API keys for round-robin
        self.api_keys: List[str] = []
        for key in [settings.TAVILY_API_KEY, settings.TAVILY_API_KEY_2, settings.TAVILY_API_KEY_3]:
            if key:
                self.api_keys.append(key)
        
        self.key_index = 0
        self.search_count = 0  # Track total searches for budget awareness
        
        if self.api_keys:
            self.client = AsyncTavilyClient(api_key=self.api_keys[0])
            logger.info(f"Tavily initialized with {len(self.api_keys)} API key(s) ({len(self.api_keys) * 1000} searches/month budget)")
        else:
            self.client = None
            logger.warning("No Tavily API keys configured. Web search will be disabled.")

    def _rotate_key(self):
        """Round-robin to next API key to distribute searches evenly."""
        if len(self.api_keys) <= 1:
            return
        self.key_index = (self.key_index + 1) % len(self.api_keys)
        self.client = AsyncTavilyClient(api_key=self.api_keys[self.key_index])
        logger.debug(f"Rotated to Tavily API key #{self.key_index + 1}")

    async def search(self, query: str, max_results: int = 3) -> Optional[str]:
        """General-purpose search with round-robin key rotation."""
        if not self.client:
            return None
            
        try:
            self.search_count += 1
            logger.info(f"Tavily search #{self.search_count} (key #{self.key_index + 1}/{len(self.api_keys)}): {query[:60]}...")
            
            response = await self.client.search(
                query=query,
                search_depth="basic",
                include_answer=True,
                max_results=max_results
            )
            
            # Rotate to next key for next call
            self._rotate_key()
            
            answer = response.get("answer", "")
            results = response.get("results", [])
            
            context = []
            if answer:
                context.append(f"Summary: {answer}")
                
            for res in results:
                context.append(f"- {res.get('title')}: {res.get('content')}")
                
            return "\n".join(context)
        except Exception as e:
            logger.error(f"Tavily search failed: {e}")
            # Try rotating to next key in case this one hit its limit
            self._rotate_key()
            return None

    async def get_market_news(self, symbol: str) -> Optional[str]:
        """Fetch market news for a specific symbol."""
        base_asset = symbol.replace("USDT", "")
        query = f"{base_asset} crypto price news today"
        return await self.search(query, max_results=2)

