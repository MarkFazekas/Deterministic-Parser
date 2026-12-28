import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, fillItem, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the items, the fields and the shell, which the pages share.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-14T09:00:00+13:00'));
  await page.goto('./#/invoice/hotmart/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Hotmart invoice');
});

test('starts with today, and shows both dates as printed', async ({ page }) => {
  await expect(page.getByLabel('Date of issue')).toHaveValue('2027-03-14');
  await expect(page.getByLabel('Date of issue')).toHaveAccessibleDescription(
    /Prints as 14\/03\/2027 \(14 March 2027\)/,
  );
  await page.getByLabel('Date of purchase').fill('2027-03-12');
  await expect(page.getByLabel('Date of purchase')).toHaveAccessibleDescription('Prints as 12/03/2027 (12 March 2027)');
});

test('shows the totals as the invoice prints them', async ({ page }) => {
  await fillItem(item(page, 1), 'Course', '80', '2');
  await page.getByLabel('Tax rate').fill('10');
  await page.getByLabel('Installment fee', { exact: true }).fill('3,5');

  await expect(total(page, 'Subtotal')).toHaveText('€ 160.00');
  await expect(total(page, 'VAT Total (10.00%)')).toHaveText('€ 16.00');
  await expect(total(page, 'Installment fee')).toHaveText('€ 3.50');
  await expect(total(page, 'Amount is paid in full')).toHaveText('€ 179.50');
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a warning and an error`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Your name').focus();
    await page.getByLabel('Tax rate').fill('-1');
    await page.getByLabel('Tax rate').blur();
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
