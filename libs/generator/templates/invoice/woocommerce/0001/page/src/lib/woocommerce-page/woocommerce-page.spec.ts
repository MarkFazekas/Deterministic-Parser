import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, expect, it } from 'vitest';

import { WoocommercePage } from './woocommerce-page';

const page = new OpenForm(WoocommercePage);

beforeEach(() => page.open());

function totals(): string {
  return page.element.querySelector('dl')?.textContent ?? '';
}

it('adds up the prices, whatever the quantity is', async () => {
  await page.type(page.field('Price', page.rows()[0]), '12,5');
  await page.type(page.field('Quantity', page.rows()[0]), 'x');

  expect(totals()).toContain('Subtotal');
  expect(totals()).toContain('12.50 $');
  expect(page.element.textContent).not.toContain('Not final');
  expect(page.instance.listErrors()).toStrictEqual([['items', 0, 'quantity']]);
});

it('says that the totals are not final with a wrong price', async () => {
  await page.type(page.field('Price', page.rows()[0]), '12.505');

  expect(page.element.textContent).toContain('Not final');
});

it('adds and removes items, with the focus on the next one', async () => {
  await page.click('Add item');
  expect(page.rows()).toHaveLength(2);
  expect(document.activeElement).toBe(page.field('Product', page.rows()[1]));

  await page.click('Remove item 1');
  expect(document.activeElement).toBe(page.field('Product', page.rows()[0]));
  await page.click('Remove item 1');
  expect(page.rows()).toHaveLength(0);
  expect(document.activeElement).toBe(page.button('Add item'));
});

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Invoice number'), 'BW202700417');
  await page.type(page.field('Seller name'), 'Brightwater Ceramics');
  await page.type(page.field('Buyer name'), 'Casey Example');
  await page.type(page.field('Product', page.rows()[0]), 'Clay teapot');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('Price', page.rows()[0]), 'x');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('Price', page.rows()[0]));
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/woocommerce/0001',
    currency: 'EUR',
    logo: `data:image/png;base64,${pixel}`,
    sellerName: 'Brightwater Ceramics',
    customerTaxNumber: 'EX000000200',
    orderDate: '2027-03-08',
    footerText: 'BIC: TESTGB00',
    items: [{ description: 'Clay teapot', quantity: '2', price: '12.50' }],
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Invoice date').value).toBe('');
});
