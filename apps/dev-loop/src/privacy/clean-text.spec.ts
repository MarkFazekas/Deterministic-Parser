import { expect, it } from 'vitest';

import { cleanText } from './clean-text.ts';

it.each([
  [String.raw`M\u00e1ria\n`, 'Maria '],
  ['M&#225;ria&nbsp;&#xe1;', 'Maria a'],
  ['M%C3%A1ria%20K', 'Maria K'],
  ['100%FF', '100 '],
  ['<tr><td class="x">A</td></TR>', ' >  class="x">A > >'],
  ['<table@example.com> <title-x>', '<table@example.com> <title-x>'],
  [`"sha512-${'aB1+'.repeat(20)}=="`, '" "'],
  [String.raw`\u{e1}&#38;`, 'a&'],
  ['&#999999;', String.fromCodePoint(999_999)],
  [String.raw`\u{fffff}`, String.fromCodePoint(0xf_ff_ff)],
])('reads %s', (written, text) => {
  expect(cleanText(written)).toBe(text);
});
