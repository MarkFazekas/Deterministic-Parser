import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

import { afterAll, describe, expect, it } from 'vitest';

import { readFonts, readKnownOutlines } from './fonts.ts';
import { listBundledPackages, listLoadedPackages, readNpmPackage, readWithDependencies } from './npm-packages.ts';
import { writePage } from './page.ts';
import { checkProducts, listProducts, readProducts } from './products.ts';
import { readPythonPackages } from './python-packages.ts';
import { findProblems, isLicenceFile, readNotice, type Shipped } from './shipped.ts';

const OFL = 'SIL Open Font License, Version 1.1';
const GPL = 'GNU GENERAL PUBLIC LICENSE';
const ISC = 'for any purpose with or without fee is hereby granted, provided that';
const base = mkdtempSync(path.join(tmpdir(), 'notices-'));

afterAll(() => {
  rmSync(base, { recursive: true });
});

/** Writes files into a new folder. */
function write(files: Readonly<Record<string, string>>): string {
  const root = mkdtempSync(path.join(base, 'case-'));
  for (const [file, text] of Object.entries(files)) {
    mkdirSync(path.dirname(path.join(root, file)), { recursive: true });
    writeFileSync(path.join(root, file), text);
  }
  return root;
}

/** Installs a Python package that has these fields and files. */
function readPython(name: string, fields: string, files: Readonly<Record<string, string>>): Shipped {
  const folder = `${name}-1.0.dist-info`;
  const placed = Object.entries(files).map(([file, text]) => [file.replace('INFO', () => folder), text] as const);
  const root = write({
    ...Object.fromEntries(placed),
    [`${folder}/METADATA`]: `Name: ${name}\nVersion: 1.0\n${fields}\n\nLicense: only a description`,
    [`${folder}/RECORD`]: placed.map(([file]) => `${file},sha256=0,1\n`).join(''),
  });
  return readPythonPackages(root)[0]!;
}

