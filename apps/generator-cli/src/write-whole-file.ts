import { randomUUID } from 'node:crypto';
import { renameSync, rmSync, writeFileSync } from 'node:fs';

/** Writes a file completely or not at all, so that a full disk cannot leave a broken file or destroy the old one. */
export function writeWholeFile(file: string, bytes: Uint8Array): void {
  // In the same folder, because a file cannot be renamed to another disk.
  const temporaryFile = `${file}.${randomUUID()}.tmp`;
  try {
    writeFileSync(temporaryFile, bytes);
    renameSync(temporaryFile, file);
  } catch (error) {
    rmSync(temporaryFile, { force: true });
    throw error;
  }
}
