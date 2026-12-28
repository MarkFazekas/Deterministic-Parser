import type { FieldLabels } from '@generator/shared';

/** The name of every field, in the form and in the messages of the shell. */
export const labels = {
  template: 'Template',
  currency: 'Currency',
  issueDate: 'Date',
  invoiceNumber: 'Invoice number',
  logo: 'Logo',
  sellerName: 'Seller name',
  sellerAddress: 'Seller address',
  customerName: 'Buyer name',
  customerAddress: 'Buyer address',
  paymentMethod: 'Payment method',
  items: 'Items',
  'items[]': 'Item',
  'items[].description': 'Description',
  'items[].note': 'Note',
  'items[].price': 'Price',
  'items[].laterPayment': 'Later payments',
  'items[].laterPrice': 'Amount of each',
  taxRate: 'Tax rate',
  supportContact: 'Support contact',
} as const satisfies FieldLabels;
