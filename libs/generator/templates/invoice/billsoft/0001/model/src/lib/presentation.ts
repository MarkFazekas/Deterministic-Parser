import type { Presentation } from '@generator/shared';
import { formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { type Amounts, calculateAmounts } from './calculation';
import { countPrintedDecimals, formatAmount, formatDecimal, formatWithSign } from './currency';
import type { InvoiceInput } from './input';
import type { Settings } from './settings';
import { writeInWords } from './words';

/** The three amounts of a row, as they are printed; the gross one has the currency. */
type PrintedSums = Readonly<Record<keyof Amounts, string>>;

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly (PrintedSums & {
    /** With the classification. */
    readonly description: string;
    readonly note: string;
    /** With the unit. */
    readonly quantity: string;
    readonly discountRate: string;
    readonly unitCost: string;
    /** The rate or the code. */
    readonly vatRate: string;
  })[];
  readonly vatGroups: readonly (PrintedSums & { readonly name: string })[];
  readonly total: PrintedSums;
  readonly totalInWords: string;
}

const titles: Readonly<Record<Settings['kind'], string>> = { invoice: 'Invoice', proforma: 'Proforma' };

/** The pages of the original and of its copy, which `styles.css` numbers each from 1. */
const copies: Readonly<Record<Settings['kind'], readonly { page: string; note: string }[]>> = {
  invoice: [
    { page: 'original', note: '' },
    { page: 'duplicate', note: 'Certified copy, identical to the original in every way' },
  ],
  proforma: [{ page: 'single', note: '' }],
};

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { documentNumber, sellerName, settings } = input;
  const heading = titles[settings.kind];
  const title = `${heading} ${documentNumber}`.trim();
  return {
    title: isBlank(sellerName) ? title : `${sellerName}: ${title}`,
    values: {
      ...input,
      ...presentAmounts(input),
      issueDate: input.issueDate ?? '',
      fulfilmentDate: input.fulfilmentDate ?? '',
      dueDate: input.dueDate ?? '',
      heading,
      copies: copies[settings.kind],
    },
  };
}

function isBlank(text: string): boolean {
  return text.trim() === '';
}

/** Calculates and formats the items and the totals. */
export function presentAmounts({ currency, items }: InvoiceInput): PrintedAmounts {
  const decimals = countPrintedDecimals(currency);
  const amounts = calculateAmounts(items, decimals);
  const print = ({ net, vat, gross }: Amounts): PrintedSums => ({
    net: formatAmount(net, currency),
    vat: formatAmount(vat, currency),
    gross: formatWithSign(gross, currency),
  });
  return {
    items: amounts.items.map(({ item, amounts: row }) => ({
      description: isBlank(item.classification)
        ? item.description
        : `${item.description} (Goods / service: ${item.classification})`.trim(),
      note: item.note,
      quantity: `${formatDecimal(item.quantity)} ${item.unit}`.trim(),
      discountRate: writeRate(item.discountRate),
      unitCost: formatDecimal(item.unitCost),
      vatRate: isBlank(item.vatCode) ? writeRate(item.vatRate ?? '0') : item.vatCode,
      ...print(row),
    })),
    vatGroups: amounts.vatGroups.map(({ rate, code, codeName, amounts: group }) => ({
      name: rate === '' ? nameCode(code, codeName) : writeRate(rate),
      ...print(group),
    })),
    total: print(amounts.total),
    totalInWords: writeInWords(amounts.total.gross, decimals),
  };
}

function writeRate(rate: string): string {
  return `${formatNumber(new Big(rate))} %`;
}

function nameCode(code: string, codeName: string): string {
  return codeName === '' ? code : `${code} (${codeName})`;
}
