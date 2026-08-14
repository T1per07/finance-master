"""
AI分析 API 路由 — 支持联网搜索增强分析
"""
import json
import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from sse_starlette.sse import EventSourceResponse

from app.services.ai import ai_service
from app.services.information import info_service

logger = logging.getLogger(__name__)
router = APIRouter()


class ChatRequest(BaseModel):
    message: str
    history: list[dict] = []
    context: str = ""


class AnalyzeRequest(BaseModel):
    stock_name: str
    stock_code: str
    market: str = "A"
    financial_data: dict = {}
    analysis_results: Optional[dict] = None


class ReportRequest(BaseModel):
    portfolio: list[dict]
    period: str = "weekly"


class ConfigRequest(BaseModel):
    api_key: str


@router.get("/status")
async def ai_status():
    """获取AI服务状态"""
    import os
    return {
        "available": ai_service.available,
        "model": ai_service.model if hasattr(ai_service, "model") else "deepseek-chat",
        "provider": "DeepSeek",
        "key_source": "environment" if os.getenv("DEEPSEEK_API_KEY") else ("runtime" if ai_service.available else "none"),
    }


@router.post("/config")
async def configure_ai(req: ConfigRequest):
    """配置AI服务API密钥"""
    try:
        ai_service.configure(req.api_key)
        return {"status": "ok", "message": "AI服务配置成功"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"配置失败: {str(e)}")


@router.post("/chat")
async def ai_chat(req: ChatRequest):
    """AI对话接口"""
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="消息不能为空")

    messages = req.history.copy() if req.history else []
    messages.append({"role": "user", "content": req.message})

    result = await ai_service.chat(messages, context=req.context)
    return {"response": result, "model": "deepseek-chat"}


@router.post("/chat/stream")
async def ai_chat_stream(req: ChatRequest):
    """AI流式对话接口"""
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="消息不能为空")

    messages = req.history.copy() if req.history else []
    messages.append({"role": "user", "content": req.message})

    async def event_generator():
        try:
            stream = await ai_service.chat(messages, stream=True, context=req.context)
            async for chunk in stream:
                yield {"event": "message", "data": chunk}
        except Exception as e:
            yield {"event": "error", "data": str(e)}

    return EventSourceResponse(event_generator())


@router.post("/analyze")
async def ai_analyze(req: AnalyzeRequest):
    """AI股票综合分析"""
    if not req.stock_name or not req.stock_code:
        raise HTTPException(status_code=400, detail="股票信息不能为空")

    result_json = await ai_service.analyze_stock(
        stock_name=req.stock_name,
        stock_code=req.stock_code,
        market=req.market,
        financial_data=req.financial_data,
        analysis_results=req.analysis_results
    )
    return json.loads(result_json)


@router.post("/report")
async def ai_report(req: ReportRequest):
    """AI投资组合报告生成"""
    if not req.portfolio:
        raise HTTPException(status_code=400, detail="投资组合不能为空")

    result_json = await ai_service.generate_report(
        portfolio=req.portfolio,
        period=req.period
    )
    return json.loads(result_json)


class SearchInfoRequest(BaseModel):
    code: str
    name: str = ""
    market: str = "A"
    web_search: bool = True


@router.post("/search-info")
async def search_stock_info(req: SearchInfoRequest):
    """联网搜索：聚合个股新闻+全网信息+财经要闻"""
    if not req.code.strip():
        raise HTTPException(status_code=400, detail="股票代码不能为空")

    news = await info_service.search_stock_news(req.code, req.name, limit=15)
    web_results = await info_service.web_search(
        f"{req.name or ''} {req.code} 股票 最新消息 行情分析".strip(), limit=8
    ) if req.web_search else []
    macro_news = await info_service.search_financial_news(
        keyword=req.name[:2] if req.name else "", limit=10
    )

    return {
        "code": req.code,
        "name": req.name,
        "news": news,
        "web_results": web_results,
        "macro_news": macro_news,
        "total": len(news) + len(web_results) + len(macro_news),
    }


class AnalyzeWithNewsRequest(BaseModel):
    stock_name: str
    stock_code: str
    market: str = "A"
    financial_data: dict = {}
    analysis_results: Optional[dict] = None
    include_news: bool = True
    include_web: bool = True


@router.post("/analyze-with-news")
async def ai_analyze_with_news(req: AnalyzeWithNewsRequest):
    """AI联网增强分析：自动搜集新闻+全网信息注入分析"""
    if not req.stock_name or not req.stock_code:
        raise HTTPException(status_code=400, detail="股票信息不能为空")

    # 聚合上下文
    context_parts = []

    if req.include_news:
        news_ctx = await info_service.gather_stock_context(req.stock_code, req.stock_name)
        if news_ctx and "暂无" not in news_ctx:
            context_parts.append(news_ctx)

    # 财务数据摘要
    if req.financial_data and "error" not in req.financial_data:
        fd = req.financial_data
        fin_lines = ["【财务数据摘要】"]
        fin_lines.append(f"营收={fd.get('revenue',0)/1e8:.1f}亿 净利润={fd.get('net_income',0)/1e8:.1f}亿")
        fin_lines.append(f"EPS={fd.get('eps',0)} ROE={fd.get('roe',0)}% 毛利率={fd.get('gross_margin',0):.1f}%")
        fin_lines.append(f"资产负债率={fd.get('debt_ratio',0):.1f}% 流动比率={fd.get('current_ratio',0):.1f}")
        context_parts.append("\n".join(fin_lines))

    # 分析结果摘要
    if req.analysis_results:
        ar = req.analysis_results
        val = ar.get("valuation", {})
        z = ar.get("z_score", {})
        al_lines = ["【技术分析摘要】"]
        al_lines.append(f"PE={val.get('pe',0):.1f} PB={val.get('pb',0):.1f} 风险评分={val.get('risk_score',0):.0f}")
        if z.get("z_score"):
            al_lines.append(f"Z-Score={z['z_score']:.1f}({z.get('zone','?')})")
        alerts = ar.get("alerts", [])
        if alerts:
            al_lines.append(f"预警: {', '.join(a['message'] for a in alerts[:3])}")
        context_parts.append("\n".join(al_lines))

    full_context = "\n\n".join(context_parts) if context_parts else ""

    result_json = await ai_service.analyze_stock(
        stock_name=req.stock_name,
        stock_code=req.stock_code,
        market=req.market,
        financial_data=req.financial_data,
        analysis_results=req.analysis_results,
        extra_context=full_context,
    )
    return json.loads(result_json)
