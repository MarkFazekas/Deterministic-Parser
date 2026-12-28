import { defineConfig, devices } from '@playwright/test';

import { findFreePort } from './free-port.mts';

// In the environment, because every worker reads this file again and needs the same port.
const sitePort = (process.env['SITE_PORT'] ??= await findFreePort());
const url = `http://127.0.0.1:${sitePort}/Deterministic-Parser/generator/`;
const isCi = process.env['CI'] !== undefined;
// In a pull request, CI leaves out the tests of the templates that the change cannot affect.
const skippedTests = process.env['SKIPPED_TESTS'] ?? '';

export default defineConfig({
  testDir: 'src',
  outputDir: '../../dist/test-results/generator-ui-e2e',
  fullyParallel: true,
  // Half of the processor cores is the default. These tests mostly wait, so a runner can do more of them at once.
  ...(isCi && { workers: '100%' }),
  ...(skippedTests !== '' && { grepInvert: new RegExp(skippedTests) }),
  forbidOnly: isCi,
  reporter: isCi ? [['github'], ['list']] : 'list',
  use: { baseURL: url, trace: 'retain-on-failure' },
  projects: [
    { name: 'desktop', use: devices['Desktop Chrome'] },
    { name: 'phone', use: devices['Pixel 7'] },
  ],
  // Not by `url`, because WSL can take minutes to refuse a connection to a port that nothing uses yet.
  webServer: { command: `vite preview --config preview.config.mts --port ${sitePort}`, wait: { stdout: /Local/ } },
});
