<template>
  <div class="nginx-manager page-shell">
    <div v-if="pinnedVersion" class="pinned-card-wrapper">
      <ui-card
        class="version-card pinned-card" 
        :class="{ 'running-version': pinnedVersion.running }"
        shadow="hover"
      >
        <template #header>
          <div class="version-card-header">
            <div class="version-title">
              <div class="version-name">
                <span class="directory-text">目录：{{ pinnedVersion.directory }}</span>
                <span class="running-flag">{{ pinnedVersion.running ? '（当前引擎）' : '（发布版）' }}</span>
              </div>
              <div class="version-tags">
                <ui-tag v-if="pinnedVersion.builtin" size="small" type="info">内置</ui-tag>
                <ui-tag v-if="pinnedVersion.prerelease" size="small" type="warning">预发布</ui-tag>
                <ui-tag
                  v-if="buildingVersions.includes(pinnedVersion.directory)"
                  type="warning"
                  size="small"
                >
                  处理中
                </ui-tag>
                <template v-else>
                  <ui-tag
                    v-if="pinnedVersion.compiled"
                    :type="pinnedVersion.running ? 'success' : 'info'"
                    size="small"
                  >
                    {{ pinnedVersion.running ? '运行中' : '已编译' }}
                  </ui-tag>
                  <ui-tag
                    v-else-if="pinnedVersion.has_source"
                    type="warning"
                    size="small"
                  >
                    未编译
                  </ui-tag>
                  <ui-tag
                    v-else
                    type="danger"
                    size="small"
                  >
                    未准备
                  </ui-tag>
                </template>
              </div>
            </div>
            <div class="version-sub">
              <span>版本：{{ formatVersionLabel(pinnedVersion) }}</span>
              <span>PID：{{ pinnedVersion.pid || '-' }}</span>
            </div>
          </div>
        </template>

        <div class="version-body">
          <div class="install-path" :title="pinnedVersion.install_path">
            安装路径：{{ pinnedVersion.install_path }}
          </div>
          <div
            class="config-path"
            :title="pinnedVersion.install_path ? pinnedVersion.install_path + '/conf/nginx.conf' : ''"
          >
            配置文件：{{ pinnedVersion.install_path ? pinnedVersion.install_path + '/conf/nginx.conf' : '-' }}
          </div>
          <div class="pid-path" :title="pinnedVersion.pid_file || '未配置'">
            <span>PID 文件：</span>
            <span :class="{ 'pid-running': pinnedVersion.running }">
              {{ pinnedVersion.pid_file || '-' }}
            </span>
          </div>
        </div>

        <div class="version-actions">
          <ui-tooltip class="action-tooltip" content="查看配置" placement="top">
            <ui-button
              circle
              size="small"
              class="action-icon-btn"
              @click="viewConfig(pinnedVersion.directory)"
            >
              <ui-icon><Document /></ui-icon>
            </ui-button>
          </ui-tooltip>
          <template v-if="pinnedVersion.directory !== 'last'">
            <ui-tooltip class="action-tooltip" content="编译" placement="top">
              <ui-button
                circle
                size="small"
                type="purple"
                class="action-icon-btn"
                :disabled="buildingVersions.includes(pinnedVersion.directory) || !pinnedVersion.has_source || pinnedVersion.running"
                @click="compileVersion(pinnedVersion.directory)"
              >
                <ui-icon><Tools /></ui-icon>
              </ui-button>
            </ui-tooltip>
            <ui-tooltip class="action-tooltip" content="发布" placement="top">
              <ui-button
                circle
                size="small"
                type="primary"
                class="action-icon-btn"
                :disabled="buildingVersions.includes(pinnedVersion.directory) || !pinnedVersion.compiled"
                @click="upgradeToProduction(pinnedVersion.directory)"
              >
                <ui-icon><Promotion /></ui-icon>
              </ui-button>
            </ui-tooltip>
          </template>
          <ui-button type="primary" size="small"
            :disabled="pinnedVersion.running || buildingVersions.includes(pinnedVersion.directory) || !pinnedVersion.compiled"
            @click="switchVersion(pinnedVersion.directory)">切换使用</ui-button>
          <ui-tooltip class="action-tooltip" content="启动" placement="top">
            <ui-button
              circle
              size="small"
              type="success"
              class="action-icon-btn"
              :disabled="pinnedVersion.running || buildingVersions.includes(pinnedVersion.directory) || !pinnedVersion.compiled"
              @click="startVersion(pinnedVersion.directory)"
            >
              <ui-icon><VideoPlay /></ui-icon>
            </ui-button>
          </ui-tooltip>
          <ui-tooltip class="action-tooltip" content="停止" placement="top">
            <ui-button
              circle
              size="small"
              type="warning"
              class="action-icon-btn"
              :disabled="!pinnedVersion.running || buildingVersions.includes(pinnedVersion.directory)"
              @click="stopVersion(pinnedVersion.directory)"
            >
              <ui-icon><VideoPause /></ui-icon>
            </ui-button>
          </ui-tooltip>
          <ui-tooltip class="action-tooltip" content="强制停止" placement="top">
            <ui-button
              circle
              size="small"
              type="orange"
              class="action-icon-btn"
              :disabled="!pinnedVersion.running || buildingVersions.includes(pinnedVersion.directory)"
              @click="forceStopVersion(pinnedVersion.directory)"
            >
              <ui-icon><Lightning /></ui-icon>
            </ui-button>
          </ui-tooltip>
          <ui-tooltip class="action-tooltip" content="删除" placement="top">
            <ui-button
              circle
              size="small"
              type="danger"
              class="action-icon-btn"
              :disabled="pinnedVersion.running || buildingVersions.includes(pinnedVersion.directory)"
              @click="deleteVersion(pinnedVersion.directory)"
            >
              <ui-icon><Delete /></ui-icon>
            </ui-button>
          </ui-tooltip>
        </div>
      </ui-card>
    </div>

    <ui-card>
      <template #header>
        <div class="card-header">
          <span>Nginx / Tengine 引擎管理</span>
          <div class="button-group">
            <ui-button type="primary" @click="downloadDialogVisible = true">
              <ui-icon><Download /></ui-icon>
              <span class="btn-label">在线下载源码包</span>
            </ui-button>
            <ui-button type="cyan" @click="uploadDialogVisible = true">
              <ui-icon><UploadFilled /></ui-icon>
              <span class="btn-label">上传源码包</span>
            </ui-button>
            <ui-button type="info" text @click="loadVersions">
              <ui-icon><RefreshRight /></ui-icon>
              <span class="btn-label">刷新</span>
            </ui-button>
              <ui-button
                type="danger"
                size="small"
                @click="forceReleaseHttpPort"
              >
              <ui-icon><Lightning /></ui-icon>
              <span class="btn-label">强制释放Nginx端口</span>
              </ui-button>
          </div>
        </div>
      </template>

      <div class="version-grid">
        <div
          v-for="row in sortedVersions"
          :key="row.directory"
        >
          <ui-card
            class="version-card" 
            :class="{ 'running-version': row.running }"
            shadow="hover"
          >
            <template #header>
              <div class="version-card-header">
                <div class="version-title">
                  <div class="version-name">
                    <span class="directory-text">目录：{{ row.directory }}</span>
                  </div>
                  <div class="version-tags">
                    <ui-tag v-if="row.builtin" size="small" type="info">内置</ui-tag>
                    <ui-tag v-if="row.prerelease" size="small" type="warning">预发布</ui-tag>
                    <ui-tag
                      v-if="buildingVersions.includes(row.directory)"
                      type="warning"
                      size="small"
                    >
                      处理中
                    </ui-tag>
                    <template v-else>
                      <ui-tag
                        v-if="row.compiled"
                        :type="row.running ? 'success' : 'info'"
                        size="small"
                      >
                        {{ row.running ? '运行中' : '已编译' }}
                      </ui-tag>
                      <ui-tag
                        v-else-if="row.has_source"
                        type="warning"
                        size="small"
                      >
                        未编译
                      </ui-tag>
                      <ui-tag
                        v-else
                        type="danger"
                        size="small"
                      >
                        未准备
                      </ui-tag>
                    </template>
                  </div>
                </div>
                <div class="version-sub">
                  <span>版本：{{ formatVersionLabel(row) }}</span>
                  <span>PID：{{ row.pid || '-' }}</span>
                </div>
              </div>
            </template>

            <div class="version-body">
              <div class="install-path" :title="row.install_path">
                安装路径：{{ row.install_path }}
              </div>
              <div
                class="config-path"
                :title="row.install_path ? row.install_path + '/conf/nginx.conf' : ''"
              >
                配置文件：{{ row.install_path ? row.install_path + '/conf/nginx.conf' : '-' }}
              </div>
              <div class="pid-path" :title="row.pid_file || '未配置'">
                <span>PID 文件：</span>
                <span :class="{ 'pid-running': row.running }">
                  {{ row.pid_file || '-' }}
                </span>
              </div>
            </div>

            <div class="version-actions">
              <ui-tooltip class="action-tooltip" content="查看配置" placement="top">
                <ui-button
                  circle
                  size="small"
                  class="action-icon-btn"
                  @click="viewConfig(row.directory)"
                >
                  <ui-icon><Document /></ui-icon>
                </ui-button>
              </ui-tooltip>
              <ui-tooltip class="action-tooltip" content="编译" placement="top">
                <ui-button
                  circle
                  size="small"
                  type="purple"
                  class="action-icon-btn"
                  :disabled="buildingVersions.includes(row.directory) || !row.has_source || row.running"
                  @click="compileVersion(row.directory)"
                >
                  <ui-icon><Tools /></ui-icon>
                </ui-button>
              </ui-tooltip>
              <ui-tooltip class="action-tooltip" content="发布" placement="top">
                <ui-button
                  circle
                  size="small"
                  type="primary"
                  class="action-icon-btn"
                  :disabled="buildingVersions.includes(row.directory) || !row.compiled"
                  @click="upgradeToProduction(row.directory)"
                >
                  <ui-icon><Promotion /></ui-icon>
                </ui-button>
              </ui-tooltip>
              <ui-button type="primary" size="small"
                :disabled="row.running || buildingVersions.includes(row.directory) || !row.compiled"
                @click="switchVersion(row.directory)">切换使用</ui-button>
              <ui-tooltip class="action-tooltip" content="启动" placement="top">
                <ui-button
                  circle
                  size="small"
                  type="success"
                  class="action-icon-btn"
                  :disabled="row.running || buildingVersions.includes(row.directory) || !row.compiled"
                  @click="startVersion(row.directory)"
                >
                  <ui-icon><VideoPlay /></ui-icon>
                </ui-button>
              </ui-tooltip>
              <ui-tooltip class="action-tooltip" content="停止" placement="top">
                <ui-button
                  circle
                  size="small"
                  type="warning"
                  class="action-icon-btn"
                  :disabled="!row.running || buildingVersions.includes(row.directory)"
                  @click="stopVersion(row.directory)"
                >
                  <ui-icon><VideoPause /></ui-icon>
                </ui-button>
              </ui-tooltip>
              <ui-tooltip class="action-tooltip" content="强制停止" placement="top">
                <ui-button
                  circle
                  size="small"
                  type="orange"
                  class="action-icon-btn"
                  :disabled="!row.running || buildingVersions.includes(row.directory)"
                  @click="forceStopVersion(row.directory)"
                >
                  <ui-icon><Lightning /></ui-icon>
                </ui-button>
              </ui-tooltip>
              <ui-tooltip class="action-tooltip" content="删除" placement="top">
                <ui-button
                  circle
                  size="small"
                  type="danger"
                  class="action-icon-btn"
                  :disabled="row.running || buildingVersions.includes(row.directory)"
                  @click="deleteVersion(row.directory)"
                >
                  <ui-icon><Delete /></ui-icon>
                </ui-button>
              </ui-tooltip>
            </div>
          </ui-card>
        </div>
      </div>
    </ui-card>

    <!-- 在线下载并编译 弹窗 -->
    <ui-dialog
      v-model="downloadDialogVisible"
      title="在线下载引擎源码包"
      width="600px"
      :close-on-click-modal="false"
      @close="resetDownloadForm"
    >
      <ui-form :model="downloadForm" label-width="100px">
        <ui-form-item label="引擎">
          <ui-select v-model="downloadForm.engine" @change="handleEngineChange">
            <ui-option label="Nginx" value="nginx" />
            <ui-option label="Tengine" value="tengine" />
          </ui-select>
        </ui-form-item>
        <ui-form-item label="版本号">
          <div style="display: flex; gap: 8px; align-items: center; width: 100%">
            <input
              v-model="downloadForm.version"
              list="web-engine-versions"
              aria-label="引擎版本号"
              :placeholder="downloadForm.engine === 'tengine' ? '选择或输入版本，例如 3.1.0' : '选择或输入版本，例如 1.31.10'"
              class="h-9 min-w-0 flex-1 rounded-md border bg-background px-3 text-sm"
              @input="handleVersionChange"
            />
            <datalist id="web-engine-versions">
              <option v-for="item in builtinVersions" :key="item" :value="item" />
            </datalist>
            <ui-button
              type="info"
              :loading="loadingLatestVersions"
              @click="loadLatestVersions"
              size="small"
            >
              <ui-icon><RefreshRight /></ui-icon>
              <span class="btn-label">获取最新</span>
            </ui-button>
          </div>
        </ui-form-item>
        <p v-if="downloadForm.engine === 'tengine' && /rc|beta|alpha/i.test(downloadForm.version)" class="mb-3 text-sm text-amber-400">
          当前选择的是 Tengine 预发布版本，适合测试验证。
        </p>
        <ui-form-item label="下载地址">
          <ui-input
            v-model="downloadForm.url"
            :placeholder="getDefaultUrl()"
            @blur="handleUrlBlur"
            clearable
            type="textarea"
            :rows="2"
            style="width: 100%"
          />
          <div style="margin-top: 4px; font-size: 12px; color: var(--ui-text-color-secondary)">
            默认地址: {{ getDefaultUrl() }}
          </div>
          <div v-if="isUrlCheckResultValid(urlCheckResult)" style="margin-top: 8px; font-size: 12px">
            <ui-alert
              v-if="urlCheckResult && urlCheckResult.accessible === true"
              type="success"
              :closable="false"
              show-icon
            >
              <template #default>
                <span>地址可访问</span>
                <span v-if="urlCheckResult && typeof urlCheckResult.content_length === 'number'" style="margin-left: 8px">
                  (大小: {{ formatFileSize(urlCheckResult.content_length) }})
                </span>
              </template>
            </ui-alert>
            <ui-alert
              v-else
              type="error"
              :closable="false"
              show-icon
            >
              <template #default>
                <span>地址不可访问: {{ getUrlCheckErrorMessage(urlCheckResult) }}</span>
              </template>
            </ui-alert>
          </div>
        </ui-form-item>
        <ui-form-item v-if="downloadProgress.status === 'downloading'" label="下载进度">
          <ui-progress
            :percentage="downloadProgress.percentage >= 0 ? downloadProgress.percentage : undefined"
            :status="downloadProgress.percentage >= 0 ? undefined : 'active'"
            :stroke-width="20"
          >
            <template #default="{ percentage }">
              <span v-if="percentage >= 0">{{ percentage }}%</span>
              <span v-else>下载中...</span>
            </template>
          </ui-progress>
          <div style="margin-top: 8px; font-size: 12px; color: var(--ui-text-color-secondary)">
            已下载: {{ formatFileSize(downloadProgress.downloaded) }}
            <span v-if="downloadProgress.total">
              / {{ formatFileSize(downloadProgress.total) }}
            </span>
          </div>
        </ui-form-item>
      </ui-form>
      <template #footer>
        <span class="dialog-footer">
          <ui-button type="info" @click="downloadDialogVisible = false" :disabled="downloadLoading">
            <ui-icon><CloseBold /></ui-icon>
            <span class="btn-label">取消</span>
          </ui-button>
          <ui-button
            type="info"
            :loading="checkingUrl"
            :disabled="downloadLoading"
            @click="checkUrl"
          >
            <ui-icon><Link /></ui-icon>
            <span class="btn-label">检查地址</span>
          </ui-button>
          <ui-button
            type="primary"
            :loading="downloadLoading"
            :disabled="urlCheckResult && typeof urlCheckResult === 'object' && urlCheckResult.accessible === false"
            @click="handleDownload"
          >
            <ui-icon><Download /></ui-icon>
            <span class="btn-label">下载源码包</span>
          </ui-button>
        </span>
      </template>
    </ui-dialog>

    <!-- 上传源码包并编译 弹窗 -->
    <ui-dialog
      v-model="uploadDialogVisible"
      title="上传引擎源码包"
      description="支持 Nginx 和 Tengine 源码包，上传后可在列表中编译。"
      width="600px"
      :close-on-click-modal="false"
      @closed="resetUploadSelection"
    >
      <ui-form label-width="100px">
        <ui-form-item label="引擎">
          <ui-select v-model="uploadEngine">
            <ui-option label="Nginx" value="nginx" />
            <ui-option label="Tengine" value="tengine" />
          </ui-select>
        </ui-form-item>
        <ui-form-item label="源码包">
          <ui-upload
            ref="uploadRef"
            :auto-upload="false"
            :limit="1"
            :on-change="handleFileChange"
            :on-remove="handleFileRemove"
            :before-remove="() => !uploading"
            accept=".tar.gz,.tgz"
          >
            <ui-button type="primary">
              <ui-icon><FolderOpened /></ui-icon>
              <span class="btn-label">选择文件</span>
            </ui-button>
            <template #tip>
              <div class="ui-upload__tip">
                支持 .tar.gz / .tgz，例如 nginx-1.31.10.tar.gz、tengine-3.2.0-rc6.tar.gz
              </div>
            </template>
          </ui-upload>
        </ui-form-item>
        <ui-form-item label="版本号">
          <ui-input
            v-model="uploadVersion"
            placeholder="可留空，将从 nginx- 或 tengine- 开头的文件名推断"
          />
        </ui-form-item>
      </ui-form>
      <template #footer>
        <span class="dialog-footer">
          <ui-button type="info" @click="uploadDialogVisible = false">
            <ui-icon><CloseBold /></ui-icon>
            <span class="btn-label">取消</span>
          </ui-button>
          <ui-button
            type="primary"
            :loading="uploading"
            :disabled="!selectedFile"
            @click="handleUpload"
          >
            <ui-icon><UploadFilled /></ui-icon>
            <span class="btn-label">上传并编译</span>
          </ui-button>
        </span>
      </template>
    </ui-dialog>

    <!-- 查看指定版本配置的弹窗 -->
    <ui-dialog
      v-model="configDialogVisible"
      :title="`配置文件 - ${getDisplayLabelByDirectory(currentConfigVersion)}`"
      width="800px"
      destroy-on-close
    >
      <div class="config-dialog-meta" v-if="currentConfigPath">
        <span class="meta-label">配置路径：</span>
        <span class="meta-value">{{ currentConfigPath }}</span>
      </div>
      <ui-input
        v-model="currentConfigContent"
        type="textarea"
        :rows="20"
        readonly
        class="config-textarea"
      />
      <template #footer>
        <span class="dialog-footer">
          <ui-button type="primary" @click="configDialogVisible = false">
            <ui-icon><CloseBold /></ui-icon>
            <span class="btn-label">关闭</span>
          </ui-button>
        </span>
      </template>
    </ui-dialog>

    <!-- 编译版本弹窗 -->
    <ui-dialog
      v-model="compileDialogVisible"
      :title="`编译 Nginx - ${getDisplayLabelByDirectory(currentCompileVersion)}`"
      width="900px"
      top="5vh"
      :close-on-click-modal="false"
      :close-on-press-escape="!compiling"
      :show-close="true"
      destroy-on-close
      class="compile-dialog"
    >
      <ui-tabs v-model="compileActiveTab">
        <ui-tab-pane label="编译参数" name="config">
          <ui-form label-width="140px" style="margin-top: 16px">
            <ui-form-item label="默认参数">
              <ui-tag type="info" size="small" style="margin-right: 8px">--prefix (由系统自动设置)</ui-tag>
              <span style="font-size: 12px; color: var(--ui-text-color-secondary)">
                以下参数将自动添加
              </span>
            </ui-form-item>
            <ui-form-item label="默认模块">
              <div style="display: flex; flex-wrap: wrap; gap: 8px">
                <ui-tag v-for="module in defaultModules" :key="module" size="small" type="info">
                  {{ module }}
                </ui-tag>
  </div>
            </ui-form-item>
            <ui-form-item label="自定义参数">
              <ui-input
                v-model="customConfigureArgs"
                type="textarea"
                :rows="8"
                placeholder="每行一个参数，例如：&#10;--with-http_image_filter_module&#10;--with-http_geoip_module&#10;&#10;注意：--prefix 参数由系统自动设置，不能覆盖。"
              />
              <div style="margin-top: 8px; font-size: 12px; color: var(--ui-text-color-secondary)">
                提示：可添加额外的模块或配置选项，每行一个参数
              </div>
            </ui-form-item>
          </ui-form>
        </ui-tab-pane>
        <ui-tab-pane label="编译日志" name="logs">
          <div class="compile-log-container">
            <div ref="logContainerRef" class="compile-log-content">
              <div
                v-for="(log, index) in compileLogs"
                :key="index"
                :class="['log-line', log.startsWith('[ERROR]') ? 'error' : log.startsWith('[SUCCESS]') ? 'success' : '']"
              >
                {{ log }}
              </div>
              <div v-if="compileLogs.length === 0" class="log-placeholder">
                等待开始编译...
              </div>
            </div>
          </div>
        </ui-tab-pane>
      </ui-tabs>
      <template #footer>
        <span class="dialog-footer">
          <ui-button type="info" @click="handleCompileCancel">
            <ui-icon><CloseBold /></ui-icon>
            <span class="btn-label">{{ compiling ? '编译中...' : '关闭' }}</span>
          </ui-button>
          <ui-button
            v-if="!compiling"
            type="primary"
            @click="handleStartCompile"
          >
            <ui-icon><Tools /></ui-icon>
            <span class="btn-label">开始编译</span>
          </ui-button>
        </span>
      </template>
    </ui-dialog>

  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed, watch, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from '@/lib/feedback'
