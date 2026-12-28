import type { Presentation } from '@generator/shared';
import { formatDate } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import { formatMoney } from './currency';
import type { InvoiceInput } from './input';

/** An item as it is printed. */
interface PrintedItem {
  /** The first line of the description. */
  readonly name: string;
  /** Its other lines. */
  readonly details: string;
  readonly quantity: string;
  readonly amount: string;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly PrintedItem[];
  /** Empty without a discount, so that its line disappears. */
  readonly discount: string;
  readonly total: string;
}

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  return {
    title: `Invoice ${input.invoiceNumber}`.trim(),
    values: { ...input, logo: input.logo ?? '', issueDate: presentDate(input), ...presentAmounts(input) },
  };
}

/** Formats the date of the invoice; a missing one is empty. */
export function presentDate({ issueDate }: InvoiceInput): string {
  return formatDate(issueDate, 'MMM D, YYYY');
}

/** Calculates and formats the items, the discount and the total. */
export function presentAmounts(input: InvoiceInput): PrintedAmounts {
  const { currency } = input;
  const { items, total } = calculateAmounts(input);
  const discount = new Big(input.discount);
  return {
    items: items.map(({ description, quantity, amount }) => {
      const [name = '', ...details] = description.split('\n');
      return {
        name,
        details: details.join('\n'),
        quantity: new Big(quantity).toFixed(),
        amount: formatMoney(amount, currency),
      };
    }),
    discount: discount.eq(0) ? '' : `(-)${formatMoney(discount, currency)}`,
    total: formatMoney(total, currency),
  };
}
