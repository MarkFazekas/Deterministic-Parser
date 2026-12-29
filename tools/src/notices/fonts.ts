import { globSync, readFileSync } from 'node:fs';
import path from 'node:path';

import { normaliseLicence } from './licences.ts';
import { isLicenceFile, readNotice, type Shipped } from './shipped.ts';

/** Reads the fonts below a folder. Each has its licence file beside it. */
export function readFonts(root: string): Shipped[] {
  const files = globSync('**/*.woff2', { cwd: root, exclude: ['**/node_modules'] });
  const folders = [...new Set(files.map((file) => path.dirname(file)))];
  return folders
    .toSorted((left, right) => left.localeCompare(right))
    .map((folder) => {
      const parts = globSync('*', { cwd: path.join(root, folder) })
        .filter((file) => isLicenceFile(file))
        .flatMap((file) => readNotice(file, readFileSync(path.join(root, folder, file), 'utf8')));
      return { name: folder, version: '', licence: parts.map(({ licence }) => licence).join(' AND '), parts };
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
