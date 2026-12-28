import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo } from '../form-parts';

/** The part of an input document that the tests type into the form. */
export interface SampleReceipt extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly settings?: { readonly numberLabel?: string; readonly schoolNameOnTop?: boolean };
  readonly logo?: string;
  readonly reverseCharge?: boolean;
}

/** Every text, number and date, with its label in the form. */
const labels = {
  schoolName: 'School name',
  ownerName: 'School owner',
  supplierAddress: 'Supplier address',
  supplierTaxId: 'Supplier tax number',
  customerName: 'Buyer name',
  customerEmail: 'Buyer email',
  billingAddress: 'Billing address',
  customerTaxId: 'Buyer tax number',
  deliveryAddress: 'Delivery address',
  orderNumber: 'Number',
  purchaseDate: 'Purchase date',
  issueDate: 'Issue date',
  paymentMethod: 'Payment method',
  cardholder: 'Name on the card',
  productName: 'Course name',
  productId: 'Course ID',
  price: 'Price',
  discountCode: 'Discount code',
  discount: 'Discount',
  taxRate: 'Tax rate',
} as const;

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, receipt: SampleReceipt): Promise<void> {
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(receipt[field] ?? '');
  }
  await chooseCurrency(page, receipt.currency);
  const { numberLabel = 'Order Number', schoolNameOnTop = true } = receipt.settings ?? {};
  await page.getByLabel('Name of the number').selectOption(numberLabel);
  await page.getByLabel('Print the school name above the title').setChecked(schoolNameOnTop);
  await page.getByLabel('Reverse charge').setChecked(receipt.reverseCharge ?? false);
  if (receipt.logo !== undefined) {
    await chooseLogo(page, receipt.logo);
  }
}
