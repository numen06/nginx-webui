<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import {
  Search,
  Globe2,
  KeyRound,
  ChevronRight,
  ExternalLink,
  ChevronDown,
  FileArchive,
  FileCode2,
  FileText,
  FolderTree,
  Gauge,
  GitBranch,
  Info,
  LogOut,
  Network,
  RefreshCw,
  ScrollText,
  Settings2,
  ShieldCheck,
  User,
  Users,
} from 'lucide-vue-next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  SidebarRail,
  SidebarTrigger,
} from '@/components/ui/sidebar'
import { Input } from '@/components/ui/input'
import { useEventListener } from '@vueuse/core'
import { Separator } from '@/components/ui/separator'
import { ElMessage } from '@/lib/feedback'
import { useAuthStore } from '@/store/auth'
import { useSetupStore } from '@/store/setup'
import { systemApi } from '@/api/system'
import NginxSetupWizard from '@/components/NginxSetupWizard.vue'

interface NavigationItem {
  label: string
  path: string
  icon: typeof Gauge
  admin?: boolean
}

interface NavigationGroup {
  label: string
  items: NavigationItem[]
}

interface UpdateStatus {
  hasUpdate: boolean
  latestVersion: string | null
  releaseUrl: string | null
  releaseName: string | null
  currentVersion: string | null
  releaseBody: string | null
  checkSuccess: boolean
  checkMessage: string
}

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const setupStore = useSetupStore()
const versionDialogVisible = ref(false)
const checkLoading = ref(false)
const systemVersion = ref<string | null>(null)
const updateStatus = ref<UpdateStatus>({
  hasUpdate: false,
  latestVersion: null,
  releaseUrl: null,
  releaseName: null,
  currentVersion: null,
  releaseBody: null,
  checkSuccess: true,
  checkMessage: '',
})

const navigation: NavigationGroup[] = [
  {
    label: '监控',
    items: [
      { label: '仪表盘', path: '/dashboard', icon: Gauge },
      { label: '日志查看', path: '/logs', icon: FileText },
      { label: '操作日志', path: '/audit', icon: ScrollText },
    ],
  },
  {
    label: '服务管理',
    items: [
      { label: '引擎管理', path: '/nginx', icon: Settings2, admin: true },
      { label: '配置管理', path: '/config', icon: FileCode2 },
      { label: '动态服务', path: '/dynamic-services', icon: Network },
      { label: '文件管理', path: '/files', icon: FolderTree },
      { label: '静态资源包', path: '/static-package', icon: FileArchive },
    ],
  },
  {
    label: '域名与证书',
    items: [
      { label: '证书管理', path: '/certificates', icon: ShieldCheck },
      { label: '证书 DNS 配置', path: '/certificate-dns-settings', icon: KeyRound, admin: true },
      { label: '阿里云 DNS 解析', path: '/aliyun-dns-records', icon: Globe2, admin: true },
    ],
  },
  {
    label: '系统',
    items: [
      { label: 'Git 配置同步', path: '/git-sync', icon: GitBranch, admin: true },
      { label: '用户管理', path: '/users', icon: Users, admin: true },
    ],
  },
]

const visibleNavigation = computed(() => navigation
  .map(group => ({
    ...group,
    items: group.items.filter(item => !item.admin || authStore.isAdmin),
  }))
  .filter(group => group.items.length))

const currentTitle = computed(() => String(route.meta.title || 'Nginx WebUI'))
const currentGroup = computed(() => visibleNavigation.value
  .find(group => group.items.some(item => item.path === route.path))?.label || '账户')
const shortcut = /Mac|iPhone|iPad/.test(navigator.platform) ? '⌘ K' : 'Ctrl K'
const searchOpen = ref(false)
const query = ref('')
const results = computed(() => visibleNavigation.value.flatMap(group => group.items)
  .concat({ label: '用户中心', path: '/profile', icon: User })
  .filter(item => (item.label + item.path).toLowerCase().includes(query.value.trim().toLowerCase())))

function openSearch() {
  query.value = ''
  searchOpen.value = true
}

function navigate(path: string) {
  searchOpen.value = false
  void router.push(path)
}

useEventListener('keydown', event => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k'
    && !document.querySelector('[role="dialog"], [role="alertdialog"]')) {
    event.preventDefault()
    openSearch()
  }
})

const userInitial = computed(() => (authStore.username || 'U').slice(0, 1).toUpperCase())
const displayCurrentVersion = computed(() => updateStatus.value.currentVersion || systemVersion.value || '—')
const showSetupWizard = computed({
  get: () => setupStore.showSetupWizard,
  set: value => setupStore.setShowSetupWizard(value),
})

function handleLogout() {
  authStore.logout()
  ElMessage.success('已退出登录')
  void router.replace('/login')
}

async function loadSystemVersion() {
  try {
    const response = await systemApi.getVersion()
    systemVersion.value = response.version || null
  } catch {
    systemVersion.value = null
  }
}

