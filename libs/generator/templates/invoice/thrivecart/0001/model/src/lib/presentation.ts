import type { Presentation } from '@generator/shared';
import { formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import { formatMoney } from './currency';
import { formatLongDate } from './format';
import type { InvoiceInput } from './input';

/** An item with its amounts as they are printed. */
interface PrintedItem {
  readonly description: string;
  readonly note: string;
  readonly price: string;
  readonly laterPayment: string;
  /** Empty without a later payment or its amount. */
  readonly laterPrice: string;
}

/** An amount with its label. */
interface TotalLine {
  readonly name: string;
  readonly value: string;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly PrintedItem[];
  /** The subtotal and the tax; none without a tax rate. */
  readonly totals: readonly TotalLine[];
  readonly total: string;
}

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { invoiceNumber, sellerName } = input;
  const heading = `Invoice ${invoiceNumber}`.trim();
  return {
    title: sellerName.trim() === '' ? heading : `${sellerName}: ${heading}`,
    values: {
      ...input,
      ...presentAmounts(input),
      issueDate: presentDate(input),
      logo: input.logo ?? '',
    },
  };
}

/** Formats the date; a missing one is empty. */
export function presentDate({ issueDate }: InvoiceInput): string {
  return formatLongDate(issueDate);
}

/** Calculates and formats the items and the totals. */
export function presentAmounts(input: InvoiceInput): PrintedAmounts {
  const { currency, items, taxRate } = input;
  const { subtotal, tax, total } = calculateAmounts(input);
  const print = (amount: Big): string => formatMoney(amount, currency);
  return {
    items: items.map(({ price, laterPrice, ...texts }) => ({
      ...texts,
      price: print(new Big(price)),
      laterPrice: laterPrice === undefined ? '' : print(new Big(laterPrice)),
    })),
    totals:
      taxRate === undefined
        ? []
        : [
            { name: 'Subtotal', value: print(subtotal) },
            { name: `Sales tax (${formatNumber(new Big(taxRate))}%)`, value: print(tax) },
          ],
    total: print(total),
  };
}
