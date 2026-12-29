import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, expect, it } from 'vitest';

import { BillingoPage } from './billingo-page';

const page = new OpenForm(BillingoPage);

beforeEach(() => page.open());

async function choose(label: string, value: string): Promise<void> {
  const field = page.field(label);
  field.value = value;
  field.dispatchEvent(new Event('change'));
  field.dispatchEvent(new Event('input'));
  await page.settle();
}

it('calculates with the chosen rounding', async () => {
  const totals = (): string => page.element.querySelector('dl')?.textContent ?? '';
  await page.type(page.field('Net unit price'), '0,4');
  await page.click('Add item');
  await page.type(page.field('Net unit price', page.rows()[1]), '0,4');
  expect(totals()).not.toContain('1 Ft');

  await choose('Rounding of the items', 'two-decimals');

  expect(totals()).toContain('1 Ft');
});

it('leads the shell to the first error, such as the earlier document of an advance invoice', async () => {
  await page.type(page.field('Number of the earlier document'), 'RP-2028-409');
  expect(page.instance.listErrors()).toStrictEqual([]);

  await choose('Kind of document', 'advance-invoice');
  page.instance.focusFirstError();

  expect(page.instance.listErrors()).toStrictEqual([['referenceNumber']]);
  expect(document.activeElement).toBe(page.field('Number of the earlier document'));
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/billingo/0002',
    currency: 'EUR',
    settings: { kind: 'invoice', electronic: true, paid: true, rounding: 'two-decimals', design: 'serif' },
    logo: `data:image/png;base64,${pixel}`,
    referenceNumber: 'RP-2028-409',
    issueDate: '2028-10-04',
    items: [{ description: 'Oar', quantity: '2', unitCost: '483.5', vatCode: 'NTX' }],
    serviceLogo: `data:image/png;base64,${pixel}`,
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.element.querySelector('h1')?.textContent).toBe('Billingo invoice, older design');
});
