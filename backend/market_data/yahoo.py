import httpx
from .base import MarketDataProvider
from models import QuoteResponse, SearchResult


class YahooProvider(MarketDataProvider):
    """Yahoo Finance for US stocks and fallback."""

    def _get_symbol(self, code: str, market: str) -> str:
        if market == "US":
            return code
        elif market == "HK":
            return f"{code.zfill(4)}.HK"
        elif market == "A":
            suffix = ".SS" if code.startswith("6") else ".SZ"
            return f"{code}{suffix}"
        return code

    def get_quote(self, code: str, market: str) -> QuoteResponse:
        symbol = self._get_symbol(code, market)
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=1d"
        r = httpx.get(url, timeout=10)
        data = r.json()["chart"]["result"][0]
        meta = data["meta"]
        return QuoteResponse(
            code=code, name=meta.get("longName", code), market=market,
            current_price=meta["regularMarketPrice"],
            change=meta.get("regularMarketPrice", 0) - meta.get("previousClose", 0),
            change_pct=(meta["regularMarketPrice"] / meta["previousClose"] - 1) * 100 if meta.get("previousClose") else 0,
            open=meta.get("regularMarketOpen", 0),
            high=meta.get("regularMarketDayHigh", 0),
            low=meta.get("regularMarketDayLow", 0),
            volume=meta.get("regularMarketVolume", 0),
            updated_at=str(meta.get("regularMarketTime", "")),
        )

    def get_kline(self, code: str, market: str, days: int = 60) -> list[dict]:
        symbol = self._get_symbol(code, market)
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range={days}d"
        r = httpx.get(url, timeout=10)
        data = r.json()["chart"]["result"][0]
        timestamps = data["timestamp"]
        quotes = data["indicators"]["quote"][0]
        result = []
        for i, ts in enumerate(timestamps[-days:]):
            idx = len(timestamps) - days + i
            result.append({
                "date": str(ts),
                "open": quotes["open"][idx] or 0,
                "high": quotes["high"][idx] or 0,
                "low": quotes["low"][idx] or 0,
                "close": quotes["close"][idx] or 0,
                "volume": quotes["volume"][idx] or 0,
            })
        return result

    def search(self, keyword: str) -> list[SearchResult]:
        url = f"https://query1.finance.yahoo.com/v1/finance/search?q={keyword}"
        r = httpx.get(url, timeout=10)
        data = r.json()
        results = []
        for q in data.get("quotes", [])[:10]:
            if q.get("quoteType") == "EQUITY":
                market = "US"
                if ".HK" in q.get("symbol", ""):
                    market = "HK"
                elif ".SS" in q.get("symbol", "") or ".SZ" in q.get("symbol", ""):
                    market = "A"
                results.append(SearchResult(code=q["symbol"], name=q.get("shortname", ""), market=market))
        return results
