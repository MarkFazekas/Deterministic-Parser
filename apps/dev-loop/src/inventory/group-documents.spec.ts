import { expect, it } from 'vitest';

import { makeRecord } from '../testing/make-record.ts';
import { groupDocuments, normalizeLabel } from './group-documents.ts';

const owner = 'Northfield Test Industries';

function group(...documents: ReturnType<typeof makeRecord>[]): string[] {
  return groupDocuments(documents)
    .map((members) => members.map(({ file }) => file).join('+'))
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
      makeRecord('c', ['Letter'], { paper: [200, 200] }),
    ),
  ).toStrictEqual(['a', 'b', 'c']);
});

it('leaves out of a label what changes from document to document', () => {
  expect(normalizeLabel(' Invoice No.: 2026/0417 ')).toBe('invoice no');
});
