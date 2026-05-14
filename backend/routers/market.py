from fastapi import APIRouter, HTTPException, Query
from models import QuoteResponse, SearchResult, Market
from market_data.sina import SinaProvider
from market_data.yahoo import YahooProvider

router = APIRouter(prefix="/api/market", tags=["market"])


def _get_provider(market: str):
    if market in ("A", "HK"):
        return SinaProvider()
    return YahooProvider()


@router.get("/quote", response_model=QuoteResponse)
def get_quote(code: str = Query(...), market: Market = Query(...)):
    try:
        provider = _get_provider(market)
        return provider.get_quote(code, market)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"行情获取失败: {str(e)}")


@router.get("/search", response_model=list[SearchResult])
def search(keyword: str = Query(..., min_length=1)):
    results = []
    for provider in [SinaProvider(), YahooProvider()]:
        try:
            results.extend(provider.search(keyword))
        except Exception:
            pass
    seen = set()
    unique = []
    for r in results:
        key = f"{r.code}_{r.market}"
        if key not in seen:
            seen.add(key)
            unique.append(r)
    return unique[:20]
