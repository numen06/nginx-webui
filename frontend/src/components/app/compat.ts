import {
  computed,
  defineComponent,
  getCurrentInstance,
  h,
  inject,
  onBeforeUnmount,
  provide,
  reactive,
  ref,
  watch,
  type App,
  type Component,
  type InjectionKey,
  type PropType,
} from 'vue'
import { Check, FileArchive, LoaderCircle, UploadCloud, X } from 'lucide-vue-next'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import {
  Card,
  CardContent,
  CardHeader,
} from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Progress } from '@/components/ui/progress'
import { Switch } from '@/components/ui/switch'
import { cn } from '@/lib/utils'

type LooseRecord = Record<string, unknown>

function valueProp(defaultValue: unknown = undefined) {
  return { type: null as unknown as PropType<unknown>, default: defaultValue }
}

const UiButton = defineComponent({
  name: 'UiButton',
  inheritAttrs: false,
  props: {
    type: { type: String, default: 'default' },
    size: { type: String, default: 'default' },
    loading: Boolean,
    disabled: Boolean,
    text: Boolean,
    link: Boolean,
    plain: Boolean,
    circle: Boolean,
    icon: Object as PropType<Component>,
    nativeType: { type: String, default: 'button' },
  },
  emits: ['click'],
  setup(props, { attrs, slots, emit }) {
    return () => h(Button, {
      ...attrs,
      type: props.nativeType,
      disabled: props.disabled || props.loading,
      variant: props.text || props.link ? 'ghost'
        : props.type === 'danger' ? 'destructive'
        : props.plain ? 'outline'
        : props.type === 'primary' || props.type === 'success' ? 'default'
        : 'outline',
      size: props.circle ? 'icon' : props.size === 'small' ? 'sm' : props.size === 'large' ? 'lg' : 'default',
      class: cn(props.circle && 'rounded-full',
        props.link && 'h-8 px-2',
        props.link && props.type === 'danger' && 'text-rose-400',
        props.link && props.type === 'primary' && 'text-primary',
        attrs.class as string),
      onClick: (event: MouseEvent) => emit('click', event),
    }, {
      default: () => [
        props.loading ? h(LoaderCircle, { class: 'size-4 animate-spin' }) : props.icon ? h(props.icon, { class: 'size-4' }) : null,
        slots.default?.(),
      ],
    })
  },
})

const UiIcon = defineComponent({
  name: 'UiIcon',
  setup(_, { slots, attrs }) {
    return () => h('span', { ...attrs, class: cn('inline-flex size-4 shrink-0 items-center justify-center empty:hidden [&>svg]:size-full', attrs.class as string) }, slots.default?.())
  },
})

const UiCard = defineComponent({
  name: 'UiCard',
  props: { shadow: String },
  setup(_, { slots, attrs }) {
    return () => h(Card, { ...attrs, class: cn('gap-0 overflow-hidden py-0', attrs.class as string) }, {
      default: () => [
        slots.header ? h(CardHeader, { class: 'border-b py-4 text-base font-semibold' }, slots.header()) : null,
        h(CardContent, { class: 'p-4 md:p-5' }, slots.default?.()),
      ],
    })
  },
})

const UiDialog = defineComponent({
  name: 'UiDialog',
  props: {
    modelValue: Boolean,
    title: String,
    description: String,
    width: [String, Number],
    closeOnClickModal: { type: Boolean, default: true },
    closeOnPressEscape: { type: Boolean, default: true },
    showClose: { type: Boolean, default: true },
  },
  emits: ['update:modelValue', 'close', 'closed', 'open'],
  setup(props, { slots, emit, attrs }) {
    const onOpenChange = (open: boolean) => {
      emit('update:modelValue', open)
      emit(open ? 'open' : 'close')
      if (!open) emit('closed')
    }
    return () => h(Dialog, { open: props.modelValue, 'onUpdate:open': onOpenChange }, {
      default: () => h(DialogContent, {
        class: cn('ui-dialog max-h-[90vh] gap-0 overflow-hidden p-0 sm:max-w-xl', attrs.class as string),
        style: props.width ? { width: typeof props.width === 'number' ? `${props.width}px` : props.width, maxWidth: 'calc(100vw - 2rem)' } : undefined,
        showCloseButton: props.showClose,
        onInteractOutside: props.closeOnClickModal ? undefined : (event: Event) => event.preventDefault(),
        onEscapeKeyDown: props.closeOnPressEscape ? undefined : (event: Event) => event.preventDefault(),
      }, {
        default: () => [
          props.title || slots.header ? h(DialogHeader, { class: 'ui-dialog__header border-b px-6 py-5 pr-12' }, {
            default: () => props.title ? [
              h(DialogTitle, { class: 'text-base' }, () => props.title),
              props.description ? h(DialogDescription, null, () => props.description) : null,
            ] : slots.header?.(),
          }) : null,
          props.description ? null : h(DialogDescription, { class: 'sr-only' }, () => props.title || '对话框'),
          h('div', { class: 'ui-dialog__body min-h-0 min-w-0 overflow-y-auto px-6 py-5' }, slots.default?.()),
          slots.footer ? h(DialogFooter, { class: 'ui-dialog__footer border-t bg-muted/20 px-6 py-4' }, {
            default: () => slots.footer?.(),
          }) : null,
        ],
      }),
    })
  },
})

