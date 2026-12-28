import { logoSchema } from '@generator/shared/model';

/** An image as a data URL, or the reason why it cannot be the logo. */
interface LogoReading {
  readonly logo?: string;
  readonly problem?: string | undefined;
}

/** More than a logo may have, so that the schema rejects a longer file without all of it in memory. */
const maxBytes = 6 * 1024 * 1024;

/** The first byte of the accepted image types. */
const typesByFirstByte = new Map([
  [0x89, 'image/png'],
  [0xff, 'image/jpeg'],
]);

/** Reads and checks an image file. The type comes from its bytes, because a file name can be wrong. */
export async function readLogo(file: File): Promise<LogoReading> {
  try {
    return await readImage(file.slice(0, maxBytes));
  } catch {
    // For example, the file has been deleted since it was chosen.
    return { problem: 'Could not be read' };
  }
}

async function readImage(image: Blob): Promise<LogoReading> {
  const [firstByte = 0] = new Uint8Array(await image.slice(0, 1).arrayBuffer());
  const type = typesByFirstByte.get(firstByte);
  if (type === undefined) {
    return { problem: 'Must be a PNG or JPEG image' };
  }
  const logo = await readAsDataUrl(image.slice(0, image.size, type));
  return { logo, problem: logoSchema.safeParse(logo).error?.issues[0]?.message };
}

function readAsDataUrl(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.addEventListener('load', () => {
      resolve(reader.result as string); // Text, because of the method that reads it.
    });
    reader.addEventListener('error', () => {
      reject(new Error('Cannot read the file'));
    });
    reader.readAsDataURL(blob);
  });
}
