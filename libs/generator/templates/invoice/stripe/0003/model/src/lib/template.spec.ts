import { expect, it } from 'vitest';

import { stripe0003 } from '../index';

it('is a version of its own, with its own measures', () => {
  const required = { template: 'invoice/stripe/0003', currency: 'USD' };

  expect(stripe0003.id).toStrictEqual({ documentType: 'invoice', name: 'stripe', version: '0003' });
  expect(stripe0003.inputSchema.safeParse(required).success).toBe(true);
  expect(stripe0003.inputSchema.safeParse({ ...required, template: 'invoice/stripe/0009' }).success).toBe(false);
  expect(stripe0003.styles).toMatch(/^:root {\n {2}--details-gap/m);
});