const UiInput = defineComponent({
  name: 'UiInput',
  inheritAttrs: false,
  props: {
    modelValue: valueProp(''),
    type: { type: String, default: 'text' },
    rows: { type: Number, default: 3 },
    disabled: Boolean,
    placeholder: String,
    readonly: Boolean,
    clearable: Boolean,
    autocomplete: String,
  },
  emits: ['update:modelValue', 'input', 'change', 'blur', 'focus', 'keyup'],
  setup(props, { attrs, emit, slots, expose }) {
    const inputRef = ref<HTMLInputElement | HTMLTextAreaElement>()
    expose({ focus: () => inputRef.value?.focus(), blur: () => inputRef.value?.blur() })
    return () => {
      const tag = props.type === 'textarea' ? 'textarea' : 'input'
      const control = h(tag, {
        ...attrs,
        ref: inputRef,
        value: props.modelValue as string | number,
        type: tag === 'input' ? props.type : undefined,
        rows: tag === 'textarea' ? props.rows : undefined,
        disabled: props.disabled,
        readonly: props.readonly,
        placeholder: props.placeholder,
        autocomplete: props.autocomplete,
        class: cn(
          'flex w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-xs outline-none transition-colors placeholder:text-muted-foreground focus-visible:border-ring focus-visible:ring-2 focus-visible:ring-ring/40 disabled:cursor-not-allowed disabled:opacity-50',
          tag === 'textarea' ? 'min-h-20 resize-y' : 'h-9',
          attrs.class as string,
        ),
        onInput: (event: Event) => {
          const value = (event.target as HTMLInputElement).value
          emit('update:modelValue', value)
          emit('input', value)
        },
        onChange: (event: Event) => emit('change', (event.target as HTMLInputElement).value),
        onBlur: (event: FocusEvent) => emit('blur', event),
        onFocus: (event: FocusEvent) => emit('focus', event),
        onKeyup: (event: KeyboardEvent) => emit('keyup', event),
      })
      if (!slots.prefix && !slots.suffix && !slots.prepend && !slots.append) return control
      return h('div', { class: 'flex w-full items-stretch [&>input]:rounded-none [&>input]:first:rounded-l-md [&>input]:last:rounded-r-md' }, [
        slots.prepend ? h('span', { class: 'flex items-center rounded-l-md border border-r-0 bg-muted px-3 text-sm text-muted-foreground' }, slots.prepend()) : null,
        slots.prefix ? h('span', { class: 'flex items-center border-y border-l px-2 text-muted-foreground' }, slots.prefix()) : null,
        control,
        slots.suffix ? h('span', { class: 'flex items-center border-y border-r px-2 text-muted-foreground' }, slots.suffix()) : null,
        slots.append ? h('span', { class: 'flex items-center rounded-r-md border border-l-0 bg-muted px-3 text-sm text-muted-foreground' }, slots.append()) : null,
      ])
    }
  },
})

const UiInputNumber = defineComponent({
  name: 'UiInputNumber',
  props: {
    modelValue: Number,
    min: Number,
    max: Number,
    step: { type: Number, default: 1 },
    disabled: Boolean,
  },
  emits: ['update:modelValue', 'change'],
  setup(props, { emit, attrs }) {
    return () => h('input', {
      ...attrs,
      type: 'number',
      value: props.modelValue,
      min: props.min,
      max: props.max,
      step: props.step,
      disabled: props.disabled,
      class: cn('h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm outline-none focus:border-ring focus:ring-2 focus:ring-ring/40', attrs.class as string),
      onInput: (event: Event) => emit('update:modelValue', Number((event.target as HTMLInputElement).value)),
      onChange: (event: Event) => emit('change', Number((event.target as HTMLInputElement).value)),
    })
  },
})

const UiOption = defineComponent({
  name: 'UiOption',
  props: { label: [String, Number], value: valueProp(), disabled: Boolean },
  setup(props, { slots }) {
    return () => h('option', { value: props.value as string | number, disabled: props.disabled }, slots.default?.() || String(props.label ?? props.value ?? ''))
  },
})

const UiOptionGroup = defineComponent({
  name: 'UiOptionGroup',
  props: { label: String },
  setup(props, { slots }) { return () => h('optgroup', { label: props.label }, slots.default?.()) },
})

