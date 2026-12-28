import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, item } from '../form-parts';

/** The texts, numbers and dates of an item, with their labels in the form. */
const itemLabels = {
  description: 'Description',
  unitCost: 'Net unit cost',
  quantity: 'Quantity',
  productType: 'Product type',
  performanceDate: 'Performance date',
  discount: 'Net discount',
  discountCode: 'Discount code',
} as const;

/** Every text, number and date outside the items, with its label in the form. */
const labels = {
  invoiceNumber: 'Invoice number',
  issueDate: 'Invoice date',
  cancelledInvoiceNumber: 'Cancelled invoice number',
  cancelledInvoiceDate: 'Cancelled invoice date',
  sellerName: 'Your name',
  sellerAddress: 'Your address',
  sellerEmail: 'Your email',
  sellerTaxNumber: 'Your tax number',
  sellerVatIds: 'Your VAT IDs',
  resellerOf: 'Reseller of',
  customerName: 'Customer name',
  customerContact: 'Customer contact',
  customerEmail: 'Customer email',
  customerAddress: 'Customer address',
  customerVatId: 'Customer VAT ID',
  customerId: 'Customer ID',
  taxRate: 'VAT rate',
  reverseChargeCountry: 'Reverse charge country',
  reverseChargeRate: 'VAT rate there',
  reverseChargeAmount: 'VAT not charged',
  reverseChargeNote: 'First note',
  paymentDate: 'Payment date',
  paymentTransactionId: 'Transaction ID',
  paymentMethod: 'Payment method',
  cardLastDigits: 'Last four digits of the card',
  paymentRecipient: 'Bank account holder',
  paymentIban: 'IBAN',
  paymentBic: 'BIC',
  paymentUpdatedDate: 'Last change of the payment',
  paymentUpdatedTime: 'Time of the last change',
} as const;

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly kind?: string;
  readonly settings?: { readonly language?: string; readonly dateFormat?: string; readonly footer?: boolean };
  readonly logo?: string;
  readonly resellerLogo?: string;
  readonly items?: readonly Readonly<Partial<Record<keyof typeof itemLabels, string>>>[];
}

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  await page.getByLabel('Kind').selectOption(invoice.kind ?? 'invoice');
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(invoice[field] ?? '');
  }
  await chooseCurrency(page, invoice.currency);
  await chooseSettings(page, invoice.settings);
  await fillItems(page, invoice.items ?? []);
  if (invoice.logo !== undefined) {
    await chooseLogo(page, invoice.logo);
  }
  if (invoice.resellerLogo !== undefined) {
    await chooseLogo(page, invoice.resellerLogo, 'Shop picture');
  }
}

async function chooseSettings(page: Page, settings: SampleInvoice['settings'] = {}): Promise<void> {
  const { language = 'en', dateFormat = 'D. MMMM YYYY', footer = true } = settings;
  await page.getByLabel('Language of the labels').selectOption(language);
  await page.getByLabel('Format of the other dates').selectOption(dateFormat);
  await page.getByLabel('Print the request to pay').setChecked(footer);
}

async function fillItems(page: Page, items: NonNullable<SampleInvoice['items']>): Promise<void> {
  for (const [index, sample] of items.entries()) {
    if (index > 0) {
      await page.getByRole('button', { name: 'Add item' }).click();
    }
    for (const field of Object.keys(itemLabels) as (keyof typeof itemLabels)[]) {
      await item(page, index + 1)
        .getByLabel(itemLabels[field])
        .fill(sample[field] ?? '');
    }
  }
}
