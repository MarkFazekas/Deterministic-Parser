import { type Base64Bytes, readBase64 } from './base64';
import { type ImageType, readImageSize } from './image-size';

/** The start of a logo; it only claims a file type, which `findLogoProblem` compares with the real bytes. */
export const logoPrefix = /^data:image\/(png|jpeg);base64,/;

const maxBytes = 5 * 1024 * 1024;
/** Keeps a small file from unpacking into gigabytes. */
const maxSide = 5000;

/** Tells why a data URL that starts with the prefix is not a usable logo, or nothing if it is one. */
export function findLogoProblem(dataUrl: string): string | undefined {
  const type = dataUrl.startsWith('data:image/png') ? 'png' : 'jpeg';
  const bytes = readBase64(dataUrl.slice(dataUrl.indexOf(',') + 1));
  if (bytes === undefined) {
    return 'Must be valid Base64 after the comma, with padding and without line breaks';
  }
  return bytes.length > maxBytes ? 'Must not be larger than 5 MB' : findImageProblem(bytes, type);
}

function findImageProblem(bytes: Base64Bytes, type: ImageType): string | undefined {
  const size = readImageSize(bytes, type);
  if (size === undefined) {
    return `Must be a real ${type.toUpperCase()} file; this one is damaged, incomplete or of another type`;
  }
  const hasSaneSize = [size.width, size.height].every((side) => side >= 1 && side <= maxSide);
  return hasSaneSize ? undefined : `Must be from 1 to ${String(maxSide)} pixels wide and high`;
}
