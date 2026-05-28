import akshare as ak
import pandas as pd
from datetime import datetime, timedelta, time
from typing import Dict, List, Optional, Tuple
from app.config import ETF_POOL, TRADE_MORNING_START, TRADE_MORNING_END, TRADE_AFTERNOON_START, TRADE_AFTERNOON_END

# 盘中模式：T-1 / T-2 历史数据缓存（避免重复请求）
_t1_cache: Dict[str, dict] = {}
_t2_cache: Dict[str, dict] = {}


def should_use_realtime_mode() -> bool:
    """判断当前是否应使用实时/今日数据模式：
    - 工作日 9:30-24:00：盘中实时 + 盘后收盘数据（分钟线已包含今日完整K线）
    - 其他时间：回退到最近收盘历史数据
    """
    now = datetime.now()
    if now.weekday() >= 5:
        return False
    t = now.time()
    morning_start = TRADE_MORNING_START  # 09:30
    # 上午交易 或 下午13:00起（包含盘后15:00-24:00）
    if t >= morning_start:
        return True
    return False


def is_trading_time() -> bool:
    """兼容旧接口：判断是否为盘中交易时段（9:30-11:30 / 13:00-15:00）"""
    return should_use_realtime_mode() and datetime.now().time() <= TRADE_AFTERNOON_END


def is_trading_day() -> bool:
    """判断今天是否为交易日（工作日，排除节假日粗略判断）"""
    now = datetime.now()
    return now.weekday() < 5


def get_exchange_prefix(code: str) -> str:
    """根据ETF代码判断交易所前缀"""
    if code.startswith(("51", "56", "58")):
        return "sh"
    return "sz"


def fetch_realtime_minute(code: str) -> Optional[Dict]:
    """
    盘中数据源：用 stock_zh_a_minute 取今日实时分钟数据
    返回 Dict 包含：current_price, today_volume, current_change_pct, data_date, data_type
    """
    try:
        symbol = f"{get_exchange_prefix(code)}{code}"
        # 取今日1分钟K线（最多返回最近几日，sorted desc）
        df = ak.stock_zh_a_minute(symbol=symbol, period="1", adjust="qfq")
        if df is None or df.empty:
            return None

        # 最新一条就是当前实时价（数据升序排列，最新在末尾）
        latest_row = df.iloc[-1]
        current_price = float(latest_row["close"])

        # 找到今日第一条分钟K线
        today = datetime.now().strftime("%Y-%m-%d")
        today_df = df[df["day"].astype(str).str.startswith(today)].copy()

        if today_df.empty:
            return None

        # 今日开盘价（第一条分钟线的open）
        open_price = float(today_df.iloc[0]["open"])
        # 今日累计成交量（volume列可能为字符串，需转为数值类型再求和）
        today_volume = int(pd.to_numeric(today_df["volume"], errors="coerce").sum())
        # 获取昨日收盘价
        yesterday_close = _get_yesterday_close_sina(code)
        # 今日涨跌幅（相对昨日收盘价）
        if yesterday_close and yesterday_close > 0:
            current_change_pct = round((current_price - yesterday_close) / yesterday_close * 100, 2)
        else:
            current_change_pct = round((current_price - open_price) / open_price * 100, 2)

        return {
            "current_price": current_price,
            "today_volume": today_volume,
            "current_change_pct": current_change_pct,
            "data_date": today,
            "data_type": "realtime",       # 盘中实时
            "yesterday_close": yesterday_close or open_price,
        }
    except Exception as e:
        return None


