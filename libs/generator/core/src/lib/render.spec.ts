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

describe('the font source', () => {
  const fonts = [
    { family: 'Free', standsInFor: 'Protected', weight: 400, woff2: '' },
    { family: 'Free', standsInFor: 'Protected', weight: 700, woff2: '' },
    { family: 'Other', weight: 400, woff2: '' },
  ] as const;

  it.each([
    { fontSource: undefined, rules: ['"Free" 400 url', '"Free" 700 url', '"Other" 400 url'] },
    { fontSource: 'bundled', rules: ['"Protected" 400 url', '"Protected" 700 url', '"Other" 400 url'] },
    {
      fontSource: 'original',
      rules: [
        '"Protected" 400 local("Protected"), url',
        '"Protected" 700 local("Protected Bold"), url',
        '"Other" 400 url',
      ],
    },
  ] as const)('$fontSource decides what stands behind the name of a font', ({ fontSource, rules }) => {
    const options = fontSource && { fontSource };
    const html = renderDocument({ body: '', styles: '', fonts }, { title: '', values: {} }, options);
    const written = html.matchAll(/font-family: (.+?); font-weight: (.+?); src: (.*?url)/g);

    expect(Array.from(written, (parts) => parts.slice(1).join(' '))).toStrictEqual(rules);
  });
});
