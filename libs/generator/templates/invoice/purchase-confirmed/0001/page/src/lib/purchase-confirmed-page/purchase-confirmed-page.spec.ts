import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, expect, it } from 'vitest';

import { PurchaseConfirmedPage } from './purchase-confirmed-page';

const page = new OpenForm(PurchaseConfirmedPage);

beforeEach(() => page.open());

function totals(): string | undefined {
  return page.element.querySelector('dl')?.textContent;
}

it('calculates although another number is wrong, and says that it is not final', async () => {
  await page.type(page.field('Price'), '64');
  expect(page.element.textContent).not.toContain('Not final');
  await page.type(page.field('Tax rate'), '-1');

  expect(totals()).toContain('Total paid');
  expect(totals()).toContain('$64.00');
  expect(page.element.textContent).toContain('Not final');
});

it('shows a discount that is too large at its field', async () => {
  await page.type(page.field('Price'), '10');
  await page.type(page.field('Discount amount'), '11');

  expect(page.element.textContent).toContain('Must not be larger than the price, which is 10');
  expect(page.instance.listErrors()).toStrictEqual([['discount']]);
});

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Product name');

  await page.type(page.field('Seller name'), 'Brightwater Art School');
  await page.type(page.field('Buyer name'), 'Casey Example');
  await page.type(page.field('Invoice number'), '20417');
  await page.type(page.field('Product name'), 'Pottery');
  await page.type(page.field('Price'), '64');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('Discount amount'), 'x');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('Discount amount'));
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/purchase-confirmed/0001',
    currency: 'EUR',
    sellerName: 'Brightwater Art School',
    logo: `data:image/png;base64,${pixel}`,
    productImage: `data:image/png;base64,${pixel}`,
    price: '12.50',
    discountRate: '10',
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Date').value).toBe('');
});
