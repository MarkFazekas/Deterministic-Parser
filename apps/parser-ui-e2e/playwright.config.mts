import { defineConfig, devices } from '@playwright/test';

const isCi = process.env['CI'] !== undefined;

export default defineConfig({
  testDir: 'src',
  outputDir: '../../dist/test-results/parser-ui-e2e',
  fullyParallel: true,
  forbidOnly: isCi,
  reporter: isCi ? [['github'], ['list']] : 'list',
  use: { baseURL: 'http://127.0.0.1:4302/Deterministic-Parser/parser/', trace: 'retain-on-failure' },
  projects: [
    { name: 'desktop', use: devices['Desktop Chrome'] },
    { name: 'phone', use: devices['Pixel 7'] },
  ],
  webServer: {
    // The tests of the generator can serve the same folder at the same time, which Vite would refuse.
    command: 'vite preview --config preview.config.mts --port 4302 --bypass-lock',
    // Not by `url`, because WSL can take minutes to refuse a connection to a port that nothing uses yet.
    wait: { stdout: /Local/ },
  },
});
