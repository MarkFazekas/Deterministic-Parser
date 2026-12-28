import { expect, it } from 'vitest';

import { makePdf, write } from '../testing/make-pdf.ts';
import { compareDocuments } from './compare-documents.ts';

const texts = write([10, 80, 'Total'], [10, 60, '$ 407.89']);
const line = '0.36 0.44 0.47 RG 0.7 w 10 50 m 190 50 l S';
const fill = '0.94 0.95 0.96 rg 0 0 200 40 re f 0 g';
const page = `${fill} ${line} ${texts}`;

async function compare(ours: string, original = page): Promise<string[]> {
  const { differences } = await compareDocuments(makePdf({ pages: [original] }), makePdf({ pages: [ours] }));
  return differences.map(({ kind, message }) => `${kind}: ${message}`);
}

it('accepts the same look made in another way', async () => {
  const sameLook = `${texts} 0.94 0.95 0.96 rg 0 0 101 40 re f 100 0 100 40.5 re f 0.37 0.44 0.47 rg 10 49.4 180 0.7 re f`;

  expect(await compare(page)).toStrictEqual([]);
  expect(await compare(sameLook)).toStrictEqual([]);
});

it.each([
  ['a missing line', page.replace(line, ''), 'another colour at 6, 48, 186 wide and 6 high'],
  ['a red line', page.replace('0.36 0.44 0.47', '1 0 0'), 'another colour at 6, 48, 186 wide and 6 high'],
  ['a short line', page.replace('190 50 l', '180 50 l'), 'another colour at 180, 48, 12 wide and 6 high'],
  ['a missing light fill', page.replace(fill, ''), 'another colour at 0, 60, 204 wide and 42 high'],
  ['a fill in another colour', page.replace('0.94', '0.88'), 'another colour at 0, 60, 204 wide and 42 high'],
])('finds %s', async (_, ours, message) => {
  expect(await compare(ours)).toStrictEqual([`look: ${message}`]);
});

it('finds a moved line in both places', async () => {
  expect(await compare(page.replaceAll(' 50 ', ' 46 '))).toStrictEqual([expect.stringMatching(/^look: .* 186 wide/)]);
});

it.each(['49.9', '50.1', '50.2', '50.3'])('accepts a thin line moved between the pixels to %s', async (y) => {
  const thin = page.replace('0.7 w', '0.57 w');

  expect(
    await compare(
      thin.replaceAll(' 50 ', () => ` ${y} `),
      thin,
    ),
  ).toStrictEqual([]);
});

it('finds a line below a text', async () => {
  expect(await compare(`${page} 10 58.5 m 50 58.5 l S`)).toStrictEqual([expect.stringMatching(/^look: /)]);
});

it('finds bold digits, although they are as wide as regular ones', async () => {
  const bold = page.replace(/\/F1(?= 10 Tf 10 60)/, '/F2');

  expect(await compare(bold)).toStrictEqual([expect.stringMatching(/^weight: 1[3-6]\d% of the ink: "\$ 407\.89"/)]);
  expect(await compare(page, bold)).toStrictEqual([expect.stringMatching(/^weight: [67]\d% of the ink/)]);
});

it('compares pages of different size, and only those that both have', async () => {
  const original = makePdf({ pages: [page, page] });
  const { differences, pictures } = await compareDocuments(original, makePdf({ pages: [page], paper: [200, 104] }));

  expect(differences.map(({ kind, page: number }) => [kind, number])).toContainEqual(['page count', undefined]);
  expect(differences.map(({ kind, page: number }) => [kind, number])).toContainEqual(['paper', 1]);
  // The PNG header holds the width: three pages of 800 pixels.
  expect(pictures.map((png) => Buffer.from(png).readUInt32BE(16))).toStrictEqual([2400]);
});
