import { createCanvas, loadImage } from '@napi-rs/canvas';
import { expect, test } from '@playwright/test';

import { joinPages, makeItems, renderPages } from './page-breaks.ts';
import { drawPdf, readPdf } from './read-pdf.ts';
import { findSamples } from './samples.ts';

const template = {
  template: 'invoice/tensoft/0001',
  currency: 'HUF',
  documentNumber: '8614/2027',
  softwareNote: 'Example Billing',
};

const blocks =
  /^Payment method [\s\S]*?^Quantity .*$|^Item (\d+) starts[\s\S]*?^Item \1 ends\n2\.00 .*$|^Sum\/Total: [\s\S]*?^Payable: .*$/gm;

// A page holds fewer than 13 of these items, so every block meets the end of a page.
for (const firstCount of [6, 14, 22]) {
  const counts = Array.from({ length: 8 }, (_, index) => firstCount + index);

  test(`invoices of ${String(firstCount)} to ${String(firstCount + 7)} items split no block`, async ({}, testInfo) => {
    for (const count of counts) {
      const pages = await renderPages({ ...template, items: makeItems(count) }, testInfo.outputPath(String(count)));

      expect(joinPages(pages, blocks, 'Payment')).toEqual([
        ...Array.from({ length: count }, (_, index) => String(index + 1)),
        'Sum/Total:',
      ]);
      for (const page of pages) {
        expect(page).toContain('8614/2027');
        expect(page).toContain('Example Billing');
      }
    }
  });
}

for (const field of ['sellerAddress', 'customerAddress', 'note']) {
  test(`a ${field} of several pages loses no line`, async ({}, testInfo) => {
    const lines = Array.from({ length: 200 }, (_, index) => `Line ${String(index + 1)}.`);
    const pages = await renderPages({ ...template, [field]: lines.join('\n') }, testInfo.outputPath(field));

    expect(pages.length).toBeGreaterThan(2);
    expect(new Set(pages.join('\n').match(/Line \d+\./g))).toEqual(new Set(lines));
    expect(pages.every((page) => page.includes('Example Billing'))).toBe(true);
  });
}

/** Finds the first row or column of each thin line, given which rows or columns are dark from end to end. */
function findLines(isDark: readonly boolean[]): number[] {
  return Array.from(isDark.keys()).filter((index) => isDark[index] === true && isDark[index - 1] !== true);
}

/** Counts the upright lines below each line across the page, down to the next one. A CSS pixel is one pixel. */
async function countUprightLines(png: Buffer): Promise<number[]> {
  const image = await loadImage(png);
  const { width, height } = image;
  const context = createCanvas(width, height).getContext('2d');
  context.drawImage(image, 0, 0);
  const { data } = context.getImageData(0, 0, width, height);
  // The lines are half a pixel thick, so they are grey here.
  const isDark = (column: number, row: number): boolean => (data[(row * width + column) * 4] ?? 255) < 200;
  const [left, right] = [45, 750];
  const rows = findLines(
    Array.from({ length: height }, (_row, row) =>
      Array.from({ length: right - left }, (_column, index) => isDark(left + index, row)).every(Boolean),
    ),
  );
  return rows.map((row, index) => {
    const [top, bottom] = [row + 2, (rows[index + 1] ?? height) - 2];
    const columns = Array.from({ length: width }, (_column, column) =>
      Array.from({ length: bottom - top }, (_row, offset) => isDark(column, top + offset)).every(Boolean),
    );
    return findLines(columns).length;
  });
}

const samples = findSamples().filter(({ name }) => name.startsWith('invoice/tensoft/0001/'));

for (const { name, pdf } of samples) {
  test(`${name} has every line of the boxes, the sums and the bottom`, async () => {
    const pages = await readPdf(pdf);
    const images = await drawPdf(pdf);

    expect(await Promise.all(images.map((image) => countUprightLines(image)))).toEqual(
      pages.map(({ lines }) => [
        ...(lines.includes('INVOICE') ? [3] : []), // around and between the parties
        2, // around the dates
        2, // around the header of the table
        0, // below it
        ...(lines.some((line) => line.startsWith('Sum/Total:')) ? [0] : []),
        0, // above the text of the program
      ]),
    );
  });
}
