import type { Box } from '../pdf/matrix.ts';
import type { EmbeddedFont, PdfContent } from '../pdf/open-pdf.ts';
import type { PageContent } from '../pdf/page-content.ts';
import { joinGlyphs } from '../pdf/text-lines.ts';

/** The measurements of a PDF as compact text: one line for each text, fill, line and image, in the order of painting. */
export function describePdf({ pageCount, pages, fonts, metadata, attachments, links }: PdfContent): string {
  return [
    `${String(pageCount)} page(s), all lengths in points from the top left corner`,
    ...Object.entries(metadata).map(([name, text]) => `${name}: ${text}`),
    ...attachments.map((name) => `attached file: ${name}`),
    ...links.map((address) => `link: ${address}`),
    ...describeFonts(fonts),
    ...pages.flatMap((page, index) => describePage(page, index + 1)),
    '',
  ].join('\n');
}

function describeFonts(fonts: readonly EmbeddedFont[]): string[] {
  return fonts.map(({ name, file }) => `font: ${name || 'without name'}${file === '' ? ', not embedded' : ''}`);
}

function describePage({ width, height, glyphs, shapes, images }: PageContent, number: number): string[] {
  return [
    '',
    `## Page ${String(number)}: ${joinLengths(width)} x ${joinLengths(height)}`,
    '',
    'x baseline width | size font colour | text',
    ...joinGlyphs(glyphs).map(({ x, y, width: length, size, angle, font, color, text }) =>
      [
        joinLengths(x, y, length),
        `${joinLengths(size)} ${font} ${color}${angle === 0 ? '' : ' turned '.concat(String(angle))}`,
        text,
      ].join(' | '),
    ),
    '',
    'x y width height',
    ...shapes.map((shape) => `${describeBox(shape)} ${shape.kind} ${shape.color}`),
    ...images.map((image) => `${describeBox(image)} image`),
  ];
}

function describeBox({ x, y, width, height }: Box): string {
  return joinLengths(x, y, width, height);
}

function joinLengths(...lengths: readonly number[]): string {
  return lengths.map((length) => String(Math.round(length * 10) / 10)).join(' ');
}