import { nginxApi } from '../api/nginx'
import {
  Tools,
  Promotion,
  VideoPlay,
  VideoPause,
  Lightning,
  Delete,
  Download,
  UploadFilled,
  RefreshRight,
  CloseBold,
  Link,
  FolderOpened,
  Document
} from '@/components/icons'

const versions = ref([])
const pinnedVersion = computed(() => versions.value.find((item) => item.running) || versions.value.find((item) => item.directory === 'last'))
const sortedVersions = computed(() => {
  if (!versions.value || versions.value.length === 0) {
    return []
  }
  if (!pinnedVersion.value) {
    return versions.value
  }
  return [
    ...versions.value.filter((item) => item.directory !== pinnedVersion.value.directory)
  ]
})
// 常用 Nginx 版本列表，用于下拉选择；也可以手动输入任意版本号
const builtinVersions = ref([
  '1.31.10', // mainline
  '1.26.2',
  '1.24.0',
  '1.22.1'
])
const loadingLatestVersions = ref(false)
const downloadForm = ref({
  engine: 'nginx',
  version: '',
  url: ''
})
const downloadLoading = ref(false)
const downloadDialogVisible = ref(false)
const checkingUrl = ref(false)
const urlCheckResult = ref(null)
const downloadProgress = ref({
  status: 'not_started',
  downloaded: 0,
  total: null,
  percentage: 0,
  error: null
})
let progressInterval = null

