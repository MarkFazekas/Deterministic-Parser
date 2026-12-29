import { paymentLabels } from '@generator/invoice-transaction-details-page';
import type { FieldLabels } from '@generator/shared';

const { billingAddress, sellerPhone, ...sharedLabels } = paymentLabels;

/** The name of every field, in the form and in the messages of the shell. */
export const labels = {
  ...sharedLabels,
  settings: 'Settings',
  'settings.addressHeading': 'Heading of the address',
  shippingAddress: 'Shipping address',
  discountName: 'Name of the discount',
  paidTo: 'Payment sent to',
  helpLink: 'Black words about help',
  memo: 'Memo',
} as const satisfies FieldLabels;
