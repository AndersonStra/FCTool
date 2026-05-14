from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import init_db

app = FastAPI(title="FCAgent Backend", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


from routers.settings import router as settings_router
from routers.cash import router as cash_router
from routers.transactions import router as transactions_router
from routers.portfolio import router as portfolio_router
from routers.market import router as market_router
from routers.ai import router as ai_router

app.include_router(settings_router)
app.include_router(cash_router)
app.include_router(transactions_router)
app.include_router(portfolio_router)
app.include_router(market_router)
app.include_router(ai_router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
