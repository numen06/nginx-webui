<script setup lang="ts">
import { Server } from 'lucide-vue-next'
import { Badge } from '@/components/ui/badge'

defineProps<{ directory: string; version?: string; running?: boolean }>()
</script>

<template>
  <div class="mb-4 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-lg border bg-muted/40 px-4 py-3 text-sm">
    <span class="flex items-center gap-2"><Server class="size-4 text-primary" />Nginx {{ version || '版本未知' }}</span>
    <span class="min-w-0 break-all text-muted-foreground">目录 <code class="text-foreground">{{ directory }}</code></span>
    <Badge v-if="running">运行中</Badge>
  </div>
</template>
