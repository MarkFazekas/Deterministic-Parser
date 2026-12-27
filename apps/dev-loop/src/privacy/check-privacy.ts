import { createCanvas, type Image, loadImage } from '@napi-rs/canvas';

import { type DocumentRecord, readRecord } from '../inventory/document-record.ts';
import { fingerprintImage, hashBytes, type ImageFingerprint, isSameImage } from '../pdf/fingerprint.ts';
import { findTraces, type Traces } from './find-traces.ts';

/** One file or message that is about to become public. */
export interface PushedFile {
  readonly file: string;
  readonly bytes: Uint8Array;
}

/** What may be public although it is in an original. */
export interface Allowed {
  /** Texts that are public already, and the lines of the allow list. */
  readonly texts: Iterable<string>;
  /** SHA-256 of font and image files. */
  readonly files: ReadonlySet<string>;
}

/** Something private in a pushed file. */
export interface Leak {
  readonly file: string;
  readonly kind: string;
  readonly found: string;
}

type Check = (pushed: PushedPart) => Leak[];

/** The parts of a pushed file that can be compared with the originals. */
interface PushedPart {
  readonly file: string;
  readonly isReadable: boolean;
  readonly texts: readonly string[];
  readonly images: readonly ImageFingerprint[];
  readonly fonts: readonly string[];
}

const imageFile = /\.(?:png|jpe?g|webp|gif|bmp)$/i;
const imageInText = /data:image\/(?:png|jpeg);base64,([\w+/=]+)/g;

/** Finds everything in the pushed files that comes from an original. */
export async function checkPrivacy(
  pushed: readonly PushedFile[],
  originals: readonly DocumentRecord[],
  allowed: Allowed,
): Promise<Leak[]> {
  const hashes = new Set(originals.map(({ hash }) => hash));
  const checks = [
    makeTextCheck(findTraces(originals.flatMap((original) => textsOf(original))), findTraces(allowed.texts)),
    makeImageCheck(originals),
    makeFontCheck(originals),
  ];
  const leaks: Leak[] = [];
  for (const { file, bytes } of pushed) {
    const hash = hashBytes(bytes);
    if (hashes.has(hash)) {
      leaks.push({ file, kind: 'copy', found: 'the whole file is an original' });
    } else if (!allowed.files.has(hash)) {
      const part = await readPart(file, bytes);
      leaks.push(...findUnchecked(file, hash, part), ...checks.flatMap((check) => check(part)));
    }
  }
  return leaks;
}

function textsOf({ file, texts, metadata, attachments }: DocumentRecord): string[] {
  return [...file.split('/'), ...texts.map(({ text }) => text), ...Object.values(metadata), ...attachments];
}

function makeTextCheck(originals: Traces, allowed: Traces): Check {
  const kinds = ['codes', 'addresses', 'phrases', 'names'] as const;
  const isGeneric = (word: string): boolean => originals.words.has(word) || allowed.words.has(word);
  return ({ file, texts }) => {
    const traces = findTraces(texts);
    return kinds.flatMap((kind) =>
      [...traces[kind].intersection(originals[kind]).difference(allowed[kind])]
        .filter((found) => kind !== 'names' || !isGeneric(found))
        .map((found) => ({ file, kind: kind.slice(0, -1), found })),
    );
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

async function readPart(file: string, bytes: Uint8Array): Promise<PushedPart> {
  if (/\.pdf$/i.test(file)) {
    const record = await readRecord(file, bytes);
    return {
      file,
      isReadable: record.pageCount > 0,
      texts: textsOf(record),
      images: record.images,
      fonts: record.fonts.map((font) => font.file),
    };
  }
  const text = Buffer.from(bytes).toString('utf8');
  const embedded = Array.from(text.matchAll(imageInText), ([, base64 = '']) => Buffer.from(base64, 'base64'));
  const isImage = imageFile.test(file);
  const read = await Promise.all((isImage ? [Buffer.from(bytes)] : embedded).map((picture) => readImage(picture)));
  const images = read.filter((image) => image !== undefined);
  return {
    file,
    isReadable: isImage ? images.length > 0 : !bytes.includes(0),
    texts: [file, ...text.replaceAll(imageInText, '').split(/\n|\\n/)],
    images,
    fonts: [],
  };
}

/** Returns nothing for a broken image; tests embed such images on purpose. */
async function readImage(bytes: Buffer): Promise<ImageFingerprint | undefined> {
  try {
    const image = await loadImage(bytes);
    return fingerprintDrawing(image);
  } catch {
    return undefined;
  }
}

function fingerprintDrawing(image: Image): ImageFingerprint {
  const context = createCanvas(image.width, image.height).getContext('2d');
  context.drawImage(image, 0, 0);
  return fingerprintImage(context.getImageData(0, 0, image.width, image.height));
}
