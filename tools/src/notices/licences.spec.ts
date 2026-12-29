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
    ['Licensed under the GNU General Public License v3 or later.', ['GPL']],
    ['licensed under the terms of the GNU LGPL', ['LGPL']],
    ['licensed under AGPLv3', ['AGPL']],
    ['# SPDX-License-Identifier: GPL-3.0-or-later\n# by A', ['GPL-3.0-or-later']],
    ['/* SPDX-License-Identifier: MIT OR GPL-2.0-only */', ['(MIT OR GPL-2.0-only)']],
    ['Server Side Public License', ['SSPL']],
    ['Eclipse Public License - v 2.0', ['EPL']],
    ['Business Source License 1.1', ['BUSL']],
    ['For non-commercial use only.', ['LicenseRef-NonCommercial']],
    // What the licence of Python says about other software.
    ['Python was previously distributed under the GNU General Public License (GPL)', []],
    ['combine it with Software that is licensed under the GPLv2 ("Combined Software")', []],
    ['software that is released under the GPL', []],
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

  it('does not lose a licence that is added to a text with an accepted one', () => {
    const texts = ['licensed under the GNU GPL', 'SPDX-License-Identifier: GPL-3.0-only', 'Business Source License'];

    for (const text of texts) {
      expect(isAccepted(recogniseLicences(`SIL Open Font License, Version 1.1\n${text}`).join(' AND '))).toBe(false);
    }
  });

  it('finds every licence of a text with several', () => {
    expect(recogniseLicences('SIL Open Font License Version 1.1\nGNU GENERAL PUBLIC LICENSE')).toStrictEqual([
      'GPL',
      'OFL-1.1',
    ]);
  });
});
