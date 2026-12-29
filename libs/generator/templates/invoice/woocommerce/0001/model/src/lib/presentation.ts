import type { Presentation } from '@generator/shared';
import Big from 'big.js';

import { calculateTotal } from './calculation';
import { formatMoney } from './currency';
import { formatLongDate } from './format';
import type { InvoiceInput } from './input';

/** An item as it is printed. */
interface PrintedItem {
  readonly description: string;
  readonly quantity: string;
  readonly price: string;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly PrintedItem[];
  /** Printed twice, as the subtotal and as the total. */
  readonly total: string;
}

/** The dates as they are printed; a missing one is empty. */
export interface PrintedDates {
  readonly issueDate: string;
  readonly orderDate: string;
}

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { invoiceNumber, sellerName } = input;
  const heading = `Invoice ${invoiceNumber}`.trim();
  return {
    title: sellerName.trim() === '' ? heading : `${sellerName}: ${heading}`,
    values: { ...input, ...presentAmounts(input), ...presentDates(input), logo: input.logo ?? '' },
  };
}

/** Formats the dates. */
export function presentDates({ issueDate, orderDate }: InvoiceInput): PrintedDates {
  return { issueDate: formatLongDate(issueDate), orderDate: formatLongDate(orderDate) };
}

/** Calculates and formats the items and the total. */
export function presentAmounts({ currency, items }: InvoiceInput): PrintedAmounts {
  return {
    items: items.map(({ description, quantity, price }) => ({
      description,
      quantity: new Big(quantity).toFixed(),
      price: formatMoney(new Big(price), currency),
    })),
    total: formatMoney(calculateTotal(items), currency),
  };
}
