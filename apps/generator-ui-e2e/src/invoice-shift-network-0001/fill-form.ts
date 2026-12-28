import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, fillItems, item, type SampleItem } from '../form-parts';

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly settings?: { readonly rounding?: string };
  readonly logo?: string;
  readonly items?: readonly (SampleItem & { readonly productNumber?: string })[];
  readonly payments?: readonly SamplePayment[];
}

interface SamplePayment {
  readonly date?: string;
  readonly method?: string;
  readonly amount?: string;
}

/** Every text and date outside the lists, with its label in the form. */
const labels = {
  invoiceNumber: 'Invoice number',
  issueDate: 'Date of issue',
  dueDate: 'Date due',
  sellerName: 'Your name',
  sellerAddress: 'Your address',
  clientName: 'Client name',
  clientAddress: 'Client address',
  accessUrl: 'Address of the purchase',
  offersUrl: 'Address of more offers',
  supportEmail: 'Support email',
  supportPhone: 'Support phone',
} as const;

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(invoice[field] ?? '');
  }
  await chooseCurrency(page, invoice.currency);
  await page.getByLabel('Rounding').selectOption(invoice.settings?.rounding ?? 'per-line');
  await fillItemsWithCodes(page, invoice.items);
  await fillPayments(page, invoice.payments);
  if (invoice.logo !== undefined) {
    await chooseLogo(page, invoice.logo);
  }
}

async function fillItemsWithCodes(page: Page, items: SampleInvoice['items'] = []): Promise<void> {
  await fillItems(page, items);
  for (const [index, { productNumber = '' }] of items.entries()) {
    await item(page, index + 1)
      .getByLabel('Code')
      .fill(productNumber);
  }
}

async function fillPayments(page: Page, payments: readonly SamplePayment[] = []): Promise<void> {
  for (const [index, { date = '', method = '', amount = '' }] of payments.entries()) {
    await page.getByRole('button', { name: 'Add payment' }).click();
    const row = page.getByRole('group', { name: `Payment ${String(index + 1)}`, exact: true });
    await row.getByLabel('Date of payment').fill(date);
    await row.getByLabel('Paid with').fill(method);
    await row.getByLabel('Amount paid').fill(amount);
  }
}
