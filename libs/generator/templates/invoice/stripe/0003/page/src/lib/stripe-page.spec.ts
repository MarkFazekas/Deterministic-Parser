import { OpenForm } from '@generator/form/testing';
import { expect, it } from 'vitest';

import { stripe0003Form } from '../index';

it('makes documents of its own version', async () => {
  const page = new OpenForm(stripe0003Form.page);
  await page.open();
  await page.type(page.field('Invoice number'), '0001-22');

  const document = page.instance.toDocument();

  expect(page.element.querySelector('h1')?.textContent).toBe('Stripe invoice, design of 2023');
  expect(document).toMatchObject({ template: 'invoice/stripe/0003', invoiceNumber: '0001-22' });
  expect(stripe0003Form.template.inputSchema.safeParse(document).success).toBe(true);
});
