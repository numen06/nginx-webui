<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import {
  Activity,
  AlertTriangle,
  BarChart3,
  ChartPie,
  ChevronRight,
  Cpu,
  Database,
  HardDrive,
  Network,
  RefreshCw,
  ScanSearch,
  Server,
  ShieldCheck,
  TriangleAlert,
} from 'lucide-vue-next'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { apiErrorMessage } from '@/api'
import { configApi, type NginxStatusResponse } from '@/api/config'
import {
  statisticsApi,
  type AnalysisTaskStatusResponse,
  type AttackRecord,
  type StatisticsSummary,
  type TopIp,
  type TopPath,
  type TrendData,
} from '@/api/statistics'
import { systemApi, type SystemResourcesResponse } from '@/api/system'
import { ElMessage } from '@/lib/feedback'
import { formatDateTime } from '@/utils/date'
import { formatFileSize } from '@/utils/format'

type TimeRange = 1 | 24 | 168

const EMPTY_SUMMARY: StatisticsSummary = {
  total_requests: 0,
  success_requests: 0,
  error_requests: 0,
  error_rate: 0,
  attack_count: 0,
  error_log_count: 0,
}

const EMPTY_RESOURCES: SystemResourcesResponse = {
  success: false,
  cpu: {},
  memory: {},
  disk: {},
  network: {},
  system: {},
}

const nginxStatus = ref<NginxStatusResponse>({ running: false })
const taskStatus = ref<AnalysisTaskStatusResponse>({ success: false, status: 'unknown', is_running: false })
const resources = ref<SystemResourcesResponse>(EMPTY_RESOURCES)
const summary = ref<StatisticsSummary>({ ...EMPTY_SUMMARY })
const trend = ref<TrendData>({ hours: [], counts: [] })
const statusDistribution = ref<Record<string, number>>({})
const topIps = ref<TopIp[]>([])
const topPaths = ref<TopPath[]>([])
const attacks = ref<AttackRecord[]>([])
const timeRange = ref<TimeRange>(1)
const loading = ref(true)
const statisticsLoading = ref(false)
const refreshing = ref(false)
const pageError = ref('')
const lastUpdatedAt = ref<Date | null>(null)
const lastAnalyzeAt = ref(0)
let refreshTimer: ReturnType<typeof setInterval> | null = null
let analyzeTimer: ReturnType<typeof setTimeout> | null = null

const numberFormatter = new Intl.NumberFormat('zh-CN', {
  notation: 'compact',
  maximumFractionDigits: 1,
})

const analysisState = computed(() => {
  switch (taskStatus.value.status) {
    case 'analyzing': return { text: '分析中', variant: 'secondary' as const }
    case 'ready': return { text: '正常', variant: 'default' as const }
    case 'failed': return { text: '失败', variant: 'destructive' as const }
    case 'not_ready': return { text: '未就绪', variant: 'outline' as const }
    default: return { text: '未知', variant: 'secondary' as const }
  }
})

const successRate = computed(() => summary.value.total_requests
  ? (summary.value.success_requests / summary.value.total_requests) * 100
  : 0)

const ranges = [
  { value: 1, label: '1 小时' },
  { value: 24, label: '24 小时' },
  { value: 168, label: '7 天' },
] as const

