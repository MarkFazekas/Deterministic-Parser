import type { Presentation } from '@generator/shared';
import { countDecimals, formatDate, formatFixed } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import { formatMoney } from './currency';
import type { ReceiptInput } from './input';

/** An amount with its label. */
interface TotalLine {
  readonly name: string;
  readonly value: string;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly price: string;
  /** The lines between the price and the total. */
  readonly totals: readonly TotalLine[];
  readonly total: string;
}

/** The dates as they are printed; a missing one is empty. */
export interface PrintedDates {
  readonly purchaseDate: string;
  readonly issueDate: string;
}

/** Calculates a receipt and formats everything its body prints. */
export function presentReceipt(input: ReceiptInput): Presentation {
  const { settings, orderNumber, productId } = input;
  const dates = presentDates(input);
  return {
    title: `Receipt ${orderNumber}`.trim(),
    values: {
      ...input,
      ...dates,
      ...presentAmounts(input),
      logo: input.logo ?? '',
      topName: settings.schoolNameOnTop ? input.schoolName : '',
      numberLabel: settings.numberLabel,
      product: [input.productName, isBlank(productId) ? '' : `(ID: ${productId})`].join(' ').trim(),
      hasCustomer: hasText(
        input.customerName,
        input.customerEmail,
        input.billingAddress,
        input.customerTaxId,
        input.deliveryAddress,
      ),
      hasOrder: hasText(orderNumber, dates.purchaseDate, dates.issueDate, input.paymentMethod, input.cardholder),
    },
  };
}

/** Formats the dates. */
export function presentDates({ purchaseDate, issueDate }: ReceiptInput): PrintedDates {
  return {
    purchaseDate: formatDate(purchaseDate, 'DD MMM YYYY'),
    issueDate: formatDate(issueDate, 'DD MMM YYYY'),
  };
}

/** Calculates and formats the amounts. */
export function presentAmounts(input: ReceiptInput): PrintedAmounts {
  const { currency, discountCode, taxRate } = input;
  const { subtotal, tax, total } = calculateAmounts(input);
  const discount = new Big(input.discount);
  const print = (amount: Big): string => formatMoney(amount, currency);
  return {
    price: print(new Big(input.price)),
    totals: [
      ...(discount.eq(0)
        ? []
        : [{ name: isBlank(discountCode) ? 'Discount' : `Discount (${discountCode})`, value: print(discount.neg()) }]),
      { name: 'Subtotal', value: print(subtotal) },
      { name: taxRate === undefined ? 'Tax' : `Tax (${formatRate(taxRate)}%)`, value: print(tax) },
    ],
    total: print(total),
  };
}

/** Prints a percentage with at least one decimal, such as `27.0`. */
function formatRate(rate: string): string {
  return formatFixed(new Big(rate), Math.max(1, countDecimals(rate)));
}

function hasText(...texts: readonly string[]): boolean {
  return texts.some((text) => !isBlank(text));
}

function isBlank(text: string): boolean {
  return text.trim() === '';
}
