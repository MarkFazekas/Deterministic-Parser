import type { Locator, Page } from '@playwright/test';

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly settings?: { readonly rounding?: string; readonly dateFormat?: string };
  readonly logo?: string;
  readonly items?: readonly { readonly description?: string; readonly unitCost?: string; readonly quantity?: string }[];
}

/** Every text, number and date outside the items, with its label in the form. */
const labels = {
  invoiceNumber: 'Invoice number',
  purchaseOrder: 'Purchase order',
  issueDate: 'Date of issue',
  dueDate: 'Due date',
  companyDetails: 'From',
  billTo: 'Billed to',
  discount: 'Discount',
  taxRate: 'Tax rate',
  shipping: 'Shipping',
  terms: 'Terms',
  bankDetails: 'Bank account details',
} as const;

/** The row of an item, counted from 1. */
export function item(page: Page, position: number): Locator {
  return page.getByRole('group', { name: `Item ${String(position)}`, exact: true });
}

/** The field alone, because its open list of currencies has the same label. */
export function currencyField(page: Page): Locator {
  return page.getByRole('combobox', { name: 'Currency' });
}

/** Fills in one item. */
export async function fillItem(row: Locator, description: string, unitCost: string, quantity: string): Promise<void> {
  await row.getByLabel('Description').fill(description);
  await row.getByLabel('Unit cost').fill(unitCost);
  await row.getByLabel('Quantity').fill(quantity);
}

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(invoice[field] ?? '');
  }
  const currency = currencyField(page);
  await currency.fill(invoice.currency);
  await currency.press('Tab');
  await chooseSettings(page, invoice.settings);
  await fillItems(page, invoice.items ?? []);
  if (invoice.logo !== undefined) {
    await chooseLogo(page, invoice.logo);
  }
}

async function chooseSettings(page: Page, settings: SampleInvoice['settings']): Promise<void> {
  await page.getByLabel('Rounding').selectOption(settings?.rounding ?? 'match-wise');
  await page.getByLabel('Date format').selectOption(settings?.dateFormat ?? 'DD/MM/YYYY');
}

async function fillItems(page: Page, items: NonNullable<SampleInvoice['items']>): Promise<void> {
  for (const [index, { description = '', unitCost = '', quantity = '' }] of items.entries()) {
    if (index > 0) {
      await page.getByRole('button', { name: 'Add item' }).click();
    }
    await fillItem(item(page, index + 1), description, unitCost, quantity);
  }
}

async function chooseLogo(page: Page, dataUrl: string): Promise<void> {
  const [mimeType = '', data = ''] = dataUrl.replace('data:', '').split(';base64,', 2);
  // The page takes the type from the file itself.
  await page.getByLabel('Logo file').setInputFiles({ name: 'logo', mimeType, buffer: Buffer.from(data, 'base64') });
  await page.getByRole('img', { name: 'Chosen logo' }).waitFor();
}
