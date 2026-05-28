from pydantic import BaseModel
from typing import List, Optional


class ETFItem(BaseModel):
    code: str
    name: str
    category: str
    current_price: float
    current_change_pct: float
    two_day_change_pct: float
    volume_expand_pct: float
    composite_score: float
    volume: int
    ma20: Optional[float] = None
    ma20_confirmed: Optional[bool] = None
    change_30d: Optional[float] = None
    change_30d_score: Optional[float] = None
    data_date: Optional[str] = None
    data_type: Optional[str] = None
    short_term_score: Optional[int] = None
    short_term_signal: Optional[str] = None
    short_term_detail: Optional[str] = None


class QuantRecommend(BaseModel):
    rank: int
    code: str
    name: str
    category: str
    current_change_pct: float
    two_day_change_pct: float
    volume_expand_pct: float
    ma20: Optional[float] = None
    ma20_confirmed: Optional[bool] = None
    change_30d: Optional[float] = None
    change_30d_score: Optional[float] = None
    composite_score: float
    short_term_score: Optional[int] = None
    short_term_signal: Optional[str] = None
    short_term_detail: Optional[str] = None


class LLMRecommend(BaseModel):
    rank: int
    code: str
    name: str
    category: str
    reason: str


class DashboardData(BaseModel):
    etf_list: List[ETFItem]
    quant_top5: List[QuantRecommend]
    llm_top5: List[LLMRecommend]
    data_time: str
    is_trading_time: bool
    data_type: str = "closed"


class RefreshResponse(BaseModel):
    success: bool
    message: str
    data: Optional[DashboardData] = None
