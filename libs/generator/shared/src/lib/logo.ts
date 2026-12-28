import * as z from 'zod';

import { type Base64Bytes, readBase64 } from './base64';
import { type ImageType, readImageSize } from './image-size';

/** The start of a logo; it only claims a file type, which `findLogoProblem` compares with the real bytes. */
const logoPrefix = /^data:image\/(png|jpeg);base64,/;

const maxBytes = 5 * 1024 * 1024;
/** Keeps a small file from unpacking into gigabytes. */
const maxSide = 5000;

const formatError =
  'Must be a PNG or JPEG image that starts with "data:image/png;base64," or "data:image/jpeg;base64,"';

/** An image as a data URL, so that one file holds the whole document. */
export const logoSchema = z
  .string({ error: formatError })
  // Not with `abort`, which would also skip the checks of the whole document.
  .regex(logoPrefix, { error: formatError })
  .superRefine((dataUrl, context) => {
    const message = logoPrefix.test(dataUrl) ? findLogoProblem(dataUrl) : undefined;
    if (message === undefined) {
      return;
    }
    context.addIssue({ code: 'custom', message });
  });

/** Tells why a data URL that starts with the prefix is not a usable logo, or nothing if it is one. */
function findLogoProblem(dataUrl: string): string | undefined {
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
