import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, item } from '../form-parts';

/** The texts and numbers of an item, with their labels in the form. */
const itemLabels = {
  description: 'Description',
  quantity: 'Quantity',
  unit: 'Unit',
  unitCost: 'Unit price',
  vatRate: 'VAT rate',
  vatCode: 'VAT code',
} as const;

/** Every text and date outside the items, with its label in the form. */
const labels = {
  sellerName: 'Seller name',
  sellerAddress: 'Seller address',
  sellerWebsite: 'Seller website',
  sellerTaxNumber: 'Seller tax number',
  sellerEuVatNumber: 'Seller EU VAT number',
  paymentMethod: 'Payment method',
  bankName: 'Bank',
  bankAccount: 'Bank account',
  iban: 'IBAN',
  swiftCode: 'SWIFT code',
  customerName: 'Customer name',
  customerAddress: 'Customer address',
  customerTaxNumber: 'Customer tax number',
  customerEuVatNumber: 'Customer EU VAT number',
  partnerCode: 'Partner code',
  invoiceNumber: 'Invoice number',
  issueDate: 'Invoice date',
  fulfilmentDate: 'Delivery date',
  dueDate: 'Payment due',
  comment: 'Comment',
  serviceName: 'Name of the service',
  serviceVersion: 'Version of the software',
} as const;

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly logo?: string;
  readonly items?: readonly Readonly<Partial<Record<keyof typeof itemLabels, string>>>[];
}

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  const { currency, items = [], logo } = invoice;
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