const UiSelect = defineComponent({
  name: 'UiSelect',
  inheritAttrs: false,
  props: { modelValue: valueProp(''), disabled: Boolean, placeholder: String, multiple: Boolean },
  emits: ['update:modelValue', 'change'],
  setup(props, { slots, emit, attrs }) {
    return () => h('select', {
      ...attrs,
      value: props.modelValue as string | number,
      disabled: props.disabled,
      multiple: props.multiple,
      class: cn('h-9 w-full rounded-md border border-input bg-background px-3 text-sm outline-none focus:border-ring focus:ring-2 focus:ring-ring/40 disabled:opacity-50', attrs.class as string),
      onChange: (event: Event) => {
        const target = event.target as HTMLSelectElement
        const value = props.multiple ? [...target.selectedOptions].map(option => option.value) : target.value
        emit('update:modelValue', value)
        emit('change', value)
      },
    }, [
      props.placeholder ? h('option', { value: '', disabled: true }, props.placeholder) : null,
      slots.default?.(),
    ])
  },
})

interface FormContext { model: LooseRecord; rules: LooseRecord }
const formKey: InjectionKey<FormContext> = Symbol('ui-form')

const UiForm = defineComponent({
  name: 'UiForm',
  props: {
    model: { type: Object as PropType<LooseRecord>, default: () => ({}) },
    rules: { type: Object as PropType<LooseRecord>, default: () => ({}) },
    labelWidth: [String, Number],
    inline: Boolean,
  },
  setup(props, { slots, attrs, expose }) {
    provide(formKey, reactive({ model: props.model, rules: props.rules }))
    const validate = async (callback?: (valid: boolean) => void) => {
      let valid = true
      for (const [field, rawRules] of Object.entries(props.rules || {})) {
        const value = props.model?.[field]
        for (const rule of (Array.isArray(rawRules) ? rawRules : [rawRules]) as Array<Record<string, unknown>>) {
          if (rule.required && (value === '' || value === undefined || value === null || (Array.isArray(value) && !value.length))) valid = false
          if (typeof value === 'string' && typeof rule.min === 'number' && value.length < rule.min) valid = false
          if (typeof value === 'string' && typeof rule.max === 'number' && value.length > rule.max) valid = false
          if (typeof rule.validator === 'function') {
            await new Promise<void>((resolve) => {
              ;(rule.validator as Function)(rule, value, (error?: Error) => { if (error) valid = false; resolve() })
            })
          }
        }
      }
      callback?.(valid)
      return valid
    }
    expose({ validate, validateField: validate, clearValidate: () => undefined, resetFields: () => undefined })
    return () => h('form', { ...attrs, class: cn(props.inline ? 'flex flex-wrap items-start gap-3' : 'grid gap-4', attrs.class as string), onSubmit: (event: Event) => event.preventDefault() }, slots.default?.())
  },
})

const UiFormItem = defineComponent({
  name: 'UiFormItem',
  props: { label: String, prop: String, required: Boolean, error: String, labelWidth: [String, Number] },
  setup(props, { slots, attrs }) {
    return () => h('div', { ...attrs, class: cn('grid gap-2', attrs.class as string) }, [
      props.label || slots.label ? h('label', { class: 'text-sm font-medium leading-none' }, [props.required ? h('span', { class: 'mr-1 text-destructive' }, '*') : null, slots.label?.() || props.label]) : null,
      h('div', { class: 'min-w-0' }, slots.default?.()),
      props.error ? h('p', { class: 'text-sm text-destructive' }, props.error) : null,
    ])
  },
})

const UiSwitch = defineComponent({
  name: 'UiSwitch',
  props: { modelValue: Boolean, disabled: Boolean, activeText: String, inactiveText: String },
  emits: ['update:modelValue', 'change'],
  setup(props, { emit, attrs }) {
    return () => h('label', { class: 'inline-flex items-center gap-2 text-sm' }, [
      props.inactiveText ? h('span', { class: 'text-muted-foreground' }, props.inactiveText) : null,
      h(Switch, { ...attrs, modelValue: props.modelValue, disabled: props.disabled, 'onUpdate:modelValue': (value: boolean) => { emit('update:modelValue', value); emit('change', value) } }),
      props.activeText ? h('span', null, props.activeText) : null,
    ])
  },
})

const radioKey: InjectionKey<{ value: { value: unknown }; update: (value: unknown) => void }> = Symbol('ui-radio')
const UiRadioGroup = defineComponent({
  name: 'UiRadioGroup',
  props: { modelValue: valueProp(), disabled: Boolean },
  emits: ['update:modelValue', 'change'],
  setup(props, { slots, emit, attrs }) {
    const state = computed(() => props.modelValue)
    provide(radioKey, { value: state as unknown as { value: unknown }, update: (value) => { emit('update:modelValue', value); emit('change', value) } })
    return () => h('div', { ...attrs, class: cn('flex flex-wrap items-center gap-2', attrs.class as string) }, slots.default?.())
  },
})

