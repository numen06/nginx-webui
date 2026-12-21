<template>
  <div class="page-shell">
    <PageHeading title="阿里云 DNS 解析" :description="'管理 ' + (zone || '已配置域名') + ' 的解析记录。'">
      <ui-button :loading="loading" @click="load">刷新</ui-button>
      <ui-button type="primary" :disabled="!zone" @click="openCreate">新增记录</ui-button>
    </PageHeading>
    <ui-card v-loading="loading">

      <ui-alert v-if="!zone" type="warning" show-icon class="mb-4">
        请先在“证书 DNS 配置”中保存阿里云 AccessKey 和 DNS 主域名。
        <router-link to="/certificate-dns-settings" class="ml-2 underline">前往配置</router-link>
      </ui-alert>
      <ui-alert v-else type="info" show-icon class="mb-4">
        复制会以所选记录为模板新增一条解析记录。_acme-challenge 证书验证记录也可以操作，保存或删除前需要二次确认。编辑和删除需要阿里云的单条记录查询权限，编辑还需要更新权限。
      </ui-alert>

      <ui-table :data="records" row-key="RecordId" border size="small" style="width: 100%">
        <ui-table-column label="主机记录" min-width="170">
          <template #default="{ row }">
            {{ row.RR }} <ui-tag v-if="isAcme(row)" type="warning" size="small">证书验证</ui-tag>
          </template>
        </ui-table-column>
        <ui-table-column prop="Type" label="类型" width="90" />
        <ui-table-column prop="Value" label="记录值" min-width="230" show-overflow-tooltip />
        <ui-table-column prop="Line" label="线路" width="110" />
        <ui-table-column prop="TTL" label="TTL" width="90" />
        <ui-table-column label="状态" width="100">
          <template #default="{ row }">{{ row.Status === 'Enable' ? '启用' : row.Status === 'Disable' ? '停用' : row.Status || '—' }}</template>
        </ui-table-column>
        <ui-table-column label="操作" width="210" fixed="right">
          <template #default="{ row }">
            <ui-button link type="primary" :disabled="!canManage(row)" @click="openEdit(row)">编辑</ui-button>
            <ui-button link type="primary" :disabled="!canManage(row)" @click="openCopy(row)">复制</ui-button>
            <ui-button link type="danger" :disabled="row.Locked" @click="remove(row)">删除</ui-button>
          </template>
        </ui-table-column>
      </ui-table>

      <div v-if="zone" class="mt-4 flex flex-wrap items-center justify-end gap-3 text-sm">
        <span>共 {{ total }} 条 · 第 {{ page }} / {{ Math.max(1, Math.ceil(total / pageSize)) }} 页</span>
        <ui-button :disabled="page <= 1 || loading" @click="changePage(page - 1)">上一页</ui-button>
        <ui-button :disabled="page * pageSize >= total || loading" @click="changePage(page + 1)">下一页</ui-button>
      </div>
    </ui-card>

    <ui-dialog v-model="dialogVisible" :title="editingId ? '编辑解析记录' : copying ? '复制解析记录' : '新增解析记录'" width="560px" destroy-on-close>
      <ui-form label-width="110px">
        <ui-form-item label="DNS 主域名"><span>{{ zone }}</span></ui-form-item>
        <ui-form-item label="主机记录"><ui-input v-model="form.rr" placeholder="@、www、api" /></ui-form-item>
        <ui-form-item label="记录类型">
          <ui-select v-model="form.type" class="w-full">
            <ui-option v-for="type in recordTypes" :key="type" :label="type" :value="type" />
          </ui-select>
        </ui-form-item>
        <ui-form-item label="记录值"><ui-input v-model="form.value" placeholder="IP 地址、域名或文本" /></ui-form-item>
        <ui-form-item label="解析线路"><ui-input v-model="form.line" placeholder="default" /></ui-form-item>
        <ui-form-item label="TTL"><ui-input-number v-model="form.ttl" :min="60" :max="86400" :step="60" /> 秒</ui-form-item>
        <ui-form-item v-if="form.type === 'MX'" label="MX 优先级"><ui-input-number v-model="form.priority" :min="1" :max="50" /></ui-form-item>
      </ui-form>
      <p v-if="copying" class="text-xs text-muted-foreground">保存后会新增记录，原记录保持不变。请确认主机记录和值。</p>
      <template #footer>
        <ui-button @click="dialogVisible = false">取消</ui-button>
        <ui-button type="primary" :loading="saving" @click="save">保存</ui-button>
      </template>
    </ui-dialog>
  </div>
</template>

