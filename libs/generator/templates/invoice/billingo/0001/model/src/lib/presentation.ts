import {
  countItemDecimals,
  formatDecimal,
  listCommentLines,
  listSellerNumbers,
  presentAmounts,
  presentDates,
  type PrintedAmounts,
  titleDocument,
} from '@generator/invoice-billingo-model';
import type { Presentation } from '@generator/shared';

import type { InvoiceInput } from './input';
import type { Settings } from './settings';

const titles: Readonly<Record<Settings['kind'], string>> = {
  invoice: 'Invoice',
  proforma: 'Proforma',
  'corrective-invoice': 'Corrective invoice',
};

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { settings, referenceNumber, comment } = input;
  const heading = nameDocument(settings);
  const referenceLabel = settings.kind === 'corrective-invoice' ? 'Reference invoice number:' : 'Based on proforma';
  return {
    title: titleDocument(heading, input),
    values: {
      ...input,
      ...calculateInvoice(input),
      ...presentDates(input),
      heading,
      // The original prints only its shortest title in large letters.
      isLargeHeading: settings.kind === 'invoice' && !settings.electronic,
      issueLabel: settings.kind === 'proforma' ? 'PROFORMA DATE:' : 'ISSUE DATE:',
      isTaxNumberLabelled: settings.design === 'newest',
      isPaid: settings.paid,
      logo: input.logo ?? '',
      serviceLogo: input.serviceLogo ?? '',
      sellerNumbers: listSellerNumbers(input),
      comment: listCommentLines(referenceLabel, referenceNumber, comment),
    },
  };
}

function nameDocument({ kind, electronic }: Settings): string {
  return electronic ? `Electronic ${titles[kind].toLowerCase()}` : titles[kind];
}

/** Rounds the amounts of an item to the decimals that ISO 4217 gives the currency, two for forints. */
export function calculateInvoice(input: InvoiceInput): PrintedAmounts {
  return presentAmounts(input, countItemDecimals(input.currency), formatDecimal);
}
