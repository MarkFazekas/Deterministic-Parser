import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, item } from '../form-parts';

/** The texts and numbers of an item, with their labels in the form. */
const itemLabels = {
  description: 'Description',
  quantity: 'Quantity',
  unitCost: 'Unit price',
  vatRate: 'VAT rate',
  vatCode: 'VAT code',
  vatCodeName: 'Name of the VAT code',
} as const;

/** Every text and date outside the items, with its label in the form. */
const labels = {
  invoiceNumber: 'Invoice number',
  waybillNumber: 'Waybill number',
  partnerCode: 'Partner code',
  issueDate: 'Date of issue',
  dueDate: 'Due date',
  supplyDate: 'Date of supply',
  sellerName: 'Carrier name',
  sellerTaxNumber: 'Carrier tax number',
  sellerAddress: 'Carrier address',
  sellerWebsite: 'Carrier web address',
  consigneeName: 'Consignee name',
  consigneeAddress: 'Consignee address',
  consigneeTaxNumber: 'Consignee tax number',
  senderIataCode: 'IATA code of the sender',
  consigneeIataCode: 'IATA code of the consignee',
  customsNumber: 'Customs identification number',
  customsDuty: 'Customs duty',
  importVat: 'Import VAT',
  chargesVatCode: 'Code in the VAT breakdown',
  chargesVatCodeName: 'Name of the code in the VAT breakdown',
  remarks: 'Remarks',
  paymentTerms: 'Payment terms',
  issueNote: 'Note about the issue',
} as const;

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly logo?: string;
  readonly items?: readonly Readonly<Partial<Record<keyof typeof itemLabels, string>>>[];
}

/** Fills in a new form as a user would, with everything that an invoice has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  const { currency, logo, items = [] } = invoice;
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(invoice[field] ?? '');
  }
  await chooseCurrency(page, currency);
  await fillItems(page, items);
  if (logo !== undefined) {
    await chooseLogo(page, logo);
  }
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
