import {
  type AmountRow,
  isBlank,
  listTexts,
  presentAmounts,
  printTransactionDate,
  splitHelp,
} from '@generator/invoice-transaction-details-model';
import type { Presentation } from '@generator/shared';

import type { TransactionInput } from './input';

/** The gross amount, the fee and the net amount, the last of the amounts. */
const rowsBelowParts = 3;

/** An amount with the text beside it. */
interface NotedRow extends Pick<AmountRow, 'name' | 'value'> {
  readonly note: string;
}

/** Calculates a payment and formats everything its body prints. */
export function presentTransaction(input: TransactionInput): Presentation {
  const { items, rows, purchaseTotal, gross } = presentAmounts(input);
  const addressLines = input.shippingAddress.split('\n');
  const transactionId = isBlank(input.transactionId) ? '' : `Transaction ID: ${input.transactionId}`;
  return {
    title: `Transaction ${input.transactionId}`.trim(),
    values: {
      ...input,
      headTexts: listTexts(printTransactionDate(input), transactionId),
      buyer: addressLines.slice(0, 1).join(''),
      address: addressLines.slice(1).join('\n'),
      // The other versions print a hyphen for an item without a number.
      items: items.map((item) => (item.productNumber === '-' ? { ...item, productNumber: '' } : item)),
      purchaseTotal,
      gross,
      amountGroups: groupRows(rows, input.discountName),
      help: splitHelp(input),
    },
  };
}

/** The amounts in groups with a line between them: the parts, the gross amount with the fee, and the net amount. */
function groupRows(rows: readonly AmountRow[], discountName: string): NotedRow[][] {
  const note = isBlank(discountName) ? '' : `(${discountName})`;
  const noted = rows.map(({ name, value }) => ({ name, value, note: name === 'Discount' ? note : '' }));
  return [noted.slice(0, -rowsBelowParts), noted.slice(-rowsBelowParts, -1), noted.slice(-1)];
}
