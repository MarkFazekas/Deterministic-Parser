import { currencyDecimals, type Presentation } from '@generator/shared';
import { formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { type Amounts, calculateAmounts } from './calculation';
import { formatAmount, formatDecimal, formatWithSign } from './currency';
import { formatDate } from './format';
import type { InvoiceInput } from './input';

/** The three amounts of a row, as they are printed. */
type PrintedSums = Readonly<Record<keyof Amounts, string>>;

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly (PrintedSums & {
    readonly description: string;
    readonly identifier: string;
    readonly quantity: string;
    readonly unit: string;
    readonly unitCost: string;
    readonly vatRate: string;
  })[];
  readonly vatGroups: readonly (PrintedSums & { readonly vatRate: string })[];
  readonly total: PrintedSums;
  /** The gross total with the currency. */
  readonly payable: string;
}

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { documentNumber, sellerName, customerName, customerNumber } = input;
  const title = `Invoice ${documentNumber}`.trim();
  return {
    title: isBlank(sellerName) ? title : `${sellerName}: ${title}`,
    values: {
      ...input,
      ...presentAmounts(input),
      // The original has two spaces there.
      customer: (isBlank(customerNumber) ? customerName : `${customerName}  (${customerNumber})`).trim(),
      issueDate: formatDate(input.issueDate),
      fulfilmentDate: formatDate(input.fulfilmentDate),
      accountingDate: formatDate(input.accountingDate),
      dueDate: formatDate(input.dueDate),
    },
  };
}

function isBlank(text: string): boolean {
  return text.trim() === '';
}

/** Calculates and formats the items and the totals. */
export function presentAmounts({ currency, items }: InvoiceInput): PrintedAmounts {
  const amounts = calculateAmounts(items, currencyDecimals[currency]);
  const print = ({ net, vat, gross }: Amounts): PrintedSums => ({
    net: formatAmount(net, currency),
    vat: formatAmount(vat, currency),
    gross: formatAmount(gross, currency),
  });
  return {
    items: amounts.items.map(({ item, amounts: row }) => ({
      description: item.description,
      identifier: item.identifier,
      quantity: formatDecimal(item.quantity),
      unit: item.unit,
      unitCost: formatDecimal(item.unitCost),
      vatRate: writeRate(item.vatRate),
      ...print(row),
    })),
    vatGroups: amounts.vatGroups.map(({ rate, amounts: group }) => ({ vatRate: writeRate(rate), ...print(group) })),
    total: print(amounts.total),
    payable: formatWithSign(amounts.total.gross, currency),
  };
}

function writeRate(rate: string): string {
  return `${formatNumber(new Big(rate))}%`;
}
