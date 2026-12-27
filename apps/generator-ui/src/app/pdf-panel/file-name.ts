const invisibleCharacters = /(?!\s)[\p{Cc}\p{Cf}]/gu;

/** Windows allows the fewest characters in a file name. */
const forbiddenCharacters = /[<>:"/\\|?*]+/g;

/** File systems allow 255 bytes. This leaves room for the extension and for the number of a second copy. */
const maxBytes = 240;

/** A dot hides the file at the start, and Windows drops dots and spaces at the end. */
const looseEnds = /^[. ]+|(?<![. ])[. ]+$/g;

/** Names of devices, which Windows refuses for a file, also with an extension. */
const reservedName = /^(?:con|prn|aux|nul|com\d|lpt\d)(?= *(?:\.|$))/i;

/** Turns the title of a document into a file name, without extension, for Windows, macOS and Linux. */
export function toFileName(title: string): string {
  const allowed = title
    .replaceAll(invisibleCharacters, '')
    // The title of a page cannot hold several spaces in a row either.
    .replaceAll(/\s+/g, ' ')
    .replaceAll(forbiddenCharacters, '-');
  return shorten(allowed).replaceAll(looseEnds, '').replace(reservedName, '$&_');
}

/** Keeps as many whole characters as fit. */
function shorten(text: string): string {
  const { read } = new TextEncoder().encodeInto(text, new Uint8Array(maxBytes));
  return text.slice(0, read);
}
