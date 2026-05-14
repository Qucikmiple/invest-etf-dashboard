from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

INITIAL_CASH = 1_000_000.0  # 初始资金 100 万

class Position(BaseModel):
    code: str
    name: str
    shares: int          # 持仓份额
    avg_cost: float      # 持仓均价
    current_price: float # 当前市价（快照，买入时填入）
    updated_at: str      # 更新时间

class TradeRecord(BaseModel):
    id: str
    time: str            # 操作时间
    action: str          # buy | sell
    code: str
    name: str
    price: float         # 成交价
    shares: int          # 成交份额
    amount: float        # 成交金额
    note: str = ""

class SimPortfolio(BaseModel):
    initial_cash: float = INITIAL_CASH
    positions: List[Position] = []
    trades: List[TradeRecord] = []
    
    def total_cost(self) -> float:
        return sum(p.shares * p.avg_cost for p in self.positions)
    
    def total_value(self) -> float:
        return sum(p.shares * p.current_price for p in self.positions)
    
    def profit(self) -> float:
        return self.total_value() - self.total_cost()
    
    def profit_pct(self) -> float:
        cost = self.total_cost()
        return (self.profit() / cost * 100) if cost > 0 else 0.0
    
    def available_cash(self) -> float:
        return self.initial_cash - self.total_cost()
