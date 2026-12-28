import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, expect, it } from 'vitest';

import { ExoticIndiaPage } from './exotic-india-page';

const page = new OpenForm(ExoticIndiaPage);

beforeEach(() => page.open());

function totals(): string {
  return page.element.querySelector('dl')?.textContent ?? '';
}

it('shows the amounts as printed, also while another field is wrong', async () => {
  await page.type(page.field('Unit price', page.rows()[0]), '12,35');
  await page.type(page.field('Quantity', page.rows()[0]), '4');
  expect(page.rows()[0]?.textContent).toContain('$49.40');
  expect(totals()).not.toContain('Adjustments');

  await page.type(page.field('Coupon'), '9');
  expect(totals()).toMatch(/\(-\)\$9.*\$40\.40/s);

  await page.type(page.field('Coupon'), '-1');
  expect(totals()).toContain('$49.40');
  expect(page.element.textContent).toContain('Not final');
});

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  await page.type(page.field('Invoice number'), 'INV-1');
  await page.type(page.field('Your address'), 'Brightwater Widgets LLC');
  await page.type(page.field('Billing address'), 'Northfield Test Industries Inc.');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Description', page.rows()[0]), 'Teapot');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

it('lists the errors by the rows of the form, and leads to the first', async () => {
  await page.type(page.field('Coupon'), 'x');
  await page.click('Add item');
  await page.type(page.field('Unit price', page.rows()[1]), 'x');

  expect(page.instance.listErrors()).toStrictEqual([['items', 1, 'unitCost'], ['discount']]);
  page.instance.focusFirstError();
  expect(document.activeElement).toBe(page.field('Unit price', page.rows()[1]));
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/exotic-india/0001',
    currency: 'EUR',
    logo: `data:image/png;base64,${pixel}`,
    clientName: 'Casey Example',
    invoiceNumber: 'INV-1',
    items: [{ description: 'Teapot\nClay', unitCost: '12.50', quantity: '4' }],
    discount: '5',
    sellerAddress: 'Brightwater Widgets LLC\nSample City',
    billingAddress: 'Northfield Test Industries Inc.\nTest Springs',
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Currency').value).toBe('EUR - Euro');
  expect(page.field('Date').value).toBe('');
});
