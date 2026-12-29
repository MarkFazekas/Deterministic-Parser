import { describe, expect, it } from 'vitest';

import { transactionDetails0001 } from '../index';

const noBreakSpace = '\u{A0}';

/** An amount with the spaces that it is printed with. */
function keepTogether(amount: string): string {
  return amount.replaceAll(' ', () => noBreakSpace);
}

const required = { template: 'invoice/transaction-details/0001', currency: 'USD' };

function present(fields: object): unknown {
  return transactionDetails0001.present(transactionDetails0001.inputSchema.parse({ ...required, ...fields }));
}

/** The label and the value of each amount, with plain spaces. */
function rows(fields: object): string[] {
  const { values } = present(fields) as { values: { rows: { name: string; value: string }[] } };
  return values.rows.map(({ name, value }) => `${name}: ${value.replaceAll(noBreakSpace, ' ')}`);
}

/** The label and the value of each field at the top, with plain spaces. */
function details(fields: object): string[] {
  const { values } = present(fields) as { values: { details: { label: string; value: string }[] } };
  return values.details.map(({ label, value }) => `${label}: ${value.replaceAll(noBreakSpace, ' ')}`);
}

function problems(fields: object): string[] {
  const issues = transactionDetails0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
    {
      fields: { transactionDate: '03/09/2027' },
      problem: 'transactionDate: Must be an existing date in the form "2026-12-27"',
    },
    {
      fields: { transactionTime: '24:00:00' },
      problem: 'transactionTime: Must be a time of day with 24 hours in the form "14:05:09"',
    },
    { fields: { transactionTime: 9 }, problem: 'transactionTime: Must be text in quotes' },
    { fields: { items: {} }, problem: 'items: Must be a list of items in square brackets' },
    {
      fields: { items: ['Widget'] },
      problem: 'items.0: Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }',
    },
    { fields: { activities: {} }, problem: 'activities: Must be a list of steps in square brackets' },
    {
      fields: { activities: ['5'] },
      problem:
        'activities.0: Must be a step in curly brackets, such as { "type": "Authorization", "grossAmount": "5" }',
    },
    {
      fields: { settings: 1 },
      problem: 'settings: Must be settings in curly brackets, such as { "showZeroRows": false }',
    },
    {
      fields: { settings: { design: 'old' } },
      problem: 'settings.design: Must be "newest" or "earlier"',
    },
    {
      fields: { settings: { pageName: 'Receipt' } },
      problem: 'settings.pageName: Must be "Transaction details" or "Invoice"',
    },
    {
      fields: { settings: { purchaseTotal: 'never' } },
      problem: 'settings.purchaseTotal: Must be "negative", "plain" or "hidden"',
    },
    {
      fields: { settings: { showZeroRows: 'yes' } },
      problem: 'settings.showZeroRows: Must be true or false, without quotes',
    },
    {
      fields: { items: [{}], amount: '5' },
      problem: 'amount: Must be left out if there are items, which give the amount',
    },
    {
      fields: { items: [{}], paidFor: 'Lessons' },
      problem: 'paidFor: Must be left out if there are items, which say what was bought',
    },
    {
      fields: { amount: '5', shipping: '2', discount: '7.01' },
      problem: 'discount: Must not be larger than what it is taken from, which is 7',
    },
  ])('says what belongs in $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it.each([
    { currency: 'JPY', accepted: '5.00', rejected: '5.5', decimals: 0 },
    { currency: 'KWD', accepted: '5.555', rejected: '5.5555', decimals: 3 },
  ])('rejects amounts of $rejected in $currency', ({ currency, accepted, rejected, decimals }) => {
    const message = `Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`;

    expect(problems({ currency, fee: accepted, activities: [{ feeAmount: accepted }] })).toStrictEqual([]);
    expect(problems({ currency, fee: rejected, activities: [{ feeAmount: rejected }] })).toStrictEqual([
      `activities.0.feeAmount: ${message}`,
      `fee: ${message}`,
    ]);
  });

  it('does not compare a wrong number', () => {
    expect(problems({ discount: 'ten' })).toStrictEqual([expect.stringMatching(/^discount: Must be a number/)]);
  });
});

