import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, fillItems, item, type SampleItem } from '../form-parts';

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly settings?: { readonly invoiceKind?: string; readonly rounding?: string; readonly dateFormat?: string };
  readonly logo?: string;
  readonly originalInvoiceNumber?: string;
  readonly items?: readonly (SampleItem & { readonly productNumber?: string })[];
}

/** Every text, number and date outside the items that each kind has, with its label in the form. */
const labels = {
  invoiceNumber: 'Number',
  issueDate: 'Date of issue',
  orderNumber: 'Order number',
  customerNumber: 'Customer number',
  sellerName: 'Your name',
  sellerAddress: 'Your address',
  sellerEmail: 'Your email',
  sellerTaxIds: 'Your tax numbers',
  sellerWebsite: 'Your website',
  clientName: 'Client name',
  clientAddress: 'Client address',
  discountCode: 'Discount code',
  discount: 'Discount as an amount',
  discountRate: 'Discount in percent',
  taxCountry: 'Country of the tax',
  taxRate: 'Tax rate',
  serviceDate: 'Date of the service',
  taxNote: 'Note on the tax',
  paymentConditions: 'Payment conditions',
  paymentNote: 'Note on the payment',
  notes: 'Other notes',
} as const;

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  const { items = [], logo } = invoice;
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(invoice[field] ?? '');
  }
  await chooseCurrency(page, invoice.currency);
  await chooseSettings(page, invoice.settings);
  if (invoice.originalInvoiceNumber !== undefined) {
    await page.getByLabel('Number of the original invoice').fill(invoice.originalInvoiceNumber);
  }
  await fillItems(page, items);
  for (const [index, { productNumber = '' }] of items.entries()) {
    await item(page, index + 1)
      .getByLabel('Product no.')
      .fill(productNumber);
  }
  if (logo !== undefined) {
    await chooseLogo(page, logo);
  }
}

async function chooseSettings(page: Page, settings: SampleInvoice['settings'] = {}): Promise<void> {
  const { invoiceKind = 'invoice', rounding = 'per-line', dateFormat = 'MM/DD/YYYY' } = settings;
  await page.getByLabel('Kind').selectOption(invoiceKind);
  await page.getByLabel('Rounding').selectOption(rounding);
  await page.getByLabel('Date format').selectOption(dateFormat);
}