<script setup lang="ts">
import PageHeading from '@/components/app/PageHeading.vue'
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from '@/lib/feedback'
import { aliyunDnsRecordsApi, type DnsRecord, type DnsRecordInput } from '@/api/aliyunDnsRecords'

const recordTypes = ['A', 'AAAA', 'CNAME', 'TXT', 'MX']
const records = ref<DnsRecord[]>([])
const zone = ref('')
const page = ref(1)
const pageSize = 20
const total = ref(0)
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const editingId = ref<string | null>(null)
const editingAcme = ref(false)
const copying = ref(false)
const form = ref<DnsRecordInput>({ rr: '', type: 'A', value: '', ttl: 600, priority: 10, line: 'default' })

const isAcmeRr = (rr: string) => /^_acme-challenge(?:\.|$)/i.test(rr)
const isAcme = (record: DnsRecord) => isAcmeRr(record.RR)
const canManage = (record: DnsRecord) => !record.Locked && recordTypes.includes(record.Type)

async function load() {
  loading.value = true
  try {
    const result = await aliyunDnsRecordsApi.list(page.value, pageSize)
    records.value = result.records || []
    zone.value = result.zone || ''
    total.value = result.total || 0
  } catch (error: any) {
    records.value = []
    total.value = 0
    if (error?.detail?.includes?.('请先在证书 DNS 配置')) {
      zone.value = ''
    } else {
      ElMessage.error(error?.detail || error?.message || '加载解析记录失败')
    }
  } finally {
    loading.value = false
  }
}

function changePage(next: number) {
  page.value = next
  void load()
}

function openCreate() {
  editingId.value = null
  editingAcme.value = false
  copying.value = false
  form.value = { rr: '', type: 'A', value: '', ttl: 600, priority: 10, line: 'default' }
  dialogVisible.value = true
}

function fillFrom(record: DnsRecord) {
  form.value = {
    rr: record.RR,
    type: record.Type,
    value: record.Value,
    ttl: Number(record.TTL) || 600,
    priority: Number(record.Priority) || 10,
    line: record.Line || 'default',
  }
  dialogVisible.value = true
}

function openEdit(record: DnsRecord) {
  editingId.value = String(record.RecordId)
  editingAcme.value = isAcme(record)
  copying.value = false
  fillFrom(record)
}

function openCopy(record: DnsRecord) {
  editingId.value = null
  editingAcme.value = false
  copying.value = true
  fillFrom(record)
}

async function save() {
  const data: DnsRecordInput = { ...form.value, rr: form.value.rr.trim(), value: form.value.value.trim() }
  if (!data.rr || !data.value) {
    ElMessage.warning('请填写主机记录和记录值')
    return
  }
  if (editingAcme.value || isAcmeRr(data.rr)) {
    const action = editingId.value ? '修改' : '新增'
    try {
      await ElMessageBox.confirm(`即将${action}证书验证记录 ${data.rr}.${zone.value}。请确认记录名称和值。`, '证书验证记录确认', { type: 'warning', confirmButtonText: '继续确认' })
      await ElMessageBox.confirm('再次确认：此操作可能影响正在进行的证书签发或后续自动续签。确定继续吗？', '再次确认证书记录操作', { type: 'warning', confirmButtonText: `确认${action}` })
    } catch {
      return
    }
    data.confirm_acme = true
  }
  saving.value = true
  try {
    if (editingId.value) await aliyunDnsRecordsApi.update(editingId.value, data)
    else await aliyunDnsRecordsApi.create(data)
    ElMessage.success(editingId.value ? '解析记录已更新' : '解析记录已新增')
    dialogVisible.value = false
    await load()
  } catch (error: any) {
    ElMessage.error(error?.detail || error?.message || '保存解析记录失败')
  } finally {
    saving.value = false
  }
}

async function remove(record: DnsRecord) {
  try {
    await ElMessageBox.confirm(`确定删除 ${record.RR}.${zone.value} 的 ${record.Type} 记录？此操作会影响当前 DNS 解析。`, '删除解析记录', { type: 'warning' })
    if (isAcme(record)) {
      await ElMessageBox.confirm('再次确认：删除证书验证记录可能导致正在进行的证书签发失败，或影响后续自动续签。确定删除吗？', '再次确认删除证书记录', { type: 'warning', confirmButtonText: '确认删除' })
    }
  } catch {
    return
  }
  try {
    await aliyunDnsRecordsApi.remove(String(record.RecordId), isAcme(record))
    ElMessage.success('解析记录已删除')
    await load()
  } catch (error: any) {
    ElMessage.error(error?.detail || error?.message || '删除解析记录失败')
  }
}

onMounted(load)
</script>
