// eslint-disable-next-line @nx/enforce-module-boundaries -- only this path has a stand-in for when the file is deleted
import wiseLogo from '@generator/invoice-wise-classic-0001-banner/wise-logo.svg';
import { getCurrency, type Presentation } from '@generator/shared';
import { countDecimals, formatDate, formatFixed, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import type { InvoiceInput } from './input';

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { code, decimals, symbol } = getCurrency(input.currency);
  const discount = new Big(input.discount);
  const { items, subtotal, tax, total } = calculateAmounts(input);
  /** Puts the symbol, or the code that stands in for it, before an amount, as in `$24.90` and `CHF 24.90`. */
  const addCurrency = (digits: string): string => (symbol === undefined ? `${code} ${digits}` : `${symbol}${digits}`);
  const formatAmount = (amount: Big): string => addCurrency(formatFixed(amount, decimals));
  /** It never loses digits, although the currency may have fewer decimals. */
  const formatUnitCost = (unitCost: string): string => {
    const printedDecimals = Math.max(decimals, countDecimals(unitCost));
    return addCurrency(formatFixed(new Big(unitCost), printedDecimals));
  };
  return {
    title: `Invoice ${input.invoiceNumber}`.trim(),
    values: {
      ...input,
      logo: input.logo ?? '',
      banner: input.settings.banner,
      bannerLogo: wiseLogo === '' ? '' : `data:image/svg+xml;base64,${wiseLogo}`,
      issueDate: formatDate(input.issueDate, input.settings.dateFormat),
      items: items.map(({ description, unitCost, quantity, amount }) => ({
        description,
        unitCost: formatUnitCost(unitCost),
        quantity: formatNumber(new Big(quantity)),
        amount: formatAmount(amount),
      })),
      subtotal: formatAmount(subtotal),
      // Empty without a discount, so that its label disappears.
      discount: discount.eq(0) ? '' : `-${formatAmount(discount)}`,
      taxRate: `${formatNumber(new Big(input.taxRate))}%`,
      tax: formatAmount(tax),
      total: formatAmount(total),
    },
  };
}
