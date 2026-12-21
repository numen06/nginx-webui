<template>
  <div class="page-shell">
    <PageHeading title="操作日志" description="按用户、操作类型和时间范围查询管理记录。">
      <Button v-if="authStore.isAdmin" variant="outline" class="text-rose-400" @click="openCleanupDialog"><Trash2 />清理日志</Button>
    </PageHeading>
    <section class="min-w-0 rounded-xl border bg-card">
      <form class="grid items-end gap-3 p-5 sm:grid-cols-2 2xl:grid-cols-[1fr_1fr_auto_auto]" @submit.prevent="handleSearch">
        <label class="text-sm">用户<Input v-model="filters.username" class="mt-2" type="search" placeholder="输入用户名" /></label>
        <label class="text-sm">操作<Input v-model="filters.action" class="mt-2" type="search" placeholder="输入操作类型" /></label>
        <div class="grid gap-3 sm:col-span-2 sm:grid-cols-2 2xl:col-span-1">
          <label>开始时间<Input v-model="filters.dateRange[0]" type="datetime-local" class="mt-2" /></label>
          <label>结束时间<Input v-model="filters.dateRange[1]" type="datetime-local" class="mt-2" /></label>
        </div>
        <div class="toolbar">
          <Button type="submit" :disabled="loading"><Search />查询</Button>
          <Button type="button" variant="outline" :disabled="loading" @click="handleReset"><RotateCcw />重置</Button>
        </div>
      </form>
      <div v-loading="loading" class="border-y">
        <Table>
          <TableHeader class="bg-muted/60">
            <TableRow>
              <TableHead class="pl-5">用户</TableHead><TableHead>操作</TableHead><TableHead>目标</TableHead>
              <TableHead>IP 地址</TableHead><TableHead>时间</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow v-for="(log, index) in auditLogs" :key="log.id ?? index">
              <TableCell class="py-4 pl-5 font-medium">{{ log.username }}</TableCell>
              <TableCell>{{ log.action }}</TableCell>
              <TableCell class="max-w-md break-all whitespace-normal">{{ log.target || '—' }}</TableCell>
              <TableCell class="font-mono text-xs">{{ log.ip_address || '—' }}</TableCell>
              <TableCell class="text-muted-foreground">{{ formatDateTime(log.timestamp) }}</TableCell>
            </TableRow>
            <TableRow v-if="!auditLogs.length"><TableCell colspan="5" class="h-32 text-center text-muted-foreground">{{ loading ? '加载中…' : '暂无操作日志' }}</TableCell></TableRow>
          </TableBody>
        </Table>
      </div>
      <div class="toolbar justify-end p-4 text-sm">
        <span class="mr-auto text-muted-foreground">共 {{ pagination.total }} 条</span>
        <select class="h-8 rounded-md border bg-card px-2" aria-label="每页条数" :value="pagination.pageSize"
          @change="handleSizeChange(Number(($event.target as HTMLSelectElement).value))">
          <option v-for="size in [10, 20, 50, 100]" :key="size" :value="size">{{ size }} 条/页</option>
        </select>
        <Button size="sm" variant="outline" :disabled="loading || pagination.page <= 1" @click="handlePageChange(pagination.page - 1)">上一页</Button>
        {{ pagination.page }} / {{ pageCount }}
        <Button size="sm" variant="outline" :disabled="loading || pagination.page >= pageCount" @click="handlePageChange(pagination.page + 1)">下一页</Button>
      </div>
    </section>

    <Dialog v-model:open="cleanupDialogVisible">
      <DialogContent>
        <DialogHeader>
          <DialogTitle>清理操作日志</DialogTitle>
          <DialogDescription>将永久删除早于保留天数的日志。至少保留 185 天。</DialogDescription>
        </DialogHeader>
        <form class="grid gap-5" @submit.prevent="submitCleanup">
          <label>保留天数<Input v-model="retainDays" type="number" class="mt-2" min="185" max="3650" step="1" required /></label>
          <DialogFooter>
            <Button type="button" variant="outline" @click="cleanupDialogVisible = false">取消</Button>
            <Button type="submit" variant="destructive" :disabled="cleanupLoading">确认清理</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { Search, RotateCcw, Trash2 } from 'lucide-vue-next'
import PageHeading from '@/components/app/PageHeading.vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Table, TableHeader, TableHead, TableRow, TableCell, TableBody } from '@/components/ui/table'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from '@/components/ui/dialog'
import { useAuthStore } from '@/store/auth'
import { auditApi } from '@/api/audit'
import { ElMessage } from '@/lib/feedback'
import { formatDateTime } from '@/utils/date'

const authStore = useAuthStore()

const loading = ref(false)
const auditLogs = ref([])
const filters = ref({
  username: '',
  action: '',
  dateRange: ['', '']
})
const pagination = ref({
  page: 1,
  pageSize: 20,
  total: 0
})
const cleanupDialogVisible = ref(false)
const cleanupLoading = ref(false)
const retainDays = ref(185)
const pageCount = computed(() => Math.max(1, Math.ceil(pagination.value.total / pagination.value.pageSize)))

const normalizeISO = (value) => {
  if (!value) {
    return null
  }
  // 如果已经是标准格式（YYYY-MM-DD HH:mm:ss），直接返回
  if (typeof value === 'string' && /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(value)) {
    return value
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return null
  // 格式化为本地时间格式（不带时区标识）
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  const seconds = String(date.getSeconds()).padStart(2, '0')
  return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`
}

const buildParams = () => {
  const params: Record<string, string | number> = {
    page: pagination.value.page,
    page_size: pagination.value.pageSize
  }

  if (filters.value.username.trim()) {
    params.username = filters.value.username.trim()
  }

  if (filters.value.action.trim()) {
    params.action = filters.value.action.trim()
  }

  if (filters.value.dateRange.length === 2) {
    const [start, end] = filters.value.dateRange
    const startISO = normalizeISO(start)
    const endISO = normalizeISO(end)
    if (startISO) {
      params.start_time = startISO
    }
    if (endISO) {
      params.end_time = endISO
    }
  }

  return params
}

const loadLogs = async () => {
  loading.value = true
  try {
    const response = await auditApi.getLogs(buildParams())
    auditLogs.value = response.logs || []
    pagination.value.total = response.pagination?.total || 0
  } catch (error) {
    ElMessage.error('加载操作日志失败')
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  pagination.value.page = 1
  loadLogs()
}

const handleReset = () => {
  filters.value = {
    username: '',
    action: '',
    dateRange: ['', '']
  }
  pagination.value.page = 1
  loadLogs()
}

const handlePageChange = (page) => {
  pagination.value.page = page
  loadLogs()
}

const handleSizeChange = (size) => {
  pagination.value.pageSize = size
  pagination.value.page = 1
  loadLogs()
}

function openCleanupDialog() {
  retainDays.value = 185
  cleanupDialogVisible.value = true
}

async function submitCleanup() {
  const days = Number(retainDays.value)
  if (!authStore.isAdmin || cleanupLoading.value || !Number.isInteger(days) || days < 185 || days > 3650) return
  cleanupLoading.value = true
  try {
    const response = await auditApi.cleanupLogs({ retain_days: days })
    ElMessage.success(response?.message || '日志清理完成')
    cleanupDialogVisible.value = false
    handleSearch()
  } catch (error) {
    ElMessage.error(error.detail || '日志清理失败')
  } finally {
    cleanupLoading.value = false
  }
}

onMounted(loadLogs)
</script>
