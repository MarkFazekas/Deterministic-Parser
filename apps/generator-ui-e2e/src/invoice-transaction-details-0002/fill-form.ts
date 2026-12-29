import type { Page } from '@playwright/test';

import { chooseCurrency, fillItems, item, type SampleItem } from '../form-parts';

/** The part of an input document that the tests type into the form. */
export interface SampleTransaction extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly items?: readonly (SampleItem & { readonly productNumber?: string })[];
}

/** Every text, date and amount outside the items, with its label in the form. */
const labels = {
  providerName: 'Provider name',
  title: 'Title',
  transactionDate: 'Date of payment',
  transactionTime: 'Time of payment',
  timeZone: 'Time zone',
  transactionType: 'Transaction type',
  transactionId: 'Transaction ID',
  transactionStatus: 'Transaction status',
  invoiceId: 'Invoice ID',
  billingAddress: 'Billing address',
  addressStatus: 'Address status',
  trackingNote: 'Text about tracking',
  salesTax: 'Sales tax',
  shipping: 'Shipping',
  handling: 'Handling',
  insurance: 'Insurance',
  discount: 'Discount',
  fee: 'Transaction fee',
  sellerName: 'Seller name',
  sellerWebsite: 'Seller website',
  sellerEmail: 'Seller email',
  sellerPhone: 'Seller phone',
  receiverStatus: 'Seller status',
  helpNote: 'Text about help',
  helpLink: 'Underlined words about help',
} as const;

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, { currency, items = [], ...texts }: SampleTransaction): Promise<void> {
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(texts[field] ?? '');
  }
  await chooseCurrency(page, currency);
  await fillItems(page, items);
  for (const [index, { productNumber = '' }] of items.entries()) {
    await item(page, index + 1)
      .getByLabel('Item ID')
      .fill(productNumber);
  }
}
