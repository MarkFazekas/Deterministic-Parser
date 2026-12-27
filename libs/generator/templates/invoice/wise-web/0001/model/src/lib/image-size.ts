import type { Base64Bytes } from './base64';

/** The file types that a logo may have. */
export type ImageType = 'png' | 'jpeg';

/** Width and height in pixels. */
export interface ImageSize {
  readonly width: number;
  readonly height: number;
}

const pngSignature = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
/** `IHDR`, the name of the first chunk of a PNG file. */
const pngHeaderName = [0x49, 0x48, 0x44, 0x52];
/** `IEND`, the name of the last chunk. */
const pngEndName = [0x49, 0x45, 0x4e, 0x44];
const jpegSignature = [0xff, 0xd8, 0xff];
const jpegEndMarker = 0xd9;

/** Reads the size of an image, or nothing if the bytes are not a complete file of the given type. */
export function readImageSize(bytes: Base64Bytes, type: ImageType): ImageSize | undefined {
  return type === 'png' ? readPngSize(bytes) : readJpegSize(bytes);
}

/** A PNG file is its signature and a row of chunks: length, name, data, checksum. The first one starts with the size. */
function readPngSize(bytes: Base64Bytes): ImageSize | undefined {
  if (!hasBytes(bytes, 0, pngSignature) || !hasBytes(bytes, 12, pngHeaderName)) {
    return undefined;
  }
  let offset = pngSignature.length;
  while (offset + 12 <= bytes.length) {
    if (hasBytes(bytes, offset + 4, pngEndName)) {
      return { width: readUint32(bytes, 16), height: readUint32(bytes, 20) };
    }
    offset += 12 + readUint32(bytes, offset);
  }
  return undefined;
}

/** A JPEG file is a row of segments: marker, length, data. The size is in the frame segment. */
function readJpegSize(bytes: Base64Bytes): ImageSize | undefined {
  if (!hasBytes(bytes, 0, jpegSignature)) {
    return undefined;
  }
  let size: ImageSize | undefined;
  let offset = findMarker(bytes, 2);
  while (offset < bytes.length) {
    const marker = bytes.at(offset + 1);
    if (marker === jpegEndMarker) {
      return size;
    }
    if (isFrameMarker(marker)) {
      size = { width: readUint16(bytes, offset + 7), height: readUint16(bytes, offset + 5) };
    }
    // Skipping whole segments also skips the end marker of a preview image inside the metadata.
    offset = findMarker(bytes, offset + 2 + readUint16(bytes, offset + 2));
  }
  return undefined;
}

/** Finds the next marker, across image data if necessary, or returns the length of the file. */
function findMarker(bytes: Base64Bytes, start: number): number {
  for (let offset = start; offset + 1 < bytes.length; offset += 1) {
    if (bytes.at(offset) === 0xff && isMarker(bytes.at(offset + 1))) {
      return offset;
    }
  }
  return bytes.length;
}

/** Tells whether a byte after 0xFF makes a marker: 0x00, 0xD0 to 0xD7 and 0xFF belong to the image data or fill space. */
function isMarker(byte: number): boolean {
  return byte !== 0 && byte !== 0xff && (byte < 0xd0 || byte > 0xd7);
}

/** 0xC0 to 0xCF start a frame, except three that mean something else. */
function isFrameMarker(marker: number): boolean {
  return marker >= 0xc0 && marker <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(marker);
}

function hasBytes(bytes: Base64Bytes, offset: number, expected: readonly number[]): boolean {
  return expected.every((byte, index) => bytes.at(offset + index) === byte);
}

function readUint16(bytes: Base64Bytes, offset: number): number {
  return bytes.at(offset) * 0x1_00 + bytes.at(offset + 1);
}

function readUint32(bytes: Base64Bytes, offset: number): number {
  return readUint16(bytes, offset) * 0x1_00_00 + readUint16(bytes, offset + 2);
}
