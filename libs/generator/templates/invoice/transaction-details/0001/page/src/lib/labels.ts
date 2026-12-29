import { paymentLabels } from '@generator/invoice-transaction-details-page';
import type { FieldLabels } from '@generator/shared';

/** The name of every field, in the form and in the messages of the shell. */
export const labels = {
  ...paymentLabels,
  settings: 'Settings',
  'settings.design': 'Design',
  'settings.pageName': 'Text above the title',
  'settings.purchaseTotal': 'Second purchase total',
  'settings.showZeroRows': 'Print tax, shipping, handling and insurance of 0',
  billingAgreementId: 'Billing agreement ID',
  reason: 'Reason',
  note: 'Note to the seller',
  activities: 'Transaction activity',
  'activities[]': 'Step',
  'activities[].date': 'Date of the step',
  'activities[].type': 'Type of the step',
  'activities[].details': 'Details of the step',
  'activities[].grossAmount': 'Amount of the step',
  'activities[].feeAmount': 'Fee of the step',
  amount: 'Amount without items',
  paidFor: 'Paid for',
  agreementNote: 'Link to the agreement',
  cardResponses: 'Answers of the card',
  memo: 'Memo',
} as const satisfies FieldLabels;
