import { globSync, readFileSync } from 'node:fs';
import path from 'node:path';

import { unpublishedTemplates } from '@generator/core/unpublished-templates';

import { loadFile } from './document-files';
import { expectPublishedTemplates } from './offered-templates';
import { listSamples } from './samples';
import { expect, test } from './test';

const root = path.join(import.meta.dirname, '../../..');

/** Reads all files that match, as one text. */
function readAll(pattern: string, isWanted: (file: string) => boolean = () => true): string {
  const files = globSync(pattern, { cwd: root }).filter((file) => !file.endsWith('.spec.ts') && isWanted(file));
  return files.map((file) => readFileSync(path.join(root, file), 'utf8')).join('\n');
}

/** Reads source files, with every text in one piece that the code puts together over several lines. */
function readSource(pattern: string, isWanted?: (file: string) => boolean): string {
  return readAll(pattern, isWanted).replaceAll(/' \+\s+'/g, '');
}

/** Finds phrases of several words. They are free of signs that a build writes in another way, such as quotes. */
function findPhrases(source: string): string[] {
  const candidates = source.match(/[a-z][a-z ,]{13,}[a-z]/gi) ?? [];
  return [...new Set(candidates)].filter((phrase) => phrase.includes(' '));
}

// By name, because the other tests only follow the list. A public page must not make payment confirmations.
test('Card Payment is not published', async ({ page }) => {
  expect(unpublishedTemplates).toContain('transaction-statement/card-payment/0001');

  await page.goto('./');
  await expectPublishedTemplates(page);
  await expect(page.getByRole('link', { name: 'Card Payment' })).toHaveCount(0);
});

for (const template of unpublishedTemplates) {
  test(`the published files have no text of ${template}`, async ({ page }) => {
    await page.goto('./');
    const folder = `libs/generator/templates/${template}/`;
    const ownSource = readSource(`${folder}{model,page}/src/**/*.{ts,html,liquid}`);
    const otherSource = readSource('{libs/generator,apps/generator-ui}/**/*.{ts,html,liquid}', (file) => {
      return !file.startsWith(folder);
    });
    const localBuild = readAll('dist/apps/generator-ui-local/**/*.{js,html,css}');
    // Without comments, which no build has, and without what another template says too.
    const texts = findPhrases(ownSource).filter((text) => localBuild.includes(text) && !otherSource.includes(text));
    expect(texts.length, 'the search finds the texts in a build that has them').toBeGreaterThan(50);

    const published = readAll('dist/apps/site/{index.html,generator/**/*.*}');

    expect(published).toContain('Wise Web invoice');
    expect(texts.filter((text) => published.includes(text))).toStrictEqual([]);
  });

  test(`the published site does not offer ${template}, and says so when a file needs it`, async ({ page }) => {
    await page.goto(`./#/${template}`);
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Choose a template');
    await expectPublishedTemplates(page);

    await loadFile(page, listSamples(template)[0] ?? '');

    await expect(page.getByRole('alert')).toContainText(
      `It needs the template “${template}”, which works only when you run the Document Generator on your own computer.`,
    );
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Choose a template');
  });
}
