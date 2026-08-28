from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.accounting.ledger import Base
from pathlib import Path

def init_db(db_url: str):
    """Initialize the database and create tables."""
    engine = create_engine(db_url, future=True)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return engine, SessionLocal

# Example usage for dependency injection in tests or app
def get_db(session_maker):
    db = session_maker()
    try:
        yield db
    finally:
        db.close()
