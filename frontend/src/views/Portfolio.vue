<template>
  <div class="portfolio-page">
    <!-- 顶部汇总卡片 -->
    <el-row :gutter="16" style="margin-bottom: 16px">
      <el-col :span="6">
        <div class="summary-card">
          <div class="s-label">总成本</div>
          <div class="s-value">{{ formatMoney(summary.total_cost) }}</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="summary-card">
          <div class="s-label">总市值</div>
          <div class="s-value">{{ formatMoney(summary.total_market_value) }}</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="summary-card" :class="summary.total_pnl >= 0 ? 'pnl-up' : 'pnl-down'">
          <div class="s-label">浮动盈亏</div>
          <div class="s-value">{{ summary.total_pnl >= 0 ? '+' : '' }}{{ formatMoney(summary.total_pnl) }}</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="summary-card" :class="summary.total_pnl_pct >= 0 ? 'pnl-up' : 'pnl-down'">
          <div class="s-label">盈亏比例</div>
          <div class="s-value">{{ summary.total_pnl_pct >= 0 ? '+' : '' }}{{ summary.total_pnl_pct?.toFixed(2) }}%</div>
        </div>
      </el-col>
    </el-row>

    <!-- 添加持仓 -->
    <div class="add-bar">
      <el-form :model="form" inline size="small">
        <el-form-item label="市场">
          <el-select v-model="form.market" style="width:80px">
            <el-option label="A股" value="A" />
            <el-option label="美股" value="US" />
            <el-option label="港股" value="HK" />
          </el-select>
        </el-form-item>
        <el-form-item label="代码"><el-input v-model="form.code" placeholder="600519" style="width:120px" /></el-form-item>
        <el-form-item label="名称"><el-input v-model="form.name" placeholder="贵州茅台" style="width:120px" /></el-form-item>
        <el-form-item label="数量"><el-input-number v-model="form.quantity" :min="0" :step="100" style="width:130px" /></el-form-item>
        <el-form-item label="成本价"><el-input-number v-model="form.avg_cost" :min="0" :precision="3" :step="0.1" style="width:140px" /></el-form-item>
        <el-form-item>
          <el-button type="primary" @click="addHolding" :loading="adding">
            <el-icon><Plus /></el-icon>添加
          </el-button>
          <el-button @click="refreshAll" :loading="refreshing">
            <el-icon><Refresh /></el-icon>刷新行情
          </el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 持仓列表 -->
    <div class="holding-table-wrapper">
      <el-table :data="items" v-loading="loading" stripe size="small" height="calc(100vh - 350px)"
        :header-cell-style="{ background: '#1e3a5f', color: '#fff', fontWeight: 600 }">
        <el-table-column prop="code" label="代码" width="100" />
        <el-table-column prop="name" label="名称" width="120" />
        <el-table-column prop="market" label="市场" width="60" />
        <el-table-column prop="quantity" label="持仓数量" width="100">
          <template #default="{ row }">{{ row.quantity?.toLocaleString() }}</template>
        </el-table-column>
        <el-table-column prop="avg_cost" label="成本价" width="100">
          <template #default="{ row }">{{ row.avg_cost?.toFixed(3) }}</template>
        </el-table-column>
        <el-table-column prop="price" label="现价" width="100">
          <template #default="{ row }">
            <span :class="row.change >= 0 ? 'text-up' : 'text-down'">{{ row.price?.toFixed(2) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="change" label="涨跌幅" width="100">
          <template #default="{ row }">
            <span :class="row.change >= 0 ? 'text-up' : 'text-down'">
              {{ row.change >= 0 ? '+' : '' }}{{ row.change?.toFixed(2) }}%
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="cost_basis" label="成本" width="120">
          <template #default="{ row }">{{ formatMoney(row.cost_basis) }}</template>
        </el-table-column>
        <el-table-column prop="market_value" label="市值" width="120">
          <template #default="{ row }">{{ formatMoney(row.market_value) }}</template>
        </el-table-column>
        <el-table-column prop="pnl" label="浮动盈亏" width="130">
          <template #default="{ row }">
            <span :class="row.pnl >= 0 ? 'text-up' : 'text-down'" style="font-weight:600">
              {{ row.pnl >= 0 ? '+' : '' }}{{ formatMoney(row.pnl) }}
              <span style="font-size:11px">({{ row.pnl_pct >= 0 ? '+' : '' }}{{ row.pnl_pct?.toFixed(2) }}%)</span>
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="80" fixed="right">
          <template #default="{ row }">
            <el-button type="danger" size="small" link @click.stop="removeHolding(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, reactive } from "vue"
import { Plus, Refresh } from "@element-plus/icons-vue"
import { ElMessage, ElMessageBox } from "element-plus"
import { holdingsApi } from "../api/index"
import type { HoldingItem, PortfolioSummary } from "../types/index"

const items = ref<HoldingItem[]>([])
const loading = ref(false)
const refreshing = ref(false)
const adding = ref(false)

const form = reactive({ code: "", market: "A", name: "", quantity: 0, avg_cost: 0 })
const summary = reactive<PortfolioSummary>({
  total_cost: 0, total_market_value: 0, total_pnl: 0, total_pnl_pct: 0
})

const fetchHoldings = async () => {
  loading.value = true
  try {
    const res = await holdingsApi.list()
    items.value = res.data.items || []
    Object.assign(summary, res.data.summary || {})
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || "获取持仓失败")
  } finally { loading.value = false }
}

const addHolding = async () => {
  if (!form.code.trim()) return ElMessage.warning("请输入股票代码")
  if (!form.quantity || form.quantity <= 0) return ElMessage.warning("数量必须大于0")
  if (!form.avg_cost || form.avg_cost <= 0) return ElMessage.warning("成本价必须大于0")
  adding.value = true
  try {
    await holdingsApi.add({
      code: form.code.trim(),
      market: form.market,
      name: form.name.trim(),
      quantity: form.quantity,
      avg_cost: form.avg_cost
    })
    ElMessage.success("添加成功")
    form.code = ""; form.name = ""; form.quantity = 0; form.avg_cost = 0
    await fetchHoldings()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || "添加失败")
  } finally { adding.value = false }
}

