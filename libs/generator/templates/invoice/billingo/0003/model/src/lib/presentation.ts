import {
  countItemDecimals,
  formatTotal,
  listSellerNumbers,
  presentAmounts,
  presentDates,
  type PrintedAmounts,
  titleDocument,
} from '@generator/invoice-billingo-model';
import type { Presentation } from '@generator/shared';

import type { InvoiceInput } from './input';
import type { Settings } from './settings';

/** What the kinds print in different words. */
const wordings: Readonly<Record<Settings['kind'], { readonly heading: string; readonly issueLabel: string }>> = {
  invoice: { heading: 'ELECTRONIC INVOICE', issueLabel: 'ISSUE DATE:' },
  proforma: { heading: 'PROFORMA', issueLabel: 'PROFORMA DATE:' },
};

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { settings } = input;
  const wording = wordings[settings.kind];
  return {
    title: titleDocument(wording.heading, input),
    values: {
      ...input,
      ...calculateInvoice(input),
      ...presentDates(input),
      ...wording,
      isPaid: settings.paid,
      logo: input.logo ?? '',
      serviceLogo: input.serviceLogo ?? '',
      sellerNumbers: listSellerNumbers(input),
      comment: input.comment.trimEnd(),
    },
  };
}

/**
 * Calculates with two decimals in forints and prints none of them, also in a unit price, as in the original. A quantity
 * has a point, unlike an amount.
 */
export function calculateInvoice(input: InvoiceInput): PrintedAmounts {
  return presentAmounts(input, countItemDecimals(input.currency), (quantity) => quantity.toFixed(), formatTotal);
}
