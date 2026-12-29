/** Only known tags are dropped, because an address can stand in the same brackets, as in `<alex@example.com>`. */
const tags: ReadonlySet<string> = new Set(
  (
    'a b body br col colgroup dd div dl dt em footer h1 h2 h3 h4 h5 h6 head header hr html img li main meta ol p ' +
    'section span strong style svg table tbody td tfoot th thead title tr ul'
  ).split(' '),
);

/** What a text needs for any of the replacements in `cleanText`. Most texts have none of it, and searching once is fast. */
const unclean = /[^\t -~]|[<\\&%]|sha\d/;

/** Takes back how a text is written in HTML, JSON, TypeScript or a URL, and drops tags, accents and checksums. */
export function cleanText(text: string): string {
  return unclean.test(text) ? replaceAll(text) : text;
}

function replaceAll(text: string): string {
  return text
    .replaceAll(/<\/?([a-z][a-z\d]*)(?=[\s/>])/gi, (written, name: string) =>
      tags.has(name.toLowerCase()) ? ' ' : written,
    )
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
