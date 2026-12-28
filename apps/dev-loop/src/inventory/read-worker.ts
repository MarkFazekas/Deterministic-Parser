import { readFileSync } from 'node:fs';
import path from 'node:path';
import { parentPort } from 'node:worker_threads';

import { readRecord } from './document-record.ts';

// Reads one file after the other, so that a slow or endless one can be stopped without losing the rest.
parentPort?.on('message', ({ folder, file }: { folder: string; file: string }) => {
  void readRecord(file, readFileSync(path.join(folder, file))).then((record) => parentPort?.postMessage(record));
});
