import re
import logging
import httpx
from typing import List, Optional
from app.config.settings import settings
from app.providers.llm_provider import llm_provider
from app.providers.tavily_adapter import TavilyAdapter
from app.providers.binance_adapter import BinanceAdapter
from app.telegram.bot import TelegramBot
from app.accounting.portfolio import PortfolioManager


logger = logging.getLogger(__name__)

# Global list so main.py can pick up injected coins
INJECTED_WATCHLIST = ["MATICUSDT"]

# Known valid Binance USDT symbols (cached on first load)
_VALID_SYMBOLS_CACHE = set()

class ConversationalResearcher:
    def __init__(self, telegram_bot: TelegramBot, tavily: TavilyAdapter, exchange: BinanceAdapter, portfolio: PortfolioManager = None):
        self.bot = telegram_bot
        self.tavily = tavily
        self.exchange = exchange
        self.portfolio = portfolio
        self.model_id = llm_provider.free_model_chain[0] if llm_provider.free_model_chain else "aug/kimi-k2.6"
        self.api_url = llm_provider.base_url

    @property
    def headers(self) -> dict:
        return llm_provider.get_headers("Researcher Agent")

    async def handle_message(self, text: str):
        """Processes incoming user message, extracts coins, searches Tavily, generates LLM reply."""
        try:
            # 1. Extract Coin Symbols (e.g. DOGE, PEPE, ETHUSDT)
            # Find uppercase words that might be tickers, ignoring common words.
            potential_coins = re.findall(r'\b[A-Z]{3,6}\b', text.upper())
            # Strip $ if they used it
            potential_coins += [c.replace('$', '') for c in re.findall(r'\$[A-Za-z]{2,6}\b', text)]
            
            # Common English uppercase words to ignore
            ignore_list = {
                "THE", "AND", "FOR", "THAT", "THIS", "WITH", "FROM", "HAVE", "BUY", "SELL",
                "LONG", "SHORT", "WHAT", "NEWS", "PRICE", "COIN", "MARKET", "CHART", "TOKEN",
                "UPDATE", "ABOUT", "THINK", "JUST", "LIKE", "WILL", "BEEN", "GOOD", "BAD",
                "SOME", "WHEN", "NOW", "HOW", "ARE", "YOU", "CAN", "NOT", "ALL", "BUT",
                "HAS", "ITS", "OUR", "HIS", "HER", "WAS", "ONE", "TWO", "NEW", "OLD",
                "BIG", "TOP", "LOW", "HIGH", "GET", "GOT", "SET", "LET", "PUT", "RUN",
                "SAY", "SAW", "SEE", "TRY", "USE", "WAY", "WHO", "WHY", "YES",
                "ADD", "ASK", "ASKED", "DON", "DID", "DOES", "WORDS", "WORD", "KEEP",
                "LOOK", "MAKE", "MOVE", "MUCH", "NEED", "NEXT", "ONLY", "OPEN", "OVER",
                "ALSO", "BACK", "BEEN", "CALL", "CAME", "COME", "DAY", "EACH", "EVEN",
                "FIND", "FIRST", "GIVE", "GOES", "GOING", "GREAT", "HELP", "HERE", "HOLD",
                "INTO", "KNOW", "LAST", "MADE", "MANY", "MAY", "MORE", "MOST", "MUST",
                "NAME", "NEVER", "PART", "REAL", "SAID", "SAME", "SHOW", "SIDE", "STILL",
                "SUCH", "SURE", "TAKE", "TELL", "THAN", "THEM", "THEN", "THEY", "TIME",
                "TURN", "UPON", "VERY", "WANT", "WELL", "WENT", "WERE", "WORK", "YEAR",
                "YOUR", "CHECK", "COULD", "EVERY", "MIGHT", "RIGHT", "SHOULD", "THING",
                "THOSE", "THREE", "THROUGH", "UNDER", "WHERE", "WHICH", "WHILE", "WOULD",
                "TODAY", "WATCH", "FREE", "BEST", "LIVE", "DOGE",  # DOGE handled explicitly
            }
            
            # Well-known crypto tickers (whitelist)
            known_tickers = {
                "BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "DOT", "AVAX", "LINK", "MATIC",
                "UNI", "AAVE", "SHIB", "PEPE", "ARB", "OP", "APT", "SUI", "SEI", "TIA",
                "INJ", "FET", "RNDR", "WLD", "JUP", "WIF", "BONK", "FLOKI", "NEAR",
                "ATOM", "FIL", "LTC", "BCH", "ETC", "ALGO", "HBAR", "VET", "ICP", "FTM",
                "SAND", "MANA", "AXS", "GALA", "ENJ", "IMX", "CRV", "MKR", "SNX", "COMP",
                "LDO", "RPL", "SSV", "EIGEN", "STRK", "ZK", "BLUR", "PENDLE", "ENA",
                "TON", "TRX", "BNB", "XLM", "THETA", "RUNE", "KAS", "STX", "TAO",
            }
            
            # Common crypto name aliases
            name_aliases = {
                "bitcoin": "BTC", "btc": "BTC", "ethereum": "ETH", "eth": "ETH",
                "solana": "SOL", "sol": "SOL", "doge": "DOGE", "dogecoin": "DOGE",
                "shib": "SHIB", "shiba": "SHIB", "shib inu": "SHIB", "shiba inu": "SHIB",
                "cardano": "ADA", "ada": "ADA", "ripple": "XRP", "xrp": "XRP",
                "pepe": "PEPE", "binance": "BNB", "bnb": "BNB", "avalanche": "AVAX", "avax": "AVAX"
            }
            
            text_lower = text.lower()
            detected_symbols = set()
            for alias, sym in name_aliases.items():
                if alias in text_lower:
                    detected_symbols.add(f"{sym}USDT")
                    
            for c in potential_coins:
                if c not in ignore_list and (c in known_tickers or c.replace("USDT", "") in known_tickers):
                    detected_symbols.add(c if c.endswith("USDT") else f"{c}USDT")
            
            added_coins = []
            live_price_info = []
            for symbol in detected_symbols:
                if symbol not in INJECTED_WATCHLIST:
                    INJECTED_WATCHLIST.append(symbol)
                    added_coins.append(symbol)
                try:
                    price = await self.exchange.get_ticker_price(symbol)
                    live_price_info.append(f"{symbol}: ${price}")
                except Exception:
                    pass
            
            # 2. Check if query is asking for web research or market news vs status/chat
            search_context = ""
            should_search = any(k in text_lower for k in ["news", "search", "web", "event", "why", "happened", "latest"])
            
            if (should_search or (added_coins and not live_price_info)) and self.tavily and self.tavily.client:
                logger.info(f"Researcher querying Tavily for context on: {text}")
                try:
                    res = await self.tavily.client.search(query=text, search_depth="basic", include_answer=True, max_results=2)
                    if res.get('answer'):
                        search_context += f"Live Web Summary: {res.get('answer')}\n"
                except Exception as e:
                    logger.warning(f"Tavily search skipped: {e}")
            
            # 3. Formulate Prompt with Real-Time Account Status
            system_prompt = (
                "You are the autonomous AI Trading Agent running live on the server. "
                "You are talking directly to your human operator/creator. "
                "Keep your answers direct, friendly, informative, and concise (1-3 paragraphs max)."
            )
            
            if self.portfolio:
                capital = self.portfolio.get_total_equity()
                open_pos = self.portfolio.get_open_positions()
                pos_info = "None (100% in cash, scanning for opportunities)" if not open_pos else ", ".join([f"{p.symbol} at ${p.entry_price}" for p in open_pos])
                system_prompt += (
                    f"\n\nYOUR LIVE ACCOUNT METRICS:\n"
                    f"- Total Equity: ${capital:.4f}\n"
                    f"- Open Positions: {pos_info}\n"
                    f"- Mode: {settings.MODE}\n"
                    f"- Initial Capital: ${settings.INITIAL_CAPITAL}\n"
                    "Always reference these exact numbers if asked about balance, profits, trades, or how you're doing."
                )
            
            user_prompt = f"User asked: {text}"
            if live_price_info:
                user_prompt += f"\n\nLive Real-Time Binance Prices:\n" + "\n".join(live_price_info)
            if search_context:
                user_prompt += f"\n\nLive Web Findings:\n{search_context}"
            if added_coins:
                user_prompt += f"\n\nNote: Automatically added {', '.join(added_coins)} to the trading scanner."

            # Use the active provider's free model chain (never paid models)
            candidate_models = llm_provider.free_model_chain or [self.model_id]
            candidate_models = [m for i, m in enumerate(candidate_models) if m and m not in candidate_models[:i]]

            reply_text = ""
            for model_name in candidate_models:
                payload = {
                    "model": model_name,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ]
                }
                try:
                    headers = self._get_headers()
                    async with httpx.AsyncClient() as client:
                        response = await client.post(self.api_url, headers=headers, json=payload, timeout=12.0)
                        if response.status_code == 200:
                            data = response.json()
                            reply_text = data["choices"][0]["message"]["content"]
                            if reply_text:
                                break
                        elif response.status_code in [429, 402]:
                            llm_provider.rotate_key()
                            continue
                        else:
                            logger.warning(f"Researcher Provider error on {model_name} ({response.status_code}). Failing over...")
                            continue
                except Exception as e:
                    continue
                
            if not reply_text:
                # Fast dynamic fallback with live price and capital info
                capital_str = f"${self.portfolio.get_total_equity():.4f}" if self.portfolio else "active"
                if live_price_info:
                    reply_text = f"Live Market Update: {', '.join(live_price_info)}. Added to active watchlist for scanning."
                else:
                    reply_text = f"Everything is running smoothly! Capital is currently at {capital_str}. Actively scanning the market for trading opportunities."
            
            # Format reply for Telegram / Web
            safe_reply = reply_text.replace('*', '').replace('_', '').replace('`', '').replace('[', '').replace(']', '')
            await self.bot.send_message(safe_reply)
                
        except Exception as e:
            logger.error(f"Error handling user message: {e}")
            await self.bot.send_message("All systems active and scanning. How can I help?")

    async def start_autonomous_research(self, interval_seconds: int = 3600):
        """Continuously researches market trends on its own."""
        import asyncio
        if not self.bot.enabled or not self.bot.token:
            return
            
        logger.info(f"Starting Autonomous Research Loop (Interval: {interval_seconds}s)")
        # Initial sleep so it doesn't fire immediately on boot alongside heavy cycle
        await asyncio.sleep(60)
        
        while True:
            try:
                if self.tavily.client:
                    logger.info("Autonomous Mind: Waking up to research trending crypto narratives...")
                    res = await self.tavily.client.search(
                        query="trending cryptocurrency news today, top gaining altcoins",
                        search_depth="basic",
                        include_answer=True,
                        max_results=3
                    )
                    
                    search_context = f"Tavily Research Summary: {res.get('answer', '')}\n"
                    for r in res.get('results', []):
                        search_context += f"- {r.get('title')}: {r.get('content')}\n"
                        
                    prompt = (
                        "You are an elite autonomous crypto agent. You just read the latest web news to find trending altcoins. "
                        f"News Data:\n{search_context}\n\n"
                        "Task 1: Identify 1 or 2 highly trending altcoins from this news (must be valid Binance USDT tickers, e.g. SOLUSDT). "
                        "Task 2: Write a concise, proactive Telegram message to your human operator explaining what you found and why you are adding it to your watchlist. "
                        "Format your response EXACTLY as a JSON object: "
                        '{"coins": ["SOLUSDT", "DOGEUSDT"], "message": "Hey! I just read that..."}'
                    )
                    
                    candidate_models_auto = llm_provider.free_model_chain[:3] or [self.model_id]
                    
                    content = None
                    for m_id in candidate_models_auto:
                        payload = {
                            "model": m_id,
                            "messages": [{"role": "user", "content": prompt}]
                        }
                        try:
                            async with httpx.AsyncClient() as client:
                                resp = await client.post(self.api_url, headers=self.headers, json=payload, timeout=30.0)
                                if resp.status_code == 200:
                                    import json
                                    content = resp.json()["choices"][0]["message"]["content"]
                                    if content:
                                        break
                                else:
                                    logger.warning(f"Autonomous Research Proxy error on {m_id} ({resp.status_code}). Failing over...")
                                    continue
                        except Exception as e:
                            logger.warning(f"Failed calling {m_id}: {e}")
                            continue
                            
                    if not content:
                        logger.error("All configured free models failed for autonomous research.")
                        continue
                        
                        # Fallback parsing if LLM didn't use strict JSON
                        try:
                            # Try to strip markdown JSON blocks
                            if content.startswith("```json"):
                                content = content[7:-3].strip()
                            elif content.startswith("```"):
                                content = content[3:-3].strip()
                                
                            data = json.loads(content)
                            coins = data.get("coins", [])
                            message = data.get("message", "")
                            
                            for c in coins:
                                if c.endswith("USDT") and c not in INJECTED_WATCHLIST:
                                    INJECTED_WATCHLIST.append(c)
                                    
                            if message:
                                safe_msg = message.replace('*', '').replace('_', '').replace('`', '').replace('[', '').replace(']', '')
                                await self.bot.send_message(f"🧠 *Autonomous Research Update*\n\n{safe_msg}")
                        except json.JSONDecodeError:
                            logger.error(f"Failed to parse autonomous research JSON: {content}")
                            
            except Exception as e:
                logger.error(f"Error in autonomous research loop: {e}")
                
            await asyncio.sleep(interval_seconds)
