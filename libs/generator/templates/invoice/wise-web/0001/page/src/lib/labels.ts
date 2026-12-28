import type { FieldLabels } from '@generator/shared';

/** The name of every field, in the form and in the messages of the shell. */
export const labels = {
  template: 'Template',
  currency: 'Currency',
  settings: 'Settings',
  'settings.rounding': 'Rounding',
  'settings.dateFormat': 'Date format',
  logo: 'Logo',
  invoiceNumber: 'Invoice number',
  purchaseOrder: 'Purchase order',
  issueDate: 'Date of issue',
  dueDate: 'Due date',
  companyDetails: 'From',
  billTo: 'Billed to',
  items: 'Items',
  'items[]': 'Item',
  'items[].description': 'Description',
  'items[].unitCost': 'Unit cost',
  'items[].quantity': 'Quantity',
  discount: 'Discount',
  taxRate: 'Tax rate',
  shipping: 'Shipping',
  terms: 'Terms',
  bankDetails: 'Bank account details',
} as const satisfies FieldLabels;
