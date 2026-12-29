import { globSync, readFileSync } from 'node:fs';
import path from 'node:path';

import { normaliseLicence } from './licences.ts';
import { isLicenceFile, readNotice, type Shipped } from './shipped.ts';

/** The name in the licence of a font. Changed files must not carry it, but the notice belongs to that font. */
function readFontName(licence: string): string | undefined {
  const [start = '', ...others] = licence.split(' Project Authors');
  // The names of the fonts from Bitstream are only in the text of their licence.
  return others.length > 0
    ? start.slice(start.lastIndexOf('The ') + 'The '.length)
    : /\b(\w+) changes are in public domain/.exec(licence)?.[1];
}

/**
 * Reads the fonts below a folder. Each has its licence file beside it. That file counts for every font in the folder:
 * the licence that a font file itself names is not read, so a font under another licence needs a folder of its own.
 */
export function readFonts(root: string): Shipped[] {
  const files = globSync('**/*.{woff2,woff,ttf,otf}', { cwd: root, exclude: ['**/node_modules'] });
  const folders = [...new Set(files.map((file) => path.dirname(file)))];
  return folders
    .toSorted((left, right) => left.localeCompare(right))
    .map((folder) => {
      const parts = globSync('*', { cwd: path.join(root, folder) })
        .filter((file) => isLicenceFile(file))
        .flatMap((file) => readNotice(file, readFileSync(path.join(root, folder, file), 'utf8')));
      // Without a licence, the place tells which font it is.
      const name = parts.map(({ text = '' }) => readFontName(text)).find((found) => found !== undefined) ?? folder;
      return { name, version: '', licence: parts.map(({ licence }) => licence).join(' AND '), parts };
    });
}

/** Reads the fonts whose outlines the parser knows. It holds only digests, so there is no licence file. */
export function readKnownOutlines(json: string): Shipped[] {
  const fonts = JSON.parse(json) as { name: string; version: string; address: string; licence: string }[];
  return fonts.map(({ name, version, address, licence }) => {
    const text = `The parser holds digests of outlines of this font, not the font itself. The font: ${address}`;
    const identifier = normaliseLicence(licence);
    return { name, version, licence: identifier, parts: [{ name: 'Source', licence: identifier, text }] };
  });
}
