import { currencyDecimals, type Presentation } from '@generator/shared';

import { calculateAmounts } from './calculation';
import { formatAmount, formatDecimal, formatMoney, formatRate } from './currency';
import type { InvoiceInput } from './input';

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly {
    readonly description: string;
    /** Everything below the row, in one text. */
    readonly details: string;
    readonly quantity: string;
    readonly unit: string;
    readonly unitCost: string;
    /** The rate or the code. */
    readonly vatRate: string;
    readonly vat: string;
    readonly net: string;
    readonly gross: string;
  }[];
  /** Each with the rate or the code, and what a code means. The amounts from here on have the currency. */
  readonly vatGroups: readonly { readonly rate: string; readonly name: string; readonly vat: string }[];
  readonly net: string;
  readonly vat: string;
  readonly gross: string;
}

/** The dates as they are printed; a missing one is empty. */
export type PrintedDates = Readonly<Record<'fulfilmentDate' | 'issueDate' | 'dueDate' | 'period', string>>;

/** A number of the seller with its label. */
interface Fact {
  readonly label: string;
  readonly value: string;
}

/** A row with one or two numbers of the seller. The first one can be blank. */
interface FactRow {
  readonly cells: readonly Fact[];
  /** Whether the only cell takes the width of both columns. */
  readonly isWide: boolean;
}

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
      serviceLogo: input.serviceLogo ?? '',
      sellerRows: arrangeSellerNumbers(input),
      isEarlier: settings.design === 'earlier',
    },
  };
}

function isBlank(text: string): boolean {
  return text.trim() === '';
}

function nameDocument({ kind, electronic }: InvoiceInput['settings']): string {
  if (kind === 'credit-note') {
    return 'CANCELLATION INVOICE';
  }
  return electronic ? 'e-INVOICE' : 'INVOICE';
}

/** Puts the numbers that the seller has into rows. Those of the newest design end where a second column begins. */
function arrangeSellerNumbers(input: InvoiceInput): FactRow[] {
  const tax = { label: 'Local tax number:', value: input.sellerTaxNumber };
  const registration = { label: 'Registration number:', value: input.sellerRegistrationNumber };
  const communityVat = { label: 'Community VAT no.:', value: input.sellerCommunityVatNumber };
  const bank = { label: 'Bank account no.:', value: input.bankAccount };
  const isEarlier = input.settings.design === 'earlier';
  const rows = isEarlier ? [[tax, registration], [bank]] : [[tax], [registration, communityVat], [bank]];
  return rows
    .filter((facts) => facts.some(({ value }) => !isBlank(value)))
    .map(([first, ...others]) => {
      const cells = [first, ...others.filter(({ value }) => !isBlank(value))].filter((cell) => cell !== undefined);
      return { cells, isWide: isEarlier && cells.length === 1 && !isBlank(registration.value) };
    });
}

/** Formats the dates as the original does, such as `2027.03.09.`. */
export function presentDates(input: InvoiceInput): PrintedDates {
  const { fulfilmentDate, issueDate, dueDate, periodStart, periodEnd } = input;
  const hasPeriod = periodStart !== undefined && periodEnd !== undefined;
  return {
    fulfilmentDate: formatDate(fulfilmentDate),
    issueDate: formatDate(issueDate),
    dueDate: formatDate(dueDate),
    period: hasPeriod ? `${formatDate(periodStart)}-${formatDate(periodEnd)}` : '',
  };
}

function formatDate(isoDate = ''): string {
  return isoDate === '' ? '' : `${isoDate.replaceAll('-', '.')}.`;
}

/** Calculates and formats the items and the totals. */
export function presentAmounts({ currency, items }: InvoiceInput): PrintedAmounts {
  const decimals = currencyDecimals[currency];
  const amounts = calculateAmounts(items, decimals);
  const { net, vat, gross } = amounts.total;
  return {
    items: amounts.items.map(({ item, amounts: row }) => ({
      description: item.description,
      details: joinDetails(item),
      quantity: formatDecimal(item.quantity, 2),
      unit: item.unit,
      unitCost: formatDecimal(item.unitCost, decimals),
      vatRate: isBlank(item.vatCode) ? formatRate(item.vatRate ?? '0') : item.vatCode,
      vat: formatAmount(row.vat, currency),
      net: formatAmount(row.net, currency),
      gross: formatAmount(row.gross, currency),
    })),
    vatGroups: amounts.vatGroups.map((group) => ({
      rate: group.rate === undefined ? group.code : formatRate(group.rate),
      name: group.name,
      vat: formatMoney(group.vat, currency),
    })),
    net: formatMoney(net, currency),
    vat: formatMoney(vat, currency),
    gross: formatMoney(gross, currency),
  };
}

/** Joins what stands below a row. The original has a comma between the parts, but none before the exemption. */
function joinDetails({ classification, note, vatCodeName }: InvoiceInput['items'][number]): string {
  const [name, list, text] = [vatCodeName, classification, note].map((part) => part.trim());
  const parts = [name, list, text].filter(Boolean);
  if (!name) {
    return parts.join(', ');
  }
  const comma = text ? '' : ',';
  return `${parts.join(', ')}${comma} Exemption details: ${name}`;
}
