import { createCanvas, type Image, loadImage } from '@napi-rs/canvas';

import { type DocumentRecord, maximumPages, readRecord } from '../inventory/document-record.ts';
import { fingerprintImage, type ImageFingerprint } from '../pdf/fingerprint.ts';

/** What `readPart` reads. */
export interface PartSource {
  readonly file: string;
  /** Whether `file` only describes the bytes, such as `message of 1a2b3c4d`, and is no text that somebody wrote. */
  readonly isLabel?: boolean;
  readonly bytes: Uint8Array;
}

/** The parts of a pushed file that can be compared with the originals. */
export interface PushedPart {
  readonly file: string;
  readonly isReadable: boolean;
  readonly hasPicture: boolean;
  readonly texts: readonly string[];
  readonly images: readonly ImageFingerprint[];
  /** Hashes of the embedded font files. */
  readonly fonts: readonly string[];
}

const imageFile = /\.(?:png|jpe?g|webp|gif|bmp|avif|ico|tiff?)$/i;
const dataUrl = /data:([\w.+/-]*)(?:;[\w=.-]+)*;base64,([\w+/=-]+)/gi;
/** In bytes. Tests embed broken pictures on purpose, but only tiny ones. */
const smallestPicture = 200;

/** Every text of a document that could identify it, with its path. */
export function textsOf({ file, texts, metadata, attachments, links }: DocumentRecord): string[] {
  return [...file.split('/'), ...texts.map(({ text }) => text), ...Object.values(metadata), ...attachments, ...links];
}

/** What was read, by the source itself, because several checks need the same file and reading a PDF takes long. */
const known = new WeakMap<PartSource, Promise<PushedPart>>();

/** Reads a file by its kind, only once for the same object. */
export async function readPart(source: PartSource): Promise<PushedPart> {
  const reading = known.get(source) ?? readNewPart(source);
  known.set(source, reading);
  return reading;
}

async function readNewPart({ file, isLabel = false, bytes }: PartSource): Promise<PushedPart> {
  if (/\.pdf$/i.test(file)) {
    return readPdfPart(file, bytes);
  }
  if (imageFile.test(file)) {
    const image = await readImage(bytes);
    const images = image === undefined ? [] : [image];
    return { file, isReadable: images.length > 0, hasPicture: true, texts: [file], images, fonts: [] };
  }
  const part = await readTextPart(file, bytes);
  return isLabel ? part : { ...part, texts: [file, ...part.texts] };
}

async function readPdfPart(file: string, bytes: Uint8Array): Promise<PushedPart> {
  const record = await readRecord(file, bytes);
  const { pageCount, attachments, images, fonts } = record;
  return {
    file,
    isReadable: pageCount > 0 && pageCount <= maximumPages && attachments.length === 0,
    hasPicture: images.length > 0,
    texts: textsOf(record),
    images,
    fonts: fonts.map((font) => font.file),
  };
}

/** Reads a text without the name of its file. */
async function readTextPart(file: string, bytes: Uint8Array): Promise<PushedPart> {
  const text = Buffer.from(bytes).toString('utf8');
  const embedded = Array.from(text.matchAll(dataUrl), ([, type = '', base64 = '']) => ({
    isImage: /^image\/(?!svg)/i.test(type),
    data: Buffer.from(base64, 'base64'),
  }));
  const pictures = await Promise.all(
    embedded
      .filter(({ isImage }) => isImage)
      .map(async ({ data }) => ({ size: data.length, image: await readImage(data) })),
  );
  const others = embedded.filter(({ isImage }) => !isImage).map(({ data }) => data);
  return {
    file,
    isReadable:
      [bytes, ...others].every((data) => !data.includes(0)) &&
      pictures.every(({ size, image }) => image !== undefined || size < smallestPicture),
    hasPicture: pictures.length > 0,
    texts: [text.replaceAll(dataUrl, ' '), ...others.map(String)].flatMap((part) => part.split(/\n|\\n/)),
    images: pictures.flatMap(({ image }) => image ?? []),
    fonts: [],
  };
}

/** Returns nothing for a broken picture. */
async function readImage(bytes: Uint8Array): Promise<ImageFingerprint | undefined> {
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
