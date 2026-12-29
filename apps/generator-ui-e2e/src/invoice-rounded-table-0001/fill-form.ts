import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, item } from '../form-parts';

/** The texts and numbers of an item, with their labels in the form. */
const itemLabels = { description: 'Product', quantity: 'Quantity', unitCost: 'Price' } as const;

/** Every text, number and date outside the items that each kind has, with its label in the form. */
const labels = {
  invoiceNumber: 'Invoice number',
  issueDate: 'Invoice date',
  orderNumber: 'Order number',
  orderDate: 'Order date',
  paymentMethod: 'Payment method',
  shippingMethod: 'Shipping method',
  sellerName: 'Seller name',
  sellerAddress: 'Seller address',
  sellerWebsite: 'Seller website',
  sellerEmail: 'Seller email',
  sellerNumbers: 'Seller numbers',
  customerName: 'Buyer name',
  customerAddress: 'Buyer address',
  customerEmail: 'Buyer email',
  customerPhone: 'Buyer phone',
  recipientName: 'Recipient name',
  recipientAddress: 'Recipient address',
  recipientEmail: 'Recipient email',
  recipientPhone: 'Recipient phone',
  shipping: 'Shipping and packaging',
  taxRate: 'VAT rate',
} as const;

type SampleItem = Readonly<Partial<Record<keyof typeof itemLabels | 'tax', string>>>;

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly settings?: { readonly invoiceKind?: string };
  readonly logo?: string;
  readonly originalInvoiceNumber?: string;
  readonly items?: readonly SampleItem[];
}

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  await page.getByLabel('Kind').selectOption(invoice.settings?.invoiceKind ?? 'invoice');
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(invoice[field] ?? '');
  }
  await chooseCurrency(page, invoice.currency);
  if (invoice.originalInvoiceNumber !== undefined) {
    await page.getByLabel('Number of the original invoice').fill(invoice.originalInvoiceNumber);
  }
  await fillItems(page, invoice.items ?? []);
  if (invoice.logo !== undefined) {
    await chooseLogo(page, invoice.logo);
  }
}

async function fillItems(page: Page, items: readonly SampleItem[]): Promise<void> {
  for (const [index, sample] of items.entries()) {
    if (index > 0) {
      await page.getByRole('button', { name: 'Add item' }).click();
    }
    const row = item(page, index + 1);
    for (const field of Object.keys(itemLabels) as (keyof typeof itemLabels)[]) {
      await row.getByLabel(itemLabels[field]).fill(sample[field] ?? '');
    }
    // Only a credit invoice has this field.
    if (sample.tax !== undefined) {
      await row.getByLabel('VAT').fill(sample.tax);
    }
  }
}
