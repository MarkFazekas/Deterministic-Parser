import { readFileSync } from 'node:fs';
import path from 'node:path';

import { createCanvas } from '@napi-rs/canvas';
import { expect, it } from 'vitest';

import { readRecord } from '../inventory/document-record.ts';
import { hashBytes } from '../pdf/fingerprint.ts';
import { makePdf, makePicture, write } from '../testing/make-pdf.ts';
import { checkPrivacy } from './check-privacy.ts';

const image = makePicture(90, 80);
const drawing = 'q 40 0 0 20 10 30 cm /Im Do Q';
const originalPdf = makePdf({
  pages: [
    `${write([10, 80, 'Invoice Number 7654321'], [10, 60, 'Alex Sample'], [10, 40, 'Repair of the blue garden bench'])}\n${drawing}`,
  ],
  properties: '/Author (Morgan Placeholder)',
  image,
});
const original = await readRecord('2026/Sample Garden Services.pdf', originalPdf);

async function check(
  file: string,
  bytes: string | Uint8Array,
  allowed: string[] = [],
  files: string[] = [],
): Promise<string[]> {
  const pushed = [{ file, bytes: Buffer.from(bytes) }];
  const leaks = await checkPrivacy(pushed, [original], {
    texts: ['Invoice Number', ...allowed],
    files: new Set(files),
  });
  return leaks.map(({ kind, found }) => `${kind}: ${found}`);
}

function makePng(): Buffer {
  const canvas = createCanvas(image.width, image.height);
  const context = canvas.getContext('2d');
  const pixels = context.createImageData(image.width, image.height);
  pixels.data.set(
    pixels.data.map((_, index) => (index % 4 === 3 ? 255 : (image.data[Math.floor(index / 4) * 3 + (index % 4)] ?? 0))),
  );
  context.putImageData(pixels, 0, 0);
  return canvas.toBuffer('image/png');
}

it('passes invented data and allowed labels', async () => {
  expect(await check('input.json', '{ "label": "Invoice Number", "seller": "Brightwater Widgets" }')).toStrictEqual([]);
});

it.each([
  ['a number', 'no. 765-4321', 'code: 7654321'],
  ['a name', 'by alex: ALEX', 'name: alex'],
  ['a description', 'Repair of the BLUE bench', 'phrase: repair of the blue'],
  ['a property', 'Morgan', 'name: morgan'],
  ['a part of a file name', 'Garden Services', 'name: garden services'],
  ['a text with escaped line breaks', String.raw`x\nPlaceholder`, 'name: placeholder'],
])('finds %s of an original', async (_, text, leak) => {
  expect(await check('notes.md', text)).toContain(leak);
});

it('reads PDFs, with their texts and pictures', async () => {
  const copy = makePdf({ pages: [`${write([20, 20, 'Alex Sample'])}\n${drawing}`], image });

  expect(await check('output.pdf', copy)).toStrictEqual([
    'name: alex',
    'name: sample',
    'name: alex sample',
    'picture: the same as in 2026/Sample Garden Services.pdf',
  ]);
});

it('finds a picture as a file and inside JSON', async () => {
  const leak = 'picture: the same as in 2026/Sample Garden Services.pdf';

  expect(await check('logo.png', makePng())).toContain(leak);
  expect(await check('input.json', `"data:image/png;base64,${makePng().toString('base64')}"`)).toStrictEqual([leak]);
});

it('finds the font files of an original', async () => {
  const sample = '../../../../libs/generator/templates/invoice/wise-web/0001/samples/required-only/output.pdf';
  const bytes = readFileSync(path.join(import.meta.dirname, sample));
  const { fonts } = await readRecord('sample.pdf', bytes);
  const allowed = { texts: [], files: new Set<string>() };

  const leaks = await checkPrivacy([{ file: 'x.pdf', bytes }], [{ ...original, texts: [], fonts }], allowed);

  expect(leaks.filter(({ kind }) => kind === 'font')).toMatchObject([
    { found: 'Arimo-Bold' },
    { found: 'Arimo-Regular' },
  ]);
});

it('finds a copy of a whole original', async () => {
  expect(await check('sample.pdf', originalPdf)).toStrictEqual(['copy: the whole file is an original']);
});

it.each([
  ['font.woff2', 'wOF2\0'],
  ['broken.pdf', '%PDF-1.7'],
  ['broken.png', 'no picture'],
])('stops at %s until it is allowed', async (file, bytes) => {
  const hash = hashBytes(Buffer.from(bytes));

  expect(await check(file, bytes)).toStrictEqual([
    `cannot be checked: look at its origin and licence, then allow ${hash}`,
  ]);
  expect(await check(file, bytes, [], [hash])).toStrictEqual([]);
});

it('ignores a broken picture inside a text', async () => {
  expect(await check('test.ts', 'data:image/png;base64,AAAA')).toStrictEqual([]);
});
