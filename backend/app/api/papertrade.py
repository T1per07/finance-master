"""
模拟交易系统 API
虚拟账户+买卖交易+持仓跟踪+交易记录+绩效统计
"""
import logging
from datetime import datetime
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.services.scrapers.a_share import AShareScraper
from app.services.scrapers.us_stock import USStockScraper
from app.services.scrapers.hk_stock import HKStockScraper

logger = logging.getLogger(__name__)
router = APIRouter()

scrapers = {"A": AShareScraper(), "US": USStockScraper(), "HK": HKStockScraper()}

# 内存存储（实际项目应持久化到DB）
_accounts = {}
_next_account_id = 1
_next_trade_id = 1


class CreateAccountRequest(BaseModel):
    name: str = "默认账户"
    initial_capital: float = Field(default=100000, gt=0, description="初始资金必须大于0")
    commission_rate: float = Field(default=0.00025, ge=0, le=0.1)
    slippage: float = Field(default=0.001, ge=0, le=0.1)


class OrderRequest(BaseModel):
    code: str
    market: str = "A"
    action: str  # buy / sell
    quantity: int = Field(default=100, gt=0, description="数量必须为正整数")


@router.post("/accounts")
async def create_account(req: CreateAccountRequest):
    """创建模拟账户"""
    global _next_account_id
    acc_id = _next_account_id
    _next_account_id += 1
    _accounts[acc_id] = {
        "id": acc_id,
        "name": req.name,
        "initial_capital": req.initial_capital,
        "cash": req.initial_capital,
        "commission_rate": req.commission_rate,
        "slippage": req.slippage,
        "holdings": {},  # {code: {qty, avg_cost, name, market}}
        "trades": [],
        "daily_values": [{"date": datetime.now().strftime("%Y-%m-%d"), "value": req.initial_capital}],
        "created_at": datetime.now().isoformat(),
    }
    return {"account_id": acc_id, "message": "模拟账户创建成功"}


@router.get("/accounts")
async def list_accounts():
    """获取所有模拟账户"""
    return {"accounts": [{"id": a["id"], "name": a["name"], "cash": round(a["cash"], 2),
                          "initial": a["initial_capital"]} for a in _accounts.values()]}


@router.delete("/accounts/{account_id}")
async def delete_account(account_id: int):
    """删除模拟账户"""
    if account_id not in _accounts:
        raise HTTPException(status_code=404, detail="账户不存在")
    del _accounts[account_id]
    return {"message": "账户已删除"}


@router.get("/accounts/{account_id}")
async def get_account(account_id: int):
    """获取账户详情（含实时盈亏）"""
    acc = _accounts.get(account_id)
    if not acc:
        raise HTTPException(status_code=404, detail="账户不存在")

    total_market_value = 0
    total_cost = 0
    holdings_detail = []
    for code, h in acc["holdings"].items():
        try:
            scraper = scrapers.get(h.get("market", "A"), scrapers["A"])
            price_data = await scraper.get_stock_price(code)
            curr_price = price_data.get("price", 0)
            market_val = h["qty"] * curr_price
            pnl = market_val - h["qty"] * h["avg_cost"]
            pnl_pct = (pnl / (h["qty"] * h["avg_cost"]) * 100) if h["avg_cost"] > 0 else 0
            holdings_detail.append({
                "code": code, "name": h["name"], "market": h["market"],
                "qty": h["qty"], "avg_cost": round(h["avg_cost"], 3),
                "current_price": round(curr_price, 2),
                "market_value": round(market_val, 2),
                "cost_basis": round(h["qty"] * h["avg_cost"], 2),
                "pnl": round(pnl, 2), "pnl_pct": round(pnl_pct, 2),
            })
            total_market_value += market_val
            total_cost += h["qty"] * h["avg_cost"]
        except Exception as e:
            holdings_detail.append({**h, "error": str(e)})

    total_value = acc["cash"] + total_market_value
    total_pnl = total_value - acc["initial_capital"]
    total_pnl_pct = (total_pnl / acc["initial_capital"] * 100) if acc["initial_capital"] else 0

    return {
        **{k: v for k, v in acc.items() if k not in ("holdings", "trades", "daily_values")},
        "holdings": holdings_detail,
        "total_market_value": round(total_market_value, 2),
        "total_value": round(total_value, 2),
        "total_pnl": round(total_pnl, 2),
        "total_pnl_pct": round(total_pnl_pct, 2),
        "recent_trades": acc["trades"][-20:],
    }


