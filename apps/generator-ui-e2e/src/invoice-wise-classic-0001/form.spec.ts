import { AxeBuilder } from '@axe-core/playwright';

import { leaveDialog, saveFile } from '../document-files';
import { chooseCurrency, currencyField, fillItem, item, total } from '../form-parts';
import { expect, test } from '../test';

// What only this page has. The tests of Wise Web cover the items, the fields and the shell, which both pages share.

// Without animations, which would leave colours and positions half way.
test.use({ timezoneId: 'Pacific/Auckland', contextOptions: { reducedMotion: 'reduce' } });

test.beforeEach(async ({ page }) => {
  // Still the day before in UTC.
  await page.clock.setFixedTime(new Date('2026-12-27T09:00:00+13:00'));
  await page.goto('./#/invoice/wise-classic/0001');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Wise Classic invoice');
});

test('starts with today, US dollar, rounding per line and no banner', async ({ page }) => {
  await expect(page.getByLabel('Date of issue')).toHaveValue('2026-12-27');
  await expect(page.getByLabel('Date of issue')).toHaveAccessibleDescription('Prints as 12/27/2026 (27 December 2026)');
  await expect(currencyField(page)).toHaveValue('USD - US Dollar');
  await expect(page.getByLabel('Rounding')).toHaveValue('per-line');
  await expect(page.getByLabel('Print the Wise banner')).not.toBeChecked();
});

test('calculates as the invoice prints it, in a currency that only this template offers too', async ({ page }) => {
  await fillItem(item(page, 1), 'Measured work', '10.555', '3');
  await page.getByLabel('Discount').fill('5');
  await page.getByLabel('Tax rate').fill('10');

  await expect(item(page, 1)).toContainText('$31.67');
  await expect(total(page, 'Subtotal')).toHaveText('$31.67');
  await expect(total(page, 'Discount')).toHaveText('-$5.00');
  await expect(total(page, 'Tax (10%)')).toHaveText('$2.67');
  await expect(total(page, 'Invoice total')).toHaveText('$29.34');

  await page.getByLabel('Rounding').selectOption('At the end');
  await expect(total(page, 'Invoice total')).toHaveText('$29.33');
  await chooseCurrency(page, 'BYN');
  await expect(total(page, 'Invoice total')).toHaveText('BYN 29.33');
});

test('makes and saves an invoice with the keyboard alone', async ({ page }) => {
  // A date takes one Tab for each of its parts, so the way starts below it.
  await page.getByLabel('Your name').focus();
  for (const text of [
    'Brightwater Widgets LLC',
    '14 Example Street',
    '555-0100',
    'billing@brightwater.example.com',
    'www.brightwater.example.com',
    'Northfield Test Industries Inc.',
    '200 Sample Avenue',
    '555-0199',
  ]) {
    await page.keyboard.type(text);
    await page.keyboard.press('Tab');
  }
  await page.keyboard.press('Tab');
  // The only item cannot move, so its first stop is the description, which the Tab before has left.
  await page.keyboard.press('Shift+Tab');
  await expect(item(page, 1).getByLabel('Description')).toBeFocused();
  for (const text of ['Consulting', '95', '7.5']) {
    await page.keyboard.type(text);
    await page.keyboard.press('Tab');
  }
  await page.getByLabel('Print the Wise banner').focus();
  await page.keyboard.press('Space');

  const { text } = await saveFile(page);

  expect(JSON.parse(text)).toStrictEqual({
    template: 'invoice/wise-classic/0001',
    currency: 'USD',
    settings: { rounding: 'per-line', dateFormat: 'MM/DD/YYYY', banner: true },
    sellerName: 'Brightwater Widgets LLC',
    sellerAddress: '14 Example Street',
    sellerPhone: '555-0100',
    sellerEmail: 'billing@brightwater.example.com',
    sellerWebsite: 'www.brightwater.example.com',
    clientName: 'Northfield Test Industries Inc.',
    clientAddress: '200 Sample Avenue',
    clientPhone: '555-0199',
    issueDate: '2026-12-27',
    items: [{ description: 'Consulting', unitCost: '95', quantity: '7.5' }],
  });
});

test('names what is empty, and needs only one of the bank fields', async ({ page }) => {
  const openPoints = page.getByRole('region', { name: 'Before you send it' });
  await expect(openPoints.getByRole('listitem')).toHaveText([
    'Invoice number',
    'Your name',
    'Client name',
    'Items',
    'Bank account details',
  ]);
  await openPoints.getByRole('button', { name: 'Bank account details' }).click();
  await expect(page.getByLabel('Account number')).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.getByLabel('Account number')).toHaveAccessibleDescription(/^Empty\. You can continue/);

  await page.getByLabel('Other bank details').fill('IBAN: XX00 0000 0000 0000');
  await expect(page.getByLabel('Account number')).toHaveAccessibleDescription('');
  await expect(openPoints.getByRole('listitem')).toHaveCount(4);
});

test('leads to a wrong value instead of printing, and asks before it is lost', async ({ page }) => {
  await page.getByLabel('Discount').fill('1');
  await page.getByRole('button', { name: 'Correct 1 value to print' }).click();

  await expect(page.getByLabel('Discount')).toBeFocused();
  await expect(page.getByLabel('Discount')).toHaveAccessibleDescription(/not be larger than the subtotal/);
  await page.getByRole('link', { name: 'Document Generator' }).click();
  await expect(leaveDialog(page)).toBeVisible();
});

for (const colorScheme of ['light', 'dark'] as const) {
  test(`has no accessibility violation in the ${colorScheme} colours, with a warning and an error`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme });
    await page.getByLabel('Your name').focus();
    await page.getByLabel('Print the Wise banner').check();
    await page.getByLabel('Tax rate').fill('-1');
    await page.getByLabel('Tax rate').blur();
    await expect(page.getByText('1 value needs correction.')).toBeVisible();

    const { violations } = await new AxeBuilder({ page }).analyze();

    expect(violations).toStrictEqual([]);
  });
}

test('fits a narrow phone with long texts and amounts', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await chooseCurrency(page, 'KWD');
  await fillItem(item(page, 1), 'W'.repeat(80), '999999999999.999999', '999999999.999999');
  await page.getByLabel('Client address').fill('W'.repeat(80));
  await expect(total(page, 'Subtotal')).toHaveText('KWD 999,999,999,999,998,999,000.000');

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  expect(overflow).toBeLessThanOrEqual(0);
});
