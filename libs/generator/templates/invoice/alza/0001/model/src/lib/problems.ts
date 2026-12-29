import type { FieldProblem } from '@generator/shared';
import Big from 'big.js';

import type { InvoiceInput } from './fields';
import type { Settings } from './settings';

/** The fields that only one kind of document has, because no original of the other kind has them. */
const fieldsOfKind = {
  invoice: [
    'receivedDate',
    'bankName',
    'iban',
    'bic',
    'bankAccount',
    'paymentNote',
    'erasureCodes',
    'note',
    'legalNote',
    'offers',
    'offersNote',
    'advertTitle',
    'advertLogo',
    'advertText',
    'advertLink',
  ],
  'credit-note': ['originalInvoiceNumber', 'originalInvoiceDate'],
} as const;

/** Lists the fields that a document of this kind cannot have. */
export function listForeignFields(
  kind: Settings['kind'],
): readonly (typeof fieldsOfKind)[keyof typeof fieldsOfKind][number][] {
  return fieldsOfKind[kind === 'invoice' ? 'credit-note' : 'invoice'];
}

/** Finds the values that do not fit the kind of the document or each other. */
export function findProblems(input: InvoiceInput): FieldProblem[] {
  const isCredit = input.settings.kind === 'credit-note';
  const foreignProblems = listForeignFields(input.settings.kind)
    .filter((field) => isFilled(input[field]))
    .map((field) => ({
      path: [field],
      message: `Must be left out: only ${isCredit ? 'an invoice' : 'a credit note'} can have it`,
    }));
  return [...foreignProblems, ...(isCredit ? findPositiveCredit(input) : findLooseNote(input))];
}

/** A single price can be positive, such as that of a discount that is taken back, but not all of them together. */
function findPositiveCredit({ items }: InvoiceInput): FieldProblem[] {
  let total = new Big(0);
  for (const { unitPrice, quantity } of items) {
    total = total.plus(new Big(unitPrice).times(quantity));
  }
  return total.gt(0)
    ? [
        {
          path: ['items', items.findIndex(({ unitPrice }) => new Big(unitPrice).gt(0)), 'unitPrice'],
          message: 'Must have a minus, because the total of a credit note cannot be positive',
        },
      ]
    : [];
}

function findLooseNote({ offers, offersNote }: InvoiceInput): FieldProblem[] {
  return isFilled(offersNote) && offers.length === 0
    ? [{ path: ['offersNote'], message: 'Must be left out without offers' }]
    : [];
}

function isFilled(value: string | readonly object[] = ''): boolean {
  return typeof value === 'string' ? value.trim() !== '' : value.length > 0;
}
