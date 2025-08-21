import time
from datetime import datetime, timedelta, timezone
from typing import List, Dict
from urllib.parse import quote_plus

import feedparser


def _now_utc() -> datetime:
	return datetime.now(timezone.utc)


def fetch_latest_news(symbol: str, window_hours: int = 24, max_items: int = 5, lang: str = "en-US") -> List[Dict]:
	# Build Google News RSS search URL. We use a recency hint "when:Xd" in the query, and additionally filter by published time locally.
	query = quote_plus(f"{symbol} when:1d")
	# Keep defaults to avoid locale complexity; Google will serve a default feed
	url = f"https://news.google.com/rss/search?q={query}"
	feed = feedparser.parse(url)
	items: List[Dict] = []
	if not feed or not feed.entries:
		return items

	cutoff = _now_utc() - timedelta(hours=window_hours)
	for entry in feed.entries:
		published_dt = None
		if hasattr(entry, "published_parsed") and entry.published_parsed:
			# published_parsed is time.struct_time in UTC
			published_dt = datetime.fromtimestamp(time.mktime(entry.published_parsed), tz=timezone.utc)
		elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
			published_dt = datetime.fromtimestamp(time.mktime(entry.updated_parsed), tz=timezone.utc)

		if published_dt is None or published_dt < cutoff:
			continue

		items.append({
			"title": getattr(entry, "title", ""),
			"link": getattr(entry, "link", ""),
			"published": published_dt.isoformat(),
			"source": getattr(getattr(entry, "source", {}), "title", ""),
		})
		if len(items) >= max_items:
			break
	return items


