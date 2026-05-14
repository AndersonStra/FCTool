from fastapi import APIRouter, HTTPException
from database import get_connection
from models import (
    TransactionCreate, TransactionUpdate, TransactionResponse, PaginatedResponse
)

router = APIRouter(prefix="/api/transactions", tags=["transactions"])


def _update_holding_on_buy(conn, txn: dict):
    existing = conn.execute(
        "SELECT * FROM holdings WHERE stock_code = ?", (txn["stock_code"],)
    ).fetchone()
    if existing:
        new_qty = existing["quantity"] + txn["quantity"]
        new_total_cost = existing["total_cost"] + txn["amount"] + txn["fee"]
        new_avg = new_total_cost / new_qty if new_qty > 0 else 0
        conn.execute(
            """UPDATE holdings SET quantity = ?, avg_cost = ?, total_cost = ?,
               updated_at = datetime('now') WHERE stock_code = ?""",
            (new_qty, new_avg, new_total_cost, txn["stock_code"]),
        )
    else:
        conn.execute(
            """INSERT INTO holdings (stock_code, stock_name, market, currency, quantity, avg_cost, total_cost)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (txn["stock_code"], txn["stock_name"], txn["market"], txn["currency"],
             txn["quantity"], txn["price"], txn["amount"] + txn["fee"]),
        )


def _update_holding_on_sell(conn, txn: dict):
    existing = conn.execute(
        "SELECT * FROM holdings WHERE stock_code = ?", (txn["stock_code"],)
    ).fetchone()
    if not existing:
        raise HTTPException(status_code=400, detail="No holding to sell")
    new_qty = existing["quantity"] - txn["quantity"]
    if new_qty < 0:
        raise HTTPException(status_code=400, detail="Sell quantity exceeds holding")
    if new_qty == 0:
        conn.execute("DELETE FROM holdings WHERE stock_code = ?", (txn["stock_code"],))
    else:
        new_total_cost = existing["total_cost"] - txn["amount"] + txn["fee"]
        new_avg = new_total_cost / new_qty if new_qty > 0 else 0
        conn.execute(
            """UPDATE holdings SET quantity = ?, avg_cost = ?, total_cost = ?,
               updated_at = datetime('now') WHERE stock_code = ?""",
            (new_qty, new_avg, new_total_cost, txn["stock_code"]),
        )


def _reverse_holding(conn, txn: dict):
    existing = conn.execute(
        "SELECT * FROM holdings WHERE stock_code = ?", (txn["stock_code"],)
    ).fetchone()
    if txn["direction"] == "BUY":
        new_qty = existing["quantity"] - txn["quantity"] if existing else 0
        if new_qty <= 0:
            conn.execute("DELETE FROM holdings WHERE stock_code = ?", (txn["stock_code"],))
        else:
            new_total = existing["total_cost"] - txn["amount"] - txn["fee"]
            new_avg = new_total / new_qty
            conn.execute(
                "UPDATE holdings SET quantity=?, avg_cost=?, total_cost=?, updated_at=datetime('now') WHERE stock_code=?",
                (new_qty, new_avg, new_total, txn["stock_code"]),
            )
    else:
        if existing:
            new_qty = existing["quantity"] + txn["quantity"]
            new_total = existing["total_cost"] + txn["amount"] - txn["fee"]
            new_avg = new_total / new_qty
            conn.execute(
                "UPDATE holdings SET quantity=?, avg_cost=?, total_cost=?, updated_at=datetime('now') WHERE stock_code=?",
                (new_qty, new_avg, new_total, txn["stock_code"]),
            )
        else:
            conn.execute(
                """INSERT INTO holdings (stock_code, stock_name, market, currency, quantity, avg_cost, total_cost)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (txn["stock_code"], txn["stock_name"], txn["market"], txn["currency"],
                 txn["quantity"], txn["price"], txn["amount"] - txn["fee"]),
            )


@router.post("/", response_model=TransactionResponse)
def create_transaction(body: TransactionCreate):
    conn = get_connection()
    cursor = conn.execute(
        """INSERT INTO transactions (trade_date, stock_code, stock_name, market, currency,
           direction, quantity, price, amount, fee, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (body.trade_date.isoformat(), body.stock_code, body.stock_name, body.market,
         body.currency, body.direction, body.quantity, body.price, body.amount,
         body.fee, body.notes),
    )
    txn = dict(conn.execute(
        "SELECT * FROM transactions WHERE id = ?", (cursor.lastrowid,)
    ).fetchone())

    if body.direction == "BUY":
        _update_holding_on_buy(conn, txn)
    else:
        _update_holding_on_sell(conn, txn)

    conn.commit()
    conn.close()
    return txn


@router.get("/", response_model=PaginatedResponse)
def list_transactions(
    page: int = 1, size: int = 20, market: str = None, keyword: str = None
):
    conn = get_connection()
    conditions = []
    params = []
    if market:
        conditions.append("market = ?")
        params.append(market)
    if keyword:
        conditions.append("(stock_code LIKE ? OR stock_name LIKE ?)")
        params.extend([f"%{keyword}%", f"%{keyword}%"])

    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    total = conn.execute(f"SELECT COUNT(*) FROM transactions {where}", params).fetchone()[0]
    rows = conn.execute(
        f"SELECT * FROM transactions {where} ORDER BY trade_date DESC, id DESC LIMIT ? OFFSET ?",
        params + [size, (page - 1) * size],
    ).fetchall()
    conn.close()
    return PaginatedResponse(
        items=[dict(r) for r in rows], total=total, page=page, size=size
    )


@router.put("/{txn_id}", response_model=TransactionResponse)
def update_transaction(txn_id: int, body: TransactionUpdate):
    conn = get_connection()
    old = conn.execute("SELECT * FROM transactions WHERE id = ?", (txn_id,)).fetchone()
    if not old:
        conn.close()
        raise HTTPException(status_code=404, detail="Transaction not found")

    _reverse_holding(conn, dict(old))

    fields = {k: v for k, v in body.model_dump(exclude_unset=True).items()}
    if "trade_date" in fields:
        fields["trade_date"] = fields["trade_date"].isoformat()

    set_clause = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [txn_id]
    conn.execute(f"UPDATE transactions SET {set_clause} WHERE id = ?", values)

    updated = dict(conn.execute(
        "SELECT * FROM transactions WHERE id = ?", (txn_id,)
    ).fetchone())

    if updated["direction"] == "BUY":
        _update_holding_on_buy(conn, updated)
    else:
        _update_holding_on_sell(conn, updated)

    conn.commit()
    conn.close()
    return updated


@router.delete("/{txn_id}")
def delete_transaction(txn_id: int):
    conn = get_connection()
    txn = conn.execute("SELECT * FROM transactions WHERE id = ?", (txn_id,)).fetchone()
    if not txn:
        conn.close()
        raise HTTPException(status_code=404, detail="Transaction not found")
    _reverse_holding(conn, dict(txn))
    conn.execute("DELETE FROM transactions WHERE id = ?", (txn_id,))
    conn.commit()
    conn.close()
    return {"message": "deleted"}
