import {
  isBlank,
  labelTransactionId,
  listTexts,
  presentAmounts,
  printTransactionDate,
  splitHelp,
} from '@generator/invoice-transaction-details-model';
import type { Presentation } from '@generator/shared';

import type { TransactionInput } from './input';

/** A label at the top with its value. */
interface Detail {
  readonly label: string;
  readonly value: string;
}

/** Calculates a payment and formats everything its body prints. */
export function presentTransaction(input: TransactionInput): Presentation {
  const amounts = presentAmounts(input);
  return {
    title: `Transaction ${input.transactionId}`.trim(),
    values: {
      ...input,
      ...amounts,
      details: listDetails(input, amounts.gross),
      addressLines: listTexts(input.billingAddress, input.addressStatus),
      contacts: listContacts(input),
      help: splitHelp(input),
    },
  };
}

/** The fields at the top in their order, without the empty ones. */
function listDetails(input: TransactionInput, gross: string): Detail[] {
  return [
    { label: 'Date', value: printTransactionDate(input) },
    { label: 'Transaction type', value: input.transactionType },
    { label: labelTransactionId(input.invoiceId), value: input.transactionId },
    { label: 'Gross amount', value: gross },
    { label: 'Transaction status', value: input.transactionStatus },
    { label: 'Invoice ID', value: input.invoiceId },
  ].filter(({ value }) => !isBlank(value));
}

/** The lines about the seller. The original makes links of the name and the web address if there is one. */
function listContacts(input: TransactionInput): { text: string; isLink: boolean }[] {
  const links = listTexts(input.sellerName, input.sellerWebsite);
  return [
    ...links.map((text) => ({ text, isLink: !isBlank(input.sellerWebsite) })),
    ...listTexts(input.sellerEmail, input.sellerPhone).map((text) => ({ text, isLink: false })),
  ];
}
