import { expect, it } from 'vitest';

import { makeRecord } from '../testing/make-record.ts';
import { groupDocuments, normalizeLabel } from './group-documents.ts';

const owner = 'Northfield Test Industries';

function join(members: readonly { file: string }[]): string {
  return members.map(({ file }) => file).join('+');
}

/** The names of the documents of each layout, with a line between its wordings. */
function group(...documents: ReturnType<typeof makeRecord>[]): string[] {
  return groupDocuments(documents)
    .map((wordings) => wordings.map((members) => join(members)).join(' | '))
    .toSorted((left, right) => left.localeCompare(right));
}

it('puts documents with the same labels together, whoever issued them', () => {
  const groups = group(
    makeRecord('a1', ['Invoice', 'Amount due', 'Date paid', 'Brightwater', 'No. 1', owner]),
    makeRecord('b1', ['Receipt', 'Tax point', 'Paid with', 'Brightwater', owner]),
    makeRecord('a2', ['Invoice', 'Amount due', 'Date paid', 'Garden Works', 'No. 2', owner]),
    makeRecord('b2', ['Receipt', 'Tax point', 'Paid with', 'Garden Works', owner]),
    makeRecord('a3', ['Invoice', 'Amount due', 'Date paid', 'Example Books', 'No. 33', owner]),
  );

  expect(groups).toStrictEqual(['a1+a2+a3', 'b1+b2']);
});

it('keeps designs apart that use the same words in another size', () => {
  const texts = ['Invoice', 'Amount due', 'Date paid'];
  const large = makeRecord('x', texts).texts.map((text) => ({ ...text, size: 18 }));

  expect(
    group(
      makeRecord('a1', texts),
      makeRecord('a2', texts),
      makeRecord('b1', [], { texts: large, paper: [612, 792] }),
      makeRecord('b2', [], { texts: large, paper: [612, 792] }),
    ),
  ).toStrictEqual(['a1+a2', 'b1+b2']);
});

it('looks only at the first page', () => {
  const second = makeRecord('x', ['Invoice', 'Amount due']).texts.map((text) => ({ ...text, page: 2 }));

  expect(
    group(
      makeRecord('a', ['Offer'], { texts: second, paper: [100, 100] }),
      makeRecord('b', ['Invoice', 'Amount due']),
      makeRecord('c', [], { texts: [{ page: 1, x: 300, y: 50, size: 10, text: 'Letter' }], paper: [200, 200] }),
    ),
  ).toStrictEqual(['a', 'b', 'c']);
});

/** A document whose texts start at the given places. */
function place(file: string, texts: readonly string[], columns: readonly number[]): ReturnType<typeof makeRecord> {
  return makeRecord(file, [], {
    texts: texts.map((text, index) => ({ page: 1, x: columns[index] ?? 0, y: 50, size: 10 + (index % 2), text })),
  });
}

it('joins the languages of a layout by the places of the texts', () => {
  const design = [40, 122, 310, 455];
  const otherDesign = [60, 200, 280, 500];
  const english = ['Invoice', 'Amount due', 'Date paid', 'Tax point'];
  const french = ['Facture', 'Montant', 'Date', 'Total'];
  const offer = ['Offer', 'Price', 'Until', 'Terms'];

  const groups = group(
    place('en1', english, design),
    place('en2', english, design),
    place('fr1', french, design),
    place('fr2', french, design),
    place('other1', offer, otherDesign),
    place('other2', offer, otherDesign),
  );

  expect(groups).toStrictEqual(['en1+en2 | fr1+fr2', 'other1+other2']);
});

it('leaves out of a label what changes from document to document', () => {
  expect(normalizeLabel(' Invoice No.: 2026/0417 ')).toBe('invoice no');
});
