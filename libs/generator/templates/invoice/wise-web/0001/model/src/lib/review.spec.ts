import { describe, expect, it } from 'vitest';

import { type InvoiceDraft, reviewInvoice, reviewLogo, wiseWeb0001 } from '../index';

const draft: InvoiceDraft = {
  template: 'invoice/wise-web/0001',
  currency: 'USD',
  issueDate: '2026-12-27',
  items: [
    { description: 'Widget', unitCost: '12.5', quantity: '40' },
    { description: 'Hourly work', unitCost: '95', quantity: '7.5' },
  ],
  discount: '50',
  taxRate: '10',
  shipping: '24.9',
};

function problemsOf(changes: Partial<InvoiceDraft>): string[] {
  return reviewInvoice({ ...draft, ...changes }).problems.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('reviewInvoice', () => {
  it('gives the amounts and dates that a valid invoice prints', () => {
    const { problems, amounts, dates } = reviewInvoice(draft);
    const { values } = wiseWeb0001.present(wiseWeb0001.inputSchema.parse(draft));

    expect(problems).toStrictEqual([]);
    expect(amounts.total).toBe('US$ 1,303.65');
    expect(values).toMatchObject({ ...amounts, ...dates });
  });

  it('calculates although other fields are wrong', () => {
    const { problems, amounts, dates } = reviewInvoice({ ...draft, terms: '\0', issueDate: 'today' });

    expect(problems.map(({ path }) => path)).toStrictEqual([['issueDate'], ['terms']]);
    expect(amounts.total).toBe('US$ 1,303.65');
    expect(dates).toStrictEqual({ issueDate: '', dueDate: '' });
  });

  it('counts a wrong number as if it had been left out', () => {
    const [first] = draft.items ?? [];
    const { problems, amounts } = reviewInvoice({
      ...draft,
      items: [{ ...first }, { unitCost: 'x', quantity: '7.5' }],
      taxRate: '-',
    });

    expect(problems.map(({ path }) => path)).toStrictEqual([['items', 1, 'unitCost'], ['taxRate']]);
    expect(amounts).toMatchObject({ items: [{ amount: '500' }, { amount: '0' }], subtotal: '$ 500', tax: '$ 0' });
  });

  it('finds a wrong discount and shipping although other fields are wrong', () => {
    expect(problemsOf({ terms: '\0', discount: '2000', shipping: '1.005' })).toStrictEqual([
      'terms: Must not contain control characters or broken Unicode',
      'shipping: Must not have more than 2 decimals, like every amount in USD',
      'discount: Must not be larger than the subtotal, which is 1212.50',
    ]);
  });

  it('does not compare the discount with the subtotal of wrong items', () => {
    expect(problemsOf({ items: [{ unitCost: '1,000', quantity: '1' }] })).toStrictEqual([
      expect.stringMatching(/^items\.0\.unitCost: Must be a number/),
    ]);
  });
});

describe('reviewLogo', () => {
  it('says only of a wrong image what is wrong', () => {
    // The smallest PNG file: one transparent pixel.
    const pixel = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==';

    expect(reviewLogo(`data:image/png;base64,${pixel}`)).toBeUndefined();
    expect(reviewLogo('data:image/svg+xml;base64,PHN2Zy8+')).toContain('Must be a PNG or JPEG image');
  });
});
