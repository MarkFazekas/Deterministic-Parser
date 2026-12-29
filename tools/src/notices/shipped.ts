import { decide, isLeftOut, listUnnamedParts } from './decisions.ts';
import { isAccepted, recogniseLicences } from './licences.ts';

/** A licence file of a package, or software, data or a font inside the package. */
export interface Part {
  readonly name: string;
  /** An SPDX expression; empty if the package does not tell it. */
  readonly licence: string;
  /** The notice; missing where the package names only the licence. */
  readonly text?: string;
}

/** A package that reaches a user, by a published page or with a command. */
export interface Shipped {
  readonly name: string;
  readonly version: string;
  /** An SPDX expression; empty if the package does not tell it. */
  readonly licence: string;
  readonly parts: readonly Part[];
}

/** The name of a package with its version, if it has one. */
export function nameOf({ name, version }: Shipped): string {
  return `${name} ${version}`.trim();
}

/** Tells by its name whether a file holds a licence or a notice. */
export function isLicenceFile(file: string): boolean {
  const name = file.slice(file.lastIndexOf('/') + 1);
  return (
    /^(?:licence|license|copying|notice|ofl|third-?party)|\.(?:licence|license)$/i.test(name) &&
    !/\.(?:py|[cm]?[jt]s)$/.test(name)
  );
}

/** Reads a licence file, which can hold the notices of many bundled packages. */
export function readNotice(name: string, text: string): Part[] {
  // Playwright marks the notice of each bundled package.
  const sections = text.matchAll(/^%% (\S+) NOTICES AND INFORMATION BEGIN HERE\n=+\n([\s\S]*?)\n=+\nEND OF/gm);
  const bundled = [...sections].map(([, title = '', section = '']) => ({ title, section }));
  return bundled.length === 0
    ? [{ name, licence: recogniseLicences(text).join(' AND '), text }]
    : bundled.map(({ title, section }) => ({ name: title, licence: readSection(section), text: section }));
}

/** Of a package without a licence file, Playwright gives only the licence that it declares. */
function readSection(text: string): string {
  const declared = /^\(no license text found; declared licenses: ([^)]+)\)$/.exec(text.trim());
  return declared?.[1] ?? recogniseLicences(text).join(' AND ');
}

/** Puts a package together with what its own files leave open, as decided in `decisions.ts`. */
export function describePackage(shipped: Shipped): Shipped {
  const { name, version, licence, parts } = shipped;
  return {
    name,
    version,
    licence: decide(shipped) ?? licence,
    parts: [...parts, ...listUnnamedParts(name).map((part) => ({ name: part, licence: '' }))]
      .filter((part) => !isLeftOut(shipped, part.name))
      .map((part) => ({ ...part, licence: decide(shipped, part.name) ?? part.licence })),
  };
}

/** Says what is wrong with the licences of a package. */
export function findProblems(shipped: Shipped): string[] {
  const { licence, parts } = shipped;
  const title = nameOf(shipped);
  // A file such as `NOTICE` adds names to the licence beside it and has none of its own.
  const licensed = parts.filter(
    (part) => part.licence !== '' || !/(?:^|\/)(?:notice|third-?party)[^/]*$/i.test(part.name),
  );
  return [
    ...checkLicence(title, licence),
    ...licensed.flatMap((part) => checkLicence(`${title}, ${part.name}`, part.licence)),
    ...(parts.some(({ text = '' }) => text.trim() !== '') ? [] : [`${title}: has no licence file`]),
  ];
}

function checkLicence(title: string, licence: string): string[] {
  if (licence === '') {
    return [`${title}: has no licence, or one that is not known here`];
  }
  return isAccepted(licence) ? [] : [`${title}: the licence ${licence} is not accepted`];
}
