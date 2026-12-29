import { AxeBuilder } from '@axe-core/playwright';

import { chooseCurrency, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the shared fields and the shell.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2027-03-09T09:00:00+13:00'));
  await page.goto('./#/invoice/rounded-table/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Rounded Table invoice');
});

test('starts with today and one item', async ({ page }) => {
  await expect(page.getByLabel('Invoice date')).toHaveValue('2027-03-09');
  await expect(page.getByLabel('Invoice date')).toHaveAccessibleDescription(/Prints as March 9 2027/);
  await expect(page.getByLabel('Order date')).toHaveValue('');
  await expect(item(page, 1).getByLabel('Product')).toHaveValue('');
});

test('calculates as the invoice prints it', async ({ page }) => {
  await item(page, 1).getByLabel('Price').fill('64');
  await item(page, 1).getByLabel('Quantity').fill('20');
  await page.getByLabel('VAT rate').fill('25');

  await expect(total(page, 'Total excl. VAT')).toHaveText('€1.280.00');
  await expect(total(page, 'VAT 25%')).toHaveText('€320.00');
  await expect(total(page, 'Total incl. VAT')).toHaveText('€1.600.00');
});

test('shows the fields of a credit invoice only there', async ({ page }) => {
  await expect(page.getByLabel('Number of the original invoice')).toHaveCount(0);
  await page.getByLabel('Kind').selectOption('credit-invoice');
  await item(page, 1).getByLabel('Price').fill('64');
  await item(page, 1).getByLabel('VAT').fill('16');

  await expect(page.getByLabel('Number of the original invoice')).toBeVisible();
  await expect(total(page, 'Total incl. VAT')).toHaveText('€-80.00');
});

test('adds and removes items by keyboard', async ({ page }) => {
  await page.getByRole('button', { name: 'Add item' }).press('Enter');
  await expect(item(page, 2).getByLabel('Product')).toBeFocused();

  await page.getByRole('button', { name: 'Remove item 2' }).press('Enter');
  await expect(item(page, 1).getByLabel('Product')).toBeFocused();
  await expect(item(page, 2)).toHaveCount(0);
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a warning and an error`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Seller name').focus();
    await item(page, 1).getByLabel('Price').fill('-1');
    await item(page, 1).getByLabel('Price').blur();
    await expect(page.getByText('1 value needs correction.')).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

test('fits a narrow phone with long texts and amounts', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await chooseCurrency(page, 'KWD');
  await item(page, 1).getByLabel('Product').fill('W'.repeat(80));
  await item(page, 1).getByLabel('Price').fill('999999999999.999');
  await expect(total(page, 'Total incl. VAT')).toHaveText('KWD 999.999.999.999.999');

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});
