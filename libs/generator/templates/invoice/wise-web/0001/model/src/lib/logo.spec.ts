import { describe, expect, it } from 'vitest';

import { wiseWeb0001 } from '../index';

const pngSignature = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
const maxBytes = 5 * 1024 * 1024;

const pngEnd = [0, 0, 0, 0, ...Buffer.from('IEND'), 0xae, 0x42, 0x60, 0x82];
const jpegEnd = [0xff, 0xd9];

/** A PNG file with the given size in pixels, filled up to a file size by its data chunk. */
function png(width: number, height: number, fileSize = 57): Buffer {
  const file = Buffer.alloc(fileSize);
  file.set([...pngSignature, 0, 0, 0, 13, ...Buffer.from('IHDR')]);
  file.writeUInt32BE(width, 16);
  file.writeUInt32BE(height, 20);
  file.writeUInt32BE(fileSize - 57, 33);
  file.set(Buffer.from('IDAT'), 37);
  file.set(pngEnd, fileSize - pngEnd.length);
  return file;
}

/** A JPEG file; the marker of its frame differs between baseline and progressive files. */
function jpeg(width: number, height: number, frameMarker = 0xc0): Buffer {
  const metadata = [0xff, 0xe1, 0, 8, 0xff, 0xc0, 1, 2, ...jpegEnd]; // like a preview image, with its own frame and end
  const table = [0xff, 0xc4, 0, 3, 0];
  const frame = Buffer.from([0xff, 0xff, frameMarker, 0, 11, 8, 0, 0, 0, 0, 1, 1, 0x11, 0]);
  frame.writeUInt16BE(height, 6);
  frame.writeUInt16BE(width, 8);
  const scan = [0xff, 0xda, 0, 2, 1, 0xff, 0, 2, 0xff, 0xd0, 3];
  return Buffer.concat([Buffer.from([0xff, 0xd8, ...metadata, ...table]), frame, Buffer.from([...scan, ...jpegEnd])]);
}

function dataUrl(type: string, file: Buffer): string {
  return `data:image/${type};base64,${file.toString('base64')}`;
}

const pngWithExtraBytes = Buffer.concat([png(4, 4), Buffer.from('extra')]);
const jpegWithExtraBytes = Buffer.concat([jpeg(4, 4), Buffer.from('extra')]);
const jpegWithoutFrame = dataUrl('jpeg', Buffer.from([0xff, 0xd8, 0xff, 0xda, 0, 2, 1, 2, ...jpegEnd]));

function problem(logo: unknown): string | undefined {
  const { error } = wiseWeb0001.inputSchema.safeParse({ template: 'invoice/wise-web/0001', currency: 'USD', logo });
  return error?.issues.map(({ path, message }) => `${path.join('.')}: ${message}`).join('\n');
}

describe('logo', () => {
  it.each([
    { name: 'a PNG file', logo: dataUrl('png', png(400, 160)) },
    { name: 'a baseline JPEG file', logo: dataUrl('jpeg', jpeg(400, 160)) },
    { name: 'a progressive JPEG file', logo: dataUrl('jpeg', jpeg(1, 5000, 0xc2)) },
    { name: 'a file of exactly 5 MB', logo: dataUrl('png', png(5000, 1, maxBytes)) },
    { name: 'a PNG file with extra bytes', logo: dataUrl('png', pngWithExtraBytes) },
    { name: 'a JPEG file with extra bytes', logo: dataUrl('jpeg', jpegWithExtraBytes) },
  ])('accepts $name', ({ logo }) => {
    expect(problem(logo)).toBeUndefined();
  });

  it.each([
    { name: 'an SVG file', logo: dataUrl('svg+xml', Buffer.from('<svg/>')) },
    { name: 'a web address', logo: 'https://example.com/logo.png' },
    { name: 'an empty text', logo: '' },
    { name: 'a hidden attribute', logo: `x" onerror="a()" ${dataUrl('png', png(1, 1))}` },
  ])('rejects $name, naming the accepted types', ({ logo }) => {
    expect(problem(logo)).toBe(
      'logo: Must be a PNG or JPEG image that starts with "data:image/png;base64," or "data:image/jpeg;base64,"',
    );
  });

  it.each([
    { name: 'an SVG file called PNG', logo: dataUrl('png', Buffer.from('<svg xmlns="http://www.w3.org/2000/svg"/>')) },
    { name: 'a JPEG file called PNG', logo: dataUrl('png', jpeg(4, 4)) },
    { name: 'a PNG signature without a header', logo: dataUrl('png', Buffer.from(pngSignature)) },
    { name: 'a truncated PNG file', logo: dataUrl('png', png(4, 4, 90).subarray(0, 80)) },
    { name: 'a PNG file cut inside its end', logo: dataUrl('png', png(4, 4).subarray(0, -1)) },
    { name: 'no bytes', logo: 'data:image/png;base64,' },
  ])('rejects $name', ({ logo }) => {
    expect(problem(logo)).toBe('logo: Must be a real PNG file; this one is damaged, incomplete or of another type');
  });

  it.each([
    { name: 'a PNG file called JPEG', logo: dataUrl('jpeg', png(4, 4)) },
    { name: 'a truncated JPEG file', logo: dataUrl('jpeg', jpeg(4, 4).subarray(0, -2)) },
    { name: 'a JPEG file without a frame', logo: jpegWithoutFrame },
  ])('rejects $name', ({ logo }) => {
    expect(problem(logo)).toBe('logo: Must be a real JPEG file; this one is damaged, incomplete or of another type');
  });

  it.each([png(0, 10), png(5001, 10), png(10, 4_294_967_295), jpeg(10, 0)])('rejects a senseless size', (file) => {
    const type = file.at(1) === 0x50 ? 'png' : 'jpeg';

    expect(problem(dataUrl(type, file))).toBe('logo: Must be from 1 to 5000 pixels wide and high');
  });

  it('rejects a file larger than 5 MB', () => {
    const logo = dataUrl('png', png(1, 1, maxBytes + 1));

    expect(problem(logo)).toBe('logo: Must not be larger than 5 MB');
  });

  it.each(['A', 'AAAAA===', 'AA=A', 'AAA', 'AA\nA', '"><script>', 'AAA_'])('rejects %j as Base64', (text) => {
    expect(problem(`data:image/png;base64,${text}`)).toMatch(/^logo: Must be valid Base64/);
  });
});
