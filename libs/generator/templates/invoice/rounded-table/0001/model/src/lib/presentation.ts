import type { Presentation } from '@generator/shared';
import { formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts, type RowAmounts } from './calculation';
import { formatMoney } from './currency';
import { formatLongDate } from './format';
import type { InvoiceInput } from './input';
import type { InvoiceKind } from './settings';

/** The amounts of a row as they are printed. */
interface PrintedRow {
  readonly unitCost: string;
  readonly tax: string;
  readonly total: string;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly (PrintedRow & { readonly description: string; readonly quantity: string })[];
  /** Missing without shipping costs. */
  readonly shipping: PrintedRow | undefined;
  readonly net: string;
  readonly taxRate: string;
  readonly tax: string;
  readonly total: string;
}

/** The dates as they are printed; a missing one is empty. */
export type PrintedDates = Readonly<Record<'issueDate' | 'orderDate', string>>;

const headings: Readonly<Record<InvoiceKind, string>> = { invoice: 'Invoice', 'credit-invoice': 'Credit invoice' };

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { invoiceNumber, sellerName, settings } = input;
  const heading = headings[settings.invoiceKind];
  const title = `${heading} ${invoiceNumber}`.trim();
  const { items, shipping, ...totals } = presentAmounts(input);
  const shippingRow = shipping && { ...shipping, description: 'Shipping & packaging', quantity: '1' };
  return {
    title: sellerName.trim() === '' ? title : `${sellerName}: ${title}`,
    values: {
      ...input,
      ...totals,
      ...presentDates(input),
      heading,
      logo: input.logo ?? '',
      isCredit: settings.invoiceKind === 'credit-invoice',
      rows: [...items, ...(shippingRow ? [shippingRow] : [])].map(({ unitCost, tax, total, ...texts }) => ({
        ...texts,
        amounts: [unitCost, tax, total].map((amount) => splitAtSign(amount)),
      })),
    },
  };
}

/** Formats both dates. */
export function presentDates({ issueDate, orderDate }: InvoiceInput): PrintedDates {
  return { issueDate: formatLongDate(issueDate), orderDate: formatLongDate(orderDate) };
}

/** Calculates and formats the rows and the totals. */
export function presentAmounts(input: InvoiceInput): PrintedAmounts {
  const { currency, settings } = input;
  const { items, shipping, net, tax, total } = calculateAmounts(input);
  // A credit invoice gives back what the invoice took.
  const sign = settings.invoiceKind === 'credit-invoice' ? -1 : 1;
  const print = (amount: Big): string => formatMoney(amount.times(sign), currency);
  const printRow = (row: RowAmounts): PrintedRow => ({
    unitCost: print(row.unitCost),
    tax: print(row.tax),
    total: print(row.total),
  });
  return {
    items: items.map(({ item, amounts }) => ({
      description: item.description,
      quantity: new Big(item.quantity).toFixed(),
      ...printRow(amounts),
    })),
    shipping: shipping && printShipping(printRow(shipping), print(new Big(0))),
    net: print(net),
    taxRate: `${formatNumber(new Big(input.taxRate))}%`,
    tax: print(tax),
    total: print(total),
  };
}

/** Only in the row of the shipping costs, the original has a space in a tax of nothing: `€ 0`. */
function printShipping(row: PrintedRow, nothing: string): PrintedRow {
  return row.tax === nothing ? { ...row, tax: nothing.replace(/ ?0$/, ' 0') } : row;
}

/** An amount can break after its minus sign, where the original breaks one that is wider than its column. */
function splitAtSign(amount: string): string[] {
  return amount.split(/(?<=-)/);
}
