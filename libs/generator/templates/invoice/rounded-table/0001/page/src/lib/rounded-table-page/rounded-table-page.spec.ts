import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { RoundedTablePage } from './rounded-table-page';

const page = new OpenForm(RoundedTablePage);

beforeEach(() => page.open());

async function chooseCreditInvoice(): Promise<void> {
  const field = page.field('Kind');
  field.value = 'credit-invoice';
  field.dispatchEvent(new Event('change'));
  field.dispatchEvent(new Event('input'));
  await page.settle();
}

function totals(): string {
  return page.element.querySelector('dl')?.textContent ?? '';
}

describe('totals', () => {
  it('have the prices, the shipping and the VAT', async () => {
    await page.type(page.field('Price', page.rows()[0]), '12,5');
    await page.type(page.field('Quantity', page.rows()[0]), '4');
    await page.type(page.field('Shipping and packaging'), '14');
    await page.type(page.field('VAT rate'), '25');

    expect(totals()).toContain('€64.00');
    expect(totals()).toContain('VAT 25%');
    expect(totals()).toContain('€80.00');
    expect(page.element.textContent).not.toContain('Not final');
  });

  it.each(['Quantity', 'Price', 'Shipping and packaging', 'VAT rate'])(
    'are not final with a wrong %s',
    async (label) => {
      await page.type(page.field(label), 'x');

      expect(page.element.textContent).toContain('Not final');
    },
  );

  it('turn their sign in a credit invoice, in which a row can have another VAT', async () => {
    await page.type(page.field('Price', page.rows()[0]), '64');
    expect(page.rows()[0]?.querySelectorAll('label')).toHaveLength(3);
    await chooseCreditInvoice();
    await page.type(page.field('VAT', page.rows()[0]), '16');

    expect(totals()).toContain('€-80.00');
  });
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

it('names the empty important fields, and the original invoice only in a credit invoice', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Invoice number'), 'BW-270417');
  await page.type(page.field('Seller name'), 'Brightwater Garden Goods');
  await page.type(page.field('Buyer name'), 'Casey Example');
  await page.type(page.field('Product', page.rows()[0]), 'Oak bench');
  expect(section?.textContent.trim()).toBe('Every important field is filled in.');

  await chooseCreditInvoice();
  expect(section?.textContent).toContain('Number of the original invoice');
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('VAT rate'), 'x');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('VAT rate'));
  expect(page.instance.listErrors()).toStrictEqual([['taxRate']]);
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/rounded-table/0001',
    currency: 'USD',
    settings: { invoiceKind: 'credit-invoice' },
    logo: `data:image/png;base64,${pixel}`,
    recipientName: 'Jamie Example',
    orderDate: '2027-03-05',
    originalInvoiceNumber: 'BW-270398',
    items: [{ description: 'Oak bench', quantity: '2', unitCost: '12.50', tax: '3.50' }],
    shipping: '8',
    taxRate: '8.25',
    sellerNumbers: 'Bank code: TESTGB00',
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Invoice date').value).toBe('');
});
