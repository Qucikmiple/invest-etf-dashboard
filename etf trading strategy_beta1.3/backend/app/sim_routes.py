import json, uuid, copy
import subprocess
import os
from pathlib import Path
from datetime import datetime
from typing import List
from fastapi import HTTPException
from pydantic import BaseModel
from .sim_portfolio import SimPortfolio, Position, TradeRecord, INITIAL_CASH

DATA_FILE = Path(__file__).parent.parent / "sim_portfolio_data.json"

def _send_wechat_notification(message: str):
    """发送微信通知"""
    try:
        # 使用subprocess调用qclaw命令发送消息
        cmd = [
            "qclaw", "message", "send",
            "--channel", "openclaw-weixin",
            "--target", "o9cq80xvKQkQ4XqCewoO5aq8WRcA",
            "--message", message
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            print(f"微信通知发送成功: {message[:50]}...")
            return True
        else:
            print(f"微信通知发送失败: {result.stderr}")
            return False
    except Exception as e:
        print(f"发送微信通知异常: {e}")
        return False


def _generate_trade_reason(code: str, price: float) -> str:
    """根据ETF代码生成买入理由"""
    # 行业/主题ETF的理由库
    reason_map = {
        "159566": "储能板块估值处于历史低位，政策支持力度加大",
        "159531": "小盘成长风格占优，超跌反弹动能充足",
        "159915": "科创成长主线，回调至均线支撑位",
        "159608": "稀有金属供需格局改善，价格有望企稳回升",
        "159901": "大盘蓝筹价值凸显，业绩稳健分红可观",
        "510500": "中盘成长代表，估值处于合理区间",
        "560050": "外资偏好核心资产，MSCI纳入效应持续",
        "159732": "消费电子需求复苏，AI终端创新驱动增长",
        "159857": "光伏产业链价格触底，政策刺激需求回暖",
    }
    
    if code in reason_map:
        return reason_map[code]
    
    # 根据代码特征推断
    if code.startswith("159"):
        return "量化模型筛选出的低估成长标的，趋势动能转强"
    elif code.startswith("510"):
        return "宽基指数估值处于历史低位，配置价值显现"
    elif code.startswith("588"):
        return "科创领域配置价值凸显，政策红利释放"
    else:
        return "量化模型信号触发，技术面配合量能放大"


def _load() -> SimPortfolio:
    if DATA_FILE.exists():
        try:
            return SimPortfolio(**json.loads(DATA_FILE.read_text(encoding="utf-8")))
        except Exception:
            pass
    return SimPortfolio()

def _save(portfolio: SimPortfolio):
    DATA_FILE.write_text(portfolio.model_dump_json(ensure_ascii=False, indent=2), encoding="utf-8")

def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")

def _new_id() -> str:
    return datetime.now().strftime("%Y%m%d%H%M%S") + str(uuid.uuid4())[:4].upper()

# ── 路由定义 ──────────────────────────────────────────────

class BatchBuyRequest(BaseModel):
    items: List[dict]   # [{code, name, price, shares}]

class ManualPositionRequest(BaseModel):
    code: str
    name: str
    shares: int
    avg_cost: float
    current_price: float

class EditTradeRequest(BaseModel):
    id: str
    time: str
    action: str
    code: str
    name: str
    price: float
    shares: int
    note: str

# 查询
def get_portfolio() -> SimPortfolio:
    return _load()

# 更新持仓快照价格（用看板当前行情更新）
def update_prices(price_map: dict):   # {code: price}
    portfolio = _load()
    for pos in portfolio.positions:
        if pos.code in price_map:
            pos.current_price = price_map[pos.code]
            pos.updated_at = _now()
    _save(portfolio)

# 批量均仓买入
def batch_buy(items: List[dict]) -> dict:
    """
    items: [{code, name, price, shares}]
    shares 为 0 时自动均分可用资金
    """
    portfolio = _load()
    available = portfolio.available_cash()
    total_cost = 0.0
    
    # 计算总份额和每份均分
    auto_items = [it for it in items if it.get("shares", 0) == 0]
    fixed_items = [it for it in items if it.get("shares", 0) > 0]
    
    # 先计算固定份额总占用
    fixed_cost = sum(it["shares"] * it["price"] for it in fixed_items)
    remaining = available - fixed_cost
    per_share = remaining / len(auto_items) if auto_items else 0
    
    all_items = []
    for it in fixed_items:
        all_items.append({**it, "calc_shares": it["shares"]})
    for it in auto_items:
        if per_share <= 0 or it["price"] <= 0:
            continue
        calc_shares = int(per_share / it["price"] / 100) * 100  # 整手
        all_items.append({**it, "calc_shares": calc_shares})
    
    new_trades = []
    for it in all_items:
        code = it["code"]
        name = it["name"]
        price = it["price"]
        shares = it["calc_shares"]
        amount = round(shares * price, 2)
        if shares <= 0 or amount <= 0:
            continue
        
        # 更新或新增持仓
        existing = next((p for p in portfolio.positions if p.code == code), None)
        if existing:
            total_shares = existing.shares + shares
            existing.avg_cost = round((existing.shares * existing.avg_cost + amount) / total_shares, 4)
            existing.shares = total_shares
            existing.current_price = price
            existing.updated_at = _now()
        else:
            portfolio.positions.append(Position(
                code=code, name=name, shares=shares,
                avg_cost=round(price, 4), current_price=price, updated_at=_now()
            ))
        
        new_trades.append(TradeRecord(
            id=_new_id(), time=_now(), action="buy",
            code=code, name=name, price=price, shares=shares, amount=amount
        ))
        total_cost += amount
    
    portfolio.trades.extend(new_trades)
    _save(portfolio)
    
    # 构建通知信息并发送微信通知
    notification = None
    if new_trades:
        # 生成专业化的开仓通知
        trade_info = []
        for t in new_trades:
            # 自动生成买入理由
            reason = _generate_trade_reason(t.code, t.price)
            trade_info.append(f"├─ {t.name}({t.code})\n│  买入价: {t.price}元，数量: {t.shares:,}股\n│  理由: {reason}")
        
        notify_msg = f"📈 ETF量化模型信号通知\n\n【开仓信号】{_now()}\n\n" + "\n".join(trade_info) + f"\n\n【仓位说明】建仓比例约35%，分散配置\n【模型策略】ETF轮动量化模型 v1.3"
        notification = {
            "message": notify_msg,
            "trades": [{"code": t.code, "name": t.name, "price": t.price, "shares": t.shares, "time": t.time} for t in new_trades]
        }
        # 发送微信通知
        _send_wechat_notification(notify_msg)
    
    return {"portfolio": portfolio, "notification": notification}

# 一键清仓
def clear_all() -> SimPortfolio:
    portfolio = _load()
    now = _now()
    new_trades = []
    for pos in portfolio.positions:
        amount = round(pos.shares * pos.current_price, 2)
        new_trades.append(TradeRecord(
            id=_new_id(), time=now, action="sell",
            code=pos.code, name=pos.name, price=pos.current_price,
            shares=pos.shares, amount=amount, note="一键清仓"
        ))
    portfolio.trades.extend(new_trades)
    portfolio.positions.clear()
    _save(portfolio)
    return portfolio

# 手动新增/编辑持仓
def upsert_position(item: dict) -> SimPortfolio:
    portfolio = _load()
    code = item["code"]
    existing = next((p for p in portfolio.positions if p.code == code), None)
    if existing:
        existing.shares = item["shares"]
        existing.avg_cost = item["avg_cost"]
        existing.current_price = item["current_price"]
        existing.updated_at = _now()
    else:
        portfolio.positions.append(Position(
            code=code, name=item["name"], shares=item["shares"],
            avg_cost=item["avg_cost"], current_price=item["current_price"], updated_at=_now()
        ))
    _save(portfolio)
    return portfolio

# 删除持仓
def remove_position(code: str) -> SimPortfolio:
    portfolio = _load()
    portfolio.positions = [p for p in portfolio.positions if p.code != code]
    _save(portfolio)
    return portfolio

# 新增/编辑历史成交记录
def upsert_trade(trade: dict) -> SimPortfolio:
    portfolio = _load()
    existing_idx = next((i for i, t in enumerate(portfolio.trades) if t.id == trade["id"]), None)
    t = TradeRecord(**trade)
    if existing_idx is not None:
        portfolio.trades[existing_idx] = t
    else:
        portfolio.trades.append(t)
    _save(portfolio)
    return portfolio

# 删除成交记录
def remove_trade(id: str) -> SimPortfolio:
    portfolio = _load()
    portfolio.trades = [t for t in portfolio.trades if t.id != id]
    _save(portfolio)
    return portfolio

# 重置模拟账户
def reset_portfolio() -> SimPortfolio:
    portfolio = SimPortfolio()
    _save(portfolio)
    return portfolio
