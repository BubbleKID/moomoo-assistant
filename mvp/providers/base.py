from abc import ABC, abstractmethod
from typing import Protocol

from mvp.rules import Quote


class Provider(ABC):
	@abstractmethod
	def get_daily_quote(self, symbol: str) -> Quote:
		raise NotImplementedError