describe('Python packages', () => {
  it.each([
    ['License-Expression: ISC', 'ISC'],
    ['License: ISC', 'ISC'],
    ['Classifier: License :: OSI Approved :: MIT License', 'MIT'],
  ])('reads the licence from "%s"', (field, licence) => {
    const shipped = readPython('example', field, { 'INFO/licenses/LICENSE': ISC });

    expect(shipped).toStrictEqual({
      name: 'example',
      version: '1.0',
      licence,
      parts: [{ name: 'LICENSE', licence: 'ISC', text: ISC }],
    });
    expect(findProblems(shipped)).toStrictEqual([]);
  });

  it('reports a package without a licence and without a licence file', () => {
    expect(findProblems(readPython('example', 'Summary: none', {}))).toStrictEqual([
      'example 1.0: has no licence, or one that is not known here',
      'example 1.0: has no licence file',
    ]);
  });

  it('checks a data file inside the package that has a licence of its own', () => {
    const files = { 'INFO/licenses/LICENSE': ISC, 'example/data/LICENSE.data': GPL };

    expect(findProblems(readPython('example', 'License: ISC', files))).toStrictEqual([
      'example 1.0, example/data/LICENSE.data: the licence GPL is not accepted',
    ]);
  });

  it('checks the parts that the package lists, but not the tools it was built with', () => {
    const components = [
      { name: 'free', version: '2', licenses: [{ expression: 'GPL-2.0-only OR MIT' }] },
      { name: 'both', version: '3', licenses: [{ license: { id: 'MIT' } }, { expression: 'ISC OR LGPL-2.1-only' }] },
      { name: 'strict', licenses: [{ license: { name: 'LGPL-2.1-only' } }] },
      { name: 'silent', version: '4' },
      { name: 'builder', scope: 'excluded', licenses: [{ expression: 'GPL-3.0-only' }] },
      { name: 'example', version: '1.0' },
    ];
    const shipped = readPython('example', 'License: ISC', {
      'INFO/licenses/LICENSE': ISC,
      'INFO/sboms/parts.json': JSON.stringify({ components }),
    });

    expect(shipped.parts.map(({ name, licence }) => `${name}: ${licence}`)).toStrictEqual([
      'LICENSE: ISC',
      'free 2: GPL-2.0-only OR MIT',
      'both 3: MIT AND (ISC OR LGPL-2.1-only)',
      'strict: LGPL-2.1-only',
      'silent 4: ',
    ]);
    expect(findProblems(shipped)).toStrictEqual([
      'example 1.0, strict: the licence LGPL-2.1-only is not accepted',
      'example 1.0, silent 4: has no licence, or one that is not known here',
    ]);
  });

  it('uses what was decided about a package and leaves out a part that is not in it', () => {
    const components = [
      { name: 'libXau', version: '9' },
      { name: 'libimagequant', version: '4.4.1', licenses: [{ expression: 'GPL-3.0-or-later' }] },
      { name: 'libimagequant', version: '5', licenses: [{ expression: 'GPL-3.0-or-later' }] },
    ];
    const shipped = readPython('pillow', 'License: MIT-CMU', {
      'INFO/sboms/parts.json': JSON.stringify({ components }),
    });

    expect(shipped.parts).toStrictEqual([
      { name: 'PIL/IcoImagePlugin.py', licence: '' },
      { name: 'libXau 9', licence: 'MIT-open-group' },
      { name: 'libimagequant 5', licence: 'GPL-3.0-or-later' },
    ]);
  });

  it('reads notices from files that are not named after a licence', () => {
    const pdfminer = {
      'pdfminer/cmap/README.txt': '%%Copyright: Adobe',
      'pdfminer/glyphlist.py': '"Doc"\n# ###\n# Copyright (c) 1997 Adobe\n# May be used.\n# ###\ncode = 1\n',
      'pdfminer/fontmetrics.py':
        '###  BEGIN Verbatim copy of the license part\n# Free\n###  END Verbatim copy\ncode = 1',
      'pdfminer/_saslprep.py': '# Copyright 2016 Maker\n# Licensed freely\n\n\ncode = 1',
    };

    const { parts } = readPython('pdfminer.six', 'License: MIT', pdfminer);

    expect(parts).toStrictEqual([
      { name: 'pdfminer/cmap/README.txt', licence: 'BSD-3-Clause', text: '%%Copyright: Adobe' },
      { name: 'pdfminer/glyphlist.py', licence: 'Adobe-Glyph', text: '# Copyright (c) 1997 Adobe\n# May be used.\n' },
      { name: 'pdfminer/fontmetrics.py', licence: 'APAFML', text: '# Free\n' },
      { name: 'pdfminer/_saslprep.py', licence: 'Apache-2.0', text: '# Copyright 2016 Maker\n# Licensed freely\n' },
    ]);
  });

  it('reports such a notice when an update has moved or removed it', () => {
    const files = { 'INFO/licenses/LICENSE': ISC, 'pdfminer/glyphlist.py': 'code = 1' };

    expect(findProblems(readPython('pdfminer.six', 'License: MIT', files))).toStrictEqual(
      ['cmap/README.txt', 'glyphlist.py', 'fontmetrics.py', '_saslprep.py'].map(
        (file) => `pdfminer.six 1.0, pdfminer/${file}: has no licence, or one that is not known here`,
      ),
    );
  });

  it('asks again about a decision that was made for another version', () => {
    const files = { 'INFO/licenses/BUILD_LICENSES/icu.txt': GPL };

    expect(findProblems(readPython('pypdfium2', 'License: none', files))).toStrictEqual([
      'pypdfium2 1.0, BUILD_LICENSES/icu.txt: the licence GPL is not accepted',
    ]);
  });

  it('adds a library that the package does not name', () => {
    const { parts } = readPython('cffi', 'License: MIT-0', {});

    expect(parts).toStrictEqual([{ name: 'libffi', licence: 'MIT' }]);
  });
});

