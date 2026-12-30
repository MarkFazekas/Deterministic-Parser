import { currencyDecimals, type Presentation } from '@generator/shared';
import Big from 'big.js';

import { drawBarcode } from './barcode';
import { calculateAmounts } from './calculation';
import { findSign, formatAmount, formatQuantity, formatWithSign, isRoundedToFives } from './currency';
import { formatDate, splitCode } from './format';
import type { InvoiceInput } from './input';

/** An amount without its currency, which the original sometimes prints in another weight. */
interface PrintedAmount {
  readonly amount: string;
  readonly sign: string;
}

/** Everything calculated, as it is printed. */
export interface PrintedAmounts {
  readonly items: readonly (PrintedAmount & {
    readonly description: string;
    readonly code: { readonly start: string; readonly end: string };
    readonly quantity: string;
  })[];
  /** The rows after the items: the shipping, the discount and the rounding, as far as there are any. */
  readonly extras: readonly (PrintedAmount & { readonly name: 'Shipping' | 'Discount' | 'Rounding' })[];
  readonly pieces: string;
  readonly total: PrintedAmount;
  /** With a minus. */
  readonly paid: string;
  readonly due: string;
  readonly vatTotal: string;
  readonly vatZero: string;
  readonly vatSign: string;
  /** Such as `0.071200 Kč / 1 Ft`; empty without an exchange rate. */
  readonly exchangeRate: string;
}

/** Calculates a document and formats everything its body prints. */
export function presentInvoice(input: InvoiceInput): Presentation {
  const { settings, invoiceNumber, orderNumber, sellerName } = input;
  const isInvoice = settings.kind === 'invoice';
  const heading = isInvoice ? 'Invoice' : 'Order';
  const number = isInvoice ? invoiceNumber : orderNumber;
  const title = `${heading} ${number}`.trim();
  return {
    title: sellerName.trim() === '' ? title : `${sellerName}: ${title}`,
    values: {
      ...input,
      ...presentAmounts(input),
      isInvoice,
      heading,
      number,
      orderCode: splitCode(orderNumber),
      barcode: orderNumber === '' ? '' : drawBarcode(orderNumber),
      issueDate: formatDate(input.issueDate),
      supplyDate: formatDate(input.supplyDate),
      logo: input.logo ?? '',
    },
  };
}

/** Calculates and formats the rows and the totals. */
export function presentAmounts(input: InvoiceInput): PrintedAmounts {
  const { currency, vatCurrency = currency, exchangeRate, items } = input;
  const amounts = calculateAmounts(input, {
    decimals: currencyDecimals[currency],
    toFives: isRoundedToFives(currency),
    rate: exchangeRate ?? '1',
    vatDecimals: currencyDecimals[vatCurrency],
  });
  const zero = new Big(0);
  const print = (amount: Big): PrintedAmount => ({ amount: formatAmount(amount, currency), sign: findSign(currency) });
  const extras = [
    { name: 'Shipping', amount: amounts.shipping },
    { name: 'Discount', amount: amounts.discount },
    { name: 'Rounding', amount: amounts.rounding },
  ] as const;
  return {
    items: items.map(({ description, code, quantity }, index) => ({
      description,
      code: splitCode(code),
      quantity: formatQuantity(new Big(quantity)),
      ...print(amounts.items[index] ?? zero),
    })),
    extras: extras.flatMap(({ name, amount }) => (amount === undefined ? [] : { name, ...print(amount) })),
    pieces: formatQuantity(amounts.pieces),
    total: print(amounts.total),
    paid: formatWithSign(zero.minus(amounts.total), currency),
    due: formatWithSign(zero, currency),
    vatTotal: formatWithSign(amounts.vatTotal, vatCurrency),
    vatZero: formatWithSign(zero, vatCurrency),
    vatSign: findSign(vatCurrency),
    exchangeRate:
      exchangeRate === undefined
        ? ''
        : `${new Big(exchangeRate).toFixed(6)} ${findSign(vatCurrency)} / 1 ${findSign(currency)}`,
  };
}
