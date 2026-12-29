import { globSync, readFileSync } from 'node:fs';
import path from 'node:path';

import { listExtraNotices } from './decisions.ts';
import { normaliseLicence } from './licences.ts';
import { describePackage, isLicenceFile, type Part, readNotice, type Shipped } from './shipped.ts';

/** The fields of a CycloneDX list of parts that are read here. */
interface PartList {
  readonly components?: readonly {
    readonly name: string;
    readonly version?: string;
    readonly scope?: string;
    readonly licenses?: readonly {
      readonly expression?: string;
      readonly license?: { readonly id?: string; readonly name?: string };
    }[];
  }[];
}

/** Reads the packages that are installed in a `site-packages` folder. */
export function readPythonPackages(folder: string): Shipped[] {
  return globSync('*.dist-info/METADATA', { cwd: folder })
    .toSorted((left, right) => left.localeCompare(right))
    .map((file) => readPythonPackage(folder, path.dirname(file)));
}

function readPythonPackage(folder: string, metadataFolder: string): Shipped {
  const read = (file: string): string => readFileSync(path.join(folder, file), 'utf8');
  const header = read(`${metadataFolder}/METADATA`).replace(/\r?\n\r?\n[\s\S]*/, '');
  const name = readField(header, 'Name');
  // The first column of each line is the path of an installed file.
  const files = read(`${metadataFolder}/RECORD`)
    .split('\n')
    .map((line) => line.replace(/,.*/, ''));
  const ownNotices = files
    // Everything in the folder `licenses` counts, whatever its name.
    .filter((file) => file.startsWith(`${metadataFolder}/licenses/`) || isLicenceFile(file))
    .flatMap((file) => readNotice(file.replace(`${metadataFolder}/`, '').replace(/^licenses\//, ''), read(file)));
  // A notice that an update has moved or removed is left without a licence, which the check reports.
  const extraNotices = listExtraNotices(name).map(({ file, licence, excerpt = /^[\s\S]+$/ }): Part => {
    const text = files.includes(file) ? excerpt.exec(read(file))?.[0] : undefined;
    return text === undefined ? { name: file, licence: '' } : { name: file, licence, text };
  });
  const partLists = files.filter((file) => file.startsWith(`${metadataFolder}/sboms/`));
  return describePackage({
    name,
    version: readField(header, 'Version'),
    licence: readLicence(header),
    parts: [...ownNotices, ...extraNotices, ...partLists.flatMap((file) => readPartList(name, read(file)))],
  });
}

function readField(header: string, field: string): string {
  return new RegExp(`^${field}: (.+)$`, 'm').exec(header)?.[1]?.trim() ?? '';
}

function readLicence(header: string): string {
  const classifiers = header.split('\n').filter((line) => line.startsWith('Classifier: License :: '));
  return (
    readField(header, 'License-Expression') ||
    readField(header, 'License') ||
    classifiers.map((line) => normaliseLicence(line.replace(/^.* :: /, '').trim())).join(' AND ')
  );
}

function readPartList(owner: string, json: string): Part[] {
  const { components = [] } = JSON.parse(json) as PartList;
  return components
    .filter(({ name, scope }) => name !== owner && scope !== 'excluded')
    .map(({ name, version = '', licenses = [] }) => ({
      name: `${name} ${version}`.trim(),
      licence: licenses
        .map(({ expression, license }) => expression ?? license?.id ?? license?.name ?? '')
        .map((licence) => (licenses.length > 1 && licence.includes(' ') ? `(${licence})` : licence))
        .join(' AND '),
    }));
}
