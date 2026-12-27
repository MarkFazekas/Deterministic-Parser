import { AxeBuilder } from '@axe-core/playwright';
// Not the shared `test`, because the browser reports the missing file as an error of the page.
import { expect, test } from '@playwright/test';

const pageFile = '**/example-page-*.js';

test.beforeEach(async ({ page }) => {
  await page.route(pageFile, (route) => route.fulfill({ status: 404 }));
});

test('offers to reload when the page of a chosen template is missing', async ({ page }) => {
  await page.goto('./');
  await page.getByRole('link', { name: 'Invoice / Wise Web / 0001' }).click();
  await expect(page.getByRole('alert')).toContainText('This page could not be loaded');

  await page.unroute(pageFile);
  await page.getByRole('button', { name: 'Reload' }).click();

  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Example form');
});

test('offers to reload when the page of a direct address is missing', async ({ page }) => {
  await page.goto('./#/invoice/wise-web/0001');
  await expect(page.getByRole('alert')).toContainText('This page could not be loaded');
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations).toStrictEqual([]);

  await page.unroute(pageFile);
  await page.getByRole('button', { name: 'Reload' }).click();

  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Example form');
});
