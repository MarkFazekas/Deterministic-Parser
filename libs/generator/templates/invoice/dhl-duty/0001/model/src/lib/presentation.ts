import { currencyDecimals, type Presentation } from '@generator/shared';
import { drawCode39, formatDate, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { type Amounts, calculateAmounts } from './calculation';
import { formatAmount, formatWithDecimals } from './currency';
import type { InvoiceInput } from './input';

/** The three amounts of a row, as they are printed. */
type PrintedSums = Readonly<Record<keyof Amounts, string>>;

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly (PrintedSums & {
    readonly description: string;
    readonly quantity: string;
    readonly unitCost: string;
    readonly vatRate: string;
  })[];
  /** The last one is that of the public charges. */
  readonly vatGroups: readonly {
    readonly code: string;
    readonly codeName: string;
    readonly rate: string;
    readonly net: string;
    readonly vat: string;
  }[];
  /** The total of the invoice, without the public charges. */
  readonly total: PrintedSums;
  readonly zero: string;
  readonly customsDuty: string;
  readonly importVat: string;
  readonly publicCharges: string;
  readonly payable: string;
  /** The content of the barcode of the amount to pay. */
  readonly payableCode: string;
}

/** The dates as they are printed; a missing one is empty. */
export type PrintedDates = Readonly<Record<'issueDate' | 'supplyDate' | 'dueDate', string>>;

/** The width of the thinnest bar of each barcode in points. */
const barWidths = { waybillNumber: 0.8, payable: 0.667, invoiceNumber: 0.646 };

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { invoiceNumber, waybillNumber, sellerName } = input;
  const title = `Invoice ${invoiceNumber}`.trim();
  const amounts = presentAmounts(input);
  return {
    title: isBlank(sellerName) ? title : `${sellerName}: ${title}`,
    values: {
      ...input,
      ...amounts,
      ...presentDates(input),
      logo: input.logo ?? '',
      barcodes: {
        waybillNumber: presentBarcode(waybillNumber, waybillNumber, barWidths.waybillNumber),
        payable: presentBarcode(amounts.payableCode, amounts.payable, barWidths.payable),
        invoiceNumber: presentBarcode(invoiceNumber, invoiceNumber, barWidths.invoiceNumber),
      },
    },
  };
}

function isBlank(text: string): boolean {
  return text.trim() === '';
}

/** The barcode with its width on the page and its text, or nothing without a code. */
function presentBarcode(code: string, text: string, barWidth: number): object | '' {
  const barcode = drawCode39(code);
  return isBlank(code)
    ? ''
    : {
        ...barcode,
        points: new Big(barcode.width).times(barWidth).toFixed(),
        // The original spaces the characters, and more so those that start and end a barcode.
        text: `*  ${text.split('').join(' ')}  *`,
      };
}

/** Formats the dates as the original does, such as `09/03/2027`. */
export function presentDates({ issueDate, supplyDate, dueDate }: InvoiceInput): PrintedDates {
  return {
    issueDate: formatDate(issueDate, 'DD/MM/YYYY'),
    supplyDate: formatDate(supplyDate, 'DD/MM/YYYY'),
    dueDate: formatDate(dueDate, 'DD/MM/YYYY'),
  };
}

/** Calculates and formats the items, the public charges and the totals. */
export function presentAmounts(input: InvoiceInput): PrintedAmounts {
  const { currency, items, chargesVatCode, chargesVatCodeName } = input;
  const decimals = currencyDecimals[currency];
  const amounts = calculateAmounts(items, input, decimals);
  const print = (amount: Big): string => formatAmount(amount, currency);
  const printSums = ({ net, vat, gross }: Amounts): PrintedSums => ({
    net: print(net),
    vat: print(vat),
    gross: print(gross),
  });
  const zero = print(new Big(0));
  const publicCharges = print(amounts.publicCharges);
  return {
    items: amounts.items.map(({ item, amounts: row }) => ({
      description: item.description,
      quantity: formatNumber(new Big(item.quantity)),
      unitCost: formatWithDecimals(item.unitCost, decimals),
      vatRate: formatWithDecimals(item.vatRate, 2),
      ...printSums(row),
    })),
    vatGroups: [
      ...amounts.vatGroups.map(({ code, codeName, rate, amounts: { net, vat } }) => ({
        code,
        codeName,
        rate: formatWithDecimals(rate, 2),
        net: print(net),
        vat: print(vat),
      })),
      { code: chargesVatCode, codeName: chargesVatCodeName, rate: '0.00', net: publicCharges, vat: zero },
    ],
    total: printSums(amounts.total),
    zero,
    customsDuty: print(amounts.customsDuty),
    importVat: print(amounts.importVat),
    publicCharges,
    payable: print(amounts.payable),
    payableCode: amounts.payable.toFixed(3),
  };
}
