/** Prints a day such as `2027-03-09` as `2027.03.09`, and a missing one as nothing. */
export function formatDate(isoDate = ''): string {
  return isoDate.replaceAll('-', '.');
}

/** Splits a code before its last three characters, which the original prints in another way. */
export function splitCode(code: string): { readonly start: string; readonly end: string } {
  return { start: code.slice(0, -3), end: code.slice(-3) };
}
