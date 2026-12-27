import type { Presentation } from '@generator/shared';

import { calculateAmounts } from './calculation';
import { formatDate, formatMoney, formatNumber } from './format';
import type { InvoiceInput } from './input';

const symbol = '$';
const longSymbol = 'US$';

/** Calculates an invoice and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { items, subtotal, total } = calculateAmounts(input);
  return {
    title: `Invoice ${input.invoiceNumber}`.trim(),
    values: {
      invoiceNumber: input.invoiceNumber,
      purchaseOrder: input.purchaseOrder,
      issueDate: formatDate(input.issueDate),
      dueDate: formatDate(input.dueDate),
      companyDetails: input.companyDetails,
      billTo: input.billTo,
      items: items.map(({ description, unitCost, quantity, amount }) => ({
        description,
        unitCost: formatNumber(unitCost),
        quantity: formatNumber(quantity),
        amount: formatNumber(amount),
      })),
      terms: input.terms,
      bankDetails: input.bankDetails,
      subtotal: formatMoney(subtotal, symbol),
      total: formatMoney(total, longSymbol),
    },
  };
}
