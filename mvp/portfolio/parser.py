from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional


@dataclass
class Position:
	symbol: str
	quantity: Optional[float]
	cost: Optional[float]
	# raw line for debugging
	raw: str


def parse_stocks_file(path: str) -> List[Position]:
	file_path = Path(path)
	if not file_path.exists():
		raise FileNotFoundError(f"Stocks file not found: {path}")
	positions: List[Position] = []
	for line in file_path.read_text(encoding="utf-8").splitlines():
		raw = line.rstrip("\n")
		line = line.strip()
		# Strip UTF-8 BOM if present (e.g., from some editors on Windows)
		if line.startswith("\ufeff"):
			line = line.lstrip("\ufeff")
		if not line or line.startswith("#"):
			continue
		# Accept forms:
		# - SYMBOL
		# - SYMBOL,Name
		# - SYMBOL QTY@COST (e.g., WMT 25@101.58)
		symbol_part = line.split(",", 1)[0].strip()
		first_token = symbol_part.split()[0]
		quantity = None
		cost = None
		# Try parse pattern like QTY@COST after first token
		rest_tokens = symbol_part.split()[1:]
		if rest_tokens:
			maybe = rest_tokens[0]
			if "@" in maybe:
				qty_str, cost_str = maybe.split("@", 1)
				try:
					quantity = float(qty_str)
					cost = float(cost_str)
				except Exception:
					quantity = None
					cost = None
		positions.append(Position(symbol=first_token, quantity=quantity, cost=cost, raw=raw))
	return positions


