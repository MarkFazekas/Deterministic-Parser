import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, fillItem, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the items, the fields and the shell, which all pages share.

// Without animations, which would leave colours and positions half way.
test.use({ contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  await page.goto('./#/invoice/transaction-details/0002');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Transaction details');
});

test('calculates the amounts as the document prints them', async ({ page }) => {
  await fillItem(item(page, 1), 'Course', '10.555', '3');
  await page.getByLabel('Shipping', { exact: true }).fill('7');
  await page.getByLabel('Discount', { exact: true }).fill('1,67');
  await page.getByLabel('Transaction fee', { exact: true }).fill('2');

  await expect(total(page, 'Purchase Total')).toHaveText('-$31,67 USD');
  await expect(total(page, 'Gross Amount')).toHaveText('-$37,00 USD');
  await expect(total(page, 'Net Amount')).toHaveText('-$39,00 USD');
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with an error`, async ({ page }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Underlined words about help').fill('x');
    await page.getByLabel('Underlined words about help').blur();
    await expect(page.getByText('1 value needs correction.')).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

for (const width of [320, 800, 1280]) {
  test(`fits a window ${String(width)} pixels wide with long texts and amounts`, async ({ page }) => {
    await page.setViewportSize({ width, height: 568 });
    await chooseCurrency(page, 'KWD');
    await item(page, 1).getByLabel('Item ID').fill('W'.repeat(30));
    await fillItem(item(page, 1), 'W'.repeat(80), '999999999999.999999', '999999999.999999');
    await page.getByLabel('Provider name').fill('W'.repeat(80));
    await expect(total(page, 'Gross Amount')).toHaveText('-999 999 999 999 998 999 000,000 KWD');

    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

    expect(overflow).toBeLessThanOrEqual(0);
  });
}
