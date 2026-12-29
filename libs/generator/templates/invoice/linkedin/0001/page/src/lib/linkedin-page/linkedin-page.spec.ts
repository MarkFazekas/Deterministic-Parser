import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { LinkedinPage } from './linkedin-page';

const page = new OpenForm(LinkedinPage);

beforeEach(() => page.open());

function totals(): string {
  return page.element.querySelector('dl')?.textContent ?? '';
}

describe('amounts', () => {
  it('subtract the discount and add the tax', async () => {
    await page.type(page.field('Unit price', page.rows()[0]), '80');
    await page.type(page.field('Discount'), '2,5');
    await page.type(page.field('VAT rate'), '20');

    expect(totals()).toContain('USD77.50');
    expect(totals()).toContain('VAT 20%');
    expect(totals()).toContain('USD93.00');
    expect(page.element.textContent).not.toContain('Not final');
  });

  it('refuse a discount that is larger than the items', async () => {
    await page.type(page.field('Unit price', page.rows()[0]), '10');
    await page.type(page.field('Discount'), '11');

    expect(page.element.textContent).toContain('Must not be larger than the sum of the items, which is 10.00');
    expect(page.element.textContent).toContain('Not final');
    expect(page.instance.listErrors()).toStrictEqual([['discount']]);
  });
});

it('warns that the end of the offer needs the price after it', async () => {
  const warning = 'Prints only with the price of each later month.';
  await page.type(page.field('End of the offer'), '2027-06-09');
  expect(page.element.textContent).toContain(warning);

  await page.type(page.field('Price of each later month'), '64');

  expect(page.element.textContent).not.toContain(warning);
  expect(page.element.textContent).toContain('June 9, 2027');
});

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  await page.type(page.field('Invoice number'), '700000020417');
  await page.type(page.field('Issuer name'), 'Brightwater Networks Ltd.');
  await page.type(page.field('Buyer name'), 'Casey Example');
  expect(section?.textContent).toContain('Items');
  await page.type(page.field('Description', page.rows()[0]), 'Premium Plan');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

describe('for the shell', () => {
  it('lists the errors by the rows of the form, and leads to the first', async () => {
    await page.type(page.field('Discount'), 'x');
    await page.click('Add item');
    await page.type(page.field('Unit price', page.rows()[1]), 'x');

    expect(page.instance.listErrors()).toStrictEqual([['items', 1, 'unitCost'], ['discount']]);
    page.instance.focusFirstError();
    expect(document.activeElement).toBe(page.field('Unit price', page.rows()[1]));
  });

  it('fills in every field from a document', async () => {
    const saved = {
      template: 'invoice/linkedin/0001',
      currency: 'EUR',
      logo: `data:image/png;base64,${pixel}`,
      invoiceNumber: '700000020417',
      items: [{ description: 'Premium Plan', unitCost: '12.50', quantity: '4' }],
      discount: '5',
      renewalPrice: '12.50',
    };
    page.instance.loadDocument(saved);
    await page.settle();

    expect(page.instance.toDocument()).toStrictEqual(saved);
    expect(page.field('Effective date').value).toBe('');
  });
});
