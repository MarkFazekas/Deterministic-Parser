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

it('says that the invoice prints as paid', () => {
  expect(page.element.textContent).toContain('The invoice always prints as paid in full');
});

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  await page.type(page.field('Invoice number'), '400000020417');
  await page.type(page.field('Issuer name'), 'Brightwater Networks Ltd.');
  await page.type(page.field('Buyer name'), 'Casey Example');
  expect(section?.textContent).toContain('Items');
  await page.type(page.field('Description', page.rows()[0]), 'Design Library');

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
      invoiceNumber: '400000020417',
      items: [{ description: 'Design Library', unitCost: '12.50', quantity: '4' }],
      discount: '5',
      renewalNote: 'It ends on the [billing page].',
    };
    page.instance.loadDocument(saved);
    await page.settle();

    expect(page.instance.toDocument()).toStrictEqual(saved);
    expect(page.field('Effective date').value).toBe('');
  });
});
