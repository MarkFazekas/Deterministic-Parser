import { createHash } from 'node:crypto';

import { expect, type Page } from '@playwright/test';

import { type Printout, recordPrintouts } from './record-printouts';
import { runCli } from './run-cli';

/** Chooses the print button and returns the only document that the browser prints. */
export async function printForm(page: Page): Promise<Printout> {
  const printouts = await recordPrintouts(page);
  await page.getByRole('button', { name: 'Print or save as PDF' }).press('Enter');
  await expect.poll(() => printouts.evaluate(({ length }) => length)).toBe(1);
  const [printout = { html: '', titles: [] }] = await printouts.jsonValue();
  return printout;
}

/** Prints the open form, and returns the document in a form that can be compared with `fillWithCore`. */
export async function printForComparison(page: Page): Promise<string> {
  const { html } = await printForm(page);
  return condense(html);
}

/** The document that the core makes of an input file. */
export async function fillWithCore(page: Page, file: string): Promise<string> {
  return condense(await normalize(page, runCli('fill', file)));
}

/** Writes an HTML document as the browser does after reading it. */
function normalize(page: Page, html: string): Promise<string> {
  return page.evaluate(
    (source) => new DOMParser().parseFromString(source, 'text/html').documentElement.outerHTML,
    html,
  );
}

/** Leaves out the title, which becomes a file name, and replaces fonts and images by hashes to keep a failure readable. */
function condense(html: string): string {
  return html
    .replace(/<title>.*<\/title>/, '')
    .replaceAll(/(?<=;base64,)[\w+/=]+/g, (data) => createHash('sha256').update(data).digest('hex'));
}
