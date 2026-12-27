import { AxeBuilder } from '@axe-core/playwright';
// Not the shared `test`, because the browser reports the missing file as an error of the page.
import { expect, type Page, test } from '@playwright/test';

/** Makes every script fail that the start page does not load, which are those of the template pages. */
async function hidePages(page: Page): Promise<void> {
  const shellScripts = new Set<string>();
  page.on('request', (request) => shellScripts.add(request.url()));
  await page.goto('./');
  await expect(page.getByRole('navigation', { name: 'Templates' })).toBeVisible();
  page.removeAllListeners('request');
  await page.route('**/*.js', (route) =>
    shellScripts.has(route.request().url()) ? route.continue() : route.fulfill({ status: 404 }),
  );
}

test.beforeEach(async ({ page }) => {
  await hidePages(page);
});

test('offers to reload when the page of a chosen template is missing', async ({ page }) => {
  await page.getByRole('link', { name: 'Invoice / Wise Web / 0001' }).click();
  await expect(page.getByRole('alert')).toContainText('This page could not be loaded');

  await page.unrouteAll();
  await page.getByRole('button', { name: 'Reload' }).click();

  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Wise Web invoice');
});

test('offers to reload when the page of a direct address is missing', async ({ page }) => {
  // From elsewhere, because a change of the part after `#` alone does not load the document again.
  await page.goto('about:blank');
  await page.goto('./#/invoice/wise-web/0001');
  await expect(page.getByRole('alert')).toContainText('This page could not be loaded');
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations).toStrictEqual([]);

  await page.unrouteAll();
  await page.getByRole('button', { name: 'Reload' }).click();

  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Wise Web invoice');
});
