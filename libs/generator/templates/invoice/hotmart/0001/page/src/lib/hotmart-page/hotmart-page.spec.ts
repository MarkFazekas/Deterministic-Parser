import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { HotmartPage } from './hotmart-page';

const page = new OpenForm(HotmartPage);

beforeEach(() => page.open());

function totals(): string {
  return page.element.querySelector('dl')?.textContent ?? '';
}

describe('amounts', () => {
  it('add the tax and the installment fee', async () => {
    await page.type(page.field('Unit price', page.rows()[0]), '80');
    await page.type(page.field('Tax rate'), '10');
    await page.type(page.field('Installment fee'), '2,5');

    expect(totals()).toContain('VAT Total (10.00%)');
    expect(totals()).toContain('€ 90.50');
    expect(page.element.textContent).not.toContain('Not final');
  });

  it('follow the items although another field is wrong', async () => {
    await page.type(page.field('Installment fee'), '0.005');
    await page.type(page.field('Unit price', page.rows()[0]), '12,5');
    await page.type(page.field('Quantity', page.rows()[0]), '40');

    expect(page.rows()[0]?.textContent).toContain('€ 500.00');
    expect(page.element.textContent).toContain('Must not have more than 2 decimals, like every amount in EUR');
    expect(page.element.textContent).toContain('Not final');
  });
});

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  await page.type(page.field('Invoice number'), 'INV-1');
  await page.type(page.field('Your name'), 'Brightwater Courses Ltd');
  await page.type(page.field('Client name'), 'Northfield Test Industries Inc.');
  expect(section?.textContent).toContain('Items');
  await page.type(page.field('Description', page.rows()[0]), 'Course');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

describe('for the shell', () => {
  it('lists the errors by the rows of the form, and leads to the first', async () => {
    await page.type(page.field('Tax rate'), 'x');
    await page.click('Add item');
    await page.type(page.field('Unit price', page.rows()[1]), 'x');

    expect(page.instance.listErrors()).toStrictEqual([['items', 1, 'unitCost'], ['taxRate']]);
    page.instance.focusFirstError();
    expect(document.activeElement).toBe(page.field('Unit price', page.rows()[1]));
  });

  it('fills in every field from a document', async () => {
    const saved = {
      template: 'invoice/hotmart/0001',
      currency: 'USD',
      settings: { rounding: 'at-end', dateFormat: 'YYYY-MM-DD' },
      logo: `data:image/png;base64,${pixel}`,
      invoiceNumber: 'INV-1',
      items: [{ description: 'Course', unitCost: '12.50', quantity: '4' }],
      taxRate: '8.25',
    };
    page.instance.loadDocument(saved);
    await page.settle();

    expect(page.instance.toDocument()).toStrictEqual(saved);
    expect(page.field('Currency').value).toBe('USD - US Dollar');
    expect(page.field('Date of issue').value).toBe('');
  });
});
