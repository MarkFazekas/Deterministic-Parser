import type { Presentation } from '@generator/shared';
import { writeWholeInWords } from '@generator/shared/model';

import { type Amounts, calculateAmounts, type VatGroup } from './calculation';
import { countPrintedDecimals, formatAmount, formatPlain, formatUnitCost, formatWithSign } from './currency';
import type { InvoiceInput } from './input';
import type { Settings } from './settings';

/** The three amounts of a row, as they are printed. */
type PrintedSums = Readonly<Record<keyof Amounts, string>>;

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly (PrintedSums & {
    readonly description: string;
    readonly note: string;
    readonly quantity: string;
    readonly unit: string;
    readonly unitCost: string;
    /** The rate or the code. */
    readonly vatRate: string;
  })[];
  /** With the currency, like the total. */
  readonly vatGroups: readonly (PrintedSums & { readonly vatRate: string; readonly codeName: string })[];
  readonly total: PrintedSums;
  readonly totalInWords: string;
}

/** The dates as they are printed; a missing one is empty. */
export type PrintedDates = Readonly<Record<'issueDate' | 'fulfilmentDate' | 'dueDate', string>>;

/** The two lines of the title. */
const titles: Readonly<Record<Settings['kind'], readonly [string, string]>> = {
  invoice: ['ELECTRONIC', 'INVOICE'],
  proforma: ['PROFORMA', 'INVOICE'],
};

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { documentNumber, sellerName, settings } = input;
  const isInvoice = settings.kind === 'invoice';
  const title = `${isInvoice ? 'Invoice' : 'Proforma'} ${documentNumber}`.trim();
  const amounts = presentAmounts(input);
  return {
    title: isBlank(sellerName) ? title : `${sellerName}: ${title}`,
    values: {
      ...input,
      ...amounts,
      ...presentDates(input),
      logo: input.logo ?? '',
      heading: titles[settings.kind],
      isInvoice,
      notes: writeNotes(input, amounts.vatGroups),
    },
  };
}

function isBlank(text: string): boolean {
  return text.trim() === '';
}

/** Lists the lines below the total. An empty one separates two parts. */
function writeNotes(
  { settings, documentNumber, proformaNumber, note }: InvoiceInput,
  vatGroups: PrintedAmounts['vatGroups'],
): string[] {
  const isInvoice = settings.kind === 'invoice';
  const reference = isInvoice
    ? { number: proformaNumber, text: `Issued on the basis of proforma ${proformaNumber}.` }
    : { number: documentNumber, text: `Proforma: ${documentNumber}` };
  const facts = [
    ...vatGroups.filter(({ codeName }) => codeName !== '').map(({ vatRate, codeName }) => `${vatRate}: ${codeName}`),
    ...(isBlank(reference.number) ? [] : [reference.text]),
  ];
  const comment = isBlank(note) ? [] : note.split(/\r\n|\r|\n/);
  // The original has no empty line between the number of a proforma and the text.
  const parts = isInvoice ? [facts, comment, settings.paid ? ['PAID!'] : []] : [[...facts, ...comment]];
  return parts.filter((lines) => lines.length > 0).flatMap((lines, index) => (index === 0 ? lines : ['', ...lines]));
}

/** Formats the dates as the original does, such as `2027.03.09.`. */
export function presentDates({ issueDate, fulfilmentDate, dueDate }: InvoiceInput): PrintedDates {
  return {
    issueDate: writeDate(issueDate),
    fulfilmentDate: writeDate(fulfilmentDate),
    dueDate: writeDate(dueDate),
  };
}

function writeDate(isoDate: string | undefined): string {
  return isoDate === undefined ? '' : `${isoDate.replaceAll('-', '.')}.`;
}

/** Calculates and formats the items and the totals. */
export function presentAmounts({ currency, items }: InvoiceInput): PrintedAmounts {
  const decimals = countPrintedDecimals(currency);
  const amounts = calculateAmounts(items, decimals);
  const printTotals = ({ net, vat, gross }: Amounts): PrintedSums => ({
    net: formatWithSign(net, currency),
    vat: formatWithSign(vat, currency),
    gross: formatWithSign(gross, currency),
  });
  const { gross } = amounts.total;
  // The original has no words for decimals, because it never shows any.
  const fraction = decimals === 0 ? '' : ` ${gross.toFixed(decimals).slice(-decimals)}/1${'0'.repeat(decimals)}`;
  return {
    items: amounts.items.map(({ item, amounts: row }) => ({
      description: item.description,
      note: item.note,
      quantity: formatPlain(item.quantity),
      unit: item.unit,
      unitCost: formatUnitCost(item.unitCost),
      net: formatAmount(row.net, currency),
      vatRate: writeRate({ rate: item.vatRate ?? '0', code: item.vatCode.trim() }),
      vat: formatAmount(row.vat, currency),
      gross: formatAmount(row.gross, currency),
    })),
    vatGroups: amounts.vatGroups.map((group) => ({
      vatRate: writeRate(group),
      codeName: group.codeName,
      ...printTotals(group.amounts),
    })),
    total: printTotals(amounts.total),
    totalInWords: `${writeWholeInWords(gross)}${fraction}`,
  };
}

/** Writes `20 %`, or `0% - KTX` with a code. The original has a space before the sign only without a code. */
function writeRate({ rate, code }: Pick<VatGroup, 'rate' | 'code'>): string {
  return code === '' ? `${formatPlain(rate)} %` : `0% - ${code}`;
}
