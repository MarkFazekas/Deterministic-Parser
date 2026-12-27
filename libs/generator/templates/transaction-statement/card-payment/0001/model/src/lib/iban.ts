/** The position of a character is its value: 0 to 9 for digits, 10 to 35 for letters. */
const characters = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ';

/** Tells whether the check digits of an IBAN in capital letters without spaces are right, as in ISO 13616. */
export function hasValidCheckDigits(iban: string): boolean {
  // The number to divide has the country and the check digits at its end. It is too long to be exact in one piece.
  const remainder = Array.from(`${iban.slice(4)}${iban.slice(0, 4)}`, (character) => characters.indexOf(character))
    // The value of a letter takes two digits.
    .reduce((rest, value) => (rest * (value < 10 ? 10 : 100) + value) % 97, 0);
  return remainder === 1;
}
