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
