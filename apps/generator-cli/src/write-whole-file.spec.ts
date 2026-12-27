import { mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

import { expect, it, onTestFinished } from 'vitest';

import { writeWholeFile } from './write-whole-file';

function useTemporaryFolder(): string {
  const folder = mkdtempSync(path.join(tmpdir(), 'generator-cli-'));
  onTestFinished(() => {
    rmSync(folder, { recursive: true });
  });
  return folder;
}

it('replaces an old file and leaves no other file', () => {
  const folder = useTemporaryFolder();
  const file = path.join(folder, 'invoice.pdf');
  writeFileSync(file, 'old');

  writeWholeFile(file, Buffer.from('new'));

  expect(readFileSync(file, 'utf8')).toBe('new');
  expect(readdirSync(folder)).toStrictEqual(['invoice.pdf']);
});

it('deletes its temporary file when it fails', () => {
  const folder = useTemporaryFolder();
  // A folder with this name cannot be replaced by a file.
  const file = path.join(folder, 'invoice.pdf');
  mkdirSync(file);

  expect(() => {
    writeWholeFile(file, Buffer.from('new'));
  }).toThrow('EISDIR');
  expect(readdirSync(folder)).toStrictEqual(['invoice.pdf']);
});
