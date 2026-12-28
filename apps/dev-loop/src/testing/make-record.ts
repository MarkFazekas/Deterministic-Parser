import type { DocumentRecord } from '../inventory/document-record.ts';

/** A document with texts on its first page, the first of them as a heading. */
export function makeRecord(
  file: string,
  texts: readonly string[],
  changes: Partial<DocumentRecord> = {},
): DocumentRecord {
  return {
    file,
    hash: `hash of ${file}`,
    pageCount: 1,
    paper: [595.3, 841.9],
    metadata: {},
    fonts: [],
    attachments: [],
    links: [],
    images: [],
    texts: texts.map((text, index) => ({ page: 1, x: 50, y: 50 + index * 12, size: index === 0 ? 24 : 10, text })),
    ...changes,
  };
}
