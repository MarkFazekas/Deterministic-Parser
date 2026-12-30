import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, item } from '../form-parts';

/** The texts and numbers of an item, with their labels in the form. */
const itemLabels = {
  description: 'Description',
  code: 'Code',
  quantity: 'Quantity',
  price: 'Price',
} as const;

/** Every text and date outside the items, with its label in the form. */
const labels = {
  invoiceNumber: 'Invoice number',
  orderNumber: 'Order number',
  issueDate: 'Date of issue',
  supplyDate: 'Date of supply',
  sellerName: 'Seller name',
  sellerAddress: 'Seller address',
  sellerCompanyNumber: 'Seller company number',
  sellerTaxNumber: 'Seller tax number',
  sellerRegistration: 'Seller note',
  buyerName: 'Buyer name',
  buyerAddress: 'Buyer address',
  buyerCompanyNumber: 'Buyer company number',
  buyerTaxNumber: 'Buyer tax number',
  recipientName: 'Recipient name',
  recipientAddress: 'Recipient address',
  shareNote: 'Text to share',
  shareTag: 'Tag to share',
  packingCode: 'Packing code',
  carrierCode: 'Carrier code',
  shipping: 'Price of the shipping',
  shippingMethod: 'Shipping method',
  discount: 'Discount',
  vatCurrency: 'Currency of the VAT summary',
  exchangeRate: 'Exchange rate',
  vatNote: 'Reason for no VAT',
  email: 'Email',
  phone: 'Phone number',
  website: 'Website',
} as const;

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly logo?: string;
  readonly items?: readonly Readonly<Partial<Record<keyof typeof itemLabels, string>>>[];
}

/** Fills in a new form as a user would, with everything that an invoice has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  const { currency, logo, items = [] } = invoice;
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(invoice[field] ?? '');
  }
  await chooseCurrency(page, currency);
  await fillItems(page, items);
  if (logo !== undefined) {
    await chooseLogo(page, logo);
  }
}

async function fillItems(page: Page, items: NonNullable<SampleInvoice['items']>): Promise<void> {
  for (const [index, sample] of items.entries()) {
    if (index > 0) {
      await page.getByRole('button', { name: 'Add item' }).click();
    }
    for (const field of Object.keys(itemLabels) as (keyof typeof itemLabels)[]) {
      await item(page, index + 1)
        .getByLabel(itemLabels[field], { exact: true })
        .fill(sample[field] ?? '');
    }
  }
}
