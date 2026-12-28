import { readFileSync } from 'node:fs';
import path from 'node:path';

import { fillItem, item } from '../form-parts';
import { fillWithCore, printForComparison, printForm } from '../print-form';
import { recordPrintouts } from '../record-printouts';
import { listSamples } from '../samples';
import { expect, test } from '../test';
import { fillForm, type SampleInvoice } from './fill-form';

const samples = listSamples('invoice/wise-web/0001');

// The trace recorder puts a script into every frame, which the frame for printing refuses with an error.
test.use({ trace: 'off' });

test.beforeEach(async ({ page }) => {
  await page.goto('./#/invoice/wise-web/0001');
});

for (const file of samples) {
  test(`prints ${path.basename(path.dirname(file))} exactly as the core fills it`, async ({ page }) => {
    const invoice = JSON.parse(readFileSync(file, 'utf8')) as SampleInvoice;
    test.slow((invoice.items?.length ?? 0) > 20, 'types many items');
    await fillForm(page, invoice);

    expect(await printForComparison(page)).toBe(await fillWithCore(page, file));
  });
}

test('prints from the keyboard under the invoice number, and leaves the form as it was', async ({ page }) => {
  // Two spaces around a character that nobody sees.
  const invoiceNumber = `2026/12 ${String.fromCodePoint(0x20_0b)} 7`;
  await page.getByLabel('Invoice number').fill(invoiceNumber);
  await fillItem(item(page, 1), 'Widget', '100', '1');

  const { titles } = await printForm(page);

  expect(titles).toEqual(['Invoice 2026-12 7', 'Invoice 2026-12 7']);
  await expect(page.locator('iframe')).toHaveCount(0);
  await expect(page).toHaveTitle(/^Invoice \/ Wise Web \/ 0001 - /);
  await expect(page.getByRole('button', { name: 'Print or save as PDF' })).toBeFocused();
  await expect(page.getByLabel('Invoice number')).toHaveValue(invoiceNumber);
});

test('leads to a date that is half typed instead of printing the old one', async ({ page }) => {
  const printouts = await recordPrintouts(page);
  await page.getByLabel('Due date').press('Backspace');
  await page.getByLabel('Shipping').fill('-1');

  await page.getByRole('button', { name: 'Correct 2 values to print' }).click();

  await expect(page.getByLabel('Due date')).toBeFocused();
  expect(await printouts.jsonValue()).toEqual([]);

  await page.getByLabel('Due date').fill('2027-01-11');
  await page.getByLabel('Shipping').fill('');
  await expect(page.getByRole('button', { name: 'Print or save as PDF' })).toBeVisible();
});

test('says how to keep the date and the address of the browser out of the PDF', async ({ page }) => {
  await expect(page.getByRole('region', { name: 'Make the PDF' })).toContainText('switch off “Headers and footers”');
});
