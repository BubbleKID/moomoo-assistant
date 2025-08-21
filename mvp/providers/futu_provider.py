from typing import Optional

from mvp.config import load_settings
from mvp.rules import Quote


class FutuProvider:
	def __init__(self):
		try:
			# Lazy import so users without futu-api can still use yfinance path
			from futu import OpenQuoteContext  # type: ignore
		except Exception as exc:  # pylint: disable=broad-except
			raise RuntimeError("futu-api not installed or import failed") from exc
		self._OpenQuoteContext = OpenQuoteContext  # type: ignore
		self._ctx: Optional[object] = None

	def _ensure_ctx(self):
		if self._ctx is not None:
			return self._ctx
		settings = load_settings()
		self._ctx = self._OpenQuoteContext(host=settings.futu_host, port=settings.futu_port)  # type: ignore
		return self._ctx

	def _normalize_symbol(self, symbol: str) -> str:
		# If user passes AAPL and market=US -> US.AAPL
		if "." not in symbol:
			market = load_settings().futu_market
			return f"{market}.{symbol}"
		return symbol

	def get_daily_quote(self, symbol: str) -> Quote:
		ctx = self._ensure_ctx()
		code = self._normalize_symbol(symbol)
		# Fetch last 2 days kline
		ret, df = ctx.get_cur_kline(code=code, num=2, ktype="K_DAY")  # type: ignore
		if ret != 0 or df is None or df.empty or len(df) < 2:
			raise RuntimeError(f"Insufficient Futu data for {code}")
		close = float(df["close"].iloc[-1])
		prev_close = float(df["close"].iloc[-2])
		if prev_close == 0:
			raise RuntimeError(f"Previous close is zero for {code}")
		change_pct = (close / prev_close - 1.0) * 100.0
		return Quote(symbol=code, close=close, previous_close=prev_close, change_pct=change_pct)

	def __del__(self):
		try:
			if getattr(self, "_ctx", None) is not None:
				self._ctx.close()  # type: ignore
		except Exception:
			pass
