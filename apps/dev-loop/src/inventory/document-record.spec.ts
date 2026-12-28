// cspell:ignore JFIF -- the start of a JPEG file

import { expect, it } from 'vitest';

import { makePdf, makePicture, write } from '../testing/make-pdf.ts';
import { readRecord } from './document-record.ts';

const sentence = 'Payment is due within fifteen days of the issue date.';

it('remembers the texts, the paper and the pictures of a PDF', async () => {
  const pdf = makePdf({
    pages: [`${write([10, 50, sentence])} /Im Do`, write([10, 50, sentence])],
    image: makePicture(9, 8),
  });

  const record = await readRecord('a.pdf', pdf);

  expect(record).toMatchObject({ file: 'a.pdf', pageCount: 2, paper: [200, 100], images: [{}] });
  expect(record).not.toHaveProperty('setAside');
  expect(record.texts).toStrictEqual([
    { page: 1, x: 10, y: 50, size: 10, text: sentence },
    { page: 2, x: 10, y: 50, size: 10, text: sentence },
  ]);
});

it.each([
  ['a scan', 'scan.pdf', makePdf({ pages: [write([10, 50, 'Scanned']), ''] }), 'no text, probably a scan'],
  [
    'a damaged file',
    'broken.pdf',
    Buffer.from('%PDF-1.7'),
    'cannot be read: InvalidPDFException: Invalid PDF structure.',
  ],
  ['a picture', 'photo.jpg', Buffer.from('JFIF'), 'not a PDF'],
])('sets %s aside with the reason', async (_, file, bytes, reason) => {
  expect(await readRecord(file, bytes)).toMatchObject({ file, setAside: reason });
});

it('keeps the words of a web page for the privacy check', async () => {
  const { texts } = await readRecord('order.html', Buffer.from('<p>Dear <b>Alex</b>,\n thank you</p>'));

  expect(texts.map(({ text }) => text)).toStrictEqual(['p', 'Dear', 'b', 'Alex', '/b', ',', 'thank you', '/p']);
});
