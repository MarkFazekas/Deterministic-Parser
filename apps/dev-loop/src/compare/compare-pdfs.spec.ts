import { expect, it } from 'vitest';

import { readPdf } from '../pdf/open-pdf.ts';
import { makePdf, write } from '../testing/make-pdf.ts';
import { comparePdfs } from './compare-pdfs.ts';

const page = write([10, 80, 'Total'], [10, 60, 'Garden bench']);

async function compare(
  ours: string | string[],
  paper: [number, number] = [200, 100],
  original: string | string[] = page,
): Promise<string[]> {
  const pdfs = [makePdf({ pages: [original].flat() }), makePdf({ pages: [ours].flat(), paper })];
  const [left, right] = await Promise.all(pdfs.map(async (pdf) => readPdf(pdf)));
  return comparePdfs(left!, right!).map(
    (difference) => `${String(difference.page)} ${difference.kind}: ${difference.message}`,
  );
}

it('accepts differences within the limits and another order of painting', async () => {
  expect(await compare(write([11, 59, 'Garden bench', 10.2], [10, 80, 'Total']))).toStrictEqual([]);
  expect(await compare(`0.02 g ${page}`)).toStrictEqual([]);
});

it.each([
  [
    'a moved text',
    write([10, 80, 'Total'], [14, 60, 'Garden bench']),
    'position: moved by 4, 0: "Garden bench" at 10, 40',
  ],
  [
    'another colour',
    page.replace('BT', '1 0 0 rg BT').replace('ET', 'ET 0 g'),
    'colour: #000000 became #ff0000: "Total" at 10, 20',
  ],
  ['another type size', page.replace('/F1 10', '/F1 10.4'), 'size: 10 became 10.4: "Total" at 10, 20'],
  [
    'letters of another width',
    page.replace('/F1 10', '120 Tz /F1 10').replace('ET', '100 Tz ET'),
    'width: 22.2 became 26.7: "Total" at 10, 20',
  ],
])('reports %s', async (_, ours, difference) => {
  expect(await compare(ours)).toStrictEqual([`1 ${difference}`]);
});

it.each([
  ['a wrong word', page.replace('Total', 'Sum'), '"Total" at 10, 20 became "Sum"'],
  [
    'swapped digits',
    page.replace('Garden bench', '4321'),
    '"1234" at 10, 40 became "4321"',
    page.replace('Garden bench', '1234'),
  ],
  [
    'another number in a column',
    write([20, 50, '56.00']),
    '"1,256.00" at 5, 50 became "56.00"',
    write([5, 50, '1,256.00']),
  ],
  ['a missing text', write([10, 80, 'Total']), 'only in the original: "Garden bench" at 10, 40'],
  ['an extra text', `${page} ${write([90, 20, 'More'])}`, 'only in ours: "More" at 90, 80'],
])('names %s', async (_, ours, message, original = page) => {
  expect(await compare(ours, undefined, original)).toStrictEqual([`1 text: ${message}`]);
});

it('tells another line break', async () => {
  expect(await compare(write([10, 80, 'Total'], [10, 60, 'Garden'], [10, 48, 'bench']))).toStrictEqual([
    '1 line break: only in the original: "Garden bench" at 10, 40',
    '1 line break: only in ours: "Garden" at 10, 40',
    '1 line break: only in ours: "bench" at 10, 52',
  ]);
});

it('pairs a repeated text with the nearest one', async () => {
  const zeros = write([10, 80, '0'], [10, 60, '0']);

  expect(await compare(write([10, 60, '0'], [10, 80, '0']), undefined, zeros)).toStrictEqual([]);
});

it('reports another paper and page count', async () => {
  expect(await compare([page, page], [210, 100])).toStrictEqual([
    'undefined page count: 1 became 2',
    '1 paper: 200 x 100 became 210 x 100',
  ]);
  expect(await compare(page, [200, 100], [page, page])).toStrictEqual(['undefined page count: 2 became 1']);
});
