import os
from dataclasses import dataclass
from typing import List


def _get_env_str(name: str, default: str = "") -> str:
	value = os.getenv(name)
	return value if value is not None and value != "" else default


def _get_env_float(name: str, default: float) -> float:
	value = os.getenv(name)
	if value is None or value == "":
		return default
	return float(value)


def _get_env_bool(name: str, default: bool) -> bool:
	value = os.getenv(name)
	if value is None or value == "":
		return default
	return str(value).strip().lower() in {"1", "true", "yes", "y"}


@dataclass
class Settings:
	discord_webhook_url: str
	provider: str
	symbols: List[str]
	take_profit_pct: float
	stop_loss_pct: float
	always_notify: bool
	run_at: str
	timezone: str
	# futu
	futu_host: str
	futu_port: int
	futu_market: str


def load_settings() -> Settings:
	webhook = _get_env_str("DISCORD_WEBHOOK_URL")
	provider = _get_env_str("PROVIDER", "yfinance")
	symbols_raw = _get_env_str("SYMBOLS", "AAPL,MSFT")
	symbols = [s.strip() for s in symbols_raw.split(",") if s.strip()]
	take_profit = _get_env_float("TAKE_PROFIT_PCT", 5.0)
	stop_loss = _get_env_float("STOP_LOSS_PCT", -3.0)
	always_notify = _get_env_bool("ALWAYS_NOTIFY", False)
	run_at = _get_env_str("RUN_AT", "16:10")
	timezone = _get_env_str("TIMEZONE", "Asia/Shanghai")

	futu_host = _get_env_str("FUTU_HOST", "127.0.0.1")
	futu_port_str = _get_env_str("FUTU_PORT", "11111")
	futu_port = int(futu_port_str) if futu_port_str else 11111
	futu_market = _get_env_str("FUTU_MARKET", "US")

	if not webhook:
		raise ValueError("DISCORD_WEBHOOK_URL is required")
	if not symbols:
		raise ValueError("SYMBOLS is required")

	return Settings(
		discord_webhook_url=webhook,
		provider=provider,
		symbols=symbols,
		take_profit_pct=take_profit,
		stop_loss_pct=stop_loss,
		always_notify=always_notify,
		run_at=run_at,
		timezone=timezone,
		futu_host=futu_host,
		futu_port=futu_port,
		futu_market=futu_market,
	)

