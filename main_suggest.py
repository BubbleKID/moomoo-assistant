import argparse
import socket
from datetime import datetime

import pytz
from dotenv import load_dotenv

from mvp.config import load_settings
from mvp.notify.discord import send_discord_message
from mvp.portfolio.parser import parse_stocks_file
from mvp.suggest.engine import suggest_for_positions
from mvp.providers.yfinance_provider import YFinanceProvider

try:
	from mvp.providers.futu_provider import FutuProvider  # type: ignore
except Exception:
	FutuProvider = None  # type: ignore


def make_provider(name: str):
	if name.lower() == "futu":
		if FutuProvider is None:
			raise RuntimeError("Futu provider requires futu-api and OpenD running.")
		return FutuProvider()
	if name.lower() == "yfinance":
		return YFinanceProvider()
	raise ValueError(f"Unknown provider: {name}")


def _is_port_open(host: str, port: int, timeout_sec: float = 0.8) -> bool:
	try:
		with socket.create_connection((host, port), timeout=timeout_sec):
			return True
	except Exception:
		return False


def run_once():
	settings = load_settings()
	positions = parse_stocks_file("data/stocks.txt")
	preferred_provider_name = settings.provider

	# Preflight check for Futu OpenD to avoid long blocking retries
	effective_provider_name = preferred_provider_name
	preflight_notes = []
	if preferred_provider_name.lower() == "futu":
		if not _is_port_open(settings.futu_host, settings.futu_port):
			preflight_notes.append(
				f"OpenD not reachable at {settings.futu_host}:{settings.futu_port}; falling back to yfinance"
			)
			effective_provider_name = "yfinance"

	provider = make_provider(effective_provider_name)

	quotes = []
	errors = []
	for pos in positions:
		try:
			q = provider.get_daily_quote(pos.symbol)
			quotes.append(q)
		except Exception as exc:
			errors.append(f"{pos.symbol}: {exc}")

	suggestions = suggest_for_positions(
		positions=positions,
		quotes=quotes,
		take_profit_pct=settings.take_profit_pct,
		stop_loss_pct=settings.stop_loss_pct,
	)

	tz = pytz.timezone(settings.timezone)
	now_local = datetime.now(tz).strftime("%Y-%m-%d %H:%M")

	lines = [
		f"Trade Suggestions @ {now_local} ({settings.timezone})",
		f"Provider requested: {preferred_provider_name}; used: {effective_provider_name}",
		"",
	]
	for s in suggestions:
		chg = (
			f"{s.change_from_cost_pct:+.2f}%" if s.change_from_cost_pct is not None else "n/a"
		)
		lines.append(f"{s.symbol}: {s.action} at {s.current_price:.3f} (P/L vs cost: {chg}) - {s.reason}")

	if preflight_notes or errors:
		lines.append("")
		lines.append("Notes/Errors:")
		for n in preflight_notes:
			lines.append(f"- {n}")
		for e in errors:
			lines.append(f"- {e}")

	send_discord_message(settings.discord_webhook_url, "\n".join(lines))


def main():
	load_dotenv()
	parser = argparse.ArgumentParser(description="MooMoo Assistant - Suggestions")
	parser.add_argument("--once", action="store_true", help="Run one-off execution")
	args = parser.parse_args()
	run_once()


if __name__ == "__main__":
	main()
