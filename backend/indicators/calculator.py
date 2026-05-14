"""Technical indicators computed from OHLCV data."""


def calc_ma(closes: list[float], period: int) -> list[float]:
    result = [None] * (period - 1)
    for i in range(period - 1, len(closes)):
        result.append(sum(closes[i - period + 1:i + 1]) / period)
    return result


def calc_ema(closes: list[float], period: int) -> list[float]:
    result = [None] * (period - 1)
    if len(closes) < period:
        return result
    multiplier = 2 / (period + 1)
    ema = sum(closes[:period]) / period
    result.append(ema)
    for price in closes[period:]:
        ema = (price - ema) * multiplier + ema
        result.append(ema)
    return result


def calc_macd(closes: list[float], fast: int = 12, slow: int = 26, signal: int = 9):
    ema_fast = calc_ema(closes, fast)
    ema_slow = calc_ema(closes, slow)

    macd_line = []
    for i in range(len(closes)):
        if ema_fast[i] is not None and ema_slow[i] is not None:
            macd_line.append(ema_fast[i] - ema_slow[i])
        else:
            macd_line.append(None)

    valid_macd = [v for v in macd_line if v is not None]
    signal_line = [None] * (len(macd_line) - len(valid_macd))
    if len(valid_macd) >= signal:
        signal_ema = sum(valid_macd[:signal]) / signal
        signal_line.append(signal_ema)
        multiplier = 2 / (signal + 1)
        for v in valid_macd[signal:]:
            signal_ema = (v - signal_ema) * multiplier + signal_ema
            signal_line.append(signal_ema)
    else:
        signal_line.extend([None] * len(valid_macd))

    histogram = []
    for i in range(len(closes)):
        if macd_line[i] is not None and signal_line[i] is not None:
            histogram.append(macd_line[i] - signal_line[i])
        else:
            histogram.append(None)

    return macd_line, signal_line, histogram


def calc_rsi(closes: list[float], period: int = 14) -> list[float]:
    result = [None] * period
    if len(closes) <= period:
        return [None] * len(closes)

    gains, losses = [], []
    for i in range(1, len(closes)):
        delta = closes[i] - closes[i - 1]
        gains.append(max(delta, 0))
        losses.append(max(-delta, 0))

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    rs = avg_gain / avg_loss if avg_loss != 0 else float("inf")
    result.append(100 - (100 / (1 + rs)))

    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        rs = avg_gain / avg_loss if avg_loss != 0 else float("inf")
        result.append(100 - (100 / (1 + rs)))

    return result


def calc_kdj(highs: list[float], lows: list[float], closes: list[float],
             period: int = 9, k_period: int = 3, d_period: int = 3):
    k_values = [None] * (period - 1)
    d_values = [None] * (period - 1)
    j_values = [None] * (period - 1)

    if len(closes) < period:
        return k_values, d_values, j_values

    k, d = 50.0, 50.0
    k_values.append(k)
    d_values.append(d)
    j_values.append(3 * k - 2 * d)

    for i in range(period, len(closes)):
        highest = max(highs[i - period + 1:i + 1])
        lowest = min(lows[i - period + 1:i + 1])
        rsv = (closes[i] - lowest) / (highest - lowest) * 100 if highest != lowest else 50
        k = (k * (k_period - 1) + rsv) / k_period
        d = (d * (d_period - 1) + k) / d_period
        j = 3 * k - 2 * d
        k_values.append(round(k, 2))
        d_values.append(round(d, 2))
        j_values.append(round(j, 2))

    return k_values, d_values, j_values


def summarize_indicators(kline_data: list[dict]) -> str:
    if len(kline_data) < 26:
        return "K线数据不足，无法计算技术指标"

    closes = [d["close"] for d in kline_data]
    highs = [d["high"] for d in kline_data]
    lows = [d["low"] for d in kline_data]
    volumes = [d["volume"] for d in kline_data]

    ma5 = calc_ma(closes, 5)
    ma10 = calc_ma(closes, 10)
    ma20 = calc_ma(closes, 20)
    ma60 = calc_ma(closes, 60) if len(closes) >= 60 else [None] * len(closes)

    macd_line, signal_line, histogram = calc_macd(closes)
    rsi = calc_rsi(closes)
    k, d, j = calc_kdj(highs, lows, closes)

    latest = closes[-1]
    vol_ma5 = sum(volumes[-6:-1]) / 5 if len(volumes) >= 6 else volumes[-1]
    vol_ratio = volumes[-1] / vol_ma5 if vol_ma5 > 0 else 1

    lines = []
    lines.append(f"最新收盘价: {latest:.2f}")

    def fmt_ma(name, values):
        v = values[-1]
        return f"{name}={v:.2f}" if v is not None else f"{name}=N/A"

    lines.append(f"均线: {fmt_ma('MA5', ma5)}, {fmt_ma('MA10', ma10)}, {fmt_ma('MA20', ma20)}, {fmt_ma('MA60', ma60)}")

    above = []
    below = []
    for name, vals in [("MA5", ma5), ("MA10", ma10), ("MA20", ma20), ("MA60", ma60)]:
        if vals[-1] is not None:
            if latest > vals[-1]:
                above.append(name)
            else:
                below.append(name)
    if above:
        lines.append(f"价格位于 {', '.join(above)} 之上")
    if below:
        lines.append(f"价格位于 {', '.join(below)} 之下")

    if macd_line[-1] is not None and signal_line[-1] is not None:
        dif = macd_line[-1]
        dea = signal_line[-1]
        hist = histogram[-1]
        lines.append(f"MACD: DIF={dif:.3f}, DEA={dea:.3f}, 柱={hist:.3f} ({'多头' if dif > dea else '空头'})")

    if rsi[-1] is not None:
        rsi_v = rsi[-1]
        zone = "超买区" if rsi_v > 70 else "超卖区" if rsi_v < 30 else "中性区"
        lines.append(f"RSI(14)={rsi_v:.1f} ({zone})")

    if k[-1] is not None:
        lines.append(f"KDJ: K={k[-1]:.1f}, D={d[-1]:.1f}, J={j[-1]:.1f}")

    lines.append(f"成交量: {volumes[-1]:.0f} (相对5日均量 {vol_ratio:.1%})")

    return "\n".join(lines)
