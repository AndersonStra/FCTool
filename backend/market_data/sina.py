import httpx
from .base import MarketDataProvider
from models import QuoteResponse, SearchResult


class SinaProvider(MarketDataProvider):
    """Sina Finance API for A-shares and HK stocks."""

    def _get_symbol(self, code: str, market: str) -> str:
        if market == "A":
            prefix = "sh" if code.startswith(("6", "5", "9")) else "sz"
            return f"{prefix}{code}"
        elif market == "HK":
            return f"rt_hk{code.zfill(5)}"
        raise ValueError(f"Unsupported market: {market}")

    def get_quote(self, code: str, market: str) -> QuoteResponse:
        symbol = self._get_symbol(code, market)
        url = f"https://hq.sinajs.cn/list={symbol}"
        r = httpx.get(url, headers={"Referer": "https://finance.sina.com.cn"}, timeout=10)
        r.encoding = "gbk"
        data = r.text.split('"')[1].split(",")

        if market == "A":
            return QuoteResponse(
                code=code, name=data[0], market=market,
                current_price=float(data[3]),
                change=float(data[3]) - float(data[2]),
                change_pct=(float(data[3]) - float(data[2])) / float(data[2]) * 100,
                open=float(data[1]), high=float(data[4]), low=float(data[5]),
                volume=float(data[8]), updated_at=f"{data[30]} {data[31]}",
            )
        else:
            return QuoteResponse(
                code=code, name=data[1], market=market,
                current_price=float(data[6]), change=float(data[7]),
                change_pct=float(data[8]),
                open=float(data[2]), high=float(data[3]), low=float(data[4]),
                volume=float(data[13]), updated_at=data[17],
            )

    def get_kline(self, code: str, market: str, days: int = 60) -> list[dict]:
        if market == "A":
            symbol = self._get_symbol(code, market)
        else:
            symbol = f"hk{code.zfill(5)}"

        url = f"https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData?symbol={symbol}&scale=240&ma=no&datalen={days}"
        r = httpx.get(url, timeout=10)
        data = r.json()

        result = []
        for item in data[-days:]:
            result.append({
                "date": item["day"],
                "open": float(item["open"]),
                "high": float(item["high"]),
                "low": float(item["low"]),
                "close": float(item["close"]),
                "volume": float(item["volume"]),
            })
        return result

    def search(self, keyword: str) -> list[SearchResult]:
        url = f"https://suggest3.sinajs.cn/suggest/type=11,12,13,14,15&key={keyword}"
        r = httpx.get(url, timeout=10)
        r.encoding = "gbk"
        text = r.text
        results = []
        for line in text.split(";"):
            if "=" in line:
                parts = line.split('"')
                if len(parts) >= 2:
                    items = parts[1].split(";")
                    for item in items:
                        if item and "," in item:
                            fields = item.split(",")
                            if len(fields) >= 4:
                                code = fields[2]
                                mkt = fields[1] if len(fields) > 1 else ""
                                market = "A" if mkt in ("11", "12", "13", "14") else "HK" if mkt == "15" else "US"
                                results.append(SearchResult(code=code, name=fields[3], market=market))
        return results[:10]
