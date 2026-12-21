<script setup lang="ts">
import { ref } from 'vue'
import { Eye, EyeOff } from 'lucide-vue-next'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'

defineOptions({ inheritAttrs: false })
const value = defineModel<string>()
const visible = ref(false)
</script>

<template>
  <div class="relative">
    <Input v-model="value" v-bind="$attrs" :type="visible ? 'text' : 'password'" class="pr-11" />
    <Button type="button" variant="ghost" size="icon-sm" class="absolute right-1 top-1/2 -translate-y-1/2 text-muted-foreground"
      :aria-label="visible ? '隐藏密码' : '显示密码'" @click="visible = !visible">
      <EyeOff v-if="visible" /><Eye v-else />
    </Button>
  </div>
</template>
