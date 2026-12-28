import { expect, it } from 'vitest';

import type { Glyph } from './page-content.ts';
import { joinGlyphs } from './text-lines.ts';

/** Characters of 5 points each, the first at x, all in one style. */
function type(text: string, x: number, style: Partial<Glyph> = {}): Glyph[] {
  return Array.from(text, (character, index) => ({
    text: character,
    x: x + index * 5,
    y: 20,
    width: 5,
    size: 10,
    angle: 0,
    font: 'Test',
    color: '#000000',
    ...style,
  }));
}

function join(...glyphs: Glyph[][]): string[] {
  return joinGlyphs(glyphs.flat()).map(({ text }) => text);
}

it('joins characters and keeps the spaces between words', () => {
  expect(joinGlyphs(type(' Two words ', 0))).toMatchObject([{ text: 'Two words', x: 5, width: 45 }]);
});

it('reads a gap without a character as a space, and a wide one as the end', () => {
  expect(join(type('one', 0), type('two', 18), type('three', 60))).toStrictEqual(['one two', 'three']);
});

it.each([{ font: 'Other' }, { color: '#ff0000' }, { size: 8 }, { y: 32 }])('starts a new text with %o', (style) => {
  expect(join(type('one', 0), type('two', 15, style))).toStrictEqual(['one', 'two']);
});
