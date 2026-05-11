<template>
  <div class="market-page">
    <!-- 指数仪表盘 -->
    <div class="indices-strip">
      <div v-for="idx in indices" :key="idx.code" class="index-card" :class="idx.change >= 0 ? 'up' : 'down'">
        <div class="idx-name">{{ idx.name }}</div>
        <div class="idx-price">{{ formatNum(idx.price) }}</div>
        <div class="idx-change">
          <span class="change-val">{{ idx.change >= 0 ? '+' : '' }}{{ idx.change?.toFixed(2) }}%</span>
        </div>
      </div>
      <div v-if="indices.length === 0" class="index-loading">
        <el-icon class="is-loading"><Loading /></el-icon> 加载指数...
      </div>
    </div>

    <!-- 工具栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <el-radio-group v-model="filterBoard" size="small" @change="onFilterChange">
          <el-radio-button value="">全部</el-radio-button>
          <el-radio-button v-for="b in boards" :key="b.key" :value="b.key">{{ b.name }}</el-radio-button>
        </el-radio-group>
        <el-input
          v-model="searchKeyword"
          placeholder="搜索代码或名称..."
          size="small"
          clearable
          style="width: 220px; margin-left: 12px"
          @input="onSearchInput"
          @clear="onSearchClear"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
      </div>
      <div class="toolbar-right">
        <el-select v-model="sortBy" size="small" style="width: 100px" @change="fetchStocks">
          <el-option label="涨跌幅" value="change" />
          <el-option label="最新价" value="price" />
          <el-option label="成交量" value="volume" />
          <el-option label="名称" value="name" />
        </el-select>
        <el-button size="small" :icon="sortOrder === 'desc' ? 'SortDown' : 'SortUp'" @click="toggleSort" />
        <el-button size="small" :icon="'Refresh'" @click="fetchStocks" :loading="loading" />
      </div>
    </div>

    <!-- 市场概览统计 -->
    <div class="market-stats">
      <el-tag type="success" effect="dark" size="small">涨 {{ upCount }} 家</el-tag>
      <el-tag type="danger" effect="dark" size="small">跌 {{ downCount }} 家</el-tag>
      <el-tag type="info" effect="dark" size="small">平 {{ flatCount }} 家</el-tag>
      <span class="total-hint">共 {{ total }} 只 · 第 {{ page }} / {{ totalPages }} 页</span>
    </div>

    <!-- 股票列表 -->
    <div class="stock-table-wrapper">
      <el-table
        :data="stocks"
        v-loading="loading"
        stripe
        size="small"
        height="calc(100vh - 340px)"
        @row-click="goDetail"
        style="cursor: pointer"
        :header-cell-style="{ background: '#1e3a5f', color: '#fff', fontWeight: 600 }"
      >
        <el-table-column prop="code" label="代码" width="100" fixed />
        <el-table-column prop="name" label="名称" width="120" fixed />
        <el-table-column prop="price" label="最新价" width="100" sortable="custom">
          <template #default="{ row }">{{ formatNum(row.price) }}</template>
        </el-table-column>
        <el-table-column prop="change" label="涨跌幅" width="100" sortable="custom">
          <template #default="{ row }">
            <span :class="row.change >= 0 ? 'text-up' : 'text-down'">
              {{ row.change >= 0 ? '+' : '' }}{{ row.change?.toFixed(2) }}%
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="volume" label="成交量(手)" width="120" sortable="custom">
          <template #default="{ row }">{{ formatVol(row.volume) }}</template>
        </el-table-column>
        <el-table-column prop="amount" label="成交额" width="120">
          <template #default="{ row }">{{ formatAmt(row.amount) }}</template>
        </el-table-column>
        <el-table-column prop="high" label="最高" width="90">
          <template #default="{ row }">{{ formatNum(row.high) }}</template>
        </el-table-column>
        <el-table-column prop="low" label="最低" width="90">
          <template #default="{ row }">{{ formatNum(row.low) }}</template>
        </el-table-column>
        <el-table-column prop="turnover" label="换手率" width="90">
          <template #default="{ row }">{{ row.turnover ? row.turnover.toFixed(2) + '%' : '-' }}</template>
        </el-table-column>
        <el-table-column prop="pe" label="市盈率" width="90">
          <template #default="{ row }">{{ row.pe ? row.pe.toFixed(1) : '-' }}</template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 分页 -->
    <div class="pagination-bar">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :page-sizes="[20, 50, 100, 200]"
        :total="total"
        layout="total, sizes, prev, pager, next, jumper"
        small
        @size-change="fetchStocks"
        @current-change="fetchStocks"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from "vue"
import { useRouter } from "vue-router"
import { Search, Loading, Refresh, SortDown, SortUp } from "@element-plus/icons-vue"
import { ElMessage } from "element-plus"
import { marketApi, holdingsApi } from "../api/index"
import type { MarketIndex, MarketStock, BoardInfo } from "../types/index"

