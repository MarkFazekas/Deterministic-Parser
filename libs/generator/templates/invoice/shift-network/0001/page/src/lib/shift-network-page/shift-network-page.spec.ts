import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { ShiftNetworkPage } from './shift-network-page';

const page = new OpenForm(ShiftNetworkPage);

beforeEach(() => page.open());

function totals(): string | undefined {
  return page.element.querySelector('dl')?.textContent;
}

describe('amounts', () => {
  it('follow the items although another field is wrong', async () => {
    await page.type(page.field('Unit price', page.rows()[0]), '12,5');
    await page.type(page.field('Quantity', page.rows()[0]), '48');
    expect(page.element.textContent).not.toContain('Not final');
    await page.click('Add payment');
    await page.type(page.field('Amount paid'), 'x');

    expect(page.rows()[0]?.textContent).toContain('$600.00');
    expect(totals()).toContain('$600.00');
    expect(page.element.textContent).toContain('Not final');
  });

  it('take the payments off', async () => {
    await page.type(page.field('Unit price', page.rows()[0]), '80');
    await page.click('Add payment');
    await page.type(page.field('Amount paid'), '30');

    expect(totals()).toContain('$30.00');
    expect(totals()).toContain('$50.00');
  });
});

it('shows the date of a payment as it is printed', async () => {
  await page.click('Add payment');
  await page.type(page.field('Date of payment'), '2027-03-09');

  expect(page.element.textContent).toContain('Prints as 3/9/2027 (9 March 2027)');
});

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Invoice number'), '88104');
  await page.type(page.field('Date due'), '2027-04-19');
  await page.type(page.field('Your name'), 'Brightwater Courses Ltd');
  await page.type(page.field('Client name'), 'Alex Sample');
  await page.type(page.field('Code', page.rows()[0]), 'PAINT01');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

it('adds and removes payments, and keeps the focus near', async () => {
  await page.click('Add payment');
  expect(document.activeElement).toBe(page.field('Date of payment'));
  await page.type(page.field('Date of payment'), '2027-03-09');
  await page.click('Add payment');
  expect(page.instance.toDocument()).toMatchObject({ payments: [{ date: '2027-03-09' }, {}] });

  await page.click('Remove payment 1');
  expect(document.activeElement).toBe(page.field('Date of payment'));
  await page.click('Remove payment 1');
  expect(document.activeElement).toBe(page.button('Add payment'));
  expect(page.instance.toDocument()).not.toHaveProperty('payments');
});

describe('for the shell', () => {
  it('lists the errors by the rows of the form, and leads to the first', async () => {
    // The first item is unused, so the document has only the second one.
    await page.click('Add item');
    await page.type(page.field('Unit price', page.rows()[1]), 'x');
    await page.click('Add payment');
    await page.type(page.field('Amount paid'), '5.005');

    expect(page.instance.listErrors()).toStrictEqual([
      ['items', 1, 'unitCost'],
      ['payments', 0, 'amount'],
    ]);
    page.instance.focusFirstError();
    expect(document.activeElement).toBe(page.field('Unit price', page.rows()[1]));
  });

  it('fills in every field from a document', async () => {
    const saved = {
      template: 'invoice/shift-network/0001',
      currency: 'EUR',
      settings: { rounding: 'at-end' },
      logo: `data:image/png;base64,${pixel}`,
      invoiceNumber: '88104',
      items: [{ productNumber: 'PAINT01', description: 'Course', unitCost: '-12.50', quantity: '4' }],
      payments: [{ date: '2027-03-09', method: 'Cash', amount: '5' }],
    };
    page.instance.loadDocument(saved);
    await page.settle();

    expect(page.instance.toDocument()).toStrictEqual(saved);
    expect(page.field('Currency').value).toBe('EUR - Euro');
    expect(page.field('Paid with').value).toBe('Cash');
    expect(page.field('Date of issue').value).toBe('');
  });
});