def _get_t1_t2_history(code: str) -> Tuple[Optional[dict], Optional[dict]]:
    """获取T-1和T-2日历史数据（带缓存）"""
    if code in _t1_cache and code in _t2_cache:
        return _t1_cache[code], _t2_cache[code]
    hist = fetch_history_close(code, n=3)
    if hist and len(hist) >= 3:
        today = datetime.now().strftime("%Y-%m-%d")
        if hist[0]["date"] == today:
            # 收盘后：今天数据已更新
            _t1_cache[code] = hist[1]  # T-1 = 昨天
            _t2_cache[code] = hist[2]  # T-2 = 前天
        else:
            # 盘中：今天数据未更新
            _t1_cache[code] = hist[0]  # T-1 = 昨天
            _t2_cache[code] = hist[1]  # T-2 = 前天
        return _t1_cache[code], _t2_cache[code]
    return None, None


def _get_yesterday_close_sina(code: str) -> Optional[float]:
    """用新浪历史接口获取最近一条日线收盘价（昨收）"""
    try:
        symbol = f"{get_exchange_prefix(code)}{code}"
        df = ak.fund_etf_hist_sina(symbol=symbol)
        if df is None or df.empty:
            return None
        df = df.sort_values("date", ascending=False).reset_index(drop=True)
        today = datetime.now().strftime("%Y-%m-%d")
        latest_date = str(df.iloc[0]["date"])
        # 盘中时 fund_etf_hist_sina 尚未更新今天K线，latest_date 是昨天
        if latest_date == today:
            # 收盘后：今天数据已更新，昨收在第二条
            if len(df) >= 2:
                return float(df.iloc[1]["close"])
        else:
            # 盘中：今天数据未更新，第一条就是昨收
            return float(df.iloc[0]["close"])
        return None
    except Exception:
        return None


def fetch_history_close(code: str, n: int = 3) -> Optional[List[Dict]]:
    """
    非交易时段数据源：用 fund_etf_hist_sina 取最近N条日线
    返回: [{date, close, volume}, ...] 按日期降序
    """
    try:
        symbol = f"{get_exchange_prefix(code)}{code}"
        df = ak.fund_etf_hist_sina(symbol=symbol)
        if df is None or df.empty:
            return None
        df = df.sort_values("date", ascending=False).reset_index(drop=True)
        if len(df) < n:
            return None
        rows = []
        for i in range(n):
            rows.append({
                "date": str(df.iloc[i]["date"]),
                "close": float(df.iloc[i]["close"]),
                "volume": int(df.iloc[i]["volume"]),
            })
        return rows
    except Exception:
        return None


# 20日均价缓存
_ma20_cache: Dict[str, float] = {}

# 30日涨跌幅缓存
_change_30d_cache: Dict[str, Optional[float]] = {}


def fetch_ma20(code: str) -> Optional[float]:
    """获取20日均价（带缓存）"""
    if code in _ma20_cache:
        return _ma20_cache[code]
    try:
        symbol = f"{get_exchange_prefix(code)}{code}"
        df = ak.fund_etf_hist_sina(symbol=symbol)
        if df is None or df.empty:
            return None
        df = df.sort_values("date", ascending=False).reset_index(drop=True)
        # 取最近21条（确保有20个交易日，排除停牌日）
        if len(df) < 20:
            return None
        ma20 = round(df.iloc[:20]["close"].mean(), 4)
        _ma20_cache[code] = ma20
        return ma20
    except Exception:
        return None


