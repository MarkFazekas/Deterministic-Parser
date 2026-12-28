import { OpenForm } from '@generator/form/testing';
import { stripe0001 } from '@generator/invoice-stripe-0001-model';
import { expect, it } from 'vitest';

import { StripePage } from './stripe-page';

it('makes documents of its own version', async () => {
  const page = new OpenForm(StripePage);
  await page.open();
  await page.type(page.field('Invoice number'), '0001-22');

  const document = page.instance.toDocument();

  expect(page.element.querySelector('h1')?.textContent).toBe('Stripe invoice');
  expect(document).toMatchObject({ template: 'invoice/stripe/0001', invoiceNumber: '0001-22' });
  expect(stripe0001.inputSchema.safeParse(document).success).toBe(true);
});
