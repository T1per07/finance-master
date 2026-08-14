import { createRouter, createWebHistory } from "vue-router"

const routes = [
  { path: "/", name: "Dashboard", component: () => import("../views/Dashboard.vue") },
  { path: "/market", name: "Market", component: () => import("../views/Market.vue") },
  { path: "/fundflow", name: "FundFlow", component: () => import("../views/FundFlow.vue") },
  { path: "/dragontiger", name: "DragonTiger", component: () => import("../views/DragonTiger.vue") },
  { path: "/screener", name: "Screener", component: () => import("../views/Screener.vue") },
  { path: "/backtest", name: "Backtest", component: () => import("../views/Backtest.vue") },
  { path: "/quant", name: "Quant", component: () => import("../views/Quant.vue") },
  { path: "/papertrade", name: "PaperTrade", component: () => import("../views/PaperTrade.vue") },
  { path: "/fundmanager", name: "FundManager", component: () => import("../views/FundManager.vue") },
  { path: "/marketdata", name: "MarketData", component: () => import("../views/MarketData.vue") },
  { path: "/riskcontrol", name: "RiskControl", component: () => import("../views/RiskControl.vue") },
  { path: "/advanced", name: "AdvancedAnalysis", component: () => import("../views/AdvancedAnalysis.vue") },
  { path: "/portfolio", name: "Portfolio", component: () => import("../views/Portfolio.vue") },
  { path: "/analysis", name: "Analysis", component: () => import("../views/Analysis.vue") },
  { path: "/alerts", name: "Alerts", component: () => import("../views/Alerts.vue") },
  { path: "/ai", name: "AIAnalysis", component: () => import("../views/AIAnalysis.vue") },
  { path: "/settings", name: "Settings", component: () => import("../views/Settings.vue") },
  { path: "/test", name: "Test", component: () => import("../views/Test.vue") }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
