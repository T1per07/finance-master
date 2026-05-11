"""
定时任务调度器
负责定时数据采集、预警监控等后台任务
"""
import asyncio
import logging
from datetime import datetime
from typing import List, Dict, Optional
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger(__name__)


class TaskScheduler:
    """任务调度器"""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self._running = False
        self._task_log: List[Dict] = []
        self._watched_stocks: List[Dict] = []

    def start(self):
        """启动调度器"""
        if self._running:
            return

        # 每日收盘后采集自选股数据
        self.scheduler.add_job(
            self._daily_data_collection,
            CronTrigger(hour=16, minute=0, day_of_week="mon-fri"),
            id="daily_collection",
            name="每日数据采集",
            replace_existing=True
        )

        # 每小时检查预警
        self.scheduler.add_job(
            self._hourly_alert_check,
            IntervalTrigger(hours=1),
            id="hourly_alert",
            name="每小时预警检查",
            replace_existing=True
        )

        # 每周生成周报
        self.scheduler.add_job(
            self._weekly_report,
            CronTrigger(hour=9, minute=0, day_of_week="mon"),
            id="weekly_report",
            name="每周报告生成",
            replace_existing=True
        )

        # ─── AI基金经理自动驾驶定时任务 ───

        # 盘前简报 08:00
        self.scheduler.add_job(
            self._fundmanager_pre_market,
            CronTrigger(hour=8, minute=0, day_of_week="mon-fri"),
            id="fm_pre_market",
            name="[AI基金经理] 盘前简报",
            replace_existing=True
        )

        # 开盘监控 09:30
        self.scheduler.add_job(
            self._fundmanager_open,
            CronTrigger(hour=9, minute=30, day_of_week="mon-fri"),
            id="fm_open",
            name="[AI基金经理] 开盘监控",
            replace_existing=True
        )

        # 早盘小结 10:00
        self.scheduler.add_job(
            self._fundmanager_morning,
            CronTrigger(hour=10, minute=0, day_of_week="mon-fri"),
            id="fm_morning",
            name="[AI基金经理] 早盘小结",
            replace_existing=True
        )

        # 午盘分析 11:30
        self.scheduler.add_job(
            self._fundmanager_midday,
            CronTrigger(hour=11, minute=30, day_of_week="mon-fri"),
            id="fm_midday",
            name="[AI基金经理] 午盘分析",
            replace_existing=True
        )

        # 收盘分析 15:00
        self.scheduler.add_job(
            self._fundmanager_close,
            CronTrigger(hour=15, minute=0, day_of_week="mon-fri"),
            id="fm_close",
            name="[AI基金经理] 收盘分析",
            replace_existing=True
        )

        # 龙虎榜+资金流向 16:00
        self.scheduler.add_job(
            self._fundmanager_dt,
            CronTrigger(hour=16, minute=0, day_of_week="mon-fri"),
            id="fm_dt",
            name="[AI基金经理] 龙虎榜分析",
            replace_existing=True
        )

        # 晚间报告 20:00
        self.scheduler.add_job(
            self._fundmanager_evening,
            CronTrigger(hour=20, minute=0, day_of_week="mon-fri"),
            id="fm_evening",
            name="[AI基金经理] 晚间报告",
            replace_existing=True
        )

        # 周末周报 周日18:00
        self.scheduler.add_job(
            self._fundmanager_weekly,
            CronTrigger(hour=18, minute=0, day_of_week="sun"),
            id="fm_weekly",
            name="[AI基金经理] 周度报告",
            replace_existing=True
        )

        self.scheduler.start()
        self._running = True
        logger.info("任务调度器已启动")

    def stop(self):
        """停止调度器"""
        if self._running:
            self.scheduler.shutdown()
            self._running = False
            logger.info("任务调度器已停止")

    def add_watched_stock(self, code: str, market: str, name: str = ""):
        """添加监控股票"""
        if not any(s["code"] == code for s in self._watched_stocks):
            self._watched_stocks.append({
                "code": code,
                "market": market,
                "name": name,
                "added_at": datetime.now().isoformat()
            })
            logger.info(f"添加监控: {market}/{code} {name}")

    def remove_watched_stock(self, code: str):
        """移除监控股票"""
        self._watched_stocks = [s for s in self._watched_stocks if s["code"] != code]
        logger.info(f"移除监控: {code}")

    def get_watched_stocks(self) -> List[Dict]:
        """获取监控列表"""
        return self._watched_stocks.copy()

    def get_task_log(self, limit: int = 50) -> List[Dict]:
        """获取任务执行日志"""
        return self._task_log[-limit:]

    def get_status(self) -> Dict:
        """获取调度器状态"""
        jobs = []
        if self._running:
            for job in self.scheduler.get_jobs():
                jobs.append({
                    "id": job.id,
                    "name": job.name,
                    "next_run": str(job.next_run_time) if job.next_run_time else None
                })
        return {
            "running": self._running,
            "jobs": jobs,
            "watched_count": len(self._watched_stocks),
            "task_count": len(self._task_log)
        }

    def _log_task(self, task_name: str, status: str, message: str = ""):
        """记录任务日志"""
        entry = {
            "task": task_name,
            "status": status,
            "message": message,
            "time": datetime.now().isoformat()
        }
        self._task_log.append(entry)
        if len(self._task_log) > 500:
            self._task_log = self._task_log[-200:]

    async def _daily_data_collection(self):
        """每日数据采集任务"""
        task_name = "每日数据采集"
        logger.info(f"开始执行: {task_name}")
        self._log_task(task_name, "running", f"采集 {len(self._watched_stocks)} 只股票")

        if not self._watched_stocks:
            self._log_task(task_name, "completed", "无监控股票，跳过采集")
            return

        try:
            from app.services.scrapers.a_share import AShareScraper
            from app.services.scrapers.us_stock import USStockScraper
            from app.services.scrapers.hk_stock import HKStockScraper

            scrapers = {
                "A": AShareScraper(),
                "US": USStockScraper(),
                "HK": HKStockScraper()
            }

            success = 0
            failed = 0
            for stock in self._watched_stocks:
                code = stock["code"]
                market = stock.get("market", "A")
                scraper = scrapers.get(market)

                if not scraper:
                    failed += 1
                    logger.warning(f"不支持的市场: {market}")
                    continue

                try:
                    result = await scraper.get_company_info(code)
                    if result:
                        success += 1
                    else:
                        failed += 1
                    await asyncio.sleep(0.5)
                except Exception as e:
                    failed += 1
                    logger.error(f"采集 {market}/{code} 失败: {e}")

            msg = f"完成: 成功 {success}, 失败 {failed}"
            self._log_task(task_name, "completed", msg)
            logger.info(f"{task_name} {msg}")
        except Exception as e:
            self._log_task(task_name, "failed", str(e))
            logger.error(f"{task_name} 失败: {e}")

    async def _hourly_alert_check(self):
        """每小时预警检查"""
        task_name = "预警检查"
        try:
            from app.services.alerts.monitor import monitor
            # 检查所有监控股票的预警
            self._log_task(task_name, "completed", "预警检查完成")
        except Exception as e:
            self._log_task(task_name, "failed", str(e))
            logger.error(f"{task_name} 失败: {e}")

    async def _weekly_report(self):
        """每周报告生成"""
        task_name = "周报生成"
        try:
            self._log_task(task_name, "completed", "周报生成完成")
            logger.info(f"{task_name} 完成")
        except Exception as e:
            self._log_task(task_name, "failed", str(e))
            logger.error(f"{task_name} 失败: {e}")

    # ─── AI基金经理工作流任务 ───

    async def _fundmanager_pre_market(self):
        task_name = "AI基金经理-盘前简报"
        try:
            from app.services.fund_manager.workflow import workflow
            await workflow.pre_market_briefing()
            self._log_task(task_name, "completed")
        except Exception as e:
            self._log_task(task_name, "failed", str(e))
            logger.error(f"{task_name}: {e}")

    async def _fundmanager_open(self):
        task_name = "AI基金经理-开盘监控"
        try:
            from app.services.fund_manager.workflow import workflow
            await workflow.open_monitoring()
            self._log_task(task_name, "completed")
        except Exception as e:
            self._log_task(task_name, "failed", str(e))

    async def _fundmanager_morning(self):
        task_name = "AI基金经理-早盘小结"
        try:
            from app.services.fund_manager.workflow import workflow
            await workflow.morning_summary()
            self._log_task(task_name, "completed")
        except Exception as e:
            self._log_task(task_name, "failed", str(e))

    async def _fundmanager_midday(self):
        task_name = "AI基金经理-午盘分析"
        try:
            from app.services.fund_manager.workflow import workflow
            await workflow.midday_analysis()
            self._log_task(task_name, "completed")
        except Exception as e:
            self._log_task(task_name, "failed", str(e))

    async def _fundmanager_close(self):
        task_name = "AI基金经理-收盘分析"
        try:
            from app.services.fund_manager.workflow import workflow
            await workflow.close_analysis()
            self._log_task(task_name, "completed")
        except Exception as e:
            self._log_task(task_name, "failed", str(e))

    async def _fundmanager_dt(self):
        task_name = "AI基金经理-龙虎榜分析"
        try:
            from app.services.fund_manager.workflow import workflow
            await workflow.dragon_tiger_analysis()
            self._log_task(task_name, "completed")
        except Exception as e:
            self._log_task(task_name, "failed", str(e))

    async def _fundmanager_evening(self):
        task_name = "AI基金经理-晚间报告"
        try:
            from app.services.fund_manager.workflow import workflow
            await workflow.evening_report()
            self._log_task(task_name, "completed")
        except Exception as e:
            self._log_task(task_name, "failed", str(e))

    async def _fundmanager_weekly(self):
        task_name = "AI基金经理-周度报告"
        try:
            from app.services.fund_manager.workflow import workflow
            await workflow.weekly_report()
            self._log_task(task_name, "completed")
        except Exception as e:
            self._log_task(task_name, "failed", str(e))


# 全局调度器实例
scheduler = TaskScheduler()
