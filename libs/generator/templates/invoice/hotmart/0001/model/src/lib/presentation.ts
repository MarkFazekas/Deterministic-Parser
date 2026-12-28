import { currencyDecimals, type Presentation } from '@generator/shared';
import { countDecimals, formatDate, formatFixed, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import { formatMoney } from './currency';
import type { InvoiceInput } from './input';

/** An item with its numbers as they are printed. */
interface PrintedItem {
  readonly description: string;
  readonly unitCost: string;
  readonly quantity: string;
  readonly amount: string;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly PrintedItem[];
  readonly subtotal: string;
  readonly taxRate: string;
  readonly tax: string;
  readonly installmentFee: string;
  readonly total: string;
}

/** The dates as they are printed; a missing one is empty. */
export type PrintedDates = Readonly<Record<'purchaseDate' | 'issueDate', string>>;

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  return {
    title: `Invoice ${input.invoiceNumber}`.trim(),
    values: { ...input, logo: input.logo ?? '', ...presentDates(input), ...presentAmounts(input) },
  };
}

/** Formats both dates. */
export function presentDates({ purchaseDate, issueDate, settings: { dateFormat } }: InvoiceInput): PrintedDates {
  return { purchaseDate: formatDate(purchaseDate, dateFormat), issueDate: formatDate(issueDate, dateFormat) };
}

/** Calculates and formats the items and the totals. */
export function presentAmounts(input: InvoiceInput): PrintedAmounts {
  const { currency, taxRate, installmentFee } = input;
  const { items, subtotal, tax, total } = calculateAmounts(input);
  return {
    items: items.map(({ description, unitCost, quantity, amount }) => ({
      description,
      // It never loses digits, although the currency may have fewer decimals.
      unitCost: formatMoney(new Big(unitCost), currency, keepDecimals(unitCost, currencyDecimals[currency])),
      quantity: formatNumber(new Big(quantity)),
      amount: formatMoney(amount, currency),
    })),
    subtotal: formatMoney(subtotal, currency),
    taxRate: `${formatFixed(new Big(taxRate), keepDecimals(taxRate, 2))}%`,
    tax: formatMoney(tax, currency),
    installmentFee: formatMoney(new Big(installmentFee), currency),
    total: formatMoney(total, currency),
  };
}

/** The number of decimals that prints a value completely, and at least the usual ones. */
function keepDecimals(value: string, usual: number): number {
  return Math.max(usual, countDecimals(value));
}
