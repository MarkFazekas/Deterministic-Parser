// cspell:ignore Annot Annots xmpmeta -- names in a PDF

import { expect, it } from 'vitest';

import { makePdf, makePicture, makeStream, write } from '../testing/make-pdf.ts';
import { drawPages, readPdf } from './open-pdf.ts';
import type { PageContent } from './page-content.ts';
import { joinGlyphs } from './text-lines.ts';

async function readPage(
  instructions: string,
  parts: Partial<Parameters<typeof makePdf>[0]> = {},
): Promise<PageContent> {
  const { pages } = await readPdf(makePdf({ ...parts, pages: [instructions] }));
  return pages[0]!;
}

/** Text, left edge and baseline of each text, in whole points. */
async function readTexts(instructions: string): Promise<[string, number, number][]> {
  const { glyphs } = await readPage(instructions);
  return joinGlyphs(glyphs).map(({ text, x, y }) => [text, Math.round(x), Math.round(y)]);
}

async function readBoxes(instructions: string): Promise<string[]> {
  const { shapes } = await readPage(instructions);
  return shapes.map(({ kind, x, y, width, height, color }) => `${kind} ${[x, y, width, height].join(' ')} ${color}`);
}

it('reads the place, size, font and colour of a text', async () => {
  const { width, height, glyphs } = await readPage('1 0 0 rg BT /F2 12 Tf 20 70 Td (Hi) Tj ET');

  expect([width, height]).toStrictEqual([200, 100]);
  expect(glyphs[0]).toMatchObject({
    text: 'H',
    x: 20,
    y: 30,
    size: 12,
    angle: 0,
    font: 'Helvetica-Bold',
    color: '#ff0000',
  });
  // The letter is 722 thousandths of the type size wide.
  expect(glyphs[1]?.x).toBeCloseTo(20 + 12 * 0.722);
});

it('follows every way to place a text', async () => {
  const instructions = `BT /F1 10 Tf 12 TL 1 0 0 1 10 80 Tm (one) Tj T* (two) Tj
    20 -10 TD (three) Tj T* (four) Tj 5 Ts (five) ' ET`;

  expect(await readTexts(instructions)).toStrictEqual([
    ['one', 10, 20],
    ['two', 10, 32],
    ['three', 30, 42],
    ['four', 30, 52],
    ['five', 30, 57],
  ]);
});

it('counts letter and word spacing, kerning and horizontal scale', async () => {
  const { glyphs } = await readPage('BT /F1 10 Tf 2 Tc 3 Tw 50 Tz 0 50 Td [(a ) -1000 (b)] TJ ET');

  // Half of: a 5.56 and a space 2.78, twice the letter spacing 2, the word spacing 3, and the gap of 10.
  expect(glyphs.at(-1)?.x).toBeCloseTo((5.56 + 2.78 + 4 + 3 + 10) / 2);
});

it('leaves out text that is not drawn', async () => {
  expect(await readTexts('BT /F1 10 Tf 3 Tr 10 50 Td (hidden) Tj ET')).toStrictEqual([]);
});

it('reads turned text', async () => {
  const { glyphs } = await readPage('BT /F1 10 Tf 0 1 -1 0 50 20 Tm (Up now) Tj ET');

  expect(joinGlyphs(glyphs)).toMatchObject([{ text: 'Up now', angle: -90, x: 50, y: 80 }]);
});

it('takes the font and the line width from a graphics state', async () => {
  const { glyphs, shapes } = await readPage('/Gs gs BT 10 50 Td (x) Tj ET 10 20 m 60 20 l S');

  expect(glyphs[0]).toMatchObject({ font: 'Helvetica-Bold', size: 20 });
  expect(shapes[0]).toMatchObject({ x: 8, y: 78, height: 4 });
});

it('reads fills and lines, but no path that only clips', async () => {
  const instructions = `0 0 1 rg 10 10 30 20 re f 0 1 0 RG 2 w 0 50 m 100 50 l S
    q 2 0 0 2 0 0 cm 5 5 10 10 re B Q 0 0 9 9 re W n`;

  expect(await readBoxes(instructions)).toStrictEqual([
    'fill 10 70 30 20 #0000ff',
    'line -1 49 102 2 #00ff00',
    'fill 10 70 20 20 #0000ff',
    'line 8 68 24 24 #00ff00',
  ]);
});

it('survives a state that was never saved and a path without points', async () => {
  expect(await readBoxes('Q Q f 10 10 30 20 re f')).toStrictEqual(['fill 10 70 30 20 #000000']);
});

it('says pattern for a colour that is none', async () => {
  const { shapes } = await readPage('/Pattern cs /P1 scn /Pattern CS /P1 SCN 10 10 30 20 re B', {
    resources: '/Pattern << /P1 10 0 R >>',
    objects: [
      '<< /PatternType 2 /Shading << /ShadingType 2 /ColorSpace /DeviceGray /Coords [0 0 9 9] ' +
        '/Function << /FunctionType 2 /Domain [0 1] /N 1 >> >> >>',
    ],
  });

  expect(shapes.map(({ color }) => color)).toStrictEqual(['pattern', 'pattern']);
});

