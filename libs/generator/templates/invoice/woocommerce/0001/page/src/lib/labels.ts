import type { FieldLabels } from '@generator/shared';

/** The name of every field, in the form and in the messages of the shell. */
export const labels = {
  template: 'Template',
  currency: 'Currency',
  logo: 'Logo',
  sellerName: 'Seller name',
  sellerAddress: 'Seller address',
  customerName: 'Buyer name',
  customerAddress: 'Buyer address',
  customerTaxNumber: 'Buyer tax number',
  customerCountry: 'Buyer country',
  customerEmail: 'Buyer email',
  invoiceNumber: 'Invoice number',
  issueDate: 'Invoice date',
  orderNumber: 'Order number',
  orderDate: 'Order date',
  paymentMethod: 'Payment method',
  items: 'Items',
  'items[]': 'Item',
  'items[].description': 'Product',
  'items[].quantity': 'Quantity',
  'items[].price': 'Price',
  footerHeading: 'Footer heading',
  footerText: 'Footer text',
} as const satisfies FieldLabels;
