import pytest
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.accounting.ledger import Base, LedgerEntry, Position, Trade
from app.accounting.portfolio import PortfolioManager

@pytest.fixture
def db_session():
    engine = create_engine('sqlite:///:memory:', future=True)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()

def test_initial_deposit(db_session):
    manager = PortfolioManager(db_session)
    entry = manager.record_deposit(Decimal("5.00"), "Initial Funding")
    assert entry.balance == Decimal("5.00")
    assert entry.amount == Decimal("5.00")
    assert entry.transaction_type == "DEPOSIT"
    assert manager.get_current_capital() == Decimal("5.00")

def test_record_fee(db_session):
    manager = PortfolioManager(db_session)
    manager.record_deposit(Decimal("5.00"))
    entry = manager.record_fee(Decimal("0.10"), "Withdrawal Fee")
    
    assert entry.balance == Decimal("4.90")
    assert entry.amount == Decimal("-0.10")
    assert manager.get_current_capital() == Decimal("4.90")

def test_open_position(db_session):
    manager = PortfolioManager(db_session)
    manager.record_deposit(Decimal("5.00"))
    
    position = manager.open_position(
        symbol="BTCUSDT",
        entry_price=Decimal("50000.00"),
        quantity=Decimal("0.00005"), # cost basis: 2.50
        fee=Decimal("0.01"), # Total deduction: 2.51
        order_id="order_1"
    )
    
    assert position.status == "OPEN"
    assert manager.get_current_capital() == Decimal("2.49")
    
    trades = db_session.query(Trade).all()
    assert len(trades) == 1
    assert trades[0].order_id == "order_1"
    assert trades[0].fee == Decimal("0.01")

def test_insufficient_funds(db_session):
    manager = PortfolioManager(db_session)
    manager.record_deposit(Decimal("2.00"))
    
    with pytest.raises(ValueError, match="Insufficient capital"):
        manager.open_position(
            symbol="BTCUSDT",
            entry_price=Decimal("50000.00"),
            quantity=Decimal("0.00005"), # 2.50
            fee=Decimal("0.01"),
            order_id="order_2"
        )

def test_close_position_profit_fixed(db_session):
    manager = PortfolioManager(db_session)
    manager.record_deposit(Decimal("10.00"))
    
    position = manager.open_position(
        symbol="BTCUSDT",
        entry_price=Decimal("50000.00"),
        quantity=Decimal("0.0001"), # cost: 5.00
        fee=Decimal("0.01"), # Total ded: 5.01, balance: 4.99
        order_id="order_1"
    )
    
    # Price goes up to 60k
    closed_position = manager.close_position(
        position_id=position.id,
        exit_price=Decimal("60000.00"),
        fee=Decimal("0.01"), # Proceeds: 6.00, Net Proceeds: 5.99
        order_id="order_2"
    )
    
    # Profit calculation: 
    # Exit Returns: 5.99
    # Entry Deduction: 5.01
    # Net Profit: 0.98
    
    assert closed_position.status == "CLOSED"
    assert closed_position.realized_pnl == Decimal("0.98")
    assert closed_position.fees_incurred == Decimal("0.02")
    
    # Capital should be 4.99 + 5.99 = 10.98
    assert manager.get_current_capital() == Decimal("10.98")
