import type { FieldLabels } from '@generator/shared';

/** The names of the fields that every version has, in the form and in the messages of the shell. */
export const paymentLabels = {
  template: 'Template',
  currency: 'Currency',
  providerName: 'Provider name',
  title: 'Title',
  transactionDate: 'Date of payment',
  transactionTime: 'Time of payment',
  timeZone: 'Time zone',
  transactionType: 'Transaction type',
  transactionId: 'Transaction ID',
  transactionStatus: 'Transaction status',
  invoiceId: 'Invoice ID',
  billingAddress: 'Billing address',
  addressStatus: 'Address status',
  trackingNote: 'Text about tracking',
  items: 'Items',
  'items[]': 'Item',
  'items[].productNumber': 'Item ID',
  'items[].description': 'Description',
  'items[].unitCost': 'Unit price',
  'items[].quantity': 'Quantity',
  salesTax: 'Sales tax',
  shipping: 'Shipping',
  handling: 'Handling',
  insurance: 'Insurance',
  discount: 'Discount',
  fee: 'Transaction fee',
  sellerName: 'Seller name',
  sellerWebsite: 'Seller website',
  sellerEmail: 'Seller email',
  sellerPhone: 'Seller phone',
  receiverStatus: 'Seller status',
  helpNote: 'Text about help',
} as const satisfies FieldLabels;

/** The names of the fields of an item, for the list of items. */
export const itemLabels = {
  productNumber: paymentLabels['items[].productNumber'],
  description: paymentLabels['items[].description'],
  unitCost: paymentLabels['items[].unitCost'],
  quantity: paymentLabels['items[].quantity'],
};
