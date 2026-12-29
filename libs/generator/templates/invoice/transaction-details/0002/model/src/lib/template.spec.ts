import { describe, expect, it } from 'vitest';

import { transactionDetails0002 } from '../index';

const noBreakSpace = '\u{A0}';

const required = { template: 'invoice/transaction-details/0002', currency: 'USD' };

function values(fields: object): Record<string, unknown> {
  const input = transactionDetails0002.inputSchema.parse({ ...required, ...fields });
  return transactionDetails0002.present(input).values as Record<string, unknown>;
}

/** The label and the value of each field at the top or of each amount, with plain spaces. */
function lines(rows: unknown): string[] {
  return (rows as { label?: string; name?: string; value: string }[]).map(
    ({ label, name, value }) => `${label ?? name ?? ''}: ${value.replaceAll(noBreakSpace, ' ')}`,
  );
}

function problems(fields: object): string[] {
  const issues = transactionDetails0002.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('input', () => {
  it('needs only the template name and the currency', () => {
    expect(problems({})).toStrictEqual([]);
    expect(problems({ template: 'invoice/transaction-details/0001' })).toStrictEqual([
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
      fields: { currency: 'JPY', insurance: '5.5' },
      problem: 'insurance: Must not have more than 0 decimals, like every amount in JPY',
    },
    {
      fields: { helpNote: 'Visit the Help Desk.', helpLink: 'Help Centre' },
      problem: 'helpLink: Must be words of the text about help',
    },
    { fields: { memo: 'Spring course' }, problem: ': Unrecognized key: "memo"' },
  ])('says what belongs in $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it('does not compare a wrong number', () => {
    expect(problems({ discount: 'ten' })).toStrictEqual([expect.stringMatching(/^discount: Must be a number/)]);
  });
});

describe('the fields at the top', () => {
  const fields = {
    transactionDate: '2027-03-09',
    transactionType: 'Checkout',
    transactionId: '00EXAMPLE00000001',
    transactionStatus: 'Completed',
    invoiceId: 'WEB-20417',
    items: [{ unitCost: '64', quantity: '1' }],
  };

  it('follow each other', () => {
    expect(lines(values(fields)['details'])).toStrictEqual([
      'Date: 09 March 2027',
      'Transaction type: Checkout',
      'Transaction ID: 00EXAMPLE00000001',
      'Gross amount: -$64,00 USD',
      'Transaction status: Completed',
      'Invoice ID: WEB-20417',
    ]);
  });

  it('move up when one is missing', () => {
    expect(lines(values({ ...fields, transactionType: '' })['details'])[2]).toBe('Gross amount: -$64,00 USD');
  });
});

describe('the amounts', () => {
  const items = [
    { productNumber: '30551', description: 'Easel', unitCost: '1187.50', quantity: '1' },
    { description: 'Paper', unitCost: '8.336', quantity: '2.5' },
  ];

  it('add what was paid on top, take the discount off and add the fee', () => {
    const extras = { salesTax: '31.26', shipping: '17.65', handling: '2.35', insurance: '4.15', discount: '12.65' };

    expect(lines(values({ items, ...extras, fee: '3.45', providerName: 'Example Pay' })['rows'])).toStrictEqual([
      'Purchase Total: -$1 208,34 USD',
      'Sales Tax: -$31,26 USD',
      'Shipping Amount: -$17,65 USD',
      'Handling Amount: -$2,35 USD',
      'Insurance Amount: -$4,15 USD',
      'Discount: $12,65 USD',
      'Gross Amount: -$1 251,10 USD',
      'Example Pay Transaction Fee: -$3,45 USD',
      'Net Amount: -$1 254,55 USD',
    ]);
  });

  it('print every part although it is 0, but no discount', () => {
    const rows = values({})['rows'];

    expect(lines(rows)).toStrictEqual([
      'Purchase Total: $0,00 USD',
      'Sales Tax: $0,00 USD',
      'Shipping Amount: $0,00 USD',
      'Handling Amount: $0,00 USD',
      'Insurance Amount: $0,00 USD',
      'Gross Amount: $0,00 USD',
      'Transaction Fee: $0,00 USD',
      'Net Amount: $0,00 USD',
    ]);
    expect((rows as { isSum: boolean }[]).findIndex(({ isSum }) => isSum)).toBe(5);
  });
});

describe('the links', () => {
  it('are the name and the web address of a seller who has one', () => {
    const seller = { sellerName: 'Brightwater Art School', sellerEmail: 'hello@example.com' };

    expect(values(seller)['contacts']).toStrictEqual([
      { text: 'Brightwater Art School', isLink: false },
      { text: 'hello@example.com', isLink: false },
    ]);
    expect(values({ ...seller, sellerWebsite: 'https://example.com' })['contacts']).toStrictEqual([
      { text: 'Brightwater Art School', isLink: true },
      { text: 'https://example.com', isLink: true },
      { text: 'hello@example.com', isLink: false },
    ]);
  });

  it('are the chosen words about help, where they occur first', () => {
    const helpNote = 'The Help Desk helps. Help Desk hours vary.';

    expect(values({ helpNote })['help']).toStrictEqual({ before: '', link: '', after: helpNote });
    expect(values({ helpNote, helpLink: 'Help Desk' })['help']).toStrictEqual({
      before: 'The ',
      link: 'Help Desk',
      after: ' helps. Help Desk hours vary.',
    });
  });
});
