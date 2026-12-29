import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, fillItem, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the items, the fields and the shell, which the pages share.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-09T09:00:00+13:00'));
  await page.goto('./#/invoice/terms-and-notes/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Terms and Notes receipt');
});

test('starts with today', async ({ page }) => {
  await expect(page.getByLabel('Date of payment')).toHaveValue('2027-03-09');
  await expect(page.getByLabel('Date of payment')).toHaveAccessibleDescription(/Prints as March 9, 2027/);
});

test('shows the totals as the receipt prints them', async ({ page }) => {
  await fillItem(item(page, 1), 'Pottery', '80', '2');
  await page.getByLabel('Discount', { exact: true }).fill('3,5');

  await expect(total(page, 'Subtotal')).toHaveText('$160.00');
  await expect(total(page, 'Discount')).toHaveText('-$3.50');
  await expect(total(page, 'Total (USD)')).toHaveText('$156.50');
  await expect(total(page, 'Amount Paid (USD)')).toHaveText('$156.50');

  await page.getByLabel('Print the total above the amount paid').uncheck();

  await expect(total(page, 'Total (USD)')).toHaveCount(0);
  await expect(total(page, 'Amount Paid (USD)')).toHaveText('$156.50');
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a warning and an error`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Seller name').focus();
    await page.getByLabel('Discount', { exact: true }).fill('-1');
    await page.getByLabel('Discount', { exact: true }).blur();
    await expect(page.getByText('1 value needs correction.')).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

for (const width of [320, 800, 1280]) {
  test(`fits a window ${String(width)} pixels wide with long texts and amounts`, async ({ page }) => {
    await page.setViewportSize({ width, height: 568 });
    await chooseCurrency(page, 'KWD');
    await fillItem(item(page, 1), 'W'.repeat(80), '999999999999.999999', '999999999.999999');
    await expect(total(page, 'Subtotal')).toHaveText('KWD 999,999,999,999,998,999,000.000');

    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

    expect(overflow).toBeLessThanOrEqual(0);
  });
}
