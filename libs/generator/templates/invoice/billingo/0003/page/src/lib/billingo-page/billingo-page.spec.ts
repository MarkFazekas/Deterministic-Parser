import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, expect, it } from 'vitest';

import { BillingoPage } from './billingo-page';

const page = new OpenForm(BillingoPage);

beforeEach(() => page.open());

it('adds the rows with their decimals and shows whole forints', async () => {
  const totals = (): string => page.element.querySelector('dl')?.textContent ?? '';
  await page.type(page.field('Net unit price'), '0,4');
  await page.click('Add item');
  await page.type(page.field('Net unit price', page.rows()[1]), '0,4');

  expect(totals()).toMatch(/Total due\s*1 Ft/);
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('Quantity'), 'x');

  page.instance.focusFirstError();

  expect(page.instance.listErrors()).toStrictEqual([['items', 0, 'quantity']]);
  expect(document.activeElement).toBe(page.field('Quantity'));
});

it('says where the logo prints, and has no field for an earlier document', () => {
  expect(page.element.textContent).toContain('Prints at the top left of every page');
  expect(page.element.textContent).not.toContain('Number of the earlier document');
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/billingo/0003',
    currency: 'EUR',
    settings: { kind: 'proforma', paid: true },
    logo: `data:image/png;base64,${pixel}`,
    issueDate: '2029-08-14',
    items: [{ description: 'Oar', quantity: '2', unitCost: '483.5', vatCode: 'NTX' }],
    serviceLogo: `data:image/png;base64,${pixel}`,
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.element.querySelector('h1')?.textContent).toBe('Billingo invoice, blue design');
});
