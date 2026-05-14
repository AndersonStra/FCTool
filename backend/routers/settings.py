from fastapi import APIRouter, HTTPException
from database import get_connection
from models import SettingUpdate

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("/")
def get_settings():
    conn = get_connection()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    conn.close()
    return {row["key"]: row["value"] for row in rows}


@router.get("/{key}")
def get_setting(key: str):
    conn = get_connection()
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail=f"Setting '{key}' not found")
    return {"key": key, "value": row["value"]}


@router.put("/{key}")
def update_setting(key: str, body: SettingUpdate):
    conn = get_connection()
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = ?",
        (key, body.value, body.value),
    )
    conn.commit()
    conn.close()
    return {"key": key, "value": body.value}
