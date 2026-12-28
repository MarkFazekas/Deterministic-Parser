import { expect, it } from 'vitest';

import { listTemplates } from './template-folder.ts';

const templates = 'libs/generator/templates';
const all = [`${templates}/invoice/acme-web/0001/a.ts`, `${templates}/invoice/other/0001/a.ts`];

it.each([
  [`${templates}/invoice/acme-web/0001/page/a.ts`, ['invoice/acme-web/0001']],
  [`${templates}/invoice/new/0001/a.ts`, ['invoice/new/0001']],
  ['apps/generator-ui-e2e/src/invoice-acme-web-0001/form.spec.ts', ['invoice/acme-web/0001']],
  ['libs/generator/core/src/lib/fill-other.spec.ts', ['invoice/other/0001']],
  ['libs/parser/src/deterministic_parser/schemas/invoice/acme_web/v0001/schema.py', ['invoice/acme-web/0001']],
  ['libs/parser/tests/cases/shipped/invoice/acme-web/0001/two-pages/document.pdf', ['invoice/acme-web/0001']],
  ['docs/another.md', []],
])('finds the templates of %s', (file, owners) => {
  expect(listTemplates([file], all)).toStrictEqual(owners);
});
