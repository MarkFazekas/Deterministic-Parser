import type { FieldLabels } from '@generator/shared';

/** The name of every field, in the form and in the messages of the shell. */
export const labels = {
  template: 'Template',
  currency: 'Currency',
  sellerName: 'Seller name',
  sellerEmail: 'Seller email',
  logo: 'Logo',
  sellerAddress: 'Seller address',
  sellerTaxNumber: 'Seller tax number',
  customerName: 'Buyer name',
  customerEmail: 'Buyer email',
  customerAddress: 'Buyer address',
  purchaseDate: 'Date',
  invoiceNumber: 'Invoice number',
  transactionNumber: 'Transaction number',
  paymentMethod: 'Payment method',
  productName: 'Product name',
  productImage: 'Product picture',
  price: 'Price',
  couponCode: 'Coupon code',
  couponDuration: 'Coupon counts',
  discount: 'Discount amount',
  discountRate: 'Discount rate',
  taxRate: 'Tax rate',
} as const satisfies FieldLabels;
