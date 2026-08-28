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
