import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, item } from '../form-parts';

/** The texts and numbers of an item, with their labels in the form. */
const itemLabels = {
  description: 'Description',
  note: 'Note',
  quantity: 'Quantity',
  unit: 'Unit',
  unitCost: 'Net unit price',
  vatRate: 'VAT rate',
  vatCode: 'VAT code',
} as const;

/** Every text and date outside the items, with its label in the form. */
const labels = {
  documentNumber: 'Document number',
  referenceNumber: 'Number of the earlier document',
  sellerName: 'Seller name',
  sellerAddress: 'Seller address',
  sellerTaxNumber: 'Seller VAT ID',
  sellerCompanyNumber: 'Company registration number',
  sellerEuVatNumber: 'Seller EU VAT ID',
  bankAccount: 'Bank account number',
  iban: 'IBAN',
  bankName: 'Bank name',
  bankCode: 'SWIFT or BIC',
  customerName: 'Buyer name',
  customerAddress: 'Buyer address',
  customerTaxNumber: 'Buyer VAT ID',
  issueDate: 'Issue date',
  fulfilmentDate: 'Fulfilment date',
  dueDate: 'Due date',
  paymentMethod: 'Payment method',
  comment: 'Comment',
  legalNote: 'Legal note',
  serviceNote: 'Service note',
} as const;

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly settings?: {
    readonly kind?: string;
    readonly electronic?: boolean;
    readonly paid?: boolean;
    readonly rounding?: string;
    readonly design?: string;
  };
  readonly logo?: string;
  readonly serviceLogo?: string;
  readonly items?: readonly Readonly<Partial<Record<keyof typeof itemLabels, string>>>[];
}

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  await chooseSettings(page, invoice.settings);
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(invoice[field] ?? '');
  }
  await chooseCurrency(page, invoice.currency);
  await fillItems(page, invoice.items ?? []);
  if (invoice.logo !== undefined) {
    await chooseLogo(page, invoice.logo);
  }
  if (invoice.serviceLogo !== undefined) {
    await chooseLogo(page, invoice.serviceLogo, 'Service picture');
  }
}

async function chooseSettings(page: Page, settings: SampleInvoice['settings'] = {}): Promise<void> {
  await page.getByLabel('Kind of document').selectOption(settings.kind ?? 'invoice');
  await page.getByLabel('Electronic document, changes the title').setChecked(settings.electronic ?? false);
  await page.getByLabel('Paid, prints a stamp').setChecked(settings.paid ?? false);
  await page.getByLabel('Rounding of the items').selectOption(settings.rounding ?? 'whole');
  await page.getByLabel('Design').selectOption(settings.design ?? 'newest');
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
