import type { Locator, Page } from '@playwright/test';

import { chooseCurrency, chooseLogo } from '../form-parts';

/** The texts, dates and numbers of an item, with their labels in the form. */
const itemLabels = {
  classification: 'Classification code',
  description: 'Description',
  periodStart: 'First day',
  periodEnd: 'Last day',
  calls: 'Number of calls',
  quantity: 'Quantity',
  unit: 'Unit',
  unitCost: 'Unit price',
  vatRate: 'VAT rate',
} as const;

/** The texts of a section, with their labels in the form. */
const sectionLabels = {
  phoneNumber: 'Phone number',
  name: 'Name of the group',
} as const;

/** A payment, with its labels in the form. */
const paymentLabels = {
  date: 'Date of the payment',
  amount: 'Amount paid',
} as const;

/** Every text, date and number outside the lists, with its label in the form. */
const labels = {
  invoiceNumber: 'Invoice number',
  periodStart: 'Start of the period',
  periodEnd: 'End of the period',
  issueDate: 'Date of issue',
  dueDate: 'Due date',
  supplyDate: 'Date of supply',
  paymentMethod: 'Payment method',
  customerNumber: 'Customer number',
  billingId: 'Billing ID',
  brandName: 'Short name of the seller',
  qrCode: 'Text of the QR code',
  sellerName: 'Seller name',
  sellerAddress: 'Seller address',
  sellerTaxNumber: 'Seller tax number',
  sellerAccount: 'Seller bank account',
  sellerWebsite: 'Seller website',
  sellerPhone: 'Seller phone',
  customerName: 'Customer name',
  customerAddress: 'Customer address',
  customerTaxNumber: 'Customer tax number',
  payerName: 'Payer name',
  payerAddress: 'Payer address',
  directDebitId: 'ID for direct debit',
  notes: 'Notes',
  signatureNote: 'Note on the signature',
  software: 'Name of the program',
  certificateText: 'Text beside the mark',
  appendixNote: 'Note at the start of the appendix',
  serviceNote: 'Note on the services',
  previousInvoiceNumber: 'Number of the previous invoice',
  previousInvoiceDate: 'Date of the previous invoice',
  previousBalance: 'Balance after the previous invoice',
} as const;

type Texts<Labels> = Readonly<Partial<Record<keyof Labels, string>>>;

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Texts<typeof labels> {
  readonly currency: string;
  readonly logo?: string;
  readonly certificateLogo?: string;
  readonly sections?: readonly (Texts<typeof sectionLabels> & {
    readonly items?: readonly Texts<typeof itemLabels>[];
  })[];
  readonly payments?: readonly Texts<typeof paymentLabels>[];
}

/** The fields of a section, counted from 1. */
export function section(page: Page, position: number): Locator {
  return page.getByRole('group', { name: `Section ${String(position)}`, exact: true });
}

/** The fields of a payment, counted from 1. */
export function payment(page: Page, position: number): Locator {
  return page.getByRole('group', { name: `Payment ${String(position)}`, exact: true });
}

/** Fills in a new form as a user would, with everything that an invoice has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  const { currency, logo, certificateLogo, sections = [], payments = [] } = invoice;
  await fillTexts(page, labels, invoice);
  await chooseCurrency(page, currency);
  await fillSections(page, sections);
  await fillPayments(page, payments);
  if (logo !== undefined) {
    await chooseLogo(page, logo);
  }
  if (certificateLogo !== undefined) {
    await chooseLogo(page, certificateLogo, 'Approval mark');
  }
}

async function fillSections(page: Page, sections: NonNullable<SampleInvoice['sections']>): Promise<void> {
  for (const [index, { items = [], ...texts }] of sections.entries()) {
    if (index > 0) {
      await page.getByRole('button', { name: 'Add section' }).click();
    }
    await fillTexts(section(page, index + 1), sectionLabels, texts);
    await fillItems(section(page, index + 1), items);
  }
}

async function fillPayments(page: Page, payments: NonNullable<SampleInvoice['payments']>): Promise<void> {
  for (const [index, texts] of payments.entries()) {
    await page.getByRole('button', { name: 'Add payment' }).click();
    await fillTexts(payment(page, index + 1), paymentLabels, texts);
  }
}

/** Fills in the items of a section, which starts with an empty one. */
async function fillItems(parent: Locator, items: readonly Texts<typeof itemLabels>[]): Promise<void> {
  if (items.length === 0) {
    await parent.getByRole('button', { name: 'Remove item 1' }).click();
  }
  for (const [index, item] of items.entries()) {
    if (index > 0) {
      await parent.getByRole('button', { name: 'Add item' }).click();
    }
    await fillTexts(parent.getByRole('group', { name: `Item ${String(index + 1)}`, exact: true }), itemLabels, item);
  }
}

async function fillTexts<Field extends string>(
  parent: Page | Locator,
  names: Readonly<Record<Field, string>>,
  texts: Readonly<Partial<Record<NoInfer<Field>, string>>>,
): Promise<void> {
  for (const field of Object.keys(names) as Field[]) {
    await parent.getByLabel(names[field], { exact: true }).fill(texts[field] ?? '');
  }
}
