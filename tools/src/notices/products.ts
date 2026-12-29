import { globSync, readFileSync } from 'node:fs';
import path from 'node:path';

import { readFonts, readKnownOutlines } from './fonts.ts';
import { listBundledPackages, listLoadedPackages, readNpmPackage, readWithDependencies } from './npm-packages.ts';
import type { Product } from './page.ts';
import { readPythonPackages } from './python-packages.ts';
import { findProblems, nameOf, type Shipped } from './shipped.ts';

/** Reads what each product ships from the built apps, the installed packages and the fonts of the workspace. */
export function readProducts(root: string): Product[] {
  const read = (file: string): string => readFileSync(path.join(root, file), 'utf8');
  const readPage = (app: string): Shipped[] =>
    listBundledPackages(read(`dist/apps/${app}/3rdpartylicenses.txt`)).map((name) => readNpmPackage(root, name));
  const loaded = listLoadedPackages(read('dist/apps/generator-cli/meta.json'));
  const pythonFolders = globSync('dist/notices/python/{lib/python*,Lib}/site-packages', { cwd: root });
  const outlines = read('libs/parser/src/deterministic_parser/extraction/known_outlines.json');
  return [
    { title: 'Document Generator: web page', packages: readPage('generator-ui') },
    {
      title: 'Document Generator: command line',
      packages: loaded.flatMap((name) => readWithDependencies(root, name)),
    },
    { title: 'Document Generator: fonts', packages: readFonts(path.join(root, 'libs/generator')) },
    { title: 'PDF Parser: web page', packages: readPage('parser-ui') },
    {
      title: 'PDF Parser: parser and service',
      packages: pythonFolders.flatMap((folder) => readPythonPackages(path.join(root, folder))),
    },
    { title: 'PDF Parser: font data', packages: readKnownOutlines(outlines) },
  ];
}

/** Lists the packages of each product with their licences, as text. */
export function listProducts(products: readonly Product[]): string {
  return products
    .map(({ title, packages }) =>
      [title, ...packages.map((shipped) => `  ${nameOf(shipped)}: ${shipped.licence}`), ''].join('\n'),
    )
    .join('\n');
}

/** Says what is wrong with the licences of the products, each problem once. */
export function checkProducts(products: readonly Product[]): string[] {
  const problems = products.flatMap(({ title, packages }) =>
    // Then a build has changed, and its list is no longer found.
    packages.length === 0 ? `${title}: no package found` : packages.flatMap((shipped) => findProblems(shipped)),
  );
  return [...new Set(problems)];
}
