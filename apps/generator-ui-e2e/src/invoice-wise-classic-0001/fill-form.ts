import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, fillItems, type SampleItem } from '../form-parts';

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly settings?: { readonly rounding?: string; readonly dateFormat?: string; readonly banner?: boolean };
  readonly logo?: string;
  readonly items?: readonly SampleItem[];
}

/** Every text, number and date outside the items, with its label in the form. */
const labels = {
  invoiceNumber: 'Invoice number',
  issueDate: 'Date of issue',
  sellerName: 'Your name',
  sellerAddress: 'Your address',
  sellerPhone: 'Your phone',
  sellerEmail: 'Your email',
  sellerWebsite: 'Your website',
  clientName: 'Client name',
  clientAddress: 'Client address',
  clientPhone: 'Client phone',
  discount: 'Discount',
  taxRate: 'Tax rate',
  terms: 'Terms',
  accountHolder: 'Account holder',
  accountNumber: 'Account number',
  abaRoutingNumber: 'ABA routing number',
  wireRoutingNumber: 'Wire routing number',
  otherBankDetails: 'Other bank details',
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

async function chooseSettings(page: Page, settings: SampleInvoice['settings'] = {}): Promise<void> {
  const { rounding = 'per-line', dateFormat = 'MM/DD/YYYY', banner = false } = settings;
  await page.getByLabel('Rounding').selectOption(rounding);
  await page.getByLabel('Date format').selectOption(dateFormat);
  await page.getByLabel('Print the Wise banner').setChecked(banner);
}
