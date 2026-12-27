import { defineConfig, devices } from '@playwright/test';

const url = 'http://127.0.0.1:4300/Deterministic-Parser/';
// The published UI, but with a page behind the first template.
const exampleUrl = 'http://127.0.0.1:4301/Deterministic-Parser/';
const exampleTests = 'example/**';
// Not by `url`, because WSL can take minutes to refuse a connection to a port that nothing uses yet.
const wait = { stdout: /Local/ };
const isCi = process.env['CI'] !== undefined;

export default defineConfig({
  testDir: 'src',
  outputDir: '../../dist/test-results/generator-ui-e2e',
  fullyParallel: true,
  forbidOnly: isCi,
  reporter: isCi ? [['github'], ['list']] : 'list',
  use: { baseURL: url, trace: 'retain-on-failure' },
  projects: [
    { name: 'desktop', testIgnore: exampleTests, use: devices['Desktop Chrome'] },
    { name: 'phone', testIgnore: exampleTests, use: devices['Pixel 7'] },
    { name: 'example', testMatch: exampleTests, use: { ...devices['Desktop Chrome'], baseURL: exampleUrl } },
  ],
  webServer: [
    { command: 'vite preview --config preview.config.mts --mode generator-ui --port 4300', wait },
    { command: 'vite preview --config preview.config.mts --mode generator-ui-example --port 4301', wait },
  ],
});
