import { currencyDecimals, type Presentation } from '@generator/shared';
import Big from 'big.js';

import { drawBarcode } from './barcode';
import {
  type Amounts,
  calculateAmounts,
  type CalculatedItem,
  type CalculatedSection,
  type OpenSum,
} from './calculation';
import { countTotalDecimals, findSign, formatDecimal, formatRounded } from './currency';
import type { InvoiceInput } from './input';
import { writeInWords } from './words';

type Section = InvoiceInput['sections'][number];
type Item = Section['items'][number];

/** Three amounts as they are printed. */
type PrintedSums = Readonly<Record<keyof Amounts, string>>;

/** A row of the table: a heading, an item or a subtotal. */
type PrintedRow =
  | { readonly kind: 'contract' | 'phone' | 'group'; readonly text: string }
  | ({ readonly kind: 'phone-total' | 'contract-total'; readonly text: string } & PrintedSums)
  | ({
      readonly kind: 'item';
      readonly text: string;
      readonly isGrouped: boolean;
      readonly vatRate: string;
      readonly quantity: string;
      readonly unitCost: string;
    } & PrintedSums);

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  /** One list for each section. */
  readonly sections: readonly (readonly PrintedRow[])[];
  /** Empty if the total needs no rounding. */
  readonly rounding: string;
  readonly total: PrintedSums;
  readonly vatGroups: readonly { readonly rate: string; readonly net: string; readonly vat: string }[];
  readonly totalInWords: string;
  readonly payable: string;
  /** The sign of the currency. */
  readonly sign: string;
}

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { invoiceNumber, sellerName, sellerPhone, sellerEmail, sellerWebsite, settings } = input;
  const title = `Invoice ${invoiceNumber}`.trim();
  return {
    title: isBlank(sellerName) ? title : `${sellerName}: ${title}`,
    values: {
      ...input,
      ...presentAmounts(input),
      logo: input.logo ?? '',
      supplyDate: formatDate(input.supplyDate),
      issueDate: formatDate(input.issueDate),
      dueDate: formatDate(input.dueDate),
      barcode: input.barcode === '' ? '' : presentBarcode(input.barcode),
      hasContact: [sellerPhone, sellerEmail, sellerWebsite].some((text) => !isBlank(text)),
      resoldServices: settings.resoldServices,
    },
  };
}

/** In the originals, 150 of the thinnest bars are 170.06pt wide. */
function presentBarcode(digits: string): object {
  const barcode = drawBarcode(digits);
  return { ...barcode, points: new Big(barcode.width).times('1.1337').toFixed() };
}

/** Prints a day such as `2027.03.09`, and a missing one as nothing. */
export function formatDate(isoDate = ''): string {
  return isoDate.replaceAll('-', '.');
}

/** Calculates and formats the rows of the table and the totals. */
export function presentAmounts({ currency, sections }: InvoiceInput): PrintedAmounts {
  const decimals = countTotalDecimals(currency);
  const amounts = calculateAmounts(sections, currencyDecimals[currency], decimals);
  const { net, vat, gross } = amounts.total;
  const print = (value: Big): string => formatRounded(value, decimals);
  return {
    sections: amounts.sections.map((section) => printSection(section)),
    rounding: amounts.rounding.eq(0) ? '' : formatDecimal(amounts.rounding),
    total: { net: print(net), vat: print(vat), gross: print(gross) },
    vatGroups: amounts.vatGroups.map(({ rate, amounts: group }) => ({
      rate: formatDecimal(rate),
      net: print(group.net),
      vat: print(group.vat),
    })),
    totalInWords: writeInWords(gross, decimals),
    payable: print(amounts.payable),
    sign: findSign(currency),
  };
}

function printSection({ section, items, phoneTotal, contractTotal }: CalculatedSection<Section, Item>): PrintedRow[] {
  const { contractNumber, contractName, phoneNumber, name } = section;
  return [
    ...printHeading('contract', contractNumber, `Contract ${contractNumber} ${contractName}`.trim()),
    ...printHeading('phone', phoneNumber, `Phone number: ${phoneNumber}`),
    ...printHeading('group', name, name),
    ...items.map((item) => printItem(item, !isBlank(name))),
    ...printSubtotal('phone-total', '', phoneTotal),
    ...printSubtotal('contract-total', 'Contract ', contractTotal),
  ];
}

/** Prints a heading, or nothing without the value that it is for. */
function printHeading(kind: 'contract' | 'phone' | 'group', value: string, text: string): PrintedRow[] {
  return isBlank(value) ? [] : [{ kind, text }];
}

function printSubtotal(
  kind: 'phone-total' | 'contract-total',
  label: string,
  subtotal: OpenSum | undefined,
): PrintedRow[] {
  return subtotal === undefined
    ? []
    : [{ kind, text: `${label}${subtotal.number} total`, ...printSums(subtotal.amounts) }];
}

function printItem({ item, quantity, amounts }: CalculatedItem<Item>, isGrouped: boolean): PrintedRow {
  const count = isBlank(item.duration) ? formatDecimal(quantity) : item.duration.trim();
  return {
    kind: 'item',
    text: item.description,
    isGrouped,
    vatRate: formatDecimal(new Big(item.vatRate)),
    quantity: `${count} ${item.unit}`.trim(),
    unitCost: formatDecimal(new Big(item.unitCost)),
    ...printSums(amounts),
  };
}

function printSums({ net, vat, gross }: Amounts): PrintedSums {
  return { net: formatDecimal(net), vat: formatDecimal(vat), gross: formatDecimal(gross) };
}

function isBlank(text: string): boolean {
  return text.trim() === '';
}
