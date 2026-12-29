import type { FieldProblem } from '@generator/shared';
import Big from 'big.js';

import { calculateAmounts, type PricedItem, type VatGroup } from './calculation';
import { type CurrencyCode, formatDecimal, formatItemAmount, formatTotal } from './currency';
import { isBlank } from './fields';

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly {
    readonly description: string;
    readonly note: string;
    readonly quantity: string;
    readonly unitCost: string;
    readonly net: string;
    /** The rate or the code. */
    readonly vatRate: string;
    readonly gross: string;
  }[];
  readonly vatGroups: readonly { readonly name: string; readonly vat: string }[];
  readonly net: string;
  readonly total: string;
}

/** The dates as they are printed; a missing one is empty. */
export type PrintedDates = Readonly<Record<'fulfilmentDate' | 'issueDate' | 'dueDate', string>>;

/** What a form shows beside an unfinished invoice. */
export interface InvoiceReview {
  readonly problems: readonly FieldProblem[];
  /** Calculated as if every wrong value had been left out. */
  readonly amounts: PrintedAmounts;
  readonly dates: PrintedDates;
}

/** What an amount depends on. */
interface AmountsInput {
  readonly currency: CurrencyCode;
  readonly items: readonly (PricedItem & {
    readonly description: string;
    readonly note: string;
    readonly unit: string;
  })[];
}

type DatesInput = Readonly<Partial<Record<keyof PrintedDates, string | undefined>>>;

type SellerInput = Readonly<
  Record<
    'bankAccount' | 'bankCode' | 'bankName' | 'iban' | 'sellerCompanyNumber' | 'sellerEuVatNumber' | 'sellerTaxNumber',
    string
  >
>;

/** The labelled lines below the address of the seller, in the order of the original. */
export function listSellerNumbers(input: SellerInput): { label: string; value: string }[] {
  return [
    { label: 'VAT ID:', value: input.sellerTaxNumber },
    { label: 'COMPANY REGISTRATION NUMBER:', value: input.sellerCompanyNumber },
    { label: 'EU VAT ID:', value: input.sellerEuVatNumber },
    { label: 'BANK ACCOUNT NO.:', value: input.bankAccount },
    { label: 'IBAN:', value: input.iban },
    { label: 'BANK:', value: input.bankName },
    { label: 'SWIFT/BIC:', value: input.bankCode },
  ].filter(({ value }) => !isBlank(value));
}

/** The comment, after a line with the number of the earlier document if there is one. */
export function listCommentLines(label: string, referenceNumber: string, comment: string): string[] {
  return [
    ...(isBlank(referenceNumber) ? [] : [`${label} ${referenceNumber}`]),
    ...(isBlank(comment) ? [] : comment.trimEnd().split(/\r\n|\r|\n/)),
  ];
}

/** The title of the PDF, such as `Riverside Paddles: Invoice RP-316`. */
export function titleDocument(
  heading: string,
  { documentNumber, sellerName }: { readonly documentNumber: string; readonly sellerName: string },
): string {
  const title = `${heading} ${documentNumber}`.trim();
  return isBlank(sellerName) ? title : `${sellerName}: ${title}`;
}

/** Formats the dates as the original does, such as `2028. 02. 09.`. */
export function presentDates({ fulfilmentDate, issueDate, dueDate }: DatesInput): PrintedDates {
  return {
    fulfilmentDate: formatDate(fulfilmentDate),
    issueDate: formatDate(issueDate),
    dueDate: formatDate(dueDate),
  };
}

function formatDate(isoDate = ''): string {
  return isoDate === '' ? '' : `${isoDate.replaceAll('-', '. ')}.`;
}

/**
 * Calculates and formats the items, whose amounts are rounded to the given decimals, and the totals. The items print all
 * their decimals unless `formatRowAmount` says otherwise.
 */
export function presentAmounts(
  { currency, items }: AmountsInput,
  itemDecimals: number,
  formatQuantity: (quantity: Big) => string,
  formatRowAmount = formatItemAmount,
): PrintedAmounts {
  const { items: rows, vatGroups, total } = calculateAmounts(items, itemDecimals);
  return {
    items: rows.map(({ item, amounts }) => ({
      description: item.description,
      note: item.note,
      quantity: `${formatQuantity(new Big(item.quantity))} ${item.unit}`.trim(),
      unitCost: formatRowAmount(new Big(item.unitCost), currency),
      net: formatRowAmount(amounts.net, currency),
      vatRate: isBlank(item.vatCode) ? `${formatDecimal(new Big(item.vatRate ?? 0))}%` : item.vatCode,
      gross: formatRowAmount(amounts.gross, currency),
    })),
    vatGroups: vatGroups.map((group) => ({ name: nameVatGroup(group), vat: formatTotal(group.vat, currency) })),
    net: formatTotal(total.net, currency),
    total: formatTotal(total.gross, currency),
  };
}

function nameVatGroup({ rate, code }: VatGroup): string {
  const printed = rate === undefined ? code : `${formatDecimal(new Big(rate))}%`;
  return `${printed} VAT:`;
}
