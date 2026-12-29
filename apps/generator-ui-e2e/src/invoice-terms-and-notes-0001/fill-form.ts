import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, fillItems, type SampleItem } from '../form-parts';

/** The part of an input document that the tests type into the form. */
export interface SampleReceipt extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly settings?: { readonly showTotal?: boolean };
  readonly logo?: string;
  readonly items?: readonly SampleItem[];
}

/** Every text, number and date outside the items, with its label in the form. */
const labels = {
  receiptNumber: 'Receipt number',
  paidDate: 'Date of payment',
  sellerName: 'Seller name',
  sellerPhone: 'Seller phone',
  sellerAddress: 'Seller address',
  sellerWebsite: 'Seller website',
  customerName: 'Buyer name',
  customerPhone: 'Buyer phone',
  customerEmail: 'Buyer email',
  customerAddress: 'Buyer address',
  discount: 'Discount',
  terms: 'Terms and notes',
} as const;

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, receipt: SampleReceipt): Promise<void> {
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(receipt[field] ?? '');
  }
  await chooseCurrency(page, receipt.currency);
  await page.getByLabel('Print the total above the amount paid').setChecked(receipt.settings?.showTotal ?? true);
  await fillItems(page, receipt.items ?? []);
  if (receipt.logo !== undefined) {
    await chooseLogo(page, receipt.logo);
  }
}