const engine = computed(() => 'engine' in nginxStatus.value && nginxStatus.value.engine === 'tengine' ? 'Tengine' : 'Nginx')
const hasTrendData = computed(() => trend.value.hours.length > 0 && trend.value.counts.length > 0)
const palette = getComputedStyle(document.documentElement)
const color = (name: string) => palette.getPropertyValue('--' + name).trim()
const tooltip = {
  backgroundColor: color('popover'),
  borderColor: color('input'),
  textStyle: { color: color('foreground') },
  confine: true,
}
const trendChartOption = computed(() => ({
  animationDuration: 300,
  tooltip: { ...tooltip, trigger: 'axis' },
  grid: { left: 4, right: 20, top: 15, bottom: 4, containLabel: true },
  xAxis: {
    type: 'category',
    boundaryGap: false,
    data: trend.value.hours,
    axisLabel: {
      color: color('muted-foreground'), margin: 15, hideOverlap: true,
      formatter: (value: string) => timeRange.value === 168 ? value.slice(5, 16) : value.slice(-5),
    },
    axisTick: { show: false },
    axisLine: { lineStyle: { color: color('border') } },
  },
  yAxis: {
    type: 'value',
    minInterval: 1,
    axisLabel: { color: color('muted-foreground'), formatter: compactNumber },
    splitLine: { lineStyle: { color: color('border'), type: 'dashed' } },
  },
  series: [{
    name: '请求数',
    type: 'line',
    smooth: 0.25,
    showSymbol: trend.value.counts.length < 3,
    symbol: 'circle',
    symbolSize: 7,
    data: trend.value.counts,
    lineStyle: { width: 2.5 },
    itemStyle: { color: color('primary') },
    areaStyle: {
      color: {
        type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
        colorStops: [{ offset: 0, color: color('primary') + '66' }, { offset: 1, color: color('primary') + '02' }],
      },
    },
  }],
}))

const statusItems = computed(() => {
  const colors: Record<string, string> = { '2': 'primary', '3': 'chart-2', '4': 'chart-3', '5': 'chart-5' }
  return Object.entries(statusDistribution.value)
    .filter(([, count]) => count > 0)
    .map(([code, count]) => ({
      name: 'HTTP ' + code,
      value: Number(count),
      itemStyle: { color: color(colors[code[0]] || 'chart-4') },
    }))
    .sort((a, b) => b.value - a.value)
})

const statusTotal = computed(() => statusItems.value.reduce((sum, item) => sum + item.value, 0))
const statusChartOption = computed(() => ({
  tooltip: { ...tooltip, trigger: 'item', formatter: '{b}<br/>{c} 次（{d}%）' },
  series: [{
    type: 'pie',
    radius: ['73%', '92%'],
    label: { show: false },
    itemStyle: { borderWidth: 2, borderColor: color('card'), borderRadius: 4 },
    data: statusItems.value,
  }],
}))

const metrics = computed(() => [
  { label: '总请求数', value: summary.value.total_requests, note: ranges.find(r => r.value === timeRange.value)?.label + '内', icon: Activity, tone: 'text-blue-400 bg-blue-400/10' },
  { label: '成功请求', value: summary.value.success_requests, note: '成功率 ' + successRate.value.toFixed(1) + '%', icon: ShieldCheck, tone: 'text-primary bg-primary/10' },
  { label: '错误请求', value: summary.value.error_requests, note: '错误率 ' + summary.value.error_rate.toFixed(1) + '%', icon: TriangleAlert, tone: 'text-amber-400 bg-amber-400/10' },
  { label: '攻击检测', value: summary.value.attack_count, note: '错误日志 ' + compactNumber(summary.value.error_log_count), icon: ScanSearch, tone: 'text-rose-400 bg-rose-400/10' },
])

const usage = computed(() => {
  const { cpu, memory, disk } = resources.value
  return [
    { label: 'CPU 使用率', icon: Cpu, percent: cpu.percent, detail: cpu.count?.logical ? cpu.count.logical + ' 个逻辑核心' : '—' },
    { label: '内存使用', icon: Database, percent: memory.percent, detail: formatFileSize(memory.used) + ' / ' + formatFileSize(memory.total) },
    { label: '磁盘使用', icon: HardDrive, percent: disk.root?.percent, detail: formatFileSize(disk.root?.used) + ' / ' + formatFileSize(disk.root?.total) },
  ]
})

function compactNumber(value: number | null | undefined): string {
  return numberFormatter.format(Number(value || 0))
}

function percent(value: number | null | undefined): number {
  return Math.min(100, Math.max(0, Number(value || 0)))
}

