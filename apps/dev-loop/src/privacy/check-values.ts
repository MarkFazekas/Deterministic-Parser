import type { DocumentRecord } from '../inventory/document-record.ts';
import { type AllowList, linesFor } from './allow-list.ts';
import type { Leak, PushedFile } from './check-privacy.ts';
import { type Amount, findAmounts } from './find-amounts.ts';
import { findDates } from './find-dates.ts';
import { readPart, textsOf } from './read-part.ts';

/** Amounts and dates of the pushed files that the originals of a layout have too. */
export interface FoundValues {
  readonly leaks: readonly Leak[];
  /** Common values, which a person has to judge: round amounts, and short numbers without a currency. */
  readonly doubts: readonly Leak[];
}

interface Values {
  readonly amounts: readonly Amount[];
  readonly dates: ReadonlySet<string>;
}

/**
 * Compares the amounts and dates of the pushed files with the originals of one layout. Among all originals nearly every
 * short amount and every date occurs somewhere, but among so few it says something.
 */
export async function checkValues(
  pushed: readonly PushedFile[],
  layout: readonly DocumentRecord[],
  lists: readonly AllowList[],
): Promise<FoundValues> {
  const originals = findValues(layout.flatMap((original) => textsOf(original)));
  const found: FoundValues[] = [];
  for (const file of pushed) {
    const values = findValues(await readNewTexts(file));
    const allowed = findValues(linesFor(file, lists));
    found.push(compareValues(file, values, originals, allowed));
  }
  return { leaks: found.flatMap(({ leaks }) => leaks), doubts: found.flatMap(({ doubts }) => doubts) };
}

/** The files with an amount or a date that says something, which nobody has compared when there is no layout. */
export async function listFilesWithValues(pushed: readonly PushedFile[]): Promise<string[]> {
  const found = new Set<string>();
  for (const file of pushed) {
    const { amounts, dates } = findValues(await readNewTexts(file));
    if (dates.size > 0 || amounts.some((amount) => !saysNothing(amount))) {
      found.add(file.file);
    }
  }
  return [...found];
}

function compareValues(file: PushedFile, values: Values, originals: Values, allowed: Values): FoundValues {
  const secret = valuesOf(originals.amounts.filter(({ isMoney }) => isMoney)).difference(valuesOf(allowed.amounts));
  const amounts = values.amounts.filter((amount) => secret.has(amount.value) && !saysNothing(amount));
  const certain = valuesOf(amounts.filter((amount) => !isCommon(amount)));
  const dates = values.dates.intersection(originals.dates).difference(allowed.dates);
  return {
    leaks: [...describe(file, 'amount', certain), ...describe(file, 'date', dates)],
    doubts: describe(file, 'amount', valuesOf(amounts).difference(certain)),
  };
}

/** The texts of a file that none of its versions before has. */
async function readNewTexts({ file, bytes, before = [] }: PushedFile): Promise<string[]> {
  const { texts, isReadable } = await readPart(file, bytes);
  // The bytes of a font are no text.
  if (!isReadable && !/\.pdf$/i.test(file)) {
    return [];
  }
  const known = await Promise.all(before.map(async (version) => readPart(file, version)));
  const knownTexts = new Set(known.flatMap((part) => part.texts));
  return texts.filter((text) => !knownTexts.has(text));
}

function findValues(texts: readonly string[]): Values {
  return {
    amounts: texts.flatMap((text) => findAmounts(text)),
    dates: new Set(texts.flatMap((text) => findDates(text))),
  };
}

function valuesOf(amounts: readonly Amount[]): Set<string> {
  return new Set(amounts.map(({ value }) => value));
}

function describe({ file }: PushedFile, kind: string, values: ReadonlySet<string>): Leak[] {
  return Array.from(values, (found) => ({ file, kind, found }));
}

/** Zero, and a digit of code. */
function saysNothing({ value, isMoney }: Amount): boolean {
  return value === '0' || (!isMoney && value.length === 1);
}

function isCommon({ value, isMoney }: Amount): boolean {
  return (/^\d\d?0*$/.test(value) && (value.length === 1 || value.endsWith('0'))) || (!isMoney && value.length < 4);
}
