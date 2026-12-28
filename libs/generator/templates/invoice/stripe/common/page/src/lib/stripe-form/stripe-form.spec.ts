import { Component } from '@angular/core';
import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { InvoiceEditor } from '../invoice-editor';
import { StripeForm } from './stripe-form';

/** Shows the form as the page of a version does. */
@Component({
  selector: 'gen-test-page',
  imports: [StripeForm],
  template: '<gen-stripe-form heading="Stripe invoice" [editor]="this" />',
})
class TestPage extends InvoiceEditor {
  constructor() {
    super({ documentType: 'invoice', name: 'stripe', version: '0001' });
  }
}

const page = new OpenForm(TestPage);

beforeEach(() => page.open());

function totals(): string | undefined {
  return page.element.querySelector('dl')?.textContent;
}

describe('amounts', () => {
  it('follow the items although another field is wrong', async () => {
    await page.type(page.field('Tax rate'), '-1');
    await page.type(page.field('Unit price', page.rows()[0]), '12,5');
    await page.type(page.field('Quantity', page.rows()[0]), '40');

    expect(page.rows()[0]?.textContent).toContain('$500.00');
    expect(totals()).toContain('$500.00 USD');
    expect(page.element.textContent).toContain('Not final');
  });

  it('show the discount and the tax only when there is one', async () => {
    expect(totals()).not.toMatch(/off|tax/);
    await page.type(page.field('Unit price', page.rows()[0]), '10');
    await page.type(page.field('Discount'), '5');
    await page.type(page.field('Tax rate'), '20');

    expect(totals()).toContain('Discount ($5.00 off)');
    expect(totals()).toContain('Tax (20% on $5.00)');
  });
});

it('shows a credit that is too large at its price', async () => {
  await page.type(page.field('Unit price', page.rows()[0]), '-5');

  expect(page.element.textContent).toContain('Must not make the credits larger than the other items together');
  expect(page.instance.listErrors()).toStrictEqual([['items', 0, 'unitCost']]);
});

it('names the empty important fields', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Items');

  await page.type(page.field('Invoice number'), 'A1-0001');
  await page.type(page.field('Date due'), '2027-03-24');
  await page.type(page.field('Your name'), 'Brightwater Widgets LLC');
  await page.type(page.field('Client name'), 'Northfield Test Industries Inc.');
  await page.type(page.field('Description', page.rows()[0]), 'Widget');

  expect(section?.textContent.trim()).toBe('Every important field is filled in.');
});

it('asks for the payment only on a receipt', async () => {
  const section = page.element.querySelector('gen-open-points');
  expect(section?.textContent).toContain('Date due');
  expect(section?.textContent).not.toContain('Date paid');

  page.instance.loadDocument({ template: 'invoice/stripe/0001', currency: 'USD', settings: { kind: 'receipt' } });
  await page.settle();

  expect(section?.textContent).not.toContain('Date due');
  expect(section?.textContent).toContain('Date paid');
  expect(totals()).toContain('Amount paid');
});

it('says on a receipt what it does not print', async () => {
  page.instance.loadDocument({
    template: 'invoice/stripe/0001',
    currency: 'USD',
    settings: { kind: 'receipt' },
    issueDate: '2027-03-09',
    paidDate: '2027-03-12',
  });
  await page.settle();

  const text = page.element.textContent;
  expect(text.match(/Not printed on a receipt/g)).toHaveLength(3);
  expect(text).not.toContain('Prints as March 9, 2027');
  expect(text).toContain('Prints as March 12, 2027');
  expect(text).toContain('the amount paid, with the receipt number');
  expect(text).toContain('most receipts need');
});

it('adds and removes the rows of a list, and keeps the focus near', async () => {
  await page.click('Add field');
  expect(document.activeElement).toBe(page.field('Field name'));
  await page.type(page.field('Field name'), 'Project');
  await page.click('Add field');
  expect(page.instance.toDocument()).toMatchObject({
    customFields: [
      { name: 'Project', value: '' },
      { name: '', value: '' },
    ],
  });

  await page.click('Remove field 1');
  expect(document.activeElement).toBe(page.field('Field name'));
  await page.click('Remove field 1');
  expect(document.activeElement).toBe(page.button('Add field'));
  expect(page.instance.toDocument()).not.toHaveProperty('customFields');
});

describe('for the shell', () => {
  it('leads to the first error', async () => {
    await page.type(page.field('Discount'), 'x');
    await page.type(page.field('Color of the top bar'), 'red');

    page.instance.focusFirstError();

    expect(document.activeElement).toBe(page.field('Color of the top bar'));
  });

  it('fills in every field from a document', async () => {
    const saved = {
      template: 'invoice/stripe/0001',
      currency: 'EUR',
      settings: {
        kind: 'receipt',
        rounding: 'at-end',
        payOnline: false,
        footerReference: false,
        pricesExcludeTax: true,
        reverseChargeNote: 'totals',
        bankInstructions: 'ach',
      },
      accentColor: '#0b7a75',
      logo: `data:image/png;base64,${pixel}`,
      invoiceNumber: 'A1-0001',
      sellerTaxIds: [{ name: 'EX VAT', value: 'EX000000014' }],
      items: [{ description: 'Widget', unitCost: '12.50', quantity: '4' }],
      reverseCharge: true,
    };
    page.instance.loadDocument(saved);
    await page.settle();

    expect(page.instance.toDocument()).toStrictEqual(saved);
    expect(page.field('Reverse charge').checked).toBe(true);
    expect(page.field('Your tax number').value).toBe('EX000000014');
    expect(page.field('Date of issue').value).toBe('');
  });
});
