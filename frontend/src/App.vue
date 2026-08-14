<template>
  <div id="app">
    <el-container class="app-container">
      <!-- 侧边栏 -->
      <el-aside :width="isCollapsed ? '64px' : '220px'" class="app-aside">
        <div class="logo-section" @click="$router.push('/')">
          <img src="/logo.jpg" alt="财智通" class="logo-img" />
          <span v-show="!isCollapsed" class="logo-text">财智通</span>
        </div>
        <el-menu
          :default-active="activeMenu"
          :collapse="isCollapsed"
          :router="true"
          class="side-menu"
          background-color="transparent"
          text-color="rgba(255,255,255,0.7)"
          active-text-color="#fff"
        >
          <el-menu-item index="/">
            <el-icon><Odometer /></el-icon>
            <template #title>总览仪表盘</template>
          </el-menu-item>
          <el-menu-item index="/market">
            <el-icon><TrendCharts /></el-icon>
            <template #title>全市场行情</template>
          </el-menu-item>
          <el-menu-item index="/portfolio">
            <el-icon><Coin /></el-icon>
            <template #title>我的持仓</template>
          </el-menu-item>
          <el-menu-item index="/analysis">
            <el-icon><DataAnalysis /></el-icon>
            <template #title>金融分析</template>
          </el-menu-item>
          <el-menu-item index="/backtest">
            <el-icon><Histogram /></el-icon>
            <template #title>策略回测</template>
          </el-menu-item>
          <el-menu-item index="/quant">
            <el-icon><Cpu /></el-icon>
            <template #title>量化交易</template>
          </el-menu-item>
          <el-menu-item index="/screener">
            <el-icon><Filter /></el-icon>
            <template #title>条件选股</template>
          </el-menu-item>
          <el-menu-item index="/papertrade">
            <el-icon><Sell /></el-icon>
            <template #title>模拟交易</template>
          </el-menu-item>
          <el-menu-item index="/fundmanager">
            <el-icon><Aim /></el-icon>
            <template #title>AI基金经理</template>
          </el-menu-item>
          <el-menu-item index="/fundflow">
            <el-icon><Money /></el-icon>
            <template #title>资金流向</template>
          </el-menu-item>
          <el-menu-item index="/dragontiger">
            <el-icon><Trophy /></el-icon>
            <template #title>龙虎榜</template>
          </el-menu-item>
          <el-menu-item index="/marketdata">
            <el-icon><Collection /></el-icon>
            <template #title>数据中心</template>
          </el-menu-item>
          <el-menu-item index="/riskcontrol">
            <el-icon><Lock /></el-icon>
            <template #title>风控系统</template>
          </el-menu-item>
          <el-menu-item index="/advanced">
            <el-icon><Monitor /></el-icon>
            <template #title>高级分析</template>
          </el-menu-item>
          <el-menu-item index="/alerts">
            <el-icon><Warning /></el-icon>
            <template #title>风险预警</template>
          </el-menu-item>
          <el-menu-item index="/ai">
            <el-icon><MagicStick /></el-icon>
            <template #title>AI分析</template>
          </el-menu-item>
          <el-menu-item index="/settings">
            <el-icon><Setting /></el-icon>
            <template #title>定时任务</template>
          </el-menu-item>
        </el-menu>
        <div class="collapse-btn" @click="isCollapsed = !isCollapsed">
          <el-icon><Fold v-if="!isCollapsed" /><Expand v-else /></el-icon>
        </div>
      </el-aside>

      <!-- 主内容区 -->
      <el-container class="main-container">
        <el-header class="app-header">
          <div class="header-left">
            <h2 class="page-title">{{ pageTitle }}</h2>
          </div>
          <div class="header-right">
            <div class="header-time">{{ currentTime }}</div>
            <el-tag :type="systemOnline ? 'success' : 'danger'" size="small" effect="dark">
              {{ systemOnline ? '系统运行中' : '连接断开' }}
            </el-tag>
          </div>
        </el-header>
        <el-main class="app-main">
          <router-view v-slot="{ Component }">
            <transition name="fade" mode="out-in">
              <component :is="Component" />
            </transition>
          </router-view>
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from "vue"
import { useRoute } from "vue-router"
import { Odometer, DataAnalysis, Warning, Fold, Expand, Setting, MagicStick, TrendCharts, Coin, Money, Trophy, Filter, Histogram, Sell, Aim, Collection, Lock, Monitor, Cpu } from "@element-plus/icons-vue"

const route = useRoute()
const isCollapsed = ref(false)
const currentTime = ref("")
const systemOnline = ref(false)

