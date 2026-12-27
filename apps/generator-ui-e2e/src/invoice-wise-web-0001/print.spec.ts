import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { globSync, readFileSync } from 'node:fs';
import path from 'node:path';

import type { Page } from '@playwright/test';

import { type Printout, recordPrintouts } from '../record-printouts';
import { expect, test } from '../test';
import { fillForm, fillItem, item, type SampleInvoice } from './fill-form';

const root = path.join(import.meta.dirname, '../../../..');
const samples = globSync('libs/generator/templates/invoice/wise-web/0001/samples/*/input.json', { cwd: root });

// The trace recorder puts a script into every frame, which the frame for printing refuses with an error.
test.use({ trace: 'off' });

test.beforeEach(async ({ page }) => {
  await page.goto('./#/invoice/wise-web/0001');
});

/** Chooses the print button and returns the only document that the browser prints. */
async function printForm(page: Page): Promise<Printout> {
  const printouts = await recordPrintouts(page);
  await page.getByRole('button', { name: 'Print or save as PDF' }).press('Enter');
  await expect.poll(() => printouts.evaluate(({ length }) => length)).toBe(1);
  const [printout = { html: '', titles: [] }] = await printouts.jsonValue();
  return printout;
}

/** Fills the sample with the core, through the CLI. */
function fillWithCore(file: string): string {
  const program = path.join(root, 'dist/apps/generator-cli/main.mjs');
  return execFileSync(process.execPath, [program, 'fill', path.join(root, file)], { encoding: 'utf8' });
}

/** Writes an HTML document as the browser does after reading it. */
function normalize(page: Page, html: string): Promise<string> {
  return page.evaluate(
    (source) => new DOMParser().parseFromString(source, 'text/html').documentElement.outerHTML,
    html,
  );
}

/** Leaves out the title, which becomes a file name, and replaces fonts and images by hashes to keep a failure readable. */
function condense(html: string): string {
  return html
    .replace(/<title>.*<\/title>/, '')
    .replaceAll(/(?<=;base64,)[\w+/=]+/g, (data) => createHash('sha256').update(data).digest('hex'));
}

for (const file of samples) {
  test(`prints ${path.basename(path.dirname(file))} exactly as the core fills it`, async ({ page }) => {
    const invoice = JSON.parse(readFileSync(path.join(root, file), 'utf8')) as SampleInvoice;
    test.slow((invoice.items?.length ?? 0) > 20, 'types many items');
    await fillForm(page, invoice);

    const { html } = await printForm(page);
    const expected = await normalize(page, fillWithCore(file));
    expect(condense(html)).toBe(condense(expected));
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
