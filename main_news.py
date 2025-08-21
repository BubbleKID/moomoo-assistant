import argparse
import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv

from mvp.config import _get_env_bool, _get_env_str  # reuse helpers
from mvp.notify.discord import send_discord_message
from mvp.news.google_news import fetch_latest_news


def read_symbols_from_file(path: str) -> List[str]:
	file_path = Path(path)
	if not file_path.exists():
		raise FileNotFoundError(f"Stocks file not found: {path}")
	symbols: List[str] = []
	for line in file_path.read_text(encoding="utf-8").splitlines():
		line = line.strip()
		if not line or line.startswith("#"):
			continue
		# support formats:
		# - SYMBOL
		# - SYMBOL,Optional Name
		# - SYMBOL QTY@COST (e.g., WMT 25@101.58)
		first = line.split(",", 1)[0].strip()
		first = first.split()[0] if first else first
		if first:
			symbols.append(first)
	return symbols


def run_news_once():
	webhook = _get_env_str("DISCORD_WEBHOOK_URL")
	if not webhook:
		raise ValueError("DISCORD_WEBHOOK_URL is required")
	stocks_file = _get_env_str("STOCKS_FILE", "data/stocks.txt")
	news_window_hours = int(_get_env_str("NEWS_WINDOW_HOURS", "24"))
	news_per_symbol = int(_get_env_str("NEWS_PER_SYMBOL", "5"))
	news_lang = _get_env_str("NEWS_LANG", "en-US")

	symbols = read_symbols_from_file(stocks_file)

	lines: List[str] = []
	lines.append("Latest Stock News")
	lines.append("")
	for sym in symbols:
		articles = fetch_latest_news(sym, window_hours=news_window_hours, max_items=news_per_symbol, lang=news_lang)
		if not articles:
			continue
		lines.append(f"{sym}:")
		for a in articles:
			title = a.get("title", "").strip()
			link = a.get("link", "").strip()
			lines.append(f"- {title} ({link})")
		lines.append("")

	content = "\n".join(lines).strip()
	if content:
		send_discord_message(webhook_url=webhook, content=content)


def main():
	load_dotenv()
	parser = argparse.ArgumentParser(description="MooMoo Assistant - News Only")
	parser.add_argument("--once", action="store_true", help="Run one-off execution")
	args = parser.parse_args()

	# For MVP only once; scheduling can be done via Task Scheduler
	run_news_once()


if __name__ == "__main__":
	main()
