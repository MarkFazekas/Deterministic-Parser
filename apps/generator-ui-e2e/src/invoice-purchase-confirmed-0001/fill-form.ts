import type { Page } from '@playwright/test';

import { chooseCurrency, chooseLogo } from '../form-parts';

/** The part of an input document that the tests type into the form. */
export interface SampleReceipt extends Readonly<Partial<Record<keyof typeof labels, string>>> {
  readonly currency: string;
  readonly logo?: string;
  readonly productImage?: string;
}

/** Every text, number and date, with its label in the form. */
const labels = {
  sellerName: 'Seller name',
  sellerEmail: 'Seller email',
  sellerAddress: 'Seller address',
  sellerTaxNumber: 'Seller tax number',
  customerName: 'Buyer name',
  customerEmail: 'Buyer email',
  customerAddress: 'Buyer address',
  invoiceNumber: 'Invoice number',
  purchaseDate: 'Date',
  transactionNumber: 'Transaction number',
  paymentMethod: 'Payment method',
  productName: 'Product name',
  price: 'Price',
  discount: 'Discount amount',
  discountRate: 'Discount rate',
  couponCode: 'Coupon code',
  couponDuration: 'Coupon counts',
  taxRate: 'Tax rate',
} as const;

/** Fills in a new form as a user would, with everything that an input document has. */
export async function fillForm(page: Page, receipt: SampleReceipt): Promise<void> {
  for (const field of Object.keys(labels) as (keyof typeof labels)[]) {
    await page.getByLabel(labels[field], { exact: true }).fill(receipt[field] ?? '');
  }
  await chooseCurrency(page, receipt.currency);
  if (receipt.logo !== undefined) {
    await chooseLogo(page, receipt.logo);
  }
  if (receipt.productImage !== undefined) {
    await chooseLogo(page, receipt.productImage, 'Product picture');
  }
}
