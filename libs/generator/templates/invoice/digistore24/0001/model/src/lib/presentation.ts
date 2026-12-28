import { currencyDecimals, type Presentation } from '@generator/shared';
import { countDecimals, formatDate, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import { formatMoney } from './currency';
import type { InvoiceInput } from './input';
import type { InvoiceKind } from './settings';

/** An item with its numbers as they are printed. */
interface PrintedItem {
  readonly productNumber: string;
  readonly description: string;
  readonly unitCost: string;
  readonly quantity: string;
  readonly amount: string;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly PrintedItem[];
  /** Empty without a discount and its code, so that the row disappears. */
  readonly discount: string;
  /** Empty for a discount that is given as an amount. */
  readonly discountRate: string;
  readonly net: string;
  readonly taxRate: string;
  readonly tax: string;
  readonly total: string;
}

/** The dates as they are printed; a missing one is empty. */
export type PrintedDates = Readonly<Record<'issueDate' | 'serviceDate', string>>;

/** The labels that depend on the kind of the invoice. */
export type KindLabels = Readonly<Record<'heading' | 'number' | 'net' | 'total', string>>;

/** The original's labels for each kind. */
export const labels: Readonly<Record<InvoiceKind, KindLabels>> = {
  invoice: { heading: 'Tax Invoice', number: 'Invoice no', net: 'Net sum', total: 'Total sum' },
  'credit-note': {
    heading: 'Credit note due to cancellation',
    number: 'Credit note no.',
    net: 'Credit note amount (net)',
    total: 'Payout amount',
  },
};

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { invoiceNumber, sellerName, sellerEmail, settings } = input;
  const sellerAddress = splitLines(input.sellerAddress);
  const seller = [...splitLines(sellerName), ...sellerAddress];
  const kindLabels = labels[settings.invoiceKind];
  return {
    title: `${kindLabels.heading} ${invoiceNumber}`.trim(),
    values: {
      ...input,
      logo: input.logo ?? '',
      labels: kindLabels,
      isCreditNote: settings.invoiceKind === 'credit-note',
      sellerAddress: sellerAddress.join('\n'),
      sender: seller.join(' • '),
      imprint: [...seller, ...splitLines(sellerEmail)].join(' | '),
      sellerTaxIds: splitLines(input.sellerTaxIds).join(' | '),
      ...presentDates(input),
      ...presentAmounts(input),
    },
  };
}

/** Formats both dates. */
export function presentDates({ issueDate, serviceDate, settings: { dateFormat } }: InvoiceInput): PrintedDates {
  return { issueDate: formatDate(issueDate, dateFormat), serviceDate: formatDate(serviceDate, dateFormat) };
}

/** Calculates and formats the items and the totals. */
export function presentAmounts(input: InvoiceInput): PrintedAmounts {
  const { currency, settings } = input;
  const { items, discount, net, tax, total } = calculateAmounts(input);
  // A credit note gives back what the invoice took.
  const sign = settings.invoiceKind === 'credit-note' ? -1 : 1;
  const print = (amount: Big, decimals?: number): string => formatMoney(amount.times(sign), currency, decimals);
  return {
    items: items.map(({ productNumber, description, unitCost, quantity, amount }) => ({
      productNumber,
      description,
      // It never loses digits, although the currency may have fewer decimals.
      unitCost: print(new Big(unitCost), Math.max(currencyDecimals[currency], countDecimals(unitCost))),
      quantity: formatNumber(new Big(quantity)),
      amount: print(amount),
    })),
    discount: discount.eq(0) && input.discountCode.trim() === '' ? '' : print(discount.times(-1)),
    discountRate: printDiscountRate(input),
    net: print(net),
    taxRate: `${formatNumber(new Big(input.taxRate))}%`,
    tax: print(tax),
    total: print(total),
  };
}

/** Prints the share that was taken off; empty without one. */
function printDiscountRate(input: InvoiceInput): string {
  const rate = new Big(input.discountRate);
  return rate.eq(0) ? '' : `-${formatNumber(rate)}%`;
}

/** The lines of a text without the empty ones, which would leave a separator alone. */
function splitLines(text: string): string[] {
  return text
    .split('\n')
    .map((line) => line.trim())
    .filter((line) => line !== '');
}
