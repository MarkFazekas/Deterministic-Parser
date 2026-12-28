import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, fillItem, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. Its versions share the form, so one of them stands for all. The tests of Wise Web cover the items, the fields and the shell, which all pages share.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-09T09:00:00+13:00'));
  await page.goto('./#/invoice/stripe/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Stripe invoice');
});

test('starts with today and the look of the original', async ({ page }) => {
  await expect(page.getByLabel('Date of issue')).toHaveValue('2027-03-09');
  await expect(page.getByLabel('Date of issue')).toHaveAccessibleDescription(/^Prints as March 9, 2027/);
  await expect(page.getByLabel('Rounding')).toHaveValue('per-line');
  await expect(page.getByLabel('Print “Pay online”')).toBeChecked();
  await expect(page.getByLabel('Repeat the amount due on every page')).toBeChecked();
});

test('calculates a credit, a discount and the tax as the invoice prints them', async ({ page }) => {
  await fillItem(item(page, 1), 'Measured work', '10.555', '3');
  await page.getByRole('button', { name: 'Add item' }).click();
  await fillItem(item(page, 2), 'Unused time', '-1.67', '1');
  await page.getByLabel('Discount', { exact: true }).fill('5');
  await page.getByLabel('Discount code').fill('WELCOME');
  await page.getByLabel('Tax rate').fill('10');
  await page.getByLabel('Tax name').fill('VAT');

  await expect(item(page, 2)).toContainText('-$1.67');
  await expect(total(page, 'Subtotal')).toHaveText('$30.00');
  await expect(total(page, 'WELCOME ($5.00 off)')).toHaveText('-$5.00');
  await expect(total(page, 'VAT (10% on $25.00)')).toHaveText('$2.50');
  await expect(total(page, 'Amount due')).toHaveText('$27.50 USD');
});

test('refuses a tax rate with reverse charge', async ({ page }) => {
  await page.getByLabel('Tax rate').fill('10');
  await page.getByLabel('Reverse charge', { exact: true }).check();
  await page.getByRole('button', { name: 'Correct 1 value to print' }).click();

  await expect(page.getByLabel('Tax rate')).toBeFocused();
  await expect(page.getByLabel('Tax rate')).toHaveAccessibleDescription(/Must be left out with reverse charge/);
});

test('adds and removes a tax number by keyboard, without losing the focus', async ({ page }) => {
  const add = page.getByRole('button', { name: 'Add client tax number' });
  await add.press('Enter');
  await expect(page.getByLabel('Client tax number type')).toBeFocused();
  await page.keyboard.type('EX VAT');
  await page.keyboard.press('Tab');
  await page.keyboard.type('EX000000014');
  await expect(page.getByLabel('Client tax number', { exact: true })).toHaveValue('EX000000014');
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter');

  await expect(page.getByLabel('Client tax number type')).toHaveCount(0);
  await expect(add).toBeFocused();
});

test('keeps an added row clear of the fields above it', async ({ page }) => {
  await page.getByRole('button', { name: 'Add field' }).click();
  const above = await page.getByRole('group', { name: 'Logo', exact: true }).boundingBox();
  const row = await page.getByRole('group', { name: 'field 1', exact: true }).boundingBox();

  expect((row?.y ?? 0) - ((above?.y ?? 0) + (above?.height ?? 0))).toBeGreaterThanOrEqual(16);
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a list and an error`, async ({ page }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByRole('button', { name: 'Add field' }).click();
    await page.getByRole('button', { name: 'Add own tax number' }).click();
    await page.getByLabel('Color of the top bar').fill('red');
    await page.getByLabel('Color of the top bar').blur();
    await expect(page.getByText('1 value needs correction.')).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

test('fits a narrow phone with long texts and amounts', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await chooseCurrency(page, 'KWD');
  await fillItem(item(page, 1), 'W'.repeat(80), '999999999999.999999', '999999999.999999');
  await page.getByLabel('Discount', { exact: true }).fill('1');
  await page.getByLabel('Discount code').fill('W'.repeat(80));
  await page.getByRole('button', { name: 'Add field' }).click();
  await expect(total(page, 'Subtotal')).toHaveText('KWD 999,999,999,999,998,999,000.000');

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});
