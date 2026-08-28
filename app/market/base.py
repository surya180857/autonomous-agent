from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from decimal import Decimal
from pydantic import BaseModel
from datetime import datetime

class TickData(BaseModel):
    symbol: str
    price: Decimal
    timestamp: datetime

class KlineData(BaseModel):
    symbol: str
    interval: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    timestamp: datetime

class MarketDataStream(ABC):
    @abstractmethod
    async def start(self) -> None:
        """Starts the data stream."""
        pass

    @abstractmethod
    async def stop(self) -> None:
        """Stops the data stream."""
        pass

    @abstractmethod
    def subscribe_ticks(self, symbols: List[str]) -> None:
        """Subscribe to tick data."""
        pass

    @abstractmethod
    def subscribe_klines(self, symbols: List[str], interval: str) -> None:
        """Subscribe to kline data."""
        pass