// 正在下载/编译的版本列表（前端感知的“进行中”状态）
const buildingVersions = ref([])

const formatVersionLabel = (info) => {
  if (!info || typeof info !== 'object') {
    return '未知'
  }
  return `${info.engine === 'tengine' ? 'Tengine' : 'Nginx'} ${info.version || '未知'}`
}

const getDisplayLabelByDirectory = (directory) => {
  if (!directory) return ''
  const target = versions.value.find((item) => item.directory === directory)
  if (target && target.version) {
    if (target.version !== target.directory) {
      return `${formatVersionLabel(target)}（目录 ${target.directory}）`
    }
    return formatVersionLabel(target)
  }
  return target?.directory || directory
}

const setBuilding = (directory, building) => {
  if (!directory) return
  const idx = buildingVersions.value.indexOf(directory)
  if (building && idx === -1) {
    buildingVersions.value.push(directory)
  } else if (!building && idx !== -1) {
    buildingVersions.value.splice(idx, 1)
  }
}

const uploadRef = ref(null)
const selectedFile = ref(null)
const uploadVersion = ref('')
const uploadEngine = ref('nginx')
const uploading = ref(false)
const uploadDialogVisible = ref(false)

// 查看配置对话框相关状态
const configDialogVisible = ref(false)
const currentConfigContent = ref('')
const currentConfigPath = ref('')
const currentConfigVersion = ref('')

