import { expect, it } from 'vitest';

import { listTemplates } from '../index';

it('lists every template version', () => {
  expect(listTemplates()).toStrictEqual([{ documentType: 'invoice', name: 'wise-web', version: '0001' }]);
});