async function loadUpdateStatus(showLoading = false) {
  if (showLoading) checkLoading.value = true
  try {
    const response = await systemApi.checkUpdate()
    updateStatus.value = {
      hasUpdate: Boolean(response.has_update),
      latestVersion: response.latest_version || null,
      releaseUrl: response.release_url || (response.latest_version
        ? `https://gitee.com/numen06/nginx-webui/releases#release-v${encodeURIComponent(response.latest_version)}`
        : null),
      releaseName: response.release_name || null,
      currentVersion: response.current_version || null,
      releaseBody: response.release_body || null,
      checkSuccess: Boolean(response.success),
      checkMessage: response.message || '',
    }
  } catch (error) {
    updateStatus.value.checkSuccess = false
    updateStatus.value.checkMessage = error instanceof Error ? error.message : '检查更新失败'
  } finally {
    checkLoading.value = false
  }
}

async function openVersionDialog() {
  versionDialogVisible.value = true
  await loadUpdateStatus(true)
}

function openReleasePage() {
  if (updateStatus.value.releaseUrl) {
    window.open(updateStatus.value.releaseUrl, '_blank', 'noopener,noreferrer')
  }
}

function handleSetupComplete() {
  setupStore.setShowSetupWizard(false)
  ElMessage.success('Nginx 设置完成，系统已就绪')
}

onMounted(() => {
  void authStore.ensureUser()
  void setupStore.checkSetupStatus()
  void loadSystemVersion()
  void loadUpdateStatus()
})
</script>

