"""Assembles the complete AI context: portfolio + technicals + news."""

from database import get_connection
from market_data.sina import SinaProvider
from market_data.yahoo import YahooProvider
from indicators.calculator import summarize_indicators
from news.fetcher import get_news, format_news_for_context


def _get_provider(market: str):
    if market in ("A", "HK"):
        return SinaProvider()
    return YahooProvider()


def build_context(user_prompt: str, stock_code: str | None = None, refresh: bool = False) -> tuple[str, str]:
    conn = get_connection()

    holdings = conn.execute("SELECT * FROM holdings ORDER BY market, stock_code").fetchall()
    cash_rows = conn.execute(
        "SELECT currency, COALESCE(SUM(amount), 0) as balance FROM cash_records GROUP BY currency"
    ).fetchall()
    base_currency = conn.execute(
        "SELECT value FROM settings WHERE key = 'base_currency'"
    ).fetchone()
    base = base_currency["value"] if base_currency else "CNY"
    conn.close()

    portfolio_lines = ["## 用户持仓数据\n"]
    if not holdings:
        portfolio_lines.append("当前无持仓")

    total_market_value = {"CNY": 0.0, "HKD": 0.0, "USD": 0.0}
    for h in holdings:
        hd = dict(h)
        try:
            provider = _get_provider(hd["market"])
            quote = provider.get_quote(hd["stock_code"], hd["market"])
            price = quote.current_price
        except Exception:
            price = hd["avg_cost"]

        market_value = price * hd["quantity"]
        pnl = market_value - hd["total_cost"]
        pnl_pct = (pnl / hd["total_cost"] * 100) if hd["total_cost"] else 0
        total_market_value[hd["currency"]] += market_value

        portfolio_lines.append(
            f"- {hd['stock_name']} ({hd['stock_code']}.{hd['market']}) "
            f"持仓{hd['quantity']:.0f}股 成本{hd['avg_cost']:.2f} 现价{price:.2f} "
            f"市值{market_value:,.2f} {hd['currency']} "
            f"浮盈{pnl:+,.2f} ({pnl_pct:+.2f}%)"
        )

    cash_map = {r["currency"]: r["balance"] for r in cash_rows}
    for cur in ("CNY", "HKD", "USD"):
        if cur not in cash_map:
            cash_map[cur] = 0.0

    portfolio_lines.append("\n现金余额:")
    for cur, bal in cash_map.items():
        portfolio_lines.append(f"  {cur}: {bal:,.2f}")

    portfolio_lines.append("\n各币种总资产:")
    for cur in ("CNY", "HKD", "USD"):
        total = total_market_value[cur] + cash_map[cur]
        portfolio_lines.append(f"  {cur}: {total:,.2f} (股票{total_market_value[cur]:,.2f} + 现金{cash_map[cur]:,.2f})")

    portfolio_lines.append(f"\n基准币种: {base}")
    portfolio_lines.append("\n仓位占比 (占总资产):")
    for h in holdings:
        hd = dict(h)
        try:
            provider = _get_provider(hd["market"])
            quote = provider.get_quote(hd["stock_code"], hd["market"])
            price = quote.current_price
        except Exception:
            price = hd["avg_cost"]
        mv = price * hd["quantity"]
        cur_total = total_market_value[hd["currency"]] + cash_map[hd["currency"]]
        pct = (mv / cur_total * 100) if cur_total > 0 else 0
        portfolio_lines.append(f"  {hd['stock_name']}: {pct:.1f}% (of {hd['currency']})")

    portfolio_text = "\n".join(portfolio_lines)

    technical_text = ""
    news_text = ""
    if stock_code and holdings:
        target = None
        for h in holdings:
            if h["stock_code"] == stock_code:
                target = dict(h)
                break
        if target:
            try:
                provider = _get_provider(target["market"])
                kline = provider.get_kline(target["stock_code"], target["market"], days=60)
                technical_text = f"## 技术指标 ({target['stock_name']})\n\n"
                technical_text += summarize_indicators(kline)
            except Exception as e:
                technical_text = f"## 技术指标\n\n获取失败: {e}"

            news_data = get_news(
                target["stock_code"], target["market"], target["stock_name"], refresh=refresh
            )
            news_text = format_news_for_context(news_data)

    system_prompt = f"""你是专业的投资分析助手。你有以下实时数据用于分析：

{portfolio_text}

{technical_text}

{news_text}

请基于以上数据回答用户问题。你的分析应该：
1. 引用具体数据支撑观点
2. 指出潜在风险和机会
3. 区分事实与推测
4. 不做具体的买卖建议，只提供分析框架和需要关注的要点
5. 回答使用中文"""

    return system_prompt, user_prompt