function makeRadio(name: string, button = false) {
  return defineComponent({
    name,
    props: { label: valueProp(), value: valueProp(), disabled: Boolean },
    setup(props, { slots, attrs }) {
      const group = inject(radioKey)
      const optionValue = computed(() => props.value ?? props.label)
      return () => h('label', { ...attrs, class: cn(button ? 'cursor-pointer rounded-md border px-3 py-1.5 text-sm has-[:checked]:border-primary has-[:checked]:bg-primary has-[:checked]:text-primary-foreground' : 'inline-flex cursor-pointer items-center gap-2 text-sm', attrs.class as string) }, [
        h('input', { type: 'radio', class: button ? 'sr-only' : 'size-4 accent-primary', checked: group?.value.value === optionValue.value, disabled: props.disabled, onChange: () => group?.update(optionValue.value) }),
        slots.default?.() || String(props.label ?? props.value ?? ''),
      ])
    },
  })
}

const UiRadio = makeRadio('UiRadio')
const UiRadioButton = makeRadio('UiRadioButton', true)

const UiCheckbox = defineComponent({
  name: 'UiCheckbox',
  props: { modelValue: valueProp(false), label: valueProp(), disabled: Boolean },
  emits: ['update:modelValue', 'change'],
  setup(props, { slots, emit, attrs }) {
    return () => h('label', { ...attrs, class: cn('inline-flex cursor-pointer items-center gap-2 text-sm', attrs.class as string) }, [
      h('input', { type: 'checkbox', class: 'size-4 accent-primary', checked: Boolean(props.modelValue), disabled: props.disabled, onChange: (event: Event) => { const value = (event.target as HTMLInputElement).checked; emit('update:modelValue', value); emit('change', value) } }),
      slots.default?.() || (props.label != null ? String(props.label) : null),
    ])
  },
})

interface RegisteredColumn { id: number; props: LooseRecord; slots: Record<string, Function> }
const tableKey: InjectionKey<{ register: (column: RegisteredColumn) => void; remove: (id: number) => void }> = Symbol('ui-table')

const UiTableColumn = defineComponent({
  name: 'UiTableColumn',
  props: { prop: String, label: String, width: [String, Number], minWidth: [String, Number], align: String, fixed: [String, Boolean], type: String },
  setup(props, { slots }) {
    const table = inject(tableKey)
    const id = getCurrentInstance()?.uid || Math.random()
    table?.register({ id, props: props as unknown as LooseRecord, slots })
    watch(props, () => table?.register({ id, props: props as unknown as LooseRecord, slots }), { deep: true })
    onBeforeUnmount(() => table?.remove(id))
    return () => null
  },
})

const UiTable = defineComponent({
  name: 'UiTable',
  props: { data: { type: Array as PropType<LooseRecord[]>, default: () => [] }, emptyText: { type: String, default: '暂无数据' }, rowKey: [String, Function], height: [String, Number], maxHeight: [String, Number] },
  emits: ['row-click', 'row-dblclick', 'selection-change'],
  setup(props, { slots, emit, attrs }) {
    const columns = reactive<RegisteredColumn[]>([])
    provide(tableKey, {
      register(column) { const index = columns.findIndex(item => item.id === column.id); if (index >= 0) columns[index] = column; else columns.push(column) },
      remove(id) { const index = columns.findIndex(item => item.id === id); if (index >= 0) columns.splice(index, 1) },
    })
    const cellValue = (row: LooseRecord, column: RegisteredColumn, index: number) => {
      if (column.slots.default) return column.slots.default({ row, $index: index, column: column.props })
      return column.props.prop ? row[String(column.props.prop)] as never : ''
    }
    return () => h('div', { ...attrs, class: cn('relative w-full overflow-auto rounded-md border', attrs.class as string), style: { maxHeight: props.maxHeight || props.height } }, [
      h('table', { class: 'w-full caption-bottom text-sm' }, [
        h('thead', { class: 'border-b bg-muted text-xs' }, [h('tr', null, columns.map(column => h('th', { class: 'h-10 px-3 text-left align-middle font-medium text-muted-foreground', style: { width: column.props.width ? `${column.props.width}px` : undefined, minWidth: column.props.minWidth ? `${column.props.minWidth}px` : undefined, textAlign: column.props.align as string } }, column.slots.header?.({ column: column.props }) || String(column.props.label || ''))))]),
        h('tbody', { class: 'divide-y' }, props.data.length ? props.data.map((row, index) => h('tr', { class: 'transition-colors hover:bg-muted/35', onClick: () => emit('row-click', row), onDblclick: () => emit('row-dblclick', row) }, columns.map(column => h('td', { class: 'px-3 py-3.5 align-middle', style: { textAlign: column.props.align as string } }, cellValue(row, column, index))))) : [h('tr', null, [h('td', { colspan: Math.max(columns.length, 1), class: 'h-28 text-center text-muted-foreground' }, props.emptyText)])]),
      ]),
      h('div', { class: 'hidden' }, slots.default?.()),
    ])
  },
})

