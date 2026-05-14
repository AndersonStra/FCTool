from fastapi import APIRouter, HTTPException
from database import get_connection
from models import HoldingResponse, PortfolioSummary, HoldingsImport
from market_data.sina import SinaProvider
from market_data.yahoo import YahooProvider

router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])


def _get_market_provider(market: str):
    if market in ("A", "HK"):
        return SinaProvider()
    return YahooProvider()


def _get_base_currency(conn) -> str:
    row = conn.execute("SELECT value FROM settings WHERE key = 'base_currency'").fetchone()
    return row["value"] if row else "CNY"


def _get_exchange_rates() -> dict:
    rates = {}
    try:
        import httpx
        r = httpx.get("https://query1.finance.yahoo.com/v8/finance/chart/USDCNY=X", timeout=5)
        usdcny = r.json()["chart"]["result"][0]["meta"]["regularMarketPrice"]
        r = httpx.get("https://query1.finance.yahoo.com/v8/finance/chart/HKDCNY=X", timeout=5)
        hkdcny = r.json()["chart"]["result"][0]["meta"]["regularMarketPrice"]
        rates["USD"] = usdcny
        rates["HKD"] = hkdcny
    except Exception:
        rates["USD"] = 7.2
        rates["HKD"] = 0.92
    rates["CNY"] = 1.0
    return rates


def _to_base_currency(amount: float, currency: str, rates: dict, base: str) -> float:
    if currency == base:
        return amount
    if base == "CNY":
        return amount * rates.get(currency, 1.0)
    in_cny = amount * rates.get(currency, 1.0)
    return in_cny / rates.get(base, 1.0)


@router.get("/", response_model=list[HoldingResponse])
def get_portfolio():
    conn = get_connection()
    holdings = conn.execute("SELECT * FROM holdings ORDER BY market, stock_code").fetchall()
    conn.close()

    result = []
    for h in holdings:
        h_dict = dict(h)
        try:
            provider = _get_market_provider(h["market"])
            quote = provider.get_quote(h["stock_code"], h["market"])
            h_dict["current_price"] = quote.current_price
            h_dict["market_value"] = quote.current_price * h["quantity"]
            h_dict["pnl"] = h_dict["market_value"] - h["total_cost"]
            h_dict["pnl_pct"] = (h_dict["pnl"] / h["total_cost"] * 100) if h["total_cost"] else 0
        except Exception:
            h_dict["current_price"] = None
            h_dict["market_value"] = None
            h_dict["pnl"] = None
            h_dict["pnl_pct"] = None
        result.append(HoldingResponse(**h_dict))

    rates = _get_exchange_rates()
    conn = get_connection()
    base = _get_base_currency(conn)
    conn.close()

    total_assets = sum(
        _to_base_currency((r.market_value or 0), r.currency, rates, base)
        for r in result
    )
    conn = get_connection()
    cash_rows = conn.execute(
        "SELECT currency, COALESCE(SUM(amount), 0) as balance FROM cash_records GROUP BY currency"
    ).fetchall()
    conn.close()
    for cr in cash_rows:
        total_assets += _to_base_currency(cr["balance"], cr["currency"], rates, base)

    for r in result:
        if r.market_value and total_assets > 0:
            r.position_pct = round(
                _to_base_currency(r.market_value, r.currency, rates, base) / total_assets * 100, 2
            )

    return result


@router.get("/summary", response_model=PortfolioSummary)
def get_summary():
    conn = get_connection()
    holdings = conn.execute("SELECT * FROM holdings").fetchall()
    cash_rows = conn.execute(
        "SELECT currency, COALESCE(SUM(amount), 0) as balance FROM cash_records GROUP BY currency"
    ).fetchall()
    base = _get_base_currency(conn)
    conn.close()

    rates = _get_exchange_rates()
    cash_map = {r["currency"]: r["balance"] for r in cash_rows}
    for cur in ("CNY", "HKD", "USD"):
        if cur not in cash_map:
            cash_map[cur] = 0.0

    holdings_by_currency = {}
    for cur in ("CNY", "HKD", "USD"):
        cur_holdings = [h for h in holdings if h["currency"] == cur]
        market_value = 0
        for h in cur_holdings:
            try:
                provider = _get_market_provider(h["market"])
                quote = provider.get_quote(h["stock_code"], h["market"])
                market_value += quote.current_price * h["quantity"]
            except Exception:
                market_value += h["total_cost"]
        cash = cash_map.get(cur, 0)
        holdings_by_currency[cur] = {
            "market_value": round(market_value, 2),
            "cash": round(cash, 2),
            "total": round(market_value + cash, 2),
        }

    total_base = sum(
        _to_base_currency(v["total"], cur, rates, base)
        for cur, v in holdings_by_currency.items()
    )

    return PortfolioSummary(
        holdings_by_currency=holdings_by_currency,
        total_assets_base=round(total_base, 2),
        base_currency=base,
        exchange_rates={k: round(v, 4) for k, v in rates.items()},
    )


@router.post("/holdings/import")
def import_holdings(body: HoldingsImport):
    conn = get_connection()
    for h in body.holdings:
        conn.execute(
            """INSERT INTO holdings (stock_code, stock_name, market, currency, quantity, avg_cost, total_cost)
               VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(stock_code) DO UPDATE SET
               stock_name=?, market=?, currency=?, quantity=?, avg_cost=?, total_cost=?,
               updated_at=datetime('now')""",
            (h.stock_code, h.stock_name, h.market, h.currency, h.quantity, h.avg_cost, h.total_cost,
             h.stock_name, h.market, h.currency, h.quantity, h.avg_cost, h.total_cost),
        )
    for c in body.cash:
        conn.execute(
            "INSERT INTO cash_records (currency, amount, type, date, notes) VALUES (?, ?, ?, ?, ?)",
            (c.currency, c.amount, c.type, c.date.isoformat() if hasattr(c.date, 'isoformat') else c.date, c.notes),
        )
    conn.commit()
    conn.close()
    return {"message": f"Imported {len(body.holdings)} holdings and {len(body.cash)} cash records"}