const activeMenu = computed(() => route.path)
const pageTitle = computed(() => {
  const map: Record<string, string> = {
    "/": "总览仪表盘",
    "/market": "全市场行情",
    "/portfolio": "我的持仓",
    "/analysis": "金融分析中心",
    "/alerts": "风险预警中心",
    "/fundflow": "资金流向分析",
    "/backtest": "策略回测",
    "/quant": "量化交易",
    "/screener": "多因子选股",
    "/papertrade": "模拟交易",
    "/fundmanager": "AI基金经理",
    "/marketdata": "数据中心",
    "/riskcontrol": "风控系统",
    "/advanced": "高级分析工具",
    "/dragontiger": "龙虎榜数据",
    "/ai": "AI智能分析",
    "/settings": "定时任务管理"
  }
  return map[route.path] || "财智通"
})

let timer: ReturnType<typeof setInterval>
let healthTimer: ReturnType<typeof setInterval>

async function checkHealth() {
  try {
    await fetch('/health', { signal: AbortSignal.timeout(3000) })
    systemOnline.value = true
  } catch {
    systemOnline.value = false
  }
}

onMounted(() => {
  const updateTime = () => {
    const now = new Date()
    currentTime.value = now.toLocaleString("zh-CN", {
      year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", second: "2-digit"
    })
  }
  updateTime()
  timer = setInterval(updateTime, 1000)
  checkHealth()
  healthTimer = setInterval(checkHealth, 30000)
})
onUnmounted(() => {
  clearInterval(timer)
  clearInterval(healthTimer)
})
</script>

