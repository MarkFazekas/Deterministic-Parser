import { createHash } from 'node:crypto';

/** Recognises an image again: exactly by its pixels, and after a change of size or compression by its look. */
export interface ImageFingerprint {
  readonly pixels: string;
  /** 64 bits, each saying whether a spot is brighter than its right neighbour. Empty for a plain image. */
  readonly look: string;
}

/** Pixels as PDF.js and canvases deliver them, with 3 or 4 bytes each. */
export interface Pixels {
  readonly width: number;
  readonly height: number;
  readonly data: Uint8Array | Uint8ClampedArray;
}

const columns = 8;
const rows = 8;
/** Fewer set or unset bits than this say nothing about an image, because gradients and frames look alike. */
const minimumDetail = 10;
const maximumDistance = 5;

/** The SHA-256 of any bytes. */
export function hashBytes(bytes: string | Uint8Array | Uint8ClampedArray): string {
  return createHash('sha256').update(bytes).digest('hex');
}

/** Makes the fingerprint of an image. */
export function fingerprintImage({ width, height, data }: Pixels): ImageFingerprint {
  const bytesPerPixel = data.length / (width * height);
  const readSpot = (column: number, row: number): number => {
    const [x, y] = [Math.floor(((column + 0.5) * width) / (columns + 1)), Math.floor(((row + 0.5) * height) / rows)];
    return brightness(data, (y * width + x) * bytesPerPixel, bytesPerPixel);
  };
  const bits = Array.from({ length: columns * rows }, (_, index) => {
    const [column, row] = [index % columns, Math.floor(index / columns)];
    return readSpot(column, row) > readSpot(column + 1, row) ? '1' : '0';
  }).join('');
  const detail = bits.replaceAll('0', '').length;
  return {
    pixels: hashBytes(rgbOf(data, bytesPerPixel)),
    look: Math.min(detail, bits.length - detail) < minimumDetail ? '' : bits,
  };
}

/** Whether two images are the same picture. */
export function isSameImage(left: ImageFingerprint, right: ImageFingerprint): boolean {
  if (left.pixels === right.pixels) {
    return true;
  }
  if (left.look === '' || right.look === '') {
    return false;
  }
  const isDifferent = Array.from({ length: left.look.length }, (_, index) => left.look[index] !== right.look[index]);
  return isDifferent.filter(Boolean).length <= maximumDistance;
}

/** The brightness of a pixel over white, from 0 to 255. */
function brightness(data: Pixels['data'], offset: number, bytesPerPixel: number): number {
  const [red = 0, green = 0, blue = 0, alpha = 255] = data.subarray(offset, offset + bytesPerPixel);
  const share = alpha / 255;
  return (red * 0.299 + green * 0.587 + blue * 0.114) * share + 255 * (1 - share);
}

/** Leaves out the transparency, which a PDF keeps apart and an image file does not. */
function rgbOf(data: Pixels['data'], bytesPerPixel: number): Pixels['data'] {
  if (bytesPerPixel !== 4) {
    return data;
  }
  const rgb = new Uint8Array((data.length / 4) * 3);
  // A loop, because calling a function for each byte of a large picture takes seconds.
  for (let from = 0, to = 0; from < data.length; from += 4, to += 3) {
    rgb[to] = data[from] ?? 0;
    rgb[to + 1] = data[from + 1] ?? 0;
    rgb[to + 2] = data[from + 2] ?? 0;
  }
  return rgb;
}
