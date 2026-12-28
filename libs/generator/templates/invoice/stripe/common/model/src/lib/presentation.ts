import { currencyDecimals, type Presentation } from '@generator/shared';
import { countDecimals, formatNumber } from '@generator/shared/model';
import Big from 'big.js';

import { calculateAmounts } from './calculation';
import { type CurrencyCode, formatAmountDue, formatMoney } from './currency';
import { formatLongDate } from './format';
import type { InvoiceInput } from './input';

const reverseChargeText = 'Tax to be paid on reverse charge basis';

/** An item with its numbers as they are printed. */
interface PrintedItem {
  readonly description: string;
  /** Empty for a credit, as in the original. */
  readonly unitCost: string;
  readonly quantity: string;
  readonly amount: string;
}

/** A name and what is printed beside it. */
interface Entry {
  readonly name: string;
  readonly value: string;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly PrintedItem[];
  /** The lines above the amount due, with only those that the invoice needs. */
  readonly totals: readonly Entry[];
  readonly total: string;
  /** The total as the original writes it for what is due, or for what was paid. */
  readonly amountDue: string;
}

/** The dates as they are printed; a missing one is empty. */
export interface PrintedDates {
  readonly issueDate: string;
  readonly dueDate: string;
  readonly paidDate: string;
}

/** What a version prints elsewhere or wider than the others. */
export interface Layout {
  /** Whether the column of the amounts is at least as wide as the amount due. */
  readonly isAmountAsWideAsTotal: boolean;
  /** Whether a receipt has a table with the payment, instead of the payment method below the date. */
  readonly hasPaymentHistory: boolean;
}

/** Calculates an invoice or a receipt and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput, layout: Layout): Presentation {
  const amounts = presentAmounts(input);
  const kind =
    input.settings.kind === 'receipt' ? presentReceipt(input, layout, amounts) : presentDemand(input, amounts);
  const { settings } = input;
  return {
    title: `${kind.heading} ${kind.number}`.trim(),
    values: {
      ...input,
      ...amounts,
      ...layout,
      ...kind,
      logo: input.logo ?? '',
      details: [...listFilled(kind.details), ...input.customFields],
      hasTaxColumn: input.reverseCharge && settings.reverseChargeNote === 'items',
      reverseChargeText,
      pricesExcludeTax: settings.pricesExcludeTax,
      isAch: settings.bankInstructions === 'ach',
      bankAccount: listBankAccount(input),
      reference: settings.footerReference ? joinReference(kind.number, kind.due) : '',
    },
  };
}

/** What only one of the two kinds of document prints. */
interface KindValues {
  readonly heading: string;
  readonly number: string;
  readonly details: Readonly<Record<string, string>>;
  /** The line in large letters. */
  readonly due: string;
  readonly payOnline: boolean;
  readonly totalLabel: string;
  readonly hasPaymentHistory: boolean;
  readonly paidDate: string;
  readonly closingNote: string;
}

function presentDemand(input: InvoiceInput, { amountDue }: PrintedAmounts): KindValues {
  const { issueDate, dueDate } = presentDates(input);
  return {
    heading: 'Invoice',
    number: input.invoiceNumber,
    details: { 'Invoice number': input.invoiceNumber, 'Date of issue': issueDate, 'Date due': dueDate },
    due: `${amountDue} due ${dueDate}`.trim(),
    payOnline: input.settings.payOnline,
    totalLabel: 'Amount due',
    hasPaymentHistory: false,
    paidDate: '',
    closingNote: '',
  };
}

function presentReceipt(input: InvoiceInput, layout: Layout, { amountDue }: PrintedAmounts): KindValues {
  const { paidDate } = presentDates(input);
  return {
    heading: 'Receipt',
    number: input.receiptNumber,
    details: {
      'Invoice number': input.invoiceNumber,
      'Receipt number': input.receiptNumber,
      'Date paid': paidDate,
      'Payment method': layout.hasPaymentHistory ? '' : input.paymentMethod,
    },
    due: paidDate === '' ? `${amountDue} paid` : `${amountDue} paid on ${paidDate}`,
    payOnline: false,
    totalLabel: 'Amount paid',
    hasPaymentHistory: layout.hasPaymentHistory,
    paidDate,
    closingNote: input.closingNote,
  };
}

/** Formats the dates. */
export function presentDates({ issueDate, dueDate, paidDate }: InvoiceInput): PrintedDates {
  return {
    issueDate: formatLongDate(issueDate),
    dueDate: formatLongDate(dueDate),
    paidDate: formatLongDate(paidDate),
  };
}

/** Calculates and formats the items and the totals. */
export function presentAmounts(input: InvoiceInput): PrintedAmounts {
  const { currency, taxRate } = input;
  const { items, subtotal, taxable, tax, total } = calculateAmounts(input);
  const discount = new Big(input.discount);
  const print = (amount: Big): string => formatMoney(amount, currency);
  const discountName = nameOr(input.discountName, 'Discount');
  return {
    items: items.map(({ description, unitCost, quantity, amount }) => ({
      description,
      unitCost: formatUnitCost(new Big(unitCost), currency),
      quantity: formatNumber(new Big(quantity)),
      amount: print(amount),
    })),
    totals: [
      { name: 'Subtotal', value: print(subtotal) },
      ...(discount.eq(0) ? [] : [{ name: `${discountName} (${print(discount)} off)`, value: print(discount.neg()) }]),
      ...(taxRate === undefined
        ? []
        : [
            { name: 'Total excluding tax', value: print(taxable) },
            {
              name: `${nameOr(input.taxName, 'Tax')} (${formatNumber(new Big(taxRate))}% on ${print(taxable)})`,
              value: print(tax),
            },
          ]),
      ...(input.reverseCharge && input.settings.reverseChargeNote === 'totals'
        ? [{ name: reverseChargeText, value: '' }]
        : []),
      { name: 'Total', value: print(total) },
    ],
    total: print(total),
    amountDue: input.settings.kind === 'receipt' ? print(total) : formatAmountDue(total, currency),
  };
}

/** It never loses digits, although the currency may have fewer decimals. */
function formatUnitCost(unitCost: Big, currency: CurrencyCode): string {
  const decimals = Math.max(currencyDecimals[currency], countDecimals(unitCost.toFixed()));
  return unitCost.lt(0) ? '' : formatMoney(unitCost, currency, decimals);
}

/** The account to pay to, with the reference unless it is for ACH. Empty without any of its fields. */
function listBankAccount(input: InvoiceInput): Entry[] {
  const account = listFilled({
    'Account holder': input.accountHolder,
    'Bank name': input.bankName,
    'Routing number': input.routingNumber,
    'Account number': input.accountNumber,
    'SWIFT code': input.swiftCode,
  });
  const hasReference = account.length > 0 && input.settings.bankInstructions === 'bank-transfer';
  return hasReference ? [...account, ...listFilled({ Reference: input.invoiceNumber })] : account;
}

function listFilled(values: Readonly<Record<string, string>>): Entry[] {
  return Object.entries(values)
    .filter(([, value]) => value.trim() !== '')
    .map(([name, value]) => ({ name, value }));
}

function nameOr(name: string, fallback: string): string {
  return name.trim() === '' ? fallback : name;
}

function joinReference(number: string, due: string): string {
  return number.trim() === '' ? due : `${number} · ${due}`;
}