def fetch_30d_change(code: str) -> Optional[float]:
    """获取过去30个交易日的涨跌幅
    返回: (当前价 - 30日前价) / 30日前价 * 100
    
    三级fallback机制:
    1) 东方财富: fund_etf_hist_em(qfq) - 尝试1次
    2) 新浪: fund_etf_hist_sina - 尝试1次
    3) akshare备选: fund_etf_hist_min_em - 尝试1次
    """
    if code in _change_30d_cache:
        return _change_30d_cache[code]
    
    # 方案1: 东方财富（前复权）
    try:
        df = ak.fund_etf_hist_em(symbol=code, period="daily", adjust="qfq")
        if df is not None and not df.empty and len(df) >= 31:
            df = df.sort_values("日期", ascending=False).reset_index(drop=True)
            price_now = float(df.iloc[0]["收盘"])
            price_30d_ago = float(df.iloc[30]["收盘"])
            if price_30d_ago > 0:
                change_30d = round((price_now - price_30d_ago) / price_30d_ago * 100, 2)
                _change_30d_cache[code] = change_30d
                return change_30d
    except Exception:
        pass
    
    # 方案2: 新浪数据源
    try:
        prefix = "sh" if code.startswith(("5", "6")) else "sz"
        symbol = f"{prefix}{code}"
        df = ak.fund_etf_hist_sina(symbol=symbol)
        if df is not None and not df.empty and len(df) >= 31:
            df = df.sort_values("date", ascending=False).reset_index(drop=True)
            price_now = float(df.iloc[0]["close"])
            price_30d_ago = float(df.iloc[30]["close"])
            if price_30d_ago > 0:
                change_30d = round((price_now - price_30d_ago) / price_30d_ago * 100, 2)
                _change_30d_cache[code] = change_30d
                return change_30d
    except Exception:
        pass
    
    # 方案3: akshare备选
    try:
        prefix = "sh" if code.startswith(("5", "6", "1")) else "sz"
        symbol = f"{prefix}{code}"
        df = ak.fund_etf_hist_min_em(symbol=symbol, period="daily")
        if df is not None and not df.empty and len(df) >= 31:
            df = df.sort_values("date", ascending=False).reset_index(drop=True)
            price_now = float(df.iloc[0]["close"])
            price_30d_ago = float(df.iloc[30]["close"])
            if price_30d_ago > 0:
                change_30d = round((price_now - price_30d_ago) / price_30d_ago * 100, 2)
                _change_30d_cache[code] = change_30d
                return change_30d
    except Exception:
        pass
    
    # 所有方案都失败
    _change_30d_cache[code] = None
    return None


