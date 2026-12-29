/** The text about help before, in and after its link. */
export function splitHelp({ helpNote, helpLink }: { readonly helpNote: string; readonly helpLink: string }): {
  before: string;
  link: string;
  after: string;
} {
  const start = helpNote.indexOf(helpLink);
  return { before: helpNote.slice(0, start), link: helpLink, after: helpNote.slice(start + helpLink.length) };
}