<style>
/* ========== 财智通企业级金融终端全局样式 ========== */
:root {
  --primary: #1e3a5f;
  --primary-light: #2d5a8e;
  --primary-dark: #152a47;
  --accent: #3b82f6;
  --sidebar-bg: linear-gradient(180deg, #0f1f33 0%, #1a3350 40%, #1e3a5f 100%);
  --header-bg: rgba(255,255,255,0.8);
  --main-bg: linear-gradient(135deg, #f0f4f8 0%, #e2e8f0 50%, #f8fafc 100%);
  --card-bg: rgba(255,255,255,0.7);
  --glass-bg: rgba(255,255,255,0.55);
  --glass-border: rgba(255,255,255,0.5);
  --text-primary: #1e293b;
  --text-secondary: #64748b;
  --text-muted: #94a3b8;
  --border-color: rgba(226,232,240,0.8);
  --up-color: #ef4444;
  --down-color: #22c55e;
  --shadow-sm: 0 1px 3px rgba(15,31,51,0.06);
  --shadow-md: 0 4px 16px rgba(15,31,51,0.08), 0 2px 6px rgba(15,31,51,0.04);
  --shadow-lg: 0 8px 32px rgba(15,31,51,0.1), 0 4px 12px rgba(15,31,51,0.06);
  --radius: 12px;
  --radius-sm: 8px;
  --blur-amount: 12px;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei", "PingFang SC", sans-serif;
  background: var(--main-bg);
  color: var(--text-primary);
  -webkit-font-smoothing: antialiased;
}

/* 滚动条 */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(30,58,95,0.2); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: rgba(30,58,95,0.35); }

/* Element Plus 全局覆盖 - 金融级设计语言 */
.el-card {
  border: 1px solid var(--glass-border) !important;
  border-radius: var(--radius) !important;
  background: var(--card-bg) !important;
  backdrop-filter: blur(var(--blur-amount)) !important;
  -webkit-backdrop-filter: blur(var(--blur-amount)) !important;
  box-shadow: var(--shadow-sm) !important;
  transition: box-shadow 0.3s ease, transform 0.2s ease !important;
}
.el-card:hover {
  box-shadow: var(--shadow-md) !important;
  transform: translateY(-1px);
}
.el-card__header {
  border-bottom: 1px solid rgba(30,58,95,0.08) !important;
  font-weight: 600 !important;
  color: var(--text-primary) !important;
  background: rgba(30,58,95,0.03);
}

/* 按钮 */
.el-button--primary {
  background: linear-gradient(135deg, var(--primary) 0%, var(--primary-light) 100%) !important;
  border-color: transparent !important;
  box-shadow: 0 2px 8px rgba(30,58,95,0.3) !important;
}
.el-button--primary:hover {
  background: linear-gradient(135deg, var(--primary-light) 0%, #3d7ab8 100%) !important;
  box-shadow: 0 4px 14px rgba(30,58,95,0.4) !important;
  transform: translateY(-1px);
}
.el-button--success {
  background: linear-gradient(135deg, #059669 0%, #10b981 100%) !important;
  border-color: transparent !important;
}
.el-button--danger {
  background: linear-gradient(135deg, #dc2626 0%, #ef4444 100%) !important;
  border-color: transparent !important;
}

/* 输入框 */
.el-input__wrapper {
  border-radius: var(--radius-sm) !important;
  box-shadow: 0 1px 2px rgba(0,0,0,0.04) !important;
}
.el-input__wrapper:hover { box-shadow: 0 2px 8px rgba(30,58,95,0.1) !important; }

/* 表格 */
.el-table {
  --el-table-bg-color: transparent !important;
  --el-table-tr-bg-color: transparent !important;
  --el-table-header-bg-color: var(--primary) !important;
  --el-table-header-text-color: #ffffff !important;
  --el-table-row-hover-bg-color: rgba(30,58,95,0.06) !important;
}
.el-table th.el-table__cell {
  background: var(--primary) !important;
  color: #fff !important;
  font-weight: 600 !important;
  border-bottom: 2px solid rgba(255,255,255,0.1) !important;
}

/* 菜单 */
.el-menu {
  border-right: none !important;
}

/* Tag */
.el-tag--dark { border: none !important; }

/* 弹窗 */
.el-dialog {
  border-radius: 16px !important;
  background: rgba(255,255,255,0.92) !important;
  backdrop-filter: blur(20px) !important;
  -webkit-backdrop-filter: blur(20px) !important;
  border: 1px solid rgba(255,255,255,0.5) !important;
  box-shadow: var(--shadow-lg) !important;
}
.el-message-box {
  border-radius: 16px !important;
  background: rgba(255,255,255,0.92) !important;
  backdrop-filter: blur(20px) !important;
  -webkit-backdrop-filter: blur(20px) !important;
}

/* Select下拉 */
.el-select-dropdown {
  border-radius: 10px !important;
  background: rgba(255,255,255,0.92) !important;
  backdrop-filter: blur(16px) !important;
  -webkit-backdrop-filter: blur(16px) !important;
  border: 1px solid rgba(255,255,255,0.4) !important;
}
</style>

<style scoped>
.app-container {
  height: 100vh;
  overflow: hidden;
}

/* 侧边栏 - 金融终端深海蓝 */
.app-aside {
  background: var(--sidebar-bg);
  display: flex;
  flex-direction: column;
  transition: width 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
  position: relative;
  z-index: 10;
  box-shadow: 2px 0 24px rgba(15,31,51,0.3);
}

.logo-section {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 20px 16px;
  cursor: pointer;
  border-bottom: 1px solid rgba(255,255,255,0.08);
  transition: background 0.2s;
}
.logo-section:hover { background: rgba(255,255,255,0.04); }
.logo-img {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  object-fit: cover;
  flex-shrink: 0;
  box-shadow: 0 2px 8px rgba(0,0,0,0.3);
}
.logo-text {
  font-size: 20px;
  font-weight: 700;
  color: #fff;
  white-space: nowrap;
  letter-spacing: 3px;
  text-shadow: 0 1px 2px rgba(0,0,0,0.2);
}

.side-menu {
  flex: 1;
  padding: 8px 0;
  border-right: none !important;
  overflow-y: auto;
}
.side-menu :deep(.el-menu-item) {
  margin: 3px 8px;
  border-radius: 8px;
  height: 46px;
  line-height: 46px;
  font-size: 13px;
  transition: all 0.2s ease;
}
.side-menu :deep(.el-menu-item:hover) {
  background: rgba(255,255,255,0.1) !important;
}
.side-menu :deep(.el-menu-item.is-active) {
  background: rgba(255,255,255,0.18) !important;
  font-weight: 600;
  box-shadow: 0 2px 8px rgba(0,0,0,0.2);
}
.side-menu :deep(.el-menu-item .el-icon) {
  font-size: 20px;
}

.collapse-btn {
  padding: 16px;
  text-align: center;
  color: rgba(255,255,255,0.4);
  cursor: pointer;
  border-top: 1px solid rgba(255,255,255,0.08);
  transition: all 0.2s;
}
.collapse-btn:hover {
  color: rgba(255,255,255,0.9);
  background: rgba(255,255,255,0.04);
}

/* 主内容区 */
.main-container {
  flex-direction: column;
  overflow: hidden;
}

.app-header {
  background: rgba(255,255,255,0.75);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 28px;
  height: 60px;
  border-bottom: 1px solid rgba(30,58,95,0.08);
  box-shadow: 0 1px 8px rgba(15,31,51,0.06);
  z-index: 5;
}
.page-title {
  font-size: 18px;
  font-weight: 700;
  color: var(--primary);
  letter-spacing: 1px;
}
.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}
.header-time {
  font-size: 13px;
  color: var(--text-secondary);
  font-variant-numeric: tabular-nums;
  font-family: "SF Mono", "Fira Code", "Consolas", monospace;
}

.app-main {
  background: var(--main-bg);
  overflow-y: auto;
  padding: 20px 24px;
}

/* 页面切换动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.25s ease, transform 0.25s ease;
}
.fade-enter-from {
  opacity: 0;
  transform: translateY(10px);
}
.fade-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}
</style>
