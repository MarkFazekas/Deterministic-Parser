import { readFileSync } from 'node:fs';
import path from 'node:path';

import { loadFile, saveFile } from '../document-files';
import { localUi } from '../local-ui';
import { fillWithCore, printForComparison } from '../print-form';
import { runCli } from '../run-cli';
import { listSamples } from '../samples';
import { expect, test } from '../test';
import { fillForm, type SampleStatement } from './fill-form';

const samples = listSamples('transaction-statement/card-payment/0001');

// The trace recorder puts a script into every frame, which the frame for printing refuses with an error.
test.use({ baseURL: localUi, trace: 'off' });

for (const file of samples) {
  test(`loads, prints and saves ${path.basename(path.dirname(file))} exactly as the core fills it`, async ({
    page,
  }) => {
    await page.goto('./');
    await loadFile(page, file);
    await expect(page.getByRole('heading', { level: 1, name: 'Card Payment statement' })).toBeFocused();

    expect(await printForComparison(page)).toBe(await fillWithCore(page, file));

    const saved = await saveFile(page);
    expect(JSON.parse(saved.text)).toStrictEqual(JSON.parse(readFileSync(file, 'utf8')));
    expect(runCli('fill', saved.path) === runCli('fill', file), 'the CLI fills both files equally').toBe(true);
  });
}

test('prints every field, typed by hand, exactly as the core fills it', async ({ page }) => {
  const file = samples.find((sample) => sample.includes('every-field')) ?? '';
  await page.goto('./#/transaction-statement/card-payment/0001');

  await fillForm(page, JSON.parse(readFileSync(file, 'utf8')) as SampleStatement);

  expect(await printForComparison(page)).toBe(await fillWithCore(page, file));
});
