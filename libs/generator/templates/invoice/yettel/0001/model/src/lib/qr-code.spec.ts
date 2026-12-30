import { expect, it } from 'vitest';

import { drawQrCode, qrText } from './qr-code';

it.each(['', 'https://pay.example.com/270014', '~'.repeat(154)])('draws %j with 45 modules in a row', (text) => {
  expect(qrText.test(text)).toBe(true);
  expect(drawQrCode(text).size).toBe(45);
});

it('starts and ends its first row with the marks in the corners', () => {
  const { path } = drawQrCode('270014');

  expect(path).toMatch(/^M0 0h7v1h-7z/);
  expect(path).toContain('M38 0h7v1h-7zM0 1h1v1h-1zM6 1h1v1h-1z');
});

it.each(['~'.repeat(155), 'Zoë', 'two\nlines'])('has no room for %j', (text) => {
  expect(qrText.test(text)).toBe(false);
});
