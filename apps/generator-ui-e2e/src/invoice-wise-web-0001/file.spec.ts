import { readFileSync } from 'node:fs';
import path from 'node:path';

import { AxeBuilder } from '@axe-core/playwright';
import type { Page } from '@playwright/test';

import { leaveDialog, loadFile, saveFile } from '../document-files';
import { currencyField, fillItem, item } from '../form-parts';
import { runCli } from '../run-cli';
import { listSamples } from '../samples';
import { expect, test } from '../test';

const samples = listSamples('invoice/wise-web/0001');
const formUrl = './#/invoice/wise-web/0001';
const heading = 'Wise Web invoice';

// Without animations, which would leave colours half way.
test.use({ contextOptions: { reducedMotion: 'reduce' } });

/** A file with the given fields besides the two that are necessary. */
function invoiceFile(fields: object): { readonly name: string; readonly text: string } {
  return {
    name: 'march.json',
    text: JSON.stringify({ template: 'invoice/wise-web/0001', currency: 'USD', ...fields }),
  };
}

function invoiceNumber(page: Page): ReturnType<Page['getByLabel']> {
  return page.getByLabel('Invoice number');
}

for (const file of samples) {
  test(`loads and saves ${path.basename(path.dirname(file))} without changing the invoice`, async ({
    page,
  }, testInfo) => {
    await page.goto('./');
    await loadFile(page, file);
    await expect(page.getByRole('heading', { level: 1, name: heading })).toBeFocused();
    const saved = await saveFile(page);

    expect(JSON.parse(saved.text)).toMatchObject(JSON.parse(readFileSync(file, 'utf8')) as Record<string, unknown>);
    expect(runCli('validate', saved.path)).toBe('');
    expect(runCli('fill', saved.path) === runCli('fill', file), 'the CLI fills both files equally').toBe(true);
    const pdf = testInfo.outputPath('invoice.pdf');
    runCli('render', saved.path, pdf);
    expect(readFileSync(pdf).subarray(0, 5).toString()).toBe('%PDF-');

    await loadFile(page, saved.path);
    await expect(page.locator('.cdk-live-announcer-element')).toHaveText(`${path.basename(saved.path)} loaded`);
    const savedAgain = await saveFile(page);
    expect(savedAgain.text === saved.text, 'the second file equals the first').toBe(true);
  });
}

