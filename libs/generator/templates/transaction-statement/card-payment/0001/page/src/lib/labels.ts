import type { FieldLabels } from '@generator/shared';

/** The name of every field, in the form and in the messages of the shell. */
export const labels = {
  template: 'Template',
  currency: 'Currency',
  bankName: 'Bank name',
  logo: 'Logo',
  generatedDate: 'Statement date',
  accountHolder: 'Account holder',
  address: 'Address',
  county: 'County, state or region',
  iban: 'IBAN',
  bic: 'BIC',
  accountNumber: 'Account number',
  valueDate: 'Value date',
  merchant: 'Merchant',
  amount: 'Amount',
  paidTo: 'Paid to',
  cardNumber: 'Card number',
  authorizationCode: 'Authorization code',
  qrImage: 'QR image',
  contacts: 'Contacts',
  'contacts[]': 'Contact',
  'contacts[].title': 'Title',
  'contacts[].detail': 'Detail',
  legalText: 'Legal text',
  copyrightHolder: 'Copyright holder',
} as const satisfies FieldLabels;
