from typing import Dict, List, Any
from app.config import WEIGHTS


def calculate_metrics(raw_data: Dict[str, List[dict]]) -> List[dict]:
    """
    计算各ETF的量化指标并按综合得分排序
    盘中模式：用今日实时成交量 vs 昨日收盘成交量
    收盘模式：用T日成交量 vs T-2日成交量
    """
    all_items = []

    for category, items in raw_data.items():
        for item in items:
            code = item["code"]
            name = item["name"]
            data_type = item.get("data_type", "closed")

            if data_type == "realtime":
                # 盘中 / 今日收盘模式：data_fetcher已补全 t2_close/t2_volume/t1_volume
                today_vol = item.get("today_volume", 0)
                current_price = item.get("current_price", 0)
                current_change_pct = item.get("current_change_pct", 0)
                t2_close = item.get("t2_close", current_price)
                t2_volume = item.get("t2_volume", today_vol)
                t1_volume = item.get("t1_volume", today_vol)

                # 两日累计涨幅 = (当前价 - T-2收盘价) / T-2收盘价 * 100
                two_day_change_pct = round((current_price - t2_close) / t2_close * 100, 2) if t2_close else 0
                # 成交量放大：今日成交量 vs T-2成交量
                volume_expand_pct = round((today_vol / max(t2_volume, 1) - 1) * 100, 2)
                # 成交量放大相对昨日
                volume_expand_vs_yesterday = round((today_vol / max(t1_volume, 1) - 1) * 100, 2)

            else:
                # 收盘历史模式：直接用历史数据
                current_price = item.get("current_price", 0)
                yesterday_close = item.get("yesterday_close", 0)
                current_change_pct = item.get("current_change_pct", 0)
                today_volume = item.get("today_volume", 0)

                t0_close = item.get("t0_close", current_price)
                t1_close = item.get("t1_close", yesterday_close)
                t2_close = item.get("t2_close", t0_close)
                t0_vol = item.get("t0_volume", today_volume)
                t1_vol = item.get("t1_volume", t0_vol)
                t2_vol = item.get("t2_volume", t0_vol)

                # 两日累计涨幅：(T收盘价 - T-2收盘价) / T-2收盘价 * 100
                two_day_change_pct = round((t0_close - t2_close) / t2_close * 100, 2) if t2_close else 0
                # 成交量放大：(T成交量 - T-2成交量) / T-2成交量 * 100
                volume_expand_pct = round((t0_vol / max(t2_vol, 1) - 1) * 100, 2)
                # 成交量相对昨日放大
                volume_expand_vs_yesterday = round((t0_vol / max(t1_vol, 1) - 1) * 100, 2)

            # 综合得分（按原始权重）
            composite_score = round(
                current_change_pct * WEIGHTS["current_change"]
                + two_day_change_pct * WEIGHTS["two_day_change"]
                + volume_expand_pct * WEIGHTS["volume_expand"],
                4,
            )

            # volume 字段：realtime/closed_today 用 today_vol，closed 用 today_volume
            vol = today_vol if data_type == "realtime" else item.get("today_volume", 0)

            all_items.append({
                "code": code,
                "name": name,
                "category": category,
                "current_price": current_price,
                "current_change_pct": current_change_pct,
                "two_day_change_pct": two_day_change_pct,
                "volume_expand_pct": volume_expand_pct,
                "volume_expand_vs_yesterday": volume_expand_vs_yesterday,
                "volume": vol,
                "composite_score": composite_score,
                "data_type": data_type,
                "data_date": item.get("data_date", ""),
            })

    # 按综合得分降序
    all_items.sort(key=lambda x: x["composite_score"], reverse=True)
    return all_items


def get_quant_top5(items: List[dict]) -> List[dict]:
    """量化评分TOP5"""
    top5 = items[:5]
    return [
        {
            "rank": i + 1,
            "code": item["code"],
            "name": item["name"],
            "category": item["category"],
            "current_change_pct": item["current_change_pct"],
            "two_day_change_pct": item["two_day_change_pct"],
            "volume_expand_pct": item["volume_expand_pct"],
            "composite_score": item["composite_score"],
            "data_type": item.get("data_type", "closed"),
        }
        for i, item in enumerate(top5)
    ]


# 盘中模式下 T-1/T-2 数据由 data_fetcher 提供（已缓存在 _t1_cache / _t2_cache）
from app.data_fetcher import _t1_cache, _t2_cache
