import { currencyDecimals, type Presentation } from '@generator/shared';
import { formatDate, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import { countTotalDecimals, formatItemAmount, formatTotal, formatUnitCost } from './currency';
import type { InvoiceInput } from './input';

/** The three amounts of a row, as they are printed. */
interface PrintedSums {
  readonly net: string;
  readonly vat: string;
  readonly gross: string;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly (PrintedSums & {
    readonly description: string;
    readonly quantity: string;
    readonly unit: string;
    readonly unitCost: string;
    /** With the code. */
    readonly vatRate: string;
  })[];
  readonly vatGroups: readonly (PrintedSums & { readonly vatRate: string })[];
  readonly sum: PrintedSums;
  /** With the currency. */
  readonly total: string;
}

/** The dates as they are printed; a missing one is empty. */
export type PrintedDates = Readonly<Record<'issueDate' | 'fulfilmentDate' | 'dueDate', string>>;

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { invoiceNumber, sellerName, sellerAddress, sellerWebsite, comment } = input;
  const title = `Invoice ${invoiceNumber}`.trim();
  return {
    title: isBlank(sellerName) ? title : `${sellerName}: ${title}`,
    values: {
      ...input,
      ...presentAmounts(input),
      ...presentDates(input),
      logo: input.logo ?? '',
      payment: [input.paymentMethod, input.bankName].filter((text) => !isBlank(text)).join(' - '),
      footerLines: [
        sellerName,
        splitLines(sellerAddress).join(' '),
        isBlank(sellerWebsite) ? '' : `${sellerWebsite};`,
        describeBank(input),
      ].filter((line) => !isBlank(line)),
      comment: isBlank(comment) ? [] : splitLines(comment.trimEnd()),
    },
  };
}

function isBlank(text: string): boolean {
  return text.trim() === '';
}

function splitLines(text: string): string[] {
  return text.split(/\r\n|\r|\n/);
}

/** Writes the bank account in one line, with a semicolon behind each part. */
function describeBank({ bankName, bankAccount, iban, swiftCode }: InvoiceInput): string {
  return [
    { label: '', value: bankName },
    { label: '', value: bankAccount },
    { label: 'IBAN: ', value: iban },
    { label: 'SWIFT: ', value: swiftCode },
  ]
    .filter(({ value }) => !isBlank(value))
    .map(({ label, value }) => `${label}${value};`)
    .join(' ');
}

/** Formats the dates as the original does, such as `2027. Mar 09.`. */
export function presentDates({ issueDate, fulfilmentDate, dueDate }: InvoiceInput): PrintedDates {
  return {
    issueDate: writeDate(issueDate),
    fulfilmentDate: writeDate(fulfilmentDate),
    dueDate: writeDate(dueDate),
  };
}

function writeDate(isoDate: string | undefined): string {
  if (isoDate === undefined) {
    return '';
  }
  const [day = '', month = '', year = ''] = formatDate(isoDate, 'DD MMM YYYY').split(' ', 3);
  return `${year}. ${month} ${day}.`;
}

/** Calculates and formats the items and the summary. */
export function presentAmounts({ currency, items }: InvoiceInput): PrintedAmounts {
  const amounts = calculateAmounts(items, {
    items: currencyDecimals[currency],
    totals: countTotalDecimals(currency),
  });
  const printTotals = (sums: Record<keyof PrintedSums, Big>): PrintedSums => ({
    net: formatTotal(sums.net, currency),
    vat: formatTotal(sums.vat, currency),
    gross: formatTotal(sums.gross, currency),
  });
  return {
    items: amounts.items.map(({ item, amounts: row }) => ({
      description: item.description,
      quantity: formatNumber(new Big(item.quantity)),
      unit: item.unit,
      unitCost: formatUnitCost(item.unitCost, currency),
      net: formatItemAmount(row.net, currency),
      vatRate: writeRate(item.vatRate, item.vatCode),
      vat: formatItemAmount(row.vat, currency),
      gross: formatItemAmount(row.gross, currency),
    })),
    vatGroups: amounts.vatGroups.map((group) => ({
      vatRate: writeRate(group.rate, group.code),
      ...printTotals(group.amounts),
    })),
    sum: printTotals(amounts.total),
    total: `${formatTotal(amounts.total.gross, currency)} ${currency}`,
  };
}

function writeRate(rate: string, code: string): string {
  const printed = `${formatNumber(new Big(rate))}%`;
  return isBlank(code) ? printed : `${printed} (${code.trim()})`;
}
