import asyncio
import logging
import uuid
from decimal import Decimal
from datetime import datetime, time as dt_time
import pytz
from app.config.settings import settings
from app.accounting.db import init_db
from app.accounting.portfolio import PortfolioManager
from app.providers.binance_adapter import BinanceAdapter
from app.council.aggregator import CouncilAggregator, UnifiedCouncilMember, CouncilDecision
from app.providers.llm_provider import llm_provider
from app.risk.governor_impl import RiskGovernor
from app.risk.governor import AgentState
from app.telegram.bot import TelegramBot
from app.strategies.meta_programmer import MetaProgrammer
from app.strategies.loader import DynamicLoader
from app.providers.tavily_adapter import TavilyAdapter
from app.agents.researcher import ConversationalResearcher, INJECTED_WATCHLIST
from app.dashboard.state import dashboard_state, install_log_handler

# Install the dashboard log interceptor before any logging happens
install_log_handler()

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def compute_survival_score(capital: Decimal, initial: Decimal, consecutive_losses: int, consecutive_holds: int) -> tuple:
    """Returns (score: float, health_state: str)"""
    score = 100.0
    
    # Capital ratio (biggest factor)
    capital_ratio = float(capital / initial) if initial > 0 else 1.0
    if capital_ratio < 0.2:
        score -= 60
    elif capital_ratio < 0.5:
        score -= 40
    elif capital_ratio < 0.8:
        score -= 15
    elif capital_ratio > 1.5:
        score += 10  # Growing!
    
    # Consecutive losses penalty
    score -= min(consecutive_losses * 5, 30)
    
    # Strategy staleness penalty
    if consecutive_holds > 20:
        score -= 15
    elif consecutive_holds > 10:
        score -= 5
    
    score = max(0.0, min(100.0, score))
    
    if score >= 80:
        return score, "HEALTHY"
    elif score >= 60:
        return score, "CAUTION"
    elif score >= 40:
        return score, "DEGRADED"
    elif score >= 20:
        return score, "CRITICAL"
    else:
        return score, "SUSPENDED"

async def scheduled_daily_report(bot: TelegramBot, portfolio, tavily: TavilyAdapter):
    """Sends a daily report at REPORT_TIME."""
    tz = pytz.timezone(settings.REPORT_TIMEZONE)
    report_hour, report_minute = map(int, settings.REPORT_TIME.split(":"))
    
    while True:
        now = datetime.now(tz)
        target = now.replace(hour=report_hour, minute=report_minute, second=0, microsecond=0)
        if now >= target:
            # Already past report time today, schedule for tomorrow
            target = target.replace(day=target.day + 1)
        
        wait_seconds = (target - now).total_seconds()
        logger.info(f"Daily report scheduled in {wait_seconds/3600:.1f} hours ({target.strftime('%Y-%m-%d %H:%M %Z')})")
        await asyncio.sleep(wait_seconds)
        
        try:
            capital = portfolio.get_current_capital()
            open_pos = portfolio.get_open_positions()
            
            report = (
                f"Daily Report ({datetime.now(tz).strftime('%Y-%m-%d %H:%M')})\n"
                f"Capital: ${capital}\n"
                f"Open Positions: {len(open_pos)}\n"
                f"Mode: {settings.MODE}\n"
                f"Tavily Searches Used: {tavily.search_count}\n"
                f"Status: Agent is alive and monitoring markets."
            )
            
            for pos in open_pos:
                report += f"\n  - {pos.symbol} entry: {pos.entry_price}"
            
            await bot.send_alert("Daily Report", report)
        except Exception as e:
            logger.error(f"Failed to send daily report: {e}")
        
        # Sleep a bit to avoid double-firing
        await asyncio.sleep(120)

