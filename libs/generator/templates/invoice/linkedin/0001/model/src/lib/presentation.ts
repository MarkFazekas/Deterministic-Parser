import { currencyDecimals, type Presentation } from '@generator/shared';
import { countDecimals, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import { formatMoney } from './currency';
import { formatShortDate } from './format';
import type { InvoiceInput } from './input';

/** An item with its numbers as they are printed. */
interface PrintedItem {
  readonly description: string;
  readonly unitCost: string;
  readonly quantity: string;
  readonly amount: string;
}

/** A piece of a note that looks the same from its start to its end. */
interface NotePart {
  readonly text: string;
  readonly isLink: boolean;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly PrintedItem[];
  /** With a minus sign; empty without a discount. */
  readonly discount: string;
  readonly subtotal: string;
  readonly taxRate: string;
  readonly tax: string;
  /** Also the payment, because the original is made after it. */
  readonly total: string;
  readonly balance: string;
}

/** The dates as they are printed; a missing one is empty. */
export interface PrintedDates {
  readonly effectiveDate: string;
  readonly transactionDate: string;
}

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { sellerName, customerDetails, renewalNote, helpNote, logo = '' } = input;
  const { items, ...amounts } = presentAmounts(input);
  return {
    title: sellerName.trim() === '' ? 'Tax Invoice' : `Tax Invoice from ${sellerName}`,
    values: {
      ...input,
      ...amounts,
      ...presentDates(input),
      items: items.map(({ description, ...numbers }) => ({
        ...numbers,
        lines: description.split(/\r?\n/),
      })),
      customerDetails: customerDetails.trim(),
      renewalNote: splitLinks(renewalNote),
      helpNote: splitLinks(helpNote),
      logo,
      // The buyer can only owe a tax that the seller does not charge.
      isReverseCharge: new Big(input.taxRate).eq(0),
    },
  };
}

/** Formats the dates. */
export function presentDates({ effectiveDate, transactionDate }: InvoiceInput): PrintedDates {
  return {
    effectiveDate: formatShortDate(effectiveDate),
    transactionDate: formatShortDate(transactionDate),
  };
}

/** Calculates and formats the items and the totals. */
export function presentAmounts(input: InvoiceInput): PrintedAmounts {
  const { currency } = input;
  const { items, subtotal, tax, total } = calculateAmounts(input);
  const discount = new Big(input.discount);
  const print = (amount: Big): string => formatMoney(amount, currency);
  return {
    items: items.map(({ description, unitCost, quantity, amount }) => ({
      description,
      // It never loses digits, although the currency may have fewer decimals.
      unitCost: formatMoney(new Big(unitCost), currency, Math.max(currencyDecimals[currency], countDecimals(unitCost))),
      quantity: formatNumber(new Big(quantity)),
      amount: print(amount),
    })),
    discount: discount.eq(0) ? '' : print(discount.neg()),
    subtotal: print(subtotal),
    taxRate: `${formatNumber(new Big(input.taxRate))}%`,
    tax: print(tax),
    total: print(total),
    balance: print(new Big(0)),
  };
}

/** Takes the links out of their square brackets. */
function splitLinks(note: string): NotePart[] {
  return (
    note
      .trim()
      .split(/\[([^[\]]+)\]/)
      // Every second part is what the group of the pattern found.
      .map((text, index) => ({ text, isLink: index % 2 === 1 }))
      .filter(({ text }) => text !== '')
  );
}
