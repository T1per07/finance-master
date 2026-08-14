"""
A股全市场行情 API
支持沪深主板、创业板、科创板、北交所全量股票查询/筛选/排序
"""
import logging
import asyncio
import json
import os
import time
import requests
from fastapi import APIRouter, Query, HTTPException
from typing import Optional
from app.services.scrapers.a_share import AShareScraper

logger = logging.getLogger(__name__)
router = APIRouter()

# 全市场股票数据缓存
_stock_cache = {"data": None, "ts": 0}
_cache_lock = asyncio.Lock()
_load_task = None
CACHE_TTL = 300  # 内存缓存5分钟
DISK_CACHE_TTL = 3600  # 磁盘缓存1小时（akshare全量拉取要20秒+，避免频繁全量刷新）
# 磁盘缓存放到项目根 data/ 目录（与数据库同级）
from app.config import BASE_DIR
DISK_CACHE_FILE = str(BASE_DIR / "data" / "market_cache.json")


def _load_disk_cache():
    """从磁盘加载缓存（快速启动，避免每次冷启动都等20秒）"""
    try:
        if not os.path.isfile(DISK_CACHE_FILE):
            return None
        with open(DISK_CACHE_FILE, "r", encoding="utf-8") as f:
            payload = json.load(f)
        ts = payload.get("ts", 0)
        if time.time() - ts > DISK_CACHE_TTL:
            return None
        data = payload.get("data")
        if isinstance(data, list) and data:
            return data
    except Exception as e:
        logger.warning(f"加载磁盘缓存失败: {e}")
    return None


