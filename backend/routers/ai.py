from fastapi import APIRouter, HTTPException
from database import get_connection
from models import AISuggestRequest, AISuggestResponse, PaginatedResponse
from context_builder import build_context
from adapters.gpt import GPTAdapter
from adapters.claude import ClaudeAdapter
from adapters.deepseek import DeepSeekAdapter
from adapters.kimi import KimiAdapter

router = APIRouter(prefix="/api/ai", tags=["ai"])

ADAPTERS = {
    "gpt": GPTAdapter(),
    "claude": ClaudeAdapter(),
    "deepseek": DeepSeekAdapter(),
    "kimi": KimiAdapter(),
}


def _get_api_config(model: str) -> tuple[str, str | None]:
    conn = get_connection()
    key_row = conn.execute(
        "SELECT value FROM settings WHERE key = ?", (f"api_key_{model}",)
    ).fetchone()
    base_row = conn.execute(
        "SELECT value FROM settings WHERE key = ?", (f"api_base_{model}",)
    ).fetchone()
    conn.close()

    if not key_row:
        raise HTTPException(status_code=400, detail=f"请先在设置中配置 {model} 的 API Key")

    return key_row["value"], base_row["value"] if base_row else None


@router.post("/suggest", response_model=AISuggestResponse)
def suggest(body: AISuggestRequest):
    adapter = ADAPTERS.get(body.model)
    if not adapter:
        raise HTTPException(status_code=400, detail=f"不支持的模型: {body.model}")

    api_key, api_base = _get_api_config(body.model)

    system_prompt, user_prompt = build_context(
        body.prompt, stock_code=body.stock_code, refresh=body.refresh
    )

    try:
        result = adapter.chat(system_prompt, user_prompt, api_key, api_base)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI 调用失败: {str(e)}")

    conn = get_connection()
    ref_type = "transaction" if body.stock_code else "portfolio"
    conn.execute(
        """INSERT INTO ai_suggestions (ref_type, ref_id, model, prompt, suggestion)
           VALUES (?, ?, ?, ?, ?)""",
        (ref_type, None, body.model, body.prompt, result),
    )
    conn.commit()
    conn.close()

    return AISuggestResponse(
        model=body.model,
        suggestion=result,
        context_summary=f"模型: {body.model}, 上下文包含持仓数据+技术指标+新闻",
    )


@router.get("/history", response_model=PaginatedResponse)
def history(page: int = 1, size: int = 20):
    conn = get_connection()
    total = conn.execute("SELECT COUNT(*) FROM ai_suggestions").fetchone()[0]
    rows = conn.execute(
        "SELECT * FROM ai_suggestions ORDER BY created_at DESC LIMIT ? OFFSET ?",
        (size, (page - 1) * size),
    ).fetchall()
    conn.close()
    return PaginatedResponse(
        items=[dict(r) for r in rows], total=total, page=page, size=size
    )