interface RegisteredItem { id: number; props: LooseRecord; slots: Record<string, Function> }
function registry(key: InjectionKey<{ register: (item: RegisteredItem) => void; remove: (id: number) => void }>) {
  const items = reactive<RegisteredItem[]>([])
  provide(key, { register(item) { const index = items.findIndex(value => value.id === item.id); if (index >= 0) items[index] = item; else items.push(item) }, remove(id) { const index = items.findIndex(value => value.id === id); if (index >= 0) items.splice(index, 1) } })
  return items
}

const tabsKey: InjectionKey<{ register: (item: RegisteredItem) => void; remove: (id: number) => void }> = Symbol('ui-tabs')
const UiTabPane = defineComponent({
  name: 'UiTabPane', props: { label: String, name: valueProp() },
  setup(props, { slots }) { const owner = inject(tabsKey); const id = getCurrentInstance()?.uid || Math.random(); owner?.register({ id, props: props as unknown as LooseRecord, slots }); onBeforeUnmount(() => owner?.remove(id)); return () => null },
})
const UiTabs = defineComponent({
  name: 'UiTabs', props: { modelValue: valueProp(), type: String }, emits: ['update:modelValue', 'tab-change'],
  setup(props, { slots, emit, attrs }) { const items = registry(tabsKey); const select = (value: unknown) => { emit('update:modelValue', value); emit('tab-change', value) }; return () => h('div', { ...attrs, class: cn('w-full', attrs.class as string) }, [h('div', { class: 'inline-flex h-9 items-center rounded-lg bg-muted p-1 text-muted-foreground' }, items.map(item => h('button', { type: 'button', class: cn('rounded-md px-3 py-1 text-sm font-medium', props.modelValue === item.props.name && 'bg-background text-foreground shadow-sm'), onClick: () => select(item.props.name) }, String(item.props.label || item.props.name || '')))), h('div', { class: 'mt-4' }, items.find(item => item.props.name === props.modelValue)?.slots.default?.()), h('div', { class: 'hidden' }, slots.default?.())]) },
})

const stepsKey: InjectionKey<{ register: (item: RegisteredItem) => void; remove: (id: number) => void }> = Symbol('ui-steps')
const UiStep = defineComponent({
  name: 'UiStep',
  props: { title: String, description: String, icon: Object, status: String },
  setup(props, { slots }) {
    const owner = inject(stepsKey)
    const id = getCurrentInstance()?.uid || Math.random()
    owner?.register({ id, props: props as unknown as LooseRecord, slots })
    watch(props, () => owner?.register({ id, props: props as unknown as LooseRecord, slots }), { deep: true })
    onBeforeUnmount(() => owner?.remove(id))
    return () => null
  },
})