def _save_disk_cache(data):
    """保存缓存到磁盘"""
    try:
        os.makedirs(os.path.dirname(DISK_CACHE_FILE), exist_ok=True)
        with open(DISK_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump({"ts": time.time(), "data": data}, f, ensure_ascii=False)
    except Exception as e:
        logger.warning(f"保存磁盘缓存失败: {e}")


async def _get_cached_stocks(allow_stale: bool = True):
    """
    获取缓存的股票列表，过期则刷新。用锁+任务复用防并发加载。

    allow_stale=True（默认）: 数据过期时立即返回旧数据，后台异步刷新——
    用户永远不用等 akshare 的 20 秒+全量拉取，下次请求就是新数据。
    """
    global _load_task
    now = time.time()
    # 内存缓存命中
    if _stock_cache["data"] is not None and (now - _stock_cache["ts"]) < CACHE_TTL:
        return _stock_cache["data"]
    # 磁盘缓存命中（重启后也能秒开）
    if _stock_cache["data"] is None:
        disk = _load_disk_cache()
        if disk:
            _stock_cache["data"] = disk
            _stock_cache["ts"] = now
            logger.info(f"从磁盘缓存加载股票列表: {len(disk)} 只")

    # 如果已有加载任务在进行中，等待它完成
    if _load_task is not None and not _load_task.done():
        if allow_stale and _stock_cache["data"] is not None:
            # 有旧数据可先返回，不阻塞用户
            return _stock_cache["data"]
        try:
            await asyncio.wait_for(asyncio.shield(_load_task), timeout=60)
            return _stock_cache["data"] or []
        except asyncio.TimeoutError:
            return _stock_cache["data"] or []

    async def _load():
        scraper = AShareScraper()
        stocks = await scraper.get_stock_list()
        if isinstance(stocks, list):
            _stock_cache["data"] = stocks
            _stock_cache["ts"] = time.time()
            _save_disk_cache(stocks)
            logger.info(f"股票列表缓存已刷新: {len(stocks)} 只")
        return stocks

    # 数据已过期：先返回旧数据，后台刷新（不阻塞用户）
    if allow_stale and _stock_cache["data"] is not None:
        async def _background_refresh():
            async with _cache_lock:
                _load_task = asyncio.ensure_future(_load())
                try:
                    await asyncio.wait_for(asyncio.shield(_load_task), timeout=90)
                except asyncio.TimeoutError:
                    logger.warning("后台刷新股票列表超时")
                finally:
                    _load_task = None
        asyncio.create_task(_background_refresh())
        return _stock_cache["data"]

    # 完全没有缓存（冷启动首次请求）：必须等加载完成
    async with _cache_lock:
        if _stock_cache["data"] is not None and (time.time() - _stock_cache["ts"]) < CACHE_TTL:
            return _stock_cache["data"]
        _load_task = asyncio.ensure_future(_load())
        try:
            result = await asyncio.wait_for(asyncio.shield(_load_task), timeout=90)
            return result
        except asyncio.TimeoutError:
            logger.warning("股票列表加载超时")
            return _stock_cache["data"] or []
        finally:
            _load_task = None

# 板块分类
BOARDS = {
    "sh_main": {"name": "沪市主板", "prefix": "60"},
    "sz_main": {"name": "深市主板", "prefix": "000"},
    "sz_sme": {"name": "中小板", "prefix": "002"},
    "chi_next": {"name": "创业板", "prefix": "300"},
    "star": {"name": "科创板", "prefix": "688"},
    "bse": {"name": "北交所", "prefix": "92"},
}

# 新浪指数代码映射
INDEX_SINA_MAP = {
    "000001": "s_sh000001",
    "399001": "s_sz399001",
    "399006": "s_sz399006",
    "000688": "s_sh000688",
    "899050": "s_bj899050",
    "000300": "s_sh000300",
    "000905": "s_sh000905",
    "000852": "s_sh000852",
}

INDICES = [
    {"code": "000001", "name": "上证综指"},
    {"code": "399001", "name": "深证成指"},
    {"code": "399006", "name": "创业板指"},
    {"code": "000688", "name": "科创50"},
    {"code": "899050", "name": "北证50"},
    {"code": "000300", "name": "沪深300"},
    {"code": "000905", "name": "中证500"},
    {"code": "000852", "name": "中证1000"},
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://finance.sina.com.cn/",
}


def _parse_sina_index(text: str) -> dict:
    """解析新浪指数数据（指数格式: 名称,最新价,涨跌额,涨跌幅,成交量,成交额）"""
    try:
        data = text.split('="')[1].strip('";\n')
        parts = data.split(",")
        price = float(parts[1]) if len(parts) > 1 else 0
        chg_val = float(parts[2]) if len(parts) > 2 else 0
        chg_pct = float(parts[3]) if len(parts) > 3 else 0
        volume = float(parts[4]) if len(parts) > 4 else 0
        return {
            "name": parts[0],
            "price": price,
            "change": chg_pct,
            "prev_close": price - chg_val,
            "open": 0,
            "high": 0,
            "low": 0,
            "volume": volume,
        }
    except Exception:
        return None


@router.get("/indices")
async def get_indices():
    """获取主要指数实时数据（新浪财经）"""
    result = []
    sina_codes = [INDEX_SINA_MAP.get(idx["code"], "") for idx in INDICES]
    sina_codes = [c for c in sina_codes if c]
    code_to_name = {INDEX_SINA_MAP[idx["code"]]: idx for idx in INDICES}

    if sina_codes:
        try:
            url = f"http://hq.sinajs.cn/list={','.join(sina_codes)}"
            resp = await asyncio.to_thread(requests.get, url, headers=HEADERS, timeout=10)
            if resp.status_code == 200:
                for line in resp.text.strip().split("\n"):
                    if "=" not in line:
                        continue
                    sina_code = line.split("=")[0].replace("var hq_str_", "")
                    idx_info = code_to_name.get(sina_code)
                    if not idx_info:
                        continue
                    parsed = _parse_sina_index(line)
                    if parsed:
                        result.append({
                            "code": idx_info["code"],
                            "name": idx_info["name"],
                            "price": parsed["price"],
                            "change": parsed["change"],
                            "volume": parsed["volume"],
                            "high": parsed["high"],
                            "low": parsed["low"],
                            "open": parsed["open"],
                            "prev_close": parsed["prev_close"],
                        })
        except Exception as e:
            logger.warning(f"获取指数失败: {e}")

    return {"count": len(result), "data": result, "updated": True}


@router.get("/boards")
async def get_boards():
    """获取板块分类"""
    return {"boards": [{"key": k, **v} for k, v in BOARDS.items()]}


@router.get("/stocks")
async def get_market_stocks(
    board: Optional[str] = Query(None, description="板块筛选: sh_main/sz_main/chi_next/star/bse"),
    keyword: Optional[str] = Query(None, description="代码或名称搜索"),
    sort_by: str = Query("change", description="排序字段: price/change/volume/name"),
    sort_order: str = Query("desc", description="排序方向: asc/desc"),
    page: int = Query(1, ge=1, le=50, description="页码"),
    page_size: int = Query(50, ge=1, le=200, description="每页数量"),
):
    """
    A股全市场股票列表，支持多维度筛选排序
    数据来源: akshare stock_zh_a_spot_em (全A股实时行情)
    """
    try:
        all_stocks = await _get_cached_stocks()
        if isinstance(all_stocks, dict) and "error" in all_stocks:
            raise HTTPException(status_code=500, detail=all_stocks["error"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取行情失败: {str(e)}")

    if not all_stocks:
        return {"total": 0, "page": page, "page_size": page_size, "data": [], "boards": {}}

    # 板块筛选
    if board and board in BOARDS:
        prefix = BOARDS[board]["prefix"]
        all_stocks = [s for s in all_stocks if str(s.get("code", "")).startswith(prefix)]

    # 关键词搜索
    if keyword:
        kw = keyword.lower()
        all_stocks = [
            s for s in all_stocks
            if kw in str(s.get("code", "")).lower() or kw in str(s.get("name", "")).lower()
        ]

    # 排序
    reverse = sort_order == "desc"
    if sort_by == "price":
        all_stocks.sort(key=lambda x: float(x.get("price", 0) or 0), reverse=reverse)
    elif sort_by == "change":
        all_stocks.sort(key=lambda x: float(x.get("change", 0) or 0), reverse=reverse)
    elif sort_by == "volume":
        all_stocks.sort(key=lambda x: float(x.get("volume", 0) or 0), reverse=reverse)
    elif sort_by == "name":
        all_stocks.sort(key=lambda x: x.get("name", ""), reverse=reverse)

    # 板块统计
    board_counts = {}
    for b_key, b_info in BOARDS.items():
        pfx = b_info["prefix"]
        count = sum(1 for s in all_stocks if str(s.get("code", "")).startswith(pfx))
        if count > 0:
            board_counts[b_key] = {"name": b_info["name"], "count": count}

    # 分页
    total = len(all_stocks)
    start = (page - 1) * page_size
    end = start + page_size
    page_data = all_stocks[start:end]

    # 统计
    changes = [float(s.get("change", 0) or 0) for s in all_stocks]
    up_count = sum(1 for c in changes if c > 0)
    down_count = sum(1 for c in changes if c < 0)
    flat_count = sum(1 for c in changes if c == 0)

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "up_count": up_count,
        "down_count": down_count,
        "flat_count": flat_count,
        "boards": board_counts,
        "data": page_data,
    }


@router.get("/stocks/top")
async def get_top_stocks(
    sort_by: str = Query("change", description="涨幅change/成交额amount/换手/最新价price"),
    limit: int = Query(20, ge=5, le=100),
):
    """获取涨幅榜/成交额榜等Top榜单"""
    try:
        all_stocks = await _get_cached_stocks()
        if isinstance(all_stocks, dict) and "error" in all_stocks:
            raise HTTPException(status_code=500, detail=all_stocks["error"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取行情失败: {str(e)}")

    if sort_by in ("change", "price", "volume", "amount"):
        all_stocks.sort(key=lambda x: float(x.get(sort_by, 0) or 0), reverse=True)

    return {"sort_by": sort_by, "data": all_stocks[:limit]}
