<template>
  <div class="trade-page">
    <!-- 账户管理 -->
    <div class="card-glass" style="margin-bottom: 12px" v-if="!currentAccount">
      <div class="card-title"><el-icon><Coin /></el-icon><span>模拟交易</span></div>
      <el-form :inline="true" size="small">
        <el-form-item label="账户名">
          <el-input v-model="newAccountName" placeholder="默认账户" style="width: 150px" />
        </el-form-item>
        <el-form-item label="初始资金">
          <el-input-number v-model="newAccountCapital" :min="10000" :step="10000" style="width: 130px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="createAccount">创建模拟账户</el-button>
        </el-form-item>
      </el-form>

      <!-- 已有账户列表 -->
      <div v-if="accounts.length > 0" style="margin-top: 12px">
        <el-table :data="accounts" size="small" @row-click="selectAccount" stripe highlight-current-row>
          <el-table-column prop="id" label="ID" width="60" />
          <el-table-column prop="name" label="名称" width="140" />
          <el-table-column prop="cash" label="可用资金" width="120" />
          <el-table-column prop="initial" label="初始资金" width="120" />
          <el-table-column label="操作" width="80">
            <template #default="{ row }">
              <el-button size="small" type="danger" @click.stop="deleteAccount(row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
      <el-empty v-else description="创建你的第一个模拟账户" :image-size="60" />

      <!-- 排行榜 -->
      <div v-if="leaderboard.length > 0" style="margin-top:20px">
        <div class="card-title" style="margin-top: 8px"><el-icon><Trophy /></el-icon><span>模拟交易排行榜</span></div>
        <el-table :data="leaderboard" size="small" stripe>
          <el-table-column prop="rank" label="排名" width="60">
            <template #default="{ row }">
              <el-tag v-if="row.rank <= 3" :type="row.rank === 1 ? 'danger' : row.rank === 2 ? 'warning' : 'info'" size="small" effect="dark">{{ row.rank }}</el-tag>
              <span v-else>{{ row.rank }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="name" label="账户" width="120" />
          <el-table-column prop="initial_capital" label="初始资金" width="100" />
          <el-table-column prop="current_value" label="当前市值" width="110" sortable />
          <el-table-column prop="total_return_pct" label="总收益率" width="100" sortable>
            <template #default="{ row }">
              <span :class="row.total_return_pct >= 0 ? 'text-up' : 'text-down'">{{ row.total_return_pct >= 0 ? '+' : '' }}{{ row.total_return_pct }}%</span>
            </template>
          </el-table-column>
          <el-table-column prop="total_pnl" label="总盈亏" width="100" sortable>
            <template #default="{ row }">
              <span :class="row.total_pnl >= 0 ? 'text-up' : 'text-down'">{{ row.total_pnl >= 0 ? '+' : '' }}{{ row.total_pnl.toFixed(2) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="win_rate" label="胜率" width="80" sortable>
            <template #default="{ row }">{{ row.win_rate }}%</template>
          </el-table-column>
          <el-table-column prop="trades" label="交易笔数" width="80" />
        </el-table>
      </div>
    </div>

    <!-- 交易面板 -->
    <template v-if="currentAccount">
      <el-button size="small" style="margin-bottom: 8px" @click="currentAccount = null">&larr; 返回账户列表</el-button>
      <el-row :gutter="16">
        <el-col :span="16">
          <!-- 持仓 -->
          <div class="card-glass" style="margin-bottom: 12px">
            <div class="card-title"><el-icon><List /></el-icon><span>当前持仓</span></div>
            <el-table :data="holdings" size="small" max-height="300" stripe>
              <el-table-column prop="code" label="代码" width="90" />
              <el-table-column prop="name" label="名称" width="100" />
              <el-table-column prop="qty" label="数量" width="80" />
              <el-table-column prop="avg_cost" label="成本价" width="80" />
              <el-table-column prop="current_price" label="现价" width="80">
                <template #default="{ row }">
                  <span :class="row.current_price >= row.avg_cost ? 'text-up' : 'text-down'">{{ row.current_price }}</span>
                </template>
              </el-table-column>
              <el-table-column prop="market_value" label="市值" width="100" />
              <el-table-column prop="pnl" label="盈亏" width="100">
                <template #default="{ row }">
                  <span :class="row.pnl >= 0 ? 'text-up' : 'text-down'">{{ row.pnl >= 0 ? '+' : '' }}{{ row.pnl }}</span>
                </template>
              </el-table-column>
              <el-table-column prop="pnl_pct" label="盈亏%" width="80">
                <template #default="{ row }">
                  <span :class="row.pnl_pct >= 0 ? 'text-up' : 'text-down'">{{ row.pnl_pct >= 0 ? '+' : '' }}{{ row.pnl_pct }}%</span>
                </template>
              </el-table-column>
            </el-table>
            <el-empty v-if="!holdings.length" description="暂无持仓" :image-size="50" />
          </div>

          <!-- 交易记录 -->
          <div class="card-glass">
            <div class="card-title"><el-icon><Timer /></el-icon><span>最近交易</span></div>
            <el-table :data="recentTrades" size="small" max-height="200" stripe>
              <el-table-column prop="date" label="时间" width="160" />
              <el-table-column label="方向" width="60">
                <template #default="{ row }">
                  <el-tag :type="row.action === 'buy' ? 'danger' : 'success'" size="small">{{ row.action === 'buy' ? '买' : '卖' }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="code" label="代码" width="80" />
              <el-table-column prop="name" label="名称" width="80" />
              <el-table-column prop="price" label="价格" width="70" />
              <el-table-column prop="qty" label="数量" width="60" />
              <el-table-column prop="amount" label="金额" width="90" />
              <el-table-column prop="pnl" label="盈亏" width="90">
                <template #default="{ row }">
                  <span :class="(row.pnl || 0) >= 0 ? 'text-up' : 'text-down'">{{ row.pnl ? (row.pnl >= 0 ? '+' : '') + row.pnl.toFixed(2) : '-' }}</span>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-col>

        <!-- 右侧面板 -->
        <el-col :span="8">
          <!-- 账户摘要 -->
          <div class="card-glass" style="margin-bottom: 12px">
            <div class="card-title"><el-icon><Odometer /></el-icon><span>{{ currentAccount.name }}</span></div>
            <div class="account-summary">
              <div class="summary-row"><span>总资产</span><b>{{ fmtNum(currentAccount.total_value) }}</b></div>
              <div class="summary-row"><span>可用资金</span><b>{{ fmtNum(currentAccount.cash) }}</b></div>
              <div class="summary-row"><span>持仓市值</span><b>{{ fmtNum(currentAccount.total_market_value) }}</b></div>
              <div class="summary-row"><span>总盈亏</span><b :class="currentAccount.total_pnl >= 0 ? 'text-up' : 'text-down'">{{ currentAccount.total_pnl >= 0 ? '+' : '' }}{{ currentAccount.total_pnl.toFixed(2) }}</b></div>
              <div class="summary-row"><span>总收益率</span><b :class="currentAccount.total_pnl_pct >= 0 ? 'text-up' : 'text-down'">{{ currentAccount.total_pnl_pct >= 0 ? '+' : '' }}{{ currentAccount.total_pnl_pct.toFixed(2) }}%</b></div>
            </div>
          </div>

          <!-- 下单 -->
          <div class="card-glass">
            <div class="card-title"><el-icon><Sell /></el-icon><span>下单</span></div>
            <el-form size="small" @submit.prevent="placeOrder">
              <el-form-item label="代码">
                <el-input v-model="orderForm.code" placeholder="如 000001" style="width: 140px" />
              </el-form-item>
              <el-form-item label="市场">
                <el-radio-group v-model="orderForm.market" size="small">
                  <el-radio-button value="A">A股</el-radio-button>
                  <el-radio-button value="US">美股</el-radio-button>
                  <el-radio-button value="HK">港股</el-radio-button>
                </el-radio-group>
              </el-form-item>
              <el-form-item label="数量(股)">
                <el-input-number v-model="orderForm.quantity" :min="100" :step="100" />
              </el-form-item>
              <el-form-item>
                <el-button type="danger" @click="placeOrder('buy')" :loading="ordering" style="width: 100px">
                  <el-icon><Top /></el-icon> 买入
                </el-button>
                <el-button type="success" @click="placeOrder('sell')" :loading="ordering" style="width: 100px; margin-left: 12px">
                  <el-icon><Bottom /></el-icon> 卖出
                </el-button>
              </el-form-item>
            </el-form>
          </div>
        </el-col>
      </el-row>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from "vue"
import { Coin, List, Timer, Odometer, Sell, Top, Bottom, Trophy } from "@element-plus/icons-vue"
import { ElMessage, ElMessageBox } from "element-plus"
import { papertradeApi } from "../api"
import type { PaperAccount, PaperTrade, HoldingDetail } from "../types"

const accounts = ref<any[]>([])
const currentAccount = ref<PaperAccount | null>(null)
const holdings = ref<HoldingDetail[]>([])
const recentTrades = ref<PaperTrade[]>([])
const newAccountName = ref("")
const newAccountCapital = ref(100000)
const ordering = ref(false)
const leaderboard = ref<any[]>([])
const orderForm = reactive({ code: "", market: "A", quantity: 100 })

const fmtNum = (v: number) => (v != null ? v.toFixed(2) : "0.00")

const loadAccounts = async () => {
  try {
    const res = await papertradeApi.listAccounts()
    accounts.value = res.data.accounts || []
  } catch { ElMessage.error("加载账户失败") }
}

const createAccount = async () => {
  try {
    await papertradeApi.createAccount({ name: newAccountName.value || "默认账户", initial_capital: newAccountCapital.value })
    ElMessage.success("账户创建成功")
    await loadAccounts()
  } catch { ElMessage.error("创建失败") }
}

const selectAccount = async (row: any) => {
  try {
    const res = await papertradeApi.getAccount(row.id)
    currentAccount.value = res.data
    holdings.value = res.data.holdings || []
    recentTrades.value = res.data.recent_trades || []
  } catch { ElMessage.error("加载账户失败") }
}

const deleteAccount = async (id: number) => {
  try {
    await ElMessageBox.confirm("确定删除该账户？此操作不可恢复。", "确认删除", { type: "warning", confirmButtonText: "删除", cancelButtonText: "取消" })
    await papertradeApi.deleteAccount(id)
    ElMessage.success("已删除")
    await loadAccounts()
  } catch (err: any) {
    if (err !== 'cancel' && err !== 'close') ElMessage.error("删除失败")
  }
}

const placeOrder = async (action: string) => {
  if (!orderForm.code.trim()) { ElMessage.warning("请输入股票代码"); return }
  if (orderForm.quantity <= 0) { ElMessage.warning("数量必须大于0"); return }
  ordering.value = true
  try {
    const res = await papertradeApi.placeOrder(currentAccount.value!.id, {
      code: orderForm.code.trim(), market: orderForm.market, action, quantity: orderForm.quantity
    })
    ElMessage.success(`${action === 'buy' ? '买入' : '卖出'}成功`)
    await selectAccount({ id: currentAccount.value!.id })
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || "交易失败")
  } finally { ordering.value = false }
}

const loadLeaderboard = async () => {
  try {
    const res = await papertradeApi.getLeaderboard()
    leaderboard.value = res.data.leaderboard || []
  } catch { /* 排行榜暂时不可用 */ }
}

onMounted(() => { loadAccounts(); loadLeaderboard() })
</script>

<style scoped>
.trade-page { display: flex; flex-direction: column; gap: 0; }
.card-glass { background: var(--card-bg); border-radius: var(--radius); padding: 16px; box-shadow: var(--shadow-sm); }
.card-title { display: flex; align-items: center; gap: 8px; font-size: 14px; font-weight: 600; color: var(--text-primary); margin-bottom: 12px; }
.card-title .el-icon { color: var(--primary); }
.account-summary { display: flex; flex-direction: column; gap: 8px; }
.summary-row { display: flex; justify-content: space-between; font-size: 13px; color: var(--text-secondary); }
.summary-row b { color: var(--text-primary); }
.text-up { color: #ef4444; font-weight: 600; }
.text-down { color: #22c55e; font-weight: 600; }
</style>
