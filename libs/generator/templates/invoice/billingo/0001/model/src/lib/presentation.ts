import type { Presentation } from '@generator/shared';
import Big from 'big.js';

import { calculateAmounts, type VatGroup } from './calculation';
import { countItemDecimals, formatDecimal, formatItemAmount, formatTotal } from './currency';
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
    readonly gross: string;
  }[];
  readonly vatGroups: readonly { readonly name: string; readonly vat: string }[];
  readonly net: string;
  readonly total: string;
}

/** The dates as they are printed; a missing one is empty. */
export type PrintedDates = Readonly<Record<'fulfilmentDate' | 'issueDate' | 'dueDate', string>>;

const titles: Readonly<Record<Settings['kind'], string>> = {
  invoice: 'Invoice',
  proforma: 'Proforma',
  'corrective-invoice': 'Corrective invoice',
};

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { documentNumber, sellerName, settings } = input;
  const heading = nameDocument(settings);
  const title = `${heading} ${documentNumber}`.trim();
  return {
    title: isBlank(sellerName) ? title : `${sellerName}: ${title}`,
    values: {
      ...input,
      ...presentAmounts(input),
      ...presentDates(input),
      heading,
      // The original prints only its shortest title in large letters.
      isLargeHeading: settings.kind === 'invoice' && !settings.electronic,
      issueLabel: settings.kind === 'proforma' ? 'PROFORMA DATE:' : 'ISSUE DATE:',
      isTaxNumberLabelled: settings.design === 'newest',
      isPaid: settings.paid,
      logo: input.logo ?? '',
      serviceLogo: input.serviceLogo ?? '',
      sellerNumbers: listSellerNumbers(input),
      comment: listCommentLines(input),
    },
  };
}

function isBlank(text: string): boolean {
  return text.trim() === '';
}

function nameDocument({ kind, electronic }: Settings): string {
  return electronic ? `Electronic ${titles[kind].toLowerCase()}` : titles[kind];
}

/** The labelled lines below the address of the seller, in the order of the original. */
function listSellerNumbers(input: InvoiceInput): { label: string; value: string }[] {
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

function listCommentLines({ settings, referenceNumber, comment }: InvoiceInput): string[] {
  const label = settings.kind === 'corrective-invoice' ? 'Reference invoice number:' : 'Based on proforma';
  return [
    ...(isBlank(referenceNumber) ? [] : [`${label} ${referenceNumber}`]),
    ...(isBlank(comment) ? [] : comment.trimEnd().split(/\r\n|\r|\n/)),
  ];
}

/** Formats the dates as the original does, such as `2028. 02. 09.`. */
export function presentDates({ fulfilmentDate, issueDate, dueDate }: InvoiceInput): PrintedDates {
  return {
    fulfilmentDate: formatDate(fulfilmentDate),
    issueDate: formatDate(issueDate),
    dueDate: formatDate(dueDate),
  };
}

function formatDate(isoDate = ''): string {
  return isoDate === '' ? '' : `${isoDate.replaceAll('-', '. ')}.`;
}

/** Calculates and formats the items and the totals. */
export function presentAmounts({ currency, items }: InvoiceInput): PrintedAmounts {
  const { items: rows, vatGroups, total } = calculateAmounts(items, countItemDecimals(currency));
  return {
    items: rows.map(({ item, amounts }) => ({
      description: item.description,
      note: item.note,
      quantity: `${formatDecimal(new Big(item.quantity))} ${item.unit}`.trim(),
      unitCost: formatItemAmount(new Big(item.unitCost), currency),
      net: formatItemAmount(amounts.net, currency),
      vatRate: isBlank(item.vatCode) ? `${formatDecimal(new Big(item.vatRate ?? 0))}%` : item.vatCode,
      gross: formatItemAmount(amounts.gross, currency),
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
