import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, item } from '../form-parts';

/** The texts and numbers of an item, with their labels in the form. */
const itemLabels = {
  description: 'Description',
  classification: 'Classification',
  note: 'Note',
  quantity: 'Quantity',
  unit: 'Unit',
  unitCost: 'Unit price',
  vatRate: 'VAT rate',
  vatCode: 'VAT code',
  vatCodeName: 'Meaning of the code',
} as const;

/** Every text and date outside the items, with its label in the form. */
const labels = {
  serviceNote: 'Name of the tool',
  documentNumber: 'Document number',
  referenceNumber: 'Cancelled invoice',
  sellerName: 'Seller name',
  sellerAddress: 'Seller address',
  sellerTaxNumber: 'Seller tax number',
  sellerRegistrationNumber: 'Registration number',
  sellerCommunityVatNumber: 'Community VAT number',
  bankAccount: 'Bank account',
  sellerStatus: 'Kind of business',
  customerName: 'Buyer name',
  customerAddress: 'Buyer address',
  customerTaxNumber: 'Buyer tax number',
  paymentMethod: 'Payment method',
  fulfilmentDate: 'Date of supply',
  issueDate: 'Date of issue',
  dueDate: 'Payment due',
  periodStart: 'First day of the period',
  periodEnd: 'Last day of the period',
} as const;

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly settings?: { readonly kind?: string; readonly electronic?: boolean; readonly design?: string };
  readonly serviceLogo?: string;
  readonly items?: readonly Readonly<Partial<Record<keyof typeof itemLabels, string>>>[];
}

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  const { settings, currency, items = [], serviceLogo } = invoice;
  await chooseSettings(page, settings);
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(invoice[field] ?? '');
  }
  await chooseCurrency(page, currency);
  await fillItems(page, items);
  if (serviceLogo !== undefined) {
    await chooseLogo(page, serviceLogo, 'Logo of the tool');
  }
}

async function chooseSettings(page: Page, settings: SampleInvoice['settings'] = {}): Promise<void> {
  await page.getByLabel('Kind of document').selectOption(settings.kind ?? 'invoice');
  await page.getByLabel('Electronic invoice').setChecked(settings.electronic ?? false);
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
