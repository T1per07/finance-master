<template>
  <div class="lhb-page">
    <!-- 统计卡片 -->
    <el-row :gutter="16" class="stat-row">
      <el-col :span="4">
        <div class="stat-card">
          <div class="stat-label">上榜股票</div>
          <div class="stat-value">{{ stats.total_stocks }}</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card up">
          <div class="stat-label">上涨家数</div>
          <div class="stat-value">{{ stats.up_stocks }}</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card down">
          <div class="stat-label">下跌家数</div>
          <div class="stat-value">{{ stats.down_stocks }}</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card">
          <div class="stat-label">总净买入额</div>
          <div class="stat-value" :class="stats.total_net_buy >= 0 ? 'text-up' : 'text-down'">{{ fmtNum(stats.total_net_buy) }}</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card">
          <div class="stat-label">总买入额</div>
          <div class="stat-value">{{ fmtNum(stats.total_buy_amount) }}</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card">
          <div class="stat-label">总卖出额</div>
          <div class="stat-value">{{ fmtNum(stats.total_sell_amount) }}</div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="16" style="margin-top: 16px">
      <!-- 龙虎榜列表 -->
      <el-col :span="16">
        <div class="card-glass">
          <div class="card-title">
            <el-icon><Trophy /></el-icon>
            <span>今日龙虎榜</span>
            <span class="title-hint">净买入额从高到低</span>
            <el-button size="small" style="margin-left: auto" @click="refresh" :loading="loading">刷新</el-button>
          </div>
          <el-table :data="dailyList" v-loading="loading" size="small" max-height="520" stripe
            @row-click="selectStock"
            highlight-current-row
          >
            <el-table-column prop="code" label="代码" width="90" />
            <el-table-column prop="name" label="名称" width="100" />
            <el-table-column prop="price_change" label="涨跌幅" width="90">
              <template #default="{ row }">
                <span :class="row.price_change >= 0 ? 'text-up' : 'text-down'">
                  {{ row.price_change >= 0 ? '+' : '' }}{{ row.price_change?.toFixed(2) }}%
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="net_buy" label="净买额" width="110" sortable="custom">
              <template #default="{ row }">
                <span :class="row.net_buy >= 0 ? 'text-up' : 'text-down'">{{ fmtNum(row.net_buy) }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="buy_amount" label="买入额" width="110">
              <template #default="{ row }">{{ fmtNum(row.buy_amount) }}</template>
            </el-table-column>
            <el-table-column prop="sell_amount" label="卖出额" width="110">
              <template #default="{ row }">{{ fmtNum(row.sell_amount) }}</template>
            </el-table-column>
            <el-table-column prop="amount" label="成交额" width="110">
              <template #default="{ row }">{{ fmtNum(row.amount) }}</template>
            </el-table-column>
            <el-table-column prop="turnover_rate" label="换手率" width="80">
              <template #default="{ row }">{{ row.turnover_rate ? row.turnover_rate.toFixed(2) + '%' : '-' }}</template>
            </el-table-column>
            <el-table-column prop="reason" label="上榜原因" min-width="160">
              <template #default="{ row }">
                <el-tooltip :content="row.reason_detail || row.reason" placement="top">
                  <span class="reason-text">{{ row.reason }}</span>
                </el-tooltip>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-col>

      <!-- 右侧：净买/净卖排行 + 个股详情 -->
      <el-col :span="8">
        <!-- 净买入TOP10 -->
        <div class="card-glass">
          <div class="card-title">
            <el-icon><Top /></el-icon>
            <span>净买入 TOP10</span>
          </div>
          <div class="rank-list">
            <div v-for="(item, idx) in stats.top_net_buy" :key="idx" class="rank-item up">
              <span class="rank-num">{{ idx + 1 }}</span>
              <span class="rank-name">{{ item.name }}</span>
              <span class="rank-val text-up">{{ fmtNum(item.net_buy) }}</span>
            </div>
          </div>
        </div>

        <!-- 净卖出TOP10 -->
        <div class="card-glass" style="margin-top: 12px">
          <div class="card-title">
            <el-icon><Bottom /></el-icon>
            <span>净卖出 TOP10</span>
          </div>
          <div class="rank-list">
            <div v-for="(item, idx) in stats.top_net_sell" :key="idx" class="rank-item down">
              <span class="rank-num">{{ idx + 1 }}</span>
              <span class="rank-name">{{ item.name }}</span>
              <span class="rank-val text-down">{{ fmtNum(item.net_buy) }}</span>
            </div>
          </div>
        </div>

        <!-- 选中个股营业部详情 -->
        <div class="card-glass" style="margin-top: 12px" v-if="selectedCode">
          <div class="card-title">
            <el-icon><Grid /></el-icon>
            <span>{{ selectedCode }} 营业部明细</span>
          </div>
          <div v-if="stockDetail.length > 0" class="detail-list">
            <div v-for="(item, idx) in stockDetail" :key="idx" class="detail-item">
              <div class="detail-header">
                <el-tag :type="item.broker_type === '机构专用' ? 'danger' : 'warning'" size="small">
                  {{ item.broker_type || '营业部' }}
                </el-tag>
                <span class="detail-date">{{ item.trade_date }}</span>
              </div>
              <div class="detail-broker">{{ item.broker_name }}</div>
              <div class="detail-nums">
                <span>买: <b class="text-up">{{ fmtNum(item.buy_value) }}</b></span>
                <span>卖: <b class="text-down">{{ fmtNum(item.sell_value) }}</b></span>
                <span>净: <b :class="item.net_value >= 0 ? 'text-up' : 'text-down'">{{ fmtNum(item.net_value) }}</b></span>
              </div>
            </div>
          </div>
          <el-empty v-else description="暂无该股票营业部明细" :image-size="50" />
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from "vue"
import { Trophy, Top, Bottom, Grid } from "@element-plus/icons-vue"
import { ElMessage } from "element-plus"
import { dragontigerApi } from "../api"
import type { DragonTigerItem, DragonTigerDetailItem } from "../types"

const dailyList = ref<DragonTigerItem[]>([])
const loading = ref(false)
const selectedCode = ref("")
const stockDetail = ref<DragonTigerDetailItem[]>([])
const stats = ref({
  total_stocks: 0, total_net_buy: 0, total_buy_amount: 0, total_sell_amount: 0,
  up_stocks: 0, down_stocks: 0, top_net_buy: [] as DragonTigerItem[], top_net_sell: [] as DragonTigerItem[]
})

const fmtNum = (v: number) => {
  if (v == null) return "-"
  const abs = Math.abs(v)
  const sign = v >= 0 ? "+" : ""
  if (abs >= 1e8) return sign + (abs / 1e8).toFixed(2) + "亿"
  if (abs >= 1e4) return sign + (abs / 10000).toFixed(0) + "万"
  return sign + abs.toFixed(0)
}

const refresh = async () => {
  loading.value = true
  try {
    const [dailyRes, statsRes] = await Promise.all([
      dragontigerApi.getDaily(),
      dragontigerApi.getStats()
    ])
    dailyList.value = dailyRes.data.data || []
    stats.value = statsRes.data
  } catch { ElMessage.error("刷新失败") }
  finally { loading.value = false }
}

const selectStock = async (row: DragonTigerItem) => {
  selectedCode.value = row.code
  try {
    const res = await dragontigerApi.getStockDetail(row.code, 5)
    stockDetail.value = res.data.data || []
  } catch { stockDetail.value = []; ElMessage.error("加载详情失败") }
}

onMounted(() => { refresh() })
</script>

<style scoped>
.lhb-page { display: flex; flex-direction: column; gap: 0; }

.stat-card {
  background: var(--card-bg);
  border-radius: var(--radius);
  padding: 16px;
  box-shadow: var(--shadow-sm);
  border-left: 4px solid var(--primary);
  text-align: center;
}
.stat-card.up { border-left-color: #ef4444; }
.stat-card.down { border-left-color: #22c55e; }
.stat-label { font-size: 12px; color: var(--text-secondary); margin-bottom: 4px; }
.stat-value { font-size: 22px; font-weight: 700; color: var(--text-primary); }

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
.title-hint { font-size: 11px; color: var(--text-muted); font-weight: 400; margin-left: 4px; }

.text-up { color: #ef4444; font-weight: 600; }
.text-down { color: #22c55e; font-weight: 600; }

.reason-text {
  display: inline-block;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.rank-list { max-height: 300px; overflow-y: auto; }
.rank-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 4px;
  border-bottom: 1px solid var(--border-color);
  font-size: 13px;
}
.rank-item:last-child { border-bottom: none; }
.rank-num {
  width: 24px;
  height: 24px;
  border-radius: 6px;
  background: rgba(30,58,95,0.08);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 700;
  color: var(--text-secondary);
  flex-shrink: 0;
}
.rank-name { flex: 1; color: var(--text-primary); font-weight: 500; }
.rank-val { font-weight: 600; font-size: 12px; }

.detail-list { max-height: 400px; overflow-y: auto; }
.detail-item {
  padding: 10px 0;
  border-bottom: 1px solid var(--border-color);
}
.detail-item:last-child { border-bottom: none; }
.detail-header { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; }
.detail-date { font-size: 11px; color: var(--text-muted); }
.detail-broker { font-size: 13px; color: var(--text-primary); margin-bottom: 4px; }
.detail-nums { display: flex; gap: 12px; font-size: 12px; color: var(--text-secondary); }
</style>