<template>
  <SidebarProvider class="h-svh overflow-hidden">
    <Sidebar collapsible="icon">
      <SidebarHeader class="h-16 shrink-0 justify-center px-5 group-data-[collapsible=icon]:px-3">
        <RouterLink to="/dashboard" class="flex items-center gap-2.5" aria-label="Nginx WebUI 首页">
          <img src="/favicon.svg" alt="" class="h-9 w-8 shrink-0">
          <span class="whitespace-nowrap text-lg font-semibold tracking-tight text-foreground group-data-[collapsible=icon]:hidden">Nginx WebUI</span>
        </RouterLink>
      </SidebarHeader>

      <SidebarContent class="gap-3 py-2 group-data-[collapsible=icon]:overflow-y-auto">
        <SidebarGroup v-for="group in visibleNavigation" :key="group.label" class="px-3 py-0">
          <SidebarGroupLabel class="px-3 text-xs text-muted-foreground">{{ group.label }}</SidebarGroupLabel>
          <SidebarGroupContent>
            <SidebarMenu>
              <SidebarMenuItem v-for="item in group.items" :key="item.path">
                <SidebarMenuButton
                  as-child
                  :is-active="route.path === item.path"
                  :tooltip="item.label"
                  class="h-9 gap-3 px-3 data-[active=true]:bg-primary/12 data-[active=true]:text-primary [&>svg]:size-[17px]"
                >
                  <RouterLink :to="item.path" :aria-label="item.label">
                    <component :is="item.icon" />
                    <span class="group-data-[collapsible=icon]:hidden">{{ item.label }}</span>
                  </RouterLink>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

      <SidebarFooter class="border-t border-sidebar-border p-3">
        <SidebarMenuButton tooltip="版本与更新" aria-label="版本与更新" @click="openVersionDialog">
          <Info />
          <span class="text-xs group-data-[collapsible=icon]:hidden">版本 {{ systemVersion || '—' }}</span>
          <span v-if="updateStatus.hasUpdate" class="ml-auto size-2 rounded-full bg-amber-400" />
        </SidebarMenuButton>
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>

    <SidebarInset class="min-h-0 min-w-0 overflow-hidden">
      <header class="flex h-16 shrink-0 items-center gap-3 border-b bg-sidebar px-4 lg:px-7">
        <SidebarTrigger class="text-muted-foreground" />
        <Separator orientation="vertical" class="h-4!" />
        <span class="hidden text-muted-foreground sm:block">{{ currentGroup }}</span>
        <ChevronRight class="hidden size-3.5 text-muted-foreground sm:block" />
        <h1 class="truncate font-medium">{{ currentTitle }}</h1>
        <div class="ml-auto flex items-center gap-2">
          <Button variant="outline" class="h-8 gap-2 px-2 text-xs text-muted-foreground md:w-48" aria-label="搜索页面" @click="openSearch">
            <Search class="size-3.5" /><span class="hidden md:inline">搜索页面</span>
            <kbd class="ml-auto hidden rounded border px-1.5 font-sans md:inline">{{ shortcut }}</kbd>
          </Button>
          <Button as-child variant="ghost" size="icon-sm" class="hidden text-muted-foreground sm:inline-flex">
            <a href="https://gitee.com/numen06/nginx-webui" target="_blank" rel="noopener noreferrer" aria-label="Gitee 项目主页" title="Gitee 项目主页">
              <ExternalLink />
            </a>
          </Button>
          <Separator orientation="vertical" class="hidden h-5! sm:block" />
          <DropdownMenu>
            <DropdownMenuTrigger as-child>
              <Button variant="ghost" class="h-10 gap-2 px-2 sm:px-3">
                <span class="grid size-8 place-items-center rounded-full border border-primary/25 bg-primary/10 text-sm font-semibold text-primary">
                  {{ userInitial }}
                </span>
                <span class="hidden max-w-32 truncate text-sm sm:inline">{{ authStore.username || '用户' }}</span>
                <ChevronDown class="hidden size-3.5 text-muted-foreground sm:block" />
                <span class="sr-only">打开用户菜单</span>
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" class="w-56">
              <DropdownMenuLabel>
                <div>{{ authStore.username }}</div>
                <div class="text-xs font-normal text-muted-foreground">
                  {{ authStore.isAdmin ? '超级管理员' : '普通用户' }}
                </div>
              </DropdownMenuLabel>
              <DropdownMenuSeparator />
              <DropdownMenuItem @click="router.push('/profile')">
                <User class="size-4" /> 用户中心
              </DropdownMenuItem>
              <DropdownMenuItem @click="handleLogout">
                <LogOut class="size-4" /> 退出登录
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </header>
      <div :key="route.path" class="min-h-0 min-w-0 flex-1 overflow-x-hidden overflow-y-auto">
        <RouterView />
      </div>
    </SidebarInset>
  </SidebarProvider>

  <Dialog v-model:open="searchOpen">
    <DialogContent class="max-h-[80svh] overflow-auto bg-card">
      <DialogHeader>
        <DialogTitle>搜索页面</DialogTitle>
        <DialogDescription class="sr-only">按名称或路径查找页面，回车打开首项</DialogDescription>
      </DialogHeader>
      <Input v-model="query" placeholder="输入页面名称或路径" aria-label="页面名称或路径"
        @keydown.enter.prevent="!$event.isComposing && results[0] && navigate(results[0].path)" />
      <div class="max-h-[45svh] overflow-auto">
        <Button v-for="item in results" :key="item.path" variant="ghost" class="w-full justify-start"
          @click="navigate(item.path)">
          <component :is="item.icon" class="text-muted-foreground" />{{ item.label }}
        </Button>
        <p v-if="!results.length" class="p-4 text-center text-muted-foreground">没有匹配的页面</p>
      </div>
    </DialogContent>
  </Dialog>

  <NginxSetupWizard v-if="authStore.isAdmin" v-model="showSetupWizard" @complete="handleSetupComplete" />

  <Dialog v-model:open="versionDialogVisible">
    <DialogContent class="max-h-[85vh] grid-cols-1 overflow-y-auto [overflow-wrap:anywhere] sm:max-w-xl">
      <DialogHeader>
        <DialogTitle>版本与更新</DialogTitle>
        <DialogDescription>查看当前运行版本和最新发行版。</DialogDescription>
      </DialogHeader>
      <div class="grid gap-3 rounded-lg border p-4 text-sm sm:grid-cols-[9rem_1fr]">
        <span class="text-muted-foreground">当前运行版本</span><span>{{ displayCurrentVersion }}</span>
        <span class="text-muted-foreground">Gitee 最新版本</span><span>{{ updateStatus.latestVersion || '—' }}</span>
        <span v-if="updateStatus.releaseName" class="text-muted-foreground">发行版名称</span><span v-if="updateStatus.releaseName">{{ updateStatus.releaseName }}</span>
      </div>
      <div v-if="!updateStatus.checkSuccess" class="rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-sm text-red-200">
        {{ updateStatus.checkMessage || '检查更新失败' }}
      </div>
      <div v-else-if="updateStatus.hasUpdate" class="rounded-lg border border-amber-500/40 bg-amber-500/10 p-3 text-sm text-amber-100">
        发现新版本，请按项目说明升级。
      </div>
      <div v-if="updateStatus.releaseBody" class="space-y-2">
        <h3 class="text-sm font-medium">本版更新</h3>
        <div role="region" aria-label="本版更新" tabindex="0" class="max-h-72 overflow-y-auto rounded-lg bg-muted p-3 text-sm leading-6 whitespace-pre-wrap">{{ updateStatus.releaseBody }}</div>
      </div>
      <DialogFooter>
        <Button variant="secondary" :disabled="checkLoading" @click="loadUpdateStatus(true)">
          <RefreshCw :class="['size-4', { 'animate-spin': checkLoading }]" />重新检查
        </Button>
        <Button
          :disabled="!updateStatus.releaseUrl"
          @click="openReleasePage"
        >
          在 Gitee 查看
        </Button>
      </DialogFooter>
    </DialogContent>
  </Dialog>
</template>
