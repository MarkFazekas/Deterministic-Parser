import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { NetfonePage } from './netfone-page';

const page = new OpenForm(NetfonePage);

beforeEach(() => page.open());

/** The sections, each with its fields and items. */
function sections(): HTMLElement[] {
  return [...page.element.querySelectorAll<HTMLElement>('[role="group"][aria-label^="Section"]')];
}

describe('totals', () => {
  it('have the net amount, the VAT by rate and the total, also in words', async () => {
    await page.type(page.field('Unit price'), '150,5');
    await page.type(page.field('Duration'), '4:30');
    await page.type(page.field('VAT rate'), '20');

    const totals = page.element.querySelector('dl')?.textContent;
    expect(totals).toMatch(/Rounding difference\s*0,3 Ft\s*Net\s*678 Ft/);
    expect(totals).toContain('VAT 20%');
    expect(totals).toContain('813 Ft');
    expect(totals).toContain('eight hundred thirteen');
    expect(page.element.textContent).not.toContain('Not final');
  });

  it.each(['Quantity', 'Duration', 'Unit price', 'VAT rate'])('are not final with a wrong %s', async (label) => {
    await page.type(page.field(label), 'x');

    expect(page.element.textContent).toContain('Not final');
  });
});

it('adds and removes sections, with the focus on the next one', async () => {
  await page.click('Add section');
  expect(sections()).toHaveLength(2);
  expect(document.activeElement).toBe(page.field('Contract number', sections()[1]));

  await page.click('Remove section 1');
  expect(document.activeElement).toBe(page.field('Contract number', sections()[0]));
  await page.click('Remove section 1');
  expect(sections()).toHaveLength(0);
  expect(document.activeElement).toBe(page.button('Add section'));
});

it('adds and removes the items of one section, with the focus on the next one', async () => {
  await page.click('Add section');
  await page.click('Add item to section 2');
  expect(page.rows()).toHaveLength(3);
  expect(document.activeElement).toBe(page.field('Description', page.rows()[2]));

  await page.click('Remove item 1 of section 2');
  expect(document.activeElement).toBe(page.field('Description', page.rows()[1]));
  await page.click('Remove item 1 of section 2');
  expect(page.rows()).toHaveLength(1);
  expect(document.activeElement).toBe(page.button('Add item to section 2'));
});

it('names the empty important fields', async () => {
  const points = page.element.querySelector('gen-open-points');
  expect(points?.textContent).toContain('Items');

  await page.type(page.field('Invoice number'), 'LFI-63');
  await page.type(page.field('Due date'), '2027-04-06');
  await page.type(page.field('Seller name'), 'Lamplight Interpreters');
  await page.type(page.field('Customer name'), 'Casey Example');
  await page.type(page.field('Description'), 'Phrase book');

  expect(points?.textContent.trim()).toBe('Every important field is filled in.');
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('Contract name'), 'Night guide');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('Contract name'));
  expect(page.instance.listErrors()).toStrictEqual([['sections', 0, 'contractName']]);
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/netfone/0001',
    currency: 'EUR',
    settings: { resoldServices: false },
    invoiceNumber: 'LFI-63',
    supplyDate: '2027-03-17',
    logo: `data:image/png;base64,${pixel}`,
    mailingAddress: 'Casey\n35 Placeholder Lane',
    sections: [
      { contractNumber: 'LF-7', name: 'Books', items: [{ description: 'Phrase book', unitCost: '-9.35' }] },
      { phoneNumber: '0063', items: [{ duration: '4:30', unit: 'min' }] },
    ],
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Date of issue').value).toBe('');
  expect(page.element.textContent).toContain('Prints as 2027.03.17 (17 March 2027)');
});
