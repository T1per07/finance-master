import { onUnmounted, type Ref } from 'vue'
import * as echarts from 'echarts'

export function useECharts(containerRef: Ref<HTMLElement | null>) {
  let instance: echarts.ECharts | null = null
  let resizeHandler: (() => void) | null = null

  function initChart(): echarts.ECharts | null {
    if (!containerRef.value) return null
    dispose()
    instance = echarts.init(containerRef.value)
    resizeHandler = () => instance?.resize()
    window.addEventListener('resize', resizeHandler)
    return instance
  }

  function getInstance() { return instance }

  function dispose() {
    if (resizeHandler) {
      window.removeEventListener('resize', resizeHandler)
      resizeHandler = null
    }
    instance?.dispose()
    instance = null
  }

  onUnmounted(dispose)

  return { initChart, getInstance, dispose }
}
