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
  issueDate: 'Date of issue',
  transactionNumber: 'Transaction number',
  purchaseDate: 'Date of purchase',
  statementDescriptor: 'Name on the card statement',
  sellerName: 'Your name',
  sellerAddress: 'Your address',
  sellerVatNumber: 'Your tax number',
  clientName: 'Client name',
  clientAddress: 'Client address',
  clientEmail: 'Client email',
  clientVatNumber: 'Client tax number',
  taxRate: 'Tax rate',
  installmentFee: 'Installment fee',
  taxNote: 'Note on the tax',
  helpWebsite: 'Website for questions',
} as const;

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  const { items = [], logo, settings = {} } = invoice;
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(invoice[field] ?? '');
  }
  await chooseCurrency(page, invoice.currency);
  await page.getByLabel('Rounding').selectOption(settings.rounding ?? 'per-line');
  await page.getByLabel('Date format').selectOption(settings.dateFormat ?? 'DD/MM/YYYY');
  await fillItems(page, items);
  if (logo !== undefined) {
    await chooseLogo(page, logo);
  }
}