def fetch_all_etf_data() -> Tuple[Dict[str, List[dict]], bool]:
    """
    获取全部ETF的近期数据
    交易时段：盘中实时分钟线数据 + 昨收对比
    非交易时段：历史日线收盘数据
    返回: (category_data_dict, is_trading_time)
    """
    trading = should_use_realtime_mode()

    result = {}
    # 兜底：如果盘中模式全部获取失败，自动回退到历史日线模式
    realtime_fail_count = 0

    for category, etfs in ETF_POOL.items():
        category_data = []
        for etf in etfs:
            code = etf["code"]
            name = etf["name"]

            if trading:
                # 盘中：实时分钟线
                rt_data = fetch_realtime_minute(code)
                if rt_data is None:
                    # 实时数据获取失败，回退到历史日线
                    hist = fetch_history_close(code, n=5)
                    if hist is None or len(hist) < 3:
                        realtime_fail_count += 1
                        continue
                    t0, t1, t2 = hist[0], hist[1], hist[2]
                    current_price = t0["close"]
                    yesterday_close = t1["close"]
                    current_change_pct = round((current_price - yesterday_close) / yesterday_close * 100, 2)
                    item = {
                        "code": code,
                        "name": name,
                        "category": category,
                        "current_price": current_price,
                        "today_volume": t0["volume"],
                        "current_change_pct": current_change_pct,
                        "data_date": t0["date"],
                        "data_type": "closed",
                        "yesterday_close": yesterday_close,
                        "t0_close": t0["close"],
                        "t1_close": t1["close"],
                        "t2_close": t2["close"],
                        "t0_volume": t0["volume"],
                        "t1_volume": t1["volume"],
                        "t2_volume": t2["volume"],
                        "ma20": fetch_ma20(code),
                        "change_30d": fetch_30d_change(code),
                    }
                    category_data.append(item)
                    continue
                # 获取T-1、T-2历史数据（供calculator计算两日涨幅和成交量放大）
                t1_data, t2_data = _get_t1_t2_history(code)
                item = {
                    "code": code,
                    "name": name,
                    "category": category,
                    "current_price": rt_data["current_price"],
                    "today_volume": rt_data["today_volume"],
                    "current_change_pct": rt_data["current_change_pct"],
                    "data_date": rt_data["data_date"],
                    "data_type": rt_data["data_type"],
                    "yesterday_close": rt_data["yesterday_close"],
                }
                if t2_data:
                    item["t2_close"] = t2_data.get("close", rt_data["current_price"])
                    item["t2_volume"] = t2_data.get("volume", rt_data["today_volume"])
                if t1_data:
                    item["t1_volume"] = t1_data.get("volume", rt_data["today_volume"])
                # 获取20日均价
                ma20 = fetch_ma20(code)
                if ma20 is not None:
                    item["ma20"] = ma20
                # 获取30日涨跌幅
                change_30d = fetch_30d_change(code)
                if change_30d is not None:
                    item["change_30d"] = change_30d
                category_data.append(item)
            else:
                # 非交易时段：历史日线
                hist = fetch_history_close(code, n=5)
                if hist is None or len(hist) < 3:
                    continue
                # hist[0] = T日(今日/最近交易日), hist[1] = T-1, hist[2] = T-2
                t0 = hist[0]   # 今日收盘（或最近交易日收盘）
                t1 = hist[1]  # T-1
                t2 = hist[2]  # T-2

                current_price = t0["close"]
                yesterday_close = t1["close"]
                t_minus_3_close = t2["close"]

                # 当前涨跌幅（相对昨收）
                current_change_pct = round((current_price - yesterday_close) / yesterday_close * 100, 2)
                # 今日成交量
                today_volume = t0["volume"]

                category_data.append({
                    "code": code,
                    "name": name,
                    "category": category,
                    "current_price": current_price,
                    "today_volume": today_volume,
                    "current_change_pct": current_change_pct,
                    "data_date": t0["date"],
                    "data_type": "closed",     # 收盘数据
                    "yesterday_close": yesterday_close,
                    "t0_close": t0["close"],
                    "t1_close": t1["close"],
                    "t2_close": t2["close"],
                    "t0_volume": t0["volume"],
                    "t1_volume": t1["volume"],
                    "t2_volume": t2["volume"],
                    "ma20": fetch_ma20(code),
                    "change_30d": fetch_30d_change(code),
                })

        result[category] = category_data

    # 兜底：盘中模式全部失败时，回退到历史日线模式
    total_etf_count = sum(len(v) for v in ETF_POOL.values())
    if trading and realtime_fail_count >= total_etf_count:
        print(f"[WARNING] 盘中实时数据全部获取失败({realtime_fail_count}/{total_etf_count})，回退到历史日线模式")
        trading = False
        result = {}
        for category, etfs in ETF_POOL.items():
            category_data = []
            for etf in etfs:
                code = etf["code"]
                name = etf["name"]
                hist = fetch_history_close(code, n=5)
                if hist is None or len(hist) < 3:
                    continue
                t0, t1, t2 = hist[0], hist[1], hist[2]
                current_price = t0["close"]
                yesterday_close = t1["close"]
                current_change_pct = round((current_price - yesterday_close) / yesterday_close * 100, 2)
                category_data.append({
                    "code": code, "name": name, "category": category,
                    "current_price": current_price,
                    "today_volume": t0["volume"],
                    "current_change_pct": current_change_pct,
                    "data_date": t0["date"],
                    "data_type": "closed",
                    "yesterday_close": yesterday_close,
                    "t0_close": t0["close"], "t1_close": t1["close"], "t2_close": t2["close"],
                    "t0_volume": t0["volume"], "t1_volume": t1["volume"], "t2_volume": t2["volume"],
                    "ma20": fetch_ma20(code),
                    "change_30d": fetch_30d_change(code),
                })
            result[category] = category_data

    return result, trading
