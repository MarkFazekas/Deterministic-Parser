import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, item } from '../form-parts';

/** The texts and numbers of an item, with their labels in the form. */
const itemLabels = {
  description: 'Description',
  note: 'Note',
  quantity: 'Quantity',
  unit: 'Unit',
  unitCost: 'Unit price',
  vatRate: 'VAT rate',
  vatCode: 'VAT code',
  vatCodeName: 'Meaning of the code',
  vat: 'VAT value',
} as const;

/** Every text and date outside the items, with its label in the form. */
const labels = {
  accentColor: 'Colour',
  sellerName: 'Seller name',
  sellerAddress: 'Seller address',
  sellerTaxNumber: 'Seller tax number',
  sellerMailingAddress: 'Mailing address',
  sellerPhone: 'Seller phone',
  bankName: 'Bank name',
  bankAccount: 'Account number',
  documentNumber: 'Document number',
  referenceNumber: 'Number of the earlier document',
  customerName: 'Buyer name',
  customerAddress: 'Buyer address',
  customerTaxNumber: 'Buyer tax number',
  paymentMethod: 'Payment method',
  orderNumber: 'Order number',
  fulfilmentDate: 'Date of supply',
  issueDate: 'Date of issue',
  dueDate: 'Payment due',
  comment: 'Comment',
  serviceNote: 'Service note',
  serviceName: 'Service name',
  serviceSlogan: 'Service slogan',
} as const;

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly settings?: {
    readonly kind?: string;
    readonly electronic?: boolean;
    readonly currencySign?: string;
    readonly commentWidth?: string;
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
    await chooseLogo(page, invoice.serviceLogo, 'Service logo');
  }
}

async function chooseSettings(page: Page, settings: SampleInvoice['settings'] = {}): Promise<void> {
  await page.getByLabel('Kind of document').selectOption(settings.kind ?? 'invoice');
  await page.getByLabel('Electronic document').setChecked(settings.electronic ?? false);
  await page.getByLabel('Currency behind the total').selectOption(settings.currencySign ?? 'symbol');
  await page.getByLabel('Width of the comment').selectOption(settings.commentWidth ?? 'full');
  await page.getByLabel('Bottom of the page').selectOption(settings.design ?? 'present');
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
