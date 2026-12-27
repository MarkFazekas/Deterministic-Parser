import { defineConfig } from '@playwright/test';

const isCi = process.env['CI'] !== undefined;

export default defineConfig({
  testDir: 'src',
  outputDir: '../../dist/test-results/generator-cli-e2e',
  fullyParallel: true,
  // Images of the sample pairs lie beside them; `npm run samples` makes them.
  snapshotPathTemplate: '{testDir}/../../../libs/generator/templates/{arg}{ext}',
  updateSnapshots: 'none',
  expect: { toMatchSnapshot: { threshold: 0, maxDiffPixels: 0 } },
  forbidOnly: isCi,
  reporter: isCi ? [['github'], ['list']] : 'list',
});
