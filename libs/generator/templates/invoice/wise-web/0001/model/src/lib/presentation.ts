import { type Currency, getCurrency, type Presentation } from '@generator/shared';

import { calculateAmounts, type InvoiceAmounts } from './calculation';
import { addCurrency, type AmountFormats, formatDate, formatNumber, getAmountFormats } from './format';
import type { InvoiceInput } from './input';

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { rounding, dateFormat } = input.settings;
  const currency = getCurrency(input.currency);
  const formats = getAmountFormats(rounding, currency);
  const amounts = calculateAmounts(input);
  return {
    title: `Invoice ${input.invoiceNumber}`.trim(),
    values: {
      logo: input.logo ?? '',
      invoiceNumber: input.invoiceNumber,
      purchaseOrder: input.purchaseOrder,
      issueDate: formatDate(input.issueDate, dateFormat),
      dueDate: formatDate(input.dueDate, dateFormat),
      companyDetails: input.companyDetails,
      billTo: input.billTo,
      items: amounts.items.map(({ description, unitCost, quantity, amount }) => ({
        description,
        unitCost: formats.unitCost(unitCost),
        quantity: formatNumber(quantity),
        amount: formats.lineAmount(amount),
      })),
      terms: input.terms,
      bankDetails: input.bankDetails,
      ...presentTotals(amounts, formats, currency),
    },
  };
}

function presentTotals(amounts: InvoiceAmounts, formats: AmountFormats, currency: Currency): object {
  const { subtotal, discount, taxRate, tax, shipping, total } = amounts;
  const { symbol, longSymbol } = currency;
  return {
    subtotal: addCurrency(formats.total(subtotal), symbol, currency),
    // Empty without a discount, so that its label disappears.
    discount: discount.eq(0) ? '' : addCurrency(`-${formats.total(discount)}`, symbol, currency),
    taxRate: `${formatNumber(taxRate)} %`,
    tax: addCurrency(formats.total(tax), symbol, currency),
    shipping: addCurrency(formats.total(shipping), symbol, currency),
    total: addCurrency(formats.total(total), longSymbol, currency),
  };
}
