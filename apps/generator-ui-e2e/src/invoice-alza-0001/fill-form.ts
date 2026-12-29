import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo } from '../form-parts';

/** The lists of the form: what an entry is called, and the label of each of its fields. */
const lists = {
  items: {
    name: 'Item',
    labels: {
      code: 'Code',
      description: 'Description',
      quantity: 'Quantity',
      unitPrice: 'Price of one unit with VAT',
      vatRate: 'VAT rate',
      warranty: 'Months of warranty',
    },
  },
  erasureCodes: { name: 'Erasure code', labels: { product: 'Code of the product', code: 'Code for erasing' } },
  offers: {
    name: 'Offer',
    labels: {
      product: 'For the product',
      service: 'Service',
      price: 'Price of the service',
      availableUntil: 'Available until',
    },
  },
} as const;

/** Every text and date outside the lists, with its label in the form. */
const labels = {
  documentNumber: 'Document number',
  sellerName: 'Seller name',
  sellerAddress: 'Seller address',
  sellerRegistrationNumber: 'Seller registration number',
  sellerTaxNumber: 'Seller tax number',
  sellerVatNumber: 'Seller VAT number',
  sellerWebsite: 'Seller website',
  sellerContact: 'Seller contact',
  sellerPhone: 'Seller phone',
  transactionDate: 'Date of the transaction',
  dueDate: 'Payment due',
  receivedDate: 'Goods received on',
  paymentMethod: 'Payment method',
  bankName: 'Bank name',
  iban: 'IBAN',
  bic: 'BIC/SWIFT code',
  bankAccount: 'Account number',
  originalInvoiceNumber: 'Original invoice',
  originalInvoiceDate: 'Original invoice date',
  referenceNumber: 'Reference number',
  customerName: 'Customer name',
  customerStreet: 'Customer street',
  customerPostalCode: 'Postal code',
  customerCity: 'City',
  customerRegistrationNumber: 'Customer registration number',
  customerTaxNumber: 'Customer tax number',
  customerVatNumber: 'Customer VAT number',
  customerEmail: 'Customer e-mail',
  customerPhone: 'Customer phone',
  paymentNote: 'Payment note',
  productIdentifiers: 'Product identifiers',
  note: 'Note',
  legalNote: 'Note in italics',
  offersNote: 'Note below the offers',
  advertTitle: 'Advertisement title',
  advertText: 'Advertisement text',
  advertLink: 'Advertisement address',
  terms: 'Terms',
  securityMark: 'Security mark',
  printedBy: 'Printed by',
  printedAt: 'Printed at',
} as const;

/** The pictures, with their names in the form. */
const pictures = { logo: 'Logo', advertLogo: 'Advertisement picture', stamp: 'Stamp' } as const;

type Entry = Readonly<Record<string, string>>;

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice
  extends
    Readonly<Partial<Record<keyof typeof labels | keyof typeof pictures, string>>>,
    Readonly<Partial<Record<keyof typeof lists, readonly Entry[]>>> {
  readonly currency: string;
  readonly settings?: { readonly kind?: string };
  readonly issueDate?: string;
}

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  await page.getByLabel('Kind of document').selectOption(invoice.settings?.kind ?? 'invoice');
  await chooseCurrency(page, invoice.currency);
  await page.getByLabel('Date of issue').fill(invoice.issueDate ?? '');
  await fillTexts(page, invoice);
  for (const list of Object.keys(lists) as (keyof typeof lists)[]) {
    await fillList(page, lists[list], invoice[list] ?? []);
  }
  await choosePictures(page, invoice);
}

async function fillTexts(page: Page, invoice: SampleInvoice): Promise<void> {
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    const text = invoice[field];
    if (text !== undefined) {
      await page.getByLabel(labels[field], { exact: true }).fill(text);
    }
  }
}

async function choosePictures(page: Page, invoice: SampleInvoice): Promise<void> {
  for (const picture of Object.keys(pictures) as (keyof typeof pictures)[]) {
    const dataUrl = invoice[picture];
    if (dataUrl !== undefined) {
      await chooseLogo(page, dataUrl, pictures[picture]);
    }
  }
}

async function fillList(
  page: Page,
  { name, labels: entryLabels }: { readonly name: string; readonly labels: Entry },
  entries: readonly Entry[],
): Promise<void> {
  for (const [index, entry] of entries.entries()) {
    const row = page.getByRole('group', { name: `${name} ${String(index + 1)}`, exact: true });
    // A new form has one item, and no entry of the other lists.
    if ((await row.count()) === 0) {
      await page.getByRole('button', { name: `Add ${name.toLowerCase()}`, exact: true }).click();
    }
    for (const [field, label] of Object.entries(entryLabels)) {
      await row.getByLabel(label, { exact: true }).fill(entry[field] ?? '');
    }
  }
}
