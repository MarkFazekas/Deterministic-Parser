import { AxeBuilder } from '@axe-core/playwright';

import { expect, test } from './test';

test('the start page of the site leads to the parser', async ({ page }) => {
  await page.goto('../');
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations).toStrictEqual([]);

  await page.getByRole('link', { name: 'PDF Parser' }).click();

  await expect(page).toHaveURL(/\/parser\/$/);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('PDF Parser');
});

test('the page leads to the licences of what it is made of', async ({ page }) => {
  await page.goto('./');
  await page.getByRole('contentinfo').getByRole('link', { name: 'Open-source licences' }).click();

  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Open-source licences');
  await expect(page.getByRole('heading', { level: 2, name: 'PDF Parser: web page' })).toBeVisible();
  await expect(page.getByRole('heading', { level: 3, name: /^@angular\/core / }).first()).toBeVisible();
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations).toStrictEqual([]);
});
