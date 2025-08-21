from dataclasses import dataclass
from typing import List, Optional

from mvp.rules import Quote
from mvp.portfolio.parser import Position


@dataclass
class Suggestion:
	symbol: str
	action: str  # e.g., HOLD, SELL, TAKE_PROFIT, STOP_LOSS
	current_price: float
	change_from_cost_pct: Optional[float]
	reason: str


def suggest_for_positions(
	positions: List[Position],
	quotes: List[Quote],
	take_profit_pct: float,
	stop_loss_pct: float,
) -> List[Suggestion]:
	quote_map = {q.symbol.split(".")[-1]: q for q in quotes}  # map by raw ticker without market
	suggestions: List[Suggestion] = []
	for p in positions:
		q = quote_map.get(p.symbol.split(".")[-1])
		if not q:
			continue
		change_from_cost = None
		reason = ""
		action = "HOLD"
		if p.cost is not None:
			if p.cost == 0:
				change_from_cost = None
			else:
				change_from_cost = (q.close / p.cost - 1.0) * 100.0
				if change_from_cost >= take_profit_pct:
					action = "TAKE_PROFIT"
					reason = f">= {take_profit_pct}% vs cost"
				elif change_from_cost <= stop_loss_pct:
					action = "STOP_LOSS"
					reason = f"<= {stop_loss_pct}% vs cost"
		suggestions.append(
			Suggestion(
				symbol=p.symbol,
				action=action,
				current_price=q.close,
				change_from_cost_pct=change_from_cost,
				reason=reason or "rules not met",
			)
		)
	return suggestions


