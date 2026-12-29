import type { Page } from '@playwright/test';

import { chooseCurrency, item } from '../form-parts';

/** The texts and numbers of an item, with their labels in the form. */
const itemLabels = {
  description: 'Description',
  classification: 'Goods or service code',
  note: 'Note',
  quantity: 'Quantity',
  unit: 'Unit',
  unitCost: 'Unit price',
  discountRate: 'Discount',
  vatRate: 'VAT rate',
  vatCode: 'VAT code',
  vatCodeName: 'Meaning of the VAT code',
} as const;

/** Every text and date outside the items, with its label in the form. */
const labels = {
  documentNumber: 'Document number',
  proformaNumber: 'Paid proforma',
  sellerName: 'Seller name',
  sellerAddress: 'Seller address',
  sellerTaxNumber: 'Seller tax number',
  bankAccount: 'Bank account',
  sellerEmail: 'Seller email',
  customerName: 'Customer name',
  customerAddress: 'Customer address',
  customerTaxNumber: 'Customer tax number',
  paymentMethod: 'Payment method',
  issueDate: 'Date of issue',
  fulfilmentDate: 'Date of supply',
  dueDate: 'Due date',
  softwareNote: 'Name and website of the program',
  complianceNote: 'Note of the program',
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
