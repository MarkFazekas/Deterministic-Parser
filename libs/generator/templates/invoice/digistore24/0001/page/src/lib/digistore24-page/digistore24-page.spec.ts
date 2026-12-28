import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { Digistore24Page } from './digistore24-page';

const page = new OpenForm(Digistore24Page);

beforeEach(() => page.open());

async function chooseCreditNote(): Promise<void> {
  const field = page.field('Kind');
  field.value = 'credit-note';
  field.dispatchEvent(new Event('change'));
  field.dispatchEvent(new Event('input'));
  await page.settle();
}

function totals(): string {
  return page.element.querySelector('dl')?.textContent ?? '';
}

describe('amounts', () => {
  it('follow the items although another field is wrong', async () => {
    await page.type(page.field('Tax rate'), '-1');
    await page.type(page.field('Unit price', page.rows()[0]), '12,5');
    await page.type(page.field('Quantity', page.rows()[0]), '40');

    expect(page.rows()[0]?.textContent).toContain('USD 500.00');
    expect(totals()).toContain('USD 500.00');
    expect(totals()).not.toContain('Discount');
    expect(page.element.textContent).toContain('Not final');
  });

  it('take a discount as an amount or in percent', async () => {
    await page.type(page.field('Unit price', page.rows()[0]), '80');
    await page.type(page.field('Discount in percent'), '10');
    expect(totals()).toContain('USD -8.00');

    await page.type(page.field('Discount as an amount'), '5');
    expect(page.element.textContent).toContain('Must be left out when the discount is given as an amount');
  });

  it('turn their sign and labels in a credit note', async () => {
    await page.type(page.field('Unit price', page.rows()[0]), '80');
    expect(totals()).toContain('Total sum');
    await chooseCreditNote();

    expect(totals()).toContain('Payout amount');
    expect(totals()).toContain('USD -80.00');
  });
});

it('names the empty important fields, and the original invoice only in a credit note', async () => {
  const section = page.element.querySelector('gen-open-points');
  await page.type(page.field('Number'), 'INV-1');
  await page.type(page.field('Your name'), 'Brightwater Courses Ltd');
  await page.type(page.field('Client name'), 'Northfield Test Industries Inc.');
  expect(section?.textContent).toContain('Items');
  await page.type(page.field('Product no.', page.rows()[0]), '100234');
  expect(section?.textContent.trim()).toBe('Every important field is filled in.');

  await chooseCreditNote();
  expect(section?.textContent).toContain('Number of the original invoice');
  await page.type(page.field('Number of the original invoice'), 'INV-1');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

describe('for the shell', () => {
  it('lists the errors by the rows of the form, and leads to the first', async () => {
    await page.type(page.field('Discount as an amount'), 'x');
    await page.click('Add item');
    expect(document.activeElement).toBe(page.field('Product no.', page.rows()[1]));
    await page.type(page.field('Unit price', page.rows()[1]), 'x');

    expect(page.instance.listErrors()).toStrictEqual([['items', 1, 'unitCost'], ['discount']]);
    page.instance.focusFirstError();
    expect(document.activeElement).toBe(page.field('Unit price', page.rows()[1]));
  });

  it('fills in every field from a document', async () => {
    const saved = {
      template: 'invoice/digistore24/0001',
      currency: 'EUR',
      settings: { invoiceKind: 'credit-note', rounding: 'at-end', dateFormat: 'YYYY-MM-DD' },
      logo: `data:image/png;base64,${pixel}`,
      invoiceNumber: 'CN-1',
      originalInvoiceNumber: 'INV-1',
      items: [{ productNumber: '100234', description: 'Course', unitCost: '12.50', quantity: '4' }],
      taxRate: '8.25',
    };
    page.instance.loadDocument(saved);
    await page.settle();

    expect(page.instance.toDocument()).toStrictEqual(saved);
    expect(page.field('Currency').value).toBe('EUR - Euro');
    expect(page.field('Date of issue').value).toBe('');
  });
});
