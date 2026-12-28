import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, fillItems, type SampleItem } from '../form-parts';

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly settings?: { readonly rounding?: string; readonly dateFormat?: string };
  readonly logo?: string;
  readonly items?: readonly SampleItem[];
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

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(invoice[field] ?? '');
  }
  await chooseCurrency(page, invoice.currency);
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
