import { describe, expect, it } from 'vitest';

import { exoticIndia0001 } from '../index';

const required = { template: 'invoice/exotic-india/0001', currency: 'USD' };

function present(fields: object): unknown {
  return exoticIndia0001.present(exoticIndia0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = exoticIndia0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('input', () => {
  it('needs only the template name and the currency', () => {
    expect(problems({})).toStrictEqual([]);
    expect(problems({ template: undefined, currency: undefined })).toStrictEqual([
      expect.stringMatching(/^template: /),
      'currency: Must be the code of an active currency, such as "USD"',
    ]);
  });

  it.each([
    { fields: { issueDate: '03/09/2027' }, problem: 'issueDate: Must be an existing date in the form "2026-12-27"' },
    { fields: { items: {} }, problem: 'items: Must be a list of items in square brackets' },
    {
      fields: { items: ['Widget'] },
      problem: 'items.0: Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }',
    },
    { fields: { discount: '5' }, problem: 'discount: Must not be larger than the sum of the items, which is 0' },
  ])('says what is wrong with $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it('allows a discount up to the sum of the rounded items', () => {
    const items = [{ unitCost: '10.555', quantity: '1' }];

    expect(problems({ items, discount: '10.56' })).toStrictEqual([]);
    expect(problems({ items, discount: '10.57' })).toStrictEqual([
      'discount: Must not be larger than the sum of the items, which is 10.56',
    ]);
  });

  it('rejects a discount with more decimals than the currency', () => {
    const items = [{ unitCost: '90', quantity: '1' }];

    expect(problems({ currency: 'JPY', items, discount: '5.0' })).toStrictEqual([]);
    expect(problems({ currency: 'JPY', items, discount: '5.5' })).toStrictEqual([
      'discount: Must not have more than 0 decimals, like every amount in JPY',
    ]);
  });

  it('does not calculate with invalid numbers', () => {
    expect(problems({ items: [{ unitCost: 'ten' }], discount: '5' })).toStrictEqual([
      expect.stringMatching(/^items\.0\.unitCost: /),
    ]);
  });
});

describe('presentation', () => {
  it('prints texts, dates and amounts as the original does', () => {
    expect(
      present({
        invoiceNumber: 'INV-1',
        issueDate: '2027-03-09',
        items: [
          { description: 'TST100: Garden Lantern\nSteel\nBlue', unitCost: '1286.4', quantity: '2.0' },
          { description: 'TST200: Teapot', unitCost: '48', quantity: '1' },
        ],
        discount: '7.6',
      }),
    ).toMatchObject({
      title: 'Invoice INV-1',
      values: {
        logo: '',
        issueDate: 'Mar 9, 2027',
        items: [
          { name: 'TST100: Garden Lantern', details: 'Steel\nBlue', quantity: '2', amount: '$2572.80' },
          { name: 'TST200: Teapot', details: '', quantity: '1', amount: '$48' },
        ],
        discount: '(-)$7.60',
        total: '$2613.20',
      },
    });
  });

  it('prints an empty invoice as zero, without a discount', () => {
    expect(present({})).toMatchObject({
      title: 'Invoice',
      values: { issueDate: '', items: [], discount: '', total: '$0' },
    });
  });

  it.each([
    { currency: 'EUR', unitCost: '1286.4', amount: '€1286,40' },
    { currency: 'EUR', unitCost: '48.00', amount: '€48' },
    { currency: 'JPY', unitCost: '8400.5', amount: '¥8401' },
    { currency: 'KWD', unitCost: '9.875', amount: 'KWD 9.875' },
  ])('prints $unitCost $currency as $amount', ({ currency, unitCost, amount }) => {
    expect(present({ currency, items: [{ unitCost, quantity: '1' }] })).toMatchObject({
      values: { items: [{ amount }] },
    });
  });

  it('keeps the decimals of an amount that only rounding makes whole, but not those of the total', () => {
    expect(present({ items: [{ unitCost: '25.9999', quantity: '2' }] })).toMatchObject({
      values: { items: [{ amount: '$52.00' }], total: '$52' },
    });
  });

  it('adds the rounded amounts, so that the printed ones add up', () => {
    const item = { unitCost: '0.335', quantity: '1' };

    expect(present({ items: [item, item] })).toMatchObject({
      values: { items: [{ amount: '$0.34' }, { amount: '$0.34' }], total: '$0.68' },
    });
  });
});
