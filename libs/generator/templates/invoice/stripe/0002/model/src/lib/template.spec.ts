import { expect, it } from 'vitest';

import { stripe0002 } from '../index';

it('is a version of its own, with its own measures', () => {
  const required = { template: 'invoice/stripe/0002', currency: 'USD' };

  expect(stripe0002.id).toStrictEqual({ documentType: 'invoice', name: 'stripe', version: '0002' });
  expect(stripe0002.inputSchema.safeParse(required).success).toBe(true);
  expect(stripe0002.inputSchema.safeParse({ ...required, template: 'invoice/stripe/0009' }).success).toBe(false);
  expect(stripe0002.styles).toMatch(/^:root {\n {2}--details-gap/m);
});
