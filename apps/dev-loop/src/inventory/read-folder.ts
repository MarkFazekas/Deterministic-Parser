import { appendFileSync, existsSync, mkdirSync, readdirSync, readFileSync } from 'node:fs';
import { stat } from 'node:fs/promises';
import path from 'node:path';
import { Worker } from 'node:worker_threads';

import type { DocumentRecord } from './document-record.ts';

/** How long one run and one file may take, and how many files are read at a time. */
export interface ReadLimits {
  readonly runMilliseconds: number;
  readonly fileMilliseconds: number;
  readonly workers: number;
}

export const defaultLimits: ReadLimits = { runMilliseconds: 50_000, fileMilliseconds: 20_000, workers: 4 };

/** All documents read so far, and how many are left for the next run. */
export interface ReadProgress {
  readonly records: readonly DocumentRecord[];
  readonly remaining: number;
}

/** A document as the state file keeps it. */
export interface SavedRecord extends DocumentRecord {
  /** Size and time of the file, which show that it was replaced. */
  readonly stamp: string;
}

/** A file of a folder, with its size and time. */
export interface FoundFile {
  readonly file: string;
  readonly stamp: string;
}

/**
 * Reads the documents of a folder that the state file does not have yet, and adds each to it at once. So a stopped run
 * loses nothing, and the next one continues.
 */
export async function readFolder(folder: string, stateFile: string, limits = defaultLimits): Promise<ReadProgress> {
  mkdirSync(path.dirname(stateFile), { recursive: true });
  const files = await listFiles(folder);
  const known = new Map(readRecords(stateFile).map((record) => [`${record.file} ${record.stamp}`, record]));
  const queue = files.filter(({ file, stamp }) => !known.has(`${file} ${stamp}`));
  const deadline = Date.now() + limits.runMilliseconds;
  const work = async (): Promise<void> => {
    let worker = startWorker();
    while (Date.now() < deadline) {
      const next = queue.shift();
      if (next === undefined) {
        break;
      }
      const record = await readInWorker(worker, { folder, file: next.file }, limits.fileMilliseconds);
      if (record === undefined) {
        await worker.terminate();
        worker = startWorker();
      }
      const saved = { ...(record ?? tooSlow(next.file)), stamp: next.stamp };
      known.set(`${saved.file} ${saved.stamp}`, saved);
      // The line break comes first, so that a line cut off by an interruption stays alone.
      appendFileSync(stateFile, `\n${JSON.stringify(saved)}`);
    }
    await worker.terminate();
  };
  await Promise.all(Array.from({ length: Math.min(limits.workers, queue.length) }, work));
  return {
    records: files.flatMap(({ file, stamp }) => known.get(`${file} ${stamp}`) ?? []),
    remaining: queue.length,
  };
}

/**
 * Reads the state file, with the documents that were replaced or deleted since. A last line that an interrupted run cut
 * off is dropped, like the records of another version; their documents are read again.
 */
export function readRecords(stateFile: string): SavedRecord[] {
  const lines = existsSync(stateFile) ? readFileSync(stateFile, 'utf8').split('\n') : [];
  const records = lines.flatMap((line) => {
    try {
      return [JSON.parse(line) as SavedRecord];
    } catch {
      return [];
    }
  });
  return records.filter(({ stamp }) => stamp.startsWith(`${recordVersion}-`));
}

/** Changes when a record gets another content, so that every document is read again. */
const recordVersion = 'v2';

/** Lists every file of a folder and its subfolders by name. */
export function listNames(folder: string): string[] {
  return readdirSync(folder, { recursive: true, withFileTypes: true })
    .filter((entry) => entry.isFile())
    .map((entry) => path.relative(folder, path.join(entry.parentPath, entry.name)).replaceAll('\\', '/'))
    .toSorted((left, right) => left.localeCompare(right));
}

/** Lists the files with their stamps. It asks for many at once, because a Windows drive answers WSL slowly. */
export async function listFiles(folder: string): Promise<FoundFile[]> {
  return Promise.all(
    listNames(folder).map(async (file) => {
      const { size, mtimeMs } = await stat(path.join(folder, file));
      return { file, stamp: `${recordVersion}-${String(size)}-${String(mtimeMs)}` };
    }),
  );
}

function startWorker(): Worker {
  return new Worker(new URL('read-worker.ts', import.meta.url));
}

async function readInWorker(
  worker: Worker,
  job: { folder: string; file: string },
  milliseconds: number,
): Promise<DocumentRecord | undefined> {
  return new Promise((resolve) => {
    const finish = (record?: DocumentRecord): void => {
      clearTimeout(timer);
      worker.off('message', finish);
      worker.off('error', giveUp);
      resolve(record);
    };
    const giveUp = (): void => {
      finish();
    };
    const timer = setTimeout(giveUp, milliseconds);
    worker.on('message', finish);
    worker.on('error', giveUp);
    worker.postMessage(job);
  });
}

function tooSlow(file: string): DocumentRecord {
  return {
    file,
    hash: '',
    setAside: 'cannot be read: too slow or crashed',
    pageCount: 0,
    paper: [],
    metadata: {},
    fonts: [],
    attachments: [],
    links: [],
    images: [],
    texts: [],
  };
}
