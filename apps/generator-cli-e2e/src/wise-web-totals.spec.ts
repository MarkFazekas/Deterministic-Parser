import { writeFileSync } from 'node:fs';

import { expect, test } from '@playwright/test';

import { runCli } from './cli.ts';
import { readTextEnds } from './read-pdf.ts';

// A space is 0.278 em wide; the totals have 10 pt and the invoice total 12 pt.
for (const { currency, amounts, space } of [
  { currency: 'USD', amounts: ['$ 100', '$ -10', '$ 18', '$ 5', 'US$ 113'], space: 0.278 },
  { currency: 'HUF', amounts: ['100 HUF', '-10 HUF', '18 HUF', '5 HUF', '113 HUF'], space: 0 },
]) {
  test(`totals in ${currency} end ${String(space)} em before the edge`, async ({}, testInfo) => {
    const input = testInfo.outputPath('input.json');
    const pdf = testInfo.outputPath('output.pdf');
    const items = [{ unitCost: '100', quantity: '1' }];
    const numbers = { discount: '10', taxRate: '20', shipping: '5' };
    writeFileSync(input, JSON.stringify({ template: 'invoice/wise-web/0001', currency, items, ...numbers }));
    runCli(['render', input, pdf]);

    const ends = await readTextEnds(pdf);
    // The tax rate never has a space after it.
    const edge = ends.get('20 %') ?? NaN;
    const distances = amounts.map((amount) => edge - (ends.get(amount) ?? NaN));

    for (const [index, distance] of distances.entries()) {
      expect(distance).toBeCloseTo(space * (index === amounts.length - 1 ? 12 : 10), 1);
    }
  });
}
