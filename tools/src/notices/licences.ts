/** The licences that a shipped package may have. The owner decides about any other. */
const accepted: ReadonlySet<string> = new Set([
  '0BSD',
  'Adobe-Glyph',
  'Apache-2.0',
  'APAFML',
  'Bitstream-Vera',
  'BlueOak-1.0.0',
  'BSD-2-Clause',
  'BSD-3-Clause',
  'BSL-1.0',
  'FTL',
  'IJG',
  'ISC',
  'libpng-2.0',
  'libtiff',
  'LicenseRef-AGG-2.3',
  'MIT',
  'MIT-0',
  'MIT-CMU',
  'MIT-Modern-Variant',
  'MIT-open-group',
  'OFL-1.1',
  'PSF-2.0',
  'Unicode-3.0',
  'Unicode-DFS-2016',
  'X11',
  'Zlib',
]);

/** Names of licences that packages use instead of the identifiers of SPDX. */
const otherNames: Readonly<Record<string, string>> = {
  'MIT License': 'MIT',
  'SIL Open Font License 1.1': 'OFL-1.1',
};

/** Phrases that only the text of one licence contains, once every space, line break and comment sign is one space. */
const phrases: readonly (readonly [licence: string, phrase: RegExp])[] = [
  // The exception of LLVM speaks of other software "licensed under the GPLv2", which it calls "Combined Software".
  ['AGPL', /(?:licensed|licenced) under (?:the )?(?:terms of (?:the )?)?(?:GNU )?(?:Affero General Public|AGPL)/i],
  [
    'LGPL',
    /(?:licensed|licenced) under (?:the )?(?:terms of (?:the )?)?(?:GNU )?(?:(?:Lesser|Library) General Public|LGPL)/i,
  ],
  [
    'GPL',
    /(?:licensed|licenced) under (?:the )?(?:terms of (?:the )?)?(?:GNU )?(?:General Public|GPL(?!v2 \("Combined Software"))/i,
  ],
  ['SSPL', /Server Side Public License/i],
  ['EPL', /Eclipse Public License/i],
  ['BUSL', /Business Source License/i],
  ['LicenseRef-NonCommercial', /non-?commercial (?:use|purposes?)/i],
  ['AGPL', /GNU AFFERO GENERAL PUBLIC LICENSE|terms of the GNU Affero General Public License/],
  ['LGPL', /GNU (?:LESSER|LIBRARY) GENERAL PUBLIC LICENSE|terms of the GNU (?:Lesser|Library) General Public License/],
  ['GPL', /GNU GENERAL PUBLIC LICENSE|terms of the GNU General Public License/],
  ['MPL', /Mozilla Public License/i],
  ['CC', /Creative Commons/i],
  ['Apache-2.0', /Apache License,? Version 2\.0|Apache-2\.0/i],
  ['Bitstream-Vera', /Bitstream Vera Fonts Copyright/],
  ['BlueOak-1.0.0', /Blue Oak Model License/],
  ['BSL-1.0', /Boost Software License - Version 1\.0/],
  ['FTL', /The FreeType Project LICENSE/],
  ['IJG', /Independent JPEG Group's/],
  ['libpng-2.0', /PNG Reference Library License version 2/],
  ['libtiff', /Permission to use, copy, modify, distribute, and sell this software and its documentation/],
  ['LicenseRef-AGG-2.3', /Permission to copy, use, modify, sell and distribute this software is granted/],
  ['MIT-CMU', /Permission to use, copy, modify,? and distribute this software and its (?:associated )?documentation/],
  ['MIT-Modern-Variant', /Permission is hereby granted, without written agreement/],
  ['MIT-0', /MIT No Attribution/],
  ['MIT', /free of charge, to any person obtaining a copy of this software.{1,900}The above copyright notice/i],
  ['OFL-1.1', /SIL Open Font License,? Version 1\.1/i],
  ['PSF-2.0', /PYTHON SOFTWARE FOUNDATION LICENSE VERSION 2/],
  ['Unicode-3.0', /UNICODE LICENSE V3/],
  ['Zlib', /provided 'as-is', without any express or implied warranty/i],
  ['0BSD', /for any purpose with or without fee is hereby granted\. /],
  ['ISC', /for any purpose with or without fee is hereby granted, provided that/],
  ['BSD-3-Clause', /Redistribution and use in source and binary forms.{1,1500}to endorse or promote products/],
];

/** Finds the licences whose text is part of a notice; empty if none is known. */
export function recogniseLicences(notice: string): string[] {
  const text = notice.replaceAll(/[\s/*#]+/g, ' ').replaceAll(/[‘’`]/g, "'");
  const found = phrases.filter(([, phrase]) => phrase.test(text)).map(([licence]) => licence);
  const isShortBsd =
    text.includes('Redistribution and use in source and binary forms') && !found.includes('BSD-3-Clause');
  const named = Array.from(notice.matchAll(/SPDX-License-Identifier:\s*(\w[\w.+() -]*\w\)?)/g), ([, name = '']) =>
    name.includes(' ') ? `(${name})` : name,
  );
  return [...new Set([...found, ...(isShortBsd ? ['BSD-2-Clause'] : []), ...named])];
}

/** Gives the SPDX identifier for another name of a licence, and anything else unchanged. */
export function normaliseLicence(name: string): string {
  return otherNames[name] ?? name;
}

/** Tells whether an SPDX expression can be met with accepted licences only. Of an `OR`, one side is enough. */
export function isAccepted(expression: string): boolean {
  // An exception after `WITH` only adds permissions, so the licence before it decides.
  const tokens = expression.replaceAll(/ WITH [\w.-]+/g, '').match(/[()]|[^\s()]+/g) ?? [];
  let position = 0;

  function readLicence(): boolean {
    const token = tokens[position++];
    if (token !== '(') {
      return token !== undefined && accepted.has(token);
    }
    const isInsideAccepted = readAlternatives();
    return tokens[position++] === ')' && isInsideAccepted;
  }

  function readAll(): boolean {
    let isEveryAccepted = readLicence();
    while (tokens[position] === 'AND') {
      position++;
      isEveryAccepted = readLicence() && isEveryAccepted;
    }
    return isEveryAccepted;
  }

  function readAlternatives(): boolean {
    let isAnyAccepted = readAll();
    while (tokens[position] === 'OR') {
      position++;
      isAnyAccepted = readAll() || isAnyAccepted;
    }
    return isAnyAccepted;
  }

  const isMet = readAlternatives();
  return isMet && position === tokens.length;
}
