import logging
from decimal import Decimal
from typing import List, Dict, Any, Optional
from datetime import datetime
from binance.spot import Spot
from app.execution.base import ExecutionAdapter, Order, SymbolFilters
from app.config.settings import settings

logger = logging.getLogger(__name__)

class BinanceAdapter(ExecutionAdapter):
    def __init__(self):
        self.api_key = settings.BINANCE_API_KEY
        self.api_secret = settings.BINANCE_API_SECRET
        self.base_url = settings.BINANCE_BASE_URL
        
        # Testnet vs Prod handled by URL
        if not self.api_key or not self.api_secret:
            logger.warning("Binance API keys not set. Operating in limited mode (unauth).")
            self.client = Spot(base_url=self.base_url)
        else:
            self.client = Spot(api_key=self.api_key, api_secret=self.api_secret, base_url=self.base_url)

    async def get_balance(self) -> Dict[str, Decimal]:
        if not self.api_key: return {"USDT": Decimal("5.00")} # stub for unauth
        account_info = self.client.account()
        balances = {}
        for b in account_info.get("balances", []):
            free = Decimal(b["free"])
            locked = Decimal(b["locked"])
            if free > 0 or locked > 0:
                balances[b["asset"]] = free + locked
        return balances

    async def get_positions(self) -> List[Dict[str, Any]]:
        # Binance Spot doesn't have "positions" in the same way margin does.
        # It's just asset balances. We track positions locally via ledger.
        return []

    async def get_open_orders(self, symbol: Optional[str] = None) -> List[Order]:
        if not self.api_key: return []
        raw_orders = self.client.get_open_orders(symbol=symbol) if symbol else self.client.get_open_orders()
        orders = []
        for o in raw_orders:
            orders.append(Order(
                order_id=str(o["orderId"]),
                symbol=o["symbol"],
                side=o["side"],
                type=o["type"],
                quantity=Decimal(o["origQty"]),
                price=Decimal(o["price"]),
                status=o["status"],
                filled_qty=Decimal(o["executedQty"]),
                timestamp=datetime.fromtimestamp(o["time"]/1000.0)
            ))
        return orders

    async def create_order(self, symbol: str, side: str, order_type: str, quantity: Decimal, price: Optional[Decimal] = None) -> Order:
        if not settings.LIVE_TRADING_ENABLED:
            logger.info(f"PAPER TRADE: {side} {quantity} {symbol} at {price or 'MARKET'}")
            return Order(
                order_id="paper_order_123", symbol=symbol, side=side, type=order_type,
                quantity=quantity, price=price or Decimal("0"), status="FILLED",
                filled_qty=quantity, timestamp=datetime.utcnow()
            )
        
        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": float(quantity)
        }
        if order_type == "LIMIT" and price:
            params["price"] = float(price)
            params["timeInForce"] = "GTC"
            
        res = self.client.new_order(**params)
        
        return Order(
            order_id=str(res["orderId"]),
            symbol=res["symbol"],
            side=res["side"],
            type=res["type"],
            quantity=Decimal(res["origQty"]),
            price=Decimal(res.get("price", "0")),
            status=res["status"],
            filled_qty=Decimal(res["executedQty"]),
            timestamp=datetime.fromtimestamp(res["transactTime"]/1000.0)
        )

    async def cancel_order(self, symbol: str, order_id: str) -> bool:
        if not settings.LIVE_TRADING_ENABLED: return True
        res = self.client.cancel_order(symbol=symbol, orderId=int(order_id))
        return res.get("status") == "CANCELED"

    async def get_order(self, symbol: str, order_id: str) -> Order:
        res = self.client.get_order(symbol=symbol, orderId=int(order_id))
        return Order(
            order_id=str(res["orderId"]),
            symbol=res["symbol"],
            side=res["side"],
            type=res["type"],
            quantity=Decimal(res["origQty"]),
            price=Decimal(res["price"]),
            status=res["status"],
            filled_qty=Decimal(res["executedQty"]),
            timestamp=datetime.fromtimestamp(res["time"]/1000.0)
        )

    async def get_symbol_filters(self, symbol: str) -> SymbolFilters:
        info = self.client.exchange_info(symbol=symbol)
        filters = info["symbols"][0]["filters"]
        
        min_notional = Decimal("0")
        min_qty = Decimal("0")
        step_size = Decimal("0")
        tick_size = Decimal("0")
        
        for f in filters:
            if f["filterType"] == "NOTIONAL":
                min_notional = Decimal(f["minNotional"])
            elif f["filterType"] == "LOT_SIZE":
                min_qty = Decimal(f["minQty"])
                step_size = Decimal(f["stepSize"])
            elif f["filterType"] == "PRICE_FILTER":
                tick_size = Decimal(f["tickSize"])
                
        return SymbolFilters(
            symbol=symbol,
            min_notional=min_notional,
            min_qty=min_qty,
            step_size=step_size,
            tick_size=tick_size
        )
        
    async def get_ticker_price(self, symbol: str) -> Decimal:
        res = self.client.ticker_price(symbol=symbol)
        return Decimal(res["price"])
        
    async def get_recent_klines(self, symbol: str, interval: str = "1h", limit: int = 5) -> List[Dict[str, Any]]:
        res = self.client.klines(symbol=symbol, interval=interval, limit=limit)
        klines = []
        for k in res:
            klines.append({
                "timestamp": datetime.fromtimestamp(k[0]/1000.0).isoformat(),
                "open": float(k[1]),
                "high": float(k[2]),
                "low": float(k[3]),
                "close": float(k[4]),
                "volume": float(k[5])
            })
        return klines
        
    async def get_top_volume_pairs(self, limit: int = 10) -> List[str]:
        # Fetch valid TRADING symbols first to avoid invalid symbol errors on Testnet
        try:
            exchange_info = self.client.exchange_info()
            valid_trading_symbols = {s["symbol"] for s in exchange_info["symbols"] if s["status"] == "TRADING"}
        except Exception as e:
            logger.warning(f"Could not fetch exchange_info: {e}")
            valid_trading_symbols = set()

        res = self.client.ticker_24hr()
        # Filter for USDT pairs, ignoring stablecoin pairs like USDCUSDT
        valid_pairs = []
        for ticker in res:
            symbol = ticker["symbol"]
            if (not valid_trading_symbols or symbol in valid_trading_symbols) and symbol.endswith("USDT") and symbol not in ["USDCUSDT", "TUSDUSDT", "FDUSDUSDT", "EURUSDT"]:
                valid_pairs.append({
                    "symbol": symbol,
                    "volume": float(ticker["quoteVolume"])
                })
        
        # Sort by quote volume descending
        valid_pairs.sort(key=lambda x: x["volume"], reverse=True)
        return [p["symbol"] for p in valid_pairs[:limit]]