describe('npm packages', () => {
  it('finds the packages of a page in the list of Angular', () => {
    const line = '-'.repeat(80);

    expect(
      listBundledPackages(`\n${line}\nPackage: @a/b\nLicense: "MIT"\n\nPackage: text\n${line}\nPackage: c\n${line}\n`),
    ).toStrictEqual(['@a/b', 'c']);
  });

  it('finds the packages that a command loads', () => {
    const imports = [
      { path: '@a/b/deep', external: true },
      { path: '@a/b', external: true },
      { path: 'c', external: true },
      { path: 'node:fs', external: true },
      { path: 'own.mjs' },
    ];

    expect(listLoadedPackages(JSON.stringify({ outputs: { 'main.mjs': { imports } } }))).toStrictEqual(['@a/b', 'c']);
  });

  it('reads a package with what it depends on, as Node finds it', () => {
    const root = write({
      'node_modules/a/package.json': JSON.stringify({
        name: 'a',
        version: '1.0.0',
        license: 'ISC',
        dependencies: { inner: '*', other: '*' },
      }),
      'node_modules/a/LICENSE': ISC,
      'node_modules/a/lib/code.js.LICENSE': GPL,
      'node_modules/a/node_modules/inner/package.json': JSON.stringify({ name: 'inner', version: '2.0.0' }),
      'node_modules/a/node_modules/inner/LICENSE': GPL,
      'node_modules/inner/package.json': JSON.stringify({ name: 'inner', version: '1.0.0', license: 'MIT' }),
      'node_modules/other/package.json': JSON.stringify({ name: 'other', version: '3.0.0', license: 'AGPL-3.0-only' }),
      'node_modules/other/NOTICE': 'Made by somebody.',
    });

    const packages = readWithDependencies(root, 'a');

    expect(packages.map(({ name, version }) => `${name} ${version}`)).toStrictEqual([
      'a 1.0.0',
      'inner 2.0.0',
      'other 3.0.0',
    ]);
    expect(packages.flatMap((shipped) => findProblems(shipped))).toStrictEqual([
      'a 1.0.0, lib/code.js.LICENSE: the licence GPL is not accepted',
      'inner 2.0.0: has no licence, or one that is not known here',
      'inner 2.0.0, LICENSE: the licence GPL is not accepted',
      'other 3.0.0: the licence AGPL-3.0-only is not accepted',
    ]);
    expect(readNpmPackage(root, 'inner').version).toBe('1.0.0');
    expect(() => readNpmPackage(root, 'missing')).toThrow('missing is not installed');
  });

  it('takes a file with the notices of many packages apart', () => {
    const line = '='.repeat(41);
    const section = (name: string, text: string): string =>
      `%% ${name} NOTICES AND INFORMATION BEGIN HERE\n${line}\n${text}\n${line}\nEND OF ${name} NOTICES AND INFORMATION\n`;
    const text = section('a@1', ISC) + section('b@2', '(no license text found; declared licenses: LGPL-3.0)');

    expect(readNotice('code.js.LICENSE', text).map(({ name, licence }) => [name, licence])).toStrictEqual([
      ['a@1', 'ISC'],
      ['b@2', 'LGPL-3.0'],
    ]);
    expect(readNotice('LICENSE', `declared licenses: MIT)\n${GPL}`)[0]?.licence).toBe('GPL');
    expect(readNotice('LICENSE', section('a@1', `declared licenses: MIT)\n${GPL}`))[0]?.licence).toBe('GPL');
  });
});

it('tells a licence file from code by its name', () => {
  const names = [
    'a/LICENSE',
    'LICENCE.md',
    'OFL.txt',
    'NOTICE',
    'COPYING',
    'a.js.LICENSE',
    'licenses.py',
    'license.d.ts',
    'a.txt',
  ];

  expect(names.filter((name) => isLicenceFile(name))).toStrictEqual(names.slice(0, 6));
});

