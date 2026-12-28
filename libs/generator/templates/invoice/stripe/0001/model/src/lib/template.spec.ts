import { expect, it } from 'vitest';

import { stripe0001 } from '../index';

it('is a version of its own, with its own measures', () => {
  const required = { template: 'invoice/stripe/0001', currency: 'USD' };

  expect(stripe0001.id).toStrictEqual({ documentType: 'invoice', name: 'stripe', version: '0001' });
  expect(stripe0001.inputSchema.safeParse(required).success).toBe(true);
  expect(stripe0001.inputSchema.safeParse({ ...required, template: 'invoice/stripe/0009' }).success).toBe(false);
  expect(stripe0001.styles).toMatch(/^:root {\n {2}--details-gap/m);
});
