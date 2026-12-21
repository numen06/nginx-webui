<template>
  <div class="page-shell">
    <PageHeading title="证书 DNS 配置" description="使用阿里云 DNS 自动完成 Let's Encrypt 的 TXT 验证与续期。">
      <Button v-if="configured" as-child variant="outline"><RouterLink to="/aliyun-dns-records">管理解析记录<ArrowUpRight /></RouterLink></Button>
    </PageHeading>
    <div class="grid items-start gap-5 xl:grid-cols-[2fr_1fr]">
      <form v-loading="loading" class="grid gap-5 rounded-xl border bg-card p-5 sm:p-6" @submit.prevent="save">
        <h3 class="flex items-center gap-2 text-base font-semibold"><KeyRound class="size-4 text-primary" />阿里云访问凭据</h3>
        <label>DNS 主域名<Input v-model="form.zone" class="mt-2" placeholder="example.com" /></label>
        <label>AccessKey ID<Input v-model="form.access_key_id" class="mt-2" autocomplete="off" placeholder="RAM 用户的 AccessKey ID" /></label>
        <div class="space-y-2">
          <label for="dns-secret">AccessKey Secret</label>
          <PasswordInput id="dns-secret" v-model="form.access_key_secret" autocomplete="new-password"
            :placeholder="configured ? '已保存，留空保持不变' : 'RAM 用户的 AccessKey Secret'" />
        </div>
        <div class="toolbar border-t pt-5">
          <Button type="submit" :disabled="loading || saving || testing"><Save />{{ saving ? '保存中…' : '保存配置' }}</Button>
          <Button type="button" variant="outline" :disabled="!configured || loading || testing || saving" @click="test">
            {{ testing ? '测试中…' : '测试 DNS 读写权限' }}
          </Button>
        </div>
      </form>
      <aside class="space-y-4 rounded-xl border bg-card p-5 text-sm leading-6 text-muted-foreground sm:p-6">
        <h3 class="text-base font-semibold text-foreground">配置说明</h3>
        <p>建议使用仅能管理目标域名的 RAM 用户，授予查询、添加和删除解析记录的权限。</p>
        <p>凭据保存在服务器的数据目录，接口不会回传 Secret。</p>
        <p>已上传的证书需要在证书管理页选择“阿里云 DNS 自动验证”重新签发，才能启用自动续期。</p>
        <RouterLink class="inline-flex items-center gap-1 text-primary hover:underline" to="/certificates">前往证书管理 <ArrowUpRight class="size-4" /></RouterLink>
      </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import PageHeading from '@/components/app/PageHeading.vue'
import PasswordInput from '@/components/app/PasswordInput.vue'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { ArrowUpRight, KeyRound, Save } from 'lucide-vue-next'
import { onMounted, ref } from 'vue'
import { certificatesApi } from '@/api/certificates'
import { ElMessage } from '@/lib/feedback'

const form = ref({ zone: '', access_key_id: '', access_key_secret: '' })
const configured = ref(false)
const loading = ref(false)
const saving = ref(false)
const testing = ref(false)

async function load() {
  loading.value = true
  try {
    const result = await certificatesApi.getAliyunDnsConfig()
    configured.value = Boolean(result.configured)
    form.value.zone = result.zone || ''
    form.value.access_key_id = result.access_key_id || ''
    form.value.access_key_secret = ''
  } catch (error: any) {
    ElMessage.error(error?.detail || error?.message || '加载 DNS 配置失败')
  } finally {
    loading.value = false
  }
}

async function save() {
  if (!form.value.zone.trim() || !form.value.access_key_id.trim()) {
    ElMessage.warning('请填写 DNS 主域名和 AccessKey ID')
    return
  }
  if (!configured.value && !form.value.access_key_secret) {
    ElMessage.warning('请填写 AccessKey Secret')
    return
  }
  saving.value = true
  try {
    await certificatesApi.saveAliyunDnsConfig({
      zone: form.value.zone.trim(),
      access_key_id: form.value.access_key_id.trim(),
      access_key_secret: form.value.access_key_secret || null,
    })
    ElMessage.success('阿里云 DNS 配置已保存')
    await load()
  } catch (error: any) {
    ElMessage.error(error?.detail || error?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

async function test() {
  testing.value = true
  try {
    const result = await certificatesApi.testAliyunDnsConfig()
    ElMessage.success(result.message || '阿里云 DNS 读写测试成功')
  } catch (error: any) {
    ElMessage.error(error?.detail || error?.message || 'API 测试失败')
  } finally {
    testing.value = false
  }
}

onMounted(load)
</script>
