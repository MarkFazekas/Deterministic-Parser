import { existsSync, globSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import type { DocumentRecord } from './document-record.ts';
import { listFiles, listNames, readRecords } from './read-folder.ts';

/** Which folder a batch belongs to, and the files that it had at the last inventory. */
interface BatchFolder {
  readonly folder: string;
  readonly files: readonly string[];
}

/** Everything that is known about the originals, and why it may not be all. */
export interface Originals {
  readonly records: readonly DocumentRecord[];
  readonly folders: readonly string[];
  /** Files that are missing, new or changed since the inventory, or that could not be read. */
  readonly gaps: readonly string[];
}

/** Notes the files of a folder before they are read, so that a stopped inventory shows. */
export function noteFolder(batch: string, folder: string): void {
  checkFolder(batch, folder);
  const absolute = path.resolve(folder);
  const noted: BatchFolder = { folder: absolute, files: listNames(absolute) };
  writeFileSync(path.join(batch, 'folder.json'), JSON.stringify(noted));
}

/** Fails if the batch belongs to another folder with the same name. */
export function checkFolder(batch: string, folder: string): void {
  const absolute = path.resolve(folder);
  const known = readBatchFolder(batch)?.folder ?? absolute;
  if (known !== absolute) {
    throw new Error(`Another folder with this name has an inventory already: ${known}. Rename one of them.`);
  }
}

/** Reads the originals of every folder whose inventory was taken, and compares them with the folder of today. */
export async function readOriginals(devLoopFolder: string): Promise<Originals> {
  const files = globSync('*/{documents.jsonl,folder.json}', { cwd: devLoopFolder });
  const reading = Array.from(new Set(files.map((file) => path.dirname(file))), async (name) => {
    const batch = path.join(devLoopFolder, name);
    const records = readRecords(path.join(batch, 'documents.jsonl'));
    const noted = readBatchFolder(batch);
    return {
      records,
      folder: noted?.folder ?? name,
      gaps: await findGaps(records, noted ?? { folder: name, files: [] }),
    };
  });
  const batches = await Promise.all(reading);
  return {
    records: batches.flatMap(({ records }) => records),
    folders: batches.map(({ folder }) => folder),
    gaps: batches.flatMap(({ gaps }) => gaps),
  };
}

function readBatchFolder(batch: string): BatchFolder | undefined {
  const file = path.join(batch, 'folder.json');
  return existsSync(file) ? (JSON.parse(readFileSync(file, 'utf8')) as BatchFolder) : undefined;
}

async function findGaps(records: ReturnType<typeof readRecords>, { folder, files }: BatchFolder): Promise<string[]> {
  if (!path.isAbsolute(folder) || !existsSync(folder)) {
    return [`${folder}: the folder is not there`];
  }
  const readable = new Set(records.filter(({ hash }) => hash !== '').map(({ file, stamp }) => `${file} ${stamp}`));
  const present = await listFiles(folder);
  const unread = present.filter(({ file, stamp }) => !readable.has(`${file} ${stamp}`));
  const missing = new Set(files).difference(new Set(present.map(({ file }) => file)));
  return [
    ...unread.map(({ file }) => `${folder}/${file}: new, changed or not read`),
    ...Array.from(missing, (file) => `${folder}/${file}: missing`),
  ];
}
