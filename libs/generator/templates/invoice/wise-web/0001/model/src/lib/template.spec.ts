import { describe, expect, it } from 'vitest';

import { wiseWeb0001 } from '../index';

const required = { template: 'invoice/wise-web/0001', currency: 'USD' };

function present(fields: object): unknown {
  return wiseWeb0001.present(wiseWeb0001.inputSchema.parse({ ...required, ...fields }));
}

function problemPaths(fields: object): string[] {
  const issues = wiseWeb0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path }) => path.join('.'));
}

describe('input', () => {
  it('needs only the template name and the currency', () => {
    expect(problemPaths({})).toStrictEqual([]);
    expect(problemPaths({ template: undefined, currency: undefined })).toStrictEqual(['template', 'currency']);
  });

  it.each([
    12.5,
    '',
    '-1',
    '+1',
    '1e3',
    '1,000',
    '1.',
    '.5',
    '01',
    ' 1',
    '1\n',
    'NaN',
    'Infinity',
    '1.1234567',
    '1000000000000',
  ])('rejects %j as a number', (value) => {
    expect(problemPaths({ items: [{ unitCost: value, quantity: value }] })).toStrictEqual([
      'items.0.unitCost',
      'items.0.quantity',
    ]);
  });

  it('says how to write a number', () => {
    const { error } = wiseWeb0001.inputSchema.safeParse({ ...required, items: [{ unitCost: 5, quantity: '1' }] });

    expect(error?.issues[0]?.message).toBe(
      'Must be a decimal number in quotes, such as "1249.50", without sign, exponent or thousands separator, ' +
        'with at most 12 digits before the point and 6 after it',
    );
  });

  it.each(['2026-02-29', '27/12/2026', '2026-12-27T00:00:00Z', '26-12-27', ''])('rejects %j as a date', (value) => {
    expect(problemPaths({ issueDate: value, dueDate: value })).toStrictEqual(['issueDate', 'dueDate']);
  });

  // eslint-disable-next-line unicorn/no-magic-escape-sequences -- the title of the test explains them
  it.each(['\0', '\u{1B}[31m', '\u{85}', '\u{D800}'])('rejects %j in a text, which HTML cannot carry', (value) => {
    expect(problemPaths({ terms: value })).toStrictEqual(['terms']);
  });

  it('accepts text of any language and length, with tabs and line breaks', () => {
    expect(problemPaths({ terms: `é ő Ω Ж 😀\t1\r\n2\n${'x'.repeat(10_000)}` })).toStrictEqual([]);
  });

  it('checks a text of several million characters', () => {
    const terms = '😀\n'.repeat(3_000_000);

    expect(problemPaths({ terms })).toStrictEqual([]);
    expect(problemPaths({ terms: `${terms}\0` })).toStrictEqual(['terms']);
  });

  it.each(['discount', 'taxRate', 'shipping', 'logo', 'settings'])('rejects %s until it is supported', (field) => {
    expect(wiseWeb0001.inputSchema.safeParse({ ...required, [field]: '1' }).success).toBe(false);
  });
});

describe('presentation', () => {
  it('prints numbers and dates as Wise does', () => {
    expect(
      present({
        invoiceNumber: 'INV-1',
        issueDate: '2026-12-27',
        dueDate: '2027-01-11',
        items: [
          { description: 'Widget', unitCost: '12.50', quantity: '40' },
          { unitCost: '95', quantity: '7.5' },
          { unitCost: '1249.99', quantity: '3.000' },
          { unitCost: '10.555', quantity: '3' },
        ],
      }),
    ).toStrictEqual({
      title: 'Invoice INV-1',
      values: {
        invoiceNumber: 'INV-1',
        purchaseOrder: '',
        issueDate: '27/12/2026',
        dueDate: '11/01/2027',
        companyDetails: '',
        billTo: '',
        items: [
          { description: 'Widget', unitCost: '12.5', quantity: '40', amount: '500' },
          { description: '', unitCost: '95', quantity: '7.5', amount: '712.5' },
          { description: '', unitCost: '1,249.99', quantity: '3', amount: '3,749.97' },
          { description: '', unitCost: '10.555', quantity: '3', amount: '31.665' },
        ],
        terms: '',
        bankDetails: '',
        subtotal: '$ 4,994.14',
        total: 'US$ 4,994.14',
      },
    });
  });

  it('prints an invoice without items as zero', () => {
    expect(present({})).toMatchObject({
      title: 'Invoice',
      values: { issueDate: '', dueDate: '', items: [], subtotal: '$ 0', total: 'US$ 0' },
    });
  });

  it('counts and prints a missing number of an item as zero', () => {
    expect(present({ items: [{}, { unitCost: '5' }, { quantity: '2' }] })).toMatchObject({
      values: {
        items: [
          { description: '', unitCost: '0', quantity: '0', amount: '0' },
          { unitCost: '5', quantity: '0', amount: '0' },
          { unitCost: '0', quantity: '2', amount: '0' },
        ],
        subtotal: '$ 0',
      },
    });
  });

  it.each([
    { unitCost: '1.005', quantity: '1', amount: '1.005', subtotal: '$ 1.01' },
    { unitCost: '0.1', quantity: '0.2', amount: '0.02', subtotal: '$ 0.02' },
    { unitCost: '0.000001', quantity: '0.000001', amount: '0.000000000001', subtotal: '$ 0.00' },
    { unitCost: '1000000', quantity: '1', amount: '1,000,000', subtotal: '$ 1,000,000.00' },
    {
      unitCost: '999999999999.999999',
      quantity: '999999999.999999',
      amount: '999,999,999,999,998,999,000.000000000001',
      subtotal: '$ 999,999,999,999,998,999,000.00',
    },
  ])('calculates $unitCost x $quantity exactly', ({ unitCost, quantity, amount, subtotal }) => {
    expect(present({ items: [{ unitCost, quantity }] })).toMatchObject({ values: { items: [{ amount }], subtotal } });
  });
});
