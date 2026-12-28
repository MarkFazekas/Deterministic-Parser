import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, fillItem, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the items, the fields and the shell, which all pages share.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-09T09:00:00+13:00'));
  await page.goto('./#/invoice/transaction-details/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Transaction details');
});

test('starts with today, and shows the date with the time as they are printed', async ({ page }) => {
  await expect(page.getByLabel('Date of payment')).toHaveValue('2027-03-09');
  await page.getByLabel('Time of payment').fill('14:05:09');
  await expect(page.getByLabel('Date of payment')).toHaveAccessibleDescription(
    /^Prints as 09 March 2027 at 2:05:09 PM/,
  );
});

test('calculates the amounts as the document prints them', async ({ page }) => {
  await fillItem(item(page, 1), 'Course', '10.555', '3');
  await page.getByLabel('Shipping', { exact: true }).fill('5');
  await page.getByLabel('Discount', { exact: true }).fill('1,67');
  await page.getByLabel('Transaction fee', { exact: true }).fill('2');

  await expect(total(page, 'Purchase Total')).toHaveText('-$31,67 USD');
  await expect(total(page, 'Gross Amount')).toHaveText('-$35,00 USD');
  await expect(total(page, 'Net Amount')).toHaveText('-$37,00 USD');
});

test('adds and removes a step by keyboard, without losing the focus', async ({ page }) => {
  const add = page.getByRole('button', { name: 'Add step' });
  await add.press('Enter');
  await expect(page.getByLabel('Date of the step')).toBeFocused();
  await page.getByLabel('Fee of the step').focus();
  await page.keyboard.type('1');
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter');

  await expect(page.getByLabel('Fee of the step')).toHaveCount(0);
  await expect(add).toBeFocused();
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a step and an error`, async ({ page }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByRole('button', { name: 'Add step' }).click();
    await page.getByLabel('Fee of the step').fill('x');
    await page.getByLabel('Fee of the step').blur();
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
    await page.getByLabel('Payment provider').fill('W'.repeat(80));
    await page.getByRole('button', { name: 'Add step' }).click();
    await page.getByLabel('Type of the step').fill('W'.repeat(80));
    await expect(total(page, 'Gross Amount')).toHaveText('-999 999 999 999 998 999 000,000 KWD');

    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

    expect(overflow).toBeLessThanOrEqual(0);
  });
}
