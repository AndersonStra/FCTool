from abc import ABC, abstractmethod
from models import QuoteResponse, SearchResult


class MarketDataProvider(ABC):
    @abstractmethod
    def get_quote(self, code: str, market: str) -> QuoteResponse:
        ...

    @abstractmethod
    def get_kline(self, code: str, market: str, days: int = 60) -> list[dict]:
        ...

    @abstractmethod
    def search(self, keyword: str) -> list[SearchResult]:
        ...