const UiSteps = defineComponent({
  name: 'UiSteps',
  props: {
    active: { type: Number, default: 0 },
    finishStatus: { type: String, default: 'finish' },
    alignCenter: Boolean,
    direction: { type: String, default: 'horizontal' },
  },
  setup(props, { slots, attrs }) {
    const items = registry(stepsKey)
    const stepStatus = (item: RegisteredItem, index: number) => {
      if (item.props.status) return String(item.props.status)
      if (index < props.active) return props.finishStatus === 'success' ? 'success' : 'finish'
      if (index === props.active) return 'process'
      return 'wait'
    }
    const marker = (item: RegisteredItem, index: number, status: string) => {
      const icon = item.slots.icon?.() || (item.props.icon ? h(item.props.icon as Component) : null)
      const content = status === 'success'
        ? h(Check, { class: 'size-4' })
        : icon || String(index + 1)
      return h('span', {
        class: cn(
          'relative z-10 grid size-8 shrink-0 place-items-center rounded-full border bg-background text-xs font-semibold transition-colors',
          status === 'success' && 'border-primary bg-primary text-primary-foreground',
          status === 'finish' && 'border-primary bg-primary/15 text-primary',
          status === 'process' && 'border-primary bg-primary/10 text-primary ring-4 ring-primary/10',
          status === 'wait' && 'border-border text-muted-foreground',
          status === 'error' && 'border-destructive bg-destructive/10 text-destructive',
          '[&>svg]:size-4',
        ),
      }, content)
    }
    const content = (item: RegisteredItem, status: string) => h('div', {
      class: cn('min-w-0', props.alignCenter && props.direction !== 'vertical' && 'text-center'),
    }, [
      h('div', {
        class: cn(
          'text-sm font-medium leading-5',
          status === 'process' && 'text-primary',
          status === 'wait' && 'text-muted-foreground',
          status === 'error' && 'text-destructive',
        ),
      }, String(item.props.title || '')),
      item.props.description
        ? h('div', { class: 'mt-0.5 text-xs leading-4 text-muted-foreground' }, String(item.props.description))
        : null,
    ])

    return () => {
      const vertical = props.direction === 'vertical'
      const steps = items.map((item, index) => {
        const status = stepStatus(item, index)
        if (vertical) {
          return h('div', {
            class: 'ui-step relative flex min-w-0 gap-3 pb-6 last:pb-0',
            'data-status': status,
            'aria-current': status === 'process' ? 'step' : undefined,
          }, [
            index < items.length - 1 ? h('span', {
              class: cn(
                'absolute bottom-0 left-[15px] top-8 w-px bg-border',
                index < props.active && 'bg-primary',
              ),
            }) : null,
            marker(item, index, status),
            content(item, status),
          ])
        }
        return h('div', {
          class: 'ui-step relative min-w-32 px-2',
          'data-status': status,
          'aria-current': status === 'process' ? 'step' : undefined,
        }, [
          index < items.length - 1 ? h('span', {
            class: cn(
              'absolute left-[calc(50%+1.5rem)] right-[calc(-50%+1.5rem)] top-[15px] h-px bg-border',
              index < props.active && 'bg-primary',
            ),
          }) : null,
          h('div', { class: cn('flex flex-col gap-2', props.alignCenter ? 'items-center text-center' : 'items-start') }, [
            marker(item, index, status),
            content(item, status),
          ]),
        ])
      })
      return h('div', {
        ...attrs,
        class: cn(
          'ui-steps w-full',
          vertical ? 'flex flex-col' : 'grid min-w-max overflow-visible py-1',
          attrs.class as string,
        ),
        style: vertical ? undefined : { gridTemplateColumns: `repeat(${Math.max(items.length, 1)}, minmax(8rem, 1fr))` },
      }, [steps, h('div', { class: 'hidden' }, slots.default?.())])
    }
  },
})

const UiTag = defineComponent({ name: 'UiTag', props: { type: String, effect: String, size: String, closable: Boolean }, emits: ['close'], setup(props, { slots, emit, attrs }) { return () => h(Badge, { ...attrs, variant: props.type === 'danger' ? 'destructive' : props.type === 'success' ? 'default' : 'secondary', class: cn(props.type === 'warning' && 'bg-amber-500/15 text-amber-400', props.type === 'info' && 'bg-blue-500/15 text-blue-400', attrs.class as string) }, { default: () => [slots.default?.(), props.closable ? h('button', { class: 'ml-1', onClick: () => emit('close') }, '×') : null] }) } })
const UiAlert = defineComponent({ name: 'UiAlert', props: { title: String, description: String, type: String, closable: Boolean, showIcon: Boolean }, setup(props, { slots, attrs }) { return () => h('div', { ...attrs, role: 'alert', class: cn('rounded-lg border p-3 text-sm', props.type === 'error' && 'border-red-500/40 bg-red-500/10 text-red-200', props.type === 'warning' && 'border-amber-500/40 bg-amber-500/10 text-amber-100', props.type === 'success' && 'border-emerald-500/40 bg-emerald-500/10 text-emerald-100', props.type === 'info' && 'border-blue-500/40 bg-blue-500/10 text-blue-100', attrs.class as string) }, [props.title || slots.title ? h('div', { class: 'mb-1 font-medium' }, slots.title?.() || props.title) : null, h('div', { class: props.title ? 'mt-1 text-current/80' : '' }, slots.default?.() || props.description)]) } })
const UiText = defineComponent({ name: 'UiText', props: { type: String, size: String, truncated: Boolean, tag: { type: String, default: 'span' } }, setup(props, { slots, attrs }) { return () => h(props.tag, { ...attrs, class: cn(props.type === 'danger' && 'text-destructive', props.type === 'success' && 'text-emerald-400', props.type === 'warning' && 'text-amber-400', props.type === 'info' && 'text-blue-400', props.truncated && 'truncate', attrs.class as string) }, slots.default?.()) } })
const UiLink = defineComponent({ name: 'UiLink', props: { href: String, target: String, type: String, underline: { type: Boolean, default: true }, disabled: Boolean }, setup(props, { slots, attrs }) { return () => h('a', { ...attrs, href: props.disabled ? undefined : props.href, target: props.target, class: cn('text-primary underline-offset-4 hover:underline', props.disabled && 'pointer-events-none opacity-50', attrs.class as string) }, slots.default?.()) } })
const UiEmpty = defineComponent({ name: 'UiEmpty', props: { description: { type: String, default: '暂无数据' }, imageSize: Number }, setup(props, { slots, attrs }) { return () => h('div', { ...attrs, class: cn('grid min-h-32 place-items-center p-6 text-center text-sm text-muted-foreground', attrs.class as string) }, [slots.image?.(), h('p', null, props.description), slots.default?.()]) } })
const UiProgress = defineComponent({ name: 'UiProgress', props: { percentage: { type: Number, default: 0 }, status: String, strokeWidth: Number, textInside: Boolean, showText: { type: Boolean, default: true }, color: String }, setup(props, { attrs }) { return () => h('div', { ...attrs, class: cn('flex items-center gap-3', attrs.class as string) }, [h(Progress, { modelValue: props.percentage, class: 'flex-1' }), props.showText ? h('span', { class: 'w-12 text-right text-xs text-muted-foreground' }, `${Math.round(props.percentage)}%`) : null]) } })
const UiTooltip = defineComponent({ name: 'UiTooltip', props: { content: String, placement: String, disabled: Boolean }, setup(props, { slots, attrs }) { return () => h('span', { ...attrs, title: props.disabled ? undefined : props.content, class: cn('inline-flex', attrs.class as string) }, slots.default?.()) } })

