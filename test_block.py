import asyncio
from decimal import Decimal
from app.providers.binance_adapter import BinanceAdapter
from app.accounting.portfolio import PortfolioManager

async def test():
    binance = BinanceAdapter()
    portfolio = PortfolioManager()
    
    dashboard_positions = []
    for p in portfolio.get_open_positions():
        try:
            cp = await binance.get_ticker_price(p.symbol)
            pnl_pct = (cp - p.entry_price) / p.entry_price * 100
            dashboard_positions.append({
                "symbol": p.symbol,
                "entry_price": str(p.entry_price),
                "quantity": str(p.quantity),
                "current_price": str(cp),
                "unrealized_pnl": f"{pnl_pct:+.2f}%"
            })
            print("SUCCESS:", dashboard_positions)
        except Exception as e:
            print("ERROR:", type(e), e)

asyncio.run(test())
