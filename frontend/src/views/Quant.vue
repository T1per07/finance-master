<template>
  <div class="quant-page">
    <!-- 安全提示 -->
    <el-alert type="info" :closable="false" show-icon style="margin-bottom: 12px">
      <template #title>
        <b>安全声明</b>：量化模块仅提供<b>回测与虚拟模拟</b>，不连接任何真实券商，不执行真实交易。
        回测结果仅供研究参考，不构成投资建议。
      </template>
    </el-alert>

    <!-- 策略配置 -->
    <div class="card-glass">
      <div class="card-title">
        <el-icon><Cpu /></el-icon>
        <span>量化策略回测</span>
      </div>
      <el-form :inline="true" size="small">
        <el-form-item label="股票代码">
          <el-input v-model="code" placeholder="000001" style="width: 110px" />
        </el-form-item>
        <el-form-item label="策略">
          <el-select v-model="strategy" style="width: 170px" @change="onStrategyChange">
            <el-option v-for="s in strategies" :key="s.id" :label="`${s.name} (${s.risk === 'low' ? '低风险' : s.risk === 'medium' ? '中风险' : '高风险'})`" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="初始资金">
          <el-input-number v-model="initialCapital" :min="10000" :step="10000" style="width: 120px" />
        </el-form-item>
        <el-form-item label="回测天数">
          <el-input-number v-model="days" :min="60" :max="3650" :step="30" style="width: 100px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="runBacktest" :loading="running">
            <el-icon><VideoPlay /></el-icon> 运行回测
          </el-button>
          <el-button type="success" @click="runSimulate" :loading="simulating">
            <el-icon><Promotion /></el-icon> 虚拟模拟
          </el-button>
        </el-form-item>
      </el-form>

      <!-- 策略说明 + 参数 -->
      <div v-if="currentStrategy" class="strategy-info">
        <el-divider />
        <div class="strategy-desc">
          <el-icon><InfoFilled /></el-icon>
          <span>{{ currentStrategy.description }}</span>
        </div>
        <div class="strategy-params">
          <span class="param-label">策略参数:</span>
          <span v-for="(v, k) in currentStrategy.params" :key="k" class="param-item">
            <el-input-number v-model="strategyParams[k]" :min="1" :max="300" size="small" style="width: 100px" />
            <span class="param-name">{{ k }}</span>
          </span>
        </div>
      </div>

      <!-- 风控配置 -->
      <el-divider content-position="left"><b>🛡️ 风控配置</b>（策略无法绕过，强制执行）</el-divider>
      <div class="risk-config">
        <el-form-item label="止损 -8%">
          <el-input-number v-model="stopLoss" :min="0.01" :max="0.5" :step="0.01" size="small" style="width: 110px" />
        </el-form-item>
        <el-form-item label="止盈 +20%">
          <el-input-number v-model="takeProfit" :min="0.01" :max="1" :step="0.01" size="small" style="width: 110px" />
        </el-form-item>
        <el-form-item label="跟踪止损 10%">
          <el-input-number v-model="trailingStop" :min="0.01" :max="0.5" :step="0.01" size="small" style="width: 110px" />
        </el-form-item>
        <el-form-item label="最大仓位 95%">
          <el-input-number v-model="maxPosition" :min="0.1" :max="1" :step="0.05" size="small" style="width: 110px" />
        </el-form-item>
        <el-form-item label="回撤熔断 15%">
          <el-input-number v-model="maxDrawdown" :min="0.05" :max="0.5" :step="0.05" size="small" style="width: 110px" />
        </el-form-item>
      </div>
    </div>

    <!-- 绩效指标 -->
    <el-row :gutter="12" style="margin-top: 12px" v-if="metrics">
      <el-col :span="3">
        <div class="metric-card" :class="(metrics.total_return_pct || 0) >= 0 ? 'up' : 'down'">
          <div class="metric-label">总收益率</div>
          <div class="metric-value">{{ metrics.total_return_pct >= 0 ? '+' : '' }}{{ metrics.total_return_pct }}%</div>
        </div>
      </el-col>
      <el-col :span="3">
        <div class="metric-card">
          <div class="metric-label">年化收益</div>
          <div class="metric-value">{{ metrics.cagr_pct }}%</div>
        </div>
      </el-col>
      <el-col :span="3">
        <div class="metric-card">
          <div class="metric-label">夏普比率</div>
          <div class="metric-value">{{ metrics.sharpe_ratio }}</div>
        </div>
      </el-col>
      <el-col :span="3">
        <div class="metric-card down">
          <div class="metric-label">最大回撤</div>
          <div class="metric-value">-{{ metrics.max_drawdown_pct }}%</div>
        </div>
      </el-col>
      <el-col :span="3">
        <div class="metric-card">
          <div class="metric-label">胜率</div>
          <div class="metric-value">{{ metrics.win_rate_pct }}%</div>
        </div>
      </el-col>
      <el-col :span="3">
        <div class="metric-card">
          <div class="metric-label">超额收益</div>
          <div class="metric-value" :class="(metrics.excess_return_pct || 0) >= 0 ? 'text-up' : 'text-down'">
            {{ metrics.excess_return_pct >= 0 ? '+' : '' }}{{ metrics.excess_return_pct }}%
          </div>
        </div>
      </el-col>
      <el-col :span="3">
        <div class="metric-card">
          <div class="metric-label">VaR(95%)</div>
          <div class="metric-value">{{ metrics.var_95_pct }}%</div>
        </div>
      </el-col>
      <el-col :span="3">
        <div class="metric-card">
          <div class="metric-label">交易次数</div>
          <div class="metric-value">{{ metrics.total_trades }}</div>
        </div>
      </el-col>
    </el-row>

    <!-- 更多指标 -->
    <div style="margin-top: 8px; display: flex; gap: 6px; flex-wrap: wrap" v-if="metrics">
      <el-tag size="small">Calmar: {{ metrics.calmar_ratio }}</el-tag>
      <el-tag size="small">Sortino: {{ metrics.sortino_ratio }}</el-tag>
      <el-tag size="small">盈亏比: {{ metrics.profit_loss_ratio }}</el-tag>
      <el-tag size="small">年化波动: {{ metrics.annual_volatility_pct }}%</el-tag>
      <el-tag size="small">最大连续亏损: {{ metrics.max_consecutive_losses }}次</el-tag>
      <el-tag size="small">基准收益: {{ metrics.benchmark_return_pct }}%</el-tag>
      <el-tag size="small">回撤天数: {{ metrics.max_drawdown_days }}天</el-tag>
    </div>

    <!-- 净值曲线 -->
    <div class="card-glass" style="margin-top: 12px" v-if="equityCurve.length > 0">
      <div class="card-title">
        <el-icon><TrendCharts /></el-icon>
        <span>净值曲线 vs 买入持有基准</span>
      </div>
      <div ref="equityChartRef" style="width: 100%; height: 380px"></div>
    </div>

    <!-- 交易记录 -->
    <div class="card-glass" style="margin-top: 12px" v-if="trades.length > 0">
      <div class="card-title"><el-icon><List /></el-icon><span>交易记录（含风控触发）</span></div>
      <el-table :data="trades" size="small" max-height="320" stripe>
        <el-table-column prop="date" label="日期" width="100" />
        <el-table-column prop="action" label="方向" width="70">
          <template #default="{ row }">
            <el-tag :type="row.action === 'buy' ? 'danger' : 'success'" size="small">{{ row.action === 'buy' ? '买入' : '卖出' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="price" label="价格" width="90" />
        <el-table-column prop="shares" label="数量" width="80" />
        <el-table-column prop="amount" label="金额" width="110" />
        <el-table-column prop="pnl" label="盈亏" width="110">
          <template #default="{ row }">
            <span :class="(row.pnl || 0) >= 0 ? 'text-up' : 'text-down'">{{ row.pnl ? row.pnl.toFixed(2) : '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="reason" label="触发原因" min-width="180" />
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, nextTick } from "vue"
import { useRoute } from "vue-router"
import { Cpu, VideoPlay, Promotion, TrendCharts, List, InfoFilled } from "@element-plus/icons-vue"
import { ElMessage } from "element-plus"
import * as echarts from "echarts"
import { quantApi } from "../api"
import type { QuantStrategy } from "../types"

const route = useRoute()
const code = ref((route.query.code as string) || "000001")
const strategy = ref("ma_cross")
const strategies = ref<QuantStrategy[]>([])
const strategyParams = ref<Record<string, number>>({})
const initialCapital = ref(100000)
const days = ref(365)
const running = ref(false)
const simulating = ref(false)

// 风控参数
const stopLoss = ref(0.08)
const takeProfit = ref(0.20)
const trailingStop = ref(0.10)
const maxPosition = ref(0.95)
const maxDrawdown = ref(0.15)

const metrics = ref<any>(null)
const equityCurve = ref<any[]>([])
const trades = ref<any[]>([])
const equityChartRef = ref<HTMLElement>()

const currentStrategy = computed(() => strategies.value.find(s => s.id === strategy.value))

const onStrategyChange = () => {
  if (currentStrategy.value) {
    strategyParams.value = { ...currentStrategy.value.params }
  }
}

const runBacktest = async () => {
  running.value = true
  metrics.value = null
  try {
    const res = await quantApi.backtest({
      code: code.value, strategy: strategy.value, params: strategyParams.value,
      initial_capital: initialCapital.value, days: days.value,
      stop_loss_pct: stopLoss.value, take_profit_pct: takeProfit.value,
      trailing_stop_pct: trailingStop.value, max_position_pct: maxPosition.value,
      max_drawdown_pct: maxDrawdown.value,
    })
    const d = res.data
    metrics.value = d.metrics
    equityCurve.value = d.equity_curve || []
    trades.value = d.trades || []
    await nextTick()
    drawEquityChart()
    ElMessage.success(`回测完成：${d.strategy} ${d.metrics.total_return_pct}%`)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || "回测失败")
  } finally {
    running.value = false
  }
}

const runSimulate = async () => {
  simulating.value = true
  try {
    const res = await quantApi.simulate({
      code: code.value, strategy: strategy.value, params: strategyParams.value,
      days: days.value, initial_capital: initialCapital.value,
    })
    ElMessage.success(`虚拟模拟账户 #${res.data.account_id} 创建成功`)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || "模拟失败")
  } finally {
    simulating.value = false
  }
}

const drawEquityChart = () => {
  if (!equityChartRef.value || !equityCurve.value.length) return
  echarts.dispose(equityChartRef.value)
  const chart = echarts.init(equityChartRef.value)
  const dates = equityCurve.value.map((d: any) => d.date)
  const strategyValues = equityCurve.value.map((d: any) => d.value)
  // 由每日 benchmark_return 反推基准净值曲线
  const benchValues = [100000]
  let benchStart = 100000
  for (let i = 1; i < equityCurve.value.length; i++) {
    benchStart = benchStart * (1 + (equityCurve.value[i].benchmark_return - equityCurve.value[i - 1].benchmark_return))
    benchValues.push(benchStart)
  }
  chart.setOption({
    tooltip: { trigger: "axis", backgroundColor: "rgba(30,41,59,0.95)", borderColor: "transparent", textStyle: { color: "#fff" } },
    legend: { data: ["策略净值", "买入持有"], top: 0 },
    grid: { top: 40, right: 30, bottom: 30, left: 60 },
    xAxis: { type: "category", data: dates, axisLabel: { fontSize: 10 } },
    yAxis: { type: "value", axisLabel: { fontSize: 10, formatter: (v: number) => (v / 10000).toFixed(1) + "万" } },
    series: [
      {
        name: "策略净值", type: "line", data: strategyValues, smooth: true, showSymbol: false,
        lineStyle: { width: 2.5, color: "#6366f1" },
        areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: "rgba(99,102,241,0.25)" }, { offset: 1, color: "rgba(99,102,241,0)" }]) }
      },
      {
        name: "买入持有", type: "line", data: benchValues, smooth: true, showSymbol: false,
        lineStyle: { width: 1.5, color: "#94a3b8", type: "dashed" }
      }
    ]
  })
}

