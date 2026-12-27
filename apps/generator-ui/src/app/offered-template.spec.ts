import { describe, expect, it } from 'vitest';

import { offerTemplates, type PageLoader } from './offered-template';

const loadPage: PageLoader = () => Promise.reject(new Error('Offering a template must not load its page'));

describe('offerTemplates', () => {
  it('gives a registered template with a page its path and a readable label', () => {
    const templates = [{ documentType: 'invoice', name: 'some-design', version: '0001' }];

    expect(offerTemplates(templates, { 'invoice/some-design/0001': loadPage })).toStrictEqual([
      { path: 'invoice/some-design/0001', label: 'Invoice / Some Design / 0001', loadPage },
    ]);
  });

  it('leaves out a template without a page', () => {
    const templates = [{ documentType: 'invoice', name: 'some-design', version: '0002' }];

    expect(offerTemplates(templates, { 'invoice/some-design/0001': loadPage })).toStrictEqual([]);
  });
});
