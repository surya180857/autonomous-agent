from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from decimal import Decimal
from pydantic import BaseModel

class Signal(BaseModel):
    symbol: str
    action: str # BUY, SELL, HOLD
    strength: float # 0.0 to 1.0
    metadata: Dict[str, Any] = {}

class Strategy(ABC):
    @abstractmethod
    def generate_signal(self, market_data: Dict[str, Any]) -> Signal:
        pass
