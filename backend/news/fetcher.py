import json
import xml.etree.ElementTree as ET
from datetime import date
import httpx
from database import get_connection


def get_news(stock_code: str, market: str, stock_name: str = "", refresh: bool = False) -> dict:
    today = date.today().isoformat()

    if not refresh:
        conn = get_connection()
        cached = conn.execute(
            "SELECT news_json, bullish_bearish_json FROM news_cache WHERE stock_code = ? AND date = ?",
            (stock_code, today),
        ).fetchone()
        conn.close()
        if cached:
            return {
                "news": json.loads(cached["news_json"]),
                "bullish_bearish": json.loads(cached["bullish_bearish_json"]),
            }

    news_items = _fetch_from_sources(stock_code, market, stock_name)

    conn = get_connection()
    conn.execute(
        """INSERT INTO news_cache (stock_code, date, news_json, bullish_bearish_json)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(stock_code, date) DO UPDATE SET
           news_json = ?, bullish_bearish_json = ?, created_at = datetime('now')""",
        (stock_code, today, json.dumps(news_items, ensure_ascii=False), "{}",
         json.dumps(news_items, ensure_ascii=False), "{}"),
    )
    conn.commit()
    conn.close()

    return {"news": news_items, "bullish_bearish": {}}


def _fetch_from_sources(stock_code: str, market: str, stock_name: str) -> list[dict]:
    items = []

    # Yahoo Finance RSS news
    try:
        if market == "US":
            symbol = stock_code
        elif market == "HK":
            symbol = f"{stock_code.zfill(4)}.HK"
        elif market == "A":
            suffix = ".SS" if stock_code.startswith("6") else ".SZ"
            symbol = f"{stock_code}{suffix}"
        else:
            symbol = stock_code

        news_url = f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={symbol}&region=US&lang=en-US"
        r = httpx.get(news_url, timeout=10)
        root = ET.fromstring(r.text)
        for item_elem in root.findall(".//item")[:5]:
            title = item_elem.find("title")
            desc = item_elem.find("description")
            link = item_elem.find("link")
            items.append({
                "title": title.text if title is not None else "",
                "summary": (desc.text or "")[:200] if desc is not None else "",
                "source": "Yahoo Finance",
                "url": link.text if link is not None else "",
            })
    except Exception:
        pass

    # Sina news search (for CN/HK stocks)
    if market in ("A", "HK"):
        try:
            keyword = stock_name or stock_code
            url = f"https://search.sina.com.cn/news?q={keyword}&range=all&c=news&sort=time"
            r = httpx.get(url, headers={"Referer": "https://finance.sina.com.cn"}, timeout=10)
            r.encoding = "utf-8"
        except Exception:
            pass

    if not items:
        items.append({
            "title": f"暂无{stock_name or stock_code}相关新闻",
            "summary": "当前数据源未返回新闻结果",
            "source": "system",
            "url": "",
        })

    return items


def format_news_for_context(news_data: dict) -> str:
    news_items = news_data.get("news", [])
    if not news_items:
        return "近期无相关新闻"

    lines = ["近期新闻:"]
    for i, item in enumerate(news_items[:5], 1):
        lines.append(f"  {i}. [{item.get('source', '')}] {item.get('title', '')}")
        if item.get("summary"):
            lines.append(f"     {item['summary'][:150]}")
    return "\n".join(lines)
