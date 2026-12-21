<template>
  <div ref="editorContainer" class="monaco-editor-container"></div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import loader from '@monaco-editor/loader'
import * as monacoModule from 'monaco-editor'

// 使用本地打包的 monaco，而不是 CDN
loader.config({
  monaco: monacoModule
})

const props = defineProps({
  modelValue: {
    type: String,
    default: ''
  },
  language: {
    type: String,
    default: 'nginx'
  },
  height: {
    type: String,
    default: '600px'
  }
})

const emit = defineEmits(['update:modelValue', 'change'])

const editorContainer = ref(null)
let editor = null

onMounted(async () => {
  if (!editorContainer.value) return

  try {
    const monaco = await loader.init()
    
    if (!monaco.languages.getLanguages().some(language => language.id === 'nginx')) {
      monaco.languages.register({ id: 'nginx' })
      monaco.languages.setMonarchTokensProvider('nginx', {
        tokenizer: {
          root: [
            [/#.*$/, 'comment'],
            [/"[^"]*"|'[^']*'/, 'string'],
            [/\$[\w]+/, 'variable'],
            [/^\s*[a-zA-Z_][\w-]*/, 'keyword'],
            [/\b\d+[kKmMsShHdD]?\b/, 'number'],
            [/\b(on|off|auto)\b/, 'constant'],
          ],
        },
      })
    }
    const theme = getComputedStyle(document.documentElement)
    monaco.editor.defineTheme('webui', {
      base: 'vs-dark',
      inherit: true,
      rules: [
        { token: 'keyword', foreground: '83baff' },
        { token: 'variable', foreground: 'fbbf76' },
        { token: 'number', foreground: 'd5abff' },
        { token: 'constant', foreground: '4ade80' },
      ],
      colors: {
        'editor.background': theme.getPropertyValue('--background').trim(),
        'editor.lineHighlightBackground': theme.getPropertyValue('--muted').trim(),
        'editor.lineNumber.foreground': '#758398',
      },
    })
    if (!editorContainer.value) return
    editor = monaco.editor.create(editorContainer.value, {
      value: props.modelValue,
      language: props.language,
      theme: 'webui',
      automaticLayout: true,
      minimap: { enabled: false },
      padding: { top: 12, bottom: 12 },
      lineHeight: 23,
      fontSize: 14,
      lineNumbers: 'on',
      scrollBeyondLastLine: false,
      wordWrap: 'on'
    })

    // 监听内容变化
    editor.onDidChangeModelContent(() => {
      const value = editor.getValue()
      emit('update:modelValue', value)
      emit('change', value)
    })
  } catch (error) {
    console.error('Failed to load Monaco Editor:', error)
  }
})

onBeforeUnmount(() => {
  if (editor) {
    editor.dispose()
  }
})

watch(() => props.modelValue, (newValue) => {
  if (editor && editor.getValue() !== newValue) {
    editor.setValue(newValue)
  }
})

defineExpose({
  getValue: () => editor?.getValue(),
  setValue: (value) => editor?.setValue(value),
  format: () => editor?.getAction('editor.action.formatDocument')?.run()
})
</script>

<style>
.monaco-editor-container {
  width: 100%;
  height: v-bind(height);
  min-height: 0;
  overflow: hidden;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background-color: var(--muted);
}

</style>
