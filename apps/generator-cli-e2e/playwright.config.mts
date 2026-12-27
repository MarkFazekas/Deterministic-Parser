import { defineConfig } from '@playwright/test';

const isCi = process.env['CI'] !== undefined;

export default defineConfig({
  testDir: 'src',
  outputDir: '../../dist/test-results/generator-cli-e2e',
  fullyParallel: true,
  // The test of the sample pairs draws the committed PDFs here, so no image is stored in the repository.
  snapshotPathTemplate: '{testDir}/../../../dist/test-results/generator-cli-e2e-expected/{arg}{ext}',
  updateSnapshots: 'none',
  expect: { toMatchSnapshot: { threshold: 0, maxDiffPixels: 0 } },
  forbidOnly: isCi,
  reporter: isCi ? [['github'], ['list']] : 'list',
});
