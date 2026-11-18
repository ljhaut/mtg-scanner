import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  use: {
    browserName: 'chromium',
    baseURL: 'http://127.0.0.1:4175',
  },
  webServer: {
    command: 'node tests/dev-server.mjs',
    url: 'http://127.0.0.1:4175',
    reuseExistingServer: false,
  },
});