@router.post("/accounts/{account_id}/orders")
async def place_order(account_id: int, req: OrderRequest):
    """下单（买入/卖出）"""
    acc = _accounts.get(account_id)
    if not acc:
        raise HTTPException(status_code=404, detail="账户不存在")

    scraper = scrapers.get(req.market, scrapers["A"])
    try:
        price_data = await scraper.get_stock_price(req.code)
    except Exception as e:
        logger.error(f"获取行情失败 {req.code}: {e}")
        raise HTTPException(status_code=503, detail=f"行情服务暂时不可用: {str(e)}")
    if isinstance(price_data, dict) and "error" in price_data:
        raise HTTPException(status_code=400, detail=f"无法获取行情: {price_data['error']}")
    curr_price = price_data.get("price", 0)
    stock_name = price_data.get("name", req.code)
    if curr_price <= 0:
        raise HTTPException(status_code=400, detail="无法获取有效价格")

    global _next_trade_id
    trade_id = _next_trade_id
    _next_trade_id += 1

    comm_rate = acc["commission_rate"]
    slippage = acc["slippage"]

    if req.action == "buy":
        exec_price = curr_price * (1 + slippage)
        cost = req.quantity * exec_price
        commission = cost * comm_rate
        total = cost + commission
        if total > acc["cash"]:
            raise HTTPException(status_code=400, detail=f"资金不足: 需要 {total:.2f}, 可用 {acc['cash']:.2f}")

        acc["cash"] -= total
        old_holding = acc["holdings"].get(req.code, {"qty": 0, "avg_cost": 0, "name": stock_name, "market": req.market})
        old_qty = old_holding["qty"]
        old_cost = old_holding["avg_cost"] * old_qty
        new_qty = old_qty + req.quantity
        new_avg_cost = (old_cost + cost) / new_qty if new_qty > 0 else 0
        acc["holdings"][req.code] = {"qty": new_qty, "avg_cost": new_avg_cost, "name": stock_name, "market": req.market}

        trade = {"id": trade_id, "date": datetime.now().isoformat(), "action": "buy", "code": req.code,
                 "name": stock_name, "price": round(exec_price, 3), "qty": req.quantity, "amount": round(cost, 2),
                 "commission": round(commission, 2), "pnl": 0}

    elif req.action == "sell":
        holding = acc["holdings"].get(req.code)
        if not holding or holding["qty"] < req.quantity:
            raise HTTPException(status_code=400, detail="持仓不足")

        exec_price = curr_price * (1 - slippage)
        revenue = req.quantity * exec_price
        commission = revenue * comm_rate
        pnl = revenue - commission - req.quantity * holding["avg_cost"]

        acc["cash"] += revenue - commission
        holding["qty"] -= req.quantity
        if holding["qty"] <= 0:
            del acc["holdings"][req.code]
        else:
            acc["holdings"][req.code] = holding

        trade = {"id": trade_id, "date": datetime.now().isoformat(), "action": "sell", "code": req.code,
                 "name": stock_name, "price": round(exec_price, 3), "qty": req.quantity, "amount": round(revenue, 2),
                 "commission": round(commission, 2), "pnl": round(pnl, 2)}
    else:
        raise HTTPException(status_code=400, detail="无效操作: 仅支持 buy/sell")

    acc["trades"].append(trade)
    return {"trade": trade, "cash_remaining": round(acc["cash"], 2)}