onMounted(async () => {
  try {
    const res = await quantApi.getStrategies()
    strategies.value = res.data.strategies || []
    onStrategyChange()
  } catch {
    ElMessage.error("加载策略列表失败")
  }
})
</script>

<style scoped>
.quant-page { display: flex; flex-direction: column; }
.card-glass {
  background: var(--card-bg); border-radius: var(--radius); padding: 16px; box-shadow: var(--shadow-sm);
}
.card-title {
  display: flex; align-items: center; gap: 8px; font-size: 14px; font-weight: 600;
  color: var(--text-primary); margin-bottom: 12px;
}
.card-title .el-icon { color: var(--primary); }
.strategy-desc {
  display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--text-secondary);
  margin-bottom: 8px;
}
.strategy-params { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.param-label { font-size: 12px; color: var(--text-secondary); }
.param-item { display: flex; align-items: center; gap: 4px; }
.param-name { font-size: 11px; color: var(--text-muted); }
.risk-config { display: flex; gap: 16px; flex-wrap: wrap; }

.metric-card {
  background: var(--card-bg); border-radius: 10px; padding: 12px; text-align: center;
  box-shadow: var(--shadow-sm); border-left: 4px solid var(--primary);
  margin-bottom: 8px;
}
.metric-card.up { border-left-color: #ef4444; }
.metric-card.down { border-left-color: #22c55e; }
.metric-label { font-size: 11px; color: var(--text-secondary); margin-bottom: 4px; }
.metric-value { font-size: 16px; font-weight: 700; color: var(--text-primary); }

.text-up { color: #ef4444; font-weight: 600; }
.text-down { color: #22c55e; font-weight: 600; }
</style>
