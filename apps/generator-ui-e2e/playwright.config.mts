import { defineConfig, devices } from '@playwright/test';

const url = 'http://127.0.0.1:4300/Deterministic-Parser/generator/';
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
  webServer: {
    command: 'vite preview --config preview.config.mts --port 4300',
    // Not by `url`, because WSL can take minutes to refuse a connection to a port that nothing uses yet.
    wait: { stdout: /Local/ },
  },
});
