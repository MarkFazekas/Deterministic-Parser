import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, item } from '../form-parts';

/** The texts and numbers of an item, with their labels in the form. */
const itemLabels = { description: 'Product', quantity: 'Quantity', price: 'Price' } as const;

/** Every text and date outside the items, with its label in the form. */
const labels = {
  invoiceNumber: 'Invoice number',
  issueDate: 'Invoice date',
  orderNumber: 'Order number',
  orderDate: 'Order date',
  paymentMethod: 'Payment method',
  sellerName: 'Seller name',
  sellerAddress: 'Seller address',
  customerName: 'Buyer name',
  customerAddress: 'Buyer address',
  customerTaxNumber: 'Buyer tax number',
  customerCountry: 'Buyer country',
  customerEmail: 'Buyer email',
  footerHeading: 'Footer heading',
  footerText: 'Footer text',
} as const;

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly logo?: string;
  readonly items?: readonly Readonly<Partial<Record<keyof typeof itemLabels, string>>>[];
}

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(invoice[field] ?? '');
  }
  await chooseCurrency(page, invoice.currency);
  await fillItems(page, invoice.items ?? []);
  if (invoice.logo !== undefined) {
    await chooseLogo(page, invoice.logo);
  }
}

async function fillItems(page: Page, items: NonNullable<SampleInvoice['items']>): Promise<void> {
  for (const [index, sample] of items.entries()) {
    if (index > 0) {
      await page.getByRole('button', { name: 'Add item' }).click();
    }
    for (const field of Object.keys(itemLabels) as (keyof typeof itemLabels)[]) {
      await item(page, index + 1)
        .getByLabel(itemLabels[field])
        .fill(sample[field] ?? '');
    }
  }
}
