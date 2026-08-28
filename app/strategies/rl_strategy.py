import logging
import numpy as np
import pandas as pd
import ta
import os
from typing import Dict, Any
from app.strategies.base import Strategy, Signal

logger = logging.getLogger(__name__)

class RLStrategy(Strategy):
    """
    Frozen Inference RL Strategy.
    Loads active policy (for live execution) and shadow policy (for logging/comparison).
    """
    def __init__(self, rl_dir: str = "app/strategies/rl"):
        self.rl_dir = rl_dir
        self.active_model_path = os.path.join(rl_dir, "ppo_policy.zip")
        self.shadow_model_path = os.path.join(rl_dir, "shadow_policy.zip")
        
        self.active_model = None
        self.shadow_model = None
        self._load_models()

    def _load_models(self):
        try:
            from stable_baselines3 import PPO
            
            if os.path.exists(self.active_model_path):
                self.active_model = PPO.load(self.active_model_path)
                logger.info(f"Loaded active RL policy from {self.active_model_path}")
            else:
                logger.warning(f"Active RL policy not found at {self.active_model_path}")
                
            if os.path.exists(self.shadow_model_path):
                self.shadow_model = PPO.load(self.shadow_model_path)
                logger.info(f"Loaded SHADOW RL policy from {self.shadow_model_path}")
                
        except Exception as e:
            logger.error(f"Failed to load RL policies: {e}")

    def _engineer_features(self, df: pd.DataFrame) -> np.ndarray:
        # Replicate exact feature engineering from training
        df = df.copy()
        df['ema_9'] = ta.trend.ema_indicator(df['close'], window=9)
        df['ema_21'] = ta.trend.ema_indicator(df['close'], window=21)
        df['ema_cross'] = df['ema_9'] - df['ema_21']
        df['rsi'] = ta.momentum.rsi(df['close'], window=14)
        df['returns'] = df['close'].pct_change()
        df['realized_vol'] = df['returns'].rolling(window=14).std()
        df['vol_mean'] = df['volume'].rolling(window=20).mean()
        df['vol_std'] = df['volume'].rolling(window=20).std()
        df['vol_zscore'] = (df['volume'] - df['vol_mean']) / (df['vol_std'] + 1e-8)
        
        latest = df.iloc[-1]
        has_position = 1.0 # simplify for stateless observation logic
        
        obs = np.array([
            latest['ema_cross'],
            latest['rsi'] / 100.0,
            latest['realized_vol'],
            latest['vol_zscore'],
            has_position
        ], dtype=np.float32)
        
        return obs
        
    def _predict(self, model, obs) -> str:
        if not model:
            return "HOLD"
        action, _ = model.predict(obs, deterministic=True)
        action = int(action)
        if action == 1:
            return "BUY"
        elif action == 2:
            return "SELL"
        return "HOLD"

    def generate_signal(self, market_data: Dict[str, Any]) -> Signal:
        symbol = market_data.get('symbol', 'UNKNOWN')
        
        if self.active_model is None:
            return Signal(symbol=symbol, action="HOLD", strength=0.5, metadata={"reason": "Active RL Policy not loaded"})
            
        recent_klines = market_data.get('recent_klines', [])
        
        if len(recent_klines) < 22:
            return Signal(symbol=symbol, action="HOLD", strength=0.5, metadata={"reason": "Insufficient data for RL features"})
            
        try:
            df = pd.DataFrame(recent_klines)
            df['close'] = df['close'].astype(float)
            df['volume'] = df['volume'].astype(float)
            
            obs = self._engineer_features(df)
            
            # Predict Shadow Model (Logging Only)
            if self.shadow_model:
                shadow_action = self._predict(self.shadow_model, obs)
                logger.info(f"[SHADOW MODE] Shadow Policy ({symbol}) would have executed: {shadow_action}")
                
            # Predict Active Model
            active_action = self._predict(self.active_model, obs)
            reason = f"Active RL Policy output: {active_action}"
                
            return Signal(symbol=symbol, action=active_action, strength=0.75, metadata={"reason": reason})
            
        except Exception as e:
            logger.error(f"RL Inference failed: {e}")
            return Signal(symbol=symbol, action="HOLD", strength=0.5, metadata={"reason": f"RL Inference Error: {e}"})
