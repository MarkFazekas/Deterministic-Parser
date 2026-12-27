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
const jpegSignature = [0xff, 0xd8, 0xff];

/** Reads the size from the header of an image, or nothing if the bytes are not of the given type. */
export function readImageSize(bytes: Base64Bytes, type: ImageType): ImageSize | undefined {
  return type === 'png' ? readPngSize(bytes) : readJpegSize(bytes);
}

/** A PNG file starts with its signature and the header chunk: length, name, width, height. */
function readPngSize(bytes: Base64Bytes): ImageSize | undefined {
  return hasBytes(bytes, 0, pngSignature) && hasBytes(bytes, 12, pngHeaderName)
    ? { width: readUint32(bytes, 16), height: readUint32(bytes, 20) }
    : undefined;
}

/** A JPEG file is a row of segments: 0xFF, marker, length, data. The size is in the frame segment. */
function readJpegSize(bytes: Base64Bytes): ImageSize | undefined {
  if (!hasBytes(bytes, 0, jpegSignature)) {
    return undefined;
  }
  let offset = 2;
  while (bytes.at(offset) === 0xff) {
    const marker = bytes.at(offset + 1);
    if (isFrameMarker(marker)) {
      return { width: readUint16(bytes, offset + 7), height: readUint16(bytes, offset + 5) };
    }
    // Any number of 0xFF bytes may precede a marker.
    offset += marker === 0xff ? 1 : 2 + readUint16(bytes, offset + 2);
  }
  return undefined;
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
