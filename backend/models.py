from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import date


Market = Literal["A", "HK", "US"]
Currency = Literal["CNY", "HKD", "USD"]
Direction = Literal["BUY", "SELL"]
CashType = Literal["DEPOSIT", "WITHDRAW"]
RefType = Literal["transaction", "portfolio"]
ModelName = Literal["gpt", "claude", "deepseek", "kimi"]


# --- Holdings ---
class HoldingBase(BaseModel):
    stock_code: str
    stock_name: str
    market: Market
    currency: Currency
    quantity: float = 0
    avg_cost: float = 0
    total_cost: float = 0


class HoldingResponse(HoldingBase):
    id: int
    updated_at: str
    current_price: Optional[float] = None
    market_value: Optional[float] = None
    pnl: Optional[float] = None
    pnl_pct: Optional[float] = None
    position_pct: Optional[float] = None


# --- Transactions ---
class TransactionBase(BaseModel):
    trade_date: date
    stock_code: str
    stock_name: str
    market: Market
    currency: Currency
    direction: Direction
    quantity: float = Field(gt=0)
    price: float = Field(gt=0)
    amount: float = Field(gt=0)
    fee: float = 0
    notes: str = ""


class TransactionCreate(TransactionBase):
    pass


class TransactionUpdate(BaseModel):
    trade_date: Optional[date] = None
    stock_code: Optional[str] = None
    stock_name: Optional[str] = None
    market: Optional[Market] = None
    currency: Optional[Currency] = None
    direction: Optional[Direction] = None
    quantity: Optional[float] = Field(default=None, gt=0)
    price: Optional[float] = Field(default=None, gt=0)
    amount: Optional[float] = Field(default=None, gt=0)
    fee: Optional[float] = None
    notes: Optional[str] = None


class TransactionResponse(TransactionBase):
    id: int
    created_at: str


# --- Cash ---
class CashRecordBase(BaseModel):
    currency: Currency
    amount: float = Field(gt=0)
    type: CashType
    date: date
    notes: str = ""


class CashRecordCreate(CashRecordBase):
    pass


class CashRecordResponse(CashRecordBase):
    id: int
    created_at: str


class CashBalance(BaseModel):
    currency: Currency
    balance: float


# --- Settings ---
class SettingUpdate(BaseModel):
    value: str


# --- AI ---
class AISuggestRequest(BaseModel):
    model: ModelName
    prompt: str
    stock_code: Optional[str] = None
    refresh: bool = False


class AISuggestResponse(BaseModel):
    model: str
    suggestion: str
    context_summary: str = ""


class AISuggestionResponse(BaseModel):
    id: int
    ref_type: str
    ref_id: Optional[int]
    model: str
    prompt: str
    suggestion: str
    created_at: str


# --- Portfolio ---
class PortfolioSummary(BaseModel):
    holdings_by_currency: dict
    total_assets_base: float
    base_currency: str
    exchange_rates: dict


class HoldingsImport(BaseModel):
    holdings: list[HoldingBase]
    cash: list[CashRecordCreate] = []


# --- Market ---
class QuoteResponse(BaseModel):
    code: str
    name: str
    market: Market
    current_price: float
    change: float
    change_pct: float
    open: float
    high: float
    low: float
    volume: float
    updated_at: str


class SearchResult(BaseModel):
    code: str
    name: str
    market: Market


# --- Pagination ---
class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    size: int
