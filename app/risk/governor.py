from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from decimal import Decimal
from pydantic import BaseModel, Field
from app.council.member import CouncilDecision

class RiskDecision(BaseModel):
    action: str = Field(..., description="APPROVE, REDUCE_SIZE, REJECT, COOLDOWN, EMERGENCY_STOP")
    approved_notional: Optional[Decimal] = None
    reason: str

class AgentState(BaseModel):
    capital: Decimal
    equity: Decimal
    survival_score: float
    health_state: str
    mode: str
    consecutive_losses: int
    daily_realized_loss: Decimal
    max_drawdown_reached: bool

class BaseRiskGovernor(ABC):
    @abstractmethod
    def evaluate(self, decision: CouncilDecision, state: AgentState, market_filters: Dict[str, Any]) -> RiskDecision:
        pass
