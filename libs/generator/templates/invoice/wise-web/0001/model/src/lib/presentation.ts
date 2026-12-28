import type { Presentation } from '@generator/shared';
import { formatDate, formatNumber } from '@generator/shared/model';
import type Big from 'big.js';

import { calculateAmounts } from './calculation';
import { getCurrency } from './currency';
import { addCurrency, getAmountFormats } from './format';
import type { InvoiceInput } from './input';

/** An item with its numbers as they are printed. */
export interface PrintedItem {
  readonly description: string;
  readonly unitCost: string;
  readonly quantity: string;
  readonly amount: string;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly PrintedItem[];
  readonly subtotal: string;
  /** Empty without a discount, so that its label disappears. */
  readonly discount: string;
  readonly taxRate: string;
  readonly tax: string;
  readonly shipping: string;
  readonly total: string;
}

/** The dates of an invoice as they are printed; a missing one is empty. */
export interface PrintedDates {
  readonly issueDate: string;
  readonly dueDate: string;
}

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  return {
    title: `Invoice ${input.invoiceNumber}`.trim(),
    values: {
      logo: input.logo ?? '',
      invoiceNumber: input.invoiceNumber,
      purchaseOrder: input.purchaseOrder,
      companyDetails: input.companyDetails,
      billTo: input.billTo,
      terms: input.terms,
      bankDetails: input.bankDetails,
      hasSymbol: getCurrency(input.currency).symbol !== undefined,
      ...presentDates(input),
      ...presentAmounts(input),
    },
  };
}

/** Formats the dates. */
export function presentDates({ issueDate, dueDate, settings }: InvoiceInput): PrintedDates {
  return {
    issueDate: formatDate(issueDate, settings.dateFormat),
    dueDate: formatDate(dueDate, settings.dateFormat),
  };
}

/** Calculates and formats the items and the totals. */
export function presentAmounts(input: InvoiceInput): PrintedAmounts {
  const currency = getCurrency(input.currency);
  const formats = getAmountFormats(input.settings.rounding, currency);
  const amounts = calculateAmounts(input);
  const addSymbol = (amount: Big): string => addCurrency(formats.total(amount), currency.symbol, currency);
  return {
    items: amounts.items.map(({ description, unitCost, quantity, amount }) => ({
      description,
      unitCost: formats.unitCost(unitCost),
      quantity: formatNumber(quantity),
      amount: formats.lineAmount(amount),
    })),
    subtotal: addSymbol(amounts.subtotal),
    discount: amounts.discount.eq(0) ? '' : addSymbol(amounts.discount.neg()),
    taxRate: `${formatNumber(amounts.taxRate)} %`,
    tax: addSymbol(amounts.tax),
    shipping: addSymbol(amounts.shipping),
    total: addCurrency(formats.total(amounts.total), currency.longSymbol, currency),
  };
}
