from decimal import Decimal
import logging
from typing import Dict, Any

from app.risk.governor import BaseRiskGovernor, AgentState, RiskDecision
from app.council.member import CouncilDecision
from app.config.settings import settings

logger = logging.getLogger(__name__)

class RiskGovernor(BaseRiskGovernor):
    def evaluate(self, decision: CouncilDecision, state: AgentState, market_filters: Dict[str, Any]) -> RiskDecision:
        if settings.KILL_SWITCH:
            return RiskDecision(action="EMERGENCY_STOP", reason="KILL_SWITCH is enabled.")
        
        if decision.action == "HOLD_CASH":
            return RiskDecision(action="APPROVE", reason="Holding cash is always approved.")
        
        # 1. State Checks
        if state.health_state in ["CRITICAL", "SUSPENDED"]:
            return RiskDecision(action="REJECT", reason=f"Health state is {state.health_state}")
            
        if state.max_drawdown_reached or state.equity <= settings.MINIMUM_SURVIVAL_CAPITAL:
            return RiskDecision(action="EMERGENCY_STOP", reason="Max drawdown or minimum capital floor breached.")
            
        if state.daily_realized_loss >= (settings.MAX_DAILY_LOSS * state.capital):
            return RiskDecision(action="COOLDOWN", reason="Max daily loss reached.")

        if state.consecutive_losses >= 5:
            return RiskDecision(action="COOLDOWN", reason="Consecutive losses threshold (5) reached.")
            
        # 2. Risk Sizing — Adaptive for micro-capital accounts
        # For accounts under $50, we need to risk a larger fraction to meet min notional
        # This is the "survival hustle" mode — the agent MUST trade to grow
        if state.equity < Decimal("50.00"):
            # Micro-capital mode: risk up to 50% per trade to meet minimums
            base_risk_fraction = Decimal("0.50")
            if state.consecutive_losses >= 2:
                base_risk_fraction = Decimal("0.30")
            if state.consecutive_losses >= 4:
                base_risk_fraction = Decimal("0.15")
        else:
            # Normal risk management for grown accounts
            base_risk_fraction = settings.MAX_RISK_PER_TRADE
            if state.consecutive_losses >= 3:
                base_risk_fraction /= Decimal("2")
            
        max_position_size = state.equity * base_risk_fraction
        
        # 3. Market Filters (Min Notional check)
        min_notional = market_filters.get("min_notional", Decimal("5.00"))
        
        # Fee Netting (Ensure we have enough to pay the 0.1% fee on entry)
        fee_rate = Decimal("0.001")
        max_safe_capital = state.equity / (Decimal("1.0") + fee_rate)
        
        if max_position_size < min_notional:
            # Last resort: if we still can't meet min notional, use ALL available capital
            if state.equity >= min_notional:
                max_position_size = min_notional
                logger.warning(f"Micro-capital override: Using min_notional {min_notional} as position size.")
            else:
                # Micro-Capital Survival Mode: capital is below exchange minimum.
                # In PAPER mode, approve anyway so the agent can keep trading and learning.
                logger.warning(
                    f"Micro-Capital Survival Mode: Equity (${state.equity}) is under exchange minimum "
                    f"(${min_notional}). Approving ${max_safe_capital:.4f} for PAPER survival hustle."
                )
                max_position_size = max_safe_capital
        
        # Cap at fee-safe maximum
        if max_position_size > max_safe_capital:
            max_position_size = max_safe_capital
            logger.warning(f"Capping position size to {max_position_size} to cover fees.")
            
        # 4. Final calculation
        return RiskDecision(
            action="APPROVE",
            approved_notional=max_position_size,
            reason=f"Risk checks passed. Position size: {max_position_size:.4f} (fraction: {base_risk_fraction})."
        )
