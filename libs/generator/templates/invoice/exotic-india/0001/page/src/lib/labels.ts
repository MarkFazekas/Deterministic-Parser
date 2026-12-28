import type { FieldLabels } from '@generator/shared';

/** The name of every field, in the form and in the messages of the shell. */
export const labels = {
  template: 'Template',
  currency: 'Currency',
  logo: 'Logo',
  clientName: 'Client name',
  invoiceNumber: 'Invoice number',
  issueDate: 'Date',
  items: 'Items',
  'items[]': 'Item',
  'items[].description': 'Description',
  'items[].unitCost': 'Unit price',
  'items[].quantity': 'Quantity',
  discount: 'Coupon',
  sellerAddress: 'Your address',
  billingAddress: 'Billing address',
} as const satisfies FieldLabels;
