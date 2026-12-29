import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { ThrivecartPage } from './thrivecart-page';

const page = new OpenForm(ThrivecartPage);

beforeEach(() => page.open());

function totals(): string {
  return page.element.querySelector('dl')?.textContent ?? '';
}

describe('totals', () => {
  it('follow the prices although another number is wrong, and say that they are not final', async () => {
    await page.type(page.field('Price', page.rows()[0]), '12,5');
    expect(totals()).not.toContain('Subtotal');
    expect(page.element.textContent).not.toContain('Not final');
    await page.type(page.field('Tax rate'), '-1');

    expect(totals()).toContain('$12.50');
    expect(page.element.textContent).toContain('Not final');
  });

  it('leave out later payments, also a wrong one', async () => {
    await page.type(page.field('Price', page.rows()[0]), '64');
    await page.type(page.field('Amount of each', page.rows()[0]), '18.505');

    expect(totals()).toContain('$64.00');
    expect(page.element.textContent).not.toContain('Not final');
    expect(page.instance.listErrors()).toStrictEqual([['items', 0, 'laterPrice']]);
  });

  it('are not final with a wrong price', async () => {
    await page.type(page.field('Price', page.rows()[0]), 'x');

    expect(page.element.textContent).toContain('Not final');
  });
});

it('adds and removes items, with the focus on the next one', async () => {
  await page.click('Add item');
  expect(page.rows()).toHaveLength(2);
  expect(document.activeElement).toBe(page.field('Description', page.rows()[1]));

  await page.click('Remove item 1');
  expect(document.activeElement).toBe(page.field('Description', page.rows()[0]));
  await page.click('Remove item 1');
  expect(page.rows()).toHaveLength(0);
  expect(document.activeElement).toBe(page.button('Add item'));
});

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Invoice number'), '000020417');
  await page.type(page.field('Seller name'), 'Brightwater Art School');
  await page.type(page.field('Buyer name'), 'Casey Example');
  await page.type(page.field('Description', page.rows()[0]), 'Pottery');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('Tax rate'), 'x');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('Tax rate'));
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/thrivecart/0001',
    currency: 'EUR',
    sellerName: 'Brightwater Art School',
    logo: `data:image/png;base64,${pixel}`,
    items: [{ description: 'Pottery', price: '12.50', laterPayment: 'Monthly payments', laterPrice: '18.50' }],
    taxRate: '8.25',
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Date').value).toBe('');
});
