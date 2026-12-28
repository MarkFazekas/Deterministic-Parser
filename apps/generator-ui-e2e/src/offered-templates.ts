import { globSync } from 'node:fs';
import path from 'node:path';

import { unpublishedTemplates } from '@generator/core/unpublished-templates';
import { expect, type Locator, type Page } from '@playwright/test';

const templates = path.join(import.meta.dirname, '../../../libs/generator/templates');

/**
 * Every template version with a page that may be published, such as `invoice/wise-web/0001`. It comes from the folders
 * and not from the list of the UI, so that a page that nobody added there is noticed. What versions share is no page of
 * its own.
 */
const publishedTemplates = globSync('*/*/[0-9]*/page/project.json', { cwd: templates })
  .map((file) => path.dirname(path.dirname(file)).replaceAll('\\', '/'))
  .filter((template) => unpublishedTemplates.every((unpublished) => unpublished !== template));

/** Expects the start page to offer exactly the published templates, in any order, below their document types. */
export async function expectPublishedTemplates(page: Page): Promise<void> {
  const picker = page.getByRole('navigation', { name: 'Templates' });
  const names = publishedTemplates.map((template) => template.split('/').map((part) => toTitle(part)));
  const documentTypes = new Set(names.map(([documentType = '']) => documentType));
  await expectTexts(picker.getByRole('heading', { level: 2 }), [...documentTypes]);
  await expectTexts(
    picker.getByRole('link'),
    names.map(([, ...name]) => name.join(' / ')),
  );
}

async function expectTexts(elements: Locator, texts: readonly string[]): Promise<void> {
  await expect(elements).toHaveCount(texts.length);
  const shown = await elements.allTextContents();
  expect(new Set(shown.map((text) => text.trim()))).toStrictEqual(new Set(texts));
}

/** Turns `wise-web` into `Wise Web`. */
function toTitle(slug: string): string {
  return slug
    .split('-')
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
}