it('reads the content of forms, groups and annotations in their place', async () => {
  const group = '/Group << /S /Transparency /I true >>';
  const { shapes } = await readPage('/Fm Do', {
    objects: [makeStream(`/Type /XObject /Subtype /Form /BBox [0 0 20 10] ${group}`, '0 0 20 10 re f')],
    pageEntries: '/Annots [<< /Type /Annot /Subtype /Stamp /F 4 /Rect [100 50 120 60] /AP << /N 10 0 R >> >>]',
  });

  expect(shapes).toMatchObject([
    { x: 10, y: 85, width: 5 },
    { x: 100, y: 40, width: 20 },
  ]);
});

it('recognises images and gives the place of a mask', async () => {
  const { images } = await readPage(
    'q 40 0 0 20 10 30 cm /Im Do Q q 5 0 0 5 0 0 cm /Mask Do Q BI /W 1 /H 1 /CS /RGB /BPC 8 ID abc EI',
    {
      image: makePicture(90, 80),
    },
  );

  expect(images).toMatchObject([{ x: 10, y: 50, width: 40, height: 20 }, { width: 5 }, { width: 1 }]);
  expect(images[0]?.fingerprint?.look).toHaveLength(64);
  expect(images[1]).not.toHaveProperty('fingerprint');
});

it('reads properties, fonts and the number of pages, but only the wanted pages', async () => {
  const pdf = makePdf({ pages: [write([10, 50, 'A']), write([10, 50, 'B'])], properties: '/Producer (Test program)' });

  const { pageCount, pages, fonts, metadata, attachments } = await readPdf(pdf, 1);

  expect(pageCount).toBe(2);
  expect(pages).toHaveLength(1);
  expect(fonts).toStrictEqual([{ name: 'Helvetica', file: '' }]);
  expect(metadata).toMatchObject({ Producer: 'Test program' });
  expect(attachments).toStrictEqual([]);
});

it('reads the XMP properties and the names of attached files', async () => {
  const xmp =
    '<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description><pdf:Keywords>Garden</pdf:Keywords></rdf:Description></rdf:RDF></x:xmpmeta>';
  const pdf = makePdf({
    pages: [''],
    catalogEntries: '/Metadata 10 0 R /Names << /EmbeddedFiles << /Names [(a) 11 0 R] >> >>',
    objects: [
      makeStream('/Type /Metadata /Subtype /XML', xmp),
      '<< /Type /Filespec /F (data.xml) /EF << /F 12 0 R >> >>',
      makeStream('/Type /EmbeddedFile', '<a/>'),
    ],
  });

  expect(await readPdf(pdf)).toMatchObject({ metadata: { 'pdf:keywords': 'Garden' }, attachments: ['data.xml'] });
});

function makeLink(address: string): string {
  return `<< /Type /Annot /Subtype /Link /Rect [0 0 9 9] /A << /S /URI /URI (${address}) >> >>`;
}

it('reads the targets of links, also those that no browser opens', async () => {
  const plain = '<< /Type /Annot /Subtype /Link /Rect [0 0 9 9] >>';
  const pdf = makePdf({
    pages: [''],
    pageEntries: `/Annots [${makeLink('https://a.example.com/')} ${makeLink('x:secret')} ${plain}]`,
  });

  const { links } = await readPdf(pdf);

  expect(links).toStrictEqual(['https://a.example.com/', 'x:secret']);
});

it('draws a page', async () => {
  const [page] = await drawPages(makePdf({ pages: ['1 0 0 rg 0 0 200 100 re f'], paper: [75, 75] }), 1);

  expect(page).toMatchObject({ width: 100, height: 100 });
  expect(page?.data.slice(0, 4)).toStrictEqual(Uint8ClampedArray.of(255, 0, 0, 255));
  expect(Buffer.from(page?.png ?? []).toString('latin1', 1, 4)).toBe('PNG');
});

it('draws the lines, fills and pictures of a page without its texts', async () => {
  const fill = '1 0 0 rg 0 0 9 9 re f';
  const [withText, withoutText] = [
    await drawPages(makePdf({ pages: [`${fill} ${write([10, 50, 'Text'])}`] }), 1),
    await drawPages(makePdf({ pages: [fill] }), 1),
  ];

  expect(withText[0]?.shapes.data).toStrictEqual(withoutText[0]?.data);
  expect(withText[0]?.data).not.toStrictEqual(withoutText[0]?.data);
});

it('says why a damaged file cannot be read', async () => {
  await expect(readPdf(Buffer.from('%PDF-1.7 broken'))).rejects.toThrow('Invalid PDF');
});
