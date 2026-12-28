import { OpenForm } from '@generator/form/testing';
import { expect, it } from 'vitest';

import { stripe0001Form } from '../index';

it('makes documents of its own version', async () => {
  const page = new OpenForm(stripe0001Form.page);
  await page.open();
  await page.type(page.field('Invoice number'), '0001-22');

  const document = page.instance.toDocument();

  expect(page.element.querySelector('h1')?.textContent).toBe('Stripe invoice');
  expect(document).toMatchObject({ template: 'invoice/stripe/0001', invoiceNumber: '0001-22' });
  expect(stripe0001Form.template.inputSchema.safeParse(document).success).toBe(true);
});
