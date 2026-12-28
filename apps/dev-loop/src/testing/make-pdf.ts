// cspell:ignore Flate nendobj nstartxref -- names in a PDF

import { deflateSync } from 'node:zlib';

/** What a small PDF for a test contains. The drawing instructions can use the fonts `/F1` and `/F2` and the image `/Im`. */
export interface PdfParts {
  /** The drawing instructions of each page. */
  readonly pages: readonly string[];
  /** Width and height in points. */
  readonly paper?: readonly [number, number];
  readonly properties?: string;
  /** Gray, red, green and blue values from 0 to 255: three bytes for each pixel. */
  readonly image?: { readonly width: number; readonly height: number; readonly data: Uint8Array };
  /** More resources, such as patterns. */
  readonly resources?: string;
  /** More entries of the document, such as attached files. */
  readonly catalogEntries?: string;
  /** More entries for each page, such as annotations. */
  readonly pageEntries?: string;
  /** More objects, from number 10 on. */
  readonly objects?: readonly string[];
}

/** Makes a PDF by hand, so that a test knows every number in it. */
export function makePdf({
  pages,
  paper = [200, 100],
  properties = '',
  image,
  resources = '',
  catalogEntries = '',
  pageEntries = '',
  objects = [],
}: PdfParts): Buffer {
  const firstPage = 10 + objects.length;
  const pageIds = pages.map((_, index) => firstPage + index * 2);
  const pixels = image ?? { width: 1, height: 1, data: Uint8Array.of(0, 0, 0) };
  const bodies = [
    `<< /Type /Catalog /Pages 2 0 R ${catalogEntries} >>`,
    `<< /Type /Pages /Count ${String(pages.length)} /Kids [${pageIds.map((id) => String(id).concat(' 0 R')).join(' ')}] >>`,
    '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',
    '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>',
    makeStream(
      `/Type /XObject /Subtype /Image /Width ${String(pixels.width)} /Height ${String(pixels.height)} ` +
        '/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode',
      deflateSync(pixels.data).toString('latin1'),
    ),
    `<< ${properties} >>`,
    '<< /Type /ExtGState /LW 4 /Font [4 0 R 20] >>',
    makeStream('/Type /XObject /Subtype /Form /BBox [0 0 50 50] /Matrix [1 0 0 1 10 10]', '0 0 5 5 re f'),
    makeStream('/Type /XObject /Subtype /Image /ImageMask true /Width 1 /Height 1', '\0'),
    ...objects,
    ...pages.flatMap((instructions, index) => [
      `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${paper.join(' ')}] /Contents ${String(firstPage + index * 2 + 1)} 0 R ` +
        '/Resources << /Font << /F1 3 0 R /F2 4 0 R >> /XObject << /Im 5 0 R /Fm 8 0 R /Mask 9 0 R >> ' +
        `/ExtGState << /Gs 7 0 R >> ${resources} >> ${pageEntries} >>`,
      makeStream('', instructions),
    ]),
  ];
  return joinObjects(bodies);
}

/** A stream object with its entries and its content. */
export function makeStream(entries: string, body: string): string {
  return `<< ${entries} /Length ${String(body.length)} >>\nstream\n${body}\nendstream`;
}

function joinObjects(bodies: readonly string[]): Buffer {
  let text = '%PDF-1.7\n';
  const offsets = bodies.map((body, index) => {
    const offset = text.length;
    text += `${String(index + 1)} 0 obj\n${body}\nendobj\n`;
    return `${String(offset).padStart(10, '0')} 00000 n \n`;
  });
  const size = String(bodies.length + 1);
  text += `xref\n0 ${size}\n0000000000 65535 f \n${offsets.join('')}`;
  text += `trailer\n<< /Size ${size} /Root 1 0 R /Info 6 0 R >>\nstartxref\n${String(text.lastIndexOf('xref\n0 '))}\n%%EOF\n`;
  return Buffer.from(text, 'latin1');
}

/** Drawing instructions for lines of text, from the bottom left corner of the page. */
export function write(...lines: readonly (readonly [x: number, y: number, text: string, size?: number])[]): string {
  return lines
    .map(([x, y, text, size = 10]) => `BT /F1 ${String(size)} Tf ${String(x)} ${String(y)} Td (${text}) Tj ET`)
    .join('\n');
}

/** An image with enough detail to be recognised, made of coloured squares. */
export function makePicture(width: number, height: number): { width: number; height: number; data: Uint8Array } {
  const data = Uint8Array.from({ length: width * height * 3 }, (_, index) => {
    const pixel = Math.floor(index / 3);
    const column = Math.floor(((pixel % width) * 9) / width);
    const row = Math.floor((Math.floor(pixel / width) * 8) / height);
    return (column * 97 + row * 61 + column * row * 31) % 256;
  });
  return { width, height, data };
}
