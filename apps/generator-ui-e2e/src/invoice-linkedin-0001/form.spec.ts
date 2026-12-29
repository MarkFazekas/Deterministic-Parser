import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, fillItem, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the items, the fields and the shell, which the pages share.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-09T09:00:00+13:00'));
  await page.goto('./#/invoice/linkedin/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('LinkedIn invoice');
});

test('starts with today', async ({ page }) => {
  for (const label of ['Effective date', 'Transaction date']) {
    await expect(page.getByLabel(label)).toHaveValue('2027-03-09');
    await expect(page.getByLabel(label)).toHaveAccessibleDescription(/3\/9\/2027/);
  }
});

test('shows the totals as the invoice prints them', async ({ page }) => {
  await fillItem(item(page, 1), 'Premium Plan', '80', '2');
  await page.getByLabel('Discount', { exact: true }).fill('3,5');
  await page.getByLabel('VAT rate').fill('20');

  await expect(total(page, 'Subtotal')).toHaveText('USD156.50');
  await expect(total(page, 'VAT 20%')).toHaveText('USD31.30');
  await expect(total(page, 'Total')).toHaveText('USD187.80');
  await expect(total(page, 'Payment')).toHaveText('USD187.80');
  await expect(total(page, 'Balance')).toHaveText('USD0.00');
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a warning and an error`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Issuer name').focus();
    await page.getByLabel('End of the offer').fill('2027-06-09');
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
    await expect(total(page, 'Subtotal')).toHaveText('KWD999,999,999,999,998,999,000.000');

    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

    expect(overflow).toBeLessThanOrEqual(0);
  });
}