const UiDatePicker = defineComponent({
  name: 'UiDatePicker',
  props: { modelValue: valueProp(), type: String, startPlaceholder: String, endPlaceholder: String, placeholder: String, disabled: Boolean },
  emits: ['update:modelValue', 'change'],
  setup(props, { emit, attrs }) {
    const updateRange = (index: number, value: string) => { const current = Array.isArray(props.modelValue) ? [...props.modelValue] : ['', '']; current[index] = value; emit('update:modelValue', current); emit('change', current) }
    return () => props.type?.includes('range') ? h('div', { class: 'grid gap-2 sm:grid-cols-2' }, [0, 1].map(index => h('input', { disabled: props.disabled, 'aria-label': index ? props.endPlaceholder : props.startPlaceholder, type: props.type.includes('datetime') ? 'datetime-local' : 'date', value: Array.isArray(props.modelValue) ? props.modelValue[index] : '', placeholder: index ? props.endPlaceholder : props.startPlaceholder, class: 'h-9 min-w-0 rounded-md border border-input bg-background px-2 text-sm disabled:opacity-50', onInput: (event: Event) => updateRange(index, (event.target as HTMLInputElement).value) }))) : h('input', { ...attrs, type: props.type?.includes('datetime') ? 'datetime-local' : 'date', value: props.modelValue as string, disabled: props.disabled, class: cn('h-9 rounded-md border border-input bg-background px-3 text-sm', attrs.class as string), onInput: (event: Event) => { const value = (event.target as HTMLInputElement).value; emit('update:modelValue', value); emit('change', value) } })
  },
})

interface UploadFileItem {
  name: string
  size: number
  raw: File
}

