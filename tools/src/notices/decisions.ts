/** What a person found out about a package where its own files do not answer the check. */
interface Decision {
  readonly shipped: string;
  /** The part that the decision is about, with its version if it is only about that; without a part, the package itself. */
  readonly part?: string;
  /** The licence; without one, the part is not shipped and is left out. */
  readonly licence?: string;
  readonly reason: string;
}

const PDFIUM = 'pypdfium2';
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
    part: 'BUILD_LICENSES/icu.txt',
    licence: 'Unicode-3.0 AND BSD-3-Clause AND MIT AND libtiff',
    reason: 'The GPL in it is only for two files of the build, with an exception, and neither is in the library.',
  },
  {
    shipped: PDFIUM,
    part: 'BUILD_LICENSES/cibw_musl/libgcc_and_libstdc++.txt',
    reason: 'GPL with the runtime exception. Only the package for musl, such as Alpine Linux, holds these libraries.',
  },
  { shipped: PDFIUM, part: 'BUILD_LICENSES/v8_xfa/bigint.txt', reason: NO_V8 },
  { shipped: PDFIUM, part: 'BUILD_LICENSES/v8_xfa/fdlibm.txt', reason: NO_V8 },
  {
    shipped: PDFIUM,
    part: 'LICENSES/CC-BY-4.0.txt',
    reason: 'For the documentation and the examples, which the package does not hold.',
  },
];

/** Software that is compiled into a package but that no file of the package names. */
const unnamedParts: Readonly<Record<string, string>> = { cffi: 'libffi' };

function find(shipped: string, part?: string): Decision | undefined {
  return decisions.find(
    (decision) =>
      decision.shipped === shipped &&
      (decision.part === part || (decision.part !== undefined && part?.startsWith(`${decision.part} `) === true)),
  );
}

/** Lists the parts of a package that its files do not name. */
export function listUnnamedParts(shipped: string): string[] {
  return [unnamedParts[shipped]].filter((part) => part !== undefined);
}

/** The licence that was decided for a package or a part of it, if there is a decision. */
export function decide(shipped: string, part?: string): string | undefined {
  return find(shipped, part)?.licence;
}

/** Tells whether a package names a part that it does not hold. */
export function isLeftOut(shipped: string, part: string): boolean {
  const decision = find(shipped, part);
  return decision !== undefined && decision.licence === undefined;
}
