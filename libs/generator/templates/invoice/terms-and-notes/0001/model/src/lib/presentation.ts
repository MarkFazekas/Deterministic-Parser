import { currencyDecimals, type Presentation } from '@generator/shared';
import { countDecimals, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import { formatMoney } from './currency';
import { formatLongDate } from './format';
import type { ReceiptInput } from './input';

/** An item with its numbers as they are printed. */
interface PrintedItem {
  readonly description: string;
  readonly unitCost: string;
  readonly quantity: string;
  readonly amount: string;
}

/** An amount with its label. */
interface TotalLine {
  readonly name: string;
  readonly value: string;
  /** Whether a rule follows. */
  readonly hasRule: boolean;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly PrintedItem[];
  /** The lines above the amount paid. */
  readonly totals: readonly TotalLine[];
  readonly total: string;
}

/** Calculates a receipt and formats everything its body prints. */
export function presentReceipt(input: ReceiptInput): Presentation {
  return {
    title: `Receipt ${input.receiptNumber}`.trim(),
    values: { ...input, ...presentAmounts(input), paidDate: presentDate(input), logo: input.logo ?? '' },
  };
}

/** Formats the date; a missing one is empty. */
export function presentDate({ paidDate }: ReceiptInput): string {
  return formatLongDate(paidDate);
}

/** Calculates and formats the items and the totals. */
export function presentAmounts(input: ReceiptInput): PrintedAmounts {
  const { currency, settings } = input;
  const { items, subtotal, total } = calculateAmounts(input);
  const discount = new Big(input.discount);
  const hasDiscount = !discount.eq(0);
  const paid = formatMoney(total, currency);
  return {
    items: items.map(({ description, unitCost, quantity, amount }) => ({
      description,
      // It never loses digits, although the currency may have fewer decimals.
      unitCost: formatMoney(new Big(unitCost), currency, Math.max(currencyDecimals[currency], countDecimals(unitCost))),
      quantity: formatNumber(new Big(quantity)),
      amount: formatMoney(amount, currency),
    })),
    totals: [
      { name: 'Subtotal', value: formatMoney(subtotal, currency), hasRule: !hasDiscount },
      ...(hasDiscount ? [{ name: 'Discount', value: formatMoney(discount.neg(), currency), hasRule: true }] : []),
      ...(settings.showTotal ? [{ name: `Total (${currency})`, value: paid, hasRule: true }] : []),
    ],
    total: paid,
  };
}
