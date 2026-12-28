import { currencyDecimals, type Presentation } from '@generator/shared';
import { countDecimals, formatDate, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import { formatMoney } from './currency';
import { formatLongDate, formatShortDate } from './format';
import type { InvoiceInput } from './input';

/** An item with its numbers as they are printed. */
interface PrintedItem {
  /** The product number, the price and the description in one text. */
  readonly text: string;
  readonly unitCost: string;
  readonly quantity: string;
  readonly amount: string;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly PrintedItem[];
  readonly purchases: string;
  /** The amount of each payment. */
  readonly payments: readonly string[];
  readonly paid: string;
  readonly outstanding: string;
}

/** The dates as they are printed; a missing one is empty. */
export interface PrintedDates {
  readonly issueDate: string;
  readonly dueDate: string;
  /** The due date as it is repeated below "Payments Due". */
  readonly dueDateInTable: string;
  /** The date of each payment. */
  readonly payments: readonly string[];
}

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const amounts = presentAmounts(input);
  const dates = presentDates(input);
  return {
    title: `Invoice ${input.invoiceNumber}`.trim(),
    values: {
      ...input,
      logo: input.logo ?? '',
      ...dates,
      ...amounts,
      payments: input.payments.map(({ method }, index) => ({
        date: dates.payments[index],
        method,
        amount: amounts.payments[index],
      })),
    },
  };
}

/** Formats the dates, each in the way that the original has at its place. */
export function presentDates({ issueDate, dueDate, payments }: InvoiceInput): PrintedDates {
  return {
    issueDate: formatLongDate(issueDate),
    dueDate: formatDate(dueDate, 'MM/DD/YYYY'),
    dueDateInTable: formatShortDate(dueDate),
    payments: payments.map(({ date }) => formatShortDate(date)),
  };
}

/** Calculates and formats the items, the payments and the totals. */
export function presentAmounts(input: InvoiceInput): PrintedAmounts {
  const { currency } = input;
  const { items, purchases, paid, outstanding } = calculateAmounts(input);
  const print = (amount: Big): string => formatMoney(amount, currency);
  return {
    items: items.map(({ productNumber, description, unitCost, quantity, amount }) => {
      // It never loses digits, although the currency may have fewer decimals.
      const decimals = Math.max(currencyDecimals[currency], countDecimals(unitCost));
      const price = formatMoney(new Big(unitCost), currency, decimals);
      return {
        text: joinDescription(productNumber, price, description),
        unitCost: price,
        quantity: formatNumber(new Big(quantity)),
        amount: print(amount),
      };
    }),
    purchases: print(purchases),
    payments: input.payments.map(({ amount }) => print(new Big(amount))),
    paid: print(paid),
    outstanding: print(outstanding),
  };
}

/** Joins the parts as the original does. The price only follows a product number. */
function joinDescription(productNumber: string, price: string, description: string): string {
  const parts = productNumber.trim() === '' ? [description] : [productNumber, price, description];
  return parts.filter((part) => part.trim() !== '').join(' - ');
}
