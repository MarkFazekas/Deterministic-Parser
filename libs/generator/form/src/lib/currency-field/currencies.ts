/** A currency in the picker, such as `USD - US Dollar`. */
export interface CurrencyOption<Code extends string> {
  readonly code: Code;
  readonly label: string;
}

const names = new Intl.DisplayNames('en', { type: 'currency' });

/** Names a currency for people. */
export function labelCurrency(code: string): string {
  // Never undefined: a browser that does not know the name returns the code.
  return `${code} - ${String(names.of(code))}`;
}

/** Finds currencies by a part of the code or name; those that begin with it by code come first. */
export function findCurrencies<Code extends string>(codes: readonly Code[], query: string): CurrencyOption<Code>[] {
  const wanted = simplify(query);
  const matches = codes
    .map((code) => ({ code, label: labelCurrency(code) }))
    .filter(({ label }) => simplify(label).includes(wanted));
  const isCodeMatch = ({ code }: CurrencyOption<Code>): boolean => simplify(code).startsWith(wanted);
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
