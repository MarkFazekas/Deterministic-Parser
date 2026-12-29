import type { Locator, Page } from '@playwright/test';

import { chooseCurrency, chooseLogo } from '../form-parts';

/** The texts and numbers of an item, with their labels in the form. */
const itemLabels = {
  description: 'Description',
  vatRate: 'VAT rate',
  quantity: 'Quantity',
  unit: 'Unit',
  duration: 'Duration',
  unitCost: 'Unit price',
} as const;

/** The texts of a section, with their labels in the form. */
const sectionLabels = {
  contractNumber: 'Contract number',
  contractName: 'Contract name',
  phoneNumber: 'Phone number',
  name: 'Name of the group',
} as const;

/** Every text and date outside the sections, with its label in the form. */
const labels = {
  customerNumber: 'Customer number',
  invoiceNumber: 'Invoice number',
  supplyDate: 'Date of supply',
  issueDate: 'Date of issue',
  dueDate: 'Due date',
  paymentMethod: 'Payment method',
  barcode: 'Digits of the barcode',
  sellerName: 'Seller name',
  sellerAddress: 'Seller address',
  sellerBank: 'Seller bank',
  sellerAccount: 'Seller bank account',
  sellerTaxNumber: 'Seller tax number',
  sellerPhone: 'Seller phone',
  sellerEmail: 'Seller email',
  sellerWebsite: 'Seller website',
  customerName: 'Customer name',
  customerAddress: 'Customer address',
  customerTaxNumber: 'Customer tax number',
  mailingAddress: 'Mailing address',
  notice: 'Notice',
  legalNotes: 'Legal notes',
} as const;

type Texts<Labels> = Readonly<Partial<Record<keyof Labels, string>>>;

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Texts<typeof labels> {
  readonly currency: string;
  readonly logo?: string;
  readonly sections?: readonly (Texts<typeof sectionLabels> & {
    readonly items?: readonly Texts<typeof itemLabels>[];
  })[];
}

/** The fields of a section, counted from 1. */
export function section(page: Page, position: number): Locator {
  return page.getByRole('group', { name: `Section ${String(position)}`, exact: true });
}

/** Fills in a new form as a user would, with everything that an invoice has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  const { currency, logo, sections = [] } = invoice;
  await fillTexts(page, labels, invoice);
  await chooseCurrency(page, currency);
  if (logo !== undefined) {
    await chooseLogo(page, logo);
  }
  for (const [index, { items = [], ...texts }] of sections.entries()) {
    if (index > 0) {
      await page.getByRole('button', { name: 'Add section' }).click();
    }
    await fillTexts(section(page, index + 1), sectionLabels, texts);
    await fillItems(section(page, index + 1), items);
  }
}

async function fillItems(parent: Locator, items: readonly Texts<typeof itemLabels>[]): Promise<void> {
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
