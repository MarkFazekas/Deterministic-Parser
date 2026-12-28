import { expect, it } from 'vitest';

import { readPdf } from '../pdf/open-pdf.ts';
import { makePdf, write } from '../testing/make-pdf.ts';
import { describePdf } from './describe-pdf.ts';

it('lists everything on a page in short lines', async () => {
  const instructions = `${write([10, 80, 'Invoice', 12])}
    BT /F1 10 Tf 0 1 -1 0 50 20 Tm (Up) Tj ET 0 0 1 rg 10 10 30 20 re f q 20 0 0 20 100 50 cm /Im Do Q`;
  const pdf = await readPdf(makePdf({ pages: [instructions], properties: '/Producer (Test program)' }));

  const lines = describePdf({
    ...pdf,
    attachments: ['data.xml'],
    links: ['https://a.example.com/'],
    fonts: [...pdf.fonts, { name: '', file: 'hash' }],
  }).split('\n');

  expect(lines).toStrictEqual([
    '1 page(s), all lengths in points from the top left corner',
    'PDFFormatVersion: 1.7',
    'Producer: Test program',
    'attached file: data.xml',
    'link: https://a.example.com/',
    'font: Helvetica, not embedded',
    'font: without name',
    '',
    '## Page 1: 200 x 100',
    '',
    'x baseline width | size font colour | text',
    '10 20 38 | 12 Helvetica #000000 | Invoice',
    '50 80 12.8 | 10 Helvetica #000000 turned -90 | Up',
    '',
    'x y width height',
    '10 70 30 20 fill #0000ff',
    '100 30 20 20 image',
    '',
  ]);
});