// 编译对话框相关状态
const compileDialogVisible = ref(false)
const currentCompileVersion = ref('')
const customConfigureArgs = ref('')
const compileActiveTab = ref('config')
const compileLogs = ref([])
const compiling = ref(false)
const logContainerRef = ref(null)
const compileController = ref(null)

// 默认编译模块列表
const defaultModules = ref([
  '--with-http_ssl_module',
  '--with-http_realip_module',
  '--with-http_addition_module',
  '--with-http_sub_module',
  '--with-http_dav_module',
  '--with-http_flv_module',
  '--with-http_mp4_module',
  '--with-http_gunzip_module',
  '--with-http_gzip_static_module',
  '--with-http_auth_request_module',
  '--with-http_random_index_module',
  '--with-http_secure_link_module',
  '--with-http_degradation_module',
  '--with-http_slice_module',
  '--with-http_stub_status_module',
  '--with-http_v2_module',
  '--with-stream',
  '--with-stream_ssl_module',
  '--with-stream_realip_module',
  '--with-stream_ssl_preread_module'
])

const loadVersions = async () => {
  try {
    const data = await nginxApi.listVersions()
    versions.value = data || []
  } catch (error) {
    ElMessage.error(error.detail || '获取版本列表失败')
  }
}

const loadLatestVersions = async () => {
  loadingLatestVersions.value = true
  const engine = downloadForm.value.engine
  try {
    const response = await nginxApi.getLatestVersions(5, engine)
    if (engine !== downloadForm.value.engine) return
    if (response.success && response.versions && response.versions.length > 0) {
      builtinVersions.value = response.versions
      ElMessage.success(`已获取 ${response.versions.length} 个最新版本`)
    } else {
      ElMessage.warning(response.message || '获取最新版本失败')
    }
  } catch (error) {
    ElMessage.error(error.detail || error.message || '获取最新版本列表失败')
  } finally {
    loadingLatestVersions.value = false
  }
}

