from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from decimal import Decimal
from pydantic import BaseModel
from datetime import datetime

class SymbolFilters(BaseModel):
    symbol: str
    min_notional: Decimal
    min_qty: Decimal
    step_size: Decimal
    tick_size: Decimal

class Order(BaseModel):
    order_id: str
    symbol: str
    side: str # BUY, SELL
    type: str # MARKET, LIMIT
    quantity: Decimal
    price: Optional[Decimal] = None
    status: str
    filled_qty: Decimal
    timestamp: datetime

class ExecutionAdapter(ABC):
    @abstractmethod
    async def get_balance(self) -> Dict[str, Decimal]:
        pass

    @abstractmethod
    async def get_positions(self) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    async def get_open_orders(self, symbol: Optional[str] = None) -> List[Order]:
        pass

    @abstractmethod
    async def create_order(self, symbol: str, side: str, order_type: str, quantity: Decimal, price: Optional[Decimal] = None) -> Order:
        pass

    @abstractmethod
    async def cancel_order(self, symbol: str, order_id: str) -> bool:
        pass

    @abstractmethod
    async def get_order(self, symbol: str, order_id: str) -> Order:
        pass

    @abstractmethod
    async def get_symbol_filters(self, symbol: str) -> SymbolFilters:
        pass
