from decimal import Decimal
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    # Core
    INITIAL_CAPITAL: Decimal = Field(default=Decimal("5.00"))
    MODE: str = Field(default="SIMULATION")
    LIVE_TRADING_ENABLED: bool = Field(default=False)
    KILL_SWITCH: bool = Field(default=False)
    WITHDRAWALS_DISABLED: bool = Field(default=True)

    # Binance
    BINANCE_API_KEY: str = Field(default="")
    BINANCE_API_SECRET: str = Field(default="")
    BINANCE_TESTNET: bool = Field(default=True)
    BINANCE_BASE_URL: str = Field(default="https://testnet.binance.vision")

    # Risk Parameters
    MAX_RISK_PER_TRADE: Decimal = Field(default=Decimal("0.02"))
    MAX_DAILY_LOSS: Decimal = Field(default=Decimal("0.10"))
    MAX_DRAWDOWN: Decimal = Field(default=Decimal("0.20"))
    MINIMUM_SURVIVAL_CAPITAL: Decimal = Field(default=Decimal("1.00"))

    # AI Council
    COUNCIL_ENABLED: bool = Field(default=True)
    USE_GPT: bool = Field(default=False)
    TAVILY_API_KEY: str = Field(default="")
    TAVILY_API_KEY_2: str = Field(default="")
    TAVILY_API_KEY_3: str = Field(default="")
    OPENROUTER_API_KEY: str = Field(default="")
    OPENROUTER_API_KEY_2: str = Field(default="")
    OPENROUTER_API_KEY_3: str = Field(default="")
    OPENROUTER_API_KEY_4: str = Field(default="")
    OPENROUTER_API_KEY_5: str = Field(default="")
    OPENROUTER_BASE_URL: str = Field(default="https://openrouter.ai/api/v1")
    OPENAI_API_KEY: Optional[str] = None
    # OpenRouter free model chain
    COUNCIL_MODEL_1: Optional[str] = Field(default="nvidia/nemotron-3.5-lightning:free")
    COUNCIL_MODEL_2: Optional[str] = Field(default="google/gemma-4-26b-a4b-it:free")
    COUNCIL_MODEL_3: Optional[str] = Field(default="thinkingmachines/inkling:free")
    COUNCIL_MODEL_4: Optional[str] = Field(default="poolside/laguna-s-2.1:free")
    # Provider switch: 'omniroute' or 'openrouter'
    ACTIVE_LLM_PROVIDER: str = Field(default="omniroute")
    # OmniRoute
    OMNIROUTE_BASE_URL: str = Field(default="http://localhost:20128/v1")
    OMNIROUTE_API_KEY: str = Field(default="")
    # OmniRoute free model chain (100% free via community endpoints)
    OMNIROUTE_MODEL_1: Optional[str] = Field(default="oc/qwen3.6-plus-free")
    OMNIROUTE_MODEL_2: Optional[str] = Field(default="tllm/openrouter_deepseek_r1")
    OMNIROUTE_MODEL_3: Optional[str] = Field(default="aug/kimi-k2.6")
    OMNIROUTE_MODEL_4: Optional[str] = Field(default="aug/claude-sonnet-4.6-thinking")
    AI_MAX_REQUESTS_PER_HOUR: int = Field(default=12)
    DECISION_INTERVAL_SECONDS: int = Field(default=300)
    HIGH_VOLATILITY_INTERVAL_SECONDS: int = Field(default=60)

    # Telegram
    TELEGRAM_BOT_TOKEN: str = Field(default="")
    TELEGRAM_CHAT_ID: str = Field(default="")
    TELEGRAM_ALERTS_ENABLED: bool = Field(default=True)
    REPORT_TIME: str = Field(default="08:00")
    REPORT_TIMEZONE: str = Field(default="Asia/Kolkata")

    # Hosting
    HOSTING_MONTHLY_COST: Decimal = Field(default=Decimal("0"))

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
