import { expect, it } from 'vitest';

import { makeRecord } from '../testing/make-record.ts';
import { describeInventory, describeLayout, takeInventory } from './describe-layouts.ts';

const labels = ['Invoice', 'Amount due', 'Date paid'];
const older = makeRecord('older.pdf', [...labels, 'No. 1'], {
  metadata: { CreationDate: "D:20250102030405+01'00'", Producer: 'Program | One' },
});
const newer = makeRecord('newer.pdf', [...labels, 'No. 2'], {
  metadata: { CreationDate: 'D:20261227', Creator: 'Program Two' },
});
const other = makeRecord('other.pdf', ['Receipt', 'Paid with', 'Tax point']);
const scan = makeRecord('scan.pdf', [], { setAside: 'no text, probably a scan' });
const sample = { template: 'invoice/test/0001', record: makeRecord('sample', labels) };

const inventory = takeInventory([older, { ...older, file: 'copy.pdf' }, newer, other, scan], [sample]);

it('sorts documents into layouts, newest first, and names the template that covers one', () => {
  expect(inventory.copies).toBe(1);
  expect(inventory.setAside).toStrictEqual([scan]);
  expect(inventory.layouts).toMatchObject([
    { template: 'invoice/test/0001', documents: [{ file: 'newer.pdf' }, { file: 'copy.pdf' }] },
    { documents: [{ file: 'other.pdf' }] },
  ]);
  expect(inventory.layouts[1]).not.toHaveProperty('template');
});

it('describes the whole batch', () => {
  const text = describeInventory(inventory);

  expect(text).toContain('2 layouts, 1 documents set aside, 1 copies.');
  expect(text).toMatch(/\| hash of\s+\| 2 \| 1 \| 2026-12 \| invoice\/test\/0001 \| Program Two, Program \/ One \|/);
  expect(text).toMatch(/\| 1 \| 1 \| {2}\| {2}\| unknown program \|/);
  expect(text).toContain('- scan.pdf: no text, probably a scan');
});

it('describes one layout by its files and common texts', () => {
  const text = describeLayout(inventory.layouts[0]!);

  expect(text).toContain('Looks like invoice/test/0001.');
  expect(text).toContain('- 2026-12, 1 p., 595.3 x 841.9, Program Two: newer.pdf');
  expect(text).toContain('- 2/2 Amount due\n');
  expect(describeLayout(inventory.layouts[1]!)).toContain('No template looks like it.');
  expect(describeLayout(inventory.layouts[1]!)).toContain('- no date, 1 p.');
});
