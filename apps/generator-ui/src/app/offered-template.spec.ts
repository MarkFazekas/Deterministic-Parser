import { listTemplates } from '@generator/core';
import { formatTemplateId } from '@generator/shared';
import { expect, it } from 'vitest';

import { offerTemplates, type PageLoader } from './offered-template';
import { templatePages } from './template-pages';

const loadPage: PageLoader = () => Promise.reject(new Error('Offering a template must not load its page'));

it('gives a template with a page its path and readable names', () => {
  expect(offerTemplates({ 'invoice/some-design/0001': loadPage })).toStrictEqual([
    { path: 'invoice/some-design/0001', documentType: 'Invoice', name: 'Some Design / 0001', loadPage },
  ]);
});

it('offers only templates that the core can fill', () => {
  const registered = listTemplates().map((template) => formatTemplateId(template));

  expect(registered).toStrictEqual(expect.arrayContaining(Object.keys(templatePages)));
});
