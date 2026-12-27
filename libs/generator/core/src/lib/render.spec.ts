import { describe, expect, it } from 'vitest';

import { renderDocument } from './render';

function render(body: string, values: object = {}): string {
  return renderDocument({ body, styles: '', fonts: [] }, { title: '', values });
}

describe('mistakes in a template', () => {
  it.each([
    { mistake: 'an unknown value', body: '{{ missing }}', message: 'undefined variable: missing' },
    { mistake: 'an unknown filter', body: '{{ text | missing }}', message: 'undefined filter: missing' },
    { mistake: 'the raw filter', body: '{{ text | raw }}', message: 'undefined filter: raw' },
    { mistake: 'a file', body: '{% include "package.json" %}', message: 'ENOENT' },
  ])('$mistake fails', ({ body, message }) => {
    expect(() => render(body, { text: '<b>' })).toThrow(message);
  });
});

describe('bundled fonts only', () => {
  it('keeps the name of a font that stands in for no other', () => {
    const fonts = [{ family: 'Free', weight: 400, woff2: '' }] as const;

    expect(
      renderDocument({ body: '', styles: '', fonts }, { title: '', values: {} }, { bundledFontsOnly: true }),
    ).toContain('@font-face { font-family: "Free"');
  });
});
