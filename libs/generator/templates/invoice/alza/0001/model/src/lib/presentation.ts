import { currencyDecimals, type Presentation } from '@generator/shared';
import { drawCode39 } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import { findRoundingStep, formatAmount, formatDecimal, formatPlainAmount } from './currency';
import type { InvoiceInput } from './fields';

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly {
    readonly code: string;
    readonly description: string;
    readonly quantity: string;
    readonly unitNet: string;
    readonly net: string;
    readonly vat: string;
    readonly vatRate: string;
    readonly gross: string;
    readonly warranty: string;
  }[];
  readonly vatGroups: readonly { readonly rate: string; readonly net: string; readonly vat: string }[];
  readonly total: string;
  readonly rounding: string;
  readonly payable: string;
}

/** The dates as they are printed; a missing one is empty. */
export type PrintedDates = Readonly<
  Record<'issueDate' | 'transactionDate' | 'dueDate' | 'receivedDate' | 'originalInvoiceDate', string>
>;

/** The width of the thinnest bar, in points. */
const barWidth = 0.75;

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { documentNumber, sellerName, settings } = input;
  const isCredit = settings.kind === 'credit-note';
  const kindName = isCredit ? 'Credit note' : 'Invoice';
  const heading = isBlank(documentNumber) ? kindName : `${kindName} - ${documentNumber}`;
  return {
    title: isBlank(sellerName) ? heading : `${sellerName}: ${heading}`,
    values: {
      ...input,
      ...presentAmounts(input),
      ...presentDates(input),
      ...presentPictures(input),
      isCredit,
      kindName,
      heading,
      barcode: presentBarcode(documentNumber),
      sellerDetails: describeSeller(input),
      hasBankAccount: hasText([input.bankName, input.iban, input.bic, input.bankAccount]),
      productIdentifiers: splitLines(input.productIdentifiers),
      offers: presentOffers(input),
      hasAdvert: input.advertLogo !== undefined || hasText([input.advertTitle, input.advertText, input.advertLink]),
      terms: splitLines(input.terms),
    },
  };
}

function presentPictures({ logo = '', advertLogo = '', stamp = '' }: InvoiceInput): object {
  return { logo, advertLogo, stamp };
}

/** The barcode with its width on the page, or nothing without a number. */
function presentBarcode(documentNumber: string): object | '' {
  const barcode = drawCode39(documentNumber);
  return isBlank(documentNumber) ? '' : { ...barcode, points: barcode.width * barWidth };
}

function presentOffers({ offers, currency }: InvoiceInput): object[] {
  return offers.map(({ price, availableUntil, ...texts }) => ({
    ...texts,
    price: price === undefined ? '' : formatPlainAmount(new Big(price), currency),
    availableUntil: formatDate(availableUntil),
  }));
}

function hasText(texts: readonly string[]): boolean {
  return texts.some((text) => !isBlank(text));
}

function isBlank(text: string): boolean {
  return text.trim() === '';
}

function splitLines(text: string): string[] {
  return isBlank(text) ? [] : text.trimEnd().split(/\r\n|\r|\n/);
}

/** Joins what the original prints about the seller in one paragraph. */
function describeSeller(input: InvoiceInput): string {
  return [
    { label: '', text: input.sellerAddress },
    { label: 'Reg. no.: ', text: input.sellerRegistrationNumber },
    { label: 'Tax no.: ', text: input.sellerTaxNumber },
    { label: 'Community VAT no.: ', text: input.sellerVatNumber },
    { label: 'Web: ', text: input.sellerWebsite },
    { label: 'Contact: ', text: input.sellerContact },
    { label: 'Phone: ', text: input.sellerPhone },
  ]
    .filter(({ text }) => !isBlank(text))
    .map(({ label, text }) => `${label}${text}`)
    .join(', ');
}

/** Formats the dates as the original does: `2027.03.09`, but `09.03.2027` for the original invoice. */
export function presentDates(input: InvoiceInput): PrintedDates {
  return {
    issueDate: formatDate(input.issueDate),
    transactionDate: formatDate(input.transactionDate),
    dueDate: formatDate(input.dueDate),
    receivedDate: formatDate(input.receivedDate),
    originalInvoiceDate: (input.originalInvoiceDate ?? '').split('-').toReversed().join('.'),
  };
}

function formatDate(isoDate = ''): string {
  return isoDate.replaceAll('-', '.');
}

/** Calculates and formats the items and the totals. */
export function presentAmounts({ currency, settings, items }: InvoiceInput): PrintedAmounts {
  const amounts = calculateAmounts(items, currencyDecimals[currency], findRoundingStep(currency));
  const print = (amount: Big): string => formatAmount(amount, currency);
  // The original prints the VAT summary of a credit note without the minus of its rows.
  const sign = settings.kind === 'credit-note' ? -1 : 1;
  return {
    items: amounts.items.map(({ item, amounts: row }) => ({
      code: item.code,
      description: item.description,
      quantity: formatDecimal(new Big(item.quantity)),
      unitNet: print(row.unitNet),
      net: print(row.net),
      vat: print(row.vat),
      vatRate: formatDecimal(new Big(item.vatRate)),
      gross: print(row.gross),
      warranty: item.warranty,
    })),
    vatGroups: amounts.vatGroups.map(({ rate, net, vat }) => ({
      rate: `${formatDecimal(rate)} %`,
      net: print(net.times(sign)),
      vat: print(vat.times(sign)),
    })),
    total: print(amounts.total),
    rounding: print(amounts.rounding),
    payable: print(amounts.payable),
  };
}
