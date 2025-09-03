from pydantic import BaseModel
from typing import Optional


class CurrencyRate(BaseModel):
    id: str
    symbol: str
    name: str
    current_price: float


class FinanceRatesResponse(BaseModel):
    ton: Optional[CurrencyRate] = None
    stars: dict[str, float]
    ton_rub: Optional[float] = None
    usdt_rub: Optional[float] = None
