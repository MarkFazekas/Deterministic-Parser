import { describe, expect, it } from 'vitest';

import { isAccepted, recogniseLicences } from './licences.ts';

describe('isAccepted', () => {
  it.each([
    'MIT',
    'GPL-3.0-only OR MIT',
    'MIT OR GPL-3.0-only',
    'MIT AND Apache-2.0',
    '(MIT OR GPL-3.0-only) AND Unicode-3.0',
    'GPL-2.0-only AND MIT OR ISC',
    'Apache-2.0 WITH LLVM-exception',
  ])('accepts %s', (expression) => {
    expect(isAccepted(expression)).toBe(true);
  });

  it.each([
    '',
    'GPL-3.0-only',
    'MIT AND GPL-3.0-only',
    'GPL-3.0-only AND MIT',
    'MIT AND (LGPL-2.1-only OR AGPL-3.0-only)',
    'GPL-3.0-only WITH GCC-exception-3.1',
    'BSD-3-Clause, Apache-2.0, dependency licenses',
    'MIT OR',
    'MIT MIT',
    '(MIT',
    'SEE LICENSE IN LICENSE',
  ])('refuses "%s"', (expression) => {
    expect(isAccepted(expression)).toBe(false);
  });
});

describe('recogniseLicences', () => {
  it('finds a text that is broken over the lines of a comment', () => {
    expect(recogniseLicences('// SIL Open Font\n// License, Version 1.1')).toStrictEqual(['OFL-1.1']);
  });

  it.each([
    ['GNU GENERAL PUBLIC LICENSE\nVersion 3', ['GPL']],
    ['under the terms of the GNU Lesser General Public License', ['LGPL']],
    ['GNU AFFERO GENERAL PUBLIC LICENSE', ['AGPL']],
    ['All rights reserved.', []],
  ])('reads "%s" as %j', (text, licences) => {
    expect(recogniseLicences(text)).toStrictEqual(licences);
  });

  it('tells the two BSD licences and the two short ones of ISC apart', () => {
    const bsd = 'Redistribution and use in source and binary forms are permitted.';
    const isc = 'Use it for any purpose with or without fee is hereby granted';

    expect(recogniseLicences(bsd)).toStrictEqual(['BSD-2-Clause']);
    expect(recogniseLicences(`${bsd} Not to endorse or promote products.`)).toStrictEqual(['BSD-3-Clause']);
    expect(recogniseLicences(`${isc}. As is.`)).toStrictEqual(['0BSD']);
    expect(recogniseLicences(`${isc}, provided that it stays.`)).toStrictEqual(['ISC']);
  });

  it('finds every licence of a text with several', () => {
    expect(recogniseLicences('SIL Open Font License Version 1.1\nGNU GENERAL PUBLIC LICENSE')).toStrictEqual([
      'GPL',
      'OFL-1.1',
    ]);
  });
});
