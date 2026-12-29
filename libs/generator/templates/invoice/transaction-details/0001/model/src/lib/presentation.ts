import type { Presentation } from '@generator/shared';
import { formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import { formatMoney, formatPlainMoney, useComma } from './currency';
import { formatLongDate, formatShortDate, formatTime } from './format';
import type { TransactionInput } from './input';

/** An item with its numbers as they are printed. */
interface PrintedItem {
  readonly unitCost: string;
  readonly quantity: string;
  readonly amount: string;
}

/** A step of the payment with its amounts as they are printed. */
interface PrintedActivity {
  readonly grossAmount: string;
  readonly feeAmount: string;
  readonly netAmount: string;
}

/** An amount with its label. */
interface AmountRow {
  readonly name: string;
  readonly value: string;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly PrintedItem[];
  readonly activities: readonly PrintedActivity[];
  /** The sum below the items. */
  readonly purchaseTotal: string;
  readonly rows: readonly AmountRow[];
  readonly gross: string;
  readonly net: string;
}

/** The dates as they are printed; a missing one is empty. */
export interface PrintedDates {
  /** The day, the time and the time zone. */
  readonly transactionDate: string;
  /** The date of each step. */
  readonly activities: readonly string[];
}

/** A label at the top with its value. */
interface Detail {
  readonly label: string;
  readonly value: string;
  readonly kind: 'amount' | 'status' | 'text';
}

/** The gross amount is in the last of the four columns, after at most this many other fields. */
const fieldsBeforeAmount = 3;

/** Calculates a payment and formats everything its body prints. */
export function presentTransaction(input: TransactionInput): Presentation {
  const amounts = presentAmounts(input);
  const dates = presentDates(input);
  return {
    title: `Transaction ${input.transactionId}`.trim(),
    values: {
      ...input,
      ...amounts,
      pageName: input.settings.pageName,
      details: listDetails(input, dates.transactionDate, amounts.gross),
      addressLines: listTexts(input.billingAddress, input.addressStatus),
      activities: input.activities.map(({ type, details }, index) => ({
        date: dates.activities[index],
        type,
        details,
        ...amounts.activities[index],
      })),
      items: input.items.map(({ productNumber, description }, index) => ({
        productNumber: isBlank(productNumber) ? '-' : `Item # ${productNumber}`,
        description,
        ...amounts.items[index],
      })),
      contactLines: listTexts(input.sellerName, input.sellerWebsite, input.sellerEmail, input.sellerPhone),
    },
  };
}

/** Formats the dates. */
export function presentDates({
  transactionDate,
  transactionTime,
  timeZone,
  activities,
}: TransactionInput): PrintedDates {
  const day = formatLongDate(transactionDate);
  const time = formatTime(transactionTime);
  return {
    transactionDate: listTexts(day, day === '' || time === '' ? time : `at ${time}`, timeZone).join(' '),
    activities: activities.map(({ date }) => formatShortDate(date)),
  };
}

/** Calculates and formats the amounts. Money that was paid has a minus. */
export function presentAmounts(input: TransactionInput): PrintedAmounts {
  const { currency } = input;
  const { items, purchaseTotal, gross, net } = calculateAmounts(input);
  const print = (amount: Big): string => formatMoney(amount, currency);
  const printPaid = (amount: Big | string): string => print(new Big(amount).neg());
  return {
    items: input.items.map(({ unitCost, quantity }, index) => ({
      unitCost: print(new Big(unitCost)),
      quantity: useComma(formatNumber(new Big(quantity))),
      amount: print(items[index] ?? new Big(0)),
    })),
    activities: input.activities.map(({ grossAmount, feeAmount }) => ({
      grossAmount: printPaid(grossAmount),
      feeAmount: printPaid(feeAmount),
      netAmount: printPaid(new Big(grossAmount).plus(feeAmount)),
    })),
    purchaseTotal: print(purchaseTotal),
    rows: [
      ...listPurchaseTotal(input, purchaseTotal),
      ...listExtras(input).map(([name, amount]) => ({ name, value: printPaid(amount) })),
      ...(new Big(input.discount).eq(0) ? [] : [{ name: 'Discount', value: print(new Big(input.discount)) }]),
      { name: isBlank(input.paidFor) ? 'Gross Amount' : input.paidFor, value: printPaid(gross) },
      { name: `${input.providerName} Transaction Fee`.trim(), value: printPaid(input.fee) },
      { name: 'Net Amount', value: printPaid(net) },
    ],
    gross: printPaid(gross),
    net: printPaid(net),
  };
}

/** The sum of the items as a row of the amounts, unless a setting leaves it out. */
function listPurchaseTotal({ currency, settings, items }: TransactionInput, sum: Big): AmountRow[] {
  if (items.length === 0 || settings.purchaseTotal === 'hidden') {
    return [];
  }
  const value = settings.purchaseTotal === 'plain' ? formatPlainMoney(sum, currency) : formatMoney(sum.neg(), currency);
  return [{ name: 'Purchase Total', value }];
}

/** What was paid on top of the items. */
function listExtras({
  settings,
  items,
  salesTax,
  shipping,
  handling,
  insurance,
}: TransactionInput): [string, string][] {
  const extras: [string, string][] = [
    ['Sales Tax', salesTax],
    ['Shipping Amount', shipping],
    ['Handling Amount', handling],
    ['Insurance Amount', insurance],
  ];
  const isZeroShown = settings.showZeroRows && items.length > 0;
  return extras.filter(([, amount]) => isZeroShown || !new Big(amount).eq(0));
}

/** The fields at the top in their order, without the empty ones. */
function listDetails(input: TransactionInput, date: string, gross: string): Detail[] {
  const fields: Detail[] = [
    { label: 'Date', value: date, kind: 'text' },
    { label: 'Transaction type', value: input.transactionType, kind: 'text' },
    {
      label: isBlank(input.invoiceId) ? 'Invoice ID' : 'Transaction ID',
      value: input.transactionId,
      kind: 'text',
    },
    { label: 'Transaction status', value: input.transactionStatus, kind: 'status' },
    { label: 'Invoice ID', value: input.invoiceId, kind: 'text' },
    { label: 'Billing Agreement ID', value: input.billingAgreementId, kind: 'text' },
    { label: 'Reason', value: input.reason, kind: 'text' },
    { label: `Note to ${input.sellerName}`.trim(), value: input.note, kind: 'text' },
  ];
  return fields
    .filter(({ value }) => !isBlank(value))
    .toSpliced(fieldsBeforeAmount, 0, { label: 'Gross amount', value: gross, kind: 'amount' });
}

function listTexts(...texts: readonly string[]): string[] {
  return texts.filter((text) => !isBlank(text));
}

function isBlank(text: string): boolean {
  return text.trim() === '';
}
