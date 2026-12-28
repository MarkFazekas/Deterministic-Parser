import type { Locator, Page } from '@playwright/test';

/** An item as an input document has it. */
export interface SampleItem {
  readonly description?: string;
  readonly unitCost?: string;
  readonly quantity?: string;
}

/** The row of an item, counted from 1. */
export function item(page: Page, position: number): Locator {
  return page.getByRole('group', { name: `Item ${String(position)}`, exact: true });
}

/** The field alone, because its open list of currencies has the same label. */
export function currencyField(page: Page): Locator {
  return page.getByRole('combobox', { name: 'Currency' });
}

/** The value beside a label in the totals. */
export function total(page: Page, label: string): Locator {
  return page.getByRole('definition').and(page.locator(`dt:text-is("${label}") + dd`));
}

/** Fills in one item. */
export async function fillItem(row: Locator, description: string, unitCost: string, quantity: string): Promise<void> {
  await row.getByLabel('Description').fill(description);
  await row.getByLabel(/^Unit (?:cost|price)$/).fill(unitCost);
  await row.getByLabel('Quantity').fill(quantity);
}

/** Fills in the items of a new form, and adds the rows for them. */
export async function fillItems(page: Page, items: readonly SampleItem[]): Promise<void> {
  for (const [index, { description = '', unitCost = '', quantity = '' }] of items.entries()) {
    if (index > 0) {
      await page.getByRole('button', { name: 'Add item' }).click();
    }
    await fillItem(item(page, index + 1), description, unitCost, quantity);
  }
}

/** Types the code of a currency. */
export async function chooseCurrency(page: Page, code: string): Promise<void> {
  await currencyField(page).fill(code);
  await currencyField(page).press('Tab');
}

/** Chooses the image of a data URL as the file of the logo, or of another image by its name in the form. */
export async function chooseLogo(page: Page, dataUrl: string, name = 'Logo'): Promise<void> {
  const [mimeType = '', data = ''] = dataUrl.replace('data:', '').split(';base64,', 2);
  // The page takes the type from the file itself.
  await page.getByLabel(`${name} file`).setInputFiles({ name: 'logo', mimeType, buffer: Buffer.from(data, 'base64') });
  await page.getByRole('group', { name, exact: true }).getByRole('img').waitFor();
}
