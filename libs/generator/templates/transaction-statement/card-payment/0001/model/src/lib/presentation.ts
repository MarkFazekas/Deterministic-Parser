import { currencyDecimals, type Presentation } from '@generator/shared';
import { formatDate, formatFixed } from '@generator/shared/model';
import Big from 'big.js';

import type { CurrencyCode, StatementInput } from './input';

/** A piece of the legal text that looks the same from its start to its end. */
interface LegalTextPart {
  readonly text: string;
  readonly isLink: boolean;
}

/** Writes a day as the statement prints it, such as `Dec 5, 2026`. */
export function presentDate(isoDate: string): string {
  return formatDate(isoDate, 'MMM D, YYYY');
}

/** Writes an amount as the statement prints it, such as `1,234.50 USD`. */
export function presentAmount(amount: string, currency: CurrencyCode): string {
  // Like the original, two decimals even if the currency has none.
  const decimals = Math.max(currencyDecimals[currency], 2);
  return `${formatFixed(new Big(amount), decimals)} ${currency}`;
}

/** Formats everything the body prints; a value that was left out is empty. */
export function presentStatement(input: StatementInput): Presentation {
  const { bankName, currency, generatedDate, copyrightHolder } = input;
  return {
    title: `${bankName} ${currency} Statement`,
    values: {
      ...input,
      logo: input.logo ?? '',
      qrImage: input.qrImage ?? '',
      iban: input.iban ?? '',
      cardNumber: input.cardNumber ?? '',
      generatedDate: presentDate(generatedDate),
      valueDate: presentDate(input.valueDate),
      amount: presentAmount(input.amount, currency),
      legalText: splitLinks(input.legalText),
      copyright: `© ${generatedDate.slice(0, 4)} ${copyrightHolder.trim() === '' ? bankName : copyrightHolder}`,
    },
  };
}

/** Takes the links out of their square brackets. */
function splitLinks(legalText: string): LegalTextPart[] {
  return (
    legalText
      .trim()
      .split(/\[([^[\]]+)\]/)
      // Every second part is what the group of the pattern found.
      .map((text, index) => ({ text, isLink: index % 2 === 1 }))
      .filter(({ text }) => text !== '')
  );
}
