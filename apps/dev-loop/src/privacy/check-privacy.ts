import type { DocumentRecord } from '../inventory/document-record.ts';
import { hashBytes, isSameImage } from '../pdf/fingerprint.ts';
import { type AllowList, linesFor, type Owned } from './allow-list.ts';
import { readCommonWords } from './common-words.ts';
import { findTraces, type Traces } from './find-traces.ts';
import { type PushedPart, readPart, textsOf } from './read-part.ts';

/** One file or message that is about to become public. */
export interface PushedFile extends Owned {
  /** The template versions, and the schema versions without a template, whose layouts are its own. */
  readonly owners?: readonly string[];
  readonly bytes: Uint8Array;
  /** Its versions in the commits before, whose texts are public or were checked there. */
  readonly before?: readonly Uint8Array[];
}

/** What may be public although it is in an original. */
export interface Allowed {
  /** Texts that are public already. */
  readonly texts: Iterable<string>;
  readonly lists: readonly AllowList[];
  /** SHA-256 of font and image files. */
  readonly files: ReadonlySet<string>;
}

/** Something private in a pushed file. */
export interface Leak {
  readonly file: string;
  readonly kind: string;
  readonly found: string;
}

/** The outcome of the check. */
export interface PrivacyReport {
  readonly leaks: readonly Leak[];
  /** Files with a picture, in which only a person can read a text. */
  readonly pictures: readonly string[];
}

type Check = (part: PushedPart, owned: Owned) => Leak[];

/** Finds everything in the pushed files that comes from an original. */
export async function checkPrivacy(
  pushed: readonly PushedFile[],
  originals: readonly DocumentRecord[],
  allowed: Allowed,
): Promise<PrivacyReport> {
  const hashes = new Set(originals.map(({ hash }) => hash));
  const checks = [
    makeTextChecks(findTraces(originals.flatMap((original) => textsOf(original))), allowed),
    makeImageCheck(originals),
    makeFontCheck(originals),
  ];
  const leaks: Leak[] = [];
  const pictures = new Set<string>();
  for (const owned of pushed) {
    const { file, bytes } = owned;
    const hash = hashBytes(bytes);
    const part = await readPart(file, bytes);
    if (part.hasPicture) {
      pictures.add(file);
    }
    if (hashes.has(hash)) {
      leaks.push({ file, kind: 'copy', found: 'the whole file is an original' });
    } else if (!allowed.files.has(hash)) {
      leaks.push(...findUnchecked(file, hash, part), ...checks.flatMap((check) => check(part, owned)));
    }
  }
  return { leaks, pictures: [...pictures] };
}

/** Checks each file with the allow lists that count for it. */
function makeTextChecks(originals: Traces, { texts, lists }: Allowed): Check {
  const publicTexts = [...texts];
  const checks = new Map<string, Check>();
  return (part, owned) => {
    const lines = linesFor(owned, lists);
    const key = lines.join('\n');
    const check = checks.get(key) ?? makeTextCheck(originals, findTraces([...publicTexts, ...lines]));
    checks.set(key, check);
    return check(part, owned);
  };
}

function makeTextCheck(originals: Traces, allowed: Traces): Check {
  const isRare = (word: string): boolean =>
    !originals.words.has(word) && !allowed.words.has(word) && !allowed.mentions.has(word);
  const isCommon = readCommonWords();
  const pairs = originals.pairs.difference(allowed.pairs);
  return ({ file, texts }) => {
    const traces = findTraces(texts);
    // Says nothing alone, but still counts in a pair and beside its neighbour in an address.
    const isOrdinary = (word: string): boolean => !traces.names.has(word) && isCommon(word);
    const found = {
      code: traces.codes.intersection(originals.codes).difference(allowed.codes),
      address: traces.addresses.intersection(originals.addresses).difference(allowed.addresses),
      phrase: traces.phrases.intersection(originals.phrases).difference(allowed.phrases),
      name: [
        ...[...traces.mentions.intersection(originals.names)].filter((name) => isRare(name) && !isOrdinary(name)),
        ...[...traces.nearby.intersection(pairs)].filter(
          (pair) => traces.pairs.has(pair) || pair.split(' ').some((word) => isRare(word)),
        ),
        ...[...traces.nearby.intersection(originals.addressPairs)].filter((pair) =>
          pair.split(' ').some((word) => originals.names.has(word) && isRare(word) && isOrdinary(word)),
        ),
      ],
    };
    return Object.entries(found).flatMap(([kind, all]) => Array.from(all, (trace) => ({ file, kind, found: trace })));
  };
}

function makeImageCheck(originals: readonly DocumentRecord[]): Check {
  const pictures = originals.flatMap(({ file, images }) => images.map((image) => ({ file, image })));
  return ({ file, images }) =>
    images
      .map((image) => pictures.find((picture) => isSameImage(picture.image, image)))
      .filter((original) => original !== undefined)
      .map((original) => ({ file, kind: 'picture', found: `the same as in ${original.file}` }));
}

function makeFontCheck(originals: readonly DocumentRecord[]): Check {
  const fonts = new Map(originals.flatMap(({ fonts: own }) => own.map((font) => [font.file, font.name])));
  fonts.delete('');
  return ({ file, fonts: pushed }) =>
    pushed.filter((font) => fonts.has(font)).map((font) => ({ file, kind: 'font', found: fonts.get(font) ?? '' }));
}

/** A person has to allow a font file, a damaged PDF or picture, and every other file that is not text. */
function findUnchecked(file: string, hash: string, { isReadable }: PushedPart): Leak[] {
  return isReadable
    ? []
    : [{ file, kind: 'cannot be checked', found: `look at its origin and licence, then allow ${hash}` }];
}
