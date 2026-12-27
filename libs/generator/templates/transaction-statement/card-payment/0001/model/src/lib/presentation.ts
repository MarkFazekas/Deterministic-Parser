import { currencyDecimals, type Presentation } from '@generator/shared';
import { formatDate, formatFixed } from '@generator/shared/model';
import Big from 'big.js';

import type { StatementInput } from './input';

/** A piece of the legal text that looks the same from its start to its end. */
interface LegalTextPart {
  readonly text: string;
  readonly isLink: boolean;
}

const dateFormat = 'MMM D, YYYY';

/** Formats everything the body prints; a value that was left out is empty. */
export function presentStatement(input: StatementInput): Presentation {
  const { bankName, currency, generatedDate, copyrightHolder } = input;
  // Like the original, two decimals even if the currency has none.
  const decimals = Math.max(currencyDecimals[currency], 2);
  return {
    title: `${bankName} ${currency} Statement`,
    values: {
      ...input,
      logo: input.logo ?? '',
      qrImage: input.qrImage ?? '',
      iban: input.iban ?? '',
      cardNumber: input.cardNumber ?? '',
      generatedDate: formatDate(generatedDate, dateFormat),
      valueDate: formatDate(input.valueDate, dateFormat),
      amount: `${formatFixed(new Big(input.amount), decimals)} ${currency}`,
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
