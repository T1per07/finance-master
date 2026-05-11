<template>
  <div class="fundflow-page">
    <!-- 顶部统计 -->
    <el-row :gutter="16" class="stat-row">
      <el-col :span="6">
        <div class="stat-card" :class="northBound.direction === '流入' ? 'up' : 'down'">
          <div class="stat-label">北向资金</div>
          <div class="stat-value">{{ northBound.direction }} {{ fmtNum(Math.abs(northBound.latest_net_flow)) }}</div>
          <div class="stat-sub">沪股通+深股通当日净额</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-label">板块流入TOP1</div>
          <div class="stat-value">{{ topInflowSector }}</div>
          <div class="stat-sub">行业板块主力资金</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-label">板块流出TOP1</div>
          <div class="stat-value">{{ topOutflowSector }}</div>
          <div class="stat-sub">行业板块主力资金</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-label">今日数据</div>
          <div class="stat-value">{{ sectorFlow.length }} 个行业</div>
          <div class="stat-sub">板块资金流向覆盖</div>
        </div>
      </el-col>
    </el-row>

    <!-- 北向资金历史趋势 -->
    <div class="card-glass" style="margin-top: 16px">
      <div class="card-title">
        <el-icon><TrendCharts /></el-icon>
        <span>北向资金历史净流入（近30日）</span>
      </div>
      <div ref="northChartRef" style="width: 100%; height: 280px"></div>
    </div>

    <!-- 板块资金流向 -->
    <el-row :gutter="16" style="margin-top: 16px">
      <!-- 板块排行 -->
      <el-col :span="16">
        <div class="card-glass">
          <div class="card-title">
            <el-icon><PieChart /></el-icon>
            <span>行业板块资金流向排行</span>
            <el-select v-model="sectorIndicator" size="small" style="width: 100px; margin-left: 8px" @change="loadSectorFlow">
              <el-option label="今日" value="今日" />
              <el-option label="3日" value="3日" />
              <el-option label="5日" value="5日" />
              <el-option label="10日" value="10日" />
            </el-select>
          </div>
          <el-table :data="sectorFlow" v-loading="sectorLoading" size="small" max-height="400" stripe>
            <el-table-column prop="sector" label="板块" width="140" fixed />
            <el-table-column prop="price_change" label="涨跌幅" width="100">
              <template #default="{ row }">
                <span :class="row.price_change >= 0 ? 'text-up' : 'text-down'">
                  {{ row.price_change >= 0 ? '+' : '' }}{{ row.price_change?.toFixed(2) }}%
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="net_flow" label="主力净流入" width="130" sortable="custom">
              <template #default="{ row }">
                <span :class="row.net_flow >= 0 ? 'text-up' : 'text-down'">
                  {{ fmtFlow(row.net_flow) }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="net_flow_ratio" label="净流入占比" width="110">
              <template #default="{ row }">{{ row.net_flow_ratio?.toFixed(2) }}%</template>
            </el-table-column>
            <el-table-column prop="super_large_net" label="超大单" width="110">
              <template #default="{ row }">{{ fmtFlow(row.super_large_net) }}</template>
            </el-table-column>
            <el-table-column prop="large_net" label="大单" width="110">
              <template #default="{ row }">{{ fmtFlow(row.large_net) }}</template>
            </el-table-column>
            <el-table-column prop="mid_net" label="中单" width="110">
              <template #default="{ row }">{{ fmtFlow(row.mid_net) }}</template>
            </el-table-column>
            <el-table-column prop="small_net" label="小单" width="110">
              <template #default="{ row }">{{ fmtFlow(row.small_net) }}</template>
            </el-table-column>
          </el-table>
        </div>
      </el-col>

      <!-- 个股资金流查询 -->
      <el-col :span="8">
        <div class="card-glass">
          <div class="card-title">
            <el-icon><Search /></el-icon>
            <span>个股资金流向</span>
          </div>
          <el-form :inline="true" size="small">
            <el-form-item>
              <el-input v-model="queryCode" placeholder="股票代码 如 000001" style="width: 140px" @keyup.enter="searchStockFlow" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="searchStockFlow" :loading="stockFlowLoading">查询</el-button>
            </el-form-item>
          </el-form>
          <div v-if="stockFlow" style="margin-top: 12px">
            <div class="stock-flow-header">
              <span class="stock-name">{{ stockFlow.code }}</span>
              <el-tag v-if="stockFlow.summary.main_net_30d > 0" type="danger" size="small">近30日主力净流入</el-tag>
              <el-tag v-else type="success" size="small">近30日主力净流出</el-tag>
            </div>
            <div class="stock-flow-summary">
              <div class="flow-item">
                <div class="flow-label">主力净额(30日)</div>
                <div class="flow-value" :class="stockFlow.summary.main_net_30d >= 0 ? 'text-up' : 'text-down'">
                  {{ fmtFlow(stockFlow.summary.main_net_30d) }}
                </div>
              </div>
              <div class="flow-item">
                <div class="flow-label">均涨跌幅</div>
                <div class="flow-value">{{ stockFlow.summary.avg_price_change?.toFixed(2) }}%</div>
              </div>
            </div>
            <div v-if="stockFlow.latest" class="latest-flow">
              <el-divider />
              <div class="flow-detail-grid">
                <span>主力净流入: <b :class="(stockFlow.latest.main_net_flow || 0) >= 0 ? 'text-up' : 'text-down'">{{ fmtFlow(stockFlow.latest.main_net_flow) }}</b></span>
                <span>超大单: {{ fmtFlow(stockFlow.latest.super_large_net) }}</span>
                <span>大单: {{ fmtFlow(stockFlow.latest.large_net) }}</span>
                <span>中单: {{ fmtFlow(stockFlow.latest.mid_net) }}</span>
                <span>小单: {{ fmtFlow(stockFlow.latest.small_net) }}</span>
              </div>
            </div>
          </div>
          <el-empty v-else description="输入代码查询个股资金流向" :image-size="60" />
        </div>

        <!-- 资金流向分布图 -->
        <div class="card-glass" style="margin-top: 16px">
          <div class="card-title">
            <el-icon><Histogram /></el-icon>
            <span>板块资金流向分布</span>
          </div>
          <div ref="sectorPieRef" style="width: 100%; height: 260px"></div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from "vue"
import { TrendCharts, PieChart, Search, Histogram } from "@element-plus/icons-vue"
import { ElMessage } from "element-plus"
import * as echarts from "echarts"
import { fundflowApi } from "../api"
import type { NorthBoundFlow, SectorFundFlow, StockFundFlow } from "../types"

const northBound = ref<NorthBoundFlow>({ latest_net_flow: 0, direction: "流入", history: [], updated: false })
const sectorFlow = ref<SectorFundFlow[]>([])
const sectorLoading = ref(false)
const sectorIndicator = ref("今日")
const queryCode = ref("")
const stockFlow = ref<StockFundFlow | null>(null)
const stockFlowLoading = ref(false)
const topInflowSector = ref("--")
const topOutflowSector = ref("--")

const northChartRef = ref<HTMLElement>()
const sectorPieRef = ref<HTMLElement>()

const fmtNum = (v: number) => (Math.abs(v) >= 1e8 ? (v / 1e8).toFixed(2) + "亿" : (Math.abs(v) / 10000).toFixed(0) + "万")
const fmtFlow = (v: number | null | undefined) => {
  if (v == null) return "-"
  const abs = Math.abs(v)
  const sign = v >= 0 ? "+" : "-"
  if (abs >= 1e8) return sign + (abs / 1e8).toFixed(2) + "亿"
  return sign + (abs / 10000).toFixed(0) + "万"
}

const loadNorthBound = async () => {
  try {
    const res = await fundflowApi.getNorthBound()
    northBound.value = res.data
    await nextTick()
    drawNorthChart()
  } catch { ElMessage.error("加载失败") }
}

const loadSectorFlow = async () => {
  sectorLoading.value = true
  try {
    const res = await fundflowApi.getSectorFlow(sectorIndicator.value)
    sectorFlow.value = res.data.data || []
    if (sectorFlow.value.length > 0) {
      topInflowSector.value = sectorFlow.value[0].sector || "--"
      topOutflowSector.value = sectorFlow.value[sectorFlow.value.length - 1].sector || "--"
    }
    await nextTick()
    drawSectorPie()
  } catch { ElMessage.error("加载失败") }
  finally { sectorLoading.value = false }
}

const searchStockFlow = async () => {
  if (!queryCode.value.trim()) return
  stockFlowLoading.value = true
  try {
    const res = await fundflowApi.getStockFlow(queryCode.value.trim(), "A")
    stockFlow.value = res.data
  } catch { stockFlow.value = null; ElMessage.error("查询失败") }
  finally { stockFlowLoading.value = false }
}

const drawNorthChart = () => {
  if (!northChartRef.value) return
  const data = northBound.value.history || []
  if (data.length === 0) return
  const chart = echarts.init(northChartRef.value)
  const dates = data.map((d: any) => d.date)
  const flows = data.map((d: any) => d.net_flow)
  chart.setOption({
    tooltip: {
      trigger: "axis",
      backgroundColor: "rgba(30,41,59,0.95)",
      borderColor: "transparent",
      textStyle: { color: "#fff", fontSize: 12 },
      formatter: (p: any) => `${p[0].axisValue}<br/>净流入: <b>${(p[0].value / 1e8).toFixed(2)}亿</b>`
    },
    grid: { top: 20, right: 20, bottom: 30, left: 60 },
    xAxis: { type: "category", data: dates, axisLabel: { fontSize: 10, color: "#94a3b8" } },
    yAxis: {
      type: "value", axisLabel: { fontSize: 10, color: "#94a3b8", formatter: (v: number) => (v / 1e8).toFixed(1) + "亿" },
      splitLine: { lineStyle: { color: "#f1f5f9" } }
    },
    series: [{
      type: "bar", data: flows.map((v: number) => ({
        value: v,
        itemStyle: { color: v >= 0 ? "#ef4444" : "#22c55e", borderRadius: [4, 4, 0, 0] }
      })),
      barWidth: 16
    }]
  })
}

const drawSectorPie = () => {
  if (!sectorPieRef.value) return
  const data = sectorFlow.value.slice(0, 10)
  if (data.length === 0) return
  echarts.dispose(sectorPieRef.value)
  const chart = echarts.init(sectorPieRef.value)
  chart.setOption({
    tooltip: { trigger: "item", backgroundColor: "rgba(30,41,59,0.9)", borderColor: "transparent", textStyle: { color: "#fff" } },
    series: [{
      type: "pie", radius: ["40%", "70%"], center: ["50%", "50%"],
      data: data.map(s => ({
        name: s.sector,
        value: Math.abs(s.net_flow),
        itemStyle: { color: s.net_flow >= 0 ? "#ef4444" : "#22c55e" }
      })),
      label: { fontSize: 11, formatter: "{b}\n{d}%" }
    }]
  })
}

onMounted(() => {
  loadNorthBound()
  loadSectorFlow()
})
</script>

<style scoped>
.fundflow-page { display: flex; flex-direction: column; gap: 0; }

.stat-card {
  background: var(--card-bg);
  border-radius: var(--radius);
  padding: 18px;
  box-shadow: var(--shadow-sm);
  border-left: 4px solid var(--primary);
}
.stat-card.up { border-left-color: #ef4444; }
.stat-card.down { border-left-color: #22c55e; }
.stat-label { font-size: 12px; color: var(--text-secondary); margin-bottom: 6px; }
.stat-value { font-size: 20px; font-weight: 700; color: var(--text-primary); }
.stat-sub { font-size: 11px; color: var(--text-muted); margin-top: 4px; }

.card-glass {
  background: var(--card-bg);
  border-radius: var(--radius);
  padding: 16px;
  box-shadow: var(--shadow-sm);
}
.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 12px;
}
.card-title .el-icon { color: var(--primary); }

.text-up { color: #ef4444; font-weight: 600; }
.text-down { color: #22c55e; font-weight: 600; }

.stock-flow-header { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.stock-name { font-size: 16px; font-weight: 700; color: var(--text-primary); }
.stock-flow-summary { display: flex; gap: 24px; }
.flow-item { text-align: center; }
.flow-label { font-size: 11px; color: var(--text-secondary); }
.flow-value { font-size: 18px; font-weight: 700; }
.flow-detail-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  font-size: 13px;
  color: var(--text-secondary);
}
</style>
