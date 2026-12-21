import { expect, test } from '@playwright/test'
import { installApiFixture, login } from './fixtures'

const admin = {
  id: 1,
  username: 'admin',
  is_admin: true,
  is_active: true,
  created_at: '2026-07-13T08:00:00',
}

test('charts have a visible drawing area and the console adapts to narrow screens', async ({ page, isMobile }) => {
  await installApiFixture(page, admin)
  await page.route('**/api/statistics/trend?*', route => route.fulfill({
    json: { success: true, hourly_trend: { hours: ['2026-07-13 15:00', '2026-07-13 15:05'], counts: [20, 22] } },
  }))
  await page.route('**/api/statistics/status-distribution?*', route => route.fulfill({
    json: { success: true, status_distribution: { 200: 40, 502: 2 } },
  }))
  await login(page)
  const charts = page.locator('.page-shell canvas')
  await expect(charts).toHaveCount(2)
  for (const chart of await charts.all()) await expect(chart).toBeVisible()
  await expect(page.getByText('HTTP 502')).toBeVisible()
  await page.getByRole('button', { name: '24 小时' }).click()
  await expect(page.getByRole('button', { name: '24 小时' })).toHaveAttribute('aria-pressed', 'true')
  if (isMobile) await page.getByRole('button', { name: '切换导航栏' }).click()
  await page.getByRole('link', { name: '用户管理', exact: true }).click()
  await expect(page.locator('.page-title')).toHaveText('用户管理')
  await expect(page.getByRole('dialog')).toHaveCount(0)
})

test('quick navigation respects account permissions and opens a matching page', async ({ page }) => {
  await installApiFixture(page, { ...admin, username: 'viewer', is_admin: false })
  await login(page)
  await page.getByRole('button', { name: '搜索页面' }).click()
  const search = page.getByRole('dialog')
  await expect(search.getByText('用户管理')).toHaveCount(0)
  await expect(search.getByText('证书 DNS 配置')).toHaveCount(0)
  const input = search.getByRole('textbox')
  await input.fill('用户中心')
  await input.press('Enter')
  await expect(page).toHaveURL(/\/profile$/)
})

test('certificate search filters domains and expands file paths', async ({ page }) => {
  await installApiFixture(page, admin)
  await page.route('**/api/certificates', route => route.fulfill({
    json: {
      success: true,
      certificates: ['docs.example.com', 'api.example.com'].map((domain, id) => ({
        id, domain, status: 'issued', cert_path: '/ssl/' + domain + '/fullchain.pem',
      })),
    },
  }))
  await login(page)
  await page.goto('/certificates')
  const rows = page.getByRole('article')
  await expect(rows).toHaveCount(2)
  await page.getByRole('searchbox', { name: '搜索域名' }).fill('API.')
  await expect(rows).toHaveCount(1)
  await rows.getByText('证书与私钥路径').click()
  await expect(rows.getByText('/ssl/api.example.com/fullchain.pem')).toBeVisible()
})
