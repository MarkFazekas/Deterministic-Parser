import { OpenForm } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { TransactionDetailsPage } from './transaction-details-page';

const noBreakSpace = '\u{A0}';

const page = new OpenForm(TransactionDetailsPage);

beforeEach(() => page.open());

function totals(): string | undefined {
  return page.element.querySelector('dl')?.textContent.replaceAll(noBreakSpace, ' ');
}

describe('amounts', () => {
  it('follow the items although another field is wrong', async () => {
    await page.type(page.field('Unit price', page.rows()[0]), '12,5');
    await page.type(page.field('Quantity', page.rows()[0]), '48');
    expect(page.element.textContent).not.toContain('Not final');
    await page.type(page.field('Discount'), 'x');

    expect(page.rows()[0]?.textContent.replaceAll(noBreakSpace, ' ')).toContain('$600,00 USD');
    expect(totals()).toContain('-$600,00 USD');
    expect(page.element.textContent).toContain('Not final');
  });

  it('have the fee under the name of the provider', async () => {
    await page.type(page.field('Provider name'), 'Example Pay');
    await page.type(page.field('Amount without items'), '80');
    await page.type(page.field('Transaction fee'), '1,2');

    expect(totals()).toContain('Example Pay Transaction Fee');
    expect(totals()).toContain('-$81,20 USD');
  });
});

it('shows the dates as they are printed', async () => {
  await page.type(page.field('Date of payment'), '2027-03-09');
  await page.type(page.field('Time of payment'), '14:05:09');
  expect(page.element.textContent).toContain('09 March 2027 at 2:05:09 PM');

  await page.click('Add step');
  await page.type(page.field('Date of the step'), '2027-03-19');
  expect(page.element.textContent).toContain('Prints as 19 Mar 2027');
});

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Title'), 'Payment sent to Brightwater Art School');
  await page.type(page.field('Transaction ID'), '00EXAMPLE00000001');
  await page.type(page.field('Billing address'), 'Northfield Test Industries Inc.');
  await page.type(page.field('Seller name'), 'Brightwater Art School');
  await page.type(page.field('Amount without items'), '80');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

it('adds and removes steps, and keeps the focus near', async () => {
  await page.click('Add step');
  expect(document.activeElement).toBe(page.field('Date of the step'));
  await page.type(page.field('Date of the step'), '2027-03-09');
  await page.click('Add step');
  expect(page.instance.toDocument()).toMatchObject({ activities: [{ date: '2027-03-09' }, {}] });

  await page.click('Remove step 1');
  expect(document.activeElement).toBe(page.field('Date of the step'));
  await page.click('Remove step 1');
  expect(document.activeElement).toBe(page.button('Add step'));
  expect(page.instance.toDocument()).not.toHaveProperty('activities');
});

describe('for the shell', () => {
  it('lists the errors by the rows of the form, and leads to the first', async () => {
    // The first item is unused, so the document has only the second one.
    await page.click('Add item');
    await page.type(page.field('Unit price', page.rows()[1]), 'x');
    await page.click('Add step');
    await page.type(page.field('Fee of the step'), '5.005');

    expect(page.instance.listErrors()).toStrictEqual([
      ['activities', 0, 'feeAmount'],
      ['items', 1, 'unitCost'],
    ]);
    page.instance.focusFirstError();
    expect(document.activeElement).toBe(page.field('Fee of the step'));
  });

  it('fills in every field from a document', async () => {
    const saved = {
      template: 'invoice/transaction-details/0001',
      currency: 'EUR',
      settings: { design: 'earlier', pageName: 'Invoice', purchaseTotal: 'plain', showZeroRows: false },
      title: 'Invoice from Brightwater Art School',
      items: [{ productNumber: '20417', description: 'Course', unitCost: '12.50', quantity: '4' }],
      shipping: '5',
      activities: [{ date: '2027-03-09', type: 'Payment', grossAmount: '55' }],
    };
    page.instance.loadDocument(saved);
    await page.settle();

    expect(page.instance.toDocument()).toStrictEqual(saved);
    expect(page.field('Currency').value).toBe('EUR - Euro');
    expect(page.field('Type of the step').value).toBe('Payment');
    expect(page.field('Date of payment').value).toBe('');
    expect(page.element.textContent).toContain('without a space');
  });
});
