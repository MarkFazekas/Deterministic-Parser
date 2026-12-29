// cspell:ignore Annot Annots alexsample -- names in a PDF, and an invented name in an address

import { readFileSync } from 'node:fs';
import path from 'node:path';

import { createCanvas } from '@napi-rs/canvas';
import { expect, it } from 'vitest';

import { readRecord } from '../inventory/document-record.ts';
import { hashBytes } from '../pdf/fingerprint.ts';
import { makePdf, makePicture, makeStream, write } from '../testing/make-pdf.ts';
import { checkPrivacy, type PrivacyReport } from './check-privacy.ts';

const image = makePicture(90, 80);
const drawing = 'q 40 0 0 20 10 30 cm /Im Do Q';
const link =
  '/Annots [<< /Type /Annot /Subtype /Link /Rect [0 0 9 9] /A << /S /URI /URI (https://secret-shop.example.com/a) >> >>]';
const pictureLeak = 'picture: the same as in 2026/Sample Garden Services.pdf';
const originalPdf = makePdf({
  pages: [
    `${write([10, 80, 'Invoice Number 7654321'], [10, 60, 'Alex Sample'], [10, 20, 'Kim Li'], [100, 20, 'Daisy Baker'], [100, 60, 'repair@windmill.example'], [10, 40, 'Repair of the blue garden bench'])}\n${drawing}`,
  ],
  properties: '/Author (Morgan Placeholder)',
  image,
  pageEntries: link,
});
const original = await readRecord('2026/Sample Garden Services.pdf', originalPdf);

async function report(
  file: string,
  bytes: string | Uint8Array,
  allowed: string[] = [],
  files: string[] = [],
): Promise<PrivacyReport> {
  const pushed = [{ file, bytes: Buffer.from(bytes) }];
  return checkPrivacy(pushed, [original], {
    texts: ['Invoice Number', ...allowed],
    lists: [],
    files: new Set(files),
  });
}

async function check(...args: Parameters<typeof report>): Promise<string[]> {
  const { leaks } = await report(...args);
  return leaks.map(({ kind, found }) => `${kind}: ${found}`);
}

function encodePicture(type: 'image/png' | 'image/webp'): Buffer {
  const canvas = createCanvas(image.width, image.height);
  const context = canvas.getContext('2d');
  const pixels = context.createImageData(image.width, image.height);
  pixels.data.set(
    pixels.data.map((_, index) => (index % 4 === 3 ? 255 : (image.data[Math.floor(index / 4) * 3 + (index % 4)] ?? 0))),
  );
  context.putImageData(pixels, 0, 0);
  return type === 'image/png' ? canvas.toBuffer(type) : canvas.toBuffer(type, 100);
}

it('passes invented data and allowed labels', async () => {
  expect(await check('input.json', '{ "label": "Invoice Number", "seller": "Brightwater Widgets" }')).toStrictEqual([]);
});

it('passes a common word alone in small letters', async () => {
  expect(await check('src/repair.ts', 'repair(garden); // how to repair a bench')).toStrictEqual([]);
});

it.each([
  ['a common word with a capital', 'Repair it, then repair more', ['name: repair']],
  ['a name that is also a word', 'the baker', ['name: baker']],
  ['a name of two words in small letters', 'files/daisy-baker/', ['name: daisy', 'name: baker', 'name: daisy baker']],
  ['such a name in two fields', '{ "first": "daisy",\n  "last": "baker" }', ['name: daisy baker']],
  ['an address in a file name', 'files/repair-windmill-example.json', ['name: repair windmill']],
  ['a name beside a common word', 'garden services', ['name: garden services']],
])('still finds %s', async (_, text, leaks) => {
  expect(await check('notes.md', text)).toStrictEqual(expect.arrayContaining(leaks));
});

it.each([
  ['a number', 'no. 765-4321', 'code: 7654321'],
  ['a number in HTML', '<td class="x">7654321</td>', 'code: 7654321'],
  ['a number in code', "format('7654321')", 'code: 7654321'],
  ['a name', 'by alex: ALEX', 'name: alex'],
  ['a name in small letters', 'files/alex-sample/', 'name: alex sample'],
  ['a name in two fields', '{ "firstName": "Kim",\n  "lastName": "Li" }', 'name: kim li'],
  ['a name in an address', 'https://alexsample.example.com', 'name: alexsample'],
  ['a description', 'Repair of the BLUE bench', 'phrase: repair of the blue'],
  ['a property', 'Morgan', 'name: morgan'],
  ['a part of a file name', 'Garden Services', 'name: garden services'],
  ['the target of a link', 'see secret-shop.example.com', 'address: secret-shop.example.com'],
  ['a text with escaped line breaks', String.raw`x\nPlaceholder`, 'name: placeholder'],
  ['a text inside of a data URL', `data:text/plain;base64,${btoa('for alex')}`, 'name: alex'],
])('finds %s of an original', async (_, text, leak) => {
  expect(await check('notes.md', text)).toContain(leak);
});