describe('the fields at the top', () => {
  it('have the gross amount in the last place of the first row', () => {
    const fields = {
      transactionDate: '2027-03-09',
      transactionTime: '14:05:09',
      timeZone: 'PST',
      transactionType: 'Checkout',
      transactionId: '00EXAMPLE00000001',
      transactionStatus: 'Completed',
      invoiceId: 'WEB-20417',
      billingAgreementId: 'B-00EXAMPLE0000001',
      reason: 'Billing Agreement',
      sellerName: 'Brightwater Art School',
      note: 'Thank you!',
      amount: '64',
    };

    expect(details(fields)).toStrictEqual([
      'Date: 09 March 2027 at 2:05:09 PM PST',
      'Transaction type: Checkout',
      'Transaction ID: 00EXAMPLE00000001',
      'Gross amount: -$64,00 USD',
      'Transaction status: Completed',
      'Invoice ID: WEB-20417',
      'Billing Agreement ID: B-00EXAMPLE0000001',
      'Reason: Billing Agreement',
      'Note to Brightwater Art School: Thank you!',
    ]);
    expect(present(fields)).toMatchObject({ title: 'Transaction 00EXAMPLE00000001' });
  });

  it('name the transaction like an invoice if there is no invoice ID', () => {
    expect(details({ transactionId: '00EXAMPLE00000001' })).toStrictEqual([
      'Invoice ID: 00EXAMPLE00000001',
      'Gross amount: $0,00 USD',
    ]);
  });

  it.each([
    { time: '00:30:00', printed: '12:30:00 AM' },
    { time: '09:08:07', printed: '9:08:07 AM' },
    { time: '12:00:30', printed: '12:00:30 PM' },
    { time: '23:59:59', printed: '11:59:59 PM' },
  ])('print $time as $printed, also without a date', ({ time, printed }) => {
    expect(details({ transactionTime: time })[0]).toBe(`Date: ${printed}`);
  });
});

describe('the amounts', () => {
  const items = [
    { productNumber: '30551', description: 'Easel', unitCost: '1187.50', quantity: '1' },
    { description: 'Paper', unitCost: '8.336', quantity: '2.5' },
  ];

  it('add what was paid on top, take the discount off and add the fee', () => {
    const extras = { salesTax: '31.26', shipping: '17.65', handling: '2.35', insurance: '4.15', discount: '12.65' };

    expect(rows({ items, ...extras, fee: '3.45', providerName: 'Example Pay' })).toStrictEqual([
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

  it('print each item, whose exact price is multiplied', () => {
    expect(present({ items })).toMatchObject({
      values: {
        purchaseTotal: keepTogether('$1 208,34 USD'),
        items: [
          { productNumber: 'Item # 30551', unitCost: keepTogether('$1 187,50 USD'), quantity: '1' },
          {
            productNumber: '-',
            unitCost: keepTogether('$8,34 USD'),
            quantity: '2,5',
            amount: keepTogether('$20,84 USD'),
          },
        ],
      },
    });
  });

  it('follow the settings', () => {
    expect(rows({ items, settings: { purchaseTotal: 'plain', showZeroRows: false } })[0]).toBe(
      'Purchase Total: $1208,34 USD',
    );
    expect(rows({ items, shipping: '5', settings: { purchaseTotal: 'hidden', showZeroRows: false } })).toStrictEqual([
      'Shipping Amount: -$5,00 USD',
      'Gross Amount: -$1 213,34 USD',
      'Transaction Fee: $0,00 USD',
      'Net Amount: -$1 213,34 USD',
    ]);
  });

  it('are short without items, and say what the payment was for', () => {
    expect(rows({ amount: '80', paidFor: 'Art lessons' })).toStrictEqual([
      'Art lessons: -$80,00 USD',
      'Transaction Fee: $0,00 USD',
      'Net Amount: -$80,00 USD',
    ]);
  });

  it.each([
    { currency: 'JPY', printed: '-¥1 235 JPY' },
    { currency: 'EUR', printed: '-€1 234,50 EUR' },
    { currency: 'KWD', printed: '-1 234,500 KWD' },
  ])('print $printed with the decimals and the sign of the currency', ({ currency, printed }) => {
    expect(rows({ currency, items: [{ unitCost: '1234.5', quantity: '1' }] })[0]).toBe(`Purchase Total: ${printed}`);
  });

  it('of the steps have the fee in the net amount', () => {
    const activities = [{ date: '2027-03-09', type: 'Payment', grossAmount: '80', feeAmount: '1.20' }, {}];

    expect(present({ activities })).toMatchObject({
      values: {
        activities: [
          {
            date: '09 Mar 2027',
            type: 'Payment',
            grossAmount: keepTogether('-$80,00 USD'),
            feeAmount: keepTogether('-$1,20 USD'),
            netAmount: keepTogether('-$81,20 USD'),
          },
          { date: '', type: '', grossAmount: keepTogether('$0,00 USD') },
        ],
      },
    });
  });
});