const handleEngineChange = () => {
  downloadForm.value.version = ''
  downloadForm.value.url = ''
  urlCheckResult.value = null
  builtinVersions.value = downloadForm.value.engine === 'tengine' ? ['3.1.0'] : ['1.31.10', '1.28.0']
}

const getDefaultUrl = () => {
  if (downloadForm.value.engine === 'tengine') {
    return `https://github.com/alibaba/tengine/archive/refs/tags/${downloadForm.value.version || '<version>'}.tar.gz`
  }
  if (downloadForm.value.version) {
    return `https://nginx.org/download/nginx-${downloadForm.value.version}.tar.gz`
  }
  return 'https://nginx.org/download/nginx-<version>.tar.gz'
}

const handleVersionChange = () => {
  // 当版本改变时，自动填充默认下载地址
  if (downloadForm.value.version) {
    const defaultUrl = getDefaultUrl()
    // 如果当前 URL 为空或者是默认地址格式，则自动填充
    if (!downloadForm.value.url || downloadForm.value.url.includes('nginx.org/download/nginx-') || downloadForm.value.url.includes('github.com/alibaba/tengine/archive/')) {
      downloadForm.value.url = defaultUrl
    }
    // 重置检查结果
    urlCheckResult.value = null
  }
}

const formatFileSize = (bytes) => {
  if (!bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
}

const isUrlCheckResultValid = (result) => {
  return result && typeof result === 'object' && !Array.isArray(result) && result !== null
}

const getUrlCheckErrorMessage = (result) => {
  try {
    if (!result || typeof result !== 'object' || Array.isArray(result)) {
      return '未知错误'
    }
    
    // 安全地访问 error 属性
    if ('error' in result) {
      const errorValue = result.error
      if (errorValue === null || errorValue === undefined) {
        return '未知错误'
      }
      if (typeof errorValue === 'string') {
        return errorValue
      }
      // 如果不是字符串，尝试转换
      try {
        return String(errorValue)
      } catch (e) {
        return '未知错误'
      }
    }
    
    return '未知错误'
  } catch (e) {
    console.error('获取错误信息失败:', e)
    return '未知错误'
  }
}

const checkUrl = async () => {
  // 如果没有输入 URL，使用默认地址
  const url = downloadForm.value.url || getDefaultUrl()
  
  if (!url || url.includes('<version>')) {
    ElMessage.warning('请先输入版本号或下载地址')
    return
  }

  checkingUrl.value = true
  urlCheckResult.value = null // 先清空之前的结果
  
  try {
    const result = await nginxApi.checkDownloadUrl(url)
    
    // 处理各种可能的返回格式
    let processedResult = null
    
    try {
      // 如果是字符串，尝试解析
      if (typeof result === 'string') {
        try {
          processedResult = JSON.parse(result)
          // 确保解析后是对象
          if (!processedResult || typeof processedResult !== 'object' || Array.isArray(processedResult)) {
            processedResult = {
              accessible: false,
              error: result
            }
          }
        } catch (e) {
          processedResult = {
            accessible: false,
            error: result
          }
        }
      }
      // 如果是对象且不是数组
      else if (result && typeof result === 'object' && !Array.isArray(result) && result !== null) {
        processedResult = result
      }
      // 其他情况（null, undefined, 数组等）
      else {
        processedResult = {
          accessible: false,
          error: '返回数据格式错误'
        }
      }
    } catch (e) {
      console.error('处理返回结果时出错:', e)
      processedResult = {
        accessible: false,
        error: '处理返回结果失败'
      }
    }
    
    // 确保对象包含必要的属性，统一格式
    // 安全地获取属性值
    let accessible = false
    if (processedResult.accessible === true || processedResult.accessible === 'true' || processedResult.accessible === 1) {
      accessible = true
    }
    
    let errorMsg = null
    if (processedResult.error !== undefined && processedResult.error !== null) {
      if (typeof processedResult.error === 'string') {
        errorMsg = processedResult.error
      } else {
        errorMsg = String(processedResult.error)
      }
    }
    
    urlCheckResult.value = {
      accessible: accessible,
      content_length: (typeof processedResult.content_length === 'number') ? processedResult.content_length : null,
      status_code: (typeof processedResult.status_code === 'number') ? processedResult.status_code : null,
      error: errorMsg
    }
    
    if (urlCheckResult.value.accessible) {
      ElMessage.success('地址可访问')
    } else {
      const displayError = urlCheckResult.value.error || '未知错误'
      ElMessage.error(`地址不可访问: ${displayError}`)
    }
  } catch (error) {
    console.error('URL 检查出错:', error, typeof error, error?.constructor?.name)
    
    // 确保错误处理总是创建对象
    let errorMessage = '检查失败'
    
    try {
      // 处理各种错误格式
      if (error) {
        if (typeof error === 'string') {
          errorMessage = error
        } else if (typeof error === 'object' && error !== null) {
          // 检查是否是 axios 错误对象
          if (error.response) {
            const responseData = error.response.data
            if (typeof responseData === 'string') {
              errorMessage = responseData
            } else if (responseData && typeof responseData === 'object' && !Array.isArray(responseData)) {
              // 安全地访问对象属性
              errorMessage = responseData.detail || responseData.message || responseData.error || '请求失败'
            } else {
              errorMessage = error.response.statusText || `HTTP ${error.response.status}`
            }
          } else if (error.request) {
            errorMessage = '无法连接到服务器'
          } else {
            // 尝试安全地获取错误信息
            if ('detail' in error && typeof error.detail === 'string') {
              errorMessage = error.detail
            } else if ('message' in error && typeof error.message === 'string') {
              errorMessage = error.message
            } else if ('error' in error && typeof error.error === 'string') {
              errorMessage = error.error
            } else {
              errorMessage = error.toString ? error.toString() : '检查失败'
            }
          }
        }
      }
    } catch (e) {
      // 如果错误处理本身出错，使用简单的字符串
      console.error('错误处理失败:', e)
      errorMessage = '检查失败，请查看控制台'
    }
    
    // 确保创建有效的错误对象
    urlCheckResult.value = {
      accessible: false,
      content_length: null,
      status_code: null,
      error: String(errorMessage)
    }
    
    ElMessage.error(String(errorMessage))
  } finally {
    checkingUrl.value = false
  }
}

const handleUrlBlur = () => {
  // URL 失焦时自动检查（如果有版本号或 URL）
  if (downloadForm.value.version || downloadForm.value.url) {
    // 延迟检查，避免在用户正在输入时触发
    setTimeout(() => {
      if (downloadForm.value.version || downloadForm.value.url) {
        checkUrl()
      }
    }, 300)
  }
}

const startProgressPolling = (version, onComplete) => {
  // 清除之前的定时器
  if (progressInterval) {
    clearInterval(progressInterval)
  }
  
  // 重置进度
  downloadProgress.value = {
    status: 'downloading',
    downloaded: 0,
    total: null,
    percentage: 0,
    error: null
  }
  
  // 开始轮询进度
  progressInterval = setInterval(async () => {
    try {
      const progress = await nginxApi.getDownloadProgress(version)
      downloadProgress.value = progress
      
      // 如果完成或出错，停止轮询
      if (progress.status === 'completed' || progress.status === 'error') {
        if (progressInterval) {
          clearInterval(progressInterval)
          progressInterval = null
        }
        
        if (progress.status === 'error') {
          ElMessage.error(`下载失败: ${progress.error || '未知错误'}`)
        }
        
        // 调用完成回调
        if (onComplete) {
          onComplete(progress.status === 'completed')
        }
      }
    } catch (error) {
      console.error('获取下载进度失败:', error)
    }
  }, 500) // 每500ms查询一次
}

const stopProgressPolling = () => {
  if (progressInterval) {
    clearInterval(progressInterval)
    progressInterval = null
  }
  downloadProgress.value = {
    status: 'not_started',
    downloaded: 0,
    total: null,
    percentage: 0,
    error: null
  }
}

const resetDownloadForm = () => {
  downloadForm.value = {
    engine: 'nginx',
    version: '',
    url: ''
  }
  urlCheckResult.value = null
  stopProgressPolling()
  checkingUrl.value = false
}

const handleDownload = async () => {
  if (!downloadForm.value.version) {
    ElMessage.warning('请先输入版本号')
    return
  }
  
  // 如果 URL 可访问性检查失败，阻止下载
  if (isUrlCheckResultValid(urlCheckResult.value) && urlCheckResult.value.accessible === false) {
    ElMessage.warning('下载地址不可访问，请检查后重试')
    return
  }
  
  const targetVersion = downloadForm.value.engine === 'tengine'
    ? `tengine-${downloadForm.value.version.replace(/^tengine-/, '')}`
    : downloadForm.value.version
  // 如果没有输入 URL，使用默认地址
  const downloadUrl = downloadForm.value.url || getDefaultUrl()
  
  // 确保 URL 有效
  if (!downloadUrl || downloadUrl.includes('<version>')) {
    ElMessage.warning('下载地址无效，请检查版本号')
    return
  }
  
  downloadLoading.value = true
  setBuilding(targetVersion, true)
  
  try {
    // 启动下载任务（后端会立即返回，下载在后台进行）
    await nginxApi.downloadAndBuild({
      version: downloadForm.value.version,
      engine: downloadForm.value.engine,
      url: downloadUrl
    })
    
    // 开始进度轮询，等待下载完成
    let downloadCompleted = false
    let downloadError = null
    
    await new Promise<void>((resolve) => {
      startProgressPolling(targetVersion, (success) => {
        downloadCompleted = success
        resolve()
      })
      
      // 设置超时（最多等待1小时）
      setTimeout(() => {
        if (progressInterval) {
          clearInterval(progressInterval)
          progressInterval = null
        }
        downloadError = '下载超时，请稍后刷新版本列表查看'
        resolve()
      }, 3600000) // 1小时超时
    })
    
    // 下载完成后的处理
    if (downloadCompleted) {
      ElMessage.success('源码包下载成功')
      await loadVersions()
      downloadDialogVisible.value = false
      resetDownloadForm()
    } else if (downloadError) {
      ElMessage.warning(downloadError)
      await loadVersions()
    } else {
      // 下载失败的情况已在进度轮询中处理
      await loadVersions()
    }
  } catch (error) {
    // 启动下载任务失败
    stopProgressPolling()
    ElMessage.error(error.detail || error.message || '启动下载任务失败')
    await loadVersions()
  } finally {
    downloadLoading.value = false
    setBuilding(targetVersion, false)
    stopProgressPolling()
  }
}

const handleFileChange = (file) => {
  selectedFile.value = file.raw
  if (file.raw?.name?.toLowerCase().startsWith('tengine-')) uploadEngine.value = 'tengine'
}

const handleFileRemove = () => {
  selectedFile.value = null
}

const resetUploadSelection = () => {
  if (uploading.value) return
  uploadRef.value?.clearFiles()
  selectedFile.value = null
  uploadVersion.value = ''
  uploadEngine.value = 'nginx'
}

const handleUpload = async () => {
  if (!selectedFile.value) {
    ElMessage.warning('请先选择源码包文件')
    return
  }

  const formData = new FormData()
  formData.append('file', selectedFile.value)
  formData.append('engine', uploadEngine.value)
  if (uploadVersion.value) {
    formData.append('version', uploadVersion.value)
  }

  uploading.value = true
  try {
    await nginxApi.uploadAndBuild(formData, undefined)
    ElMessage.success('源码包已上传，可在列表中执行编译')
    await loadVersions()
    // 重置选择
    if (uploadRef.value) {
      uploadRef.value.clearFiles()
    }
    selectedFile.value = null
    uploadDialogVisible.value = false
  } catch (error) {
    ElMessage.error(error.detail || '上传编译失败')
  } finally {
    uploading.value = false
  }
}

const startVersion = async (directory) => {
  try {
    await nginxApi.startVersion(directory)
    ElMessage.success(`已启动 ${getDisplayLabelByDirectory(directory)}`)
    await loadVersions()
  } catch (error) {
    ElMessage.error(error.detail || '启动失败')
  }
}

const switchVersion = async (directory) => {
  try {
    await ElMessageBox.confirm(
      `将当前站点配置和静态文件迁移到 ${getDisplayLabelByDirectory(directory)}。系统会先测试配置，再切换引擎，启动失败时尝试恢复原引擎。切换可能短暂中断访问，长连接最多等待 10 秒后关闭。`,
      '切换引擎', { confirmButtonText: '切换使用', cancelButtonText: '取消', type: 'warning' }
    )
  } catch {
    return
  }
  setBuilding(directory, true)
  try {
    const result = await nginxApi.switchVersion(directory)
    ElMessage.success(result.message || '引擎切换成功')
  } catch (error) {
    ElMessage.error(error.detail || '引擎切换失败')
  } finally {
    setBuilding(directory, false)
    await loadVersions()
  }
}

const stopVersion = async (directory) => {
  try {
    await nginxApi.stopVersion(directory)
    ElMessage.success(`已停止 ${getDisplayLabelByDirectory(directory)}`)
    await loadVersions()
  } catch (error) {
    ElMessage.error(error.detail || '停止失败')
  }
}

const forceStopVersion = async (directory) => {
  try {
    await nginxApi.forceStopVersion(directory)
    ElMessage.success(`已强制停止 ${getDisplayLabelByDirectory(directory)}`)
    await loadVersions()
  } catch (error) {
    ElMessage.error(error.detail || '强制停止失败')
  }
}

const compileVersion = async (directory) => {
  const target = versions.value.find((item) => item.directory === directory)
  
  // 如果版本正在运行，提示用户需要先停止
  if (target && target.running) {
    ElMessage.warning('该版本正在运行中，请先停止后再重新编译')
    return
  }
  
  // 如果版本已编译，确认是否要重新编译
  if (target && target.compiled) {
    try {
      await ElMessageBox.confirm(
        '该版本已编译，重新编译将覆盖现有版本。是否继续？',
        '确认重新编译',
        {
          confirmButtonText: '继续编译',
          cancelButtonText: '取消',
          type: 'warning'
        }
      )
    } catch {
      return
    }
  }
  
  currentCompileVersion.value = directory
  customConfigureArgs.value = ''
  compileActiveTab.value = 'config'
  compileLogs.value = []
  compiling.value = false
  compileDialogVisible.value = true
}

const handleStartCompile = async () => {
  const directory = currentCompileVersion.value
  setBuilding(directory, true)
  compiling.value = true
  compileActiveTab.value = 'logs'
  compileLogs.value = []
  
  try {
    await nginxApi.compileVersion(
      directory,
      customConfigureArgs.value || null,
      (log) => {
        compileLogs.value.push(log)
        // 自动滚动到底部
        nextTick(() => {
          if (logContainerRef.value) {
            logContainerRef.value.scrollTop = logContainerRef.value.scrollHeight
          }
        })
      }
    )
    ElMessage.success(`已编译 Nginx ${getDisplayLabelByDirectory(directory)}`)
    await loadVersions()
    compiling.value = false
    // 编译完成，允许用户手动关闭
  } catch (error) {
    compiling.value = false
    const errorMsg = error.message || error.detail || '编译失败'
    compileLogs.value.push(`[ERROR] ${errorMsg}`)
    ElMessage.error(errorMsg)
    // 滚动到底部显示错误
    nextTick(() => {
      if (logContainerRef.value) {
        logContainerRef.value.scrollTop = logContainerRef.value.scrollHeight
      }
    })
  } finally {
    setBuilding(directory, false)
  }
}

const handleCompileCancel = () => {
  compileDialogVisible.value = false
}

const upgradeToProduction = async (directory) => {
  const target = versions.value.find((item) => item.directory === directory)
  const binaryVersion = target ? formatVersionLabel(target) : ''
  const directoryDesc =
    binaryVersion && binaryVersion !== directory
      ? `目录 ${directory}（版本 ${binaryVersion}）`
      : `目录 ${directory}`
  try {
    await ElMessageBox.confirm(
      `确认将 ${directoryDesc} 发布到运行目录（last）？发布将覆盖当前运行版本的核心文件，但会保留 html/conf/logs 中的自定义内容。发布后需手动重启 Nginx 生效。`,
      '发布确认',
      {
        confirmButtonText: '发布',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
  } catch {
    return
  }

  setBuilding(directory, true)
  try {
    await nginxApi.upgradeToProduction(directory)
    ElMessage.success(`已将 ${getDisplayLabelByDirectory(directory)} 发布到发布版（last）`)
    await loadVersions()
  } catch (error) {
    ElMessage.error(error.detail || '发布失败')
  } finally {
    setBuilding(directory, false)
  }
}

const forceReleaseHttpPort = async () => {
  try {
    await nginxApi.forceReleaseNginxPorts()
    ElMessage.success('已尝试强制释放Nginx端口（80和443）')
    await loadVersions()
  } catch (error) {
    ElMessage.error(error.detail || '强制释放Nginx端口失败')
  }
}

const deleteVersion = async (directory) => {
  const target = versions.value.find((item) => item.directory === directory)
  const binaryVersion = target ? formatVersionLabel(target) : ''
  const directoryDesc =
    binaryVersion && binaryVersion !== directory
      ? `目录 ${directory}（版本 ${binaryVersion}）`
      : `目录 ${directory}`
  try {
    await ElMessageBox.confirm(
      `确定要删除 ${directoryDesc} 吗？此操作不可恢复，仅在该版本已停止时允许删除。`,
      '删除确认',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
  } catch {
    // 用户取消
    return
  }

  try {
    await nginxApi.deleteVersion(directory)
    ElMessage.success(`已删除 Nginx ${getDisplayLabelByDirectory(directory)}`)
    await loadVersions()
  } catch (error) {
    ElMessage.error(error.detail || '删除失败')
  }
}

const viewConfig = async (directory) => {
  try {
    const res = await nginxApi.getVersionConfig(directory)
    if (!res || res.success === false) {
      ElMessage.error(res?.message || '获取配置失败')
      return
    }
    currentConfigVersion.value = directory
    currentConfigPath.value = res.config_path || ''
    currentConfigContent.value = res.content || ''
    configDialogVisible.value = true
  } catch (error) {
    ElMessage.error(error.detail || error.message || '获取配置失败')
  }
}

// 监听下载对话框打开，自动加载最新版本
watch(downloadDialogVisible, (visible) => {
  if (visible) {
    loadLatestVersions()
  }
})

onMounted(() => {
  loadVersions()
})

// 组件卸载时清理定时器
onUnmounted(() => {
  stopProgressPolling()
})
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
}

.version-card {
  height: 100%;
}

.version-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.pinned-card .version-name {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.version-card-header {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.version-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.version-name {
  font-weight: 600;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.version-tags {
  display: flex;
  gap: 4px;
}

.version-sub {
  font-size: 12px;
  color: var(--text-muted);
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.version-body {
  margin-bottom: 12px;
  font-size: 13px;
}

.install-path,
.config-path,
.pid-path {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-bottom: 4px;
}

.pid-path {
  display: flex;
  gap: 4px;
}

.pid-running {
  color: var(--ui-color-success);
  font-weight: 600;
}

.version-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.action-tooltip {
  display: inline-flex;
}

.action-icon-btn {
  width: 32px;
  height: 32px;
  padding: 0;
}

.action-icon-btn .ui-icon {
  font-size: 16px;
}

.directory-text {
  font-weight: 600;
}

.running-flag {
  color: var(--ui-color-primary);
}


.running-version {
  border: 2px solid var(--ui-color-success);
  box-shadow: 0 2px 12px 0 rgba(103, 194, 58, 0.3);
}

.running-version:hover {
  box-shadow: 0 4px 16px 0 rgba(103, 194, 58, 0.4);
  transform: translateY(-2px);
  transition: all 0.3s ease;
}

.config-dialog-meta {
  margin-bottom: 8px;
  font-size: 12px;
  color: var(--text-secondary);
  word-break: break-all;
}

.config-textarea {
  font-family: 'Courier New', monospace;
}

.compile-log-container {
  height: 400px;
  max-height: 50vh;
  border: 1px solid var(--ui-border-color);
  border-radius: 4px;
  background-color: #1e1e1e;
  padding: 12px;
  overflow: auto;
}

.compile-log-content {
  font-family: 'Courier New', monospace;
  font-size: 13px;
  line-height: 1.6;
  color: #d4d4d4;
  white-space: pre-wrap;
  word-break: break-all;
}

.log-line {
  margin-bottom: 2px;
}

.log-line.error {
  color: #f48771;
}

.log-line.success {
  color: #4ec9b0;
}

.log-placeholder {
  color: #858585;
  font-style: italic;
}

.compile-dialog {
  display: flex;
  flex-direction: column;
}

.compile-dialog :deep(.ui-dialog__body) {
  max-height: calc(90vh - 120px);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.compile-dialog :deep(.ui-tabs) {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
}

.compile-dialog :deep(.ui-tabs__content) {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.compile-dialog :deep(.ui-tab-pane) {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.compile-dialog :deep(.ui-form) {
  overflow-y: auto;
  max-height: calc(90vh - 200px);
}

@media (max-width: 900px) {
  .version-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
