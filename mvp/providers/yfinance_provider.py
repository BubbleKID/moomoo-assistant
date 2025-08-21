import os
import time
from typing import Optional, Tuple

import requests
import yfinance as yf

from mvp.rules import Quote


class YFinanceProvider:
	def __init__(self):
		self._session = requests.Session()
		self._session.headers.update(
			{
				"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
			}
		)
		# Proxy support from environment
		proxy_http = os.getenv("HTTP_PROXY") or os.getenv("http_proxy")
		proxy_https = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy")
		proxies = {}
		if proxy_http:
			proxies["http"] = proxy_http
		if proxy_https:
			proxies["https"] = proxy_https
		if proxies:
			self._session.proxies.update(proxies)

	def _normalize_symbol(self, symbol: str) -> str:
		# Convert Futu-style to Yahoo-style when possible
		# e.g., HK.00700 -> 0700.HK ; US.AAPL -> AAPL
		if "." in symbol and symbol.count(".") == 1 and symbol.split(".")[0] in {"US", "HK"}:
			market, code = symbol.split(".")
			if market == "US":
				return code
			if market == "HK":
				# Left pad to 4 digits if numeric
				if code.isdigit():
					code = code.zfill(4)
				return f"{code}.HK"
		return symbol

	def _fetch_history(self, ticker: str):
		retries = 3
		last_exc: Optional[Exception] = None
		for _ in range(retries):
			try:
				# Primary path: Ticker().history
				hist = yf.Ticker(ticker, session=self._session).history(
					period="10d", interval="1d", prepost=False, auto_adjust=False
				)
				if hist is not None and not hist.empty and "Close" in hist.columns:
					return hist
				# Fallback: yf.download
				hist2 = yf.download(
						tickers=ticker,
						period="10d",
						interval="1d",
						progress=False,
						prepost=False,
						auto_adjust=False,
						session=self._session,
					)
				if hist2 is not None and not hist2.empty and "Close" in hist2.columns:
					return hist2
			except Exception as exc:  # network/parse hiccups
				last_exc = exc
				time.sleep(0.6)
		# If reached here, raise
		if last_exc:
			raise last_exc
		raise RuntimeError("No history returned from Yahoo Finance")

	def _fetch_stooq_last_two(self, ticker: str) -> Tuple[float, float]:
		# Stooq formatting:
		# - US symbols typically require ".us" suffix, e.g., wmt.us, aapl.us
		# - HK symbols: 0700.hk
		sym = ticker.lower()
		if "." not in sym:
			# assume US if no market suffix present
			if sym.isalnum():
				sym = f"{sym}.us"
		url = f"https://stooq.com/q/d/l/?s={sym}&i=d"
		resp = self._session.get(url, timeout=8)
		resp.raise_for_status()
		lines = [ln for ln in resp.text.splitlines() if ln and not ln.lower().startswith("date")]  # skip header
		if len(lines) < 2:
			raise RuntimeError("Insufficient Stooq data")
		last = lines[-1].split(",")
		prev = lines[-2].split(",")
		# CSV: date,open,high,low,close,volume
		close = float(last[4])
		prev_close = float(prev[4])
		if prev_close == 0:
			raise RuntimeError("Previous close is zero (Stooq)")
		return close, prev_close

	def _last_two_valid_closes(self, hist) -> Tuple[float, float]:
		series = hist["Close"].dropna()
		if len(series) < 2:
			raise RuntimeError("Insufficient data (need two valid closes)")
		close = float(series.iloc[-1])
		prev_close = float(series.iloc[-2])
		if prev_close == 0:
			raise RuntimeError("Previous close is zero")
		return close, prev_close

	def get_daily_quote(self, symbol: str) -> Quote:
		ticker = self._normalize_symbol(symbol)
		try:
			hist = self._fetch_history(ticker)
			close, prev_close = self._last_two_valid_closes(hist)
		except Exception:
			# Yahoo failed; try Stooq as a lightweight fallback
			close, prev_close = self._fetch_stooq_last_two(ticker)
		change_pct = (close / prev_close - 1.0) * 100.0
		return Quote(symbol=ticker, close=close, previous_close=prev_close, change_pct=change_pct)
