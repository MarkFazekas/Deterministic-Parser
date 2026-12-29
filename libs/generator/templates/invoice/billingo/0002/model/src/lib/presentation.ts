import {
  countItemDecimals,
  countPrintedDecimals,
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
  invoice: 'INVOICE',
  'advance-invoice': 'ADVANCE INVOICE',
};

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { settings, referenceNumber, comment } = input;
  const heading = `${settings.electronic ? 'ELECTRONIC ' : ''}${titles[settings.kind]}`;
  return {
    title: titleDocument(heading, input),
    values: {
      ...input,
      ...calculateInvoice(input),
      ...presentDates(input),
      heading,
      look: settings.design === 'serif' ? 'serif' : 'sans',
      isTaxNumberLabelled: settings.design === 'newest',
      isPaid: settings.paid,
      logo: input.logo ?? '',
      serviceLogo: input.serviceLogo ?? '',
      sellerNumbers: listSellerNumbers(input),
      comment: listCommentLines('Reference invoice number:', referenceNumber, comment),
    },
  };
}

/** Rounds the amounts of an item as the setting says. The original has a point in a quantity, unlike in an amount. */
export function calculateInvoice(input: InvoiceInput): PrintedAmounts {
  const { currency, settings } = input;
  const decimals = settings.rounding === 'whole' ? countPrintedDecimals(currency) : countItemDecimals(currency);
  return presentAmounts(input, decimals, (quantity) => quantity.toFixed());
}
