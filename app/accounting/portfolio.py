from sqlalchemy.orm import Session
from sqlalchemy import func
from decimal import Decimal
from typing import Optional, List, Dict
from app.accounting.ledger import LedgerEntry, Position, Trade, AgentStateLog
import logging

logger = logging.getLogger(__name__)

class PortfolioManager:
    """
    Manages all financial accounting, enforcing the append-only ledger constraint.
    Draws inspiration from robust crypto bots (like freqtrade) to strictly track
    every fee, trade, and capital adjustment independently.
    """
    def __init__(self, session: Session):
        self.session = session

    def get_current_capital(self) -> Decimal:
        """Calculate current available cash from the ledger."""
        latest_entry = self.session.query(LedgerEntry).order_by(LedgerEntry.id.desc()).first()
        return latest_entry.balance if latest_entry else Decimal("0.00")

    def get_total_equity(self) -> Decimal:
        """Calculate total equity (cash + open positions current value)."""
        cash = self.get_current_capital()
        open_positions = self.get_open_positions()
        assets_value = sum((pos.current_value or (pos.quantity * pos.entry_price)) for pos in open_positions)
        return cash + assets_value

    def record_deposit(self, amount: Decimal, description: str = "Initial Deposit") -> LedgerEntry:
        """Records a deposit, initializing or adding to capital."""
        if amount <= 0:
            raise ValueError("Deposit amount must be positive.")
        
        current_balance = self.get_current_capital()
        new_balance = current_balance + amount
        
        entry = LedgerEntry(
            transaction_type="DEPOSIT",
            amount=amount,
            balance=new_balance,
            description=description
        )
        self.session.add(entry)
        self.session.commit()
        self.session.refresh(entry)
        return entry

    def record_fee(self, amount: Decimal, description: str) -> LedgerEntry:
        """Records an operational or exchange fee."""
        if amount <= 0:
            raise ValueError("Fee amount must be positive (it will be deducted).")

        current_balance = self.get_current_capital()
        new_balance = current_balance - amount
        
        entry = LedgerEntry(
            transaction_type="FEE",
            amount=-amount,
            balance=new_balance,
            description=description
        )
        self.session.add(entry)
        self.session.commit()
        self.session.refresh(entry)
        return entry

    def get_open_positions(self) -> List[Position]:
        """Returns all currently open positions."""
        return self.session.query(Position).filter(Position.status == "OPEN").all()
    
    def open_position(self, symbol: str, entry_price: Decimal, quantity: Decimal, fee: Decimal, order_id: str) -> Position:
        """Records a new open position and the associated trade, deducting the cost from the ledger."""
        cost_basis = entry_price * quantity
        total_deduction = cost_basis + fee
        
        current_balance = self.get_current_capital()
        if total_deduction > current_balance:
            raise ValueError(f"Insufficient capital. Need {total_deduction}, have {current_balance}")
        
        # 1. Update Ledger for the capital used (trade cost + fee)
        new_balance = current_balance - total_deduction
        ledger_entry = LedgerEntry(
            transaction_type="TRADE",
            amount=-total_deduction,
            balance=new_balance,
            description=f"OPEN Position: {symbol} at {entry_price}"
        )
        self.session.add(ledger_entry)

        # 2. Create the Position
        position = Position(
            symbol=symbol,
            status="OPEN",
            entry_price=entry_price,
            quantity=quantity,
            current_value=cost_basis,
            fees_incurred=fee
        )
        self.session.add(position)
        self.session.flush() # get position.id

        # 3. Record the Trade
        trade = Trade(
            position_id=position.id,
            order_id=order_id,
            type="BUY", # assuming long-only spot for now
            status="FILLED",
            price=entry_price,
            quantity=quantity,
            fee=fee
        )
        self.session.add(trade)
        
        self.session.commit()
        return position

    def close_position(self, position_id: int, exit_price: Decimal, fee: Decimal, order_id: str) -> Position:
        """Closes an open position, records the trade, and returns capital + pnl to the ledger."""
        position = self.session.query(Position).filter(Position.id == position_id, Position.status == "OPEN").first()
        if not position:
            raise ValueError("Position not found or already closed.")
        
        proceeds = exit_price * position.quantity
        net_proceeds = proceeds - fee
        cost_basis = position.entry_price * position.quantity
        
        # Total PNL for this position including all fees (entry and exit)
        total_fees = position.fees_incurred + fee
        realized_pnl = net_proceeds - cost_basis # (exit * qty - exit_fee) - (entry * qty) -> Wait, entry fee was deducted earlier.
        
        # Let's be precise. 
        # Entry total deduction was: cost_basis + entry_fee.
        # Exit returns: proceeds - exit_fee.
        # Net Profit = Exit Returns - Entry Total Deduction
        net_profit = net_proceeds - (cost_basis + position.fees_incurred)

        # Update Position
        position.status = "CLOSED"
        position.current_value = proceeds
        position.realized_pnl = net_profit
        position.fees_incurred = total_fees
        
        # Record the Trade
        trade = Trade(
            position_id=position.id,
            order_id=order_id,
            type="SELL",
            status="FILLED",
            price=exit_price,
            quantity=position.quantity,
            fee=fee
        )
        self.session.add(trade)

        # Update Ledger
        current_balance = self.get_current_capital()
        new_balance = current_balance + net_proceeds
        
        ledger_entry = LedgerEntry(
            transaction_type="TRADE",
            amount=net_proceeds,
            balance=new_balance,
            description=f"CLOSE Position: {position.symbol} at {exit_price} (PNL: {net_profit})"
        )
        self.session.add(ledger_entry)

        self.session.commit()
        return position
