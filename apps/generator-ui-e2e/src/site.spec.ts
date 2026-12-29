import { AxeBuilder } from '@axe-core/playwright';

import { expect, test } from './test';

const siteUrl = '../';

test('the start page of the site leads to the generator', async ({ page }) => {
  await page.goto(siteUrl);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Deterministic Parser');
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations).toStrictEqual([]);

  await page.getByRole('link', { name: 'Document Generator' }).click();

  await expect(page).toHaveURL(/\/generator\/(?:#\/)?$/);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Choose a template');
});

test('an old link to a page of the generator still opens it, also after a reload', async ({ page }) => {
  await page.goto(`${siteUrl}#/invoice/wise-web/0001`);

  await expect(page).toHaveURL(/\/generator\/#\/invoice\/wise-web\/0001$/);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Wise Web invoice');

  await page.reload();
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Wise Web invoice');
});

test('an old link opens the generator in a tab that already shows the start page', async ({ page }) => {
  await page.goto(siteUrl);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Deterministic Parser');

  await page.goto(`${siteUrl}#/invoice/wise-web/0001`);

  await expect(page).toHaveURL(/\/generator\/#\/invoice\/wise-web\/0001$/);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Wise Web invoice');
});

test('the page leads to the licences of what it is made of', async ({ page }) => {
  await page.goto('./');
  await page.getByRole('contentinfo').getByRole('link', { name: 'Open-source licences' }).click();

  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Open-source licences');
  await expect(page.getByRole('heading', { level: 2, name: 'Document Generator: web page' })).toBeVisible();
  await expect(page.getByRole('heading', { level: 3, name: /^@angular\/core / }).first()).toBeVisible();
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations).toStrictEqual([]);
});
