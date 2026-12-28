import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, fillItem, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the items, the fields and the shell, which all pages share.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-09T09:00:00+13:00'));
  await page.goto('./#/invoice/shift-network/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Shift Network invoice');
});

test('starts with today, and shows each date as it is printed', async ({ page }) => {
  await expect(page.getByLabel('Date of issue')).toHaveValue('2027-03-09');
  await expect(page.getByLabel('Date of issue')).toHaveAccessibleDescription(/^Prints as March 9, 2027/);
  await page.getByLabel('Date due').fill('2027-04-10');
  await expect(page.getByLabel('Date due')).toHaveAccessibleDescription(/^Prints as 04\/10\/2027/);
});

test('calculates a discount and the balance as the invoice prints them', async ({ page }) => {
  await fillItem(item(page, 1), 'Course', '10.555', '3');
  await page.getByRole('button', { name: 'Add item' }).click();
  await fillItem(item(page, 2), 'Discount', '-1.67', '1');
  await page.getByRole('button', { name: 'Add payment' }).click();
  await page.getByLabel('Amount paid').fill('12');

  await expect(item(page, 2)).toContainText('-$1.67');
  await expect(total(page, 'Total purchases')).toHaveText('$30.00');
  await expect(total(page, 'Total payments')).toHaveText('$12.00');
  await expect(total(page, 'Balance due')).toHaveText('$18.00');
});

test('adds and removes a payment by keyboard, without losing the focus', async ({ page }) => {
  const add = page.getByRole('button', { name: 'Add payment' });
  await add.press('Enter');
  await expect(page.getByLabel('Date of payment')).toBeFocused();
  await page.getByLabel('Paid with').focus();
  await page.keyboard.type('Cash');
  await page.keyboard.press('Tab');
  await page.keyboard.type('12');
  await expect(total(page, 'Total payments')).toHaveText('$12.00');
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter');

  await expect(page.getByLabel('Paid with')).toHaveCount(0);
  await expect(add).toBeFocused();
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a payment and an error`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByRole('button', { name: 'Add payment' }).click();
    await page.getByLabel('Amount paid').fill('x');
    await page.getByLabel('Amount paid').blur();
    await expect(page.getByText('1 value needs correction.')).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

for (const width of [320, 800, 1280]) {
  test(`fits a window ${String(width)} pixels wide with long texts and amounts`, async ({ page }) => {
    await page.setViewportSize({ width, height: 568 });
    await chooseCurrency(page, 'KWD');
    await item(page, 1).getByLabel('Code').fill('W'.repeat(30));
    await fillItem(item(page, 1), 'W'.repeat(80), '999999999999.999999', '999999999.999999');
    await page.getByRole('button', { name: 'Add payment' }).click();
    await page.getByLabel('Paid with').fill('W'.repeat(80));
    await expect(total(page, 'Total purchases')).toHaveText('KWD 999,999,999,999,998,999,000.000');

    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

    expect(overflow).toBeLessThanOrEqual(0);
  });
}
