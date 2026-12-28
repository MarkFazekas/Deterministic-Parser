import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the fields and the shell, which all pages share.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-09T09:00:00+13:00'));
  await page.goto('./#/invoice/purchase-confirmed/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Purchase confirmed receipt');
});

test('starts with today', async ({ page }) => {
  await expect(page.getByLabel('Date', { exact: true })).toHaveValue('2027-03-09');
  await expect(page.getByLabel('Date', { exact: true })).toHaveAccessibleDescription(/Prints as Mar 9, 2027/);
});

test('calculates the discount and the tax as the receipt prints them', async ({ page }) => {
  await page.getByLabel('Price').fill('64');
  await expect(page.getByRole('definition')).toHaveCount(2);
  await page.getByLabel('Discount rate').fill('20');
  await page.getByLabel('Coupon code').fill('WELCOME');
  await page.getByLabel('Coupon counts').fill('once');
  await page.getByLabel('Tax rate').fill('20');

  await expect(total(page, 'Subtotal')).toHaveText('$64.00');
  await expect(total(page, 'Coupon: WELCOME (20% off once)')).toHaveText('-$12.80');
  await expect(total(page, 'Sales tax (20.0%)')).toHaveText('$10.24');
  await expect(total(page, 'Total paid')).toHaveText('$61.44');
});

test('refuses a discount in percent beside an amount', async ({ page }) => {
  await page.getByLabel('Price').fill('64');
  await page.getByLabel('Discount amount').fill('5');
  await page.getByLabel('Discount rate').fill('20');
  await page.getByRole('button', { name: 'Correct 1 value to print' }).click();

  await expect(page.getByLabel('Discount rate')).toBeFocused();
  await expect(page.getByLabel('Discount rate')).toHaveAccessibleDescription(/Must be left out when the discount/);
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with an error`, async ({ page }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Price').fill('x');
    await page.getByLabel('Price').blur();
    await expect(page.getByText('1 value needs correction.')).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

test('fits a narrow phone with long texts and amounts', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await chooseCurrency(page, 'KWD');
  await page.getByLabel('Price').fill('999999999999.999');
  await page.getByLabel('Discount amount').fill('1');
  await page.getByLabel('Coupon code').fill('W'.repeat(80));
  await expect(total(page, 'Total paid')).toHaveText('KWD 999,999,999,998.999');

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});

test('keeps the long name of the picture button inside its border on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const button = page.getByRole('button', { name: 'Choose product picture' });
  const frame = await button.boundingBox();
  const text = await button.getByText('Choose product picture').boundingBox();

  expect(text?.height).toBeGreaterThan(20); // Two lines.
  expect(text?.height).toBeLessThan(frame?.height ?? 0);
});
