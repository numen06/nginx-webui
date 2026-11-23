import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import Nginx from './Nginx.vue'
import { nginxApi } from '@/api/nginx'
import { installAppCompat } from '@/components/app/compat'

vi.mock('@/api/nginx', () => ({
  nginxApi: { listVersions: vi.fn(), getLatestVersions: vi.fn() },
}))

vi.mock('@/lib/feedback', () => ({
  ElMessage: { success: vi.fn(), warning: vi.fn(), error: vi.fn() },
  ElMessageBox: { confirm: vi.fn() },
}))

describe('engine selection', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(nginxApi.listVersions).mockResolvedValue([])
    vi.mocked(nginxApi.getLatestVersions).mockResolvedValue({ success: true, versions: ['1.31.8'] })
  })

  it('accepts a manually entered Tengine release and builds its own source URL', async () => {
    const wrapper = mount(Nginx, { global: { plugins: [{ install: installAppCompat }] } })
    await flushPromises()
    await wrapper.findAll('button').find(button => button.text().includes('在线下载源码包'))!.trigger('click')
    await flushPromises()
    const dialog = document.querySelector('[role="dialog"]')!
    const select = dialog.querySelector('select')!
    select.value = 'tengine'
    select.dispatchEvent(new Event('change', { bubbles: true }))
    await flushPromises()
    const version = dialog.querySelector<HTMLInputElement>('input[aria-label="引擎版本号"]')!
    version.value = '3.2.0-rc6'
    version.dispatchEvent(new Event('input', { bubbles: true }))
    await flushPromises()
    expect(dialog.querySelector('textarea')!.value).toBe('https://github.com/alibaba/tengine/archive/refs/tags/3.2.0-rc6.tar.gz')
    expect(dialog.textContent).toContain('预发布版本')
    wrapper.unmount()
  })
})
