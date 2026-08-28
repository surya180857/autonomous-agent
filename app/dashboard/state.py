"""
Dashboard State: Shared in-memory state object and log interceptor.
The agent's main loop updates this object; the FastAPI server reads it.
"""
import time
import collections
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

# --- Shared State ---
@dataclass
class DashboardState:
    # Agent Core
    status: str = "STARTING"
    mode: str = "PAPER"
    capital: float = 0.0
    initial_capital: float = 10.0
    health_state: str = "STARTING"
    survival_score: float = 0.0
    cycle_count: int = 0
    consecutive_holds: int = 0

    # Positions
    open_positions: List[Dict] = field(default_factory=list)

    # Tasks
    tasks: List[Dict] = field(default_factory=lambda: [
        {"id": 1, "title": "Scan market conditions and identify opportunities", "status": "doing", "agent": "Jim"},
        {"id": 2, "title": "Calculate portfolio VaR and stress test", "status": "todo", "agent": "Dwight"},
        {"id": 3, "title": "Review and approve trading strategy", "status": "todo", "agent": "Michael"}
    ])

    # RL Status
    rl_status: str = "No policy loaded"
    shadow_rl_status: str = "No shadow policy"
    rl_last_signal: str = "N/A"
    shadow_last_signal: str = "N/A"

    # Council / AI
    active_models: List[str] = field(default_factory=list)
    council_last_decision: str = "N/A"
    council_last_confidence: float = 0.0

    # Research
    injected_watchlist: List[str] = field(default_factory=list)
    last_research_at: Optional[str] = None

    # RL Training
    rl_training_status: str = "Idle"
    rl_last_trained_at: Optional[str] = None

    # Activity
    current_activity: str = "Booting..."
    last_cycle_at: Optional[str] = None

    # ── Neural Network Live State ──
    # Which node in the pipeline is currently active (e.g. "market_data", "ai_strategy", "ai_council", "rl_policy", "shadow_rl", "researcher", "risk_governor", "trade")
    active_pipeline_node: str = ""
    # The edge currently being traversed as a tuple string e.g. "market_data->ai_strategy"
    pipeline_last_edge: str = ""
    pipeline_last_decision: str = "N/A"  # BUY / SELL / HOLD

# Global singleton accessed by both main.py and the API server
dashboard_state = DashboardState()

# --- Live Log Interceptor ---
# Stores the last N log lines for the dashboard terminal view
MAX_LOG_LINES = 200
live_logs: collections.deque = collections.deque(maxlen=MAX_LOG_LINES)

class DashboardLogHandler(logging.Handler):
    """Intercepts Python log records and stores them in the live_logs deque."""
    def emit(self, record: logging.LogRecord):
        msg = self.format(record)
        live_logs.append({
            "ts": time.time(),
            "level": record.levelname,
            "msg": msg
        })

def install_log_handler():
    """Installs the dashboard log handler on the root logger."""
    handler = DashboardLogHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    logging.getLogger().addHandler(handler)
