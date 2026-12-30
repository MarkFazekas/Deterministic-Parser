import { currencyDecimals, type Presentation } from '@generator/shared';
import { countDecimals } from '@generator/shared/model';
import Big from 'big.js';

import { type Amounts, calculateAmounts, type CalculatedItem, type CalculatedPhone } from './calculation';
import { countPaidDecimals, findSign, formatAmount, formatGrouped } from './currency';
import type { InvoiceInput } from './input';
import { drawQrCode } from './qr-code';

type Section = InvoiceInput['sections'][number];
type Item = Section['items'][number];

/** Three amounts as they are printed. */
type PrintedSums = Readonly<Record<keyof Amounts, string>>;

/** A row in the table of a phone number: a heading, an item, or the note of a section without items. */
type PrintedRow =
  | { readonly kind: 'group' | 'classification'; readonly text: string }
  | { readonly kind: 'nothing' }
  | ({
      readonly kind: 'item';
      readonly text: string;
      readonly period: string;
      readonly calls: string;
      readonly quantity: string;
      readonly unit: string;
      readonly unitCost: string;
      readonly vatRate: string;
    } & PrintedSums);

/** The table of a phone number with its sums. */
interface PrintedPhone {
  readonly phoneNumber: string;
  readonly rows: readonly PrintedRow[];
  readonly itemSum: PrintedSums;
  readonly total: PrintedSums;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly phones: readonly PrintedPhone[];
  readonly vatGroups: readonly ({ readonly rate: string; readonly classification: string } & PrintedSums)[];
  /** As in the appendix. */
  readonly total: PrintedSums;
  /** Like the total and the amount to pay, but with spaces between the thousands, as on the first page. */
  readonly first: { readonly total: PrintedSums; readonly payable: PrintedSums };
  readonly previousBalance: string;
  readonly payments: readonly { readonly date: string; readonly amount: string }[];
  readonly remainingBalance: string;
  /** The amount to pay as in the appendix. */
  readonly payable: string;
  readonly closingBalance: string;
  readonly zero: string;
  /** The sign of the currency. */
  readonly sign: string;
}

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { invoiceNumber, sellerName, brandName, qrCode, previousInvoiceNumber, previousBalance } = input;
  const title = `Invoice ${invoiceNumber}`.trim();
  return {
    title: isBlank(sellerName) ? title : `${sellerName}: ${title}`,
    values: {
      ...input,
      ...presentAmounts(input),
      logo: input.logo ?? '',
      certificateLogo: input.certificateLogo ?? '',
      brandName: isBlank(brandName) ? 'Customer' : brandName,
      period: joinDays(formatDate(input.periodStart), formatDate(input.periodEnd)),
      issueDate: formatDate(input.issueDate),
      dueDate: formatDate(input.dueDate),
      supplyDate: formatDate(input.supplyDate),
      qrCode: qrCode === '' ? '' : { ...drawQrCode(qrCode), text: qrCode },
      previousInvoiceDate: formatDate(input.previousInvoiceDate),
      hasPrevious:
        !isBlank(previousInvoiceNumber) || input.previousInvoiceDate !== undefined || !new Big(previousBalance).eq(0),
    },
  };
}

/** Prints a day such as `2027.03.09.`, and a missing one as nothing. */
export function formatDate(isoDate = ''): string {
  return isoDate === '' ? '' : `${isoDate.replaceAll('-', '.')}.`;
}

/** Calculates and formats the rows of all tables and the totals. */
export function presentAmounts(input: InvoiceInput): PrintedAmounts {
  const { currency, sections, payments } = input;
  const decimals = currencyDecimals[currency];
  const amounts = calculateAmounts(sections, input, decimals, countPaidDecimals(currency));
  const print = (value: Big): string => formatAmount(value, decimals);
  const printGrouped = (value: Big): string => formatGrouped(value, decimals);
  return {
    phones: amounts.phones.map((phone) => printPhone(phone, decimals)),
    vatGroups: amounts.vatGroups.map(({ rate, classification, amounts: sums }) => ({
      rate: printNumber(rate.toFixed()),
      classification,
      ...printSums(sums, print),
    })),
    total: printSums(amounts.total, print),
    first: { total: printSums(amounts.total, printGrouped), payable: printSums(amounts.payable, printGrouped) },
    previousBalance: print(new Big(input.previousBalance)),
    payments: payments.map(({ date, amount }) => ({
      date: formatDate(date),
      amount: print(new Big(amount).times(-1)),
    })),
    remainingBalance: print(amounts.remainingBalance),
    payable: print(amounts.payable.gross),
    closingBalance: print(amounts.closingBalance),
    zero: print(new Big(0)),
    sign: findSign(currency),
  };
}

function printPhone(phone: CalculatedPhone<Section, Item>, decimals: number): PrintedPhone {
  const print = (value: Big): string => formatAmount(value, decimals);
  return {
    phoneNumber: phone.phoneNumber,
    rows: phone.sections.flatMap(({ section, items }) => [
      ...printHeading('group', section.name),
      ...(items.length === 0 ? [{ kind: 'nothing' } as const] : printItems(items, decimals)),
    ]),
    itemSum: printSums(phone.itemSum, print),
    total: printSums(phone.total, print),
  };
}

/** Prints the items of a section, with a heading where another classification starts. */
function printItems(items: readonly CalculatedItem<Item>[], decimals: number): PrintedRow[] {
  return items.flatMap(({ item, amounts }, index) => {
    const classification = item.classification.trim();
    const isSame = items[index - 1]?.item.classification.trim() === classification;
    return [...(isSame ? [] : printHeading('classification', classification)), printItem(item, amounts, decimals)];
  });
}

/** Prints a heading, or nothing without its text. */
function printHeading(kind: 'group' | 'classification', text: string): PrintedRow[] {
  return isBlank(text) ? [] : [{ kind, text }];
}

function printItem(item: Item, amounts: Amounts, decimals: number): PrintedRow {
  return {
    kind: 'item',
    text: item.description,
    period: joinDays(formatDay(item.periodStart), formatDay(item.periodEnd)),
    calls: item.calls,
    quantity: printNumber(item.quantity),
    unit: item.unit,
    unitCost: formatAmount(new Big(item.unitCost), Math.max(decimals, countDecimals(item.unitCost))),
    vatRate: printNumber(new Big(item.vatRate).toFixed()),
    ...printSums(amounts, (value) => formatAmount(value, decimals)),
  };
}

function printSums({ net, vat, gross }: Amounts, print: (value: Big) => string): PrintedSums {
  return { net: print(net), vat: print(vat), gross: print(gross) };
}

/** Prints a number with all its digits. */
function printNumber(digits: string): string {
  return digits.replace('.', ',');
}

/** Prints a day without its year, such as `03.09.`. */
function formatDay(isoDate = ''): string {
  return formatDate(isoDate).slice('2027.'.length);
}

function joinDays(...days: string[]): string {
  return days.filter((day) => day !== '').join(' - ');
}

function isBlank(text: string): boolean {
  return text.trim() === '';
}
