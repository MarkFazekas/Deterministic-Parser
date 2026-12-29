import { expect, it } from 'vitest';

import type { DocumentRecord } from '../inventory/document-record.ts';
import { type FixedParts, judgeLayout } from './compare-texts.ts';

/** A design whose English copy has four fixed texts, one below the other. */
const fixed: FixedParts = {
  texts: new Set(['brightwater', 'harbour fee', 'delivery', 'warranty']),
  places: new Set(['1 20 45 8', '1 20 35 8', '1 20 25 8', '1 20 15 8']),
};

/** A document with one text below the other. */
function makeDocument(x: number, ...texts: string[]): DocumentRecord {
  const lists = { fonts: [], attachments: [], links: [], images: [], paper: [], metadata: {} };
  return {
    file: 'one.pdf',
    hash: '',
    pageCount: 1,
    ...lists,
    texts: texts.map((text, index) => ({ page: 1, x, y: 90 - index * 20, size: 8, text })),
  };
}

/** Other words stand for the translation. */
const translated = [makeDocument(40, 'Brightwater', 'Quay charge', 'Handover', 'Guarantee')];
const similar = [makeDocument(300, 'Brightwater', 'Harbour fee', 'Paid by card')];

it('cannot tell when another layout has more of the texts, but not of the texts and places', () => {
  expect(judgeLayout(fixed, translated, [['similar', similar]])).toBe(
    'with 25% of its fixed texts. This cannot tell whether it is the right one; similar has 50%',
  );
});

it('warns for a wrong layout, although the right one is in another language', () => {
  expect(judgeLayout(fixed, similar, [['translated', translated]])).toBe(
    'with 50% of its fixed texts. WARNING: translated has 63% of its texts and places and this one 25%, ' +
      'so this is the wrong layout or not the only one',
  );
});
