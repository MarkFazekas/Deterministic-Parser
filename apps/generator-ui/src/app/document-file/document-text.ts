/** Writes an input document as people and the CLI read it. */
export function writeDocument(document: unknown): string {
  return `${JSON.stringify(document, null, 2)}\n`;
}
