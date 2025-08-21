import argparse
from datetime import datetime

import pytz
from dotenv import load_dotenv

from mvp.config import _get_env_str, _get_env_float
from mvp.notify.discord import send_discord_message
from mvp.portfolio.parser import parse_stocks_file
from mvp.providers.yfinance_provider import YFinanceProvider
from mvp.suggest.engine import suggest_for_positions

try:
	from mvp.providers.futu_provider import FutuProvider  # type: ignore
except Exception:
	FutuProvider = None  # type: ignore

from mvp.ai.analyzer import generate_portfolio_analysis


def make_provider(name: str):
	if name.lower() == "futu":
		if FutuProvider is None:
			raise RuntimeError("Futu provider requires futu-api and OpenD running.")
		return FutuProvider()
	if name.lower() == "yfinance":
		return YFinanceProvider()
	raise ValueError(f"Unknown provider: {name}")


def run_once(stocks_path: str):
	provider_name = _get_env_str("PROVIDER", "yfinance")
	take_profit = _get_env_float("TAKE_PROFIT_PCT", 5.0)
	stop_loss = _get_env_float("STOP_LOSS_PCT", -3.0)
	timezone = _get_env_str("TIMEZONE", "Asia/Shanghai")
	positions = parse_stocks_file(stocks_path)
	provider = make_provider(provider_name)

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
		take_profit_pct=take_profit,
		stop_loss_pct=stop_loss,
	)

	analysis = generate_portfolio_analysis(positions, quotes)

	tz = pytz.timezone(timezone)
	now_local = datetime.now(tz).strftime("%Y-%m-%d %H:%M")

	lines = [
		f"AI Portfolio Analysis @ {now_local} ({timezone})",
		f"Provider: {provider_name}",
		"",
	]

	if analysis:
		lines.append(analysis)
	else:
		lines.append("[AI 未启用或未配置，以下为规则引擎建议，语言化展示]")
		for s in suggestions:
			chg = (
				f"{s.change_from_cost_pct:+.2f}%" if s.change_from_cost_pct is not None else "n/a"
			)
			zh_action = {
				"TAKE_PROFIT": "考虑止盈",
				"STOP_LOSS": "考虑止损",
				"HOLD": "持有",
			}.get(s.action, s.action)
			lines.append(f"- {s.symbol}: {zh_action}，现价 {s.current_price:.3f}，相对成本盈亏 {chg}（{s.reason}）")

	if errors:
		lines.append("")
		lines.append("Errors:")
		for e in errors:
			lines.append(f"- {e}")

	content = "\n".join(lines)
	webhook = _get_env_str("DISCORD_WEBHOOK_URL")
	if webhook:
		send_discord_message(webhook, content, username="MooMoo AI")
	else:
		print(content)


def main():
	load_dotenv()
	parser = argparse.ArgumentParser(description="MooMoo Assistant - AI Analysis")
	parser.add_argument("--file", default="data/stocks.txt", help="Path to stocks file")
	args = parser.parse_args()
	run_once(args.file)


if __name__ == "__main__":
	main()


