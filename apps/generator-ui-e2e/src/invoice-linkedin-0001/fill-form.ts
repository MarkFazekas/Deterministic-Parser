import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo, fillItems, type SampleItem } from '../form-parts';

/** The part of an input document that the tests type into the form. */
export interface SampleInvoice extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly logo?: string;
  readonly items?: readonly SampleItem[];
}

/** Every text, number and date outside the items, with its label in the form. */
const labels = {
  invoiceNumber: 'Invoice number',
  effectiveDate: 'Effective date',
  transactionId: 'Transaction ID',
  transactionDate: 'Transaction date',
  billingFrequency: 'Billing frequency',
  paymentMethod: 'Payment method',
  sellerName: 'Issuer name',
  sellerAddress: 'Issuer address',
  sellerTaxId: 'Issuer VAT number',
  customerName: 'Buyer name',
  customerLocation: 'Buyer postal code and country',
  customerEmail: 'Buyer email',
  customerTaxId: 'Buyer VAT number',
  customerDetails: 'Buyer details',
  discountDescription: 'Name of the discount',
  discount: 'Discount',
  taxRate: 'VAT rate',
  renewalPrice: 'Price of each later month',
  offerEndDate: 'End of the offer',
} as const;

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, invoice: SampleInvoice): Promise<void> {
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(invoice[field] ?? '');
  }
  await chooseCurrency(page, invoice.currency);
  await fillItems(page, invoice.items ?? []);
  if (invoice.logo !== undefined) {
    await chooseLogo(page, invoice.logo);
  }
}
