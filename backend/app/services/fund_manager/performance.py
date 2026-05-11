"""
绩效评估系统 — Brinson归因、基准对比、风险调整指标
"""
import asyncio
import logging
import math
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)


class PerformanceEvaluator:
    """绩效评估与归因分析"""

    def __init__(self):
        self.benchmarks = {
            "CSI300": {"code": "000300", "name": "沪深300"},
            "CSI500": {"code": "000905", "name": "中证500"},
            "ChiNext": {"code": "399006", "name": "创业板指"},
        }
        self._returns_cache: dict = {}

    # ─── 1. 收益计算 ───

    def calculate_returns(self, equity_curve: list[float]) -> dict:
        """计算日/周/月/季/年收益率"""
        if len(equity_curve) < 2:
            return {"error": "数据不足"}

        n = len(equity_curve)
        daily_returns = []
        for i in range(1, n):
            if equity_curve[i - 1] != 0:
                daily_returns.append((equity_curve[i] - equity_curve[i - 1]) / equity_curve[i - 1])

        total_return = (equity_curve[-1] - equity_curve[0]) / equity_curve[0] if equity_curve[0] != 0 else 0
        annual_return = self._annualize_return(total_return, n)

        return {
            "total_return": round(total_return * 100, 2),
            "annual_return": round(annual_return * 100, 2),
            "daily_returns": daily_returns,
            "trading_days": n,
        }

    def _annualize_return(self, total_return: float, trading_days: int) -> float:
        if trading_days < 1:
            return 0
        years = trading_days / 252
        if years < 0.01:
            return total_return
        return (1 + total_return) ** (1 / years) - 1

    # ─── 2. 风险指标 ───

    def calculate_risk_metrics(self, daily_returns: list[float], risk_free_rate: float = 0.025) -> dict:
        """计算风险指标：波动率/夏普/Sortino/最大回撤/Calmar/VaR"""
        if not daily_returns:
            return {"error": "无收益数据"}

        n = len(daily_returns)

        # 年化波动率
        daily_vol = self._std(daily_returns)
        annual_vol = daily_vol * math.sqrt(252)

        # 平均日收益
        avg_daily = sum(daily_returns) / n

        # 夏普比率
        excess = avg_daily - risk_free_rate / 252
        sharpe = (excess / daily_vol * math.sqrt(252)) if daily_vol > 0 else 0

        # Sortino比率（下行标准差）
        downside = [min(0, r) for r in daily_returns]
        downside_std = self._std(downside) if downside else 0
        sortino = (avg_daily * math.sqrt(252) / downside_std) if downside_std > 0 else 0

        # 最大回撤
        max_dd, max_dd_start, max_dd_end, dd_duration = self._calc_max_drawdown(daily_returns)

        # Calmar比率
        calmar = (self._annualize_return(
            sum(daily_returns), len(daily_returns)
        ) / abs(max_dd)) if max_dd != 0 else 0

        # VaR (95%置信)
        sorted_returns = sorted(daily_returns)
        var_95_idx = int(n * 0.05)
        var_95 = sorted_returns[var_95_idx] if var_95_idx < n else sorted_returns[-1]

        # CVaR
        cvar_95 = sum(r for r in sorted_returns[:var_95_idx + 1]) / (var_95_idx + 1) if var_95_idx > 0 else var_95

        # 胜率
        wins = sum(1 for r in daily_returns if r > 0)
        losses = sum(1 for r in daily_returns if r < 0)
        win_rate = wins / n * 100 if n > 0 else 0

        # 盈亏比
        avg_win = sum(r for r in daily_returns if r > 0) / wins if wins > 0 else 0
        avg_loss = sum(abs(r) for r in daily_returns if r < 0) / losses if losses > 0 else 0
        profit_loss_ratio = avg_win / avg_loss if avg_loss > 0 else 0

        # 信息比率（vs 无风险利率）
        tracking_error = daily_vol
        information_ratio = excess / daily_vol if daily_vol > 0 else 0

        # 特雷诺比率
        beta = 1.0  # 默认beta
        treynor = (avg_daily - risk_free_rate / 252) / beta * 252 if beta != 0 else 0

        return {
            "annual_volatility": round(annual_vol * 100, 2),
            "sharpe_ratio": round(sharpe, 3),
            "sortino_ratio": round(sortino, 3),
            "max_drawdown": round(max_dd * 100, 2),
            "max_drawdown_start": max_dd_start,
            "max_drawdown_end": max_dd_end,
            "drawdown_duration_days": dd_duration,
            "calmar_ratio": round(calmar, 3),
            "var_95_daily": round(var_95 * 100, 3),
            "cvar_95_daily": round(cvar_95 * 100, 3),
            "information_ratio": round(information_ratio, 3),
            "treynor_ratio": round(treynor, 3),
            "win_rate": round(win_rate, 1),
            "profit_loss_ratio": round(profit_loss_ratio, 2),
            "total_trading_days": n,
        }

    def _std(self, values: list[float]) -> float:
        if len(values) < 2:
            return 0
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
        return math.sqrt(variance)

    def _calc_max_drawdown(self, returns: list[float]) -> tuple:
        """计算最大回撤及起止时间"""
        if not returns:
            return 0, 0, 0, 0

        # 从累计收益计算
        cum = 1.0
        peak = 1.0
        max_dd = 0
        peak_idx = 0
        dd_start = 0
        dd_end = 0

        cum_vals = [1.0]
        for r in returns:
            cum *= (1 + r)
            cum_vals.append(cum)

        for i, val in enumerate(cum_vals):
            if val > peak:
                peak = val
                peak_idx = i
            dd = (val - peak) / peak
            if dd < max_dd:
                max_dd = dd
                dd_start = peak_idx
                dd_end = i

        duration = dd_end - dd_start if dd_end > dd_start else 0
        return max_dd, dd_start, dd_end, duration

    # ─── 3. Brinson归因 ───

    def brinson_attribution(
        self,
        portfolio_weights: dict[str, float],      # 组合行业权重
        benchmark_weights: dict[str, float],       # 基准行业权重
        portfolio_returns: dict[str, float],       # 组合行业收益
        benchmark_returns: dict[str, float],       # 基准行业收益
    ) -> dict:
        """
        Brinson归因分析
        总超额收益 = 配置效应 + 选择效应 + 交互效应
        R_p - R_b = Σ(w_pi - w_bi)*R_bi + Σw_bi*(R_pi - R_bi) + Σ(w_pi - w_bi)*(R_pi - R_bi)
        """
        total_benchmark_return = sum(
            benchmark_weights.get(s, 0) * benchmark_returns.get(s, 0)
            for s in benchmark_weights
        )
        total_portfolio_return = sum(
            portfolio_weights.get(s, 0) * portfolio_returns.get(s, 0)
            for s in portfolio_weights
            if s in portfolio_returns
        )

        allocation_effect = 0
        selection_effect = 0
        interaction_effect = 0
        sector_details = []

        all_sectors = set(list(portfolio_weights.keys()) + list(benchmark_weights.keys()))
        for sector in all_sectors:
            wp = portfolio_weights.get(sector, 0)
            wb = benchmark_weights.get(sector, 0)
            rp = portfolio_returns.get(sector, 0)
            rb = benchmark_returns.get(sector, 0)

            alloc = (wp - wb) * rb
            select = wb * (rp - rb)
            inter = (wp - wb) * (rp - rb)

            allocation_effect += alloc
            selection_effect += select
            interaction_effect += inter

            sector_details.append({
                "sector": sector,
                "portfolio_weight": round(wp * 100, 1),
                "benchmark_weight": round(wb * 100, 1),
                "portfolio_return": round(rp * 100, 2),
                "benchmark_return": round(rb * 100, 2),
                "allocation_effect": round(alloc * 100, 3),
                "selection_effect": round(select * 100, 3),
                "interaction_effect": round(inter * 100, 3),
            })

        excess_return = total_portfolio_return - total_benchmark_return

        return {
            "portfolio_return": round(total_portfolio_return * 100, 2),
            "benchmark_return": round(total_benchmark_return * 100, 2),
            "excess_return": round(excess_return * 100, 2),
            "allocation_effect": round(allocation_effect * 100, 3),
            "selection_effect": round(selection_effect * 100, 3),
            "interaction_effect": round(interaction_effect * 100, 3),
            "sector_details": sector_details,
            "attribution_summary": (
                f"超额收益{excess_return*100:.2f}%中："
                f"配置贡献{allocation_effect*100:.3f}%，"
                f"选股贡献{selection_effect*100:.3f}%，"
                f"交互效应{interaction_effect*100:.3f}%"
            ),
        }

    # ─── 4. 基准对比 ───

    async def benchmark_comparison(self, equity_curve: list[float], benchmark: str = "CSI300") -> dict:
        """与基准指数对比"""
        try:
            benchmark_curve = await self._get_benchmark_curve(benchmark)
            if not benchmark_curve:
                return {"error": f"无法获取{benchmark}基准数据"}

            # 对齐长度
            min_len = min(len(equity_curve), len(benchmark_curve))
            port_curve = equity_curve[-min_len:]
            bench_curve = benchmark_curve[-min_len:]

            # 归一化
            port_norm = [v / port_curve[0] for v in port_curve]
            bench_norm = [v / bench_curve[0] for v in bench_curve]

            # 计算每日收益
            port_returns = []
            bench_returns = []
            for i in range(1, min_len):
                port_returns.append((port_norm[i] - port_norm[i - 1]) / port_norm[i - 1])
                bench_returns.append((bench_norm[i] - bench_norm[i - 1]) / bench_norm[i - 1])

            # 超额收益
            excess_returns = [p - b for p, b in zip(port_returns, bench_returns)]
            tracking_error = self._std(excess_returns) * math.sqrt(252)

            # 信息比率
            avg_excess = sum(excess_returns) / len(excess_returns) if excess_returns else 0
            ir = (avg_excess * math.sqrt(252)) / tracking_error if tracking_error > 0 else 0

            # Beta
            cov = sum((p - sum(port_returns) / len(port_returns)) * (b - sum(bench_returns) / len(bench_returns))
                      for p, b in zip(port_returns, bench_returns)) / (len(port_returns) - 1) if len(port_returns) > 1 else 0
            bench_var = self._std(bench_returns) ** 2
            beta = cov / bench_var if bench_var > 0 else 1.0

            # Alpha (年化)
            alpha = avg_excess * 252

            # 胜率 vs 基准
            beat_days = sum(1 for e in excess_returns if e > 0)
            beat_rate = beat_days / len(excess_returns) * 100 if excess_returns else 0

            return {
                "benchmark": self.benchmarks.get(benchmark, {}).get("name", benchmark),
                "portfolio_total_return": round((port_norm[-1] - 1) * 100, 2),
                "benchmark_total_return": round((bench_norm[-1] - 1) * 100, 2),
                "excess_return": round((port_norm[-1] - bench_norm[-1]) * 100, 2),
                "tracking_error": round(tracking_error * 100, 2),
                "information_ratio": round(ir, 3),
                "beta": round(beta, 3),
                "alpha_annual": round(alpha * 100, 2),
                "beat_rate": round(beat_rate, 1),
                "correlation": round(self._correlation(port_returns, bench_returns), 3),
            }
        except Exception as e:
            logger.error(f"基准对比失败: {e}")
            return {"error": str(e)}

    async def _get_benchmark_curve(self, benchmark: str) -> list[float]:
        """获取基准指数历史曲线"""
        code = self.benchmarks.get(benchmark, {}).get("code", "000300")
        try:
            import akshare as ak
            import asyncio
            df = await asyncio.to_thread(ak.stock_zh_index_daily_em, symbol=f"sh{code}" if code.startswith("000") or code.startswith("399") else code)
            if hasattr(df, 'to_dict'):
                rows = df.to_dict(orient="records")
                return [float(r.get("close", 0)) for r in rows]
        except Exception:
            pass
        return []

    def _correlation(self, x: list[float], y: list[float]) -> float:
        if len(x) < 2 or len(x) != len(y):
            return 0
        mean_x = sum(x) / len(x)
        mean_y = sum(y) / len(y)
        cov = sum((xi - mean_x) * (yi - mean_y) for xi, yi in zip(x, y)) / (len(x) - 1)
        std_x = self._std(x)
        std_y = self._std(y)
        return cov / (std_x * std_y) if std_x > 0 and std_y > 0 else 0

    # ─── 5. 综合绩效报告 ───

    async def full_performance_report(self, equity_curve: list[float] = None,
                                       benchmark: str = "CSI300") -> dict:
        """综合绩效评估报告"""
        if equity_curve is None:
            equity_curve = [100000]  # 默认初始资金

        returns_data = self.calculate_returns(equity_curve)
        daily_rets = returns_data.get("daily_returns", [])

        risk = self.calculate_risk_metrics(daily_rets) if daily_rets else {}
        benchmark_result = await self.benchmark_comparison(equity_curve, benchmark) if len(equity_curve) >= 5 else {}

        return {
            "time": datetime.now().isoformat(),
            "returns": returns_data,
            "risk_metrics": risk,
            "benchmark_comparison": benchmark_result,
            "overall_rating": self._calculate_rating(risk),
        }

    def _calculate_rating(self, risk: dict) -> str:
        sharpe = risk.get("sharpe_ratio", 0)
        max_dd = risk.get("max_drawdown", 100)
        win_rate = risk.get("win_rate", 0)

        if sharpe > 2 and abs(max_dd) < 10 and win_rate > 60:
            return "A+"
        elif sharpe > 1.5 and abs(max_dd) < 20:
            return "A"
        elif sharpe > 1 and abs(max_dd) < 30:
            return "B"
        elif sharpe > 0.5:
            return "C"
        return "D"

    async def daily_performance_report(self, equity_curve: list[float] = None) -> dict:
        report = await self.full_performance_report(equity_curve)
        report["title"] = "日度绩效报告"
        report["period"] = "daily"
        return report

    async def monthly_performance_report(self, equity_curve: list[float] = None) -> dict:
        report = await self.full_performance_report(equity_curve)
        report["title"] = "月度绩效报告"
        report["period"] = "monthly"
        return report


# 全局实例
evaluator = PerformanceEvaluator()