it('allows the list of a template for its files and for those of no template', async () => {
  const folder = 'libs/generator/templates/invoice';
  const files = [`${folder}/acme/0001/a.ts`, `${folder}/acme/0002/a.ts`, `${folder}/other/0001/a.ts`, 'tsconfig.json'];
  const pushed = files.map((file) => ({ file, bytes: Buffer.from('for Alex, Morgan') }));
  const lists = [
    { file: `${folder}/acme/0001/allowed.txt`, lines: ['Alex'] },
    { file: 'apps/dev-loop/allowed.txt', lines: ['Morgan'] },
  ];

  const { leaks } = await checkPrivacy(pushed, [original], { texts: ['invoice'], lists, files: new Set() });

  expect(leaks.map(({ file, found }) => [file, found])).toStrictEqual([
    [files[1], 'alex'],
    [files[2], 'alex'],
  ]);
});

it('allows what the public texts and the counting list have, also a phrase from one into the other', async () => {
  const lists = [{ file: 'apps/dev-loop/allowed.txt', lines: ['the blue garden', '7654321'] }];
  const pushed = [
    { file: 'notes.md', bytes: Buffer.from('7654321\nMorgan\nPlaceholder\nrepair of the blue garden bench') },
  ];

  const { leaks } = await checkPrivacy(pushed, [original], { texts: ['Morgan', 'repair of'], lists, files: new Set() });

  expect(leaks.map(({ kind, found }) => `${kind}: ${found}`)).toStrictEqual([
    'phrase: the blue garden bench',
    'name: placeholder',
    'name: morgan placeholder',
  ]);
});

it('reads PDFs, with their texts, pictures and links', async () => {
  const copy = makePdf({ pages: [`${write([20, 20, 'Alex Sample'])}\n${drawing}`], image, pageEntries: link });

  expect(await check('output.pdf', copy)).toStrictEqual(
    expect.arrayContaining(['address: secret-shop.example.com', 'name: alex sample', pictureLeak]),
  );
});

it('checks the same PDF under two names', async () => {
  const bytes = makePdf({ pages: [write([20, 20, 'Alex Sample'])] });
  const pushed = ['a.pdf', 'b.pdf'].map((file) => ({ file, bytes }));

  const { leaks } = await checkPrivacy(pushed, [original], { texts: [], lists: [], files: new Set() });

  expect(leaks.filter(({ found }) => found === 'alex sample').map(({ file }) => file)).toStrictEqual([
    'a.pdf',
    'b.pdf',
  ]);
});

it('finds a picture as a file and inside JSON', async () => {
  expect(await check('logo.png', encodePicture('image/png'))).toContain(pictureLeak);

  for (const type of ['image/png', 'image/webp'] as const) {
    const input = `"data:${type};base64,${encodePicture(type).toString('base64')}"`;

    expect(await check('input.json', input)).toStrictEqual([pictureLeak]);
  }
});

it('names every file with a picture, because its text is not checked', async () => {
  const { pictures: none } = await report('notes.md', 'no picture');
  const { pictures } = await report(
    'input.json',
    `"data:image/webp;base64,${encodePicture('image/webp').toString('base64')}"`,
  );

  expect(pictures).toStrictEqual(['input.json']);
  expect(none).toStrictEqual([]);
});

it('finds the font files of an original', async () => {
  const sample = '../../../../libs/generator/templates/invoice/wise-web/0001/samples/required-only/output.pdf';
  const bytes = readFileSync(path.join(import.meta.dirname, sample));
  const { fonts } = await readRecord('sample.pdf', bytes);
  const allowed = { texts: [], lists: [], files: new Set<string>() };

  const { leaks } = await checkPrivacy([{ file: 'x.pdf', bytes }], [{ ...original, texts: [], fonts }], allowed);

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

it('ignores a tiny broken picture inside a text, but not a larger one or a font', async () => {
  expect(await check('test.ts', 'data:image/png;base64,AAAA')).toStrictEqual([]);
  expect(await check('test.ts', `data:image/avif;base64,${'aaaa'.repeat(99)}`)).toHaveLength(1);
  expect(await check('test.ts', 'data:font/woff2;'.concat('base64,AAAA'))).toHaveLength(1);
});

it('stops at a PDF with an attached file, which nobody reads', async () => {
  const pdf = makePdf({
    pages: [write([10, 50, 'x'])],
    catalogEntries: '/Names << /EmbeddedFiles << /Names [(a) 10 0 R] >> >>',
    objects: ['<< /Type /Filespec /F (a.xml) /EF << /F 11 0 R >> >>', makeStream('/Type /EmbeddedFile', '<a/>')],
  });

  expect(await check('x.pdf', pdf)).toStrictEqual([expect.stringMatching(/^cannot be checked/)]);
});