@router.get("/accounts/{account_id}/trades")
async def get_trades(account_id: int):
    """获取账户交易记录"""
    acc = _accounts.get(account_id)
    if not acc:
        raise HTTPException(status_code=404, detail="账户不存在")
    return {"trades": acc["trades"], "total": len(acc["trades"])}


@router.get("/accounts/{account_id}/stats")
async def get_account_stats(account_id: int):
    """获取账户绩效统计"""
    acc = _accounts.get(account_id)
    if not acc:
        raise HTTPException(status_code=404, detail="账户不存在")

    trades = acc["trades"]
    sell_trades = [t for t in trades if t["action"] == "sell"]
    winning = [t for t in sell_trades if t["pnl"] > 0]
    total_pnl = sum(t["pnl"] for t in sell_trades)
    win_rate = len(winning) / len(sell_trades) * 100 if sell_trades else 0
    total_commission = sum(t["commission"] for t in trades)

    # 更新当日市值
    total_value = acc["cash"]
    for code, h in acc.get("holdings", {}).items():
        try:
            scraper = scrapers.get(h.get("market", "A"), scrapers["A"])
            price_data = await scraper.get_stock_price(code)
            total_value += h["qty"] * price_data.get("price", 0)
        except Exception:
            pass

    return {
        "total_pnl": round(total_pnl, 2),
        "total_commission": round(total_commission, 2),
        "total_trades": len(sell_trades),
        "winning_trades": len(winning),
        "losing_trades": len(sell_trades) - len(winning),
        "win_rate": round(win_rate, 1),
        "current_value": round(total_value, 2),
        "total_return_pct": round((total_value / acc["initial_capital"] - 1) * 100, 2) if acc["initial_capital"] > 0 else 0,
    }


@router.get("/leaderboard")
async def get_leaderboard():
    """模拟交易排行榜"""
    entries = []
    for acc_id, acc in _accounts.items():
        try:
            trades = acc.get("trades", [])
            sell_trades = [t for t in trades if t["action"] == "sell"]
            winning = [t for t in sell_trades if (t.get("pnl") or 0) > 0]
            total_pnl = sum(t.get("pnl", 0) for t in sell_trades)
            win_rate = len(winning) / len(sell_trades) * 100 if sell_trades else 0
            total_value = acc["cash"]
            for code, h in acc.get("holdings", {}).items():
                try:
                    s = scrapers.get(h.get("market", "A"), scrapers["A"])
                    pd = await s.get_stock_price(code)
                    total_value += h["qty"] * pd.get("price", 0)
                except Exception:
                    pass
            total_return = (total_value / acc["initial_capital"] - 1) * 100 if acc["initial_capital"] > 0 else 0
            entries.append({
                "id": acc_id,
                "name": acc["name"],
                "initial_capital": acc["initial_capital"],
                "current_value": round(total_value, 2),
                "total_return_pct": round(total_return, 2),
                "total_pnl": round(total_pnl, 2),
                "trades": len(sell_trades),
                "win_rate": round(win_rate, 1),
                "created_at": acc.get("created_at", ""),
            })
        except Exception:
            entries.append({
                "id": acc_id,
                "name": acc.get("name", "?"),
                "initial_capital": acc.get("initial_capital", 0),
                "current_value": acc.get("cash", 0),
                "total_return_pct": 0,
                "total_pnl": 0,
                "trades": 0,
                "win_rate": 0,
            })

    entries.sort(key=lambda x: x["total_return_pct"], reverse=True)
    for i, e in enumerate(entries):
        e["rank"] = i + 1

    return {
        "leaderboard": entries,
        "total_accounts": len(entries),
        "avg_return": round(sum(e["total_return_pct"] for e in entries) / max(len(entries), 1), 2),
        "time": datetime.now().isoformat(),
    }
