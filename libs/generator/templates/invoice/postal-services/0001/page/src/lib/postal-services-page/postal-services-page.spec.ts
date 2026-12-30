import { OpenForm } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { PostalServicesPage } from './postal-services-page';

const page = new OpenForm(PostalServicesPage);

beforeEach(() => page.open());

/** The groups with a name that starts like this: post offices with their fields and days, or days. */
function groups(name: string): HTMLElement[] {
  return [...page.element.querySelectorAll<HTMLElement>(`[role="group"][aria-label^="${CSS.escape(name)}"]`)];
}

describe('totals', () => {
  it('have the net amount, the VAT, the total and the sum of the days', async () => {
    await page.type(page.field('Price'), '4100,4');
    await page.type(page.field('VAT rate'), '20');

    const totals = page.element.querySelector('dl');
    expect(totals?.textContent).toMatch(/4\.100 HUF[^]*820 HUF[^]*4\.920 HUF/);
    expect(totals?.textContent).not.toContain('Net of all days');
    expect(page.element.textContent).not.toContain('Not final');

    await page.click('Add post office');
    await page.type(page.field('Net value of the day'), '63');
    expect(totals?.textContent).toMatch(/Net of all days\s*63 HUF/);
  });

  it.each(['Quantity', 'Price', 'Units per price', 'VAT rate'])('are not final with a wrong %s', async (label) => {
    await page.type(page.field(label), 'x');

    expect(page.element.textContent).toContain('Not final');
  });

  it('are not final with a wrong value of a day', async () => {
    await page.click('Add post office');
    await page.type(page.field('Net value of the day'), '-5');

    expect(page.element.textContent).toContain('Not final');
  });
});

it('adds and removes items, with the focus on the next one', async () => {
  await page.click('Add item');
  expect(document.activeElement).toBe(page.field('Description', groups('Item')[1]));

  await page.click('Remove item 1');
  expect(document.activeElement).toBe(page.field('Description', groups('Item')[0]));
  await page.click('Remove item 1');
  expect(groups('Item')).toHaveLength(0);
  expect(document.activeElement).toBe(page.button('Add item'));
});

it('adds and removes post offices, with the focus on the next one', async () => {
  await page.click('Add post office');
  await page.click('Add post office');
  expect(document.activeElement).toBe(page.field('Name of the post office', groups('Post office')[1]));

  await page.click('Remove post office 1');
  expect(document.activeElement).toBe(page.field('Name of the post office', groups('Post office')[0]));
  await page.click('Remove post office 1');
  expect(groups('Post office')).toHaveLength(0);
  expect(document.activeElement).toBe(page.button('Add post office'));
});

it('adds and removes the days of one post office, with the focus on the next one', async () => {
  await page.click('Add post office');
  await page.click('Add post office');
  await page.click('Add day to post office 2');
  expect(groups('Day')).toHaveLength(3);
  expect(document.activeElement).toBe(page.field('Date of the day', groups('Day')[2]));

  await page.click('Remove day 1 of post office 2');
  expect(document.activeElement).toBe(page.field('Date of the day', groups('Day')[1]));
  await page.click('Remove day 1 of post office 2');
  expect(groups('Day')).toHaveLength(1);
  expect(document.activeElement).toBe(page.button('Add day to post office 2'));
});

it('names the empty important fields', async () => {
  const points = page.element.querySelector('gen-open-points');
  expect(points?.textContent).toContain('Items');

  await page.type(page.field('Invoice number'), 'MR-63');
  await page.type(page.field('Due date'), '2027-04-06');
  await page.type(page.field('Seller name'), 'Moon Rental');
  await page.type(page.field('Buyer name'), 'Casey Example');
  await page.type(page.field('Description'), 'Half a moon');

  expect(points?.textContent.trim()).toBe('Every important field is filled in.');
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('Units per price'), '0');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('Units per price'));
  expect(page.instance.listErrors()).toStrictEqual([['items', 0, 'pricePer']]);
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/postal-services/0001',
    currency: 'EUR',
    invoiceNumber: 'MR-63',
    supplyDate: '2027-03-17',
    siteAddress: 'Workshop\n35 Placeholder Lane',
    items: [{ description: 'Moon', quantity: '3', unitPrice: '9.35', pricePer: '100' }],
    offices: [
      { name: 'Hill', reducedGrossAmount: '14', days: [{ date: '2027-02-06', amount: '12' }] },
      { periodStart: '2027-02-01', days: [] },
    ],
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Date of issue').value).toBe('');
  expect(page.element.textContent).toContain('Prints as 2027.03.17 (17 March 2027)');
});
