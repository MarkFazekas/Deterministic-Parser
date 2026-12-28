import { readFileSync } from 'node:fs';
import path from 'node:path';

import { loadFile, saveFile } from '../document-files';
import { fillWithCore, printForComparison } from '../print-form';
import { runCli } from '../run-cli';
import { listSamples } from '../samples';
import { expect, test } from '../test';
import { fillForm, type SampleInvoice } from './fill-form';

const samples = listSamples('invoice/stripe/0001');
const olderSamples = ['0002', '0003'].flatMap((version) => listSamples(`invoice/stripe/${version}`));

// The trace recorder puts a script into every frame, which the frame for printing refuses with an error.
test.use({ trace: 'off' });

for (const file of [...samples, ...olderSamples]) {
  const [version = '', , name = ''] = path.dirname(file).split(path.sep).slice(-3);

  test(`loads, prints and saves ${name} of ${version} exactly as the core fills it`, async ({ page }) => {
    await page.goto('./');
    await loadFile(page, file);
    await expect(page.getByRole('heading', { level: 1, name: 'Stripe invoice' })).toBeFocused();

    expect(await printForComparison(page)).toBe(await fillWithCore(page, file));

    const saved = await saveFile(page);
    expect(JSON.parse(saved.text)).toMatchObject(JSON.parse(readFileSync(file, 'utf8')) as Record<string, unknown>);
    expect(runCli('fill', saved.path) === runCli('fill', file), 'the CLI fills both files equally').toBe(true);
  });
}

// Together they have every field and other settings than a new form. The versions share the form.
for (const name of [
  'every-field-logo',
  'eur-reverse-charge',
  'jpy-at-end-no-link-no-reference',
  'usd-ach-excluding-tax',
  'eur-reverse-charge-in-totals',
  'receipt',
]) {
  test(`prints ${name}, typed by hand, exactly as the core fills it`, async ({ page }) => {
    const file = samples.find((sample) => path.basename(path.dirname(sample)) === name) ?? name;
    await page.goto('./#/invoice/stripe/0001');

    await fillForm(page, JSON.parse(readFileSync(file, 'utf8')) as SampleInvoice);

    expect(await printForComparison(page)).toBe(await fillWithCore(page, file));
  });
}
