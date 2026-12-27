const invisibleCharacters = /[\p{Cc}\p{Cf}]/gu;

/** Windows allows the fewest characters in a file name. */
const forbiddenCharacters = /[<>:"/\\|?*]+/g;

/** File systems allow 255 bytes, and a character of most scripts takes up to 3. */
const charactersAfter80 = /(?<=^.{80}).+/su;

/** A dot hides the file at the start, and Windows drops dots and spaces at the end. */
const looseEnds = /^[. ]+|(?<![. ])[. ]+$/g;

/** Turns the title of a document into a file name, without extension, for Windows, macOS and Linux. */
export function toFileName(title: string): string {
  return title
    .replaceAll(invisibleCharacters, '')
    .replaceAll(forbiddenCharacters, '-')
    .replace(charactersAfter80, '')
    .replaceAll(looseEnds, '');
}
