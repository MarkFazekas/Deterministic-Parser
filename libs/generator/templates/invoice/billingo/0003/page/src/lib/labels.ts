import { sharedLabels } from '@generator/invoice-billingo-page';
import type { FieldLabels } from '@generator/shared';

// This version does not print the number of an earlier document.
const { referenceNumber, ...ownLabels } = sharedLabels;

/** The name of every field, in the form and in the messages of the shell. */
export const labels = {
  ...ownLabels,
  settings: 'Settings',
  'settings.kind': 'Kind of document',
  'settings.paid': 'Paid',
} as const satisfies FieldLabels;
