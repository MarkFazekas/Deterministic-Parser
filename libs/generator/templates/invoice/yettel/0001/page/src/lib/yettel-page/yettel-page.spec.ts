import { OpenForm, pixel } from '@generator/form/testing';
import { beforeEach, describe, expect, it } from 'vitest';

import { YettelPage } from './yettel-page';

/** The one that does not break, which stands between the thousands. */
const space = '\u{A0}';

const page = new OpenForm(YettelPage);

beforeEach(() => page.open());

/** The groups with a name that starts like this: sections with their fields and items, or payments. */
function groups(name: string): HTMLElement[] {
  return [...page.element.querySelectorAll<HTMLElement>(`[role="group"][aria-label^="${CSS.escape(name)}"]`)];
}

describe('totals', () => {
  it('have the net amount, the VAT, the amount to pay and the closing balance', async () => {
    await page.type(page.field('Unit price'), '4100,4');
    await page.type(page.field('VAT rate'), '20');
    await page.type(page.field('Balance after the previous invoice'), '80');

    const totals = page.element.querySelector('dl')?.textContent.replaceAll(space, ' ');
    expect(totals).toContain('4 100,40 Ft');
    expect(totals).toContain('820,08 Ft');
    expect(totals).toContain('4 920,00 Ft');
    expect(totals).toContain('5000,00 Ft');
    expect(page.element.textContent).not.toContain('Not final');
  });

  it.each(['Quantity', 'Unit price', 'VAT rate', 'Balance after the previous invoice'])(
    'are not final with a wrong %s',
    async (label) => {
      await page.type(page.field(label), 'x');

      expect(page.element.textContent).toContain('Not final');
    },
  );

  it('are not final with a wrong payment', async () => {
    await page.click('Add payment');
    await page.type(page.field('Amount paid'), '-5');

    expect(page.element.textContent).toContain('Not final');
  });
});

it('adds and removes sections, with the focus on the next one', async () => {
  await page.click('Add section');
  expect(groups('Section')).toHaveLength(2);
  expect(document.activeElement).toBe(page.field('Phone number', groups('Section')[1]));

  await page.click('Remove section 1');
  expect(document.activeElement).toBe(page.field('Phone number', groups('Section')[0]));
  await page.click('Remove section 1');
  expect(groups('Section')).toHaveLength(0);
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

it('adds and removes payments, with the focus on the next one', async () => {
  await page.click('Add payment');
  await page.click('Add payment');
  expect(document.activeElement).toBe(page.field('Date of the payment', groups('Payment')[1]));

  await page.click('Remove payment 1');
  expect(document.activeElement).toBe(page.field('Date of the payment', groups('Payment')[0]));
  await page.click('Remove payment 1');
  expect(groups('Payment')).toHaveLength(0);
  expect(document.activeElement).toBe(page.button('Add payment'));
});

it('names the empty important fields', async () => {
  const points = page.element.querySelector('gen-open-points');
  expect(points?.textContent).toContain('Items');

  await page.type(page.field('Invoice number'), 'WW-63');
  await page.type(page.field('Due date'), '2027-04-06');
  await page.type(page.field('Seller name'), 'Walrus Whispers');
  await page.type(page.field('Customer name'), 'Casey Example');
  await page.type(page.field('Description'), 'Tide report');

  expect(points?.textContent.trim()).toBe('Every important field is filled in.');
});

it('leads the shell to the first error', async () => {
  await page.type(page.field('Quantity'), '14/0');

  page.instance.focusFirstError();

  expect(document.activeElement).toBe(page.field('Quantity'));
  expect(page.instance.listErrors()).toStrictEqual([['sections', 0, 'items', 0, 'quantity']]);
});

it('fills in every field from a document', async () => {
  const saved = {
    template: 'invoice/yettel/0001',
    currency: 'EUR',
    invoiceNumber: 'WW-63',
    supplyDate: '2027-03-17',
    logo: `data:image/png;base64,${pixel}`,
    certificateLogo: `data:image/png;base64,${pixel}`,
    payerAddress: 'Casey\n35 Placeholder Lane',
    sections: [
      { phoneNumber: '0063', name: 'Tales', items: [{ description: 'Owl', quantity: '14/31', unitCost: '9.35' }] },
      { name: 'Songs', items: [{ calls: '7', periodStart: '2027-02-06' }] },
    ],
    payments: [{ date: '2027-02-21', amount: '14' }],
  };
  page.instance.loadDocument(saved);
  await page.settle();

  expect(page.instance.toDocument()).toStrictEqual(saved);
  expect(page.field('Date of issue').value).toBe('');
  expect(page.element.textContent).toContain('Prints as 2027.03.17. (17 March 2027)');
});
