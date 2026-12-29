import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { TermsAndNotesPage } from './terms-and-notes-page';

const page = new OpenForm(TermsAndNotesPage);

beforeEach(() => page.open());

function totals(): string {
  return page.element.querySelector('dl')?.textContent ?? '';
}

describe('amounts', () => {
  it('subtract the discount', async () => {
    await page.type(page.field('Unit price', page.rows()[0]), '80');
    await page.type(page.field('Discount'), '2,5');

    expect(totals()).toContain('Amount Paid (USD)');
    expect(totals()).toContain('-$2.50');
    expect(totals()).toContain('$77.50');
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

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  await page.type(page.field('Receipt number'), 'RCT-20417');
  await page.type(page.field('Seller name'), 'Brightwater Art School');
  await page.type(page.field('Buyer name'), 'Casey Example');
  expect(section?.textContent).toContain('Items');
  await page.type(page.field('Description', page.rows()[0]), 'Pottery');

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
      template: 'invoice/terms-and-notes/0001',
      currency: 'EUR',
      settings: { showTotal: false },
      logo: `data:image/png;base64,${pixel}`,
      receiptNumber: 'RCT-20417',
      items: [{ description: 'Pottery', unitCost: '12.50', quantity: '4' }],
      discount: '5',
    };
    page.instance.loadDocument(saved);
    await page.settle();

    expect(page.instance.toDocument()).toStrictEqual(saved);
    expect(totals()).not.toContain('Total (EUR)');
    expect(page.field('Date of payment').value).toBe('');
  });
});
