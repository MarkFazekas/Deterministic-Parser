import Big from 'big.js';

import { calculateAmounts, type CalculationInput } from './calculation';
import { formatMoney } from './currency';
import { type Item, presentItems, type PrintedItem } from './presentation';

/** An amount with its label. */
export interface AmountRow {
  readonly name: string;
  readonly value: string;
  /** Whether it stands below the parts of the payment, as the discount, the fee and the sums do. */
  readonly isSum: boolean;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly PrintedItem[];
  /** The sum below the items. */
  readonly purchaseTotal: string;
  readonly rows: readonly AmountRow[];
  readonly gross: string;
}

/** What the amounts and their labels are made of. */
export interface AmountsInput extends CalculationInput {
  readonly items: readonly Item[];
  readonly providerName: string;
}

/** Calculates and formats the amounts, each row also when it is 0. Money that was paid has a minus. */
export function presentAmounts(input: AmountsInput): PrintedAmounts {
  const { items, purchaseTotal, gross, net } = calculateAmounts(input);
  const print = (amount: Big | string): string => formatMoney(new Big(amount), input.currency);
  const printPaid = (amount: Big | string): string => print(new Big(amount).neg());
  return {
    items: presentItems(input.items, items, input.currency),
    purchaseTotal: print(purchaseTotal),
    rows: [
      { name: 'Purchase Total', value: printPaid(purchaseTotal), isSum: false },
      { name: 'Sales Tax', value: printPaid(input.salesTax), isSum: false },
      { name: 'Shipping Amount', value: printPaid(input.shipping), isSum: false },
      { name: 'Handling Amount', value: printPaid(input.handling), isSum: false },
      { name: 'Insurance Amount', value: printPaid(input.insurance), isSum: false },
      ...(new Big(input.discount).eq(0) ? [] : [{ name: 'Discount', value: print(input.discount), isSum: true }]),
      { name: 'Gross Amount', value: printPaid(gross), isSum: true },
      { name: `${input.providerName} Transaction Fee`.trim(), value: printPaid(input.fee), isSum: true },
      { name: 'Net Amount', value: printPaid(net), isSum: true },
    ],
    gross: printPaid(gross),
  };
}
