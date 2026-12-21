<template>
  <div class="page-shell">
    <PageHeading title="Git 配置同步" description="将当前运行版本的 nginx.conf 推送到 Git 仓库。">
      <Button variant="outline" :disabled="gitLoading || gitSyncing || gitSaving || !canSyncGit" @click="handleSyncGit">
        <RefreshCw :class="{ 'animate-spin': gitSyncing }" />立即同步
      </Button>
      <Button type="submit" form="git-settings" :disabled="gitLoading || gitSaving || gitSyncing">
        <Save />{{ gitSaving ? '保存中…' : '保存配置' }}
      </Button>
    </PageHeading>
    <div class="grid items-start gap-5 xl:grid-cols-[2fr_1fr]">
      <form id="git-settings" class="grid gap-5 rounded-xl border bg-card p-5 sm:grid-cols-2 sm:p-6" v-loading="gitLoading" @submit.prevent="handleSaveGitConfig">
        <h3 class="flex items-center gap-2 text-base font-semibold sm:col-span-2"><GitBranch class="size-4 text-primary" />仓库配置</h3>
        <label class="space-y-2">项目名称
          <Input v-model="gitConfig.project_name" class="mt-2" :placeholder="defaultProjectName || '项目名称'" />
        </label>
        <label>分支<Input v-model="gitConfig.branch" class="mt-2" placeholder="main" /></label>
        <label class="sm:col-span-2">仓库地址<Input v-model="gitConfig.repo_url" class="mt-2" placeholder="https://gitee.com/owner/repo.git" /></label>
        <label>账号<Input v-model="gitConfig.username" class="mt-2" placeholder="Git 账号" autocomplete="off" /></label>
        <div class="space-y-2">
          <label for="git-secret">密码</label>
          <PasswordInput id="git-secret" v-model="gitPassword" :placeholder="passwordPlaceholder"
            autocomplete="new-password" @update:model-value="passwordTouched = true" />
        </div>
      </form>
      <aside class="min-w-0 space-y-4 rounded-xl border bg-card p-5 sm:p-6">
        <h3 class="text-base font-semibold">同步状态</h3>
        <p :class="{ 'text-primary': gitStatus.status === 'success', 'text-rose-400': gitStatus.status === 'failed' }">{{ syncStatusText }}</p>
        <p v-if="gitStatus.message" class="break-all text-sm text-muted-foreground">{{ gitStatus.message }}</p>
        <div class="space-y-2 border-t pt-4 text-sm text-muted-foreground">
          <p>服务器同步目录</p>
          <code class="block break-all rounded-md bg-muted p-3 text-xs text-foreground">data/git/{{ resolvedProjectName }}</code>
          <p>修改仓库信息后，请先保存再同步。</p>
        </div>
      </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import PageHeading from '@/components/app/PageHeading.vue'
import PasswordInput from '@/components/app/PasswordInput.vue'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { GitBranch, RefreshCw, Save } from 'lucide-vue-next'
import { ref, computed, onMounted } from 'vue'
import { gitApi } from '../api/git'
import { ElMessage } from '@/lib/feedback'
import { formatDateTime } from '../utils/date'

const gitConfig = ref({
  project_name: '',
  repo_url: '',
  username: '',
  branch: 'main',
  has_password: false
})
const gitPassword = ref('')
const passwordTouched = ref(false)
const defaultProjectName = ref('')
const gitStatus = ref({
  status: null,
  message: '',
  time: null
})
const gitLoading = ref(false)
const gitSaving = ref(false)
const gitSyncing = ref(false)

const passwordPlaceholder = computed(() => {
  if (gitConfig.value.has_password && !passwordTouched.value) {
    return '已保存，留空表示不修改'
  }
  return '请输入 Git 密码'
})

const canSyncGit = computed(() => {
  const hasRepo = Boolean(gitConfig.value.repo_url)
  const hasUser = Boolean(gitConfig.value.username)
  const hasPwd =
    gitConfig.value.has_password || (passwordTouched.value && gitPassword.value !== '')
  return hasRepo && hasUser && hasPwd
})

const resolvedProjectName = computed(
  () => gitConfig.value.project_name || defaultProjectName.value || '项目'
)

const syncStatusText = computed(() => {
  if (!gitStatus.value.status && !gitStatus.value.message) {
    return '尚未同步过 Git 仓库'
  }
  const timeText = gitStatus.value.time
    ? formatDateTime(gitStatus.value.time)
    : '未知时间'
  const statusMap = {
    success: '最近一次同步成功',
    failed: '最近一次同步失败',
    skipped: '最近一次同步无变更'
  }
  return `${statusMap[gitStatus.value.status] || '最近一次同步'}（${timeText}）`
})

onMounted(async () => {
  await loadGitConfig()
})

const loadGitConfig = async () => {
  gitLoading.value = true
  try {
    const res = await gitApi.getConfig()
    defaultProjectName.value = res?.default_project_name || ''
    const config = res?.config || {}
    gitConfig.value = {
      project_name:
        config.project_name || res?.project_name || defaultProjectName.value || '',
      repo_url: config.repo_url || '',
      username: config.username || '',
      branch: config.branch || 'main',
      has_password: Boolean(config.has_password)
    }
    gitPassword.value = ''
    passwordTouched.value = false
    gitStatus.value = {
      status: config.last_sync_status || null,
      message: config.last_sync_message || '',
      time: config.last_synced_at || null
    }
  } catch (error) {
    console.error('加载 Git 配置失败:', error)
    ElMessage.error(error?.detail || error?.message || '加载 Git 配置失败')
  } finally {
    gitLoading.value = false
  }
}

const handleSaveGitConfig = async () => {
  if (!gitConfig.value.project_name?.trim()) {
    ElMessage.warning('请填写项目名称')
    return
  }
  if (!gitConfig.value.repo_url) {
    ElMessage.warning('请填写 Git 仓库地址')
    return
  }
  gitSaving.value = true
  try {
    await gitApi.saveConfig({
      project_name: gitConfig.value.project_name.trim(),
      repo_url: gitConfig.value.repo_url,
      username: gitConfig.value.username || null,
      branch: gitConfig.value.branch || 'main',
      password: passwordTouched.value ? gitPassword.value : null
    })
    ElMessage.success('Git 配置已保存')
    await loadGitConfig()
  } catch (error) {
    console.error('保存 Git 配置失败:', error)
    ElMessage.error(error?.detail || error?.message || '保存 Git 配置失败')
  } finally {
    gitSaving.value = false
  }
}

const handleSyncGit = async () => {
  gitSyncing.value = true
  try {
    const res = await gitApi.sync()
    ElMessage.success(res?.result?.message || '配置已同步到 Git')
    await loadGitConfig()
  } catch (error) {
    console.error('同步 Git 失败:', error)
    ElMessage.error(error?.detail || error?.message || '同步失败')
  } finally {
    gitSyncing.value = false
  }
}
</script>
