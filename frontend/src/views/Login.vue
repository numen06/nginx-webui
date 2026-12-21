<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { toTypedSchema } from '@vee-validate/zod'
import { useForm } from 'vee-validate'
import { z } from 'zod'
import { ArrowRight, LockKeyhole, User } from 'lucide-vue-next'
import { Button } from '@/components/ui/button'
import NetworkArt from '@/components/app/NetworkArt.vue'
import PasswordInput from '@/components/app/PasswordInput.vue'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { ElMessage } from '@/lib/feedback'
import { useAuthStore } from '@/store/auth'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const loading = ref(false)

const schema = toTypedSchema(z.object({
  username: z.string().trim().min(1, '请输入用户名'),
  password: z.string().min(1, '请输入密码'),
}))
const { defineField, errors, handleSubmit } = useForm({ validationSchema: schema })
const [username, usernameAttrs] = defineField('username')
const [password, passwordAttrs] = defineField('password')
const redirectTarget = computed(() => typeof route.query.redirect === 'string' ? route.query.redirect : '/dashboard')

const submit = handleSubmit(async (values) => {
  loading.value = true
  try {
    const result = await authStore.login(values.username, values.password)
    if (!result.success) {
      ElMessage.error(result.message || '登录失败，请检查用户名和密码')
      return
    }
    ElMessage.success('登录成功')
    if (result.isDefaultPassword) {
      ElMessage.warning('检测到默认密码，请立即修改密码')
      await router.replace('/profile')
    } else {
      await router.replace(redirectTarget.value)
    }
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <main class="login-screen grid min-h-svh place-items-center px-5 py-10">
    <div class="grid w-full max-w-[1000px] items-center justify-items-center gap-12 lg:grid-cols-[1.3fr_1fr]">
      <section class="hidden w-full lg:block">
        <div class="flex items-center gap-3 px-9">
          <img src="/favicon.svg" class="w-10" alt="">
          <h1 class="text-3xl font-semibold tracking-tight">Nginx WebUI</h1>
        </div>
        <NetworkArt class="mt-3" />
      </section>
      <section class="w-full max-w-[400px]">
        <div class="mb-7 flex items-center justify-center gap-3 lg:hidden">
          <img src="/favicon.svg" class="w-8" alt="">
          <h1 class="text-xl font-semibold">Nginx WebUI</h1>
        </div>
        <div class="rounded-2xl border bg-card p-6 shadow-2xl sm:p-9">
          <h2 class="text-2xl font-semibold">登录控制台</h2>
          <p class="mt-2 text-sm text-muted-foreground">使用系统账户管理 Nginx 服务</p>
          <form class="mt-8 space-y-5" @submit="submit">
            <div class="space-y-2.5">
              <Label for="username">用户名</Label>
              <div class="relative">
                <User class="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
                <Input id="username" v-model="username" v-bind="usernameAttrs" autocomplete="username"
                  class="h-11 bg-background/50 pl-10" placeholder="请输入用户名" autofocus />
              </div>
              <p v-if="errors.username" role="alert" class="text-sm text-rose-400">{{ errors.username }}</p>
            </div>
            <div class="space-y-2.5">
              <Label for="password">密码</Label>
              <div class="relative">
                <LockKeyhole class="pointer-events-none absolute left-3 top-1/2 z-10 size-4 -translate-y-1/2 text-muted-foreground" />
                <PasswordInput id="password" v-model="password" v-bind="passwordAttrs"
                  autocomplete="current-password" class="h-11 bg-background/50 pl-10" placeholder="请输入密码" />
              </div>
              <p v-if="errors.password" role="alert" class="text-sm text-rose-400">{{ errors.password }}</p>
            </div>
            <Button type="submit" class="mt-2 h-11 w-full" :disabled="loading">
              {{ loading ? '登录中…' : '登录' }} <ArrowRight />
            </Button>
          </form>
          <p class="mt-6 border-t pt-5 text-xs leading-5 text-muted-foreground">首次登录后，请立即修改默认管理员密码。</p>
        </div>
        <a class="mx-auto mt-6 block w-fit text-xs text-muted-foreground hover:text-primary"
          href="https://gitee.com/numen06/nginx-webui" target="_blank" rel="noopener noreferrer">numen06 / nginx-webui ↗</a>
      </section>
    </div>
  </main>
</template>

<style scoped>
.login-screen {
  background: radial-gradient(ellipse at 32% 50%, rgb(34 197 94 / 7%) 0%, transparent 48%), var(--background);
}
</style>