const UiUpload = defineComponent({
  name: 'UiUpload',
  props: {
    action: String,
    autoUpload: Boolean,
    showFileList: { type: Boolean, default: true },
    accept: String,
    multiple: Boolean,
    drag: Boolean,
    limit: Number,
    disabled: Boolean,
    onChange: Function,
    onRemove: Function,
    beforeUpload: Function,
    beforeRemove: Function,
    httpRequest: Function,
  },
  emits: ['change', 'remove', 'exceed'],
  setup(props, { slots, emit, attrs, expose }) {
    const input = ref<HTMLInputElement>()
    const files = ref<UploadFileItem[]>([])
    const dragging = ref(false)

    const formatFileSize = (size: number) => {
      if (size < 1024) return `${size} B`
      if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`
      return `${(size / 1024 / 1024).toFixed(1)} MB`
    }

    const clearFiles = () => {
      files.value = []
      if (input.value) input.value.value = ''
    }

    const notifyChange = (file: UploadFileItem) => {
      if (props.onChange) props.onChange(file, files.value)
      else emit('change', file, files.value)
    }

    const notifyRemove = (file: UploadFileItem) => {
      if (props.onRemove) props.onRemove(file, files.value)
      else emit('remove', file, files.value)
    }

    const selectFiles = (selected: File[]) => {
      if (!selected.length || props.disabled) return
      const nextFiles = selected.map(raw => ({ name: raw.name, size: raw.size, raw }))
      if (props.limit && (props.multiple ? files.value.length + nextFiles.length : nextFiles.length) > props.limit) {
        emit('exceed', selected, files.value)
        return
      }
      files.value = props.multiple ? [...files.value, ...nextFiles] : nextFiles.slice(0, 1)
      nextFiles.forEach(notifyChange)
      if (input.value) input.value.value = ''
    }

    const change = (event: Event) => selectFiles([...((event.target as HTMLInputElement).files || [])])

    const removeFile = async (file: UploadFileItem) => {
      const allowed = await props.beforeRemove?.(file, files.value)
      if (allowed === false) return
      files.value = files.value.filter(item => item !== file)
      notifyRemove(file)
    }

    const openFileDialog = () => {
      if (!props.disabled) input.value?.click()
    }

    expose({
      clearFiles,
      open: openFileDialog,
      submit: () => files.value.forEach(file => props.httpRequest?.({ file: file.raw })),
    })

    return () => h('div', {
      ...attrs,
      class: cn('ui-upload w-full space-y-2', attrs.class as string),
    }, [
      h('input', {
        ref: input,
        type: 'file',
        class: 'sr-only',
        accept: props.accept,
        multiple: props.multiple,
        disabled: props.disabled,
        onChange: change,
      }),
      h('div', {
        role: 'button',
        tabindex: props.disabled ? -1 : 0,
        class: cn(
          'group flex min-h-28 w-full cursor-pointer flex-col items-center justify-center rounded-lg border border-dashed border-border bg-muted/20 px-5 py-5 text-center transition-colors hover:border-primary/60 hover:bg-primary/5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/50',
          dragging.value && 'border-primary bg-primary/10',
          props.disabled && 'pointer-events-none cursor-not-allowed opacity-50',
        ),
        onClick: openFileDialog,
        onKeydown: (event: KeyboardEvent) => {
          if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault()
            openFileDialog()
          }
        },
        onDragenter: (event: DragEvent) => { event.preventDefault(); dragging.value = true },
        onDragover: (event: DragEvent) => { event.preventDefault(); dragging.value = true },
        onDragleave: (event: DragEvent) => {
          event.preventDefault()
          if (event.currentTarget === event.target) dragging.value = false
        },
        onDrop: (event: DragEvent) => {
          event.preventDefault()
          dragging.value = false
          selectFiles([...(event.dataTransfer?.files || [])])
        },
      }, [
        h('span', { class: 'mb-3 grid size-10 place-items-center rounded-full bg-primary/10 text-primary' }, [
          h(UploadCloud, { class: 'size-5' }),
        ]),
        h('p', { class: 'text-sm font-medium' }, props.multiple ? '拖拽文件到这里批量上传' : '拖拽文件到这里上传'),
        h('p', { class: 'mt-1 text-xs text-muted-foreground' }, '也可以点击下方按钮选择文件'),
        h('div', {
          class: 'mt-3',
          onClick: (event: MouseEvent) => { event.stopPropagation(); openFileDialog() },
        },
          slots.trigger?.() || slots.default?.() || h(Button, { type: 'button', variant: 'secondary' }, () => '选择文件')),
      ]),
      props.showFileList && files.value.length
        ? h('div', { class: 'grid gap-2' }, files.value.map(file => h('div', {
          key: `${file.name}-${file.size}-${file.raw.lastModified}`,
          class: 'flex items-center gap-3 rounded-md border bg-background px-3 py-2',
        }, [
          h(FileArchive, { class: 'size-4 shrink-0 text-primary' }),
          h('div', { class: 'min-w-0 flex-1' }, [
            h('p', { class: 'truncate text-sm font-medium', title: file.name }, file.name),
            h('p', { class: 'text-xs text-muted-foreground' }, formatFileSize(file.size)),
          ]),
          h('button', {
            type: 'button',
            class: 'grid size-7 shrink-0 place-items-center rounded-md text-muted-foreground transition-colors hover:bg-destructive/10 hover:text-destructive',
            'aria-label': `移除 ${file.name}`,
            disabled: props.disabled,
            onClick: (event: MouseEvent) => { event.stopPropagation(); void removeFile(file) },
          }, [h(X, { class: 'size-4' })]),
        ])))
        : null,
      slots.tip ? h('div', { class: 'text-xs leading-relaxed text-muted-foreground' }, slots.tip()) : null,
    ])
  },
})

const components: Record<string, Component> = {
  UiButton, UiIcon, UiCard, UiDialog, UiInput, UiInputNumber, UiSelect, UiOption, UiOptionGroup,
  UiForm, UiFormItem, UiSwitch, UiRadioGroup, UiRadio, UiRadioButton, UiCheckbox,
  UiTable, UiTableColumn, UiTabs, UiTabPane,
  UiSteps, UiStep, UiTag, UiAlert, UiText, UiLink, UiEmpty, UiProgress,
  UiTooltip, UiDatePicker, UiUpload,
}

export { UiDialog, UiStep, UiSteps, UiUpload }

export function installAppCompat(app: App) {
  Object.entries(components).forEach(([name, component]) => app.component(name, component))
}