test.describe('in an open form', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto(formUrl);
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(heading);
  });

  test('saves readable JSON under the invoice number', async ({ page }) => {
    await invoiceNumber(page).fill('2026/12: 7');
    await page.getByLabel('Date of issue').fill('2026-12-27');
    await page.getByLabel('Due date').fill('');
    await fillItem(item(page, 1), 'Widget', '12,5', '4');

    const { name, text } = await saveFile(page);

    expect(name).toBe('Invoice 2026-12- 7.json');
    expect(text).toBe(`{
  "template": "invoice/wise-web/0001",
  "currency": "USD",
  "settings": {
    "rounding": "match-wise",
    "dateFormat": "DD/MM/YYYY"
  },
  "invoiceNumber": "2026/12: 7",
  "issueDate": "2026-12-27",
  "items": [
    {
      "description": "Widget",
      "unitCost": "12.5",
      "quantity": "4"
    }
  ]
}
`);
    const note = page.getByRole('region', { name: 'Continue later' }).getByRole('status');
    await expect(note).toHaveText('Saved as “Invoice 2026-12- 7.json” in the downloads of your browser.');
    await invoiceNumber(page).fill('8');
    await expect(note).toBeEmpty();
  });

  test('names the wrong fields instead of saving, and leads to the first', async ({ page }) => {
    let downloads = 0;
    page.on('download', () => {
      downloads += 1;
    });
    await fillItem(item(page, 1), 'Widget', 'ten', '4');
    // The document still has the old date.
    await page.getByLabel('Due date').press('Backspace');

    await page.getByRole('button', { name: 'Save to a file' }).click();

    const refusal = page.getByRole('alert').filter({ hasText: 'Not saved' });
    await expect(refusal.getByRole('listitem')).toHaveText(['Due date', 'Item 1, Unit cost']);
    await page.getByRole('region', { name: 'Continue later' }).getByRole('button', { name: 'Go to the first' }).click();
    await expect(page.getByLabel('Due date')).toBeFocused();
    expect(downloads).toBe(0);

    await page.getByLabel('Due date').fill('2027-01-11');
    await item(page, 1).getByLabel('Unit cost').fill('10');
    await expect(refusal).toBeHidden();
    await saveFile(page);
  });

  for (const { title, file, message } of [
    { title: 'a damaged file', file: { name: 'march.json', text: '{ "template": "inv' }, message: 'It is damaged' },
    { title: 'another JSON file', file: { name: 'march.json', text: '[1]' }, message: 'not a document saved here' },
    {
      title: 'a huge file',
      file: { name: 'march.json', text: `"${'x'.repeat(10_000_000)}"` },
      message: 'It is too large for a saved document.',
    },
    {
      title: 'an unknown template',
      file: { name: 'march.json', text: '{ "template": "invoice/other/0001" }' },
      message: 'It needs the template “invoice/other/0001”, which is not available here.',
    },
    {
      title: 'invalid data',
      file: invoiceFile({ items: [{}, { unitCost: 'ten' }], colour: 'red' }),
      message: 'Item 2, Unit cost: Must be a number such as 1249.50',
    },
  ]) {
    test(`refuses ${title} and leaves the form alone`, async ({ page }) => {
      await invoiceNumber(page).fill('INV-1');

      await loadFile(page, file);

      const refusal = page.getByRole('alert').filter({ hasText: 'was not loaded' });
      await expect(refusal).toContainText('“march.json” was not loaded.');
      await expect(refusal).toContainText(message);
      await expect(leaveDialog(page)).toBeHidden();
      await expect(invoiceNumber(page)).toHaveValue('INV-1');
    });
  }

  test('asks before a file replaces unsaved changes, and leaves nothing of the old form', async ({ page }) => {
    await invoiceNumber(page).fill('INV-1');
    await page.getByLabel('Due date').press('Backspace');
    await page.getByRole('button', { name: 'Add item' }).click();
    await currencyField(page).fill('pound');
    await currencyField(page).press('Tab');
    const file = invoiceFile({ invoiceNumber: 'INV-2' });

    await loadFile(page, file);
    await expect(leaveDialog(page).getByRole('button', { name: 'Keep editing' })).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(leaveDialog(page)).toBeHidden();
    await expect(invoiceNumber(page)).toHaveValue('INV-1');

    // The same file again.
    await loadFile(page, file);
    await leaveDialog(page).getByRole('button', { name: 'Discard changes' }).click();
    await expect(invoiceNumber(page)).toHaveValue('INV-2');
    await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
    await expect(page.getByLabel('Due date')).toHaveValue('');
    await expect(page.getByRole('group', { name: /^Item \d+$/ })).toHaveCount(1);
    await expect(page.getByText('No currency chosen')).toBeHidden();
    await saveFile(page);
  });

  test('asks on the way to the start page only while something is unsaved', async ({ page }) => {
    const home = page.getByRole('link', { name: 'Document Generator' });
    await invoiceNumber(page).fill('INV-1');
    await home.click();
    await expect(leaveDialog(page)).toContainText('Printing does not save them either');
    await page.keyboard.press('Escape');
    await expect(leaveDialog(page)).toBeHidden();
    await expect(home).toBeFocused();

    await saveFile(page);
    await home.click();
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Choose a template');
  });

  test('has no accessibility violation with a question and two refusals', async ({ page }) => {
    await page.getByLabel('Shipping').fill('x');
    await page.getByRole('button', { name: 'Save to a file' }).click();
    await loadFile(page, invoiceFile({ discount: 'x', shipping: 'x' }));
    await expect(page.getByRole('alert').filter({ hasText: 'was not loaded' })).toBeVisible();
    const form = await new AxeBuilder({ page }).analyze();
    expect(form.violations).toStrictEqual([]);

    await page.getByRole('link', { name: 'Document Generator' }).click();
    await expect(leaveDialog(page)).toBeVisible();
    const dialog = await new AxeBuilder({ page }).analyze();
    expect(dialog.violations).toStrictEqual([]);
  });

  test('fits a narrow phone with long names', async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 568 });
    await invoiceNumber(page).fill('9'.repeat(120));
    await saveFile(page);
    await loadFile(page, { ...invoiceFile({ ['w'.repeat(200)]: '' }), name: `${'w'.repeat(120)}.json` });
    await expect(page.getByRole('alert').filter({ hasText: 'was not loaded' })).toBeVisible();

    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

    expect(overflow).toBeLessThanOrEqual(0);
  });

  test('asks before the tab is reloaded with unsaved changes, and forgets them', async ({ page }) => {
    const questions: string[] = [];
    page.on('dialog', async (dialog) => {
      questions.push(dialog.type());
      await dialog.accept();
    });
    await page.reload();
    expect(questions).toStrictEqual([]);

    await invoiceNumber(page).fill('INV-1');
    await page.reload();
    expect(questions).toStrictEqual(['beforeunload']);
    await expect(invoiceNumber(page)).toHaveValue('');

    await invoiceNumber(page).fill('INV-1');
    await saveFile(page);
    await page.reload();
    expect(questions).toHaveLength(1);
    await expect(invoiceNumber(page)).toHaveValue('');
  });
});

test('stays on the page and in the history when the Back button is refused', async ({ page }) => {
  await page.goto('../');
  await page.getByRole('link', { name: 'Document Generator' }).click();
  await page.getByRole('link', { name: 'Wise Web / 0001' }).click();
  await invoiceNumber(page).fill('INV-1');

  for (const answer of ['Keep editing', 'Keep editing', 'Discard changes']) {
    await page.evaluate(() => {
      history.back();
    });
    await leaveDialog(page).getByRole('button', { name: answer }).click();
    await expect(leaveDialog(page)).toBeHidden();
    await expect(page).toHaveURL(answer === 'Keep editing' ? /wise-web\/0001$/ : /generator\/(?:#\/)?$/);
  }

  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Choose a template');
  await page.goBack();
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Deterministic Parser');
});

test('loads a file from the start page with the keyboard', async ({ page }) => {
  await page.goto('./');
  const chooser = page.waitForEvent('filechooser');
  // The button comes after the last template.
  await page.getByRole('navigation', { name: 'Templates' }).getByRole('link').last().focus();
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter');
  const fileChooser = await chooser;
  const { name, text } = invoiceFile({ invoiceNumber: 'INV-3' });
  await fileChooser.setFiles({ name, mimeType: 'application/json', buffer: Buffer.from(text) });

  await expect(page.getByRole('heading', { level: 1, name: heading })).toBeFocused();
  await expect(invoiceNumber(page)).toHaveValue('INV-3');
});
