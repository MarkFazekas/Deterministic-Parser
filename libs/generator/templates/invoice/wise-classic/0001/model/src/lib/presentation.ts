// eslint-disable-next-line @nx/enforce-module-boundaries -- only this path has a stand-in for when the file is deleted
import wiseLogo from '@generator/invoice-wise-classic-0001-banner/wise-logo.svg';
import { currencyDecimals, type Presentation } from '@generator/shared';
import { countDecimals, formatDate, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import { type CurrencyCode, formatMoney } from './currency';
import type { InvoiceInput } from './input';

/** An item with its numbers as they are printed. */
interface PrintedItem {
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
  readonly total: string;
}

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  return {
    title: `Invoice ${input.invoiceNumber}`.trim(),
    values: {
      ...input,
      logo: input.logo ?? '',
      banner: input.settings.banner,
      // Empty when the logo file was deleted.
      wiseLogo,
      issueDate: presentIssueDate(input),
      ...presentAmounts(input),
    },
  };
}

/** Formats the date of issue; a missing one is empty. */
export function presentIssueDate({ issueDate, settings }: InvoiceInput): string {
  return formatDate(issueDate, settings.dateFormat);
}

/** Calculates and formats the items and the totals. */
export function presentAmounts(input: InvoiceInput): PrintedAmounts {
  const { currency } = input;
  const discount = new Big(input.discount);
  const { items, subtotal, tax, total } = calculateAmounts(input);
  return {
    items: items.map(({ description, unitCost, quantity, amount }) => ({
      description,
      unitCost: formatUnitCost(unitCost, currency),
      quantity: formatNumber(new Big(quantity)),
      amount: formatMoney(amount, currency),
    })),
    subtotal: formatMoney(subtotal, currency),
    discount: discount.eq(0) ? '' : `-${formatMoney(discount, currency)}`,
    taxRate: `${formatNumber(new Big(input.taxRate))}%`,
    tax: formatMoney(tax, currency),
    total: formatMoney(total, currency),
  };
}

/** It never loses digits, although the currency may have fewer decimals. */
function formatUnitCost(unitCost: string, currency: CurrencyCode): string {
  const decimals = Math.max(currencyDecimals[currency], countDecimals(unitCost));
  return formatMoney(new Big(unitCost), currency, decimals);
}
