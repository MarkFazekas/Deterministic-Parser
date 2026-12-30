import type { Presentation } from '@generator/shared';
import { countDecimals } from '@generator/shared/model';
import Big from 'big.js';

import { type Amounts, calculateAmounts, type CalculatedItem, sumValues } from './calculation';
import { countAmountDecimals, formatAmount, formatDigits } from './currency';
import type { InvoiceInput } from './input';

type Item = InvoiceInput['items'][number];
type Office = InvoiceInput['offices'][number];

/** Three amounts as they are printed. */
type PrintedSums = Readonly<Record<keyof Amounts, string>>;

/** An item as it is printed. */
interface PrintedItem extends PrintedSums {
  readonly articleNumber: string;
  readonly description: string;
  readonly unit: string;
  readonly quantity: string;
  readonly unitPrice: string;
  /** Such as `HUF/1.000 PC`, and empty for the price of one unit. */
  readonly priceBase: string;
  readonly vatRate: string;
}

/** A post office as it is printed. */
interface PrintedOffice {
  readonly name: string;
  readonly periodStart: string;
  readonly periodEnd: string;
  readonly net: string;
  readonly gross: string;
  readonly reducedGross: string;
  readonly days: readonly { readonly date: string; readonly amount: string }[];
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly PrintedItem[];
  readonly vatGroups: readonly ({ readonly rate: string } & PrintedSums)[];
  readonly total: PrintedSums;
  readonly offices: readonly PrintedOffice[];
  /** The sum of all days of all post offices. */
  readonly officeTotal: string;
  readonly zero: string;
}

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { invoiceNumber, sellerName, offices, paymentNote, referenceNote } = input;
  const buyer = [input.buyerName, input.buyerAddress].filter((text) => !isBlank(text)).join('\n');
  const title = `Invoice ${invoiceNumber}`.trim();
  return {
    title: isBlank(sellerName) ? title : `${sellerName}: ${title}`,
    values: {
      ...input,
      ...presentAmounts(input),
      mailingAddress: isBlank(input.mailingAddress) ? buyer : input.mailingAddress,
      siteAddress: isBlank(input.siteAddress) ? buyer : input.siteAddress,
      buyer,
      issueDate: formatDate(input.issueDate),
      supplyDate: formatDate(input.supplyDate),
      dueDate: formatDate(input.dueDate),
      reference: splitAtNumber(referenceNote, invoiceNumber),
      hasDetails: offices.length > 0 || !isBlank(paymentNote) || !isBlank(referenceNote),
    },
  };
}

/** Prints a day such as `2027.03.09`, and a missing one as nothing. */
export function formatDate(isoDate = ''): string {
  return isoDate.replaceAll('-', '.');
}

/** Calculates and formats the rows of all tables and the totals. */
export function presentAmounts(input: InvoiceInput): PrintedAmounts {
  const { currency, items, offices } = input;
  const decimals = countAmountDecimals(currency);
  const amounts = calculateAmounts(items, decimals);
  const print = (value: Big | string): string => formatAmount(new Big(value), decimals);
  return {
    items: amounts.items.map((item) => printItem(item, currency, decimals)),
    vatGroups: amounts.vatGroups.map(({ rate, amounts: sums }) => ({
      rate: printRate(rate.toFixed()),
      ...printSums(sums, decimals),
    })),
    total: printSums(amounts.total, decimals),
    offices: offices.map((office) => printOffice(office, print)),
    officeTotal: print(sumValues(offices.flatMap(({ days }) => days.map(({ amount }) => amount)))),
    zero: print('0'),
  };
}

function printItem({ item, amounts }: CalculatedItem<Item>, currency: string, decimals: number): PrintedItem {
  const { articleNumber, description, unit, quantity, unitPrice, pricePer, vatRate } = item;
  return {
    articleNumber,
    description,
    unit,
    quantity: formatDigits(quantity),
    unitPrice: formatAmount(new Big(unitPrice), Math.max(decimals, countDecimals(unitPrice))),
    priceBase: pricePer === '1' ? '' : `${currency}/${formatDigits(pricePer)} ${unit}`.trim(),
    vatRate: printRate(vatRate),
    ...printSums(amounts, decimals),
  };
}

function printOffice(office: Office, print: (value: Big | string) => string): PrintedOffice {
  const { name, periodStart, periodEnd, days, grossAmount, reducedGrossAmount = grossAmount } = office;
  return {
    name,
    periodStart: formatDate(periodStart),
    periodEnd: formatDate(periodEnd),
    net: print(sumValues(days.map(({ amount }) => amount))),
    gross: print(grossAmount),
    reducedGross: print(reducedGrossAmount),
    days: days.map(({ date, amount }) => ({ date: formatDate(date), amount: print(amount) })),
  };
}

function printSums({ net, vat, gross }: Amounts, decimals: number): PrintedSums {
  return {
    net: formatAmount(net, decimals),
    vat: formatAmount(vat, decimals),
    gross: formatAmount(gross, decimals),
  };
}

function printRate(rate: string): string {
  return `${formatDigits(rate)}%`;
}

/** Splits a note at the first place where it names the invoice, so that the number can be printed in bold. */
function splitAtNumber(note: string, invoiceNumber: string): object {
  const number = invoiceNumber.trim();
  const start = number === '' ? -1 : note.indexOf(number);
  return start === -1
    ? { before: note, number: '', after: '' }
    : { before: note.slice(0, start), number, after: note.slice(start + number.length) };
}

function isBlank(text: string): boolean {
  return text.trim() === '';
}
