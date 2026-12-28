import { existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { listFiles } from '../inventory/read-folder.ts';
import { hashBytes } from '../pdf/fingerprint.ts';
import { hashParser, type ParserAnswer, type ParserCommand, runParser } from './run-parser.ts';

/** How long one run may take, and how many files are parsed at a time. */
export interface ParseLimits {
  readonly runMilliseconds: number;
  readonly workers: number;
}

export const defaultLimits: ParseLimits = { runMilliseconds: 50_000, workers: 4 };

/** One content of a folder; files with the same bytes are parsed once. */
export interface Original {
  /** The start of its SHA-256, which names it without showing anything of it. */
  readonly id: string;
  readonly files: readonly string[];
}

/** An original with what the parser said about it. */
export interface ParsedOriginal extends Original {
  readonly answer: ParserAnswer;
}

/** What to parse, and where the results go. */
export interface ParseJob {
  readonly folder: string;
  readonly originals: readonly Original[];
  readonly answers: string;
}

/** Finds the files of a folder and joins those with the same bytes. */
export function findOriginals(folder: string): Original[] {
  const files = listFiles(folder).map(({ file }) => file);
  const groups = Map.groupBy(files, (file) => hashBytes(readFileSync(path.join(folder, file))).slice(0, 8));
  return Array.from(groups, ([id, same]) => ({ id, files: same }));
}

/**
 * Returns the folder for the results of the parser, without those of an older state of the parser. Two worktrees can
 * have different schemas, so each has its own folder.
 */
export function prepareAnswers(batch: string, workspace: string): string {
  const answers = path.join(batch, 'parsed', path.basename(path.resolve(workspace)));
  const parserHash = hashParser(workspace);
  const note = path.join(answers, 'parser.txt');
  if (existsSync(note) && readFileSync(note, 'utf8') === parserHash) {
    return answers;
  }
  rmSync(answers, { recursive: true, force: true });
  mkdirSync(answers, { recursive: true });
  writeFileSync(note, parserHash);
  return answers;
}

/**
 * Parses the originals that have no result yet, until the time is over, and saves each result at once. So a stopped run
 * loses nothing, and the next one continues.
 */
export async function parseOriginals(
  { folder, originals, answers }: ParseJob,
  parser: ParserCommand,
  limits: ParseLimits,
): Promise<{ parsed: ParsedOriginal[]; remaining: number }> {
  const fileOf = ({ id }: Original): string => path.join(answers, `${id}.json`);
  const queue = originals.filter((original) => !existsSync(fileOf(original)));
  const deadline = Date.now() + limits.runMilliseconds;
  const work = async (): Promise<void> => {
    while (Date.now() < deadline) {
      const next = queue.shift();
      if (next === undefined) {
        break;
      }
      const text = await runParser(parser, path.join(folder, String(next.files[0])));
      // Renamed, so that an interruption leaves no half of a result.
      writeFileSync(`${fileOf(next)}.part`, text);
      renameSync(`${fileOf(next)}.part`, fileOf(next));
    }
  };
  await Promise.all(Array.from({ length: Math.min(limits.workers, queue.length) }, work));
  const done = originals.filter((original) => existsSync(fileOf(original)));
  return {
    parsed: done.map((original) => ({
      ...original,
      answer: JSON.parse(readFileSync(fileOf(original), 'utf8')) as ParserAnswer,
    })),
    remaining: queue.length,
  };
}
