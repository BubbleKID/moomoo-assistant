import argparse
import time
from datetime import datetime

import pytz
import schedule
from dotenv import load_dotenv

from mvp.config import load_settings
from mvp.rules import evaluate_rules
from mvp.notify.discord import send_discord_message
from mvp.providers.yfinance_provider import YFinanceProvider

try:
	from mvp.providers.futu_provider import FutuProvider  # type: ignore
except Exception:
	FutuProvider = None  # type: ignore


def make_provider(provider_name: str):
	if provider_name.lower() == "futu":
		if FutuProvider is None:
			raise RuntimeError(
				"Futu provider requested but not available. Install futu-api and configure OpenD."
			)
		return FutuProvider()
	if provider_name.lower() == "yfinance":
		return YFinanceProvider()
	raise ValueError(f"Unknown provider: {provider_name}")


def run_once():
	settings = load_settings()
	provider = make_provider(settings.provider)

	quotes = []
	errors = []
	for symbol in settings.symbols:
		try:
			quote = provider.get_daily_quote(symbol)
			quotes.append(quote)
		except Exception as exc:
			errors.append(f"{symbol}: {exc}")

	triggers = evaluate_rules(
		quotes,
		take_profit_pct=settings.take_profit_pct,
		stop_loss_pct=settings.stop_loss_pct,
	)

	should_notify = settings.always_notify or len(triggers) > 0
	if not should_notify:
		return

	tz = pytz.timezone(settings.timezone)
	now_local = datetime.now(tz).strftime("%Y-%m-%d %H:%M")

	lines = [
		f"MooMoo Assistant Summary @ {now_local} ({settings.timezone})",
		f"Provider: {settings.provider}",
		"",
	]

	for q in quotes:
		lines.append(
			f"{q.symbol}: close={q.close:.3f}, prev_close={q.previous_close:.3f}, change={q.change_pct:+.2f}%"
		)

	if triggers:
		lines.append("")
		lines.append("Triggers:")
		for t in triggers:
			lines.append(
				f"- {t.symbol} {t.reason} at {t.price:.3f} ({t.change_pct:+.2f}%)"
			)
	if errors:
		lines.append("")
		lines.append("Errors:")
		for e in errors:
			lines.append(f"- {e}")

	content = "\n".join(lines)
	send_discord_message(webhook_url=settings.discord_webhook_url, content=content)


def run_schedule():
	settings = load_settings()
	schedule.clear()
	schedule.every().day.at(settings.run_at).do(run_once)
	print(f"[Scheduler] Will run daily at {settings.run_at} ({settings.timezone})")
	while True:
		schedule.run_pending()
		time.sleep(1)


def main():
	load_dotenv()
	parser = argparse.ArgumentParser(description="MooMoo Assistant MVP")
	parser.add_argument("--once", action="store_true", help="Run one-off execution")
	parser.add_argument("--serve", action="store_true", help="Run daily scheduler")
	args = parser.parse_args()

	if args.serve:
		run_schedule()
		return
	# default: once
	run_once()


if __name__ == "__main__":
	main()