describe('fonts', () => {
  it('reads the licence beside a font and reports a font without one', () => {
    const root = write({
      'a/OFL.txt': `Copyright 2026 The Sample Sans Project Authors (https://font.example.com)\n${OFL}`,
      'a/one.woff2': '',
      'a/two.ttf': '',
      'b/three.woff': '',
      'c/four.otf': '',
      'd/LICENSE.txt': 'DejaVu changes are in public domain.\nBitstream Vera Fonts Copyright',
      'd/five.woff2': '',
    });

    const fonts = readFonts(root);

    expect(fonts.map(({ name, licence }) => [name, licence])).toStrictEqual([
      ['Sample Sans', 'OFL-1.1'],
      ['b', ''],
      ['c', ''],
      ['DejaVu', 'Bitstream-Vera'],
    ]);
    expect(fonts.flatMap((font) => findProblems(font))).toStrictEqual([
      'b: has no licence, or one that is not known here',
      'b: has no licence file',
      'c: has no licence, or one that is not known here',
      'c: has no licence file',
    ]);
  });

  it('names the fonts whose outlines the parser knows', () => {
    const source = { name: 'Sample', version: '1', address: 'https://font.example.com' };
    const [known] = readKnownOutlines(JSON.stringify([{ ...source, licence: 'SIL Open Font License 1.1' }]));

    expect(known?.licence).toBe('OFL-1.1');
    expect(findProblems(known!)).toStrictEqual([]);
  });
});

it('writes a page that shows a notice as it is, and names the parts without one', () => {
  const parts = [
    { name: 'LICENSE', licence: 'MIT', text: 'By <a@example.com> & others' },
    { name: 'inner 2', licence: 'ISC' },
  ];
  const plain = { name: 'plain', version: '', licence: 'ISC', parts: [] };
  const packages = [{ name: 'a', version: '1', licence: 'MIT', parts }, plain];
  const page = writePage([{ title: 'Product', packages }]);

  expect(page).toContain('<h2>Product</h2>\n<h3>a 1</h3>\n<p>MIT</p>');
  expect(page).toContain('<summary>LICENSE</summary><pre>\nBy &lt;a@example.com&gt; &amp; others</pre>');
  expect(page).toContain('<h3>plain</h3>\n<p>ISC</p>\n    </main>');
  expect(page).toContain('<p>Also contains: inner 2 (ISC)</p>');
});

it('reads the products of a workspace, and reports a problem once and a product whose list is not found', () => {
  const line = '-'.repeat(80);
  const metafile = { outputs: { 'main.mjs': { imports: [{ path: 'tool', external: true }] } } };
  const root = write({
    'dist/apps/generator-ui/3rdpartylicenses.txt': `\n${line}\nPackage: tool\n`,
    'dist/apps/parser-ui/3rdpartylicenses.txt': '',
    'dist/apps/generator-cli/meta.json': JSON.stringify(metafile),
    'dist/notices/python/lib/python3.14/site-packages/library-1.dist-info/METADATA':
      'Name: library\nVersion: 1\nLicense: ISC\n\n',
    'dist/notices/python/lib/python3.14/site-packages/library-1.dist-info/RECORD':
      'library-1.dist-info/licenses/LICENSE,,\n',
    'dist/notices/python/lib/python3.14/site-packages/library-1.dist-info/licenses/LICENSE': ISC,
    'libs/generator/fonts/sample/OFL.txt': OFL,
    'libs/generator/fonts/sample/sample.woff2': '',
    'libs/parser/src/deterministic_parser/extraction/known_outlines.json': '[]',
    'node_modules/tool/package.json': JSON.stringify({ name: 'tool', version: '1.0.0', license: 'GPL-3.0-only' }),
    'node_modules/tool/LICENSE': ISC,
  });

  const products = readProducts(root);

  expect(
    listProducts(products)
      .split('\n')
      .filter((entry) => entry.startsWith(' ')),
  ).toStrictEqual([
    '  tool 1.0.0: GPL-3.0-only',
    '  tool 1.0.0: GPL-3.0-only',
    '  fonts/sample: OFL-1.1',
    '  library 1: ISC',
  ]);
  expect(checkProducts(products)).toStrictEqual([
    'tool 1.0.0: the licence GPL-3.0-only is not accepted',
    'PDF Parser: web page: no package found',
    'PDF Parser: font data: no package found',
  ]);
});
