from fastapi import APIRouter, HTTPException
from database import get_connection
from models import CashRecordCreate, CashRecordResponse, CashBalance

router = APIRouter(prefix="/api/cash", tags=["cash"])


@router.get("/", response_model=list[CashBalance])
def get_balances():
    conn = get_connection()
    rows = conn.execute(
        "SELECT currency, COALESCE(SUM(amount), 0) as balance FROM cash_records GROUP BY currency"
    ).fetchall()
    conn.close()
    result = []
    for row in rows:
        result.append(CashBalance(currency=row["currency"], balance=row["balance"]))
    for cur in ("CNY", "HKD", "USD"):
        if not any(r.currency == cur for r in result):
            result.append(CashBalance(currency=cur, balance=0.0))
    return result


@router.post("/", response_model=CashRecordResponse)
def create_cash_record(body: CashRecordCreate):
    conn = get_connection()
    cursor = conn.execute(
        """INSERT INTO cash_records (currency, amount, type, date, notes)
           VALUES (?, ?, ?, ?, ?)""",
        (body.currency, body.amount, body.type, body.date.isoformat(), body.notes),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM cash_records WHERE id = ?", (cursor.lastrowid,)).fetchone()
    conn.close()
    return dict(row)


@router.get("/records", response_model=list[CashRecordResponse])
def get_records(limit: int = 50, offset: int = 0):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM cash_records ORDER BY date DESC, id DESC LIMIT ? OFFSET ?",
        (limit, offset),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
