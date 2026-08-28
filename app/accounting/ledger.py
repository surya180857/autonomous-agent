from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime
from decimal import Decimal

Base = declarative_base()

class LedgerEntry(Base):
    __tablename__ = 'ledger'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    transaction_type = Column(String, nullable=False) # DEPOSIT, WITHDRAWAL, TRADE, FEE, ADJUSTMENT
    amount = Column(Numeric(18, 8), nullable=False)
    balance = Column(Numeric(18, 8), nullable=False)
    description = Column(String, nullable=True)

class Position(Base):
    __tablename__ = 'positions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String, nullable=False)
    status = Column(String, nullable=False) # OPEN, CLOSED
    entry_price = Column(Numeric(18, 8), nullable=False)
    quantity = Column(Numeric(18, 8), nullable=False)
    current_value = Column(Numeric(18, 8), nullable=False)
    unrealized_pnl = Column(Numeric(18, 8), default=0)
    realized_pnl = Column(Numeric(18, 8), default=0)
    fees_incurred = Column(Numeric(18, 8), default=0)
    
    trades = relationship("Trade", back_populates="position")

class Trade(Base):
    __tablename__ = 'trades'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    position_id = Column(Integer, ForeignKey('positions.id'), nullable=False)
    order_id = Column(String, nullable=False)
    type = Column(String, nullable=False) # BUY, SELL
    status = Column(String, nullable=False)
    price = Column(Numeric(18, 8), nullable=False)
    quantity = Column(Numeric(18, 8), nullable=False)
    fee = Column(Numeric(18, 8), nullable=False, default=0)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    position = relationship("Position", back_populates="trades")

class AgentStateLog(Base):
    __tablename__ = 'agent_state_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    capital = Column(Numeric(18, 8), nullable=False)
    equity = Column(Numeric(18, 8), nullable=False)
    survival_score = Column(Numeric(5, 2), nullable=False)
    health_state = Column(String, nullable=False)
    mode = Column(String, nullable=False)
