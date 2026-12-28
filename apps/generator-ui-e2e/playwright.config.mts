import { defineConfig, devices } from '@playwright/test';

import { findFreePort } from './free-port.mts';

// In the environment, because every worker reads this file again and needs the same ports.
const sitePort = (process.env['SITE_PORT'] ??= await findFreePort());
const localUiPort = (process.env['LOCAL_UI_PORT'] ??= await findFreePort());
const url = `http://127.0.0.1:${sitePort}/Deterministic-Parser/generator/`;
const localBuild = '../../dist/apps/generator-ui-local/browser';
const isCi = process.env['CI'] !== undefined;

export default defineConfig({
  testDir: 'src',
  outputDir: '../../dist/test-results/generator-ui-e2e',
  fullyParallel: true,
  forbidOnly: isCi,
  reporter: isCi ? [['github'], ['list']] : 'list',
  use: { baseURL: url, trace: 'retain-on-failure' },
  projects: [
    { name: 'desktop', use: devices['Desktop Chrome'] },
    { name: 'phone', use: devices['Pixel 7'] },
  ],
  // Not by `url`, because WSL can take minutes to refuse a connection to a port that nothing uses yet.
  webServer: [
    // Vite wants only one server for a folder, but these two serve different builds.
    { command: `vite preview --config preview.config.mts --port ${sitePort}`, wait: { stdout: /Local/ } },
    {
      command: `vite preview --config preview.config.mts --port ${localUiPort} --base / --outDir ${localBuild} --bypass-lock`,
      wait: { stdout: /Local/ },
    },
  ],
});
