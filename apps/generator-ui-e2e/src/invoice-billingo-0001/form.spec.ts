import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the shared fields and the shell.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2028-02-09T09:00:00+13:00'));
  await page.goto('./#/invoice/billingo/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Billingo invoice');
});

test('starts with today and one item', async ({ page }) => {
  await expect(page.getByLabel('Issue date')).toHaveValue('2028-02-09');
  await expect(page.getByLabel('Issue date')).toHaveAccessibleDescription(/Prints as 2028\. 02\. 09\./);
  await expect(page.getByLabel('Due date')).toHaveValue('');
  await expect(item(page, 1).getByLabel('Description')).toHaveValue('');
});

test('calculates as the invoice prints it', async ({ page }) => {
  await item(page, 1).getByLabel('Net unit price').fill('42.85');
  await item(page, 1).getByLabel('Quantity').fill('5');
  await item(page, 1).getByLabel('VAT rate').fill('20');

  await expect(total(page, 'Net total')).toHaveText('214 Ft');
  await expect(total(page, '20% VAT')).toHaveText('43 Ft');
  await expect(total(page, 'Total due')).toHaveText('257 Ft');
});

test('adds and removes items by keyboard', async ({ page }) => {
  await page.getByRole('button', { name: 'Add item' }).press('Enter');
  await expect(item(page, 2).getByLabel('Description')).toBeFocused();

  await page.getByRole('button', { name: 'Remove item 2' }).press('Enter');
  await expect(item(page, 1).getByLabel('Description')).toBeFocused();
  await expect(item(page, 2)).toHaveCount(0);
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a warning and two errors`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Seller name').focus();
    await page.getByLabel('Electronic document').check();
    await page.getByLabel('Kind of document').selectOption('proforma');
    await item(page, 1).getByLabel('Net unit price').fill('x');
    await item(page, 1).getByLabel('Net unit price').blur();
    await expect(page.getByText('a proforma cannot be electronic')).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

test('fits a narrow phone with long texts and amounts', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await chooseCurrency(page, 'EUR');
  await item(page, 1).getByLabel('Description').fill('W'.repeat(80));
  await item(page, 1).getByLabel('Quantity').fill('200000');
  await item(page, 1).getByLabel('Net unit price').fill('876543215.55');
  await expect(total(page, 'Total due')).toHaveText('175 308 643 110 000,00 €');

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});