const router = useRouter()

const indices = ref<MarketIndex[]>([])
const boards = ref<BoardInfo[]>([])
const stocks = ref<MarketStock[]>([])
const loading = ref(false)
const filterBoard = ref("")
const searchKeyword = ref("")
const sortBy = ref("change")
const sortOrder = ref("desc")
const page = ref(1)
const pageSize = ref(50)
const total = ref(0)
const upCount = ref(0)
const downCount = ref(0)
const flatCount = ref(0)

let searchTimer: ReturnType<typeof setTimeout> | null = null

const totalPages = ref(1)

const fetchIndices = async () => {
  try {
    const res = await marketApi.getIndices()
    indices.value = res.data.data || []
  } catch { ElMessage.error("加载指数数据失败") }
}

const fetchBoards = async () => {
  try {
    const res = await marketApi.getBoards()
    boards.value = res.data.boards || []
  } catch { ElMessage.error("加载板块数据失败") }
}

const fetchStocks = async () => {
  loading.value = true
  try {
    const res = await marketApi.getStocks({
      board: filterBoard.value || undefined,
      keyword: searchKeyword.value || undefined,
      sort_by: sortBy.value,
      sort_order: sortOrder.value,
      page: page.value,
      page_size: pageSize.value
    })
    const d = res.data
    stocks.value = d.data || []
    total.value = d.total || 0
    upCount.value = d.up_count || 0
    downCount.value = d.down_count || 0
    flatCount.value = d.flat_count || 0
    totalPages.value = Math.ceil(total.value / pageSize.value)
  } catch {
    ElMessage.error("获取行情失败")
  } finally { loading.value = false }
}

const onFilterChange = () => { page.value = 1; fetchStocks() }

const onSearchInput = () => {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => { page.value = 1; fetchStocks() }, 300)
}

const onSearchClear = () => { page.value = 1; fetchStocks() }

const toggleSort = () => {
  sortOrder.value = sortOrder.value === "desc" ? "asc" : "desc"
  fetchStocks()
}

const goDetail = (row: MarketStock) => {
  router.push({ path: "/analysis", query: { code: row.code, name: row.name } })
}

const formatNum = (v: number) => (v != null ? v.toFixed(2) : "-")
const formatVol = (v: number) => (v != null ? (v / 10000).toFixed(1) + "万" : "-")
const formatAmt = (v: number) => {
  if (v == null) return "-"
  if (v >= 1e8) return (v / 1e8).toFixed(2) + "亿"
  return (v / 10000).toFixed(1) + "万"
}

onMounted(() => {
  fetchIndices()
  fetchBoards()
  fetchStocks()
})
</script>

<style scoped>
.market-page {
  display: flex;
  flex-direction: column;
  gap: 12px;
  height: calc(100vh - 100px);
}

/* 指数条 */
.indices-strip {
  display: flex;
  gap: 12px;
  overflow-x: auto;
  padding-bottom: 4px;
}
.index-card {
  flex: 1;
  min-width: 140px;
  padding: 12px 16px;
  border-radius: 10px;
  background: rgba(255,255,255,0.7);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid rgba(255,255,255,0.5);
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
  transition: transform 0.2s;
}
.index-card:hover { transform: translateY(-2px); }
.index-card.up { border-left: 3px solid #ef4444; }
.index-card.down { border-left: 3px solid #22c55e; }
.idx-name { font-size: 12px; color: #64748b; margin-bottom: 4px; }
.idx-price { font-size: 18px; font-weight: 700; color: #1e293b; }
.idx-change { font-size: 13px; margin-top: 2px; }
.index-card.up .change-val { color: #ef4444; }
.index-card.down .change-val { color: #22c55e; }

/* 工具栏 */
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 16px;
  background: rgba(255,255,255,0.65);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border-radius: 10px;
  border: 1px solid rgba(255,255,255,0.4);
}
.toolbar-left, .toolbar-right { display: flex; align-items: center; gap: 8px; }

/* 统计 */
.market-stats {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 4px;
}
.total-hint { font-size: 12px; color: #94a3b8; margin-left: auto; }

/* 表格 */
.stock-table-wrapper {
  flex: 1;
  overflow: hidden;
  border-radius: 10px;
  background: rgba(255,255,255,0.65);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border: 1px solid rgba(255,255,255,0.4);
}
.stock-table-wrapper :deep(.el-table) { background: transparent; }
.stock-table-wrapper :deep(.el-table tr) { background: transparent; }
.stock-table-wrapper :deep(.el-table__body tr:hover > td) { background: rgba(30,58,95,0.08) !important; }

.text-up { color: #ef4444; font-weight: 600; }
.text-down { color: #22c55e; font-weight: 600; }

/* 分页 */
.pagination-bar {
  display: flex;
  justify-content: flex-end;
  padding: 8px 0;
}
</style>
