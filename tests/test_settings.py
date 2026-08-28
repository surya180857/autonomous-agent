import pytest
from pydantic import ValidationError
from decimal import Decimal
from app.config.settings import Settings

def test_settings_default_values():
    settings = Settings(_env_file=None, BINANCE_API_KEY="test", BINANCE_API_SECRET="test", OPENROUTER_API_KEY="test", TELEGRAM_BOT_TOKEN="test", TELEGRAM_CHAT_ID="test")
    assert settings.INITIAL_CAPITAL == Decimal("5.00")
    assert settings.MODE == "SIMULATION"
    assert settings.LIVE_TRADING_ENABLED is False
    assert settings.KILL_SWITCH is False
    assert settings.WITHDRAWALS_DISABLED is True
    assert settings.OPENROUTER_API_KEY_2 == ""
    assert settings.OPENROUTER_API_KEY_3 == ""
    assert settings.OPENROUTER_API_KEY_4 == ""

def test_settings_validation_errors():
    with pytest.raises(ValidationError):
        # Invalid decimal type
        Settings(_env_file=None, INITIAL_CAPITAL="not_a_number", BINANCE_API_KEY="test", BINANCE_API_SECRET="test", OPENROUTER_API_KEY="test", TELEGRAM_BOT_TOKEN="test", TELEGRAM_CHAT_ID="test")
