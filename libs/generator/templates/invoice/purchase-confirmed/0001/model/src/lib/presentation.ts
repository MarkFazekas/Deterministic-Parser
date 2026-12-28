import type { Presentation } from '@generator/shared';
import { countDecimals, formatDate, formatFixed, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import { formatMoney, formatMoneyWithCode } from './currency';
import type { ReceiptInput } from './input';

/** An amount with its label. */
interface TotalLine {
  readonly name: string;
  readonly value: string;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly price: string;
  /** The lines from the subtotal to the tax. */
  readonly totals: readonly TotalLine[];
  readonly total: string;
  /** The total beside the title, with the code of the currency. */
  readonly amountPaid: string;
}

/** Calculates a receipt and formats everything its body prints. */
export function presentReceipt(input: ReceiptInput): Presentation {
  return {
    title: `Receipt ${input.invoiceNumber}`.trim(),
    values: {
      ...input,
      ...presentAmounts(input),
      purchaseDate: presentDate(input),
      logo: input.logo ?? '',
      productImage: input.productImage ?? '',
    },
  };
}

/** Formats the date; a missing one is empty. */
export function presentDate({ purchaseDate }: ReceiptInput): string {
  return formatDate(purchaseDate, 'MMM D, YYYY');
}

/** Calculates and formats the amounts. */
export function presentAmounts(input: ReceiptInput): PrintedAmounts {
  const { currency, taxRate } = input;
  const { discount, tax, total } = calculateAmounts(input);
  const print = (amount: Big): string => formatMoney(amount, currency);
  const price = print(new Big(input.price));
  return {
    price,
    totals: [
      { name: 'Subtotal', value: price },
      ...(discount.eq(0) ? [] : [{ name: nameCoupon(input), value: print(discount.neg()) }]),
      ...(taxRate === undefined ? [] : [{ name: `Sales tax (${formatRate(taxRate)}%)`, value: print(tax) }]),
    ],
    total: print(total),
    amountPaid: formatMoneyWithCode(total, currency),
  };
}

/** Describes the coupon, such as `Coupon: WELCOME`, and `(20% off once)` on a line of its own. */
function nameCoupon({ currency, couponCode, couponDuration, discount, discountRate }: ReceiptInput): string {
  const size = new Big(discount).eq(0)
    ? `${formatNumber(new Big(discountRate))}%`
    : formatMoneyWithCode(new Big(discount), currency);
  const code = couponCode.trim() === '' ? 'Coupon' : `Coupon: ${couponCode}`;
  const terms = `${size} off ${couponDuration}`.trim();
  return `${code}\n(${terms})`;
}

/** Prints a percentage with at least one decimal, such as `20.0`. */
function formatRate(rate: string): string {
  return formatFixed(new Big(rate), Math.max(1, countDecimals(rate)));
}