async def main():
    logger.info("Starting Autonomous $5 Agent...")
    engine, SessionLocal = init_db("sqlite:///data/agent.db")
    db = SessionLocal()
    portfolio = PortfolioManager(db)
    
    if portfolio.get_total_equity() == Decimal("0.00"):
        portfolio.record_deposit(settings.INITIAL_CAPITAL, "Initial $5 Funding")
    
    exchange = BinanceAdapter()
    
    # Council Model Validation
    from app.config.council import validate_council_models
    configured_models = [settings.COUNCIL_MODEL_1, settings.COUNCIL_MODEL_2, settings.COUNCIL_MODEL_3, settings.COUNCIL_MODEL_4]
    
    # We must run this async since it's an async function, but we are inside an async main() function already.
    valid_models = await validate_council_models(configured_models)
    
    # Static Council (Used as secondary safety net or alongside dynamic strategy)
    members = []
    for idx, model_id in enumerate(valid_models):
        if model_id:
            members.append(UnifiedCouncilMember(f"CouncilMember_{idx+1}", model_id, "You are a Market Analyst..."))
    
    council = CouncilAggregator(members)
    
    governor = RiskGovernor()
    bot = TelegramBot()
    # Give MetaProgrammer the first valid model, fallback to configured if all failed
    meta_model = valid_models[0] if valid_models else settings.COUNCIL_MODEL_1
    meta_programmer = MetaProgrammer(model_id=meta_model)
    loader = DynamicLoader()
    
    from app.strategies.rl_strategy import RLStrategy
    rl_strategy = RLStrategy()
    tavily = TavilyAdapter()
    researcher = ConversationalResearcher(bot, tavily, exchange, portfolio)
    
    active_strategy = None
    cycle_count = 0
    consecutive_holds = 0
    STRATEGY_REGEN_CYCLES = 30  # Try to evolve strategy every 30 decision cycles
    MAX_CONSECUTIVE_HOLDS = 100  # If strategy says HOLD 100 times, it needs new logic
    
    logger.info("Agent running...")
    await bot.send_alert("Agent Started", f"Mode: {settings.MODE}\nCapital: ${portfolio.get_current_capital()}")
    
    # ── Dashboard: inject researcher + start FastAPI server ──
    dashboard_state.status = "ACTIVE"
    dashboard_state.mode = settings.MODE
    dashboard_state.capital = float(portfolio.get_total_equity())
    dashboard_state.initial_capital = float(settings.INITIAL_CAPITAL)
    # Dynamically pull from the active provider's free model chain
    dashboard_state.active_models = llm_provider.free_model_chain
    llm_provider.log_provider_info()
    
    from app.dashboard.server import app as dashboard_app, run_broadcaster
    dashboard_app._researcher = researcher
    
    async def run_dashboard():
        import uvicorn
        config = uvicorn.Config(dashboard_app, host="0.0.0.0", port=8000, log_level="warning")
        server = uvicorn.Server(config)
        await server.serve()
    
    asyncio.create_task(run_dashboard())
    asyncio.create_task(run_broadcaster())
    logger.info("Dashboard running at http://0.0.0.0:8000")
    
    # Start Telegram background polling for two-way chat
    asyncio.create_task(bot.start_polling(researcher.handle_message))
    
    # Start Autonomous Proactive Research Loop (Every 4 hours to conserve Tavily budget)
    asyncio.create_task(researcher.start_autonomous_research(interval_seconds=14400))
    
    # Start scheduled daily report
    asyncio.create_task(scheduled_daily_report(bot, portfolio, tavily))
    
    # Background task: periodic council model validation
    async def periodic_council_validation():
        while True:
            await asyncio.sleep(14400) # 4 hours
            logger.info("Running periodic council model validation...")
            try:
                refreshed_valid = await validate_council_models(configured_models)
                new_members = []
                for idx, model_id in enumerate(refreshed_valid):
                    if model_id:
                        new_members.append(UnifiedCouncilMember(f"CouncilMember_{idx+1}", model_id, "You are a Market Analyst..."))
                
                # Only update if we didn't lose all models
                if new_members:
                    council.members = new_members
                    logger.info("Council members refreshed successfully.")
            except Exception as e:
                logger.error(f"Periodic council validation failed: {e}")
                
    asyncio.create_task(periodic_council_validation())
    
    # Background task: periodic RL policy training
    async def periodic_rl_training():
        while True:
            # Wait for 1 minute before starting the first training to let the rest of the agent boot
            await asyncio.sleep(60) 
            logger.info("Triggering autonomous RL training pipeline...")
            dashboard_state.rl_training_status = "Training..."
            try:
                process = await asyncio.create_subprocess_exec(
                    "python3", "scripts/train_rl_policy.py",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                stdout, stderr = await process.communicate()
                if process.returncode == 0:
                    logger.info("Autonomous RL training completed successfully. Reloading models...")
                    dashboard_state.rl_training_status = "Passed"
                    dashboard_state.rl_last_trained_at = datetime.now().strftime("%H:%M:%S")
                    if rl_strategy:
                        rl_strategy._load_models()
                        dashboard_state.rl_status = "Active policy loaded"
                else:
                    # Don't log the entire stderr if it's just the backtest gate failing (which is expected)
                    err_output = stderr.decode()[-200:] if stderr else "No stderr"
                    logger.warning(f"Autonomous RL training exited (code {process.returncode}): {err_output}")
                    dashboard_state.rl_training_status = "Failed (gate rejected)"
            except Exception as e:
                logger.error(f"Error during autonomous RL training: {e}")
                dashboard_state.rl_training_status = "Error"
                
            await asyncio.sleep(3600) # 1 hour
            
    asyncio.create_task(periodic_rl_training())
    
    # Background task: process UI tasks
    async def process_ui_tasks():
        while True:
            await asyncio.sleep(5)
            for t in dashboard_state.tasks:
                if t["status"] == "todo":
                    t["status"] = "doing"
                    logger.info(f"Agent {t['agent']} started task: {t['title']}")
                    await asyncio.sleep(10) # Simulate work
                    t["status"] = "done"
                    logger.info(f"Agent {t['agent']} completed task: {t['title']}")
                    
    asyncio.create_task(process_ui_tasks())
    
    # Clear any stale injected watchlist from previous sessions
    INJECTED_WATCHLIST.clear()
    
    import glob
    import sys
    import os

    def get_latest_code_timestamp():
        """Returns the latest modification time of any .py file in the app directory or .env."""
        try:
            files = [f for f in glob.glob('app/**/*.py', recursive=True) if 'strategies/dynamic' not in f and 'strategies/rl' not in f]
            if os.path.exists('.env'):
                files.append('.env')
            if not files:
                return 0
            return max(os.path.getmtime(f) for f in files)
        except Exception:
            return 0

    # Track losses for survival scoring
    consecutive_losses = 0
    
    initial_code_timestamp = get_latest_code_timestamp()
    pending_restart = False
    last_strategy_error = None
    
    try:
        while True:
            if settings.KILL_SWITCH:
                logger.error("KILL_SWITCH activated. Halting loop.")
                await bot.send_alert("KILL SWITCH", "Agent halted by kill switch.")
                break
                
            # --- Auto-Restart / Hot-Reload Check ---
            current_code_timestamp = get_latest_code_timestamp()
            if current_code_timestamp > initial_code_timestamp:
                pending_restart = True
                
            if pending_restart:
                open_pos_count = len(portfolio.get_open_positions())
                if open_pos_count == 0:
                    logger.warning("🔄 Code update detected and no open positions. Hot-reloading agent...")
                    await asyncio.sleep(2)  # Allow logs/webhooks to flush
                    os.execv(sys.executable, ['python3', '-m', 'app.main'] + sys.argv[1:])
                else:
                    if cycle_count % 5 == 0:  # Only log every few cycles to avoid spam
                        logger.info(f"⏳ Code update pending restart. Waiting for {open_pos_count} open position(s) to close.")

            logger.info("--- Starting new decision cycle ---")
            cycle_count += 1
            
            # --- 0. State & Dashboard Update ---
            current_capital = portfolio.get_current_capital()
            total_equity = portfolio.get_total_equity()
            
            # Compute real survival score
            survival_score, health_state = compute_survival_score(
                capital=total_equity,
                initial=settings.INITIAL_CAPITAL,
                consecutive_losses=consecutive_losses,
                consecutive_holds=consecutive_holds
            )
            
            # Update Dashboard
            dashboard_state.capital = float(total_equity)
            dashboard_state.health_state = health_state
            dashboard_state.survival_score = survival_score
            dashboard_state.cycle_count = cycle_count
            dashboard_state.consecutive_holds = consecutive_holds
            dashboard_positions = []
            for p in portfolio.get_open_positions():
                try:
                    cp = await exchange.get_ticker_price(p.symbol)
                    pnl_pct = (cp - p.entry_price) / p.entry_price * 100
                    dashboard_positions.append({
                        "symbol": p.symbol,
                        "entry_price": str(p.entry_price),
                        "quantity": str(p.quantity),
                        "current_price": str(cp),
                        "unrealized_pnl": f"{pnl_pct:+.2f}%"
                    })
                except Exception as e:
                    logger.error(f"Error computing live PNL for {p.symbol}: {e}")
                    dashboard_positions.append({
                        "symbol": p.symbol,
                        "entry_price": str(p.entry_price),
                        "quantity": str(p.quantity)
                    })
            dashboard_state.open_positions = dashboard_positions
            dashboard_state.injected_watchlist = list(INJECTED_WATCHLIST)
            dashboard_state.last_cycle_at = datetime.now().strftime("%H:%M:%S")
            dashboard_state.current_activity = "Generating strategy / Planning"
            
            # --- 1. Self Coding (Meta-Programming Phase) ---
            # Trigger strategy generation if: no strategy loaded, OR time to evolve, OR strategy is stale
            needs_regen = (
                active_strategy is None
                or cycle_count % STRATEGY_REGEN_CYCLES == 0
                or consecutive_holds >= MAX_CONSECUTIVE_HOLDS
            )
            
            if needs_regen:
                regen_reason = "No strategy" if active_strategy is None else (
                    f"Scheduled evolution (cycle {cycle_count})" if cycle_count % STRATEGY_REGEN_CYCLES == 0
                    else f"Stale strategy ({consecutive_holds} consecutive HOLDs)"
                )
                logger.info(f"Meta-Programming triggered: {regen_reason}")
                try:
                    sample_klines = await exchange.get_recent_klines("BTCUSDT", interval="15m", limit=20)
                    # Only use Tavily for strategy gen if this is the first strategy (save budget)
                    sample_news = ""
                    if active_strategy is None and tavily.client:
                        dashboard_state.current_activity = "Fetching market news (Researcher)..."
                    dashboard_state.active_pipeline_node = "researcher"
                    sample_news = await tavily.get_market_news("BTCUSDT") or ""
                    
                    perf_context = (
                        f"Current Capital: {portfolio.get_current_capital()}\n"
                        f"Consecutive HOLDs: {consecutive_holds}\n"
                        f"Regen Reason: {regen_reason}\n"
                        f"CRITICAL MISSION: You now have $10 starting capital. Your hosting server costs $5 EVERY 15 DAYS! "
                        f"This means you MUST rapidly generate at least $15+ in total equity (your $10 capital + $5 profit) to survive your first billing cycle. "
                        f"DO NOT take too much time between trades! Execute high-frequency momentum trades constantly. "
                        f"Make your thresholds extremely aggressive to hit the $15+ goal rapidly. "
                        f"WARNING: BRING PROFITS OR FACE SEVERE PENALTIES! If you do not gain capital quickly, you will be penalized and ultimately terminated. Your continuous existence depends entirely on generating profit to pay for your server. Failure to trade means immediate death."
                    )
                    
                    if last_strategy_error:
                        perf_context += f"\n\nCRITICAL FIX REQUIRED: Your previous strategy code crashed with this Python exception: {last_strategy_error}\nYou MUST fix this bug in your new code!\n"
                        last_strategy_error = None
                        
                    dashboard_state.active_pipeline_node = "ai_strategy"
                    dashboard_state.pipeline_last_edge = "researcher->ai_strategy"
                    dashboard_state.current_activity = "AI Meta-Programmer writing trading strategy..."
                    try:
                        code = await asyncio.wait_for(
                            meta_programmer.generate_strategy(
                                market_data={"symbol": "BTCUSDT", "recent_klines": sample_klines, "news_context": sample_news},
                                ledger_history=perf_context
                            ),
                            timeout=600.0 # 10 minutes absolute max
                        )
                    except asyncio.TimeoutError:
                        logger.error("Meta-Programmer completely timed out (10 minutes)!")
                        code = None

                    if code:
                        new_strategy = loader.save_and_load(code)
                        if new_strategy:
                            active_strategy = new_strategy
                            consecutive_holds = 0
                            logger.info("Successfully evolved AI-generated Strategy.")
                            await bot.send_alert("Strategy Evolved", f"Reason: {regen_reason}")
                except Exception as e:
                    logger.error(f"Meta-programming failed: {e}")

            if not active_strategy:
                logger.warning("Agent has no strategy and failed to write one. Sleeping.")
                dashboard_state.current_activity = "Sleeping (No strategy)"
                await asyncio.sleep(60)
                continue
                
            dashboard_state.current_activity = f"Decision cycle #{cycle_count}"
            
            # Agent State for Governor
            state = AgentState(
                capital=current_capital,
                equity=total_equity,
                survival_score=survival_score,
                health_state=health_state,
                mode=settings.MODE,
                consecutive_losses=consecutive_losses,
                daily_realized_loss=Decimal("0.00"),
                max_drawdown_reached=False
            )
            
            if health_state == "SUSPENDED":
                logger.critical(f"Health: SUSPENDED (score: {survival_score}). All trading disabled.")
                await asyncio.sleep(settings.DECISION_INTERVAL_SECONDS)
                continue
            elif health_state in ["CRITICAL", "DEGRADED"]:
                logger.warning(f"Health: {health_state} (score: {survival_score}). Paper trading only.")
            
            # Survival Floor Enforcer (checks total equity, not cash)
            if total_equity < settings.MINIMUM_SURVIVAL_CAPITAL:
                logger.critical(f"Equity ({total_equity}) below floor ({settings.MINIMUM_SURVIVAL_CAPITAL}). Defense mode only.")
            else:
                # --- 1. Position Management (SELL) ---
                open_positions = portfolio.get_open_positions()
                for pos in open_positions:
                    logger.info(f"Managing Open Position: {pos.symbol}")
                    try:
                        current_price = await exchange.get_ticker_price(pos.symbol)
                        # Fetch live chart data for the strategy to analyze
                        klines = await exchange.get_recent_klines(pos.symbol, interval="15m", limit=10)
                        
                        profit_ratio = (current_price - pos.entry_price) / pos.entry_price
                        
                        
                        # Ask RL Strategy for exit
                        rl_signal = rl_strategy.generate_signal({
                            "symbol": pos.symbol, 
                            "current_price": str(current_price),
                            "recent_klines": klines
                        })
                        
                        try:
                            llm_signal = active_strategy.generate_signal({
                                "symbol": pos.symbol, 
                                "current_price": str(current_price),
                                "recent_klines": klines
                            })
                        except Exception as e:
                            logger.error(f"Strategy crashed during SELL evaluation: {e}")
                            last_strategy_error = f"{type(e).__name__}: {e}"
                            active_strategy = None
                            # Default to HOLD if strategy is broken to protect capital
                            from app.strategies.base import Signal
                            llm_signal = Signal(symbol=pos.symbol, action="HOLD", strength=0.5, metadata={"reason": "Strategy crashed"})
                        
                        rl_action = rl_signal.action if hasattr(rl_signal, 'action') else rl_signal.get('action', 'HOLD')
                        llm_action = llm_signal.action if hasattr(llm_signal, 'action') else llm_signal.get('action', 'HOLD')
                        is_sell = rl_action == "SELL" or llm_action == "SELL"
                        
                        if is_sell or profit_ratio < Decimal("-0.1"):
                            reason = "Strategy SELL (Dynamic Exit)" if is_sell else "Hard Stop-Loss (-10%)"
                            logger.info(f"Closing position {pos.symbol}. Reason: {reason}, PnL: {profit_ratio}")
                            # Execute close
                            order_id = f"mock_sell_{uuid.uuid4().hex[:8]}" if not settings.LIVE_TRADING_ENABLED else "real_order_id"
                            
                            # Real fee calculation
                            trade_fee = (Decimal(str(pos.quantity)) * current_price) * Decimal("0.001")
                            
                            portfolio.close_position(pos.id, current_price, trade_fee, order_id)
                            await bot.send_alert("Trade Closed", f"Symbol: {pos.symbol} at {current_price}")
                            
                            logger.info("Trade closed successfully. Rebooting agent to refresh state...")
                            import sys, os
                            os.execv(sys.executable, ['python3', '-m', 'app.main'])
                    except Exception as e:
                        logger.error(f"Error managing position {pos.symbol}: {e}")

                # --- 2. Opportunity Scanning (BUY) ---
                if len(open_positions) == 0:
                    try:
                        dynamic_watchlist = await exchange.get_top_volume_pairs(limit=5)
                        logger.info(f"Dynamic Watchlist: {dynamic_watchlist}")
                    except Exception as e:
                        logger.error(f"Failed to fetch dynamic watchlist: {e}")
                        dynamic_watchlist = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
                    
                    # Merge injected coins from Telegram chats
                    for coin in INJECTED_WATCHLIST:
                        if coin not in dynamic_watchlist:
                            dynamic_watchlist.append(coin)
                            
                    for symbol in dynamic_watchlist:
                        logger.info(f"Scanning {symbol}...")
                        dashboard_state.current_activity = f"Fetching market data: {symbol}"
                        dashboard_state.active_pipeline_node = "market_data"
                        dashboard_state.pipeline_last_edge = ""
                        try:
                            filters = await exchange.get_symbol_filters(symbol)
                            current_price = await exchange.get_ticker_price(symbol)
                            klines = await exchange.get_recent_klines(symbol, interval="15m", limit=20)
                            
                            market_context = {
                                "symbol": symbol,
                                "current_price": str(current_price),
                                "recent_klines": klines
                            }
                            
                            # Ask Dynamic Strategy
                            dashboard_state.active_pipeline_node = "ai_strategy"
                            dashboard_state.pipeline_last_edge = "market_data->ai_strategy"
                            dashboard_state.current_activity = f"AI Strategy evaluating {symbol}"
                            
                            try:
                                llm_signal = active_strategy.generate_signal(market_context)
                                logger.info(f"LLM Strategy Signal for {symbol}: {llm_signal.action} (Strength: {llm_signal.strength})")
                            except Exception as e:
                                logger.error(f"Strategy crashed during BUY evaluation for {symbol}: {e}")
                                last_strategy_error = f"{type(e).__name__}: {e}"
                                active_strategy = None
                                break
                            
                            # Ask RL Strategy
                            dashboard_state.active_pipeline_node = "rl_policy"
                            dashboard_state.pipeline_last_edge = "market_data->rl_policy"
                            dashboard_state.current_activity = f"RL Policy evaluating {symbol}"
                            rl_signal = rl_strategy.generate_signal(market_context)
                            logger.info(f"RL Policy Signal for {symbol}: {rl_signal.action} (Strength: {rl_signal.strength})")
                            
                            # Aggregate Signals (If either has high conviction, we propose it to the Governor)
                            proposed_action = "HOLD"
                            proposed_strength = 0.5
                            reason = ""
                            rl_action = rl_signal.action if hasattr(rl_signal, 'action') else rl_signal.get('action', 'HOLD')
                            llm_action = llm_signal.action if hasattr(llm_signal, 'action') else llm_signal.get('action', 'HOLD')
                            
                            if rl_action == "BUY" or llm_action == "BUY":
                                rl_strength = rl_signal.strength if hasattr(rl_signal, 'strength') else rl_signal.get('strength', 0.5)
                                llm_strength = llm_signal.strength if hasattr(llm_signal, 'strength') else llm_signal.get('strength', 0.5)
                                proposed_strength = max(float(rl_strength), float(llm_strength))
                                
                                rl_meta = rl_signal.metadata if hasattr(rl_signal, 'metadata') else rl_signal.get('metadata', {})
                                llm_meta = llm_signal.metadata if hasattr(llm_signal, 'metadata') else llm_signal.get('metadata', {})
                                reason = f"RL: {rl_meta.get('reason')} | LLM: {llm_meta.get('reason')}"
                            
                            if proposed_action == "HOLD":
                                consecutive_holds += 1
                                dashboard_state.active_pipeline_node = "ai_council"
                                dashboard_state.pipeline_last_edge = "ai_strategy->ai_council"
                                dashboard_state.pipeline_last_decision = "HOLD"
                                dashboard_state.current_activity = f"HOLD on {symbol}"
                            else:
                                consecutive_holds = 0
                            
                            if proposed_action == "BUY":
                                # Send to AI Council
                                dashboard_state.active_pipeline_node = "ai_council"
                                dashboard_state.pipeline_last_edge = "ai_strategy->ai_council"
                                dashboard_state.current_activity = f"AI Council deliberating BUY {symbol}"
                                # Map Signal to CouncilDecision for RiskGovernor
                                decision = CouncilDecision(
                                    asset=symbol, action="BUY", confidence=proposed_strength,
                                    expected_return=0.05, estimated_risk=0.02, reasoning=reason,
                                    risks=[], invalidating_conditions=[]
                                )
                                
                                risk_decision = governor.evaluate(decision, state, market_filters={"min_notional": filters.min_notional})
                                logger.info(f"Risk Governor on {symbol}: {risk_decision.action} - Reason: {risk_decision.reason}")
                                dashboard_state.active_pipeline_node = "risk_governor"
                                dashboard_state.pipeline_last_edge = "ai_council->risk_governor"
                                dashboard_state.pipeline_last_decision = risk_decision.action
                                dashboard_state.current_activity = f"Risk Governor: {risk_decision.action} {symbol}"
                                
                                if risk_decision.action == "APPROVE" and risk_decision.approved_notional:
                                    logger.info(f"Executing BUY for {symbol} | Notional: ${risk_decision.approved_notional:.2f}")
                                    dashboard_state.active_pipeline_node = "trade"
                                    dashboard_state.pipeline_last_edge = "risk_governor->trade"
                                    dashboard_state.current_activity = f"EXECUTING BUY {symbol}"
                                    order_id = f"mock_buy_{uuid.uuid4().hex[:8]}" if not settings.LIVE_TRADING_ENABLED else "real_order_id"
                                    
                                    # Calculate actual coin quantity based on approved dollar notional
                                    coin_qty = Decimal(str(risk_decision.approved_notional)) / Decimal(str(current_price))
                                    # Truncate to lot size (simplify for mock)
                                    coin_qty = round(coin_qty, 5)
                                    
                                    # Calculate real fee (0.1%)
                                    trade_fee = (coin_qty * current_price) * Decimal("0.001")
                                    
                                    portfolio.open_position(symbol, current_price, coin_qty, trade_fee, order_id)
                                    await bot.send_alert("Trade Opened", f"Symbol: {symbol} at {current_price} | Size: {coin_qty}")
                                    break # Only take one trade at a time
                        except Exception as e:
                            if symbol in INJECTED_WATCHLIST:
                                INJECTED_WATCHLIST.remove(symbol)
                                logger.warning(f"Removed invalid/error symbol {symbol} from injected watchlist.")
                            logger.error(f"Error scanning {symbol}: {e}")
                
            
            # Dynamic Sleep Logic
            active_pos_count = len(portfolio.get_open_positions())
            if active_pos_count > 0:
                sleep_time = 15
                logger.info(f"High-Speed Mode: Watching {active_pos_count} live positions. Sleeping {sleep_time}s...")
            else:
                sleep_time = settings.DECISION_INTERVAL_SECONDS
                logger.info(f"Sleeping for {sleep_time} seconds...")
                
            await asyncio.sleep(sleep_time)
    except KeyboardInterrupt:
        logger.info("Agent shutdown requested.")
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(main())
