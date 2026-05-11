"""
持仓管理 API
支持CRUD操作，实时计算浮动盈亏
"""
import logging
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.database import get_db, async_session
from app.models.holding import Holding
from app.services.scrapers.a_share import AShareScraper
from app.services.scrapers.us_stock import USStockScraper
from app.services.scrapers.hk_stock import HKStockScraper

logger = logging.getLogger(__name__)
router = APIRouter()


class HoldingCreate(BaseModel):
    code: str
    market: str = "A"
    name: str = ""
    quantity: int = 0
    avg_cost: float = 0.0


class HoldingUpdate(BaseModel):
    quantity: Optional[int] = None
    avg_cost: Optional[float] = None
    name: Optional[str] = None


async def _get_live_price(market: str, code: str) -> dict:
    """获取单只股票实时价格"""
    scrapers = {
        "A": AShareScraper(),
        "US": USStockScraper(),
        "HK": HKStockScraper()
    }
    scraper = scrapers.get(market)
    if not scraper:
        return {}
    try:
        return await scraper.get_stock_price(code)
    except Exception:
        return {}


@router.get("")
async def list_holdings():
    """获取全部持仓，附加实时行情和盈亏计算"""
    async with async_session() as session:
        result = await session.execute(select(Holding).order_by(Holding.updated_at.desc()))
        holdings = result.scalars().all()

    items = []
    total_cost = 0.0
    total_market_value = 0.0

    for h in holdings:
        live = await _get_live_price(h.market, h.code)
        price = live.get("price", 0) if "error" not in live else 0
        change = live.get("change", 0) if "error" not in live else 0
        name = live.get("name", h.name) if "error" not in live else h.name
        market_value = price * h.quantity
        cost = h.avg_cost * h.quantity
        pnl = market_value - cost
        pnl_pct = (pnl / cost * 100) if cost > 0 else 0

        items.append({
            "id": h.id,
            "code": h.code,
            "market": h.market,
            "name": name or h.name,
            "quantity": h.quantity,
            "avg_cost": round(h.avg_cost, 3),
            "price": round(price, 3),
            "change": round(change, 2),
            "market_value": round(market_value, 2),
            "cost_basis": round(cost, 2),
            "pnl": round(pnl, 2),
            "pnl_pct": round(pnl_pct, 2),
            "created_at": h.created_at.isoformat() if h.created_at else "",
            "updated_at": h.updated_at.isoformat() if h.updated_at else "",
        })
        total_cost += cost
        total_market_value += market_value

    total_pnl = total_market_value - total_cost
    total_pnl_pct = (total_pnl / total_cost * 100) if total_cost > 0 else 0

    return {
        "items": items,
        "count": len(items),
        "summary": {
            "total_cost": round(total_cost, 2),
            "total_market_value": round(total_market_value, 2),
            "total_pnl": round(total_pnl, 2),
            "total_pnl_pct": round(total_pnl_pct, 2),
        }
    }


@router.post("")
async def add_holding(req: HoldingCreate):
    """添加持仓"""
    async with async_session() as session:
        async with session.begin():
            h = Holding(
                code=req.code,
                market=req.market,
                name=req.name,
                quantity=req.quantity,
                avg_cost=req.avg_cost,
            )
            session.add(h)
        await session.commit()
        await session.refresh(h)
        return {"id": h.id, "code": h.code, "name": h.name, "message": "添加成功"}


@router.put("/{holding_id}")
async def update_holding(holding_id: int, req: HoldingUpdate):
    """更新持仓"""
    async with async_session() as session:
        async with session.begin():
            result = await session.execute(select(Holding).where(Holding.id == holding_id))
            h = result.scalar_one_or_none()
            if not h:
                raise HTTPException(status_code=404, detail="持仓记录不存在")
            if req.quantity is not None:
                h.quantity = req.quantity
            if req.avg_cost is not None:
                h.avg_cost = req.avg_cost
            if req.name is not None:
                h.name = req.name
            await session.commit()
            return {"id": h.id, "message": "更新成功"}


@router.delete("/{holding_id}")
async def delete_holding(holding_id: int):
    """删除持仓"""
    async with async_session() as session:
        async with session.begin():
            result = await session.execute(delete(Holding).where(Holding.id == holding_id))
            if result.rowcount == 0:
                raise HTTPException(status_code=404, detail="持仓记录不存在")
            await session.commit()
            return {"message": "删除成功"}
