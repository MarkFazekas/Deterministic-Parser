import { type CurrencyCode, currencyCodes } from '@generator/invoice-wise-web-0001-model';

/** A currency in the picker, such as `USD - US Dollar`. */
export interface CurrencyOption {
  readonly code: CurrencyCode;
  readonly label: string;
}

const names = new Intl.DisplayNames('en', { type: 'currency' });

/** Names a currency for people. */
export function labelCurrency(code: CurrencyCode): string {
  // Never undefined: a browser that does not know the name returns the code.
  return `${code} - ${String(names.of(code))}`;
}

const options: readonly CurrencyOption[] = currencyCodes.map((code) => ({ code, label: labelCurrency(code) }));

/** Finds currencies by a part of the code or name; those that begin with it by code come first. */
export function findCurrencies(query: string): readonly CurrencyOption[] {
  const wanted = simplify(query);
  const matches = options.filter(({ label }) => simplify(label).includes(wanted));
  const isCodeMatch = ({ code }: CurrencyOption): boolean => simplify(code).startsWith(wanted);
  return [...matches.filter((option) => isCodeMatch(option)), ...matches.filter((option) => !isCodeMatch(option))];
}

/** Makes `Króna` and `krona` equal. */
function simplify(text: string): string {
  return text
    .normalize('NFD')
    .replaceAll(/\p{Mn}/gu, '')
    .toLowerCase()
    .trim();
}
