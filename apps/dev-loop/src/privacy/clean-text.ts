/** Takes back how a text is written in HTML, JSON, TypeScript or a URL, and drops accents and checksums. */
export function cleanText(text: string): string {
  return text
    .replaceAll(/\bsha\d+-[\w+/=]{27,}/g, ' ')
    .replaceAll(/\\u(?:\{([\da-f]{1,5})\}|([\da-f]{4}))/gi, (_, long: string | undefined, code: string) =>
      toCharacter(long ?? code, 16),
    )
    .replaceAll(/&#x([\da-f]{2,5});/gi, (_, code: string) => toCharacter(code, 16))
    .replaceAll(/&#(\d{2,6});/g, (_, code: string) => toCharacter(code, 10))
    .replaceAll(/(?:%[\da-f]{2})+/gi, decodePercents)
    .replaceAll(/\\[nrt]|&nbsp;/g, ' ')
    .normalize('NFKD')
    .replaceAll(/\p{M}/gu, '');
}

/** The patterns above allow no number beyond the last character. */
function toCharacter(code: string, radix: number): string {
  return String.fromCodePoint(Number.parseInt(code, radix));
}

function decodePercents(escaped: string): string {
  try {
    return decodeURIComponent(escaped);
  } catch {
    return ' ';
  }
}
