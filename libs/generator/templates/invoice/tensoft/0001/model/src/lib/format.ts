/** Prints a day such as `2027-03-09` as `2027.03.09`, and a missing one as nothing. */
export function formatDate(isoDate = ''): string {
  return isoDate.replaceAll('-', '.');
}
