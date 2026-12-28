import { currencyDecimals, type Presentation } from '@generator/shared';
import { countDecimals } from '@generator/shared/model';
import Big from 'big.js';

import { addTax, calculateAmounts, type RowAmounts } from './calculation';
import { isFilled } from './checks';
import { currencySign } from './currency';
import type { InvoiceInput } from './fields';
import { formatDay, formatDecimal, formatMoment, formatNoteRate, formatQuantity } from './format';
import { wordings } from './wordings';

/** A row of the table with its numbers as they are printed. */
interface PrintedRow {
  readonly description: string;
  readonly quantity: string;
  readonly unitCost: string;
  readonly grossUnitCost: string;
  readonly amount: string;
}

/** An item as it is printed. */
interface PrintedItem extends PrintedRow {
  /** The grey row; empty without a type and a period. */
  readonly details: string;
  /** The period in the grey row; empty without a date. */
  readonly performanceDate: string;
  /** The row of the discount, if there is one. */
  readonly discounts: readonly PrintedRow[];
  /** How many rows the item has in the table. */
  readonly rowCount: number;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly PrintedItem[];
  readonly taxRate: string;
  readonly net: string;
  readonly tax: string;
  readonly total: string;
  /** Always with the code of the currency, for the payment details. */
  readonly totalWithCode: string;
  /** The tax that was not charged; empty without a reverse charge. */
  readonly waivedTax: string;
}

/** The dates as they are printed; a missing one is empty. */
export interface PrintedDates {
  readonly issueDate: string;
  readonly cancelledInvoiceDate: string;
  readonly paymentDate: string;
  readonly paymentUpdated: string;
}

type Item = InvoiceInput['items'][number];

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { settings, kind, invoiceNumber } = input;
  const text = wordings[settings.language];
  const heading = text[kind];
  return {
    title: `${heading} ${invoiceNumber}`.trim(),
    values: {
      ...input,
      ...settings,
      text,
      heading,
      logo: input.logo ?? '',
      resellerLogo: input.resellerLogo ?? '',
      isReseller: isFilled(input.resellerOf) || input.resellerLogo !== undefined,
      sellerVatIds: input.sellerVatIds.split('\n').filter((line) => isFilled(line)),
      hasReverseCharge: isFilled(input.reverseChargeCountry),
      reverseChargeNote: isFilled(input.reverseChargeNote) ? input.reverseChargeNote : text.reverseChargeNote,
      reverseChargeRate: formatNoteRate(input.reverseChargeRate ?? '0'),
      hasPayment: hasPayment(input),
      cardNumber: input.cardLastDigits === undefined ? '' : `(**** **** **** ${input.cardLastDigits})`,
      ...presentDates(input),
      ...presentAmounts(input),
    },
  };
}

/** Formats the dates outside the items. */
export function presentDates(input: InvoiceInput): PrintedDates {
  const { language, dateFormat } = input.settings;
  return {
    issueDate: formatDay(input.issueDate, 'D. MMMM YYYY', language),
    cancelledInvoiceDate: formatDay(input.cancelledInvoiceDate, 'D. MMMM YYYY', language),
    paymentDate: formatDay(input.paymentDate, dateFormat, language),
    paymentUpdated: formatMoment(input.paymentUpdatedDate, input.paymentUpdatedTime ?? '', language),
  };
}

/** Calculates and formats the items and the totals. */
export function presentAmounts(input: InvoiceInput): PrintedAmounts {
  const { items, net, tax, total } = calculateAmounts(input);
  const decimals = currencyDecimals[input.currency];
  const print = (amount: Big): string => printAmount(input, amount, decimals);
  return {
    items: items.map(({ item, price, discount }) => presentItem(input, item, price, discount)),
    taxRate: `${formatDecimal(new Big(input.taxRate), Math.max(countDecimals(input.taxRate), 2))} %`,
    net: print(net),
    tax: print(tax),
    total: print(total),
    totalWithCode: printAmount(input, total, decimals, input.currency),
    waivedTax: isFilled(input.reverseChargeCountry)
      ? print(new Big(input.reverseChargeAmount ?? net.times(input.reverseChargeRate ?? '0').times('0.01')))
      : '',
  };
}

function presentItem(input: InvoiceInput, item: Item, price: RowAmounts, discount: RowAmounts): PrintedItem {
  const { unitCost, description, productType } = item;
  const { language, dateFormat } = input.settings;
  const decimals = currencyDecimals[input.currency];
  const performanceDate = formatDay(item.performanceDate, dateFormat, language);
  const period = performanceDate === '' ? '' : `${wordings[language].performancePeriod} ${performanceDate}`;
  const details = [productType, period].filter((part) => isFilled(part)).join(', ');
  const discounts = discount.net.eq(0) ? [] : [presentDiscount(input, item, discount)];
  return {
    description,
    quantity: formatQuantity(item.quantity),
    // It never loses digits, although the currency may have fewer decimals.
    unitCost: printAmount(input, new Big(unitCost), Math.max(decimals, countDecimals(unitCost))),
    grossUnitCost: printAmount(input, addTax(new Big(unitCost), input.taxRate), decimals),
    amount: printAmount(input, price.gross, decimals),
    details,
    performanceDate,
    discounts,
    rowCount: 1 + (details === '' ? 0 : 1) + discounts.length,
  };
}

function presentDiscount(input: InvoiceInput, { discountCode }: Item, { net, gross }: RowAmounts): PrintedRow {
  const { discount } = wordings[input.settings.language];
  const decimals = currencyDecimals[input.currency];
  const printedGross = printAmount(input, gross.neg(), decimals);
  return {
    description: isFilled(discountCode) ? `${discount} (${discountCode})` : discount,
    quantity: '1',
    unitCost: printAmount(input, net.neg(), decimals),
    grossUnitCost: printedGross,
    amount: printedGross,
  };
}

/** Prints an amount of an invoice, which a cancellation takes back, such as `-1.249,50 €`. */
function printAmount(
  { kind, currency }: InvoiceInput,
  amount: Big,
  decimals: number,
  sign = currencySign(currency),
): string {
  const rounded = amount.round(decimals, Big.roundHalfUp);
  // Big.js knows a negative zero, which nobody should read.
  const signed = kind === 'cancellation' && !rounded.eq(0) ? rounded.neg() : rounded;
  return `${formatDecimal(signed, decimals)} ${sign}`;
}

function hasPayment(input: InvoiceInput): boolean {
  return [
    input.paymentDate,
    input.paymentTransactionId,
    input.paymentMethod,
    input.cardLastDigits,
    input.paymentRecipient,
    input.paymentIban,
    input.paymentBic,
    input.paymentUpdatedDate,
    input.paymentUpdatedTime,
  ].some((value = '') => isFilled(value));
}
