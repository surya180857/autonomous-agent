from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from decimal import Decimal
from pydantic import BaseModel, Field

class CouncilDecision(BaseModel):
    asset: str
    action: str = Field(..., description="BUY, SELL, or HOLD_CASH")
    confidence: float = Field(..., ge=0.0, le=1.0)
    expected_return: float
    estimated_risk: float
    reasoning: str
    risks: List[str]
    invalidating_conditions: List[str]

class CouncilMember(ABC):
    def __init__(self, name: str, weight: float = 1.0):
        self.name = name
        self.weight = weight
        self.accuracy_score = 1.0

    @abstractmethod
    async def analyze(self, context: Dict[str, Any]) -> CouncilDecision:
        pass
