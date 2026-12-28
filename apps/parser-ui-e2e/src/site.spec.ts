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
