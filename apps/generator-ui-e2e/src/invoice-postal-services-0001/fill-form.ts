import type { Locator, Page } from '@playwright/test';

import { chooseCurrency, item } from '../form-parts';

/** The texts and numbers of an item, with their labels in the form. */
const itemLabels = {
  articleNumber: 'Article number',
  description: 'Description',
  unit: 'Unit',
  quantity: 'Quantity',
  unitPrice: 'Price',
  pricePer: 'Units per price',
  vatRate: 'VAT rate',
} as const;

/** The texts, dates and numbers of a post office, with their labels in the form. */
const officeLabels = {
  name: 'Name of the post office',
  periodStart: 'First day of the period',
  periodEnd: 'Last day of the period',
  grossAmount: 'Gross value',
  reducedGrossAmount: 'Gross value after discount',
} as const;

/** A day of a post office, with its labels in the form. */
const dayLabels = {
  date: 'Date of the day',
  amount: 'Net value of the day',
} as const;

/** Every text and date outside the lists, with its label in the form. */
const labels = {
  invoiceNumber: 'Invoice number',
  sellerName: 'Seller name',
  sellerAddress: 'Seller address',
  sellerAccount: 'Seller bank account',
  sellerSwift: 'Seller SWIFT code',
  sellerIban: 'Seller IBAN',
  sellerTaxNumber: 'Seller tax number',
  sellerGroupTaxNumber: 'Seller group tax number',
  sellerEuTaxNumber: 'Seller EU tax number',
  issueDate: 'Date of issue',
  supplyDate: 'Date of supply',
  dueDate: 'Due date',
  paymentMethod: 'Payment method',
  orderNumber: 'Order number',
  agreementNumber: 'Agreement number',
  identifier: 'Identifier',
  contractNumber: 'Contract number',
  mailingAddress: 'Mailing name and address',
  siteAddress: 'Site name and address',
  buyerName: 'Buyer name',
  buyerAddress: 'Buyer address',
  buyerCode: 'Buyer code',
  buyerTaxNumber: 'Buyer tax number',
  paymentNote: 'Note on the payment',
  referenceNote: 'Note on the reference',
  footer: 'Text at the bottom',
} as const;

type Texts<Labels> = Readonly<Partial<Record<keyof Labels, string>>>;

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Texts<typeof labels> {
  readonly currency: string;
  readonly items?: readonly Texts<typeof itemLabels>[];
  readonly offices?: readonly (Texts<typeof officeLabels> & {
    readonly days?: readonly Texts<typeof dayLabels>[];
  })[];
}

/** The fields of a post office, counted from 1. */
export function office(page: Page, position: number): Locator {
  return page.getByRole('group', { name: `Post office ${String(position)}`, exact: true });
}

/** Fills in a new form as a user would, with everything that an invoice has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  const { currency, items = [], offices = [] } = invoice;
  await fillTexts(page, labels, invoice);
  await chooseCurrency(page, currency);
  for (const [index, texts] of items.entries()) {
    if (index > 0) {
      await page.getByRole('button', { name: 'Add item' }).click();
    }
    await fillTexts(item(page, index + 1), itemLabels, texts);
  }
  for (const [index, { days = [], ...texts }] of offices.entries()) {
    await page.getByRole('button', { name: 'Add post office', exact: true }).click();
    await fillTexts(office(page, index + 1), officeLabels, texts);
    await fillDays(office(page, index + 1), days);
  }
}

/** Fills in the days of a post office, which starts with an empty one. */
async function fillDays(parent: Locator, days: readonly Texts<typeof dayLabels>[]): Promise<void> {
  for (const [index, day] of days.entries()) {
    if (index > 0) {
      await parent.getByRole('button', { name: 'Add day' }).click();
    }
    await fillTexts(parent.getByRole('group', { name: `Day ${String(index + 1)}`, exact: true }), dayLabels, day);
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
