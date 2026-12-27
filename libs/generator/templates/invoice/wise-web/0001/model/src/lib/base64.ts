/** Bytes that are decoded only when read, because an image header is a tiny part of a large file. */
export interface Base64Bytes {
  readonly length: number;
  /** The byte at a position; 0 after the end. */
  at(index: number): number;
}

const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';

/** Opens padded Base64 text, or returns nothing if it is malformed. */
export function readBase64(text: string): Base64Bytes | undefined {
  const digits = text.replace(/={1,2}$/, '');
  // The search for a wrong character has no repetition, which could overflow the stack on millions of characters.
  if (text.length % 4 !== 0 || digits.length % 4 === 1 || /[^A-Za-z0-9+/]/.test(digits)) {
    return undefined;
  }
  const length = Math.floor((digits.length * 3) / 4);
  return {
    length,
    at(index) {
      if (index >= length) {
        return 0;
      }
      // Each digit carries 6 bits, so a byte is spread over two of them.
      const first = Math.floor((index * 4) / 3);
      const pair = alphabet.indexOf(digits.charAt(first)) * 64 + alphabet.indexOf(digits.charAt(first + 1));
      return Math.floor(pair / 4 ** (2 - (index % 3))) % 256;
    },
  };
}
