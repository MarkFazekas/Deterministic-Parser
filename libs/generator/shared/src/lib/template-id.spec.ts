import { expect, it } from 'vitest';

import { formatTemplateId } from './template-id';

it('joins document type, name and version with slashes', () => {
  expect(formatTemplateId({ documentType: 'invoice', name: 'example', version: '0001' })).toBe('invoice/example/0001');
});
