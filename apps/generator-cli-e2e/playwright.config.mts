import { defineConfig } from '@playwright/test';

const isCi = process.env['CI'] !== undefined;
// In a pull request, CI leaves out the tests of the templates that the change cannot affect.
const skippedTests = process.env['SKIPPED_TESTS'] ?? '';

export default defineConfig({
  testDir: 'src',
  outputDir: '../../dist/test-results/generator-cli-e2e',
  fullyParallel: true,
  // Half of the processor cores is the default, but a runner has nothing else to do.
  ...(isCi && { workers: '100%' }),
  ...(skippedTests !== '' && { grepInvert: new RegExp(skippedTests) }),
  // The test of the sample pairs draws the committed PDFs here, so no image is stored in the repository.
  snapshotPathTemplate: '{testDir}/../../../dist/test-results/generator-cli-e2e-expected/{arg}{ext}',
  updateSnapshots: 'none',
  expect: { toMatchSnapshot: { threshold: 0, maxDiffPixels: 0 } },
  forbidOnly: isCi,
  reporter: isCi ? [['github'], ['list']] : 'list',
});
