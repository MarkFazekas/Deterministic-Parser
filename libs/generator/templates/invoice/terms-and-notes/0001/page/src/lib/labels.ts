import type { FieldLabels } from '@generator/shared';

/** The name of every field, in the form and in the messages of the shell. */
export const labels = {
  template: 'Template',
  currency: 'Currency',
  settings: 'Settings',
  'settings.showTotal': 'Print the total above the amount paid',
  logo: 'Logo',
  sellerName: 'Seller name',
  sellerPhone: 'Seller phone',
  sellerAddress: 'Seller address',
  sellerWebsite: 'Seller website',
  customerName: 'Buyer name',
  customerPhone: 'Buyer phone',
  customerEmail: 'Buyer email',
  customerAddress: 'Buyer address',
  receiptNumber: 'Receipt number',
  paidDate: 'Date of payment',
  items: 'Items',
  'items[]': 'Item',
  'items[].description': 'Description',
  'items[].unitCost': 'Unit price',
  'items[].quantity': 'Quantity',
  discount: 'Discount',
  terms: 'Terms and notes',
} as const satisfies FieldLabels;
