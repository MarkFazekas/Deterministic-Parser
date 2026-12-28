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
  /** The file is there, but cannot be opened. */
  readonly isLocked: boolean;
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

/** Reasons that a second try, or a machine with less to do, can take away. */
const reasonsOfChance: ReadonlySet<string | undefined> = new Set([
  'timeout',
  'crashed',
  'too_much_memory',
  'cannot_be_opened',
]);

/** Finds the files of a folder and joins those with the same bytes. */
export function findOriginals(folder: string): Original[] {
  const files = listFiles(folder).map(({ file }) => ({ file, hash: hashFile(path.join(folder, file)) }));
  // A file that cannot be opened is named by its path instead.
  const groups = Map.groupBy(files, ({ file, hash }) => (hash ?? hashBytes(Buffer.from(file))).slice(0, 8));
  return Array.from(groups, ([id, same]) => ({
    id,
    files: same.map(({ file }) => file),
    isLocked: same.every(({ hash }) => hash === undefined),
  }));
}

function hashFile(file: string): string | undefined {
  try {
    return hashBytes(readFileSync(file));
  } catch {
    return undefined;
  }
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
 * loses nothing, and the next one continues. After the last one, a result that may be there only by chance is deleted.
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
      const text = await parseOriginal(folder, next, parser);
      // Renamed, so that an interruption leaves no half of a result.
      writeFileSync(`${fileOf(next)}.part`, text);
      renameSync(`${fileOf(next)}.part`, fileOf(next));
    }
  };
  try {
    await Promise.all(Array.from({ length: Math.min(limits.workers, queue.length) }, work));
  } catch (error) {
    // The parser itself does not work, so the other originals would fail too.
    queue.length = 0;
    throw error;
  }
  if (queue.length > 0) {
    return { parsed: [], remaining: queue.length };
  }
  const parsed = originals.map((original) => ({
    ...original,
    answer: JSON.parse(readFileSync(fileOf(original), 'utf8')) as ParserAnswer,
  }));
  const doubtful = parsed.filter(({ answer }) => reasonsOfChance.has(answer.reason));
  for (const original of doubtful) {
    rmSync(fileOf(original));
  }
  return { parsed, remaining: 0 };
}

/** Returns the JSON of a result. An error names the original only by its id. */
async function parseOriginal(
  folder: string,
  { id, files, isLocked }: Original,
  parser: ParserCommand,
): Promise<string> {
  if (isLocked) {
    const answer: ParserAnswer = { status: 'unreadable_file', schema_version: null, reason: 'cannot_be_opened' };
    return JSON.stringify(answer);
  }
  try {
    return await runParser(parser, path.join(folder, String(files[0])));
  } catch (error) {
    const reason = error instanceof Error ? error.message : '';
    throw new Error(`The parser gave no result for the original ${id}, ${reason}. Run its command line to see why.`, {
      cause: error,
    });
  }
}
