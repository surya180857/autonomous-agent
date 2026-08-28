import json
import logging
import ast
import httpx
import asyncio
from typing import Optional, Dict, Any
from app.config.settings import settings
from app.providers.llm_provider import llm_provider


logger = logging.getLogger(__name__)

class MetaProgrammer:
    def __init__(self, model_id: Optional[str] = None):
        self.model_id = model_id or settings.COUNCIL_MODEL_1 or "nvidia/nemotron-3.5-lightning:free"

    def _get_headers(self, model_name: str) -> Dict[str, str]:
        return llm_provider.get_headers("MetaProgrammer")

    def _get_api_url(self, model_name: str) -> str:
        return llm_provider.base_url

    async def generate_strategy(self, market_data: Dict[str, Any], ledger_history: str) -> Optional[str]:

        prompt = f"""You are an elite quantitative AI developer writing a Python trading strategy for an autonomous crypto agent.

CRITICAL CONTEXT:
- The agent has ${ledger_history.split(chr(10))[0].replace('Current Capital: ', '')} and needs to ACTIVELY find trades to survive.
- Data uses 15-MINUTE candles (not hourly). On 15m candles, a 0.1-0.3% move is common, 0.5%+ is significant.
- {ledger_history}

MARKET DATA (15-minute candles, oldest first):
{json.dumps(market_data, indent=2, default=str)}

RULES:
1. recent_klines[-1] is the NEWEST candle. recent_klines[0] is the OLDEST.
2. Use at least TWO indicators (e.g. EMA crossover + volume surge, or RSI + momentum).
4. IMPORTANT FEE MATH: Binance charges 0.1% per trade (0.2% round trip). To WIN trades, your BUY signal MUST target breakouts or momentum shifts that will yield AT LEAST 0.3% to 0.5% profit. Do not buy into tiny 0.05% noise or you will bleed capital to fees!
5. SELL threshold should be a strict Take Profit (e.g., +0.5%) or a tight Stop Loss (e.g., -0.2%) to protect capital.
5. Strength should reflect confidence: 0.6-0.7 for weak signals, 0.8+ for strong. (Only >0.70 gets executed, so return >=0.75 if you want the trade to happen!)
6. Include a clear "reason" string in the metadata explaining the signal.

Write ONLY valid Python code. No markdown, no backticks, no explanations. Just the code.
The code MUST follow this template:

import logging
from decimal import Decimal
from typing import Dict, Any
from app.strategies.base import Strategy, Signal

logger = logging.getLogger(__name__)

class DynamicStrategy(Strategy):
    def generate_signal(self, market_data: Dict[str, Any]) -> Signal:
        symbol = market_data.get('symbol', 'UNKNOWN')
        recent_klines = market_data.get('recent_klines', [])
        
        if len(recent_klines) < 5:
            return Signal(symbol=symbol, action="HOLD", strength=0.5, metadata={{"reason": "Insufficient data"}})
        
        # YOUR STRATEGY LOGIC HERE
        # Use EMA, momentum, volume analysis, RSI-like indicators
        # Remember: 15-minute candles, crypto volatility, survival depends on finding trades
        
        action = "HOLD"
        strength = 0.5
        return Signal(symbol=symbol, action=action, strength=strength, metadata={{"reason": "Explain your signal"}})
        """

        # Use the active provider's free model chain (never paid models)
        candidate_models = llm_provider.free_model_chain or [
            "oc/qwen3.6-plus-free",
            "tllm/openrouter_deepseek_r1",
            "aug/kimi-k2.6"
        ]
        logger.info(f"MetaProgrammer: Using {llm_provider.active_provider.upper()} with models: {candidate_models}")

        for model_name in candidate_models:
            payload = {
                "model": model_name,
                "messages": [{"role": "user", "content": prompt}],
            }
            try:
                headers = self._get_headers(model_name)
                api_url = self._get_api_url(model_name)
                logger.info(f"MetaProgrammer generating strategy using model: {model_name} (via OpenRouter)")
                async with httpx.AsyncClient() as client:
                    try:
                        response = await asyncio.wait_for(
                            client.post(api_url, headers=headers, json=payload, timeout=60.0),
                            timeout=65.0
                        )
                    except (asyncio.TimeoutError, Exception) as e:
                        logger.warning(f"MetaProgrammer failed or timed out on {model_name}: {e}")
                        await asyncio.sleep(2)
                        continue
                    if response.status_code in [429, 402]:
                        llm_provider.rotate_key()
                        sleep_time = 2 ** attempt
                        logger.warning(f"MetaProgrammer Rate limit on {model_name} ({response.status_code}). Key rotated. Retrying in {sleep_time}s")
                        await asyncio.sleep(sleep_time)
                        continue
                    if response.status_code != 200:
                        logger.warning(f"MetaProgrammer Provider error on {model_name} ({response.status_code}). Failing over to next free model...")
                        continue
                    response.raise_for_status()
                    data = response.json()
                    code = data["choices"][0]["message"]["content"]
                    
                    if code.startswith("```python"):
                        code = code[9:]
                    if code.endswith("```"):
                        code = code[:-3]
                    code = code.strip()
                    
                    try:
                        ast.parse(code)
                        logger.info(f"MetaProgrammer successfully generated strategy with {model_name}")
                        return code
                    except SyntaxError as e:
                        logger.warning(f"Syntax error from {model_name}: {e}. Trying next...")
                        continue
            except Exception as e:
                logger.warning(f"MetaProgrammer failed on {model_name}: {e}")
                await asyncio.sleep(2)
                continue

        # Emergency Fallback: If all LLMs are rate-limited, provide a robust default quantitative momentum strategy
        logger.info("All LLM providers busy/rate-limited. Deploying emergency adaptive quantitative momentum strategy.")
        return """import logging
from decimal import Decimal
from typing import Dict, Any
from app.strategies.base import Strategy, Signal

logger = logging.getLogger(__name__)

class DynamicStrategy(Strategy):
    def generate_signal(self, market_data: Dict[str, Any]) -> Signal:
        symbol = market_data.get('symbol', 'UNKNOWN')
        recent_klines = market_data.get('recent_klines', [])
        
        if len(recent_klines) < 5:
            return Signal(symbol=symbol, action="HOLD", strength=0.5, metadata={"reason": "Insufficient candles"})
            
        closes = [float(k['close'] if isinstance(k, dict) else k[4]) for k in recent_klines]
        volumes = [float(k['volume'] if isinstance(k, dict) else k[5]) for k in recent_klines]
        
        # Fast 3-period vs Slow 7-period EMA
        ema_fast = sum(closes[-3:]) / 3.0
        ema_slow = sum(closes[-7:]) / 7.0 if len(closes) >= 7 else sum(closes) / len(closes)
        
        vol_avg = sum(volumes[-5:]) / 5.0
        current_vol = volumes[-1]
        
        pct_change = (closes[-1] - closes[-2]) / closes[-2]
        # Calculate basic RSI-like relative momentum
        gains = [max(0, closes[i] - closes[i-1]) for i in range(1, len(closes))]
        losses = [max(0, closes[i-1] - closes[i]) for i in range(1, len(closes))]
        avg_gain = sum(gains[-3:]) / 3.0 if gains else 0.0001
        avg_loss = sum(losses[-3:]) / 3.0 if losses else 0.0001
        rs = avg_gain / (avg_loss + 1e-9)
        rsi = 100 - (100 / (1 + rs))

        # Buy on strong momentum (exceeds fees)
        # Target at least 0.3% (0.003) momentum to ensure it's not noise
        if ema_fast > ema_slow and pct_change > 0.003 and rsi > 55:
            return Signal(
                symbol=symbol, action="BUY", strength=0.85,
                metadata={"reason": f"Strong breakout: +{pct_change*100:.2f}%, RSI {rsi:.1f}. Target covers 0.2% fee."}
            )
            
        # Strict Take Profit (+0.5%) or Stop Loss (-0.2%)
        if pct_change < -0.002:
            return Signal(
                symbol=symbol, action="SELL", strength=0.90,
                metadata={"reason": f"Stop loss triggered: {pct_change*100:.2f}%"}
            )
        elif pct_change > 0.005:
            return Signal(
                symbol=symbol, action="SELL", strength=0.90,
                metadata={"reason": f"Take profit triggered: {pct_change*100:.2f}%"}
            )
            
        return Signal(symbol=symbol, action="HOLD", strength=0.5, metadata={"reason": "Consolidation / No clear breakout"})
"""
