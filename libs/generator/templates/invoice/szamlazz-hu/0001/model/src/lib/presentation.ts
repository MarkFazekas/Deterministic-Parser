import type { Presentation } from '@generator/shared';
import Big from 'big.js';

import { calculateAmounts, type VatGroup } from './calculation';
import { countPrintedDecimals, formatAmount, formatDecimal, formatTotal } from './currency';
import type { InvoiceInput } from './input';
import type { Settings } from './settings';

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
    readonly vat: string;
    readonly gross: string;
  }[];
  readonly vatGroups: readonly { readonly name: string; readonly vat: string }[];
  readonly net: string;
  readonly vat: string;
  readonly gross: string;
  /** With the currency. */
  readonly total: string;
}

/** The dates as they are printed; a missing one is empty. */
export type PrintedDates = Readonly<Record<'fulfilmentDate' | 'issueDate' | 'dueDate', string>>;

const titles: Readonly<Record<Settings['kind'], string>> = {
  invoice: 'INVOICE',
  proforma: 'PROFORMA',
  'credit-note': 'CREDIT NOTE',
  'advance-invoice': 'ADVANCE INVOICE',
};

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { documentNumber, sellerName, settings } = input;
  const heading = nameDocument(input);
  const title = `${heading} ${documentNumber}`.trim();
  return {
    title: isBlank(sellerName) ? title : `${sellerName}: ${title}`,
    values: {
      ...input,
      ...presentAmounts(input),
      ...presentDates(input),
      heading,
      logo: input.logo ?? '',
      // With `u`, this is a whole character, not half of a surrogate pair.
      initial: (/\S/u.exec(sellerName)?.[0] ?? '').toUpperCase(),
      bankAccountParts: splitAtNumbers(input.bankAccount.trim()),
      hasMailingAddress: !isBlank(input.sellerMailingAddress),
      serviceLogo: input.serviceLogo ?? '',
      isElectronic: settings.electronic,
      validName: settings.kind === 'proforma' ? 'proforma' : 'invoice',
      isEarlier: settings.design === 'earlier',
      bottom: placeBottom(input),
      comment: isBlank(input.comment) ? [] : input.comment.trimEnd().split(/\r\n|\r|\n/),
      isHalfComment: settings.commentWidth === 'half',
    },
  };
}

function isBlank(text: string): boolean {
  return text.trim() === '';
}

/** Finds the numbers with hyphens, which move to the next line as a whole. */
function splitAtNumbers(text: string): { text: string; isNumber: boolean }[] {
  // The capturing group keeps the spaces.
  return text.split(/(\s+)/).map((part) => ({ text: part, isNumber: /\d-\d/.test(part) }));
}

/** The last line of a page is lower where two lines about the seller stand above it. */
function placeBottom({ settings, sellerMailingAddress, sellerPhone }: InvoiceInput): 'earlier' | 'tall' | 'low' {
  if (settings.design === 'earlier') {
    return 'earlier';
  }
  return isBlank(sellerMailingAddress) || isBlank(sellerPhone) ? 'low' : 'tall';
}

function nameDocument({ settings, referenceNumber }: InvoiceInput): string {
  const { kind, electronic } = settings;
  if (!isBlank(referenceNumber)) {
    return kind === 'credit-note'
      ? `${referenceNumber} ${titles[kind]}`
      : `${titles[kind]} BASED ON PROFORMA ${referenceNumber}`;
  }
  return kind === 'invoice' && electronic ? `ELECTRONIC ${titles[kind]}` : titles[kind];
}

/** Formats the dates as the original does, such as `2027.03.09.`. */
export function presentDates({ fulfilmentDate, issueDate, dueDate }: InvoiceInput): PrintedDates {
  return {
    fulfilmentDate: formatDate(fulfilmentDate),
    issueDate: formatDate(issueDate),
    dueDate: formatDate(dueDate),
  };
}

function formatDate(isoDate = ''): string {
  return isoDate === '' ? '' : `${isoDate.replaceAll('-', '.')}.`;
}

/** Calculates and formats the items and the totals. */
export function presentAmounts({ currency, settings, items }: InvoiceInput): PrintedAmounts {
  const amounts = calculateAmounts(items, countPrintedDecimals(currency));
  const print = (amount: Big): string => formatAmount(amount, currency);
  const { net, vat, gross } = amounts.total;
  return {
    items: amounts.items.map(({ item, amounts: row }) => ({
      description: item.description,
      note: item.note,
      quantity: `${formatDecimal(new Big(item.quantity))} ${item.unit}`.trim(),
      unitCost: formatDecimal(new Big(item.unitCost)),
      net: print(row.net),
      vatRate: isBlank(item.vatCode) ? `${formatDecimal(new Big(item.vatRate ?? 0))}%` : item.vatCode,
      vat: print(row.vat),
      gross: print(row.gross),
    })),
    vatGroups: amounts.vatGroups.map((group) => ({ name: nameVatGroup(group), vat: print(group.vat) })),
    net: print(net),
    vat: print(vat),
    gross: print(gross),
    total: formatTotal(gross, currency, settings.currencySign),
  };
}

/** The original has two more spaces before a rate of one digit. */
function nameVatGroup({ rate, name }: VatGroup): string {
  if (rate === undefined) {
    return `${name}:`;
  }
  const printed = formatDecimal(new Big(rate));
  return `VAT ${/^\d(?!\d)/.test(printed) ? '  ' : ''}${printed} %:`;
}
