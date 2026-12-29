import { OpenForm } from '@generator/form/testing';
import { beforeEach, expect, it } from 'vitest';

import { TransactionDetailsPage } from './transaction-details-page';

const noBreakSpace = '\u{A0}';

const page = new OpenForm(TransactionDetailsPage);

beforeEach(() => page.open());

function totals(): string | undefined {
  return page.element.querySelector('dl')?.textContent.replaceAll(noBreakSpace, ' ');
}

it('calculates the amounts, and says when a wrong number leaves them open', async () => {
  await page.type(page.field('Provider name'), 'Example Pay');
  await page.type(page.field('Unit price', page.rows()[0]), '12,5');
  await page.type(page.field('Quantity', page.rows()[0]), '48');
  await page.type(page.field('Transaction fee'), '1,2');
  expect(totals()).toContain('Example Pay Transaction Fee');
  expect(totals()).toContain('-$601,20 USD');
  expect(page.element.textContent).not.toContain('Not final');

  await page.type(page.field('Discount'), 'x');
  expect(page.element.textContent).toContain('Not final');
});

it('shows the date as it is printed', async () => {
  await page.type(page.field('Date of payment'), '2027-03-09');
  await page.type(page.field('Time of payment'), '14:05:09');

  expect(page.element.textContent).toContain('09 March 2027 at 2:05:09 PM');
});

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Title'), 'Payment sent to Brightwater Art School');
  await page.type(page.field('Transaction ID'), '00EXAMPLE00000001');
  await page.type(page.field('Shipping address'), 'Northfield Test Industries Inc.');
  await page.type(page.field('Seller name'), 'Brightwater Art School');
  await page.type(page.field('Unit price', page.rows()[0]), '64');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

it('lists the errors for the shell, and leads to the first', async () => {
  await page.type(page.field('Unit price', page.rows()[0]), 'x');
  await page.type(page.field('Black words about help'), 'Help Desk');

  expect(page.instance.listErrors()).toStrictEqual(expect.arrayContaining([['helpLink'], ['items', 0, 'unitCost']]));
  page.instance.focusFirstError();
  expect(document.activeElement).toBe(page.field('Black words about help'));
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/transaction-details/0003',
    currency: 'EUR',
    settings: { addressHeading: 'plain' },
    title: 'Payment sent to Brightwater Art School',
    items: [{ productNumber: '20417', description: 'Course', unitCost: '12.50', quantity: '4' }],
    shipping: '5',
    helpNote: 'Visit the Help Desk.',
    helpLink: 'Help Desk',
    discountName: 'Spring sale',
    paidTo: 'pay@example.com',
    memo: 'Spring course',
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Heading of the address').value).toBe('plain');
  expect(page.field('Currency').value).toBe('EUR - Euro');
  expect(page.field('Date of payment').value).toBe('');
});
