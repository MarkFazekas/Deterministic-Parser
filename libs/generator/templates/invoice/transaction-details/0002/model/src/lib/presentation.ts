import {
  calculateAmounts,
  formatMoney,
  isBlank,
  labelTransactionId,
  listTexts,
  presentItems,
  type PrintedItem,
  printTransactionDate,
} from '@generator/invoice-transaction-details-model';
import type { Presentation } from '@generator/shared';
import Big from 'big.js';

import type { TransactionInput } from './input';

/** An amount with its label. */
interface AmountRow {
  readonly name: string;
  readonly value: string;
  /** Printed in bold, with a line above. */
  readonly isSum: boolean;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly PrintedItem[];
  /** The sum below the items. */
  readonly purchaseTotal: string;
  readonly rows: readonly AmountRow[];
  readonly gross: string;
}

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

/** Calculates and formats the amounts. Money that was paid has a minus. */
export function presentAmounts(input: TransactionInput): PrintedAmounts {
  const { items, purchaseTotal, gross, net } = calculateAmounts(input);
  const print = (amount: Big | string): string => formatMoney(new Big(amount), input.currency);
  const printPaid = (amount: Big | string): string => print(new Big(amount).neg());
  return {
    items: presentItems(input.items, items, input.currency),
    purchaseTotal: print(purchaseTotal),
    rows: [
      { name: 'Purchase Total', value: printPaid(purchaseTotal), isSum: false },
      { name: 'Sales Tax', value: printPaid(input.salesTax), isSum: false },
      { name: 'Shipping Amount', value: printPaid(input.shipping), isSum: false },
      { name: 'Handling Amount', value: printPaid(input.handling), isSum: false },
      { name: 'Insurance Amount', value: printPaid(input.insurance), isSum: false },
      ...(new Big(input.discount).eq(0) ? [] : [{ name: 'Discount', value: print(input.discount), isSum: true }]),
      { name: 'Gross Amount', value: printPaid(gross), isSum: true },
      { name: `${input.providerName} Transaction Fee`.trim(), value: printPaid(input.fee), isSum: true },
      { name: 'Net Amount', value: printPaid(net), isSum: true },
    ],
    gross: printPaid(gross),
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

/** The text about help before, in and after its link. */
function splitHelp({ helpNote, helpLink }: TransactionInput): { before: string; link: string; after: string } {
  const start = helpNote.indexOf(helpLink);
  return { before: helpNote.slice(0, start), link: helpLink, after: helpNote.slice(start + helpLink.length) };
}