async function loadStatusAndResources() {
  const [statusResult, taskResult, resourcesResult] = await Promise.allSettled([
    configApi.getStatus(),
    statisticsApi.getTaskStatus(),
    systemApi.getResources(),
  ])

  if (statusResult.status === 'fulfilled') nginxStatus.value = statusResult.value
  if (taskResult.status === 'fulfilled' && taskResult.value.success) taskStatus.value = taskResult.value
  if (resourcesResult.status === 'fulfilled' && resourcesResult.value.success) {
    resources.value = { ...EMPTY_RESOURCES, ...resourcesResult.value }
  }

  const failures = [statusResult, taskResult, resourcesResult].filter(result => result.status === 'rejected')
  if (failures.length === 3) throw (failures[0] as PromiseRejectedResult).reason
}

async function loadStatistics() {
  if (statisticsLoading.value) return
  statisticsLoading.value = true
  try {
    const [summaryResult, trendResult, statusResult, ipsResult, pathsResult, attacksResult] = await Promise.allSettled([
      statisticsApi.getSummary(timeRange.value),
      statisticsApi.getTrend(timeRange.value),
      statisticsApi.getStatusDistribution(timeRange.value),
      statisticsApi.getTopIPs(timeRange.value, 10),
      statisticsApi.getTopPaths(timeRange.value, 10),
      statisticsApi.getAttacks(timeRange.value, 50),
    ])

    summary.value = summaryResult.status === 'fulfilled' && summaryResult.value.success
      ? summaryResult.value.summary || { ...EMPTY_SUMMARY }
      : { ...EMPTY_SUMMARY }
    trend.value = trendResult.status === 'fulfilled' && trendResult.value.hourly_trend
      ? trendResult.value.hourly_trend
      : { hours: [], counts: [] }
    statusDistribution.value = statusResult.status === 'fulfilled' && statusResult.value.status_distribution
      ? statusResult.value.status_distribution
      : {}
    topIps.value = ipsResult.status === 'fulfilled' ? ipsResult.value.top_ips ?? [] : []
    topPaths.value = pathsResult.status === 'fulfilled' ? pathsResult.value.top_paths ?? [] : []
    attacks.value = attacksResult.status === 'fulfilled' ? attacksResult.value.attacks ?? [] : []
  } finally {
    statisticsLoading.value = false
  }
}

async function refreshAll(showFeedback = false) {
  if (refreshing.value) return
  refreshing.value = true
  pageError.value = ''
  try {
    await Promise.all([loadStatusAndResources(), loadStatistics()])
    lastUpdatedAt.value = new Date()
    if (showFeedback) ElMessage.success('仪表盘数据已刷新')
  } catch (error) {
    pageError.value = apiErrorMessage(error, '仪表盘数据加载失败')
    if (showFeedback) ElMessage.error(pageError.value)
  } finally {
    loading.value = false
    refreshing.value = false
  }
}

async function changeRange(range: TimeRange) {
  if (statisticsLoading.value || timeRange.value === range) return
  timeRange.value = range
  await loadStatistics()
  lastUpdatedAt.value = new Date()
}

async function triggerAnalyze(full: boolean) {
  if (taskStatus.value.is_running) {
    ElMessage.info('分析任务正在运行中')
    return
  }
  if (!full && Date.now() - lastAnalyzeAt.value < 10_000) {
    ElMessage.warning('操作过于频繁，请稍后再试')
    return
  }

  lastAnalyzeAt.value = Date.now()
  taskStatus.value = { ...taskStatus.value, is_running: true, status: 'analyzing', analyzed_lines: 0 }
  try {
    const response = await statisticsApi.triggerAnalyze(full)
    if (!response.success) {
      ElMessage.warning(response.message || '分析任务未启动')
      await loadStatusAndResources()
      return
    }
    ElMessage.success(response.message || `${full ? '全量' : '增量'}分析已启动`)
    if (analyzeTimer) clearTimeout(analyzeTimer)
    analyzeTimer = setTimeout(() => void refreshAll(), full ? 5000 : 3000)
  } catch (error) {
    taskStatus.value = { ...taskStatus.value, is_running: false, status: 'failed' }
    ElMessage.error(apiErrorMessage(error, '启动分析失败'))
  }
}

function refreshWhenVisible() {
  if (!document.hidden) void refreshAll()
}

onMounted(() => {
  void refreshAll()
  document.addEventListener('visibilitychange', refreshWhenVisible)
  refreshTimer = setInterval(refreshWhenVisible, 30_000)
})

