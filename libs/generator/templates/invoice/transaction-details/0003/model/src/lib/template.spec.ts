import { describe, expect, it } from 'vitest';

import { transactionDetails0003 } from '../index';

const noBreakSpace = '\u{A0}';

const required = { template: 'invoice/transaction-details/0003', currency: 'USD' };

function values(fields: object): Record<string, unknown> {
  const input = transactionDetails0003.inputSchema.parse({ ...required, ...fields });
  return transactionDetails0003.present(input).values as Record<string, unknown>;
}

/** Each group of amounts, with the label, the value and the text beside it, and with plain spaces. */
function groups(fields: object): string[][] {
  const rows = values(fields)['amountGroups'] as { name: string; value: string; note: string }[][];
  return rows.map((group) =>
    group.map(({ name, value, note }) => `${name}: ${value.replaceAll(noBreakSpace, ' ')} ${note}`.trim()),
  );
}

function problems(fields: object): string[] {
  const issues = transactionDetails0003.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('input', () => {
  it('needs only the template name and the currency', () => {
    expect(problems({})).toStrictEqual([]);
    expect(problems({ template: 'invoice/transaction-details/0002' })).toStrictEqual([
      expect.stringMatching(/^template: /),
    ]);
  });

  it.each([
    { fields: { items: {} }, problem: 'items: Must be a list of items in square brackets' },
    {
      fields: { shipping: '2', discount: '7.01' },
      problem: 'discount: Must not be larger than what it is taken from, which is 2',
    },
    {
      fields: { helpNote: 'Visit the Help Desk.', helpLink: 'Help Centre' },
      problem: 'helpLink: Must be words of the text about help',
    },
    {
      fields: { settings: { addressHeading: 'large' } },
      problem: 'settings.addressHeading: Must be "bold" or "plain"',
    },
    {
      fields: { settings: 'plain' },
      problem: 'settings: Must be settings in curly brackets, such as { "addressHeading": "plain" }',
    },
    { fields: { sellerPhone: '+1 555 0100' }, problem: ': Unrecognized key: "sellerPhone"' },
  ])('says what belongs in $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it('does not compare a wrong number', () => {
    expect(problems({ discount: 'ten' })).toStrictEqual([expect.stringMatching(/^discount: Must be a number/)]);
  });
});

it('puts the date and the number at the top, and only those that are there', () => {
  const date = { transactionDate: '2027-03-09', transactionTime: '14:05:09', timeZone: 'PST' };
  const transactionId = '00EXAMPLE00000001';

  expect(values({ ...date, transactionId })['headTexts']).toStrictEqual([
    '09 March 2027 at 2:05:09 PM PST',
    'Transaction ID: 00EXAMPLE00000001',
  ]);
  expect(values({ transactionId })['headTexts']).toStrictEqual(['Transaction ID: 00EXAMPLE00000001']);
  expect(values({})['headTexts']).toStrictEqual([]);
});

it('sets the first line of the address apart', () => {
  expect(values({ shippingAddress: 'Northfield Test Industries Inc.\nTest Springs\nEXAMPLELAND' })).toMatchObject({
    buyer: 'Northfield Test Industries Inc.',
    address: 'Test Springs\nEXAMPLELAND',
  });
  expect(values({ shippingAddress: 'Northfield Test Industries Inc.' })['address']).toBe('');
});

it('leaves the cell of an item without a number empty', () => {
  const items = [{ productNumber: '30551', unitCost: '4' }, { unitCost: '5' }];

  expect(values({ items })['items']).toMatchObject([{ productNumber: 'Item # 30551' }, { productNumber: '' }]);
});

describe('the amounts', () => {
  it('stand in three groups, with the name of the discount', () => {
    const fields = {
      items: [{ unitCost: '64', quantity: '2' }],
      shipping: '17.65',
      discount: '11.30',
      discountName: 'Spring sale',
      fee: '3.45',
      providerName: 'Example Pay',
    };

    expect(groups(fields)).toStrictEqual([
      [
        'Purchase Total: -$128,00 USD',
        'Sales Tax: $0,00 USD',
        'Shipping Amount: -$17,65 USD',
        'Handling Amount: $0,00 USD',
        'Insurance Amount: $0,00 USD',
        'Discount: $11,30 USD (Spring sale)',
      ],
      ['Gross Amount: -$134,35 USD', 'Example Pay Transaction Fee: -$3,45 USD'],
      ['Net Amount: -$137,80 USD'],
    ]);
  });

  it('have no name of a discount without a name or a discount', () => {
    expect(groups({ shipping: '5', discount: '1' })[0]?.at(-1)).toBe('Discount: $1,00 USD');
    expect(groups({ shipping: '5', discountName: 'Spring sale' }).flat().join(',')).not.toContain('Spring sale');
  });
});
