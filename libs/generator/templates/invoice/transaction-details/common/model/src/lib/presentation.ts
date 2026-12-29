import { formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { type CurrencyCode, formatMoney, useComma } from './currency';
import { formatLongDate, formatTime } from './format';

/** An item with everything as it is printed. */
export interface PrintedItem {
  readonly productNumber: string;
  readonly description: string;
  readonly unitCost: string;
  readonly quantity: string;
  readonly amount: string;
}

/** An item of an input document. */
export interface Item {
  readonly productNumber: string;
  readonly description: string;
  readonly unitCost: string;
  readonly quantity: string;
}

/** Formats the items, whose amounts are already calculated. */
export function presentItems(items: readonly Item[], amounts: readonly Big[], currency: CurrencyCode): PrintedItem[] {
  return items.map(({ productNumber, description, unitCost, quantity }, index) => ({
    productNumber: isBlank(productNumber) ? '-' : `Item # ${productNumber}`,
    description,
    unitCost: formatMoney(new Big(unitCost), currency),
    quantity: useComma(formatNumber(new Big(quantity))),
    amount: formatMoney(amounts[index] ?? new Big(0), currency),
  }));
}

/** Prints the day, the time and the time zone of a payment; what is missing is left out. */
export function printTransactionDate({
  transactionDate,
  transactionTime,
  timeZone,
}: {
  readonly transactionDate?: string | undefined;
  readonly transactionTime?: string | undefined;
  readonly timeZone: string;
}): string {
  const day = formatLongDate(transactionDate);
  const time = formatTime(transactionTime);
  return listTexts(day, day === '' || time === '' ? time : `at ${time}`, timeZone).join(' ');
}

/** The label of the transaction's number, which the original calls an invoice ID if the seller gave none. */
export function labelTransactionId(invoiceId: string): string {
  return isBlank(invoiceId) ? 'Invoice ID' : 'Transaction ID';
}

/** The texts without the empty ones. */
export function listTexts(...texts: readonly string[]): string[] {
  return texts.filter((text) => !isBlank(text));
}

/** Whether a text would print nothing. */
export function isBlank(text: string): boolean {
  return text.trim() === '';
}