const removeHolding = async (row: HoldingItem) => {
  try {
    await ElMessageBox.confirm(`确定删除 ${row.name || row.code}？`, "确认", { type: "warning" })
    await holdingsApi.delete(row.id)
    ElMessage.success("已删除")
    await fetchHoldings()
  } catch { /* cancelled */ }
}

const refreshAll = async () => {
  refreshing.value = true
  try {
    await fetchHoldings()
    ElMessage.success("行情已刷新")
  } finally {
    refreshing.value = false
  }
}

const formatMoney = (v: number) => {
  if (v == null) return "-"
  const abs = Math.abs(v)
  if (abs >= 1e8) return (v / 1e8).toFixed(2) + "亿"
  if (abs >= 1e4) return (v / 1e4).toFixed(2) + "万"
  return v.toFixed(2)
}

onMounted(fetchHoldings)
</script>

<style scoped>
.portfolio-page { height: calc(100vh - 100px); }

.summary-card {
  padding: 16px;
  border-radius: 10px;
  background: rgba(255,255,255,0.7);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid rgba(255,255,255,0.5);
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
}
.summary-card.pnl-up { border-left: 3px solid #ef4444; }
.summary-card.pnl-down { border-left: 3px solid #22c55e; }
.s-label { font-size: 12px; color: #64748b; margin-bottom: 4px; }
.s-value { font-size: 20px; font-weight: 700; color: #1e293b; }
.pnl-up .s-value { color: #ef4444; }
.pnl-down .s-value { color: #22c55e; }

.add-bar {
  padding: 12px 16px;
  margin-bottom: 12px;
  background: rgba(255,255,255,0.65);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border-radius: 10px;
  border: 1px solid rgba(255,255,255,0.4);
}

.holding-table-wrapper {
  border-radius: 10px;
  overflow: hidden;
  background: rgba(255,255,255,0.65);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border: 1px solid rgba(255,255,255,0.4);
}
.holding-table-wrapper :deep(.el-table) { background: transparent; }
.holding-table-wrapper :deep(.el-table tr) { background: transparent; }
.holding-table-wrapper :deep(.el-table__body tr:hover > td) { background: rgba(30,58,95,0.08) !important; }

.text-up { color: #ef4444; }
.text-down { color: #22c55e; }
</style>
