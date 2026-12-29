import { existsSync, globSync, readFileSync } from 'node:fs';
import path from 'node:path';

import { describePackage, isLicenceFile, readNotice, type Shipped } from './shipped.ts';

/** The fields of a `package.json` that are read here. */
interface PackageFile {
  readonly name: string;
  readonly version: string;
  readonly license?: unknown;
  readonly dependencies?: Readonly<Record<string, string>>;
}

/** Lists the packages in the bundles of a page from the file that the build of Angular writes beside them. */
export function listBundledPackages(licencesFile: string): string[] {
  return Array.from(licencesFile.matchAll(/^-{80}\nPackage: (\S+)$/gm), ([, name = '']) => name);
}

/** Lists the packages that a command loads when it runs, from the description of its bundle by esbuild. */
export function listLoadedPackages(metafile: string): string[] {
  const { outputs } = JSON.parse(metafile) as {
    outputs: Record<string, { imports: { path: string; external?: boolean }[] }>;
  };
  const loaded = Object.values(outputs)
    .flatMap(({ imports }) => imports)
    .filter((entry) => entry.external === true && !entry.path.startsWith('node:'));
  return [...new Set(loaded.map((entry) => entry.path.split('/', entry.path.startsWith('@') ? 2 : 1).join('/')))];
}

/** Reads a package that is installed in the `node_modules` of a folder. */
export function readNpmPackage(root: string, name: string): Shipped {
  return readFolder(findFolder(root, name));
}

/** Reads a package and all that it depends on. */
export function readWithDependencies(root: string, name: string): Shipped[] {
  const folder = findFolder(root, name);
  const { dependencies = {} } = readPackageFile(folder);
  return [readFolder(folder), ...Object.keys(dependencies).flatMap((other) => readWithDependencies(folder, other))];
}

/** Looks where Node looks: in the `node_modules` of the folder and of each folder above it. */
function findFolder(from: string, name: string): string {
  let place = from;
  while (!existsSync(path.join(place, 'node_modules', name, 'package.json'))) {
    if (path.dirname(place) === place) {
      throw new Error(`${name} is not installed`);
    }
    place = path.dirname(place);
  }
  return path.join(place, 'node_modules', name);
}

function readPackageFile(folder: string): PackageFile {
  return JSON.parse(readFileSync(path.join(folder, 'package.json'), 'utf8')) as PackageFile;
}

function readFolder(folder: string): Shipped {
  const { name, version, license } = readPackageFile(folder);
  const files = globSync('**/*', { cwd: folder, exclude: ['node_modules'] })
    .filter((file) => isLicenceFile(file))
    .toSorted((left, right) => left.localeCompare(right));
  return describePackage({
    name,
    version,
    licence: typeof license === 'string' ? license : '',
    parts: files.flatMap((file) => readNotice(file, readFileSync(path.join(folder, file), 'utf8'))),
  });
}