onUnmounted(() => {
  document.removeEventListener('visibilitychange', refreshWhenVisible)
  if (refreshTimer) clearInterval(refreshTimer)
  if (analyzeTimer) clearTimeout(analyzeTimer)
})
</script>

<template>
  <div class="page-shell">
    <div class="page-heading">
      <div class="flex flex-wrap items-center gap-3">
        <h2 class="page-title">仪表盘</h2>
        <span class="text-xs text-muted-foreground" v-if="lastUpdatedAt">更新于 {{ formatDateTime(lastUpdatedAt).slice(-8) }}</span>
      </div>
      <div class="toolbar">
        <div class="flex rounded-lg border bg-card p-0.5" role="group" aria-label="统计时间范围">
          <Button v-for="range in ranges" :key="range.value" size="sm" variant="ghost"
            class="h-7 text-xs text-muted-foreground aria-pressed:bg-primary/15 aria-pressed:text-primary"
            :aria-pressed="timeRange === range.value" :disabled="statisticsLoading" @click="changeRange(range.value)">
            {{ range.label }}
          </Button>
        </div>
        <Button variant="outline" size="icon" :disabled="refreshing || statisticsLoading" @click="refreshAll(true)" aria-label="刷新" title="刷新">
          <RefreshCw :class="{ 'animate-spin': refreshing }" />
        </Button>
      </div>
    </div>

    <div v-if="pageError" role="alert" class="flex items-center gap-3 rounded-lg border border-destructive/40 bg-destructive/10 p-4 text-rose-200">
      <TriangleAlert class="size-4 shrink-0" />{{ pageError }}
    </div>

    <div class="grid grid-cols-2 gap-3 lg:grid-cols-4 lg:gap-4">
      <template v-if="loading">
        <Skeleton v-for="n in 4" :key="n" class="h-32 rounded-xl" />
      </template>
      <Card v-else v-for="metric in metrics" :key="metric.label" class="relative gap-0 p-4 sm:p-5">
        <div class="flex items-center justify-between gap-1 text-[13px] text-secondary-foreground">
          <span>{{ metric.label }}</span>
          <span :class="['grid size-7 place-items-center rounded-lg sm:size-8', metric.tone]"><component :is="metric.icon" class="size-4" /></span>
        </div>
        <div class="mt-1 text-xl font-semibold tracking-tight sm:text-[27px]" :title="metric.value.toLocaleString()">{{ compactNumber(metric.value) }}</div>
        <div class="mt-2 text-xs text-muted-foreground">{{ metric.note }}</div>
      </Card>
    </div>

    <div class="grid gap-4 xl:grid-cols-[1.7fr_1fr]">
      <Card class="min-w-0 gap-3">
        <CardHeader class="flex items-center justify-between">
          <CardTitle class="text-base">访问趋势</CardTitle>
          <span class="flex items-center gap-2 text-xs text-muted-foreground"><span class="h-0.5 w-4 bg-primary" />请求数</span>
        </CardHeader>
        <CardContent>
          <Skeleton v-if="statisticsLoading && !hasTrendData" class="h-56" />
          <v-chart v-else-if="hasTrendData" class="h-56! w-full" :option="trendChartOption" autoresize />
          <div v-else class="grid h-56 place-content-center justify-items-center gap-3 text-sm text-muted-foreground">
            <BarChart3 class="size-8 opacity-60" />暂无趋势数据，请先执行分析
          </div>
        </CardContent>
      </Card>
      <Card class="min-w-0 gap-3">
        <CardHeader><CardTitle class="text-base">状态码分布</CardTitle></CardHeader>
        <CardContent>
          <Skeleton v-if="statisticsLoading && !statusItems.length" class="h-56" />
          <div v-else-if="statusItems.length" class="flex min-h-56 flex-wrap items-center justify-evenly gap-3">
            <div class="relative size-40">
              <v-chart class="size-full" :option="statusChartOption" autoresize />
              <div class="pointer-events-none absolute inset-0 grid place-content-center text-center">
                <strong class="text-xl">{{ compactNumber(statusTotal) }}</strong>
                <span class="text-xs text-muted-foreground">请求数</span>
              </div>
            </div>
            <ul class="max-h-56 min-w-32 flex-1 space-y-3 overflow-auto text-xs">
              <li v-for="item in statusItems" :key="item.name" class="flex items-center gap-2" :title="item.value + ' 次'">
                <span class="size-2 shrink-0 rounded-full" :style="{ background: item.itemStyle.color }" />
                <span class="text-secondary-foreground">{{ item.name }}</span>
                <span class="ml-auto font-medium">{{ (item.value * 100 / statusTotal).toFixed(1) }}%</span>
              </li>
            </ul>
          </div>
          <div v-else class="grid h-56 place-content-center justify-items-center gap-3 text-sm text-muted-foreground">
            <ChartPie class="size-8 opacity-60" />暂无状态码数据
          </div>
        </CardContent>
      </Card>
    </div>

    <Card class="gap-0 py-0">
      <div class="flex flex-wrap items-center gap-x-5 gap-y-3 border-b p-4 sm:px-5">
        <h3 class="flex items-center gap-2 text-base font-semibold"><Server class="size-4 text-primary" />{{ engine }} 运行状态</h3>
        <span class="flex items-center gap-2 text-xs" :class="nginxStatus.running ? 'text-primary' : 'text-rose-400'">
          <span class="size-2 rounded-full bg-current" />{{ nginxStatus.running ? '运行中' : '已停止' }}
        </span>
        <span class="text-xs text-muted-foreground">版本 {{ nginxStatus.version || '—' }}</span>
        <span class="text-xs text-muted-foreground">运行时间 {{ nginxStatus.uptime || '—' }}</span>
        <div class="toolbar sm:ml-auto">
          <Button size="sm" variant="outline" :disabled="taskStatus.is_running" @click="triggerAnalyze(false)">
            <ScanSearch />增量分析
          </Button>
          <Button size="sm" :disabled="taskStatus.is_running" @click="triggerAnalyze(true)">
            <BarChart3 />全量分析
          </Button>
        </div>
      </div>
      <div class="grid grid-cols-2 gap-y-6 px-1 py-5 lg:grid-cols-4">
        <div v-for="item in usage" :key="item.label" class="space-y-3 px-3 sm:px-5 lg:border-r">
          <div class="flex flex-wrap items-center gap-1.5 text-xs text-secondary-foreground">
            <component :is="item.icon" class="size-4 text-muted-foreground" />{{ item.label }}
            <span class="ml-auto text-sm font-medium text-foreground">{{ item.percent == null ? '—' : percent(item.percent).toFixed(1) + '%' }}</span>
          </div>
          <Progress :model-value="percent(item.percent)" :aria-label="item.label" class="h-1.5 bg-secondary" />
          <div class="text-xs text-muted-foreground">{{ item.percent == null ? '—' : item.detail }}</div>
        </div>
        <div class="space-y-2 px-3 sm:px-5">
          <div class="flex items-center gap-1.5 text-xs text-secondary-foreground"><Network class="size-4 text-muted-foreground" />网络连接</div>
          <div class="text-lg font-semibold leading-5">{{ resources.network.connections == null ? '—' : compactNumber(resources.network.connections) }}</div>
          <div class="flex flex-wrap gap-x-3 text-xs text-muted-foreground">
            <span>上传 {{ formatFileSize(resources.network.bytes_sent) }}</span><span>下载 {{ formatFileSize(resources.network.bytes_recv) }}</span>
          </div>
        </div>
      </div>
      <details class="group border-t px-5">
        <summary class="flex list-none items-center gap-2 py-3 text-xs text-muted-foreground hover:text-foreground">
          <ChevronRight class="size-4 group-open:rotate-90" />进程与分析详情
          <Badge :variant="analysisState.variant">分析{{ analysisState.text }}</Badge>
        </summary>
        <dl class="grid gap-4 pb-5 sm:grid-cols-3">
          <div v-for="item in [
            ['进程 ID', nginxStatus.pid ?? '—'],
            ['运行目录', nginxStatus.directory || '—'],
            ['已分析行数', taskStatus.analyzed_lines == null ? '—' : compactNumber(taskStatus.analyzed_lines)],
            ['上次分析', taskStatus.last_analysis_time ? formatDateTime(taskStatus.last_analysis_time) : '—'],
            ['上次耗时', taskStatus.last_duration_seconds == null ? '—' : taskStatus.last_duration_seconds.toFixed(1) + ' 秒'],
            ['任务来源', taskStatus.last_trigger || '—'],
          ]" :key="String(item[0])">
            <dt class="text-xs text-muted-foreground">{{ item[0] }}</dt>
            <dd class="mt-1 break-all">{{ item[1] }}</dd>
          </div>
        </dl>
      </details>
    </Card>

    <div class="grid gap-4 xl:grid-cols-2">
      <Card>
        <CardHeader><CardTitle class="text-base">访问量 Top 10 IP</CardTitle><CardDescription>访问最频繁的客户端地址</CardDescription></CardHeader>
        <CardContent class="px-0">
          <Table><TableHeader><TableRow><TableHead class="pl-6">IP 地址</TableHead><TableHead class="pr-6 text-right">访问次数</TableHead></TableRow></TableHeader><TableBody>
            <TableRow v-for="item in topIps" :key="item.ip"><TableCell class="pl-6 font-mono text-xs">{{ item.ip }}</TableCell><TableCell class="pr-6 text-right font-medium">{{ compactNumber(item.count) }}</TableCell></TableRow>
            <TableRow v-if="!topIps.length"><TableCell colspan="2" class="h-24 text-center text-muted-foreground">暂无数据</TableCell></TableRow>
          </TableBody></Table>
        </CardContent>
      </Card>
      <Card>
        <CardHeader><CardTitle class="text-base">访问量 Top 10 路径</CardTitle><CardDescription>请求最集中的 URL 路径</CardDescription></CardHeader>
        <CardContent class="px-0">
          <Table><TableHeader><TableRow><TableHead class="pl-6">路径</TableHead><TableHead class="pr-6 text-right">访问次数</TableHead></TableRow></TableHeader><TableBody>
            <TableRow v-for="item in topPaths" :key="item.path"><TableCell class="max-w-[18rem] truncate pl-6 font-mono text-xs" :title="item.path">{{ item.path }}</TableCell><TableCell class="pr-6 text-right font-medium">{{ compactNumber(item.count) }}</TableCell></TableRow>
            <TableRow v-if="!topPaths.length"><TableCell colspan="2" class="h-24 text-center text-muted-foreground">暂无数据</TableCell></TableRow>
          </TableBody></Table>
        </CardContent>
      </Card>
    </div>

    <Card v-if="attacks.length">
      <CardHeader><CardTitle class="flex items-center gap-2 text-base"><AlertTriangle class="size-4 text-red-400" />攻击检测记录</CardTitle><CardDescription>最近 {{ attacks.length }} 条可疑请求</CardDescription></CardHeader>
      <CardContent class="px-0">
        <Table><TableHeader><TableRow><TableHead class="pl-6">时间</TableHead><TableHead>来源 IP</TableHead><TableHead>路径</TableHead><TableHead>状态</TableHead><TableHead class="pr-6">类型</TableHead></TableRow></TableHeader><TableBody>
          <TableRow v-for="(item, index) in attacks" :key="`${item.time}-${index}`"><TableCell class="whitespace-nowrap pl-6 text-xs text-muted-foreground">{{ formatDateTime(item.time) }}</TableCell><TableCell class="font-mono text-xs">{{ item.ip }}</TableCell><TableCell class="max-w-72 truncate font-mono text-xs" :title="item.path">{{ item.path }}</TableCell><TableCell>{{ item.status }}</TableCell><TableCell class="pr-6"><div class="flex flex-wrap gap-1"><Badge v-for="attack in item.attacks" :key="attack" variant="destructive">{{ attack }}</Badge></div></TableCell></TableRow>
        </TableBody></Table>
      </CardContent>
    </Card>
  </div>
</template>
