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

  it.each([
    [5, 'Must be a decimal number in quotes, such as "1249.50"'],
    ['1,000', 'Must be a number such as 1249.50, without sign or thousands separator'],
    ['1234567890', 'Must have at most 9 digits before the point and 6 after it'],
  ])('says what is wrong with %j as a number', (quantity, message) => {
    const { error } = wiseWeb0001.inputSchema.safeParse({ ...required, items: [{ quantity }] });

    expect(error?.issues).toMatchObject([{ message }]);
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

  it.each(['discount', 'taxRate', 'shipping'])('takes only a decimal number as %s', (field) => {
    expect(problemPaths({ items: [{ unitCost: '1', quantity: '1' }], [field]: '0.5' })).toStrictEqual([]);
    expect(problemPaths({ [field]: '-1' })).toStrictEqual([field]);
    expect(problemPaths({ [field]: 1 })).toStrictEqual([field]);
  });

  it.each(['usd', 'XXX', ''])('rejects %j as a currency', (currency) => {
    expect(problemPaths({ currency })).toStrictEqual(['currency']);
  });

  it('rejects unknown settings, and the date format of the other Wise template', () => {
    expect(problemPaths({ settings: { rounding: 'up', dateFormat: 'MM/DD/YYYY' } })).toStrictEqual([
      'settings.rounding',
      'settings.dateFormat',
    ]);
    expect(problemPaths({ settings: { banner: true } })).toStrictEqual(['settings']);
  });

  it.each([
    { fields: { terms: null }, message: 'Must be text in quotes' },
    { fields: { items: {} }, message: 'Must be a list of items in square brackets' },
    {
      fields: { items: ['Widget'] },
      message: 'Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }',
    },
    { fields: { logo: 1 }, message: expect.stringContaining('Must be a PNG or JPEG image') as string },
    {
      fields: { settings: 'per-line' },
      message: 'Must be settings in curly brackets, such as { "rounding": "per-line" }',
    },
    { fields: { settings: { rounding: null } }, message: 'Must be "match-wise", "per-line" or "at-end"' },
    { fields: { settings: { dateFormat: 1 } }, message: 'Must be "DD/MM/YYYY", "YYYY-MM-DD" or "DD MMM YYYY"' },
  ])('says what belongs in $fields', ({ fields, message }) => {
    expect(wiseWeb0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues).toMatchObject([{ message }]);
  });

  it('allows a discount up to the subtotal', () => {
    const items = [{ unitCost: '10.555', quantity: '3' }];

    expect(problemPaths({ items, currency: 'KWD', discount: '31.665' })).toStrictEqual([]);
    expect(problemPaths({ items, currency: 'KWD', discount: '31.666' })).toStrictEqual(['discount']);
  });

  it.each([
    { rounding: 'match-wise', tax: '$ 0', cents: '' },
    { rounding: 'at-end', tax: '$ 0.00', cents: '.00' },
    { rounding: 'per-line', tax: '$ 0.00', cents: '.00' },
  ])('allows a discount of the whole printed subtotal with $rounding', ({ rounding, tax, cents }) => {
    const items = [{ unitCost: '10.555', quantity: '3' }];
    const outcome = wiseWeb0001.inputSchema.safeParse({
      ...required,
      items,
      discount: '31.68',
      settings: { rounding },
    });

    expect(outcome.error?.issues[0]?.message).toBe('Must not be larger than the subtotal, which is 31.67');
    expect(present({ items, discount: '31.67', taxRate: '10', shipping: '7', settings: { rounding } })).toMatchObject({
      values: { subtotal: '$ 31.67', tax, total: `US$ 7${cents}` },
    });
  });

  it.each([
    { currency: 'JPY', accepted: '5.00', rejected: '5.5', decimals: 0 },
    { currency: 'USD', accepted: '5.550', rejected: '5.555', decimals: 2 },
    { currency: 'KWD', accepted: '5.555', rejected: '5.5555', decimals: 3 },
  ])('rejects a discount and shipping of $rejected in $currency', ({ currency, accepted, rejected, decimals }) => {
    const document = { ...required, currency, items: [{ unitCost: '10.5555', quantity: '1' }] };
    const { error } = wiseWeb0001.inputSchema.safeParse({ ...document, discount: rejected, shipping: rejected });
    const message = `Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`;

    expect(problemPaths({ ...document, discount: accepted, shipping: accepted })).toStrictEqual([]);
    expect(error?.issues).toMatchObject([
      { path: ['discount'], message },
      { path: ['shipping'], message },
    ]);
  });

  it('does not calculate with invalid numbers', () => {
    expect(problemPaths({ items: [{ unitCost: 'ten' }], discount: '5' })).toStrictEqual(['items.0.unitCost']);
    expect(problemPaths({ items: [{ unitCost: '1', quantity: '1' }], discount: 'x' })).toStrictEqual(['discount']);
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
        logo: '',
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
        hasSymbol: true,
        subtotal: '$ 4,994.14',
        discount: '',
        taxRate: '0 %',
        tax: '$ 0',
        shipping: '$ 0',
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
    { unitCost: '1000000', quantity: '1', amount: '1,000,000', subtotal: '$ 1,000,000' },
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

describe('rounding', () => {
  const checkValues = { items: [{ unitCost: '10.555', quantity: '3' }], discount: '5', taxRate: '10', shipping: '7' };

  it('matches Wise by default', () => {
    const expected = {
      values: {
        items: [{ unitCost: '10.555', amount: '31.665' }],
        subtotal: '$ 31.67',
        discount: '$ -5',
        taxRate: '10 %',
        tax: '$ 2.67',
        shipping: '$ 7',
        total: 'US$ 36.33',
      },
    };

    expect(present(checkValues)).toMatchObject(expected);
    expect(present({ ...checkValues, settings: { rounding: 'match-wise' } })).toMatchObject(expected);
  });

  it.each([
    { rounding: 'per-line', total: 'US$ 36.34' },
    { rounding: 'at-end', total: 'US$ 36.33' },
  ])('$rounding prints every amount with cents and gives $total', ({ rounding, total }) => {
    expect(present({ ...checkValues, settings: { rounding } })).toMatchObject({
      values: {
        items: [{ unitCost: '10.555', amount: '31.67' }],
        subtotal: '$ 31.67',
        discount: '$ -5.00',
        taxRate: '10 %',
        tax: '$ 2.67',
        shipping: '$ 7.00',
        total,
      },
    });
  });

  it.each([
    { rounding: 'match-wise', subtotal: '$ 0.01' },
    { rounding: 'at-end', subtotal: '$ 0.01' },
    { rounding: 'per-line', subtotal: '$ 0.00' },
  ])('$rounding makes $subtotal of three lines of 0.004', ({ rounding, subtotal }) => {
    const line = { unitCost: '0.004', quantity: '1' };

    expect(present({ settings: { rounding }, items: [line, line, line] })).toMatchObject({ values: { subtotal } });
  });

  it('prints totals like Wise: whole without decimals, others with cents', () => {
    expect(
      present({ items: [{ unitCost: '500', quantity: '1' }], discount: '50.50', taxRate: '8.250', shipping: '24.90' }),
    ).toMatchObject({
      values: {
        subtotal: '$ 500',
        discount: '$ -50.50',
        taxRate: '8.25 %',
        tax: '$ 37.08',
        shipping: '$ 24.90',
        total: 'US$ 511.48',
      },
    });
  });

  it.each(['per-line', 'at-end'])('%s prints a unit cost with cents and without losing digits', (rounding) => {
    const unitCosts = ['12.5', '1000', '10.555', '0'];
    const items = unitCosts.map((unitCost) => ({ unitCost, quantity: '1.50' }));

    expect(present({ settings: { rounding }, items })).toMatchObject({
      values: {
        items: [
          { unitCost: '12.50', quantity: '1.5', amount: '18.75' },
          { unitCost: '1,000.00', quantity: '1.5', amount: '1,500.00' },
          { unitCost: '10.555', quantity: '1.5', amount: '15.83' },
          { unitCost: '0.00', quantity: '1.5', amount: '0.00' },
        ],
      },
    });
  });
});

describe('currencies', () => {
  const amounts = {
    items: [{ unitCost: '1234.5', quantity: '1' }],
    discount: '10',
    shipping: '0',
  };

  it.each([
    { currency: 'JPY', rounding: 'match-wise', subtotal: '¥ 1,235', discount: '¥ -10', total: '¥ 1,225' },
    { currency: 'JPY', rounding: 'per-line', subtotal: '¥ 1,235', discount: '¥ -10', total: '¥ 1,225' },
    { currency: 'EUR', rounding: 'at-end', subtotal: '€ 1,234.50', discount: '€ -10.00', total: '€ 1,224.50' },
    { currency: 'CHF', rounding: 'match-wise', subtotal: '1,234.50 CHF', discount: '-10 CHF', total: '1,224.50 CHF' },
    { currency: 'KWD', rounding: 'at-end', subtotal: '1,234.500 KWD', discount: '-10.000 KWD', total: '1,224.500 KWD' },
    {
      currency: 'KWD',
      rounding: 'per-line',
      subtotal: '1,234.500 KWD',
      discount: '-10.000 KWD',
      total: '1,224.500 KWD',
    },
  ])('prints $total with $rounding', ({ currency, rounding, ...totals }) => {
    expect(present({ ...amounts, currency, settings: { rounding } })).toMatchObject({ values: totals });
  });
});

describe('date format', () => {
  it.each([
    { dateFormat: undefined, issueDate: '27/12/2026', dueDate: '05/01/2027' },
    { dateFormat: 'DD/MM/YYYY', issueDate: '27/12/2026', dueDate: '05/01/2027' },
    { dateFormat: 'YYYY-MM-DD', issueDate: '2026-12-27', dueDate: '2027-01-05' },
    { dateFormat: 'DD MMM YYYY', issueDate: '27 Dec 2026', dueDate: '05 Jan 2027' },
  ])('$dateFormat prints $issueDate and $dueDate', ({ dateFormat, issueDate, dueDate }) => {
    expect(present({ issueDate: '2026-12-27', dueDate: '2027-01-05', settings: { dateFormat } })).toMatchObject({
      values: { issueDate, dueDate },
    });
  });

  it('prints a missing date as nothing', () => {
    expect(present({ settings: { dateFormat: 'DD MMM YYYY' } })).toMatchObject({ values: { issueDate: '' } });
  });
});
