import { expect, it } from 'vitest';

import { describeInput } from '../index';

it('describes the input before the defaults are filled in', () => {
  expect(describeInput('invoice/wise-web/0001')).toMatchObject({
    ok: true,
    jsonSchema: { required: ['template', 'currency'], additionalProperties: false },
  });
});

it('reports an unknown template', () => {
  expect(describeInput('other')).toMatchObject({ ok: false, reason: 'unknown-template' });
});
