from dataclasses import dataclass
from typing import List


@dataclass
class Quote:
	symbol: str
	close: float
	previous_close: float
	change_pct: float


@dataclass
class Trigger:
	symbol: str
	reason: str
	price: float
	change_pct: float


def evaluate_rules(
	quotes: List[Quote], take_profit_pct: float, stop_loss_pct: float
) -> List[Trigger]:
	triggers: List[Trigger] = []
	for q in quotes:
		if q.change_pct >= take_profit_pct:
			triggers.append(Trigger(
				symbol=q.symbol,
				reason="take-profit",
				price=q.close,
				change_pct=q.change_pct,
			))
		elif q.change_pct <= stop_loss_pct:
			triggers.append(Trigger(
				symbol=q.symbol,
				reason="stop-loss",
				price=q.close,
				change_pct=q.change_pct,
			))
	return triggers

