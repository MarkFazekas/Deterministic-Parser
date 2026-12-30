import type { Page } from '@playwright/test';

import { chooseCurrency, item } from '../form-parts';

/** The texts and numbers of an item, with their labels in the form. */
const itemLabels = {
  description: 'Description',
  identifier: 'Identifier',
  quantity: 'Quantity',
  unit: 'Unit',
  unitCost: 'Unit price',
  vatRate: 'VAT rate',
} as const;

/** Every text and date outside the items, with its label in the form. */
const labels = {
  documentNumber: 'Invoice number',
  sellerName: 'Seller name',
  sellerAddress: 'Seller address',
  sellerTaxNumber: 'Seller tax number',
  sellerPhone: 'Seller phone number',
  bankAccount: 'Bank account',
  iban: 'IBAN',
  sellerEmail: 'Seller email',
  sellerWebsite: 'Seller website',
  customerName: 'Customer name',
  customerNumber: 'Customer number',
  customerAddress: 'Customer address',
  customerTaxNumber: 'Customer tax number',
  paymentMethod: 'Payment method',
  fulfilmentDate: 'Date of supply',
  dueDate: 'Due date',
  issueDate: 'Date of issue',
  accountingDate: 'Date of supply for accounting',
  note: 'Note below the total',
  softwareNote: 'Note of the program',
} as const;

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly items?: readonly Readonly<Partial<Record<keyof typeof itemLabels, string>>>[];
}

/** Fills in a new form as a user would, with everything that an invoice has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  const { currency, items = [] } = invoice;
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(invoice[field] ?? '');
  }
  await chooseCurrency(page, currency);
  await fillItems(page, items);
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
