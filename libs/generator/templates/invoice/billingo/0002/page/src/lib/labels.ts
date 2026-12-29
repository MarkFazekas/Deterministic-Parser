import { sharedLabels } from '@generator/invoice-billingo-page';
import type { FieldLabels } from '@generator/shared';

/** The name of every field, in the form and in the messages of the shell. */
export const labels = {
  ...sharedLabels,
  settings: 'Settings',
  'settings.kind': 'Kind of document',
  'settings.electronic': 'Electronic document',
  'settings.paid': 'Paid',
  'settings.rounding': 'Rounding of the items',
  'settings.design': 'Design',
} as const satisfies FieldLabels;
