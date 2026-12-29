/** The package that a decision is looked up for. */
interface Package {
  readonly name: string;
  readonly version: string;
}

/** What a person found out about a package where its own files do not answer the check. */
interface Decision {
  readonly shipped: string;
  /** The version of the package, if an update can change the answer. */
  readonly version?: string;
  /** The part that the decision is about, with its version if it is only about that; without a part, the package itself. */
  readonly part?: string;
  /** The licence; without one, the part is not shipped and is left out. */
  readonly licence?: string;
  readonly reason: string;
}

const PDFIUM = 'pypdfium2';
/** The version whose compiled library was looked at. */
const PDFIUM_VERSION = '5.16.1';
const NO_V8 = 'This PDFium is built without V8 and XFA.';

const decisions: readonly Decision[] = [
  {
    shipped: 'cffi',
    part: 'libffi',
    licence: 'MIT',
    reason: 'The library is inside the compiled module. Its licence is the one that its project states.',
  },
  {
    shipped: 'cryptography',
    part: 'LICENSE',
    licence: 'Apache-2.0 OR BSD-3-Clause',
    reason: 'It only names the two licences whose texts are beside it.',
  },
  {
    shipped: 'cryptography',
    part: 'openssl',
    licence: 'Apache-2.0',
    reason: 'The list of its parts names no licence. OpenSSL has this one since version 3.',
  },
  {
    shipped: 'pillow',
    part: 'libXau',
    licence: 'MIT-open-group',
    reason: 'The list of its parts names no licence. The text is in the section XAU of its licence file.',
  },
  {
    shipped: 'pillow',
    part: 'FriBiDi 1.0.17',
    reason: 'LGPL. The package holds only code that loads a copy which the machine may have.',
  },
  {
    shipped: 'pillow',
    part: 'libimagequant 4.4.1',
    reason: 'GPL. The published packages are built without it: `PIL.features.check("libimagequant")` is false.',
  },
  {
    shipped: PDFIUM,
    licence: 'Apache-2.0 OR BSD-3-Clause',
    reason: 'Its licence field is a sentence. Its description names this choice, and each part has a file of its own.',
  },
  {
    shipped: PDFIUM,
    version: PDFIUM_VERSION,
    part: 'BUILD_LICENSES/icu.txt',
    licence: 'Unicode-3.0 AND BSD-3-Clause AND MIT AND libtiff',
    reason: 'The GPL in it is only for two files of the build, with an exception, and neither is in the library.',
  },
  {
    shipped: PDFIUM,
    part: 'BUILD_LICENSES/cibw_musl/libgcc_and_libstdc++.txt',
    reason: 'GPL with the runtime exception. Only the package for musl, such as Alpine Linux, holds these libraries.',
  },
  { shipped: PDFIUM, version: PDFIUM_VERSION, part: 'BUILD_LICENSES/v8_xfa/bigint.txt', reason: NO_V8 },
  { shipped: PDFIUM, version: PDFIUM_VERSION, part: 'BUILD_LICENSES/v8_xfa/fdlibm.txt', reason: NO_V8 },
  {
    shipped: PDFIUM,
    part: 'LICENSES/CC-BY-4.0.txt',
    reason:
      'For the documentation and the examples. The package has them only in its description, which no program uses.',
  },
];

/** Software that is compiled into a package but that no file of the package names. */
const unnamedParts: Readonly<Record<string, string>> = { cffi: 'libffi' };

/** A notice in a file that is not named after a licence, and that the licence file of the package does not mention. */
interface ExtraNotice {
  readonly file: string;
  readonly licence: string;
  /** Where the notice is in the file; without it, the whole file is the notice. */
  readonly excerpt?: RegExp;
}

/** The comment that begins with the copyright, up to the code or a line of number signs. */
const HEADER = /^# Copyright.*\n(?:#(?! ?###).*\n)*/m;

const extraNotices: Readonly<Record<string, readonly ExtraNotice[]>> = {
  'pdfminer.six': [
    { file: 'pdfminer/cmap/README.txt', licence: 'BSD-3-Clause' },
    { file: 'pdfminer/glyphlist.py', licence: 'Adobe-Glyph', excerpt: HEADER },
    {
      file: 'pdfminer/fontmetrics.py',
      licence: 'APAFML',
      excerpt: /(?<=^### {2}BEGIN Verbatim copy.*\n)[\s\S]*?(?=^### {2}END)/m,
    },
    { file: 'pdfminer/_saslprep.py', licence: 'Apache-2.0', excerpt: HEADER },
  ],
  pillow: [
    { file: 'PIL/IcoImagePlugin.py', licence: 'Apache-2.0', excerpt: /^# Copyright 2008 Bryan Davis\n(?:#.*\n)*/m },
  ],
};

/** Finds the decision about a package or a part of it. */
function find({ name, version }: Package, part?: string): Decision | undefined {
  return decisions.find(
    (decision) =>
      decision.shipped === name &&
      (decision.version ?? version) === version &&
      (decision.part === part || (decision.part !== undefined && part?.startsWith(`${decision.part} `) === true)),
  );
}

/** Lists the parts of a package that its files do not name. */
export function listUnnamedParts(shipped: string): string[] {
  return [unnamedParts[shipped]].filter((part) => part !== undefined);
}

/** Lists the notices of a package that are in files with other names. */
export function listExtraNotices(shipped: string): readonly ExtraNotice[] {
  return extraNotices[shipped] ?? [];
}

/** The licence that was decided for a package or a part of it, if there is a decision. */
export function decide(shipped: Package, part?: string): string | undefined {
  return find(shipped, part)?.licence;
}

/** Tells whether a package names a part that it does not hold. */
export function isLeftOut(shipped: Package, part: string): boolean {
  const decision = find(shipped, part);
  return decision !== undefined && decision.licence === undefined;
}
