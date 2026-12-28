import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, fillItems, type SampleItem } from '../form-parts';

interface SampleEntry {
  readonly name: string;
  readonly value: string;
}

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly settings?: {
    readonly kind?: string;
    readonly rounding?: string;
    readonly payOnline?: boolean;
    readonly footerReference?: boolean;
    readonly pricesExcludeTax?: boolean;
    readonly reverseChargeNote?: string;
    readonly bankInstructions?: string;
  };
  readonly logo?: string;
  readonly items?: readonly SampleItem[];
  readonly customFields?: readonly SampleEntry[];
  readonly sellerTaxIds?: readonly SampleEntry[];
  readonly clientTaxIds?: readonly SampleEntry[];
  readonly reverseCharge?: boolean;
}

/** Every text, number and date outside the lists, with its label in the form. */
const labels = {
  invoiceNumber: 'Invoice number',
  issueDate: 'Date of issue',
  dueDate: 'Date due',
  receiptNumber: 'Receipt number',
  paidDate: 'Date paid',
  paymentMethod: 'Payment method',
  closingNote: 'Text at the bottom',
  accentColor: 'Color of the top bar',
  sellerName: 'Your name',
  sellerHandle: 'Your account name',
  sellerAddress: 'Your address',
  sellerPhone: 'Your phone',
  sellerEmail: 'Your email',
  clientName: 'Client name',
  clientAddress: 'Client address',
  clientPhone: 'Client phone',
  clientEmail: 'Client email',
  shipTo: 'Ship to',
  discountName: 'Discount code',
  discount: 'Discount',
  taxName: 'Tax name',
  taxRate: 'Tax rate',
  memo: 'Text above the items',
  footer: 'Text below the totals',
  accountHolder: 'Account holder',
  bankName: 'Bank name',
  routingNumber: 'Routing number',
  accountNumber: 'Account number',
  swiftCode: 'SWIFT code',
} as const;

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(invoice[field] ?? '');
  }
  await chooseCurrency(page, invoice.currency);
  await chooseSettings(page, invoice.settings);
  await page.getByLabel('Reverse charge', { exact: true }).setChecked(invoice.reverseCharge ?? false);
  await fillEntries(page, 'field', invoice.customFields);
  await fillEntries(page, 'own tax number', invoice.sellerTaxIds);
  await fillEntries(page, 'client tax number', invoice.clientTaxIds);
  await fillItems(page, invoice.items ?? []);
  if (invoice.logo !== undefined) {
    await chooseLogo(page, invoice.logo);
  }
}

/** The settings of a new form. */
const defaultSettings = {
  kind: 'invoice',
  rounding: 'per-line',
  payOnline: true,
  footerReference: true,
  pricesExcludeTax: false,
  reverseChargeNote: 'items',
  bankInstructions: 'bank-transfer',
};

async function chooseSettings(page: Page, settings: SampleInvoice['settings']): Promise<void> {
  const chosen = { ...defaultSettings, ...settings };
  await page.getByLabel('Kind of document').selectOption(chosen.kind);
  await page.getByLabel('Rounding').selectOption(chosen.rounding);
  await page.getByLabel('Print “Pay online”').setChecked(chosen.payOnline);
  await page.getByLabel('Repeat the amount due on every page').setChecked(chosen.footerReference);
  await page.getByLabel('Print “(excl. tax)” above the prices').setChecked(chosen.pricesExcludeTax);
  await page.getByLabel('Note about reverse charge').selectOption(chosen.reverseChargeNote);
  await page.getByLabel('Payment instructions').selectOption(chosen.bankInstructions);
}

async function fillEntries(page: Page, kind: string, entries: readonly SampleEntry[] = []): Promise<void> {
  for (const [index, { name, value }] of entries.entries()) {
    await page.getByRole('button', { name: `Add ${kind}`, exact: true }).click();
    const fields = page.getByRole('group', { name: `${kind} ${String(index + 1)}`, exact: true }).getByRole('textbox');
    await fields.first().fill(name);
    await fields.last().fill(value);
  }
}
